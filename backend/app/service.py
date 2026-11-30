"""All the rules live here (no web framework), so they can be tested directly."""
import hashlib
import hmac
import json
import secrets
from contextlib import contextmanager
import re
import threading
import time
import unicodedata

from . import security
from .config import Settings
from .mailer import Mailer

PROFILE_FIELDS = {"ageConfirmed", "remindDaily", "notifyEmail", "path", "preferredName", "phone", "country", "bio", "goal", "level", "dailyMinutes", "avatarColor"}


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, retry_after: int | None = None, attempts_left: int | None = None):
        super().__init__(message)
        self.status, self.code, self.message = status, code, message
        self.retry_after, self.attempts_left = retry_after, attempts_left


# ---------- validation (same rules as the app screens, enforced again here) ----------
_NAME = re.compile(r"^[^\W\d_](?:[^\W\d_]|[ '.\-])*$", re.UNICODE)
_CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")
_EMAIL = re.compile(r"^[^\s@<>\"'`\\]+@[^\s@<>\"'`\\]+\.[^\s@<>\"'`\\]{2,}$")


def clean_email(v: str) -> str:
    t = (v or "").strip().lower()
    # no control characters (a NUL byte can smuggle a second domain) and no look-alike letters such as full-width "ａ"
    if not t or len(t) > 254 or not _EMAIL.match(t) or _CONTROL.search(t) or unicodedata.normalize("NFKC", t) != t:
        raise ApiError(422, "invalid_email", "Enter a valid email address, like name@example.com.")
    return t


def clean_name(v: str, label="name", maxlen=60) -> str:
    t = unicodedata.normalize("NFC", (v or "").strip())
    if len(t) < (2 if label == "name" else 1):
        raise ApiError(422, f"invalid_{label}", "Enter your full name." if label == "name" else "Tell us what to call you.")
    if len(t) > maxlen:
        raise ApiError(422, f"invalid_{label}", f"That is too long ({maxlen} characters at most).")
    if not _NAME.match(t):
        raise ApiError(422, f"invalid_{label}", "Use letters, spaces, hyphens or apostrophes only.")
    return t


def check_password(p: str) -> None:
    ok = (
        isinstance(p, str)
        and 8 <= len(p) <= 128
        and re.search(r"[a-z]", p)
        and re.search(r"[A-Z]", p)
        and re.search(r"\d", p)
        and re.search(r"[^A-Za-z0-9]", p)
    )
    if not ok:
        raise ApiError(422, "weak_password", "Use 8 to 128 characters with upper case, lower case, a number and a special character.")


