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
    "linkedin": {
        "auth": "https://www.linkedin.com/oauth/v2/authorization",
        "token": "https://www.linkedin.com/oauth/v2/accessToken",
        "userinfo": "https://api.linkedin.com/v2/userinfo",
        "scope": "openid profile email",
    },
}


def credentials(settings: Settings, provider: str) -> tuple[str, str]:
    client_id = getattr(settings, f"{provider}_client_id", "")
    client_secret = getattr(settings, f"{provider}_client_secret", "")
    return client_id, client_secret


def enabled(settings: Settings) -> dict[str, bool]:
    return {
        provider: all(credentials(settings, provider))
        for provider in PROVIDERS
    }


def redirect_uri(settings: Settings, provider: str) -> str:
    return f"{settings.public_api_url}/api/auth/oauth/{provider}/callback"


def make_state(
    settings: Settings,
    provider: str,
    nonce: str,
    now: int,
) -> str:
    payload = {
        "p": provider,
        "n": nonce,
        "exp": now + 600,
    }

    return jwt.encode(
        payload,
        settings.secret_key,
        algorithm="HS256",
    )


def read_state(
    settings: Settings,
    state: str,
    provider: str,
    nonce_cookie: str,
) -> bool:
    try:
        data = jwt.decode(
            state,
            settings.secret_key,
            algorithms=["HS256"],
            options={"require": ["exp"]},
        )
    except jwt.PyJWTError:
        return False

    return (
        data.get("p") == provider
        and bool(nonce_cookie)
        and secrets.compare_digest(str(data.get("n")), nonce_cookie)
    )


def authorize_url(settings: Settings, provider: str, state: str) -> str:
    client_id, _ = credentials(settings, provider)

    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri(settings, provider),
        "response_type": "code",
        "scope": PROVIDERS[provider]["scope"],
        "state": state,
    }

    if provider == "google":
        params["prompt"] = "select_account"

    base_url = PROVIDERS[provider]["auth"]
    return base_url + "?" + urllib.parse.urlencode(params)


def _request(request: urllib.request.Request) -> dict:
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return json.loads(response.read().decode())
    except (urllib.error.URLError, ValueError, TimeoutError) as error:
        raise RuntimeError("provider request failed") from error


def fetch_profile(settings: Settings, provider: str, code: str) -> dict:
    provider_config = PROVIDERS[provider]
    client_id, client_secret = credentials(settings, provider)

    token_data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri(settings, provider),
        "client_id": client_id,
        "client_secret": client_secret,
    }

    request_body = urllib.parse.urlencode(token_data).encode()

    token_request = urllib.request.Request(
        provider_config["token"],
        data=request_body,
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        },
    )

    token_response = _request(token_request)
    access_token = token_response.get("access_token")

    if not access_token:
        raise RuntimeError("no access token")

    profile_request = urllib.request.Request(
        provider_config["userinfo"],
        headers={
            "Authorization": f"Bearer {access_token}",
            "Accept": "application/json",
        },
    )

    profile = _request(profile_request)

    if provider == "facebook":
        return {
            "uid": str(profile.get("id", "")),
            "email": profile.get("email") or "",
            "email_verified": False,
            "name": profile.get("name") or "",
        }

    return {
        "uid": str(profile.get("sub", "")),
        "email": profile.get("email") or "",
        "email_verified": bool(profile.get("email_verified")),
        "name": profile.get("name") or "",
    }
