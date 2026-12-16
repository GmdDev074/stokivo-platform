import sys
from pathlib import Path

import streamlit as st

st.set_page_config(page_title="Stokivo — Business, made clearer", page_icon="📦", layout="wide")

SRC = Path(__file__).resolve().parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from stokivo.config import get_settings
from stokivo.services.auth import current_user, sign_out
from stokivo.services.supabase_client import get_supabase
from stokivo.ui.auth import render_authentication
from stokivo.ui.components import render_sidebar, render_topbar
from stokivo.ui.styles import load_styles
from stokivo.ui.workspace import render_workspace_gate
from stokivo.pages import dashboard, expenses, inventory, platform_admin, reports, sales, settings as settings_page

load_styles()
config = get_settings()

if not config.supabase_ready:
    st.error("Supabase is not configured.")
    st.info("Add the project URL and publishable key under Streamlit Cloud → Settings → Secrets.")
    st.stop()

client = get_supabase(config)
if client is None:
    st.error("Could not initialize the Supabase connection.")
    st.stop()

try:
    user = current_user(client)
except Exception:
    user = None

if user is None:
    render_authentication(client, config)
    st.stop()

# Platform-level authorization is checked from the signed-in user's protected profile row.
# This check runs before workspace discovery so platform admins never enter the
# organization onboarding/selector flow, even if they own or belong to a business.
try:
    profile = client.table("profiles").select("is_platform_admin").eq(
        "id", str(user.id)
    ).single().execute().data
except Exception:
    st.error("Your account permissions could not be verified. Please refresh or sign in again.")
    st.stop()

if profile and profile.get("is_platform_admin") is True:
    st.session_state.pop("active_business_id", None)
    st.session_state.pop("active_branch_id", None)
    st.session_state.pop("workspace_business_selector", None)
    st.session_state.pop("workspace_branch_selector", None)
    st.session_state.pop("pos_cart", None)
    st.session_state.pop("pos_idempotency_key", None)
    with st.sidebar:
        st.markdown("**Signed in**")
        st.caption(getattr(user, "email", "") or "Authenticated account")
        st.divider()
        st.markdown("**PLATFORM ADMIN**")
        st.caption("Global read-only access")
        st.divider()
        if st.button("Sign out", use_container_width=True, key="platform_admin_sign_out"):
            sign_out(client)
            st.rerun()
    platform_admin.render(client, user)
    st.stop()

with st.sidebar:
    st.markdown("**Signed in**")
    st.caption(getattr(user, "email", "") or "Authenticated account")
    if st.button("Sign out", use_container_width=True, key="workspace_sign_out"):
        try:
            sign_out(client)
        finally:
            for key in ("active_business_id", "active_branch_id", "workspace_business_selector",
                        "workspace_branch_selector", "pos_cart", "pos_idempotency_key"):
                st.session_state.pop(key, None)
        st.rerun()

business = render_workspace_gate(client, user)
if business is None:
    st.stop()

if business["role"] == "cashier":
    PAGES = {
        "Inventory": ("▦", inventory.render),
        "Point of sale": ("＋", sales.render),
    }
else:
    PAGES = {
        "Overview": ("⌂", dashboard.render),
        "Inventory": ("▦", inventory.render),
        "Point of sale": ("＋", sales.render),
        "Expenses": ("↗", expenses.render),
        "Reports": ("▤", reports.render),
        "Settings": ("⚙", settings_page.render),
}

selected = render_sidebar(PAGES, demo_mode=False, business=business)
render_topbar(selected, business)
PAGES[selected][1](config, business)
