
import streamlit as st
from supabase import create_client, ClientOptions


def get_client():
    if "supabase_client" not in st.session_state:
        st.session_state.supabase_client = create_client(
            st.secrets["SUPABASE_URL"],
            st.secrets["SUPABASE_KEY"],
            options=ClientOptions(
                auto_refresh_token=True,
                persist_session=False
            )
        )

    return st.session_state.supabase_client


def get_user():
    client = get_client()

    try:
        session = client.auth.get_session()

        if session is None:
            return None

        response = client.auth.get_user()
        return response.user

    except Exception:
        return None


def login(email, password):
    client = get_client()

    return client.auth.sign_in_with_password({
        "email": email.strip(),
        "password": password
    })


def register(email, password):
    client = get_client()

    return client.auth.sign_up({
        "email": email.strip(),
        "password": password
    })


def logout():
    client = get_client()

    try:
        client.auth.sign_out()
    finally:
        st.session_state.clear()


def show_authentication(auth_available=True):
    st.title("Open Creative Workflow AI")
    st.caption("Secure Creative Workspace")

    st.caption("Try the fictional guest workspace without an account, or sign in to keep your own records.")
    if not auth_available:
        st.info("Private workspace configuration is unavailable. The guest demo works without database credentials. See the README setup guide to enable sign-in.")
        if st.button("Continue as Guest"):
            st.session_state.clear()
            st.session_state.guest_mode = True
            st.rerun()
        return

    login_tab, signup_tab = st.tabs([
        "Login",
        "Create Account"
    ])

    with login_tab:
        with st.form("login_form"):
            email = st.text_input("Email address")

            password = st.text_input(
                "Password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Sign In"
            )

            if submitted:
                if not email or not password:
                    st.warning(
                        "Enter your email and password."
                    )
                else:
                    try:
                        login(email, password)
                        st.rerun()
                    except Exception:
                        st.error(
                            "Unable to sign in. Check your "
                            "credentials and email verification."
                        )

    with signup_tab:
        with st.form("signup_form"):
            email = st.text_input("Email address")

            password = st.text_input(
                "Create password",
                type="password"
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password"
            )

            submitted = st.form_submit_button(
                "Create Account"
            )

            if submitted:
                if not email:
                    st.warning("Enter your email address.")

                elif len(password) < 8:
                    st.warning(
                        "Use at least 8 characters."
                    )

                elif password != confirm_password:
                    st.warning(
                        "Passwords do not match."
                    )

                else:
                    try:
                        response = register(
                            email, password
                        )

                        if response.session:
                            st.rerun()

                        st.success(
                            "Check your email for "
                            "verification instructions, "
                            "if registration was accepted."
                        )

                    except Exception:
                        st.error(
                            "Registration could not be "
                            "completed. Please try again."
                        )

    st.divider()

    if st.button("Continue as Guest"):
        st.session_state.clear()
        st.session_state.guest_mode = True
        st.rerun()
