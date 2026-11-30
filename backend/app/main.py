"""Learn Ibani API. Thin web layer: every rule lives in service.py (tested without a web server).
Run:  uvicorn app.main:app --reload --port 8000
"""
from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

import secrets

from . import config, db, oauth
from .mailer import Mailer
from .service import ApiError, Service

settings = config.load()
service = Service(db.connect(settings.database_url), settings, Mailer(settings))

app = FastAPI(title="Learn Ibani API", docs_url=None if settings.env == "production" else "/docs", redoc_url=None, openapi_url=None if settings.env == "production" else "/openapi.json")
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    return resp


@app.middleware("http")
async def limit_body(request: Request, call_next):
    """Refuse oversized requests before reading them (a plain 16 KB cap; nothing here needs more)."""
    declared = request.headers.get("content-length")
    if declared and (not declared.isdigit() or int(declared) > settings.max_body):
        return JSONResponse({"error": {"code": "too_large", "message": "That request is too large."}}, status_code=413)
    if request.method in ("POST", "PATCH", "PUT") and not declared:
        # Our app always sends a size. A body with no declared size (chunked) could be endless, so refuse it.
        return JSONResponse({"error": {"code": "length_required", "message": "That request is not allowed."}}, status_code=411)
    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def bad_request(_: Request, e: RequestValidationError):
    # FastAPI's default answer repeats what was sent (including passwords). Say only which fields were wrong.
    fields = sorted({str(x["loc"][-1]) for x in e.errors() if x.get("loc")})
    return JSONResponse({"error": {"code": "invalid_request", "message": "Some details are missing or not valid.", "fields": fields}}, status_code=422)


@app.exception_handler(ApiError)
async def api_error(_: Request, e: ApiError):
    body = {"error": {"code": e.code, "message": e.message, "retryAfter": e.retry_after, "attemptsLeft": e.attempts_left}}
    headers = {"Retry-After": str(e.retry_after)} if e.retry_after else None
    return JSONResponse(body, status_code=e.status, headers=headers)


def client_ip(request: Request) -> str:
    if settings.trust_proxy:
        # Each proxy ADDS the address it saw to the END of the list. The start of the list is whatever the visitor
        # typed, so it can be faked. Count back from the end by the number of proxies we trust.
        parts = [p.strip() for p in (request.headers.get("x-forwarded-for") or "").split(",") if p.strip()]
        if len(parts) >= settings.proxy_hops:
            return parts[-settings.proxy_hops][:64]
    return request.client.host if request.client else "unknown"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")  # unknown fields are rejected


class SignUp(Strict):
    name: str = Field(max_length=100)
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class Login(Strict):
    email: str = Field(max_length=254)
    password: str = Field(max_length=200)


class OtpSend(Strict):
    email: str = Field(max_length=254)
    purpose: str = "verify"
    method: str = "email"


class OtpVerify(Strict):
    email: str = Field(max_length=254)
    code: str = Field(max_length=10)


class Forgot(Strict):
    email: str = Field(max_length=254)


class Reset(Strict):
    email: str = Field(max_length=254)
    code: str = Field(max_length=10)
    password: str = Field(max_length=200)


class Profile(Strict):
    name: str | None = Field(default=None, max_length=100)
    preferredName: str | None = Field(default=None, max_length=60)
    phone: str | None = Field(default=None, max_length=30)
    country: str | None = Field(default=None, max_length=60)
    bio: str | None = Field(default=None, max_length=400)
    goal: str | None = Field(default=None, max_length=40)
    level: str | None = Field(default=None, max_length=40)
    path: str | None = Field(default=None, max_length=20)
    dailyMinutes: int | None = None
    avatarColor: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    ageConfirmed: bool | None = None
    remindDaily: bool | None = None
    notifyEmail: bool | None = None


class ChangePassword(Strict):
    current: str = Field(max_length=200)
    password: str = Field(max_length=200)


class Report(Strict):
    page: str = Field(default="", max_length=120)
    message: str = Field(max_length=1000)


class DeleteAccount(Strict):
    password: str = Field(max_length=200)


def current_user(authorization: str | None = Header(default=None)):
    token = (authorization or "").removeprefix("Bearer ").strip()
    row = service.user_from_token(token, verified_only=True) if token else None
    if not row:
        raise ApiError(401, "unauthorized", "Please log in again.")
    return row


