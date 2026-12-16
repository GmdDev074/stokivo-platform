from dataclasses import dataclass
import os

import streamlit as st


@dataclass(frozen=True)
class Settings:
    supabase_url: str = ""
    supabase_anon_key: str = ""
    auth_cookie_secret: str = ""

    @property
    def supabase_ready(self) -> bool:
        return bool(self.supabase_url and self.supabase_anon_key)

    @property
    def session_persistence_ready(self) -> bool:
        return len(self.auth_cookie_secret) >= 32


def get_settings() -> Settings:
    try:
        supabase_section = st.secrets.get("supabase", {})
        auth_section = st.secrets.get("auth", {})
        url = supabase_section.get("url", "")
        key = supabase_section.get("anon_key", "")
        cookie_secret = auth_section.get("cookie_secret", "")
    except (FileNotFoundError, KeyError, AttributeError):
        url, key, cookie_secret = "", "", ""

    return Settings(
        supabase_url=url or os.getenv("SUPABASE_URL", ""),
        supabase_anon_key=key or os.getenv("SUPABASE_ANON_KEY", ""),
        auth_cookie_secret=cookie_secret or os.getenv("STOKIVO_COOKIE_SECRET", ""),
    )
