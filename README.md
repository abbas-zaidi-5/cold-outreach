# Cold Outreach Pipeline

Automated pipeline for software engineering job outreach:
**Apollo → Company Research → Personalized Email → Interactive Review → Send**

- Fetches contacts (CEO, CTO, HR) from Apollo's people search API
- Researches each company once using OpenAI, then reuses that research for all contacts at the same company
- Writes role-aware emails: different angle for CEO vs CTO vs HR
- Interactive terminal review — approve, edit, or skip each email before anything sends
- All API responses are cached to disk — re-runs never spend credits

---

## Prerequisites

- Python 3.11+
- Apollo account (Basic plan or higher — free trial blocks people search)
- OpenAI API key
- SendGrid account (only needed to actually send; preview works without it)

---

## Setup

### 1. Install dependencies

```bash
cd ~/cold_outreach
pip install -r requirements.txt
```

### 2. Create your `.env` file

```bash
cp .env.example .env
```

Open `.env` and fill in:

```env
OPENAI_API_KEY=sk-...          # required for research + email generation
SENDGRID_API_KEY=SG....        # only needed for --send
FROM_EMAIL=you@yourdomain.com  # only needed for --send
FROM_NAME=Your Name            # only needed for --send
```

The Apollo API key is already set in `config.py`. You can override it in `.env` if needed:
```env
APOLLO_API_KEY=your_key_here
```

### 3. Add your resume

Place your resume at `~/Documents/resume.pdf` (PDF or plain text).
Or pass a custom path with `--resume /path/to/resume.pdf`.

---

## Running the pipeline

All commands run from the `~/cold_outreach/` directory:

```bash
cd ~/cold_outreach
```

---

### Option A — Test with zero API credits (recommended first step)

Uses a bundled fake Apollo dataset (10 contacts across 4 companies).

**Truly zero credits** — skips LLM research, uses Apollo descriptions directly:
```bash
python main.py --fixture --skip-research --resume ~/Documents/resume.pdf
```

**Populate all caches** (calls OpenAI for research + email gen — one-time cost):
```bash
python main.py --fixture --resume ~/Documents/resume.pdf
```

**All subsequent runs** — everything cached, zero API calls:
```bash
python main.py --fixture --resume ~/Documents/resume.pdf --offline
```

---

### Option B — Live Apollo data, first real run

Fetches one page (up to 100 contacts) from Apollo and caches the result.
Company research and emails are also generated and cached.

```bash
python main.py --resume ~/Documents/resume.pdf --max-pages 1
```

**All subsequent runs** replay from cache:

```bash
python main.py --resume ~/Documents/resume.pdf --offline
```

---

### Option C — Larger fetch

```bash
# 3 pages = up to 300 contacts
python main.py --resume ~/Documents/resume.pdf --max-pages 3

# Narrow by industry and employee size
python main.py \
  --resume ~/Documents/resume.pdf \
  --max-pages 2 \
  --industries "software" "saas" \
  --employee-ranges "51_200" "201_500" \
  --locations "United States"
```

---

### Sending approved emails

By default the pipeline is in **preview mode** — it saves approved emails to
`output/emails_<timestamp>.json` but does not send anything.

To actually send via SendGrid:

```bash
python main.py --resume ~/Documents/resume.pdf --offline --send
```

---

## Interactive review

During the review step the pipeline shows each email one at a time:

```
────────────── Email 1 / 10 ──────────────

┌─ Contact ───────────────────────────────┐
│ To       Sarah Chen <sarah@stacklane.io>│
│ Title    CEO & Co-Founder               │
│ Company  StackLane (85 employees)       │
│ Role     CEO                            │
└─────────────────────────────────────────┘

┌─ Research hook ─────────────────────────┐
│ StackLane just closed a Series A to ... │
└─────────────────────────────────────────┘

┌─ Draft ─────────────────────────────────┐
│ Subject: Helping StackLane ship faster  │
│                                         │
│ Hi Sarah, ...                           │
└─────────────────────────────────────────┘

  [A]pprove  [E]dit  [S]kip  [Q]uit
```

| Key | Action |
|-----|--------|
| `A` | Approve and queue for sending |
| `E` | Edit subject and/or body inline, then approve |
| `S` | Skip this contact |
| `Q` | Stop reviewing; send what's approved so far |

---

## Cache explained

All API responses are cached to `cache/` — re-runs are free.

| What | Cache location | Refreshed when |
|------|---------------|----------------|
| Apollo search pages | `cache/apollo/` | Search filters change |
| Company research | `cache/research/{company_id}.json` | You delete the file |
| Email drafts | `cache/emails/{contact_id}_{resume_hash}.json` | You update your resume |

**Change your resume** → email caches auto-invalidate (resume hash changes), research stays cached.

**Force fresh Apollo data** → delete `cache/apollo/` and run without `--offline`.

**Force fresh research** → delete `cache/research/` and run without `--offline`.

---

## All CLI options

```
python main.py --help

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

## Output

Approved emails are saved to `output/emails_<timestamp>.json`:

```json
[
  {
    "to_name": "Sarah Chen",
    "to_email": "sarah@stacklane.io",
    "to_title": "CEO & Co-Founder",
    "company": "StackLane",
    "role_type": "CEO",
    "subject": "Helping StackLane ship faster",
    "body": "Hi Sarah, ...",
    "status": "approved"
  }
]
```

---

## Project structure

```
cold_outreach/
├── main.py              # CLI entry point — orchestrates the full pipeline
├── apollo_client.py     # Apollo people search with disk cache
├── research.py          # Company research via OpenAI (cached per company)
├── email_generator.py   # Role-aware email generation via OpenAI (cached)
├── reviewer.py          # Interactive terminal review UI
├── sender.py            # Preview mode + SendGrid sender
├── resume_parser.py     # PDF and .txt resume parser
├── cache_store.py       # Transparent disk cache + --offline enforcement
├── models.py            # Data classes (Contact, Company, EmailDraft, ...)
├── config.py            # Environment variable loading
├── requirements.txt
├── .env.example
├── fixtures/
│   └── apollo_sample.json   # 10 fake contacts across 4 companies for testing
├── cache/               # Auto-created — all cached API responses live here
└── output/              # Auto-created — approved email JSON files saved here
```

---

## Typical development workflow

```bash
# 1. Smoke test — truly zero API credits (uses fixture + skips LLM research)
python main.py --fixture --skip-research --resume ~/Documents/resume.pdf

# 2. Populate all caches with fixture data (one-time OpenAI spend ~$0.05)
python main.py --fixture --resume ~/Documents/resume.pdf

# 3. Iterate freely — everything replays from cache, zero cost
python main.py --fixture --resume ~/Documents/resume.pdf --offline

# 4. When happy, fetch real Apollo contacts (one-time Apollo API call)
python main.py --resume ~/Documents/resume.pdf --max-pages 1

# 5. All future runs replay from cache
python main.py --resume ~/Documents/resume.pdf --offline

# 6. Send approved emails
python main.py --resume ~/Documents/resume.pdf --offline --send
```
