import streamlit as st
import requests

API_BASE_URL = "http://localhost:8000"

st.title("📄 Upload & Analyze")

if not st.session_state.get("token"):
    st.warning("Please log in from the main page first.")
    st.stop()


def auth_headers():
    return {"Authorization": f"Bearer {st.session_state.token}"}


uploaded_file = st.file_uploader("Upload a contract (PDF, DOCX, or TXT)", type=["pdf", "docx", "txt"])

if uploaded_file and st.button("Upload"):
    files = {"file": (uploaded_file.name, uploaded_file.getvalue())}
    resp = requests.post(f"{API_BASE_URL}/documents/upload", headers=auth_headers(), files=files)
    if resp.status_code == 201:
        doc = resp.json()
        st.success(f"Uploaded: {doc['filename']} (ID {doc['id']})")
        st.session_state["last_uploaded_id"] = doc["id"]
    else:
        st.error(resp.json().get("detail", "Upload failed"))

st.divider()
st.subheader("Your Documents")

docs_resp = requests.get(f"{API_BASE_URL}/documents", headers=auth_headers())
if docs_resp.status_code == 200:
    documents = docs_resp.json()
    if not documents:
        st.info("No documents uploaded yet.")
    for doc in documents:
        with st.expander(f"{doc['filename']}  —  status: {doc['status']}"):
            col1, col2 = st.columns([1, 1])
            with col1:
                if st.button("Run AI Analysis", key=f"analyze_{doc['id']}"):
                    with st.spinner("Running AI analysis... this can take 10-30 seconds"):
                        run_resp = requests.post(
                            f"{API_BASE_URL}/analysis/{doc['id']}/run", headers=auth_headers()
                        )
                    if run_resp.status_code == 200:
                        st.success("Analysis complete!")
                        st.json(run_resp.json())
                    else:
                        st.error(run_resp.json().get("detail", "Analysis failed"))
            with col2:
                if st.button("View Existing Analysis", key=f"view_{doc['id']}"):
                    view_resp = requests.get(f"{API_BASE_URL}/analysis/{doc['id']}", headers=auth_headers())
                    if view_resp.status_code == 200:
                        st.json(view_resp.json())
                    else:
                        st.info("No analysis yet — run AI Analysis first.")
