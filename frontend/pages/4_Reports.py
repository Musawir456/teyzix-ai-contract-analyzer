import streamlit as st
import requests

API_BASE_URL = "http://localhost:8000"

st.title("📑 Reports")

if not st.session_state.get("token"):
    st.warning("Please log in from the main page first.")
    st.stop()

headers = {"Authorization": f"Bearer {st.session_state.token}"}
docs_resp = requests.get(f"{API_BASE_URL}/documents", headers=headers)

if docs_resp.status_code == 200:
    documents = [d for d in docs_resp.json() if d["status"] == "analyzed"]
    if not documents:
        st.info("No analyzed documents yet. Upload and analyze a document first.")
    for doc in documents:
        with st.container(border=True):
            st.write(f"**{doc['filename']}**")
            col1, col2 = st.columns(2)
            with col1:
                pdf_resp = requests.get(f"{API_BASE_URL}/reports/{doc['id']}/pdf", headers=headers)
                if pdf_resp.status_code == 200:
                    st.download_button(
                        "⬇️ Download PDF Report", data=pdf_resp.content,
                        file_name=f"Risk_Report_{doc['filename']}.pdf", mime="application/pdf",
                        key=f"pdf_{doc['id']}"
                    )
            with col2:
                docx_resp = requests.get(f"{API_BASE_URL}/reports/{doc['id']}/docx", headers=headers)
                if docx_resp.status_code == 200:
                    st.download_button(
                        "⬇️ Download DOCX Report", data=docx_resp.content,
                        file_name=f"Risk_Report_{doc['filename']}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        key=f"docx_{doc['id']}"
                    )
