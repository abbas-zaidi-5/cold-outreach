# Cold Outreach Pipeline

Automated pipeline for software engineering job outreach:
**Apollo → Company Research → Personalized Email → Interactive Review → Send**

- Fetches contacts (CEO, CTO, HR) from Apollo's people search API
- Researches each company once using OpenAI, then reuses that research for all contacts at the same company
- Writes role-aware emails: different angle for CEO vs CTO vs HR
- **Web UI**: React frontend with real-time progress, split-panel review, auto-save edits
- **CLI**: Terminal pipeline with interactive approve/edit/skip review
- All API responses are cached to disk — re-runs never spend credits

---

## Project structure

```
cold_outreach/
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI app entry point
│   │   ├── config.py        # Environment variable loading
│   │   ├── database.py      # SQLAlchemy models (PostgreSQL / SQLite)
│   │   ├── state.py         # In-process session state
│   │   ├── pipeline.py      # Background pipeline runner
│   │   ├── models/
│   │   │   └── domain.py    # Data classes (Contact, Company, EmailDraft…)
│   │   ├── core/
│   │   │   ├── cache.py     # Transparent disk cache + offline enforcement
│   │   │   └── resume.py    # PDF and .txt resume parser
│   │   ├── services/
│   │   │   ├── apollo.py    # Apollo people search API client
│   │   │   ├── research.py  # Company research via OpenAI (cached per company)
│   │   │   ├── email_gen.py # Role-aware email generation via OpenAI (cached)
│   │   │   └── sender.py    # SendGrid sender + file output
│   │   └── routers/
│   │       ├── run.py       # POST /api/run, GET /api/run/{id}/stream (SSE)
│   │       ├── emails.py    # Email CRUD, /api/send, /api/export
│   │       └── management.py# /api/state, /api/upload-resume, /api/history
│   ├── cli/
│   │   ├── main.py          # CLI entry point (python -m cli.main)
│   │   └── reviewer.py      # Interactive terminal review UI
│   ├── tests/               # pytest test suite (35 tests)
│   ├── fixtures/
│   │   └── apollo_sample.json  # 10 fake contacts across 4 companies
│   ├── cache/               # Auto-created — all cached API responses
│   ├── state/               # Auto-created — SQLite DB + uploaded resume
│   ├── output/              # Auto-created — exported email JSON files
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/client.js    # Centralised API client
│   │   └── components/      # React components
│   ├── Dockerfile
│   └── nginx.conf
├── docker-compose.yml
└── .env.example
```

---

## Prerequisites

- Python 3.11+
- Node.js 18+ (for frontend dev)
- Apollo account (Basic plan or higher — free trial blocks people search)
- OpenAI API key
- SendGrid account (only needed to actually send; preview works without it)

---

## Quick start (Docker — recommended)

```bash
cp .env.example .env
# Fill in OPENAI_API_KEY, SENDGRID_API_KEY, FROM_EMAIL, FROM_NAME

docker compose up --build
```

- Frontend: http://localhost:3000
- API: http://localhost:8000

---

## Local development

### 1. Install backend dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Create `.env`

```bash
cp .env.example .env
```

Fill in:
```env
OPENAI_API_KEY=sk-...          # required for research + email generation
SENDGRID_API_KEY=SG....        # only needed for sending
FROM_EMAIL=you@yourdomain.com  # only needed for sending
FROM_NAME=Your Name            # only needed for sending
```

### 3. Start the API

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### 4. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173

---

## CLI usage

All commands run from the `backend/` directory with `PYTHONPATH=.`:

```bash
cd backend
```

**Zero API credits — fixture data, skip LLM research:**
```bash
python -m cli.main --fixture --skip-research --resume ~/Documents/resume.pdf
```

**Populate all caches** (one-time OpenAI spend ~$0.05):
```bash
python -m cli.main --fixture --resume ~/Documents/resume.pdf
```

**All subsequent runs** — replay entirely from cache:
```bash
python -m cli.main --fixture --resume ~/Documents/resume.pdf --offline
```

**First real Apollo run** (fetches live contacts):
```bash
python -m cli.main --resume ~/Documents/resume.pdf --max-pages 1
```

**Send approved emails via SendGrid:**
```bash
python -m cli.main --resume ~/Documents/resume.pdf --offline --send
```

**All CLI options:**
```
python -m cli.main --help

  --resume PATH            Path to resume PDF or .txt  [default: ~/Documents/resume.pdf]
  --fixture                Use bundled sample Apollo data (no Apollo API call)
  --max-pages N            Apollo pages to fetch, 100 contacts/page  [default: 1]
  --titles TITLE ...       Job titles to target (overrides built-in list)
  --locations LOC ...      Target locations  [default: United States]
  --industries KW ...      Industry keywords (e.g. software saas logistics)
  --employee-ranges R ...  Employee count buckets  [default: 51_200 201_500]
  --no-scrape              Skip homepage scraping (faster, less LLM context)
  --skip-research          Skip company research (uses Apollo description only)
  --offline                Cache-only: fail loudly on any API cache miss
  --send                   Send approved emails via SendGrid (default: preview only)
```

---

## Running tests

```bash
cd backend
PYTHONPATH=. python -m pytest tests/ -v
```

35 tests covering role detection, disk cache, Apollo fixture loading, database CRUD, and API endpoints.

---

## Cache explained

All API responses are cached to `backend/cache/` — re-runs are free.

| What | Cache location | Refreshed when |
|------|---------------|----------------|
| Apollo search pages | `cache/apollo/` | Search filters change |
| Company research | `cache/research/{company_id}.json` | You delete the file |
| Email drafts | `cache/emails/{contact_id}_{resume_hash}.json` | You update your resume |

**Change your resume** → email caches auto-invalidate (resume hash changes), research stays cached.

**Force fresh Apollo data** → delete `cache/apollo/` and run without `--offline`.

**Force fresh research** → delete `cache/research/` and run without `--offline`.
