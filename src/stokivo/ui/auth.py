import streamlit as st

from stokivo.services.auth import sign_in, sign_up


def render_authentication(client) -> None:
    st.markdown(
        """
        <div class="auth-shell">
          <div class="eyebrow">STOKIVO ACCOUNT</div>
          <h1>Welcome to a clearer way to run your business.</h1>
          <p>Sign in to your workspace or create an account to get started.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

    with login_tab:
        with st.form("stokivo_sign_in", clear_on_submit=False):
            email = st.text_input("Email address", key="auth_login_email")
            password = st.text_input(
                "Password", type="password", key="auth_login_password"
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
                        st.rerun()
                except Exception as exc:
                    st.error(_auth_error(exc))

    with signup_tab:
        with st.form("stokivo_sign_up", clear_on_submit=False):
            full_name = st.text_input("Full name", key="auth_signup_name")
            email = st.text_input("Email address", key="auth_signup_email")
            password = st.text_input(
                "Password", type="password", key="auth_signup_password"
            )
            confirm = st.text_input(
                "Confirm password", type="password", key="auth_signup_confirm"
            )
            submitted = st.form_submit_button(
                "Create account", type="primary", use_container_width=True
            )
        if submitted:
            if not full_name.strip() or not email.strip() or not password:
                st.error("Complete all fields to create your account.")
            elif len(password) < 8:
                st.error("Use a password with at least 8 characters.")
            elif password != confirm:
                st.error("The passwords do not match.")
            else:
                try:
                    with st.spinner("Creating your account..."):
                        response = sign_up(client, full_name, email, password)
                    if getattr(response, "session", None) is not None:
                        st.success("Your account is ready.")
                        st.rerun()
                    else:
                        st.success(
                            "Account created. Check your email to confirm your address, "
                            "then return here and sign in."
                        )
                except Exception as exc:
                    st.error(_auth_error(exc))


def _auth_error(exc: Exception) -> str:
    message = str(exc).strip()
    if not message:
        return "Authentication failed. Please try again."
    # Never surface request headers, tokens, or raw response payloads in the UI.
    safe_message = message.splitlines()[0][:240]
    return safe_message