def current_user_any(authorization: str | None = Header(default=None)):
    """Same, but also lets a person who has not verified their email yet see their own profile and log out."""
    token = (authorization or "").removeprefix("Bearer ").strip()
    row = service.user_from_token(token) if token else None
    if not row:
        raise ApiError(401, "unauthorized", "Please log in again.")
    return row


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/auth/signup", status_code=201)
def signup(b: SignUp, request: Request):
    return service.signup(b.name, b.email, b.password, client_ip(request))


@app.post("/api/auth/login")
def login(b: Login, request: Request):
    return service.login(b.email, b.password, client_ip(request))


@app.post("/api/auth/otp/send")
def otp_send(b: OtpSend, request: Request):
    return service.send_otp(b.email, b.purpose, b.method, client_ip(request))


@app.post("/api/auth/otp/verify")
def otp_verify(b: OtpVerify):
    return service.verify_otp(b.email, b.code)


@app.post("/api/auth/password/forgot")
def password_forgot(b: Forgot, request: Request):
    return service.send_otp(b.email, "reset", "email", client_ip(request))


@app.post("/api/auth/password/reset")
def password_reset(b: Reset):
    service.reset_password(b.email, b.code, b.password)
    return {"ok": True}


@app.post("/api/auth/logout")
def logout(user=Depends(current_user_any)):
    service.logout(user)
    return {"ok": True}


@app.get("/api/me")
def me(user=Depends(current_user_any)):
    return service.public_user(user)


@app.patch("/api/me")
def update_me(b: Profile, user=Depends(current_user_any)):
    return service.update_profile(user, b.model_dump(exclude_unset=True, exclude_none=True))


@app.post("/api/me/password")
def change_password(b: ChangePassword, user=Depends(current_user)):
    return service.change_password(user, b.current, b.password)


@app.get("/api/me/export")
def export_me(user=Depends(current_user)):
    return service.export_data(user)


@app.post("/api/reports")
def report_mistake(b: Report, user=Depends(current_user)):
    service.add_report(user, b.page, b.message)
    return {"ok": True}


@app.post("/api/me/delete")
def delete_me(b: DeleteAccount, user=Depends(current_user)):
    service.delete_account(user, b.password)
    return {"ok": True}


# ---------- social sign in ----------
class Exchange(Strict):
    code: str = Field(max_length=100)


@app.get("/api/auth/providers")
def providers():
    return oauth.enabled(settings)


@app.get("/api/auth/oauth/{provider}/start")
def oauth_start(provider: str):
    if provider not in oauth.PROVIDERS or not oauth.enabled(settings)[provider]:
        raise ApiError(404, "provider_off", "That sign in option is not available.")
    nonce = secrets.token_urlsafe(16)
    state = oauth.make_state(settings, provider, nonce, service.now())
    resp = RedirectResponse(oauth.authorize_url(settings, provider, state))
    resp.set_cookie("oauth_nonce", nonce, max_age=600, httponly=True, samesite="lax", secure=settings.env == "production", path="/api/auth/oauth")
    return resp


def _back(fragment: str) -> RedirectResponse:
    resp = RedirectResponse(f"{settings.frontend_url}/auth/callback#{fragment}")
    resp.delete_cookie("oauth_nonce", path="/api/auth/oauth")
    return resp


@app.get("/api/auth/oauth/{provider}/callback")
def oauth_callback(provider: str, request: Request, code: str = "", state: str = "", error: str = ""):
    from urllib.parse import quote

    def fail(msg: str):
        return _back("error=" + quote(msg))

    if provider not in oauth.PROVIDERS or not oauth.enabled(settings)[provider]:
        return fail("That sign in option is not available.")
    if error or not code:
        return fail("Sign in was cancelled.")
    if not oauth.read_state(settings, state, provider, request.cookies.get("oauth_nonce", "")):
        return fail("Sign in expired or was not started on this device. Please try again.")
    try:
        p = oauth.fetch_profile(settings, provider, code)
        session = service.oauth_login(provider, p["uid"], p["email"], p["email_verified"], p["name"])
    except ApiError as e:
        return fail(e.message)
    except RuntimeError:
        return fail("Could not reach " + provider.title() + ". Please try again.")
    return _back("code=" + service.issue_login_code(int(session["user"]["id"])))


@app.post("/api/auth/oauth/exchange")
def oauth_exchange(b: Exchange):
    return service.exchange_login_code(b.code)
