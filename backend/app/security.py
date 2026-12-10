from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException

from .models import User


def utc_now() -> datetime:
    return datetime.now(UTC)


def as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def hash_password(password: str) -> str:
    import hashlib
    import secrets

    salt = secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"pbkdf2_sha256${salt.hex()}${derived.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    import hashlib
    import hmac

    try:
        _, salt_hex, digest_hex = encoded.split("$")
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), 310_000)
        return hmac.compare_digest(actual.hex(), digest_hex)
    except (ValueError, TypeError):
        return False


def encode_token(user: User, secret: str) -> str:
    import base64
    import hashlib
    import hmac
    import json

    now = int(utc_now().timestamp())

    def enc(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).rstrip(b"=").decode()

    head = enc(b'{"alg":"HS256","typ":"JWT"}')
    body = enc(
        json.dumps({"sub": user.id, "role": user.role, "iat": now, "exp": now + 3600}).encode()
    )
    signature = enc(hmac.new(secret.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest())
    return f"{head}.{body}.{signature}"


def decode_token(token: str, secret: str) -> dict[str, Any]:
    import base64
    import hashlib
    import hmac
    import json

    try:
        head, body, signature = token.split(".")
        expected = (
            base64.urlsafe_b64encode(
                hmac.new(secret.encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
            )
            .rstrip(b"=")
            .decode()
        )
        if not hmac.compare_digest(expected, signature):
            raise ValueError("bad signature")
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload.get("exp", 0) <= int(utc_now().timestamp()):
            raise ValueError("expired")
        return payload
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired access token") from exc


def verify_google_credential(credential: str, client_id: str) -> dict[str, Any]:
    from google.auth.transport.requests import Request
    from google.oauth2 import id_token

    try:
        return id_token.verify_oauth2_token(credential, Request(), audience=client_id)
    except Exception as exc:
        raise HTTPException(status_code=401, detail="Invalid Google sign-in credential") from exc
