<div align="center">

# CampusMind AI

### Intelligent Agentic RAG-Based College Helpdesk
**Mahendra College of Engineering (MCE) &middot; B.Tech AI &amp; Data Science Project**

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector%20Store-1D4ED8)](https://www.trychroma.com/)
[![LangChain](https://img.shields.io/badge/LangChain-RAG%20Pipeline-0F2554)](https://www.langchain.com/)
[![AWS](https://img.shields.io/badge/Cloud-AWS%20Only-FF9900?logo=amazonaws&logoColor=white)](deployment/aws_deployment_guide.md)
[![Multilingual](https://img.shields.io/badge/Languages-English%20%7C%20%E0%AE%A4%E0%AE%AE%E0%AE%BF%E0%AE%B4%E0%AF%8D-2563EB)](#features)

An enterprise-style, citation-grounded college helpdesk chatbot that answers student questions in **English and Tamil (தமிழ்)** directly from uploaded college PDF documents using **Hybrid Retrieval-Augmented Generation (BM25 + Vector Search + Reranking)** — deployed strictly on **Amazon Web Services (AWS)**.

[Quick Start](#-quick-start-local) &middot; [Architecture](#-architecture) &middot; [API Reference](#-api-reference) &middot; [AWS Deployment](#-aws-deployment-aws-only) &middot; [Testing](#-testing)

</div>

---

## Overview

Traditional college FAQ chatbots rely on rigid, hardcoded question-answer pairs that go stale quickly and hallucinate unsupported details. **CampusMind AI** replaces static FAQs with a live **Agentic RAG pipeline** over official PDF circulars, examination timetables, fee structures, scholarship guides, placement rules, and hostel handbooks.

If reliable information is not found in the indexed college documents, CampusMind AI **never guesses** — it transparently notifies the student and escalates the query to a tracked **Support Ticket System**.

---

## Features

| Capability | Description |
| --- | --- |
| **Student Chat Workspace** | Clean blue-and-white responsive UI with quick-start prompts, source reference cards with match bars, copy/feedback actions, and an expandable RAG pipeline trace. |
| **Hybrid RAG Pipeline** | Combines **BM25** lexical search + **ChromaDB** dense vector search via **Reciprocal Rank Fusion (RRF)** and multi-signal reranking (optional Cross-Encoder). |
| **Smart Query Routing** | Automatically routes English and Tamil queries into `Examination`, `Attendance`, `Fees`, `Scholarship`, `Placement`, `Hostel`, or `General enquiry`, with automatic global fallback. |
| **Multilingual (EN / தமிழ்)** | Auto-detects Tamil script (`U+0B80–U+0BFF`), applies cross-lingual embeddings (`paraphrase-multilingual-MiniLM-L12-v2`), and supports bilingual responses. |
| **Admin Knowledge Base Console** | Protected by server-side ID/password login (`POST /admin/login` with SQLite session tokens). Validates PDF extensions, MIME types, `%PDF-` magic bytes, and size limits (10 MB). |
| **Live RAG Analytics** | Real-time admin metrics: answer resolution rate, average relevance match score, query distribution by category, and English vs Tamil usage split. |
| **Support Ticket System** | Generates unique ticket IDs (`CM-YYYY-XXXXXX`), tracks progress via a 4-step student timeline (`Open → In Progress → Resolved → Closed`), and provides a filterable staff management console. |
| **Configurable LLM Provider** | Supports `extractive` *(default, \$0, zero API keys)*, `openai`, `gemini`, and `ollama` via a single `.env` setting. |
| **AWS-Ready Architecture** | Integrates natively with **Amazon EC2**, **Amazon S3** (with SSE-S3 encryption & presigned URLs), **CloudFront**, **IAM Roles**, and **CloudWatch**. |

---

## Architecture

### RAG Query Pipeline

```mermaid
flowchart LR
    Q["Student Query (EN / தமிழ்)"] --> U["Query Understanding & Routing"]
    U --> V["ChromaDB Vector Search"]
    U --> B["BM25 Keyword Search"]
    V --> RRF["Reciprocal Rank Fusion (RRF)"]
    B --> RRF
    RRF --> RR["Reranking (Multi-Signal / Cross-Encoder)"]
    RR --> G{"Relevance Gate"}
    G -- "Pass" --> LLM["LLM / Grounded Extractive Synthesis"]
    LLM --> A["Answer + Cited PDF Sources"]
    G -- "Low Score" --> T["Not Found → Raise Support Ticket"]
```

### AWS Deployment Architecture

```mermaid
flowchart TB
    User["Students & Admin Browser"] -->|HTTPS| CF["Amazon CloudFront (OAC)"]
    CF --> S3W["Amazon S3 (Private Frontend Bucket)"]
    User -->|HTTPS :443| NG["Nginx Reverse Proxy (EC2)"]
    NG --> API["FastAPI / Uvicorn (127.0.0.1:8000)"]
    API --> EBS["Persistent EBS Volume (SQLite + ChromaDB)"]
    API -->|EC2 IAM Role| S3D["Amazon S3 (Private PDF Bucket, SSE-S3)"]
    API --> CW["Amazon CloudWatch (Logs & Alarms)"]
```

---

## Project Structure

```text
campusmind-AI/
├── frontend/                     # Responsive HTML/CSS/JS dashboard
│   ├── index.html                # Student Chat Interface
│   ├── admin.html                # Admin Login, Analytics & PDF Upload Console
│   ├── tickets.html              # Student Ticket Tracker & Staff Ticket Viewer
│   ├── favicon.svg               # CampusMind AI tab icon
│   ├── css/styles.css            # Enterprise blue-and-white design system
│   └── js/                       # config.js, chat.js, admin.js, tickets.js
├── backend/                      # FastAPI + RAG backend
│   ├── app/
│   │   ├── main.py               # Entry point, security headers, health & static serving
│   │   ├── config.py             # Pydantic settings loader (.env)
│   │   ├── models.py             # Request / response schemas
│   │   ├── security.py           # Bearer token & optional API key authentication
│   │   ├── routes/               # auth.py, chat.py, upload.py, tickets.py
│   │   ├── services/             # rag, embedding, search, routing, llm, storage
│   │   └── database/db.py        # SQLite persistence layer
│   ├── uploads/                  # Local staging directory for PDF ingestion
│   ├── seed_knowledge_base.py    # Indexes knowledge_base/*.pdf into ChromaDB + SQLite
│   ├── migrate_local_to_s3.py    # One-command migration of local PDFs to Amazon S3
│   ├── requirements.txt          # Pinned backend dependencies
│   └── .env.example              # Safe environment configuration template
├── knowledge_base/               # 7 MCE sample PDFs + generator script
├── deployment/                   # AWS EC2, S3, CloudFront, IAM & CloudWatch assets
│   ├── aws_deployment_guide.md   # Complete deployment guide & cost breakdown
│   ├── ec2_setup.sh              # Automated Ubuntu setup script
│   ├── campusmind.service        # systemd unit for Uvicorn
│   ├── nginx_campusmind.conf     # Nginx reverse proxy template
│   └── iam_policy_s3_cw.json     # Least-privilege IAM policy for S3 + CloudWatch
├── tests/test_api.py             # Automated end-to-end API, Auth & RAG tests
├── start_campusmind.bat          # One-click Windows local launcher
├── README.md
└── .gitignore
```

---

## Quick Start (Local)

### Prerequisites
- **Python 3.11 or 3.12** *(recommended for prebuilt `chromadb` & `numpy` wheels)*
- ~1 GB free disk space for PyTorch CPU & the multilingual embedding model (`~420 MB` downloaded once)

### 1. Clone & Configure Environment
```powershell
git clone https://github.com/rsmsurya-sys/campusmind-AI.git
cd campusmind-AI
Copy-Item backend\.env.example backend\.env
```

### 2. Create Virtual Environment & Install Dependencies
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install --upgrade pip
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
```

### 3. Seed the Knowledge Base
```powershell
cd backend
.\.venv\Scripts\python.exe seed_knowledge_base.py
```
This extracts, chunks, embeds, and indexes all **7 sample college PDFs** (**43 chunks**) into ChromaDB and SQLite.

### 4. Launch the Application

**Option A — One-Click Launcher (Windows):**  
Double-click **`start_campusmind.bat`**.

**Option B — Terminal:**
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
```

### Local URLs

| Page | URL |
| --- | --- |
| Student Chat Interface | `http://127.0.0.1:8000` |
| Support Ticket System | `http://127.0.0.1:8000/tickets.html` |
| Admin Portal &amp; Analytics | `http://127.0.0.1:8000/admin.html` |
| Interactive API Docs (Swagger) | `http://127.0.0.1:8000/docs` |
| Service Health Check | `http://127.0.0.1:8000/health` |

> **Default Demo Admin Login** *(configured in `backend/.env` — change before production deployment)*  
> **Admin ID:** `admin` &nbsp;|&nbsp; **Password:** `MCE`

---

## API Reference

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/health` | Public | Health status, DB check, indexed PDF/chunk counts, open tickets |
| `GET` | `/kb/summary` | Public | Non-PII document counts grouped by category |
| `POST` | `/chat` | Public | Full RAG pipeline (`language`: `auto`, `en`, `ta`) |
| `POST` | `/tickets` | Public | Create a support ticket and return unique `CM-YYYY-XXXXXX` ID |
| `GET` | `/tickets/{ticket_id}` | Public | Track ticket status and staff response by ID |
| `POST` | `/admin/login` | Public | Authenticate with Admin ID &amp; password; returns Bearer session token |
| `POST` | `/admin/logout` | Bearer | Revoke the active admin session token |
| `GET` | `/admin/analytics` | Bearer | Anonymized query metrics, resolution rate, category &amp; language breakdown |
| `POST` | `/upload` | Bearer | Validate, store, parse, chunk, and index a PDF into ChromaDB (max 10 MB) |
| `GET` | `/documents` | Bearer | List all indexed documents |
| `GET` | `/documents/{doc_id}/download` | Bearer | Temporary S3 presigned URL (when `USE_S3=true`) or local PDF stream |
| `DELETE` | `/documents/{doc_id}` | Bearer | Delete a document from SQLite, ChromaDB, local disk, and S3 |
| `GET` | `/tickets` | Bearer | List and filter all support tickets (`status`, `category`) |
| `PATCH` | `/tickets/{ticket_id}` | Bearer | Update ticket status and post a staff response |

---

## Configuration

All settings live in `backend/.env` (never committed to Git). Copy from [backend/.env.example](backend/.env.example):

| Variable | Default | Purpose |
| --- | --- | --- |
| `APP_ENV` | `development` | Set to `production` on AWS to enforce strict `CORS_ORIGINS` |
| `ADMIN_USERNAME` / `ADMIN_PASSWORD` | `admin` / `MCE` | Admin Portal login credentials (**change in production!**) |
| `LLM_PROVIDER` | `extractive` | `extractive` (no key needed), `openai`, `gemini`, or `ollama` |
| `LLM_MODEL` | `gpt-4o-mini` | Model identifier for OpenAI, Gemini, or Ollama |
| `EMBEDDING_MODEL` | `paraphrase-multilingual-MiniLM-L12-v2` | Cross-lingual English + Tamil embedding model |
| `MIN_RELEVANCE_SCORE` | `0.32` | Threshold for the zero-hallucination relevance gate |
| `USE_S3` / `S3_BUCKET_NAME` | `false` | Set `true` on EC2 to mirror uploaded PDFs to private S3 |
| `AWS_REGION` | `ap-south-1` | AWS region for S3 and CloudWatch |

---

## Testing

With the backend running locally on `http://127.0.0.1:8000`:

```powershell
.\backend\.venv\Scripts\python.exe tests\test_api.py
```

The suite covers **46 automated checks**, including:
- Health readiness, security headers (`X-Content-Type-Options`, `X-Frame-Options`), and latency headers
- Single-server frontend delivery, `/favicon.ico`, and `/kb/summary`
- Admin login/logout lifecycle, wrong credential rejection (`401`), and token revocation
- PDF validation (rejects non-PDF files and spoofed PDF magic bytes)
- English &amp; Tamil query routing and cross-lingual retrieval accuracy
- Out-of-scope hallucination gating (`found=false`, `suggest_ticket=true`)
- Full support ticket lifecycle (`POST → GET → list → PATCH`)
- Live PDF upload, ChromaDB indexing, analytics aggregation, and cleanup deletion

---

## AWS Deployment (AWS Only)

This project is architected exclusively for **AWS** — no Vercel, Render, or Firebase dependencies.

| AWS Service | Role | Free Tier Estimate |
| --- | --- | --- |
| **Amazon EC2** (`t3.micro` + 2 GB swap / `t3.small`) | FastAPI + Uvicorn backend + persistent EBS (SQLite &amp; ChromaDB) | \$0 Free Tier (750 hrs/mo) / ~\$15/mo (`t3.small`) |
| **Amazon S3** (2 private buckets) | Static frontend hosting + SSE-S3 encrypted PDF storage | \$0 Free Tier (5 GB) |
| **Amazon CloudFront** (OAC) | HTTPS global frontend delivery | \$0 Always Free (1 TB/mo) |
| **AWS IAM** (`CampusMindEC2Role`) | Least-privilege EC2-to-S3/CloudWatch access (no hardcoded keys) | \$0 |
| **Amazon CloudWatch** | Backend log streaming &amp; CPU/health alarms | \$0 Free Tier |

> See [deployment/aws_deployment_guide.md](deployment/aws_deployment_guide.md) for step-by-step instructions, EC2 setup notes (use **20 GB EBS** and **CPU-only PyTorch** on `t3.micro`), HTTPS via Certbot, and cost controls.

---

## Security &amp; Academic Ethics

- **Input &amp; File Security:** Strict PDF extension, MIME type, `%PDF-` header magic-byte, and file size (10 MB) validation.
- **No Secrets in Frontend or Git:** `.env`, `.venv/`, `.pem` keys, and runtime databases are excluded via `.gitignore`. AWS access uses EC2 **IAM Roles**.
- **Demo Data Disclaimer:** All sample PDFs and test records are demonstration data branded for **Mahendra College of Engineering (MCE)** and contain **no real student personal data**.
- **No Auto-Approval:** Official student requests (condonation, fee extensions, outpasses, scholarships) are never automatically approved and always require authorized college verification.

---

## License

Developed as a **B.Tech AI &amp; Data Science** academic project for **Mahendra College of Engineering (MCE)**.
