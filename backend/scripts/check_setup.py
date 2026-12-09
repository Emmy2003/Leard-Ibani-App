"""Checks your .env before you deploy: secret key, database, email and the three social sign-in providers.
Run from the backend folder:   python3 scripts/check_setup.py            (offline checks)
                               python3 scripts/check_setup.py --email you@example.com   (also sends a real test email)
                               python3 scripts/check_setup.py --live      (also contacts Google, Facebook and LinkedIn)
Nothing secret is printed."""
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from app import config  # noqa: E402
from app.mailer import Mailer, MailError  # noqa: E402

OK, BAD, WARN = "PASS", "FAIL", "WARN"
results = []


def check(status, name, detail=""):
    results.append(status)
    print(f"{status:5} {name}" + (f": {detail}" if detail else ""))


def main():
    env_file = os.path.join(os.path.dirname(__file__), "..", ".env")
    if os.path.exists(env_file):
        for line in open(env_file):
            line = line.split("#", 1)[0].strip()
            if "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
    try:
        s = config.load()
    except RuntimeError as e:
        check(BAD, "settings", str(e)); return
    prod = s.env == "production"
    check(OK if prod else WARN, "APP_ENV", s.env + ("" if prod else " (set APP_ENV=production when you deploy)"))
    if not os.getenv("SECRET_KEY"):
        check(BAD if prod else WARN, "SECRET_KEY", "not set; a temporary key is used and everyone is signed out on every restart")
    else:
        check(OK if len(s.secret_key) >= 32 and "change-me" not in s.secret_key else BAD, "SECRET_KEY", "long and random" if len(s.secret_key) >= 32 and "change-me" not in s.secret_key else "too short or still the example value")
    check(OK if s.database_url.startswith("postgresql") else WARN, "DATABASE_URL", "PostgreSQL" if s.database_url.startswith("postgresql") else "SQLite is fine for a demo, use PostgreSQL for real users")
    check(OK if s.public_api_url.startswith("https://") or not prod else BAD, "PUBLIC_API_URL", s.public_api_url)
    check(OK if s.frontend_url.startswith("https://") or not prod else BAD, "FRONTEND_URL", s.frontend_url)
    origins = [o for o in s.allowed_origins if o]
    check(OK if origins and "*" not in origins else BAD, "ALLOWED_ORIGINS", ", ".join(origins) or "empty")

    # email
    if not s.smtp_host:
        check(BAD if prod else WARN, "SMTP", "SMTP_HOST is empty: codes will NOT reach real inboxes (they print in the server console)")
    else:
        miss = [n for n, v in (("SMTP_USER", s.smtp_user), ("SMTP_PASSWORD", s.smtp_password)) if not v]
        check(BAD if miss else OK, "SMTP login", f"missing {', '.join(miss)}" if miss else f"{s.smtp_host}:{s.smtp_port}")
        check(OK if re.search(r"<[^<>@\s]+@[^<>\s]+>|^[^<>@\s]+@[^<>\s]+$", s.mail_from) and "localhost" not in s.mail_from else BAD, "MAIL_FROM", s.mail_from)
        if "--email" in sys.argv:
            to = sys.argv[sys.argv.index("--email") + 1]
            try:
                Mailer(s).send(to, "Learn Ibani test email", "If you can read this, Learn Ibani can send sign-up codes. Check the spam folder if it was filtered.")
                check(OK, "test email", f"sent to {to}. Open your inbox to confirm it arrived.")
            except MailError as e:
                check(BAD, "test email", f"failed ({e}). Check the host, port (587 or 465), user and password.")

    # social sign-in
    redirect = lambda p: f"{s.public_api_url.rstrip('/')}/api/auth/oauth/{p}/callback"  # noqa: E731
    shapes = {"google": (r"^[\w-]+\.apps\.googleusercontent\.com$", "ends with .apps.googleusercontent.com"),
              "facebook": (r"^\d{8,20}$", "is a number (App ID)"),
              "linkedin": (r"^[A-Za-z0-9]{10,20}$", "is 10 to 20 letters and numbers")}
    for p, (rx, hint) in shapes.items():
        cid, secret = getattr(s, f"{p}_client_id"), getattr(s, f"{p}_client_secret")
        if not cid and not secret:
            check(WARN, p, "off (no keys). The button stays disabled.")
        elif not cid or not secret:
            check(BAD, p, "only one of the ID and secret is set")
        elif not re.match(rx, cid):
            check(BAD, p, f"client ID looks wrong; it should be one that {hint}")
        else:
            check(OK, p, f"keys present. Register this redirect URI exactly: {redirect(p)}")
    if "--live" in sys.argv:
        for name, url in (("google", "https://accounts.google.com/.well-known/openid-configuration"),
                          ("facebook", "https://www.facebook.com/v19.0/dialog/oauth"),
                          ("linkedin", "https://www.linkedin.com/oauth/.well-known/openid-configuration")):
            try:
                urllib.request.urlopen(url, timeout=10).read(1)
                check(OK, f"{name} reachable")
            except Exception as e:  # noqa: BLE001
                check(WARN, f"{name} reachable", type(e).__name__)
    print()
    bad = results.count(BAD)
    print(("Ready to deploy." if prod else "No blocking problems (this is a development setup).") if not bad else f"{bad} problem(s) to fix before you deploy.")
    sys.exit(1 if bad else 0)


main()
