import secrets
import logging
import traceback
from typing import Literal
from urllib.parse import quote

from fastapi import Depends, FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, ConfigDict, Field

from . import config, db, learn, learn_routes, oauth
from .mailer import Mailer
from .service import ApiError, Service


settings = config.load()
log = logging.getLogger("learn_ibani.api")
service = Service(
    db.connect(settings.database_url),
    settings,
    Mailer(settings),
)
learn_routes.setup(service, settings)


app = FastAPI(
    title="Learn Ibani API",
    docs_url=None if settings.env == "production" else "/docs",
    redoc_url=None,
    openapi_url=None if settings.env == "production" else "/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type", "If-None-Match"],
    expose_headers=["ETag", "Retry-After"],
    max_age=600,
)
app.add_middleware(GZipMiddleware, minimum_size=1024)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers.setdefault("Cache-Control", "no-store")
    response.headers["Content-Security-Policy"] = (
        "default-src 'none'; frame-ancestors 'none'"
    )
    return response


@app.middleware("http")
async def limit_body(request: Request, call_next):
    content_length = request.headers.get("content-length")
    is_audio = (
        request.url.path.startswith("/api/admin/words/")
        and request.url.path.endswith("/audio")
    )

    max_size = settings.max_upload if is_audio else settings.max_body

    if content_length and (
        not content_length.isdigit() or int(content_length) > max_size
    ):
        return JSONResponse(
            {
                "error": {
                    "code": "too_large",
                    "message": "That request is too large.",
                }
            },
            status_code=413,
        )

    if request.method in ("POST", "PATCH", "PUT") and not content_length:
        return JSONResponse(
            {
                "error": {
                    "code": "length_required",
                    "message": "That request is not allowed.",
                }
            },
            status_code=411,
        )

    return await call_next(request)


@app.exception_handler(RequestValidationError)
async def bad_request(request: Request, error: RequestValidationError):
    fields = sorted({
        str(item["loc"][-1])
        for item in error.errors()
        if item.get("loc")
    })

    return JSONResponse(
        {
            "error": {
                "code": "invalid_request",
                "message": "Some details are missing or not valid.",
                "fields": fields,
            }
        },
        status_code=422,
    )


@app.exception_handler(ApiError)
async def api_error(request: Request, error: ApiError):
    body = {
        "error": {
            "code": error.code,
            "message": error.message,
            "retryAfter": error.retry_after,
            "attemptsLeft": error.attempts_left,
        }
    }

    headers = (
        {"Retry-After": str(error.retry_after)}
        if error.retry_after
        else None
    )

    return JSONResponse(body, status_code=error.status, headers=headers)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, error: Exception):
    log.error(
        "Unhandled API error %s %s\n%s",
        request.method,
        request.url.path,
        "".join(traceback.format_exception(type(error), error, error.__traceback__)),
    )
    return JSONResponse(
        {
            "error": {
                "code": "server_error",
                "message": "The server encountered an unexpected problem. Please try again.",
            }
        },
        status_code=500,
    )


def client_ip(request: Request) -> str:
    if settings.trust_proxy:
        forwarded_ips = [
            part.strip()
            for part in (request.headers.get("x-forwarded-for") or "").split(",")
            if part.strip()
        ]

        if len(forwarded_ips) >= settings.proxy_hops:
            return forwarded_ips[-settings.proxy_hops][:64]

    return request.client.host if request.client else "unknown"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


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
    method: Literal["email"] = "email"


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
    user = service.user_from_token(token, verified_only=True) if token else None

    if not user:
        raise ApiError(401, "unauthorized", "Please log in again.")

    return user


def current_user_any(authorization: str | None = Header(default=None)):
    token = (authorization or "").removeprefix("Bearer ").strip()
    user = service.user_from_token(token) if token else None

    if not user:
        raise ApiError(401, "unauthorized", "Please log in again.")

    return user


app.include_router(learn_routes.router)


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/auth/signup", status_code=201)
def signup(body: SignUp, request: Request):
    return service.signup(
        body.name,
        body.email,
        body.password,
        client_ip(request),
    )


@app.post("/api/auth/login")
def login(body: Login, request: Request):
    return service.login(
        body.email,
        body.password,
        client_ip(request),
    )


