import streamlit as st
from supabase import Client, create_client

from stokivo.config import Settings


def get_supabase(settings: Settings) -> Client | None:
    """Return a per-Streamlit-session Supabase client.

    Do not globally cache authenticated clients: auth state belongs to one user
    session and must never be shared between concurrent visitors.
    """
    if not settings.supabase_ready:
        return None

    config_key = (settings.supabase_url, settings.supabase_anon_key)
    if st.session_state.get("_supabase_config") != config_key:
        st.session_state["_supabase_client"] = create_client(*config_key)
        st.session_state["_supabase_config"] = config_key

    return st.session_state["_supabase_client"]
