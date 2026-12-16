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
from stokivo.services.session_persistence import persist_session_cookie, restore_session_from_cookie
from stokivo.ui.auth import render_authentication
from stokivo.ui.components import render_sidebar, render_topbar
from stokivo.ui.styles import load_styles
from stokivo.ui.workspace import render_workspace_gate
from stokivo.pages import dashboard, expenses, inventory, platform_admin, reports, sales, settings as settings_page
from streamlit_cookies_controller import CookieController

load_styles()
config = get_settings()
cookies = CookieController(key="stokivo_auth_cookie_controller")

if not config.session_persistence_ready:
    st.warning(
        "Persistent sign-in is not configured. Add [auth].cookie_secret "
        "with a random secret of at least 32 characters in Streamlit Secrets."
    )

if not config.supabase_ready:
    st.error("Supabase is not configured.")
    st.info("Add the project URL and publishable key under Streamlit Cloud → Settings → Secrets.")
    st.stop()

client = get_supabase(config)
if client is None:
    st.error("Could not initialize the Supabase connection.")
    st.stop()

if config.session_persistence_ready and not st.session_state.get("_stokivo_session_restore_checked"):
    # CookieController's browser component can return its initial empty value before
    # the browser cookie snapshot arrives. Only mark restoration complete once a
    # cookie is actually present, so the next component-driven rerun can restore it.
    saved_cookie = cookies.get("stokivo_auth_session")
    if saved_cookie:
        try:
            restore_session_from_cookie(client, cookies, config.auth_cookie_secret)
            st.session_state["_stokivo_session_restore_checked"] = True
        except Exception:
            st.error(
                "We could not restore your saved session because the authentication service "
                "is temporarily unavailable. Refresh the page and try again."
            )
            st.stop()

try:
    user = current_user(client)
except Exception:
    user = None

if user is None:
    render_authentication(client, config, cookies)
    st.stop()

if config.session_persistence_ready:
    try:
        # Persist any refreshed/rotated token pair before doing further data requests.
        persist_session_cookie(client, cookies, config.auth_cookie_secret)
    except Exception:
        st.warning("Your session is active, but its browser persistence could not be updated.")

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
            sign_out(client, cookies)
            st.rerun()
    platform_admin.render(client, user)
    st.stop()

with st.sidebar:
    st.markdown("**Signed in**")
    st.caption(getattr(user, "email", "") or "Authenticated account")
    if st.button("Sign out", use_container_width=True, key="workspace_sign_out"):
        try:
            sign_out(client, cookies)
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
