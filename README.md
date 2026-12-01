# FinDoc AI — Financial Document Intelligence & Reconciliation Platform

[![Python](https://img.shields.io/badge/Python-3.11%20%7C%203.12%20%7C%203.13-3776AB.svg?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688.svg?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![LangGraph](https://img.shields.io/badge/LangGraph-Bounded%20StateGraph-8B5CF6.svg?style=flat-square)](https://github.com/langchain-ai/langgraph)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-Tenant%20Isolated-FF6B6B.svg?style=flat-square)](https://www.trychroma.com)
[![React](https://img.shields.io/badge/React-18.3-61DAFB.svg?style=flat-square&logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6.svg?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![Java](https://img.shields.io/badge/Java-21_LTS%20Spring_Boot-6db33f.svg?style=flat-square)](https://spring.io/projects/spring-boot)

**FinDoc AI** is an accounts-payable document intelligence platform that cross-checks **supplier invoices**, **purchase orders**, **master contracts**, and **credit notes** to identify billing discrepancies, retrieve page-level contractual citations via RAG, and route variances through human controller approval before disbursement.

> **Core Engineering Principle:** *AI handles classification, extraction, and evidence retrieval; deterministic Python `Decimal` code computes 100% of financial arithmetic.*
>
> **Preparing for an AI Engineer / FDE Interview?** Read [`INTERVIEW_GUIDE.md`](./INTERVIEW_GUIDE.md) for all architecture decisions, trade-offs, Q&A, and a 3-minute live demo script.

---

## 1. System Architecture

```
  React 18 + TypeScript SPA (frontend/)
  ├── Audit Cases Dashboard (multi-case KPI overview)
  ├── Unified Case Workspace (Reconciliation | Extraction | RAG Evidence | Dossier & Sign-Off)
  └── Classifier Benchmark (Jev System One vs Rules vs LLM)
                    │
                    ▼  REST (/api/v1)
  FastAPI AI Service (services/python-ai/)
  ├── Ingestion & Parsing    ── SHA-256 deduplication, page text extraction, Pillow image validation
  ├── Classification         ── Interchangeable adapters: Jev (`choice`), Rules baseline, LLM baseline
  ├── Extraction             ── Pydantic v2 schemas + Python `Decimal` + field-level page provenance
  ├── RAG Pipeline           ── Structure-aware chunker + ChromaDB (`tenant_id` + `case_id` filters)
  ├── Deterministic Engine   ── 10 financial audit rules (PO rate, Contract ceiling, Qty tolerance, Tax, etc.)
  └── LangGraph Agent        ── Bounded 7-node StateGraph -> Markdown & ReportLab PDF dossier
                    │
                    ▼  REST (optional external policy gate with embedded fallback)
  Java Spring Boot Service (services/java-business/)
  └── Delegation-of-authority thresholds (Analyst -> Financial Controller -> Head of Finance)
```

---

## 2. Project Structure

```
findoc-ai/
├── README.md                           # Setup & deployment guide (this file)
├── INTERVIEW_GUIDE.md                  # Key design decisions, trade-offs & interview Q&A
├── docker-compose.yml                  # 4-container stack (Postgres, Python AI, Java Policy, Nginx UI)
├── render.yaml                         # Render Blueprint (API + Postgres + Static SPA)
├── .env.example                        # Environment configuration template
├── datasets/                           # Synthetic PDF test case (₹1,200 invoiced vs ₹1,000 PO/Contract)
├── scripts/
│   ├── generate_samples.py             # ReportLab sample PDF generator
│   ├── seed_demo_data.py               # Idempotent DB seeder (auto-generates PDFs if absent)
│   ├── start.ps1                       # Interactive Windows PowerShell launcher
│   └── verify_e2e.py                   # 11-module end-to-end verification script
├── frontend/                           # React 18 + TypeScript + Vite SPA (+ nginx.conf, vercel.json)
└── services/
    ├── python-ai/                      # FastAPI + SQLAlchemy + ChromaDB + LangGraph + pytest suite
    └── java-business/                  # Spring Boot 3 / Java 21 policy threshold service
```

---

## 3. Local Setup & Verification

### Prerequisites
- **Python:** 3.11, 3.12, or 3.13
- **Node.js:** v18+ (tested with v24) and `npm`

### Step 1: Install Backend Dependencies

```bash
cd findoc-ai/services/python-ai

# Create virtual environment
python -m venv venv

# Activate (Windows PowerShell):
.\venv\Scripts\Activate.ps1
# Activate (macOS / Linux):
source venv/bin/activate

pip install -r requirements.txt
```

### Step 2: Run Automated Tests & End-to-End Verification

```bash
# Run all 33 pytest unit/API tests (from findoc-ai/services/python-ai)
pytest tests/ -v -c pytest.ini

# Run full 11-module end-to-end pipeline verification (from findoc-ai/)
python scripts/verify_e2e.py
```

### Step 3: Seed the Demo Case & Launch Locally

```bash
# From findoc-ai/ (uses SQLite automatically — no external DB required)
services/python-ai/venv/Scripts/python scripts/seed_demo_data.py
```

Start **Backend** (Terminal 1):
```bash
cd findoc-ai/services/python-ai
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Swagger API Docs: `http://127.0.0.1:8000/api/v1/docs`
- Health Check: `http://127.0.0.1:8000/api/v1/health`

Start **Frontend** (Terminal 2):
```bash
cd findoc-ai/frontend
npm install
npm run dev
```
- Web UI: `http://localhost:5173` (Vite proxies `/api/v1` to `http://127.0.0.1:8000`)

*(Windows shortcut: run `.\findoc-ai\scripts\start.ps1` and choose **Option 6** to launch both Backend and Frontend in separate windows.)*

---

## 4. Detailed Online Deployment Guides

> **Security Note:** Never commit `.env` files or API keys to Git. Copy `.env.example` to `.env` locally (already excluded via `.gitignore`).

### Option A: Render Blueprint (Fastest One-Repo Cloud Deploy)

`findoc-ai/render.yaml` deploys the FastAPI backend (`findoc-api`), managed PostgreSQL (`findoc-db`), and React static frontend (`findoc-frontend`).

1. Push the `findoc-ai` repo to GitHub.
2. Go to [Render Dashboard](https://dashboard.render.com) → **New** → **Blueprint** → connect your repository.
3. Render automatically reads `findoc-ai/render.yaml` and provisions:
   - `findoc-db` (Managed PostgreSQL)
   - `findoc-api` (`services/python-ai` Web Service with `/api/v1/health` check)
   - `findoc-frontend` (`frontend/` Static Site with SPA rewrites and `VITE_API_BASE_URL` wired to `findoc-api`)
4. **Seed Demo Data once live:** Open Render Dashboard → `findoc-api` → **Shell**, or run locally against your public DB URL, or upload the 3 PDFs from `datasets/` directly through the UI!
5. *(Optional Production Upgrade)*: On a paid Render instance, attach a persistent disk at `/var/data/chroma` and set `CHROMA_PERSIST_DIR=/var/data/chroma` and `STORAGE_DIR=/var/data/storage` so uploaded PDFs and vector embeddings survive restarts.

---

### Option B: Vercel (Frontend) + Railway / Fly.io (Backend)

This split deployment pattern gives you Vercel's global Edge CDN for React and containerized Python + persistent volume support for FastAPI/ChromaDB.

#### 1. Deploy Backend on Railway
1. Go to [Railway](https://railway.app) → **New Project** → **Deploy from GitHub repo**.
2. Set **Root Directory** to `findoc-ai/services/python-ai`.
3. Railway detects the `Dockerfile` / `Procfile`. Verify Start Command:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
4. Add a **PostgreSQL** service in the same Railway project and link `DATABASE_URL` (`${{Postgres.DATABASE_URL}}`).
5. *(Recommended)* Add a **Volume** mounted at `/data` and set:
   ```env
   CHROMA_PERSIST_DIR=/data/chroma
   STORAGE_DIR=/data/storage
   DEFAULT_CLASSIFIER=mock-jev
   CORS_ORIGINS=https://your-app.vercel.app
   ```
6. Copy the generated public backend URL (e.g., `https://findoc-api-production.up.railway.app`).

#### 2. Deploy Frontend on Vercel
1. Go to [Vercel](https://vercel.com/new) → **Import Git Repository**.
2. Set **Root Directory** to `findoc-ai/frontend` (`vercel.json` is already configured with Vite SPA rewrites).
3. Add Environment Variable:
   ```env
   VITE_API_BASE_URL=https://findoc-api-production.up.railway.app
   ```
4. Click **Deploy**.
5. Once Vercel gives you `https://your-app.vercel.app`, update `CORS_ORIGINS` on Railway to match your Vercel URL.

---

### Option C: Full-Stack Docker Compose (4 Services Including Java Policy Gate)

Runs **PostgreSQL 16**, **FastAPI**, **Spring Boot Java 21**, and **Nginx Frontend** together:

```bash
cd findoc-ai
cp .env.example .env

# Build and start all 4 containers
docker compose up --build -d

# Seed the sample discrepancy case inside the backend container
docker compose exec python-ai python /app/scripts/seed_demo_data.py
```

- **Frontend UI:** `http://localhost:3000` (Nginx proxies `/api/` -> `python-ai:8000`)
- **Backend Swagger UI:** `http://localhost:8000/api/v1/docs`
- **Java Policy Health:** `http://localhost:8082/api/v1/business/health`

---

### Option D: Single Linux VPS (Ubuntu 24.04 + Caddy Automatic HTTPS)

Ideal for DigitalOcean, Hetzner, or AWS EC2 with zero Docker overhead:

```bash
# 1. Server packages
sudo apt update && sudo apt install -y python3-venv python3-pip nodejs npm caddy

# 2. Setup Backend
cd /var/www/findoc-ai/services/python-ai
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python ../../scripts/seed_demo_data.py

# 3. Build Frontend static bundle
cd /var/www/findoc-ai/frontend
npm ci && npm run build
```

Create `/etc/systemd/system/findoc-api.service`:
```ini
[Unit]
Description=FinDoc AI FastAPI Service
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/findoc-ai/services/python-ai
Environment="DEFAULT_CLASSIFIER=mock-jev"
ExecStart=/var/www/findoc-ai/services/python-ai/venv/bin/gunicorn app.main:app -k uvicorn.workers.UvicornWorker --workers 2 --bind 127.0.0.1:8000
Restart=always

[Install]
WantedBy=multi-user.target
```

Configure `/etc/caddy/Caddyfile` (Caddy provisions Let's Encrypt TLS automatically):
```caddy
findoc.yourdomain.com {
    handle /api/* {
        reverse_proxy 127.0.0.1:8000
    }
    handle {
        root * /var/www/findoc-ai/frontend/dist
        try_files {path} /index.html
        file_server
    }
}
```

```bash
sudo systemctl enable --now findoc-api
sudo systemctl reload caddy
```

---

## 5. Environment Variables Reference

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///.../findoc_dev.db` | PostgreSQL (`postgresql://...`) or SQLite URL |
| `DEFAULT_CLASSIFIER` | `mock-jev` | `mock-jev`, `jev`, `rules`, or `llm` |
| `JEV_API_KEY` / `BEATAPI_API_KEY` | *(empty)* | Live Jev System One key (`https://beatapi.io`) |
| `JEV_BASE_URL` | `https://api.beatapi.io/v1` | BeatAPI / Jev endpoint base URL |
| `OPENAI_API_KEY` | *(empty)* | Enables live OpenAI JSON classification when set |
| `CHROMA_PERSIST_DIR` | `./chroma_data` | Persistent vector database path |
| `STORAGE_DIR` | `./storage` | Uploaded financial documents directory |
| `POLICY_SERVICE_URL` | `http://localhost:8082/api/v1/business/policy/evaluate` | Spring Boot policy microservice endpoint |
| `CORS_ORIGINS` | `*` | Comma-separated allowed frontend URLs |
| `VITE_API_BASE_URL` | *(empty — uses relative `/api/v1`)* | Frontend build-time API origin for split cloud deploys |
