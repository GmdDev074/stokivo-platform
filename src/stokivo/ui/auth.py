import httpx
import streamlit as st

from stokivo.services.auth import sign_in, sign_up
from stokivo.services.session_persistence import persist_session_cookie


def render_authentication(client, settings, cookies=None) -> None:
    email_confirmation_enabled = _email_confirmation_enabled(
        settings.supabase_url, settings.supabase_anon_key
    )
    if not settings.session_persistence_ready:
        st.info("Your sign-in will work, but it will not survive a browser refresh until the auth cookie secret is configured.")

    # Keep the complete authentication experience inside a constrained card.
    with st.container(key="auth-page"):
        st.markdown(
            """
            <div class="auth-brand">stokivo<span>.</span></div>
            <div class="auth-eyebrow">YOUR BUSINESS WORKSPACE</div>
            <h1 class="auth-title">Run your business with clarity.</h1>
            <p class="auth-description">Sign in to continue, or create an account to set up your workspace.</p>
            """,
            unsafe_allow_html=True,
        )

        login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

        with login_tab:
            with st.form("stokivo_sign_in", clear_on_submit=False):
                email = st.text_input(
                    "Email address",
                    placeholder="you@example.com",
                    key="auth_login_email",
                )
                password = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Enter your password",
                    key="auth_login_password",
                )
                submitted = st.form_submit_button(
                    "Sign in", type="primary", use_container_width=True
                )
            if submitted:
                if not email.strip() or not password:
                    st.error("Enter your email address and password.")
                else:
                    try:
                        with st.spinner("Signing you in..."):
                            response = sign_in(client, email, password)
                        if getattr(response, "session", None) is None:
                            st.error("Sign-in did not return an active session. Please try again.")
                        else:
                            if cookies is not None and settings.session_persistence_ready:
                                try:
                                    persist_session_cookie(client, cookies, settings.auth_cookie_secret)
                                except Exception:
                                    st.warning("You are signed in, but this browser could not save the session.")
                            st.rerun()
                    except Exception as exc:
                        st.error(_auth_error(exc))

        with signup_tab:
            with st.form("stokivo_sign_up", clear_on_submit=False):
                full_name = st.text_input(
                    "Full name",
                    placeholder="Your name",
                    key="auth_signup_name",
                )
                email = st.text_input(
                    "Email address",
                    placeholder="you@example.com",
                    key="auth_signup_email",
                )
                password = st.text_input(
                    "Create password",
                    type="password",
                    placeholder="At least 8 characters",
                    key="auth_signup_password",
                )
                st.caption("Use at least 8 characters.")
                if email_confirmation_enabled is True:
                    st.caption("You can sign in after confirming your email.")
                submitted = st.form_submit_button(
                    "Create account", type="primary", use_container_width=True
                )
            if submitted:
                if not full_name.strip() or not email.strip() or not password:
                    st.error("Complete all fields to create your account.")
                elif len(password) < 8:
                    st.error("Use a password with at least 8 characters.")
                else:
                    try:
                        with st.spinner("Creating your account..."):
                            response = sign_up(client, full_name, email, password)
                        if getattr(response, "session", None) is not None:
                            if cookies is not None and settings.session_persistence_ready:
                                try:
                                    persist_session_cookie(client, cookies, settings.auth_cookie_secret)
                                except Exception:
                                    st.warning("Your account is ready, but this browser could not save the session.")
                            st.success("Your account is ready.")
                            st.rerun()
                        else:
                            st.success(
                                "Account created. Check your email to confirm your address, "
                                "then return here and sign in."
                            )
                    except Exception as exc:
                        st.error(_auth_error(exc))




@st.cache_data(ttl=300, show_spinner=False)
def _email_confirmation_enabled(supabase_url: str, anon_key: str) -> bool | None:
    """Read the public Supabase Auth setting; None means it could not be verified."""
    try:
        response = httpx.get(
            f"{supabase_url.rstrip('/')}/auth/v1/settings",
            headers={"apikey": anon_key},
            timeout=5.0,
        )
        response.raise_for_status()
        settings = response.json()
        auto_confirm = settings.get("mailer_autoconfirm")
        return not auto_confirm if isinstance(auto_confirm, bool) else None
    except (httpx.HTTPError, ValueError, AttributeError):
        return None


def _auth_error(exc: Exception) -> str:
    message = str(exc).strip()
    if not message:
        return "Authentication failed. Please try again."
    # Never surface request headers, tokens, or raw response payloads in the UI.
    return message.splitlines()[0][:240]
