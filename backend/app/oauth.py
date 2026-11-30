"""Sign in with Google, Facebook or LinkedIn (OAuth 2.0 authorization-code flow, done on the server).
The browser never sees the provider's secret or tokens. The login result is handed back through a
one-time code that lasts 60 seconds."""
import json
import secrets
import urllib.error
import urllib.parse
import urllib.request

import jwt

from .config import Settings

PROVIDERS = {
    "google": {
        "auth": "https://accounts.google.com/o/oauth2/v2/auth",
        "token": "https://oauth2.googleapis.com/token",
        "userinfo": "https://openidconnect.googleapis.com/v1/userinfo",
        "scope": "openid email profile",
    },
    "facebook": {
        "auth": "https://www.facebook.com/v19.0/dialog/oauth",
        "token": "https://graph.facebook.com/v19.0/oauth/access_token",
        "userinfo": "https://graph.facebook.com/v19.0/me?fields=id,name,email",
        "scope": "email,public_profile",
    },
    "linkedin": {  # "Sign In with LinkedIn using OpenID Connect"
        "auth": "https://www.linkedin.com/oauth/v2/authorization",
        "token": "https://www.linkedin.com/oauth/v2/accessToken",
        "userinfo": "https://api.linkedin.com/v2/userinfo",
        "scope": "openid profile email",
    },
}


def credentials(s: Settings, provider: str) -> tuple[str, str]:
    return getattr(s, f"{provider}_client_id", ""), getattr(s, f"{provider}_client_secret", "")


def enabled(s: Settings) -> dict[str, bool]:
    return {p: all(credentials(s, p)) for p in PROVIDERS}


def redirect_uri(s: Settings, provider: str) -> str:
    # Register exactly this address in the provider's developer console.
    return f"{s.public_api_url}/api/auth/oauth/{provider}/callback"


def make_state(s: Settings, provider: str, nonce: str, now: int) -> str:
    return jwt.encode({"p": provider, "n": nonce, "exp": now + 600}, s.secret_key, algorithm="HS256")


def read_state(s: Settings, state: str, provider: str, nonce_cookie: str) -> bool:
    """State must be our own signature, unexpired, for this provider, and match the cookie set in THIS browser."""
    try:
        data = jwt.decode(state, s.secret_key, algorithms=["HS256"], options={"require": ["exp"]})
    except jwt.PyJWTError:
        return False
    return data.get("p") == provider and bool(nonce_cookie) and secrets.compare_digest(str(data.get("n")), nonce_cookie)


def authorize_url(s: Settings, provider: str, state: str) -> str:
    cid, _ = credentials(s, provider)
    q = {"client_id": cid, "redirect_uri": redirect_uri(s, provider), "response_type": "code", "scope": PROVIDERS[provider]["scope"], "state": state}
    if provider == "google":
        q["prompt"] = "select_account"
    return PROVIDERS[provider]["auth"] + "?" + urllib.parse.urlencode(q)


def _request(req: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode())
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        raise RuntimeError("provider request failed") from e


def fetch_profile(s: Settings, provider: str, code: str) -> dict:
    """Swap the code for a token, then ask the provider who this is. Returns uid, email, email_verified, name."""
    cfg = PROVIDERS[provider]
    cid, secret = credentials(s, provider)
    body = urllib.parse.urlencode({"grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri(s, provider), "client_id": cid, "client_secret": secret}).encode()
    tok = _request(urllib.request.Request(cfg["token"], data=body, headers={"Content-Type": "application/x-www-form-urlencoded", "Accept": "application/json"}))
    access = tok.get("access_token")
    if not access:
        raise RuntimeError("no access token")
    info = _request(urllib.request.Request(cfg["userinfo"], headers={"Authorization": f"Bearer {access}", "Accept": "application/json"}))
    if provider == "facebook":
        # Facebook does not say whether the email was verified, so we treat it as NOT verified.
        return {"uid": str(info.get("id", "")), "email": info.get("email") or "", "email_verified": False, "name": info.get("name") or ""}
    return {"uid": str(info.get("sub", "")), "email": info.get("email") or "", "email_verified": bool(info.get("email_verified")), "name": info.get("name") or ""}
