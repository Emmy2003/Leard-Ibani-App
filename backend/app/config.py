import os
import secrets
from dataclasses import dataclass, field


def _bool(v: str | None) -> bool:
    return (v or "").strip().lower() in ("1", "true", "yes")


@dataclass(frozen=True)
class Settings:
    env: str = "development"
    secret_key: str = ""
    allowed_origins: tuple[str, ...] = ("http://localhost:5173",)
    database_url: str = "sqlite:///./learn_ibani.db"
    trust_proxy: bool = False
    proxy_hops: int = 1                # how many trusted proxies sit in front of the API (Render/Fly: 1)
    max_body: int = 16_384             # biggest request body accepted, in bytes
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = "Learn Ibani <no-reply@localhost>"
    # Rules (same as the app screens)
    max_attempts: int = 4              # wrong passwords before lock
    lock_seconds: int = 3600           # first lock: 1 hour
    repeat_lock_seconds: int = 7200    # later locks: 2 hours
    otp_ttl: int = 300                 # 5 minutes
    otp_resend_wait: int = 30
    otp_max_tries: int = 5
    otp_sends_per_hour: int = 5
    ip_fail_limit: int = 20            # wrong logins per IP per 15 minutes
    ip_signup_limit: int = 10          # sign ups per IP per hour
    token_ttl: int = 12 * 3600
    # Social sign in (leave blank to switch a provider off)
    public_api_url: str = "http://localhost:8000"   # where this API is reachable from the internet
    frontend_url: str = "http://localhost:5173"
    google_client_id: str = ""
    google_client_secret: str = ""
    facebook_client_id: str = ""
    facebook_client_secret: str = ""
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""
    fail_delay: float = 0.5            # seconds added per wrong try (max 3x)


def load() -> Settings:
    env = os.getenv("APP_ENV", "development")
    key = os.getenv("SECRET_KEY", "")
    if not key:
        if env == "production":
            raise RuntimeError("SECRET_KEY must be set in production.")
        key = secrets.token_hex(32)  # dev only: sessions end when the server restarts
    return Settings(
        env=env,
        secret_key=key,
        allowed_origins=tuple(o.strip() for o in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",") if o.strip()),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./learn_ibani.db"),
        trust_proxy=_bool(os.getenv("TRUST_PROXY")),
        proxy_hops=max(1, int(os.getenv("PROXY_HOPS", "1"))),
        max_body=int(os.getenv("MAX_BODY", "16384")),
        smtp_host=os.getenv("SMTP_HOST", ""),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_user=os.getenv("SMTP_USER", ""),
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        mail_from=os.getenv("MAIL_FROM", "Learn Ibani <no-reply@localhost>"),
        public_api_url=os.getenv("PUBLIC_API_URL", "http://localhost:8000").rstrip("/"),
        frontend_url=os.getenv("FRONTEND_URL", "http://localhost:5173").rstrip("/"),
        google_client_id=os.getenv("GOOGLE_CLIENT_ID", ""),
        google_client_secret=os.getenv("GOOGLE_CLIENT_SECRET", ""),
        facebook_client_id=os.getenv("FACEBOOK_CLIENT_ID", ""),
        facebook_client_secret=os.getenv("FACEBOOK_CLIENT_SECRET", ""),
        linkedin_client_id=os.getenv("LINKEDIN_CLIENT_ID", ""),
        linkedin_client_secret=os.getenv("LINKEDIN_CLIENT_SECRET", ""),
    )
