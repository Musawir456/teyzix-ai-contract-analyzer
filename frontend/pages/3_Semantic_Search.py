import streamlit as st
import requests

API_BASE_URL = "http://localhost:8000"

st.title("🔍 Semantic Search")
st.caption('Try natural language queries like "show payment terms" or "find confidentiality clauses"')

if not st.session_state.get("token"):
    st.warning("Please log in from the main page first.")
    st.stop()

headers = {"Authorization": f"Bearer {st.session_state.token}"}

query = st.text_input("Ask a question about your documents")
top_k = st.slider("Number of results", 1, 10, 5)

if st.button("Search") and query:
    resp = requests.post(
        f"{API_BASE_URL}/search",
        headers=headers,
        json={"query": query, "top_k": top_k},
    )
    if resp.status_code == 200:
        results = resp.json()
        if not results:
            st.info("No matches found. Make sure you've run AI Analysis on at least one document "
                     "(analysis indexes the document for search).")
        for r in results:
            with st.container(border=True):
                st.markdown(f"**{r['filename']}** — relevance {r['relevance_score']:.2f}")
                st.write(r["snippet"])
    else:
        st.error(resp.json().get("detail", "Search failed"))
