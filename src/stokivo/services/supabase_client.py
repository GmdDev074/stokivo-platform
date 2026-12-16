import streamlit as st
from supabase import Client, create_client
from stokivo.config import Settings

@st.cache_resource(show_spinner=False)
def _client(url: str, anon_key: str) -> Client:
    return create_client(url, anon_key)

def get_supabase(settings: Settings) -> Client | None:
    """Create a server-side client using only the public anon key."""
    if not settings.supabase_ready:
        return None
    return _client(settings.supabase_url, settings.supabase_anon_key)
