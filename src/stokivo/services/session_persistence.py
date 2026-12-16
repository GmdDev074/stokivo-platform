from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timedelta, timezone
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

COOKIE_NAME = "stokivo_auth_session"
COOKIE_MAX_AGE_SECONDS = 60 * 60 * 24 * 365


def _fernet(secret: str) -> Fernet:
    if not secret or len(secret) < 32:
        raise ValueError("The auth cookie secret must contain at least 32 characters.")
    key = base64.urlsafe_b64encode(hashlib.sha256(secret.encode("utf-8")).digest())
    return Fernet(key)


def _encode_session(access_token: str, refresh_token: str, secret: str) -> str:
    payload = json.dumps(
        {"access_token": access_token, "refresh_token": refresh_token},
        separators=(",", ":"),
    ).encode("utf-8")
    return _fernet(secret).encrypt(payload).decode("ascii")


def _decode_session(value: str, secret: str) -> tuple[str, str]:
    payload = _fernet(secret).decrypt(value.encode("ascii"))
    data = json.loads(payload.decode("utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Stored authentication session is malformed.")
    access_token = data.get("access_token")
    refresh_token = data.get("refresh_token")
    if not isinstance(access_token, str) or not isinstance(refresh_token, str):
        raise ValueError("Stored authentication session is incomplete.")
    return access_token, refresh_token


def persist_session_cookie(client: Any, cookies: Any, secret: str) -> bool:
    """Persist only encrypted Supabase tokens in this browser's cookie."""
    session = client.auth.get_session()
    if session is None:
        return False

    access_token = getattr(session, "access_token", None)
    refresh_token = getattr(session, "refresh_token", None)
    if not access_token or not refresh_token:
        return False

    encrypted = _encode_session(access_token, refresh_token, secret)
    cookies.set(
        COOKIE_NAME,
        encrypted,
        path="/",
        max_age=COOKIE_MAX_AGE_SECONDS,
        expires=datetime.now(timezone.utc) + timedelta(seconds=COOKIE_MAX_AGE_SECONDS),
        secure=True,
        same_site="lax",
    )
    return True


def restore_session_from_cookie(client: Any, cookies: Any, secret: str) -> bool:
    """Restore the Supabase session before app authorization and workspace routing."""
    encrypted = cookies.get(COOKIE_NAME)
    if not encrypted:
        return False

    try:
        access_token, refresh_token = _decode_session(encrypted, secret)
    except (InvalidToken, ValueError, TypeError, UnicodeError, AttributeError):
        clear_session_cookie(cookies)
        return False

    try:
        # set_session validates the access token and refreshes it when expired.
        client.auth.set_session(access_token, refresh_token)
    except Exception as exc:
        status = getattr(exc, "status", None) or getattr(exc, "status_code", None)
        if status in (400, 401, 403):
            clear_session_cookie(cookies)
            return False
        raise

    # set_session may rotate the refresh token; immediately persist the latest pair.
    persist_session_cookie(client, cookies, secret)
    return True


def clear_session_cookie(cookies: Any) -> None:
    try:
        cookies.remove(COOKIE_NAME, path="/", secure=True, same_site="lax")
    except KeyError:
        # CookieController raises when its in-memory cookie snapshot has no entry.
        pass
