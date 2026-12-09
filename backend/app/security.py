import base64
import hashlib
import hmac
import secrets
import jwt

SCRYPT_N = 2**14
SCRYPT_R = 8
SCRYPT_P = 1

def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)

    password_hash = hashlib.scrypt(
        password.encode(),
        salt=salt,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        dklen=32,
    )

    salt_text = base64.b64encode(salt).decode()
    hash_text = base64.b64encode(password_hash).decode()

    return f"scrypt${SCRYPT_N}${SCRYPT_R}${SCRYPT_P}${salt_text}${hash_text}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, n, r, p, salt, expected_hash = stored.split("$")

        if algorithm != "scrypt":
            return False

        expected_hash = base64.b64decode(expected_hash)
        salt = base64.b64decode(salt)

        password_hash = hashlib.scrypt(
            password.encode(),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected_hash),
        )

        return hmac.compare_digest(password_hash, expected_hash)

    except (ValueError, TypeError):
        return False

DUMMY_HASH = hash_password("dummy-password-for-timing")

def new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"

def code_hash(secret: str, email: str, purpose: str, code: str) -> str:
    message = f"{email}|{purpose}|{code}".encode()

    return hmac.new(
        secret.encode(),
        message,
        hashlib.sha256,
    ).hexdigest()

def make_token(
    secret: str,
    user_id: int,
    token_version: int,
    now: int,
    ttl: int,
) -> str:
    payload = {
        "sub": str(user_id),
        "tv": token_version,
        "exp": now + ttl,
    }

    return jwt.encode(payload, secret, algorithm="HS256")

def read_token(secret: str, token: str) -> dict | None:
    try:
        return jwt.decode(
            token,
            secret,
            algorithms=["HS256"],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError:
        return None
