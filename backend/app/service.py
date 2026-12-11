import logging
import hashlib
import hmac
import json
import re
import secrets
import threading
import time
import unicodedata
from contextlib import contextmanager

from . import security
from .config import Settings
from .mailer import Mailer

PROFILE_FIELDS = {
    "ageConfirmed",
    "remindDaily",
    "notifyEmail",
    "path",
    "preferredName",
    "phone",
    "country",
    "bio",
    "goal",
    "level",
    "dailyMinutes",
    "avatarColor",
}
LEARNING_PATHS = (None, "history", "language", "video")
DAILY_MINUTES = (5, 10, 15, 20, 30, None)

NAME_RE = re.compile(r"^[^\W\d_](?:[^\W\d_]|[ '.\-])*$", re.UNICODE)
COUNTRY_RE = re.compile(r"^[^\W\d_][^\W\d_ '.,\-]*([ '.,\-]+[^\W\d_]+)*$", re.UNICODE)
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
EMAIL_RE = re.compile(r"^[^\s@<>\"'`\\]+@[^\s@<>\"'`\\]+\.[^\s@<>\"'`\\]{2,}$")

LOCKED_MESSAGE = "Too many wrong passwords. For your security this account is locked. Come back when the timer ends."
BAD_CODE_MESSAGE = "That code is not right or has expired. Ask for a new one."


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str,
                 retry_after: int | None = None, attempts_left: int | None = None):
        super().__init__(message)
        self.status = status
        self.code = code
        self.message = message
        self.retry_after = retry_after
        self.attempts_left = attempts_left


def clean_email(value: str) -> str:
    text = (value or "").strip().lower()
    invalid = (
        not text
        or len(text) > 254
        or not EMAIL_RE.match(text)
        or CONTROL_RE.search(text)
        or unicodedata.normalize("NFKC", text) != text
    )
    if invalid:
        raise ApiError(422, "invalid_email", "Enter a valid email address, like name@example.com.")
    return text


def clean_name(value: str, label: str = "name", maxlen: int = 60) -> str:
    text = unicodedata.normalize("NFC", (value or "").strip())
    if len(text) < (2 if label == "name" else 1):
        message = "Enter your full name." if label == "name" else "Tell us what to call you."
        raise ApiError(422, f"invalid_{label}", message)
    if len(text) > maxlen:
        raise ApiError(422, f"invalid_{label}", f"That is too long ({maxlen} characters at most).")
    if not NAME_RE.match(text):
        raise ApiError(422, f"invalid_{label}", "Use letters, spaces, hyphens or apostrophes only.")
    return text


def check_password(password: str) -> None:
    valid = (
        isinstance(password, str)
        and 8 <= len(password) <= 128
        and re.search(r"[a-z]", password)
        and re.search(r"[A-Z]", password)
        and re.search(r"\d", password)
        and re.search(r"[^A-Za-z0-9]", password)
    )
    if not valid:
        raise ApiError(
            422,
            "weak_password",
            "Use 8 to 128 characters with upper case, lower case, a number and a special character.",
        )