class Service:
    def __init__(self, conn, settings: Settings, mailer: Mailer, clock=time.time, sleep=time.sleep):
        self.db, self.s, self.mail, self.now, self.sleep = conn, settings, mailer, (lambda: int(clock())), sleep
        self._last_purge = 0
        self.lock = threading.RLock()  # one account action at a time, so parallel requests cannot beat the counters

    @contextmanager
    def _tx(self):
        """One action at a time, all-or-nothing. A planned refusal (ApiError) still SAVES what was recorded
        first, such as a wrong-password count, and is then raised again. Any other error rolls everything back."""
        refusal = None
        with self.lock:
            with self.db.tx():
                try:
                    yield
                except ApiError as e:
                    refusal = e
            if refusal:
                raise refusal

    # ---------- rate limiting (sliding window, stored in the database) ----------
    def _count(self, key: str, window: int) -> tuple[int, int]:
        t = self.now()
        self.db.execute("DELETE FROM events WHERE ts < ?", (t - 86400,))
        if t - self._last_purge > 3600:   # tidy the other tables about once an hour, as a safety net
            self._last_purge = t
            self.db.execute("DELETE FROM otps WHERE expires_at < ?", (t - 86400,))
            self.db.execute("DELETE FROM login_codes WHERE expires_at < ?", (t - 3600,))
        rows = self.db.execute("SELECT ts FROM events WHERE key=? AND ts>? ORDER BY ts", (key, t - window)).fetchall()
        return len(rows), (rows[0]["ts"] if rows else t)

    def _record(self, key: str):
        self.db.execute("INSERT INTO events(key, ts) VALUES (?,?)", (key, self.now()))

    def _limit(self, key: str, limit: int, window: int, message: str):
        n, first = self._count(key, window)
        if n >= limit:
            raise ApiError(429, "rate_limited", message, retry_after=max(1, first + window - self.now()))

    # ---------- users ----------
    def _user(self, email: str):
        return self.db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()

    def public_user(self, row) -> dict:
        profile = json.loads(row["profile"] or "{}")
        return {"id": row["id"], "name": row["name"], "email": row["email"], "verified": bool(row["verified"]), "joinedAt": row["created_at"] * 1000, **profile}

    def signup(self, name: str, email: str, password: str, ip: str) -> dict:
        with self._tx():
            name, email = clean_name(name), clean_email(email)
            check_password(password)
            self._limit(f"signup:{ip}", self.s.ip_signup_limit, 3600, "Too many sign ups from this network. Try again later.")
            if self._user(email):
                raise ApiError(409, "exists", "An account with this email already exists. Try logging in.")
            self._record(f"signup:{ip}")
            self.db.execute("INSERT INTO users(email,name,pw,verified,created_at) VALUES (?,?,?,0,?)", (email, name, security.hash_password(password), self.now()))
            return self._session(self._user(email))

    def _session(self, row) -> dict:
        token = security.make_token(self.s.secret_key, row["id"], row["token_version"], self.now(), self.s.token_ttl)
        return {"token": token, "user": self.public_user(row)}

    def login(self, email: str, password: str, ip: str) -> dict:
        with self._tx():
            email = clean_email(email)
            if not password:
                raise ApiError(422, "invalid_password", "Enter your password.")
            self._limit(f"loginfail:{ip}", self.s.ip_fail_limit, 900, "Too many attempts from this network. Try again in a few minutes.")
            t = self.now()
            lk = self.db.execute("SELECT * FROM lockouts WHERE email=?", (email,)).fetchone()
            fails, lock_count, until = (lk["fails"], lk["lock_count"], lk["locked_until"]) if lk else (0, 0, 0)
            if until > t:
                raise ApiError(423, "locked", "Too many wrong passwords. For your security this account is locked. Come back when the timer ends.", retry_after=until - t)

            row = self._user(email)
            good = security.verify_password(password, row["pw"] if row else security.DUMMY_HASH) and row is not None
            if not good:
                fails += 1
                self._record(f"loginfail:{ip}")
                self.sleep(min(fails, 3) * self.s.fail_delay)  # slows guessing down
                if fails >= self.s.max_attempts:
                    lock_count += 1
                    secs = self.s.repeat_lock_seconds if lock_count >= 2 else self.s.lock_seconds
                    self._set_lock(email, 0, lock_count, t + secs)
                    raise ApiError(423, "locked", "Too many wrong passwords. For your security this account is locked. Come back when the timer ends.", retry_after=secs)
                self._set_lock(email, fails, lock_count, 0)
                left = self.s.max_attempts - fails
                raise ApiError(401, "wrong_credentials", f"Incorrect email or password. {left} {'attempt' if left == 1 else 'attempts'} left before this account is locked.", attempts_left=left)

            self.db.execute("DELETE FROM lockouts WHERE email=?", (email,))
            return self._session(row)

    def _set_lock(self, email: str, fails: int, lock_count: int, locked_until: int):
        self.db.execute(
            "INSERT INTO lockouts(email, fails, lock_count, locked_until) VALUES (?,?,?,?) "
            "ON CONFLICT(email) DO UPDATE SET fails=excluded.fails, lock_count=excluded.lock_count, locked_until=excluded.locked_until",
            (email, fails, lock_count, locked_until),
        )

    # ---------- social sign in ----------
    def _safe_name(self, name: str, email: str) -> str:
        cleaned = re.sub(r"[^\w\s'.\-]|[\d_]", "", unicodedata.normalize("NFC", name or ""), flags=re.UNICODE).strip()[:60]
        if len(cleaned) >= 2 and _NAME.match(cleaned):
            return cleaned
        local = re.sub(r"[^A-Za-z]", "", email.split("@")[0])[:30]
        return local if len(local) >= 2 else "Learner"

    def oauth_login(self, provider: str, uid: str, email_raw: str, email_verified: bool, name: str) -> dict:
        with self._tx():
            if not uid:
                raise ApiError(400, "oauth_failed", "Sign in did not work. Please try again.")
            row = None
            ident = self.db.execute("SELECT user_id FROM identities WHERE provider=? AND provider_uid=?", (provider, uid)).fetchone()
            if ident:
                row = self.db.execute("SELECT * FROM users WHERE id=?", (ident["user_id"],)).fetchone()
            if row is None:
                if not email_raw:
                    raise ApiError(400, "no_email", f"Your {provider.title()} account did not share an email address. Please sign up with email instead.")
                email = clean_email(email_raw)
                row = self._user(email)
                if row:
                    if not email_verified:
                        raise ApiError(409, "exists", "An account with this email already exists. Log in with your password instead.")
                    if not row["verified"]:
                        # The password on a never-verified account was set by whoever typed it in, who may not own this email.
                        # The provider has now proven the email is the real owner's, so discard that password and old sessions.
                        self.db.execute("UPDATE users SET pw=?, token_version=token_version+1, verified=1 WHERE id=?", (security.hash_password(secrets.token_urlsafe(32)), row["id"]))
                else:
                    self.db.execute(
                        "INSERT INTO users(email,name,pw,verified,created_at) VALUES (?,?,?,?,?)",
                        (email, self._safe_name(name, email), security.hash_password(secrets.token_urlsafe(32)), 1 if email_verified else 0, self.now()),
                    )
                row = self._user(email)
                self.db.execute("INSERT INTO identities(provider, provider_uid, user_id, created_at) VALUES (?,?,?,?)", (provider, uid, row["id"], self.now()))
            return self._session(self._user(row["email"]))

    def issue_login_code(self, user_id: int) -> str:
        code = secrets.token_urlsafe(32)
        self.db.execute("INSERT INTO login_codes(code_hash, user_id, expires_at) VALUES (?,?,?)", (hashlib.sha256(code.encode()).hexdigest(), user_id, self.now() + 60))
        return code

    def exchange_login_code(self, code: str) -> dict:
        with self._tx():
            h = hashlib.sha256((code or "").encode()).hexdigest()
            r = self.db.execute("SELECT * FROM login_codes WHERE code_hash=?", (h,)).fetchone()
            if not r or r["used"] or r["expires_at"] < self.now():
                raise ApiError(400, "invalid_code", "That sign in link expired. Please try again.")
            self.db.execute("UPDATE login_codes SET used=1 WHERE code_hash=?", (h,))
            row = self.db.execute("SELECT * FROM users WHERE id=?", (r["user_id"],)).fetchone()
            return self._session(row)

    def user_from_token(self, token: str, verified_only: bool = False):
        """verified_only: the API refuses people who have not proved their email yet (except to show them their own profile)."""
        data = security.read_token(self.s.secret_key, token)
        if not data:
            return None
        try:
            uid = int(data["sub"])
        except (ValueError, TypeError):
            return None
        row = self.db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not row or row["token_version"] != data.get("tv"):
            return None
        if verified_only and not row["verified"]:
            return None
        return row

    def logout(self, row) -> None:
        """Ends this session on the server too (and on every other device): a copied token stops working."""
        with self._tx():
            self.db.execute("UPDATE users SET token_version=token_version+1 WHERE id=?", (row["id"],))

    def purge(self) -> None:
        """Removes data we no longer need. Run daily (see docs/policies/06). Also runs by itself now and then."""
        t = self.now()
        with self._tx():
            self.db.execute("DELETE FROM events WHERE ts < ?", (t - 86400,))
            self.db.execute("DELETE FROM otps WHERE expires_at < ? OR used=1 AND sent_at < ?", (t - 86400, t - 86400))
            self.db.execute("DELETE FROM login_codes WHERE expires_at < ?", (t - 3600,))
            self.db.execute("DELETE FROM lockouts WHERE locked_until > 0 AND locked_until < ?", (t - 7 * 86400,))

    def update_profile(self, row, patch: dict) -> dict:
        with self._tx():
            profile = json.loads(row["profile"] or "{}")
            name = row["name"]
            if "name" in patch:
                name = clean_name(patch["name"])
            if "preferredName" in patch:
                patch["preferredName"] = clean_name(patch["preferredName"], "preferred_name", 30)
            if patch.get("country"):
                if not re.match(r"^[^\W\d_][^\W\d_ '.,\-]*([ '.,\-]+[^\W\d_]+)*$", patch["country"].strip(), re.UNICODE) or len(patch["country"]) > 60:
                    raise ApiError(422, "invalid_country", "Use letters only.")
            if patch.get("phone"):
                p = re.sub(r"[\s()-]", "", patch["phone"])
                if not re.match(r"^\+?\d{7,15}$", p):
                    raise ApiError(422, "invalid_phone", "Enter a valid phone number with country code.")
                patch["phone"] = p
            if patch.get("path") not in (None, "history", "language", "video"):
                raise ApiError(422, "invalid_path", "Unknown learning path.")
            if "bio" in patch:
                patch["bio"] = (patch["bio"] or "")[:160]
            if "dailyMinutes" in patch and patch["dailyMinutes"] not in (5, 10, 15, 20, 30, None):
                raise ApiError(422, "invalid_minutes", "Choose one of the listed times.")
            for k, v in patch.items():
                if k in PROFILE_FIELDS:
                    profile[k] = v
            self.db.execute("UPDATE users SET name=?, profile=? WHERE id=?", (name, json.dumps(profile), row["id"]))
            return self.public_user(self._user(row["email"]))

    # ---------- account settings ----------
    def _confirm_password(self, row, password: str):
        """Wrong passwords here are rate limited per account, so a stolen session cannot be used to guess the password."""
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
            # every other device is signed out (token_version + 1); this device gets a fresh session
            self.db.execute("UPDATE users SET pw=?, token_version=token_version+1 WHERE id=?", (security.hash_password(new), row["id"]))
            self.db.execute("DELETE FROM lockouts WHERE email=?", (row["email"],))
            return self._session(self._user(row["email"]))

    def export_data(self, row) -> dict:
        """Everything we hold about the person, for 'Download my data' (access and portability rights)."""
        reports = self.db.execute("SELECT page, message, created_at FROM reports WHERE user_id=? ORDER BY id", (row["id"],)).fetchall()
        links = self.db.execute("SELECT provider, created_at FROM identities WHERE user_id=?", (row["id"],)).fetchall()
        return {
            "exportedAt": self.now() * 1000,
            "account": self.public_user(row),
            "linkedSignIns": [{"provider": r["provider"], "since": r["created_at"] * 1000} for r in links],
            "reports": [{"page": r["page"], "message": r["message"], "at": r["created_at"] * 1000} for r in reports],
            "note": "Passwords and sign in codes are stored scrambled and are not included.",
        }

    def add_report(self, row, page: str, message: str) -> None:
        """'Report a mistake' from the lesson or story the person is looking at."""
        with self._tx():
            message = re.sub(r"\s+", " ", (message or "")).strip()
            if len(message) < 5:
                raise ApiError(422, "invalid_message", "Tell us a little more about the mistake.")
            self._limit(f"report:{row['id']}", 10, 86400, "You have sent a lot of reports today. Thank you. Please try again tomorrow.")
            self._record(f"report:{row['id']}")
            self.db.execute("INSERT INTO reports(user_id,page,message,created_at) VALUES (?,?,?,?)", (row["id"], (page or "")[:120], message[:1000], self.now()))

    def delete_account(self, row, password: str) -> None:
        with self._tx():
            self._confirm_password(row, password)
            uid, email = row["id"], row["email"]
            for sql, arg in (("DELETE FROM identities WHERE user_id=?", uid), ("DELETE FROM login_codes WHERE user_id=?", uid),
                             ("DELETE FROM lockouts WHERE email=?", email), ("DELETE FROM otps WHERE email=?", email),
                             ("DELETE FROM reports WHERE user_id=?", uid), ("DELETE FROM users WHERE id=?", uid)):
                self.db.execute(sql, (arg,))

    # ---------- one-time codes ----------
    def send_otp(self, email: str, purpose: str, method: str, ip: str) -> dict:
        with self._tx():
            email = clean_email(email)
            if purpose not in ("verify", "reset"):
                raise ApiError(422, "invalid_purpose", "Unknown request.")
            if method != "email":
                raise ApiError(501, "channel_unavailable", "SMS and WhatsApp codes are coming soon. Please choose email.")
            self._limit(f"otpip:{ip}", 20, 3600, "Too many code requests from this network. Try again later.")
            t = self.now()
            last = self.db.execute("SELECT sent_at FROM otps WHERE email=? AND purpose=? ORDER BY id DESC LIMIT 1", (email, purpose)).fetchone()
            if last and last["sent_at"] + self.s.otp_resend_wait > t:
                wait = last["sent_at"] + self.s.otp_resend_wait - t
                raise ApiError(429, "wait", f"Please wait {wait} seconds before asking for another code.", retry_after=wait)
            self._limit(f"otp:{email}", self.s.otp_sends_per_hour, 3600, "Too many codes requested. Please try again later.")
            self._record(f"otp:{email}")
            self._record(f"otpip:{ip}")

            row = self._user(email)
            # Same response for unknown emails on reset, so this cannot be used to find accounts.
            eligible = row is not None and (purpose == "reset" or not row["verified"])
            self.db.execute("UPDATE otps SET used=1 WHERE email=? AND purpose=? AND used=0", (email, purpose))
            code = security.new_code()
            self.db.execute(
                "INSERT INTO otps(email,purpose,code_hash,expires_at,sent_at) VALUES (?,?,?,?,?)",
                (email, purpose, security.code_hash(self.s.secret_key, email, purpose, code), t + self.s.otp_ttl, t),
            )
            if eligible:
                what = "verify your Learn Ibani account" if purpose == "verify" else "reset your Learn Ibani password"
                self.mail.send(email, f"Your Learn Ibani code: {code}", f"Use this code to {what}:\n\n    {code}\n\nIt expires in {self.s.otp_ttl // 60} minutes. If you did not ask for it, ignore this email and do not share the code.")
            return {"sent": True, "method": "email", "expiresIn": self.s.otp_ttl, "resendIn": self.s.otp_resend_wait}

    def _check_otp(self, email: str, purpose: str, code: str) -> None:
        bad = ApiError(400, "invalid_code", "That code is not right or has expired. Ask for a new one.")
        if not re.match(r"^\d{6}$", code or ""):
            raise ApiError(422, "invalid_code", "Enter all 6 digits.")
        o = self.db.execute("SELECT * FROM otps WHERE email=? AND purpose=? AND used=0 ORDER BY id DESC LIMIT 1", (email, purpose)).fetchone()
        if not o or o["expires_at"] < self.now() or o["attempts"] >= self.s.otp_max_tries:
            raise bad
        if not hmac.compare_digest(o["code_hash"], security.code_hash(self.s.secret_key, email, purpose, code)):
            self.db.execute("UPDATE otps SET attempts=attempts+1 WHERE id=?", (o["id"],))
            left = self.s.otp_max_tries - o["attempts"] - 1
            raise ApiError(400, "invalid_code", f"That code is not right. {left} {'try' if left == 1 else 'tries'} left." if left > 0 else "Too many wrong codes. Ask for a new one.", attempts_left=max(left, 0))
        self.db.execute("UPDATE otps SET used=1 WHERE id=?", (o["id"],))

    def verify_otp(self, email: str, code: str) -> dict:
        with self._tx():
            email = clean_email(email)
            self._check_otp(email, "verify", code)
            row = self._user(email)
            if not row:
                raise ApiError(400, "invalid_code", "That code is not right or has expired. Ask for a new one.")
            self.db.execute("UPDATE users SET verified=1 WHERE id=?", (row["id"],))
            return self._session(self._user(email))

    def reset_password(self, email: str, code: str, password: str) -> None:
        with self._tx():
            email = clean_email(email)
            check_password(password)
            self._check_otp(email, "reset", code)
            row = self._user(email)
            if not row:
                raise ApiError(400, "invalid_code", "That code is not right or has expired. Ask for a new one.")
            # New password, clear any lock, and sign out every old session (token_version + 1).
            self.db.execute("UPDATE users SET pw=?, token_version=token_version+1 WHERE id=?", (security.hash_password(password), row["id"]))
            self.db.execute("DELETE FROM lockouts WHERE email=?", (email,))
            self.db.execute("UPDATE otps SET used=1 WHERE email=?", (email,))
