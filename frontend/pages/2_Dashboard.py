import streamlit as st
import requests
import pandas as pd

API_BASE_URL = "http://localhost:8000"

st.title("📊 AI Insights Dashboard")

if not st.session_state.get("token"):
    st.warning("Please log in from the main page first.")
    st.stop()

headers = {"Authorization": f"Bearer {st.session_state.token}"}
resp = requests.get(f"{API_BASE_URL}/dashboard", headers=headers)

if resp.status_code != 200:
    st.error("Could not load dashboard data.")
    st.stop()

data = resp.json()

col1, col2, col3 = st.columns(3)
col1.metric("Total Documents", data["total_documents"])
col2.metric("Average Risk Score", f"{data['average_risk_score']:.1f} / 100")
col3.metric("High-Risk Documents", data["high_risk_documents"])

st.divider()
st.subheader("Frequently Detected Risks")
if data["frequently_detected_risks"]:
    df = pd.DataFrame(data["frequently_detected_risks"])
    st.bar_chart(df.set_index("category"))
else:
    st.info("No risk findings yet — analyze some documents first.")

st.divider()
st.subheader("Recent Activity")
if data["recent_activity"]:
    st.dataframe(pd.DataFrame(data["recent_activity"]), use_container_width=True)
else:
    st.info("No documents uploaded yet.")
