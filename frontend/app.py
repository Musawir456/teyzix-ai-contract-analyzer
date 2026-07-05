"""
Teyzix AI Contract & Legal Document Risk Analyzer - Frontend
--------------------------------------------------------------
Streamlit app that talks to the FastAPI backend. Run backend first:
    uvicorn app.main:app --reload --port 8000
Then run this:
    streamlit run frontend/app.py
"""
import streamlit as st
import requests

API_BASE_URL = "http://localhost:8000"

st.set_page_config(page_title="Teyzix AI Contract Risk Analyzer", page_icon="⚖️", layout="wide")

if "token" not in st.session_state:
    st.session_state.token = None
if "user" not in st.session_state:
    st.session_state.user = None


def auth_headers():
    return {"Authorization": f"Bearer {st.session_state.token}"}


def api_get(path, **kwargs):
    return requests.get(f"{API_BASE_URL}{path}", headers=auth_headers(), **kwargs)


def api_post(path, **kwargs):
    return requests.post(f"{API_BASE_URL}{path}", headers=auth_headers(), **kwargs)


st.title("⚖️ AI-Powered Contract & Legal Document Risk Analyzer")
st.caption("Teyzix Core Internship — Task AI-3")

if st.session_state.token is None:
    tab_login, tab_register = st.tabs(["Login", "Register"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login")
            if submitted:
                resp = requests.post(
                    f"{API_BASE_URL}/auth/login",
                    data={"username": email, "password": password},
                )
                if resp.status_code == 200:
                    st.session_state.token = resp.json()["access_token"]
                    profile = requests.get(f"{API_BASE_URL}/auth/me", headers=auth_headers())
                    st.session_state.user = profile.json()
                    st.rerun()
                else:
                    st.error(resp.json().get("detail", "Login failed"))

    with tab_register:
        with st.form("register_form"):
            full_name = st.text_input("Full name")
            reg_email = st.text_input("Email", key="reg_email")
            reg_password = st.text_input("Password", type="password", key="reg_password")
            submitted = st.form_submit_button("Create account")
            if submitted:
                resp = requests.post(
                    f"{API_BASE_URL}/auth/register",
                    json={"full_name": full_name, "email": reg_email, "password": reg_password},
                )
                if resp.status_code == 201:
                    st.success("Account created! Please log in from the Login tab.")
                else:
                    st.error(resp.json().get("detail", "Registration failed"))

    st.info("👈 Use the sidebar pages (Upload, Dashboard, Search, Reports, Admin) after logging in.")
else:
    st.success(f"Logged in as **{st.session_state.user['full_name']}** ({st.session_state.user['role']})")
    st.write("Use the pages in the left sidebar to upload documents, view your dashboard, "
             "run semantic search, and download reports.")
    if st.button("Logout"):
        st.session_state.token = None
        st.session_state.user = None
        st.rerun()
