from dataclasses import dataclass
import os
import streamlit as st

@dataclass(frozen=True)
class Settings:
    supabase_url: str = ""
    supabase_anon_key: str = ""

    @property
    def supabase_ready(self) -> bool:
        return bool(self.supabase_url and self.supabase_anon_key)

def get_settings() -> Settings:
    try:
        section = st.secrets.get("supabase", {})
        url, key = section.get("url", ""), section.get("anon_key", "")
    except (FileNotFoundError, KeyError, AttributeError):
        url, key = "", ""
    return Settings(url or os.getenv("SUPABASE_URL", ""), key or os.getenv("SUPABASE_ANON_KEY", ""))