class Service:
    def __init__(self, conn, settings: Settings, mailer: Mailer, clock=time.time, sleep=time.sleep):
        self.db = conn
        self.s = settings
        self.mail = mailer
        self.now = lambda: int(clock())
        self.sleep = sleep
        self._last_purge = 0
        self.lock = threading.RLock()

    @contextmanager
    def _tx(self):
        refusal = None
        with self.lock:
            with self.db.tx():
                try:
                    yield
                except ApiError as error:
                    refusal = error
            if refusal:
                raise refusal

    def _count(self, key: str, window: int) -> tuple[int, int]:
        t = self.now()
        self.db.execute("DELETE FROM events WHERE ts < ?", (t - 86400,))
        if t - self._last_purge > 3600:
            self._last_purge = t
            self.db.execute("DELETE FROM otps WHERE expires_at < ?", (t - 86400,))
            self.db.execute("DELETE FROM login_codes WHERE expires_at < ?", (t - 3600,))
        rows = self.db.execute(
            "SELECT ts FROM events WHERE key=? AND ts>? ORDER BY ts", (key, t - window)
        ).fetchall()
        return len(rows), (rows[0]["ts"] if rows else t)

    def _record(self, key: str):
        self.db.execute("INSERT INTO events(key, ts) VALUES (?,?)", (key, self.now()))

    def _limit(self, key: str, limit: int, window: int, message: str):
        count, first = self._count(key, window)
        if count >= limit:
            raise ApiError(429, "rate_limited", message, retry_after=max(1, first + window - self.now()))

    def purge(self) -> None:
        t = self.now()
        with self._tx():
            self.db.execute("DELETE FROM events WHERE ts < ?", (t - 86400,))
            self.db.execute(
                "DELETE FROM otps WHERE expires_at < ? OR used=1 AND sent_at < ?",
                (t - 86400, t - 86400),
            )
            self.db.execute("DELETE FROM login_codes WHERE expires_at < ?", (t - 3600,))
            self.db.execute(
                "DELETE FROM lockouts WHERE locked_until > 0 AND locked_until < ?",
                (t - 7 * 86400,),
            )

    def _user(self, email: str):
        return self.db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()

    def _user_by_id(self, user_id: int):
        return self.db.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()

    def public_user(self, row) -> dict:
        profile = json.loads(row["profile"] or "{}")
        return {
            "id": row["id"],
            "name": row["name"],
            "email": row["email"],
            "verified": bool(row["verified"]),
            "joinedAt": row["created_at"] * 1000,
            **profile,
        }

    def _session(self, row) -> dict:
        token = security.make_token(
            self.s.secret_key, row["id"], row["token_version"], self.now(), self.s.token_ttl
        )
        return {"token": token, "user": self.public_user(row)}

    def user_from_token(self, token: str, verified_only: bool = False):
        data = security.read_token(self.s.secret_key, token)
        if not data:
            return None
        try:
            user_id = int(data["sub"])
        except (ValueError, TypeError):
            return None
        row = self._user_by_id(user_id)
        if not row or row["token_version"] != data.get("tv"):
            return None
        if verified_only and not row["verified"]:
            return None
        return row

    def signup(self, name: str, email: str, password: str, ip: str) -> dict:
        with self._tx():
            name, email = clean_name(name), clean_email(email)
            check_password(password)
            self._limit(
                f"signup:{ip}", self.s.ip_signup_limit, 3600,
                "Too many sign ups from this network. Try again later.",
            )
            if self._user(email):
                raise ApiError(409, "exists", "An account with this email already exists. Try logging in.")
            self._record(f"signup:{ip}")
            self.db.execute(
                "INSERT INTO users(email,name,pw,verified,created_at) VALUES (?,?,?,0,?)",
                (email, name, security.hash_password(password), self.now()),
            )
            return self._session(self._user(email))

    def login(self, email: str, password: str, ip: str) -> dict:
        # The slow-down for a wrong password must not run while the database
        # lock is held, or one bad login would freeze every other request.
        wait = [0.0]
        try:
            return self._login(email, password, ip, wait)
        except ApiError:
            if wait[0]:
                self.sleep(wait[0])
            raise

    def _login(self, email: str, password: str, ip: str, wait: list) -> dict:
        with self._tx():
            email = clean_email(email)
            if not password:
                raise ApiError(422, "invalid_password", "Enter your password.")
            self._limit(
                f"loginfail:{ip}", self.s.ip_fail_limit, 900,
                "Too many attempts from this network. Try again in a few minutes.",
            )
            t = self.now()
            lockout = self.db.execute("SELECT * FROM lockouts WHERE email=?", (email,)).fetchone()
            if lockout:
                fails, lock_count, until = lockout["fails"], lockout["lock_count"], lockout["locked_until"]
            else:
                fails, lock_count, until = 0, 0, 0
            if until > t:
                raise ApiError(423, "locked", LOCKED_MESSAGE, retry_after=until - t)

            row = self._user(email)
            stored_hash = row["pw"] if row else security.DUMMY_HASH
            if not (security.verify_password(password, stored_hash) and row is not None):
                fails += 1
                self._record(f"loginfail:{ip}")
                wait[0] = min(fails, 3) * self.s.fail_delay
                if fails >= self.s.max_attempts:
                    lock_count += 1
                    seconds = self.s.repeat_lock_seconds if lock_count >= 2 else self.s.lock_seconds
                    self._set_lock(email, 0, lock_count, t + seconds)
                    raise ApiError(423, "locked", LOCKED_MESSAGE, retry_after=seconds)
                self._set_lock(email, fails, lock_count, 0)
                left = self.s.max_attempts - fails
                word = "attempt" if left == 1 else "attempts"
                raise ApiError(
                    401, "wrong_credentials",
                    f"Incorrect email or password. {left} {word} left before this account is locked.",
                    attempts_left=left,
                )

            self.db.execute("DELETE FROM lockouts WHERE email=?", (email,))
            return self._session(row)

    def _set_lock(self, email: str, fails: int, lock_count: int, locked_until: int):
        self.db.execute(
            "INSERT INTO lockouts(email, fails, lock_count, locked_until) VALUES (?,?,?,?) "
            "ON CONFLICT(email) DO UPDATE SET fails=excluded.fails, "
            "lock_count=excluded.lock_count, locked_until=excluded.locked_until",
            (email, fails, lock_count, locked_until),
        )

    def logout(self, row) -> None:
        with self._tx():
            self.db.execute("UPDATE users SET token_version=token_version+1 WHERE id=?", (row["id"],))

    def _safe_name(self, name: str, email: str) -> str:
        cleaned = re.sub(
            r"[^\w\s'.\-]|[\d_]", "",
            unicodedata.normalize("NFC", name or ""),
            flags=re.UNICODE,
        ).strip()[:60]
        if len(cleaned) >= 2 and NAME_RE.match(cleaned):
            return cleaned
        local = re.sub(r"[^A-Za-z]", "", email.split("@")[0])[:30]
        return local if len(local) >= 2 else "Learner"

    def oauth_login(self, provider: str, uid: str, email_raw: str, email_verified: bool, name: str) -> dict:
        with self._tx():
            if not uid:
                raise ApiError(400, "oauth_failed", "Sign in did not work. Please try again.")

            row = None
            identity = self.db.execute(
                "SELECT user_id FROM identities WHERE provider=? AND provider_uid=?", (provider, uid)
            ).fetchone()
            if identity:
                row = self._user_by_id(identity["user_id"])

            if row is None:
                if not email_raw:
                    raise ApiError(
                        400, "no_email",
                        f"Your {provider.title()} account did not share an email address. "
                        "Please sign up with email instead.",
                    )
                email = clean_email(email_raw)
                row = self._user(email)
                if row:
                    if not email_verified:
                        raise ApiError(
                            409, "exists",
                            "An account with this email already exists. Log in with your password instead.",
                        )
                    if not row["verified"]:
                        self.db.execute(
                            "UPDATE users SET pw=?, token_version=token_version+1, verified=1 WHERE id=?",
                            (security.hash_password(secrets.token_urlsafe(32)), row["id"]),
                        )
                else:
                    self.db.execute(
                        "INSERT INTO users(email,name,pw,verified,created_at) VALUES (?,?,?,?,?)",
                        (
                            email,
                            self._safe_name(name, email),
                            security.hash_password(secrets.token_urlsafe(32)),
                            1 if email_verified else 0,
                            self.now(),
                        ),
                    )
                row = self._user(email)
                self.db.execute(
                    "INSERT INTO identities(provider, provider_uid, user_id, created_at) VALUES (?,?,?,?)",
                    (provider, uid, row["id"], self.now()),
                )
            return self._session(self._user(row["email"]))

    def issue_login_code(self, user_id: int) -> str:
        code = secrets.token_urlsafe(32)
        self.db.execute(
            "INSERT INTO login_codes(code_hash, user_id, expires_at) VALUES (?,?,?)",
            (hashlib.sha256(code.encode()).hexdigest(), user_id, self.now() + 60),
        )
        return code

    def exchange_login_code(self, code: str) -> dict:
        with self._tx():
            code_hash = hashlib.sha256((code or "").encode()).hexdigest()
            record = self.db.execute(
                "SELECT * FROM login_codes WHERE code_hash=?", (code_hash,)
            ).fetchone()
            if not record or record["used"] or record["expires_at"] < self.now():
                raise ApiError(400, "invalid_code", "That sign in link expired. Please try again.")
            self.db.execute("UPDATE login_codes SET used=1 WHERE code_hash=?", (code_hash,))
            return self._session(self._user_by_id(record["user_id"]))

    def update_profile(self, row, patch: dict) -> dict:
        with self._tx():
            profile = json.loads(row["profile"] or "{}")
            name = row["name"]

            if "name" in patch:
                name = clean_name(patch["name"])
            if "preferredName" in patch:
                patch["preferredName"] = clean_name(patch["preferredName"], "preferred_name", 30)
            if patch.get("country"):
                country = patch["country"]
                if not COUNTRY_RE.match(country.strip()) or len(country) > 60:
                    raise ApiError(422, "invalid_country", "Use letters only.")
            if patch.get("phone"):
                phone = re.sub(r"[\s()-]", "", patch["phone"])
                if not re.match(r"^\+?\d{7,15}$", phone):
                    raise ApiError(422, "invalid_phone", "Enter a valid phone number with country code.")
                patch["phone"] = phone
            if patch.get("path") not in LEARNING_PATHS:
                raise ApiError(422, "invalid_path", "Unknown learning path.")
            if "bio" in patch:
                patch["bio"] = (patch["bio"] or "")[:160]
            if "dailyMinutes" in patch and patch["dailyMinutes"] not in DAILY_MINUTES:
                raise ApiError(422, "invalid_minutes", "Choose one of the listed times.")

            for key, value in patch.items():
                if key in PROFILE_FIELDS:
                    profile[key] = value

            self.db.execute(
                "UPDATE users SET name=?, profile=? WHERE id=?",
                (name, json.dumps(profile), row["id"]),
            )
            return self.public_user(self._user(row["email"]))

    def _confirm_password(self, row, password: str):
        key = f"pwcheck:{row['id']}"
        self._limit(key, 5, 900, "Too many wrong passwords. Try again in a few minutes.")
        if not password or not security.verify_password(password, row["pw"]):
            self._record(key)
            raise ApiError(403, "wrong_password", "That password is not right.")

    def change_password(self, row, current: str, new: str) -> dict:
        with self._tx():
            check_password(new)
            self._confirm_password(row, current)
            if current == new:
                raise ApiError(422, "same_password", "Choose a password you have not used just now.")
            self.db.execute(
                "UPDATE users SET pw=?, token_version=token_version+1 WHERE id=?",
                (security.hash_password(new), row["id"]),
            )
            self.db.execute("DELETE FROM lockouts WHERE email=?", (row["email"],))
            return self._session(self._user(row["email"]))

    def export_data(self, row) -> dict:
        reports = self.db.execute(
            "SELECT page, message, created_at FROM reports WHERE user_id=? ORDER BY id", (row["id"],)
        ).fetchall()
        links = self.db.execute(
            "SELECT provider, created_at FROM identities WHERE user_id=?", (row["id"],)
        ).fetchall()
        return {
            "exportedAt": self.now() * 1000,
            "account": self.public_user(row),
            "linkedSignIns": [{"provider": r["provider"], "since": r["created_at"] * 1000} for r in links],
            "reports": [
                {"page": r["page"], "message": r["message"], "at": r["created_at"] * 1000}
                for r in reports
            ],
            "note": "Passwords and sign in codes are stored scrambled and are not included.",
        }

    def add_report(self, row, page: str, message: str) -> None:
        with self._tx():
            message = re.sub(r"\s+", " ", (message or "")).strip()
            if len(message) < 5:
                raise ApiError(422, "invalid_message", "Tell us a little more about the mistake.")
            key = f"report:{row['id']}"
            self._limit(
                key, 10, 86400,
                "You have sent a lot of reports today. Thank you. Please try again tomorrow.",
            )
            self._record(key)
            self.db.execute(
                "INSERT INTO reports(user_id,page,message,created_at) VALUES (?,?,?,?)",
                (row["id"], (page or "")[:120], message[:1000], self.now()),
            )

    def delete_account(self, row, password: str) -> None:
        with self._tx():
            self._confirm_password(row, password)
            user_id, email = row["id"], row["email"]
            statements = (
                ("DELETE FROM identities WHERE user_id=?", user_id),
                ("DELETE FROM login_codes WHERE user_id=?", user_id),
                ("DELETE FROM lockouts WHERE email=?", email),
                ("DELETE FROM otps WHERE email=?", email),
                ("DELETE FROM reports WHERE user_id=?", user_id),
                ("DELETE FROM users WHERE id=?", user_id),
            )
            for sql, arg in statements:
                self.db.execute(sql, (arg,))

    def send_otp(self, email: str, purpose: str, method: str, ip: str) -> dict:
        with self._tx():
            email = clean_email(email)
            if purpose not in ("verify", "reset"):
                raise ApiError(422, "invalid_purpose", "Unknown request.")
            if method != "email":
                raise ApiError(
                    422, "invalid_channel",
                    "Email is the only available code delivery method.",
                )
            self._limit(
                f"otpip:{ip}", 20, 3600,
                "Too many code requests from this network. Try again later.",
            )

            t = self.now()
            last = self.db.execute(
                "SELECT sent_at FROM otps WHERE email=? AND purpose=? ORDER BY id DESC LIMIT 1",
                (email, purpose),
            ).fetchone()
            if last and last["sent_at"] + self.s.otp_resend_wait > t:
                wait = last["sent_at"] + self.s.otp_resend_wait - t
                raise ApiError(
                    429, "wait",
                    f"Please wait {wait} seconds before asking for another code.",
                    retry_after=wait,
                )
            self._limit(
                f"otp:{email}", self.s.otp_sends_per_hour, 3600,
                "Too many codes requested. Please try again later.",
            )
            self._record(f"otp:{email}")
            self._record(f"otpip:{ip}")

            outgoing = None
            row = self._user(email)
            eligible = row is not None and (purpose == "reset" or not row["verified"])
            self.db.execute(
                "UPDATE otps SET used=1 WHERE email=? AND purpose=? AND used=0", (email, purpose)
            )
            code = security.new_code()
            self.db.execute(
                "INSERT INTO otps(email,purpose,code_hash,expires_at,sent_at) VALUES (?,?,?,?,?)",
                (
                    email,
                    purpose,
                    security.code_hash(self.s.secret_key, email, purpose, code),
                    t + self.s.otp_ttl,
                    t,
                ),
            )

            if eligible:
                action = (
                    "verify your Learn Ibani account"
                    if purpose == "verify"
                    else "reset your Learn Ibani password"
                )
                minutes = self.s.otp_ttl // 60
                outgoing = (
                    email,
                    f"Your Learn Ibani code: {code}",
                    f"Use this code to {action}:\n\n    {code}\n\n"
                    f"It expires in {minutes} minutes. "
                    "If you did not ask for it, ignore this email and do not share the code.",
                )
            result = {
                "sent": True,
                "method": "email",
                "expiresIn": self.s.otp_ttl,
                "resendIn": self.s.otp_resend_wait,
            }

        # Send AFTER the database lock is released: a slow mail provider must never freeze every other request.
        if outgoing:
            try:
                self.mail.send(*outgoing)
            except Exception:
                logging.getLogger("learn_ibani.mail").exception("Could not send the one-time code email")
                raise ApiError(
                    503,
                    "email_failed",
                    "We could not send the email right now. Please try again in a minute.",
                )
        return result

    def _check_otp(self, email: str, purpose: str, code: str) -> None:
        if not re.match(r"^\d{6}$", code or ""):
            raise ApiError(422, "invalid_code", "Enter all 6 digits.")

        otp = self.db.execute(
            "SELECT * FROM otps WHERE email=? AND purpose=? AND used=0 ORDER BY id DESC LIMIT 1",
            (email, purpose),
        ).fetchone()
        if not otp or otp["expires_at"] < self.now() or otp["attempts"] >= self.s.otp_max_tries:
            raise ApiError(400, "invalid_code", BAD_CODE_MESSAGE)

        expected = security.code_hash(self.s.secret_key, email, purpose, code)
        if not hmac.compare_digest(otp["code_hash"], expected):
            self.db.execute("UPDATE otps SET attempts=attempts+1 WHERE id=?", (otp["id"],))
            left = self.s.otp_max_tries - otp["attempts"] - 1
            if left > 0:
                word = "try" if left == 1 else "tries"
                message = f"That code is not right. {left} {word} left."
            else:
                message = "Too many wrong codes. Ask for a new one."
            raise ApiError(400, "invalid_code", message, attempts_left=max(left, 0))

        self.db.execute("UPDATE otps SET used=1 WHERE id=?", (otp["id"],))

    def verify_otp(self, email: str, code: str) -> dict:
        with self._tx():
            email = clean_email(email)
            self._check_otp(email, "verify", code)
            row = self._user(email)
            if not row:
                raise ApiError(400, "invalid_code", BAD_CODE_MESSAGE)
            self.db.execute("UPDATE users SET verified=1 WHERE id=?", (row["id"],))
            return self._session(self._user(email))

    def reset_password(self, email: str, code: str, password: str) -> None:
        with self._tx():
            email = clean_email(email)
            check_password(password)
            self._check_otp(email, "reset", code)
            row = self._user(email)
            if not row:
                raise ApiError(400, "invalid_code", BAD_CODE_MESSAGE)
            self.db.execute(
                "UPDATE users SET pw=?, token_version=token_version+1 WHERE id=?",
                (security.hash_password(password), row["id"]),
            )
            self.db.execute("DELETE FROM lockouts WHERE email=?", (email,))
            self.db.execute("UPDATE otps SET used=1 WHERE email=?", (email,))
