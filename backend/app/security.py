import base64
import hashlib
import hmac
import secrets

import jwt

# scrypt is memory-hard and built into Python. (Switch to argon2-cffi later if you prefer.)
_N, _R, _P = 2**14, 8, 1


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    h = hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return "scrypt${}${}${}${}${}".format(_N, _R, _P, base64.b64encode(salt).decode(), base64.b64encode(h).decode())


def verify_password(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, h = stored.split("$")
        expected = base64.b64decode(h)
        got = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), n=int(n), r=int(r), p=int(p), dklen=len(expected))
        return hmac.compare_digest(got, expected)
    except Exception:
        return False


# Used for unknown emails so a wrong login takes the same time whether or not the account exists.
DUMMY_HASH = hash_password("dummy-password-for-timing")


def new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def code_hash(secret: str, email: str, purpose: str, code: str) -> str:
    """Codes are stored hashed (HMAC), so a leaked database does not leak live codes."""
    return hmac.new(secret.encode(), f"{email}|{purpose}|{code}".encode(), hashlib.sha256).hexdigest()


def make_token(secret: str, user_id: int, token_version: int, now: int, ttl: int) -> str:
    return jwt.encode({"sub": str(user_id), "tv": token_version, "exp": now + ttl}, secret, algorithm="HS256")


def read_token(secret: str, token: str) -> dict | None:
    try:
        return jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})
    except jwt.PyJWTError:
        return None
