import streamlit as st
import requests
import pandas as pd

API_BASE_URL = "http://localhost:8000"

st.title("🛠️ Admin Panel")

if not st.session_state.get("token"):
    st.warning("Please log in from the main page first.")
    st.stop()

if st.session_state.get("user", {}).get("role") != "admin":
    st.error("This page is restricted to administrators.")
    st.stop()

headers = {"Authorization": f"Bearer {st.session_state.token}"}

st.subheader("System Statistics")
stats_resp = requests.get(f"{API_BASE_URL}/admin/stats", headers=headers)
if stats_resp.status_code == 200:
    stats = stats_resp.json()
    cols = st.columns(len(stats))
    for col, (label, value) in zip(cols, stats.items()):
        col.metric(label.replace("_", " ").title(), value)

st.divider()
st.subheader("User Management")
users_resp = requests.get(f"{API_BASE_URL}/admin/users", headers=headers)
if users_resp.status_code == 200:
    users = users_resp.json()
    st.dataframe(pd.DataFrame(users), use_container_width=True)

    user_id_to_toggle = st.number_input("User ID to activate/deactivate", min_value=1, step=1)
    if st.button("Toggle Active Status"):
        toggle_resp = requests.patch(
            f"{API_BASE_URL}/admin/users/{int(user_id_to_toggle)}/toggle-active", headers=headers
        )
        if toggle_resp.status_code == 200:
            st.success(f"Updated user {user_id_to_toggle}")
            st.rerun()
        else:
            st.error(toggle_resp.json().get("detail", "Failed"))

st.divider()
st.subheader("All Documents (Platform-Wide)")
docs_resp = requests.get(f"{API_BASE_URL}/admin/documents", headers=headers)
if docs_resp.status_code == 200:
    st.dataframe(pd.DataFrame(docs_resp.json()), use_container_width=True)
