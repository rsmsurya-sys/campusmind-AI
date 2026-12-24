# CampusMind AI
### Intelligent Agentic RAG-Based College Helpdesk — Mahendra College of Engineering (MCE)

**CampusMind AI** is a complete, working, AWS-deployable B.Tech AI & Data Science college helpdesk chatbot built for **Mahendra College of Engineering (MCE)** with **FastAPI**, **LangChain**, **Sentence Transformers**, **ChromaDB**, **Hybrid Search (BM25 + Vector Search)**, **SQLite**, and a clean blue-and-white **HTML/CSS/JavaScript** frontend.

It answers student questions in **English and Tamil (தமிழ்)** strictly from uploaded college PDF documents, shows exact document sources, routes queries across 7 college departments, and falls back gracefully to a **Support Ticket System** whenever information is not found.

---

## Features

- **Student Chat Interface (`frontend/index.html`)** — English & தமிழ் selector, quick sample questions, routed category badge, cited PDF sources with page numbers and relevance scores, RAG pipeline trace, and one-click Support Ticket escalation.
- **Intelligent Agentic RAG Pipeline** —
  `User Query → Query Understanding (Language + Routing) → Hybrid Search (BM25 + ChromaDB Vector + RRF) → Reranking → Relevance Gate → LLM / Grounded Extractive Synthesis → Answer with Sources`
- **Smart Query Routing** — Automatically classifies English & Tamil questions into `Examination`, `Attendance`, `Fees`, `Scholarship`, `Placement`, `Hostel`, or `General enquiry`.
- **Admin Document Upload (`frontend/admin.html`)** — Protected by Admin ID & Password login (`POST /admin/login` issuing a session token stored in `sessionStorage`). Validates PDF extension, MIME type, magic bytes (`%PDF-`), and size limit. Extracts text (`pypdf`), splits into overlapping chunks (`LangChain`), embeds with `paraphrase-multilingual-MiniLM-L12-v2`, stores vectors in persistent **ChromaDB**, and optionally mirrors PDFs to **Amazon S3**.
- **Support Ticket System (`frontend/tickets.html`)** — Students raise tickets (`CM-YYYY-XXXXXX`) and track status; admins filter tickets, update statuses (`Open`, `In Progress`, `Resolved`, `Closed`), and post staff responses (persisted in **SQLite**).
- **Configurable LLM Provider** — Set `LLM_PROVIDER` in `backend/.env` to:
  - `extractive` *(default, zero API keys required)* — Strictly grounded extractive synthesis directly from retrieved PDF sentences. Never hallucinates.
  - `openai` — Uses `OPENAI_API_KEY` and `LLM_MODEL` (e.g., `gpt-4o-mini`).
  - `gemini` — Uses `GEMINI_API_KEY` and `LLM_MODEL` (e.g., `gemini-2.0-flash`).
  - `ollama` — Uses local Ollama server (`OLLAMA_BASE_URL`).
- **AWS-Ready Deployment (`deployment/`)** — Amazon EC2, S3, CloudFront, IAM Role (no hardcoded AWS keys), and CloudWatch monitoring guide.

---

## Folder Structure

```text
CampusMind AI/
├── frontend/
│   ├── index.html          # Student Chat Interface
│   ├── admin.html          # Admin Document Upload Page
│   ├── tickets.html        # Support Ticket & Admin Viewer Page
│   ├── css/styles.css      # Blue & white responsive theme
│   └── js/                 # config.js, chat.js, admin.js, tickets.js
├── backend/
│   ├── app/
│   │   ├── main.py         # FastAPI entry point + /health
│   │   ├── config.py       # Pydantic settings loader (.env)
│   │   ├── models.py       # Request/response Pydantic models
│   │   ├── security.py     # Admin API key verification
│   │   ├── routes/         # chat.py, upload.py, tickets.py
│   │   ├── services/       # rag_service.py, embedding_service.py,
│   │   │                   # search_service.py, routing_service.py,
│   │   │                   # llm_service.py, storage_service.py
│   │   └── database/db.py  # SQLite persistence layer
│   ├── uploads/            # Local uploaded PDFs
│   ├── data/               # Persistent SQLite DB + ChromaDB vectors
│   ├── seed_knowledge_base.py
│   ├── requirements.txt
│   └── .env.example
├── knowledge_base/         # 7 fictional sample college PDFs + generator
├── deployment/             # AWS EC2/S3/CloudFront/IAM/CloudWatch guide & scripts
├── tests/test_api.py       # Automated end-to-end API & RAG tests
├── README.md
└── .gitignore
```

