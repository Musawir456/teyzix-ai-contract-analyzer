# ⚖️ AI-Powered Contract & Legal Document Risk Analyzer

**Teyzix Core Internship (June Batch) — Task ID: AI-3**

A production-style AI system that analyzes contracts and legal documents,
extracts key clauses, detects risks with confidence scores, generates
executive summaries, and answers natural-language questions about the
document — built with FastAPI, an LLM abstraction layer, and Streamlit.

---

## ✨ Features Implemented

| Category | What's included |
|---|---|
| Auth | Register/login (JWT), role-based access (admin/user), first user auto-promoted to admin |
| Upload | PDF / DOCX / TXT upload with validation (type + size) |
| AI Analysis | Contract type, parties, dates, payment/renewal/confidentiality/termination clauses, responsibilities |
| Risk Detection | Missing clauses, high-risk conditions, ambiguous statements, unusual payment terms, legal red flags — each with severity + confidence score + explanation |
| Summarization | Executive summary, key obligations, important dates/clauses, recommended actions |
| Semantic Search | Natural-language queries over your documents via embeddings + ChromaDB |
| Dashboard | Total documents, average risk score, high-risk count, frequent risk categories, recent activity |
| Reports | Export risk assessment as PDF and DOCX |
| Document History | Full record of uploads, statuses, and analyses in the database |
| Admin Panel | User management, platform-wide stats, all-documents view |

## 🧠 AI Architecture

- **LLM abstraction layer** (`services/llm_service.py`) supports **Gemini** (free tier), **OpenAI**, or **Ollama** (fully local) — switch providers via one `.env` variable, no code changes.
- **Prompt engineering**: a single structured-output prompt (`services/analysis_service.py`) instructs the model to return strict JSON covering clause extraction, risk findings, and summarization together — fast and consistent.
- **Semantic search**: documents are chunked and embedded locally with `sentence-transformers` (no API cost) and stored in **ChromaDB** for retrieval.
- **Explainability**: every risk finding includes a plain-English explanation and a 0–1 confidence score, not just a label.

## 🗂️ Project Structure

```
teyzix-contract-analyzer/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app entrypoint
│   │   ├── config.py                # Settings from .env
│   │   ├── database.py              # SQLAlchemy engine/session
│   │   ├── models.py                 # DB models (User, Document, Analysis, RiskFinding)
│   │   ├── schemas.py                # Pydantic request/response schemas
│   │   ├── dependencies.py           # Auth dependencies (current user, admin check)
│   │   ├── routers/                  # auth, documents, analysis, search, dashboard, reports, admin
│   │   ├── services/                 # llm_service, document_parser, analysis_service,
│   │   │                             #   semantic_search_service, report_service
│   │   └── utils/                    # security (JWT/hashing), file_validation
│   ├── requirements.txt
│   └── .env.example
├── frontend/                         # Streamlit UI
│   ├── app.py                        # Login/Register landing page
│   ├── pages/
│   │   ├── 1_Upload_and_Analyze.py
│   │   ├── 2_Dashboard.py
│   │   ├── 3_Semantic_Search.py
│   │   ├── 4_Reports.py
│   │   └── 5_Admin_Panel.py
│   └── requirements.txt
└── sample_documents/                 # Test contracts (NDA + Service Agreement w/ intentional risks)
```

## 🚀 Setup Instructions

### 1. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env: set LLM_PROVIDER and the matching API key
#   - Gemini (recommended, free): get a key at https://aistudio.google.com/apikey
#   - OpenAI: set OPENAI_API_KEY
#   - Ollama: run `ollama serve` locally, no key needed

uvicorn app.main:app --reload --port 8000
```

Backend docs available at `http://localhost:8000/docs` (Swagger UI).

### 2. Frontend

In a second terminal:

```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`, register an account (the **first account created
becomes an admin automatically**), then log in.

### 3. Try it out

1. Go to **Upload & Analyze**, upload a file from `sample_documents/`.
2. Click **Run AI Analysis** — the AI extracts clauses, scores risk, and summarizes.
3. Check the **Dashboard** for aggregate insights.
4. Try **Semantic Search** with a query like *"show payment terms"*.
5. Download a **Report** (PDF/DOCX) of the analysis.
6. If logged in as admin, check the **Admin Panel**.

## 🔒 Security Notes

- Passwords are hashed with bcrypt (never stored in plaintext).
- JWT tokens expire after 60 minutes by default (configurable).
- Uploaded files are stored under UUID-based filenames to prevent path traversal / collisions.
- File type and size are validated before processing.

## 🧩 Bonus Features — Suggested Next Steps

The scaffold is structured to make these straightforward to add:
- **OCR for scanned PDFs** — plug into `services/document_parser.py` (there's already a hook/error message pointing here) using `pytesseract` + `pdf2image`.
- **RAG-based Q&A** — the semantic search chunks are already embedded; add an LLM call on top of `semantic_search_service.search()` results to generate direct answers instead of raw snippets.
- **Docker deployment** — add a `Dockerfile` per service + `docker-compose.yml` wiring backend, frontend, and a volume for the SQLite DB / vector store.
- **AI Compliance Score / Clause Comparison** — extend `analysis_service.py`'s prompt schema with an additional field and a second endpoint for comparing two analyses.

## 📌 Notes on AI Models Used

- Default provider: **Google Gemini `gemini-1.5-flash`** (free tier, generous rate limits — good fit for an internship budget).
- Alternatives are pre-wired: OpenAI (`gpt-4o-mini`) and Ollama (any local model, e.g. `llama3.1`) for a fully offline/no-cost option.
- Embeddings for semantic search: `all-MiniLM-L6-v2` (local, via `sentence-transformers` — no API cost).

## 📸 Screenshots

_Add screenshots of the running app here before submission (Upload page, Dashboard, Risk Report, Admin Panel) as required by the submission guidelines._

---
Built for the **Teyzix Core Internship Program** — Task AI-3.
