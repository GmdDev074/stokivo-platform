from __future__ import annotations

from typing import Any


def current_session(client: Any):
    """Return the current per-Streamlit-session Supabase Auth session."""
    return client.auth.get_session()


def current_user(client: Any):
    session = current_session(client)
    return getattr(session, "user", None) if session else None


def sign_in(client: Any, email: str, password: str):
    return client.auth.sign_in_with_password(
        {"email": email.strip().lower(), "password": password}
    )


def sign_up(client: Any, full_name: str, email: str, password: str):
    return client.auth.sign_up(
        {
            "email": email.strip().lower(),
            "password": password,
            "options": {"data": {"full_name": full_name.strip()}},
        }
    )


def sign_out(client: Any, cookies: Any | None = None) -> None:
    try:
        client.auth.sign_out()
    finally:
        if cookies is not None:
            from stokivo.services.session_persistence import clear_session_cookie

            clear_session_cookie(cookies)