@app.post("/api/auth/otp/send")
def otp_send(body: OtpSend, request: Request):
    return service.send_otp(
        body.email,
        body.purpose,
        body.method,
        client_ip(request),
    )


@app.post("/api/auth/otp/verify")
def otp_verify(body: OtpVerify):
    return service.verify_otp(body.email, body.code)


@app.post("/api/auth/password/forgot")
def password_forgot(body: Forgot, request: Request):
    return service.send_otp(
        body.email,
        "reset",
        "email",
        client_ip(request),
    )


@app.post("/api/auth/password/reset")
def password_reset(body: Reset):
    service.reset_password(body.email, body.code, body.password)
    return {"ok": True}


@app.post("/api/auth/logout")
def logout(user=Depends(current_user_any)):
    service.logout(user)
    return {"ok": True}


@app.get("/api/me")
def me(user=Depends(current_user_any)):
    return service.public_user(user)


@app.patch("/api/me")
def update_me(body: Profile, user=Depends(current_user_any)):
    profile_data = body.model_dump(
        exclude_unset=True,
        exclude_none=True,
    )
    return service.update_profile(user, profile_data)


@app.post("/api/me/password")
def change_password(body: ChangePassword, user=Depends(current_user)):
    return service.change_password(user, body.current, body.password)


@app.get("/api/me/export")
def export_me(user=Depends(current_user)):
    data = service.export_data(user)
    data["learning"] = learn.export_progress(
        learn_routes.db,
        int(user["id"]),
    )
    return data


@app.post("/api/reports")
def report_mistake(body: Report, user=Depends(current_user)):
    service.add_report(user, body.page, body.message)
    return {"ok": True}


@app.post("/api/me/delete")
def delete_me(body: DeleteAccount, user=Depends(current_user)):
    user_id = int(user["id"])

    service.delete_account(user, body.password)
    learn.delete_user_data(learn_routes.db, user_id)

    return {"ok": True}


class Exchange(Strict):
    code: str = Field(max_length=100)


@app.get("/api/auth/providers")
def providers():
    return oauth.enabled(settings)


@app.get("/api/auth/oauth/{provider}/start")
def oauth_start(provider: str):
    if provider not in oauth.PROVIDERS or not oauth.enabled(settings)[provider]:
        raise ApiError(
            404,
            "provider_off",
            "That sign in option is not available.",
        )

    nonce = secrets.token_urlsafe(16)
    state = oauth.make_state(settings, provider, nonce, service.now())

    response = RedirectResponse(
        oauth.authorize_url(settings, provider, state)
    )
    response.set_cookie(
        "oauth_nonce",
        nonce,
        max_age=600,
        httponly=True,
        samesite="lax",
        secure=settings.env == "production",
        path="/api/auth/oauth",
    )

    return response


def _back(fragment: str) -> RedirectResponse:
    response = RedirectResponse(
        f"{settings.frontend_url}/auth/callback#{fragment}"
    )
    response.delete_cookie("oauth_nonce", path="/api/auth/oauth")
    return response


@app.get("/api/auth/oauth/{provider}/callback")
def oauth_callback(
    provider: str,
    request: Request,
    code: str = "",
    state: str = "",
    error: str = "",
):
    def fail(message: str):
        return _back("error=" + quote(message))

    if provider not in oauth.PROVIDERS or not oauth.enabled(settings)[provider]:
        return fail("That sign in option is not available.")

    if error or not code:
        return fail("Sign in was cancelled.")

    nonce = request.cookies.get("oauth_nonce", "")

    if not oauth.read_state(settings, state, provider, nonce):
        return fail(
            "Sign in expired or was not started on this device. Please try again."
        )

    try:
        profile = oauth.fetch_profile(settings, provider, code)
        session = service.oauth_login(
            provider,
            profile["uid"],
            profile["email"],
            profile["email_verified"],
            profile["name"],
        )
    except ApiError as error:
        return fail(error.message)
    except RuntimeError:
        return fail(
            "Could not reach " + provider.title() + ". Please try again."
        )

    login_code = service.issue_login_code(int(session["user"]["id"]))
    return _back("code=" + login_code)


@app.post("/api/auth/oauth/exchange")
def oauth_exchange(body: Exchange):
    return service.exchange_login_code(body.code)
