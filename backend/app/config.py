import os
import secrets
from dataclasses import dataclass


def _bool(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes"}

@dataclass(frozen=True)
class Settings:

    env: str = "development"
    secret_key: str  = "os" ("secret_key, dev")
    allowed_origins: tuple[str, ...] = ("http://localhost:5173",)
    database_url: str = "sqlite:///./learn_ibani.db"

    trust_proxy: bool = False
    proxy_hops: int = 1
    max_body: int = 16_384

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = "Learn Ibani <no-reply@localhost>"
    brevo_api_key: str = ""
    brevo_sender_name: str = "Learn Ibani"

    max_attempts: int = 4
    lock_seconds: int = 3600
    repeat_lock_seconds: int = 7200

    otp_ttl: int = 300
    otp_resend_wait: int = 30
    otp_max_tries: int = 5
    otp_sends_per_hour: int = 5

    ip_fail_limit: int = 20
    ip_signup_limit: int = 10
    token_ttl: int = 12 * 3600

    public_api_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:5173"

    google_client_id: str = ""
    google_client_secret: str = ""
    facebook_client_id: str = ""
    facebook_client_secret: str = ""
    linkedin_client_id: str = ""
    linkedin_client_secret: str = ""

    fail_delay: float = 0.5
    admin_emails: tuple[str, ...] = ()

    supabase_url: str = ""
    supabase_service_key: str = ""
    supabase_bucket: str = "audio"
    max_upload: int = 5_000_000
    timezone: str = "Africa/Lagos"


def load() -> Settings:
    env = os.getenv("APP_ENV", "development")
    secret_key = os.getenv("SECRET_KEY", "")

    if not secret_key:
        if env == "production":
            raise RuntimeError("SECRET_KEY must be set in production.")

        secret_key = secrets.token_hex(32)

    allowed_origins = tuple(
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://localhost:5173",
        ).split(",")
        if origin.strip()
    )

    admin_emails = tuple(
        email.strip().lower()
        for email in os.getenv("ADMIN_EMAILS", "").split(",")
        if email.strip()
    )

    return Settings(
        env=env,
        secret_key=secret_key,
        allowed_origins=allowed_origins,
        database_url=os.getenv(
            "DATABASE_URL",
            "sqlite:///./learn_ibani.db",
        ),
        trust_proxy=_bool(os.getenv("TRUST_PROXY")),
        proxy_hops=max(1, int(os.getenv("PROXY_HOPS", "1"))),
        max_body=int(os.getenv("MAX_BODY", "16384")),
        smtp_host=os.getenv("SMTP_HOST", ""),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        smtp_user=os.getenv("SMTP_USER", ""),
        smtp_password=os.getenv("SMTP_PASSWORD", ""),
        mail_from=os.getenv(
            "MAIL_FROM",
            "Learn Ibani <no-reply@localhost>",
        ),
        brevo_api_key=os.getenv("BREVO_API_KEY", ""),
        brevo_sender_name=os.getenv("BREVO_SENDER_NAME", "Learn Ibani"),
        public_api_url=os.getenv(
            "PUBLIC_API_URL",
            "http://localhost:8000",
        ).rstrip("/"),
        frontend_url=os.getenv(
            "FRONTEND_URL",
            "http://localhost:5173",
        ).rstrip("/"),
        google_client_id=os.getenv("GOOGLE_CLIENT_ID", ""),
        google_client_secret=os.getenv("GOOGLE_CLIENT_SECRET", ""),
        facebook_client_id=os.getenv("FACEBOOK_CLIENT_ID", ""),
        facebook_client_secret=os.getenv("FACEBOOK_CLIENT_SECRET", ""),
        linkedin_client_id=os.getenv("LINKEDIN_CLIENT_ID", ""),
        linkedin_client_secret=os.getenv("LINKEDIN_CLIENT_SECRET", ""),
        admin_emails=admin_emails,
        supabase_url=os.getenv("SUPABASE_URL", "").rstrip("/"),
        supabase_service_key=os.getenv("SUPABASE_SERVICE_ROLE_KEY", ""),
        supabase_bucket=os.getenv("SUPABASE_BUCKET", "audio"),
        max_upload=int(os.getenv("MAX_UPLOAD", "5000000")),
        timezone=os.getenv("APP_TIMEZONE", "Africa/Lagos"),
    )