---

## Quick Start (Local Development)

### 1. Generate Sample College PDFs *(already included)*
```powershell
backend\.venv\Scripts\python.exe knowledge_base\generate_sample_pdfs.py
```

### 2. Configure Backend Environment
```powershell
Copy-Item backend\.env.example backend\.env
```
*(Edit `backend/.env` if you want to change `ADMIN_API_KEY` or enable `openai`, `gemini`, or `ollama`.)*

### 3. Install Dependencies (Python 3.11 recommended)
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
```

### 4. Seed the Knowledge Base into ChromaDB & SQLite
```powershell
cd backend
.\.venv\Scripts\python.exe seed_knowledge_base.py
```
*(First run downloads `paraphrase-multilingual-MiniLM-L12-v2` ~420 MB for English + Tamil embeddings.)*

### 5. Start the FastAPI Backend
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```
- API Docs (Swagger): `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

### 6. Start the Frontend (in a second terminal)
```powershell
cd frontend
python -m http.server 5500
```
Open: `http://127.0.0.1:5500/index.html`

- Default Admin Login (configured in `backend/.env` — change before production deployment):
  - **Admin ID:** `admin`
  - **Password:** `MCE`

---

## API Endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Health check, DB status, indexed PDF/chunk counts, open tickets |
| `POST` | `/chat` | Public | Run full RAG pipeline (supports `language`: `auto`, `en`, `ta`) |
| `POST` | `/upload` | `X-Admin-Key` | Upload & index a college PDF (max 10 MB, PDF validation) |
| `GET` | `/documents` | `X-Admin-Key` | List all indexed documents |
| `DELETE` | `/documents/{doc_id}` | `X-Admin-Key` | Remove document from SQLite, ChromaDB, disk, and S3 |
| `POST` | `/tickets` | Public | Create a new support ticket and return unique Ticket ID |
| `GET` | `/tickets/{ticket_id}` | Public | Check ticket status & staff reply by Ticket ID |
| `GET` | `/tickets` | `X-Admin-Key` | List/filter all support tickets (admin viewer) |
| `PATCH` | `/tickets/{ticket_id}` | `X-Admin-Key` | Update ticket status and staff response |

---

## Testing

With the backend running locally on port `8000`:
```powershell
backend\.venv\Scripts\python.exe tests\test_api.py
```

The test suite verifies:
- `/health` readiness and indexed chunk count
- Admin auth enforcement (`401` on missing/wrong key)
- PDF validation (rejects `.txt` and fake PDF headers)
- English Examination & Attendance grounded RAG answers with sources
- Tamil auto-detection & cross-lingual retrieval
- Out-of-scope hallucination gate (`found=False`, `suggest_ticket=True`)
- Full Support Ticket lifecycle (`POST` → `GET` → admin list → `PATCH`)
- Real PDF upload + ChromaDB indexing + delete cleanup

---

## AWS Deployment (AWS Only)

See [deployment/aws_deployment_guide.md](deployment/aws_deployment_guide.md) for the complete step-by-step setup covering:
- **Amazon S3** (frontend hosting + private PDF storage)
- **Amazon CloudFront** (HTTPS frontend delivery with OAC)
- **Amazon EC2** (FastAPI + Uvicorn + systemd + Nginx)
- **IAM Role** (least privilege, no hardcoded credentials)
- **Amazon CloudWatch** (logs & monitoring alarms)
- Monthly cost breakdown (Free Tier vs paid)

---

## Security & Academic Ethics

- PDF uploads validate file extension, MIME type, `%PDF-` header bytes, and size limits.
- Admin routes require `X-Admin-Key` verified with constant-time comparison (`secrets.compare_digest`).
- No API keys or AWS credentials exist in `frontend/`.
- All sample PDFs and test data are branded for **Mahendra College of Engineering (MCE)** as demonstration data — zero real student personal data.
- Official requests (condonation, fee extensions, outpasses, scholarships) are **never automatically approved**.
#   c a m p u s m i n d - A I  
 