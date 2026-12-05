"""Password hashing and a small HS256 JWT implementation using the standard library."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time


class TokenError(ValueError):
    pass


def hash_password(password: str) -> str:
    if len(password) < 10 or len(password) > 256:
        raise ValueError("Password length must be between 10 and 256 characters.")
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=32)
    return "scrypt$16384$8$1${}${}".format(_b64url(salt), _b64url(derived))


def verify_password(password: str, encoded: str) -> bool:
    try:
        scheme, n, r, p, salt_text, digest_text = encoded.split("$")
        if scheme != "scrypt":
            return False
        salt = _b64url_decode(salt_text)
        expected = _b64url_decode(digest_text)
        actual = hashlib.scrypt(
            password.encode("utf-8"),
            salt=salt,
            n=int(n),
            r=int(r),
            p=int(p),
            dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, MemoryError):
        return False


def create_access_token(user_id: int, secret: str, expiry_minutes: int) -> str:
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": str(user_id), "iat": now, "exp": now + expiry_minutes * 60}
    unsigned = f"{_json_part(header)}.{_json_part(payload)}"
    signature = hmac.new(secret.encode("utf-8"), unsigned.encode("ascii"), hashlib.sha256).digest()
    return f"{unsigned}.{_b64url(signature)}"


def decode_access_token(token: str, secret: str) -> int:
    try:
        header_part, payload_part, signature_part = token.split(".")
        unsigned = f"{header_part}.{payload_part}"
        header = json.loads(_b64url_decode(header_part))
        payload = json.loads(_b64url_decode(payload_part))
        if header != {"alg": "HS256", "typ": "JWT"}:
            raise TokenError("Unsupported token header.")
        expected = hmac.new(secret.encode("utf-8"), unsigned.encode("ascii"), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64url_decode(signature_part)):
            raise TokenError("Invalid token signature.")
        if int(payload["exp"]) <= int(time.time()):
            raise TokenError("Token has expired.")
        user_id = int(payload["sub"])
        if user_id <= 0:
            raise TokenError("Invalid token subject.")
        return user_id
    except TokenError:
        raise
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise TokenError("Invalid access token.") from exc


def _json_part(value: dict) -> str:
    return _b64url(json.dumps(value, separators=(",", ":"), sort_keys=True).encode("utf-8"))


def _b64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
