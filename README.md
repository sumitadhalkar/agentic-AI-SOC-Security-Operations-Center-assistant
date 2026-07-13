# TechCorp AI SOC Platform

An **agentic AI SOC (Security Operations Center) assistant**, built to solve
a real problem: TechCorp's 3-analyst SOC triages ~200 alerts/day at an 85%
false-positive rate. This platform runs every alert through a 9-agent
LangGraph pipeline — triage, investigation, threat intelligence (RAG),
risk scoring, self-reflection, and incident response — but **never takes a
consequential action without a human analyst's explicit approval**.

Runs fully locally with **zero paid API keys** via a deterministic mock LLM
and mock enterprise integrations, and upgrades to Google Gemini and real
SIEM/EDR/firewall APIs with nothing but an `.env` change.

Full architecture, agent responsibilities, sequence diagrams, and DB schema
are in **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.

---

## Table of contents

- [Key features](#key-features)
- [Tech stack](#tech-stack)
- [Quickstart (Docker)](#quickstart-docker-recommended)
- [Quickstart (manual)](#quickstart-manual-without-docker)
- [Default accounts & roles](#default-accounts--roles)
- [Configuration](#configuration)
- [Using a real LLM (Google Gemini)](#using-a-real-llm-google-gemini)
- [Enabling real enterprise integrations](#enabling-real-enterprise-integrations)
- [API overview](#api-overview)
- [Project structure](#project-structure)
- [Testing](#testing)
- [Human-in-the-Loop guarantee](#human-in-the-loop-guarantee)
- [Known limitations / roadmap](#known-limitations--roadmap)

---

## Key features

- **9-agent LangGraph pipeline** — Planning, Alert Triage, Investigation,
  Threat Intelligence, Risk Scoring, Reflection (self-critique loop),
  Incident Response, Governance, Report Generation — with explicit
  conditional routing (false-positive short-circuit, bounded
  re-investigation loop), not an LLM improvising control flow.
- **Human-in-the-Loop by construction** — every proposed containment action
  is gated behind a single choke point (`action_dispatcher.py`) that only
  fires after a `POST /approvals/{id}/decision` from an authenticated
  analyst.
- **RAG-grounded threat intelligence** — ChromaDB vector store over a
  local MITRE ATT&CK technique set + internal threat intel notes, so the
  Threat Intelligence Agent cites retrieved context instead of inventing
  technique IDs.
- **Provider-agnostic LLM layer** — agents call one interface
  (`app/llm/base.py`); swapping between Google Gemini and the built-in
  deterministic mock (or adding another provider) is a config change.
- **Mock-first enterprise integrations** — Microsoft Sentinel, Splunk,
  CrowdStrike Falcon, Microsoft Defender, Palo Alto NGFW, Microsoft Entra
  ID, a generic SOAR adapter, and an email security gateway adapter all
  ship as real, working code with realistic fixture data, each documenting
  exactly what's needed to flip it to live mode.
- **Defense-in-depth for the AI itself** — prompt-injection screening on
  every piece of untrusted alert text, output validation/clamping on every
  LLM-produced score and action, secret-leakage redaction, and a fixed
  action allow-list a hallucinated proposal can never escape.
- **Full explainability** — every agent step is persisted as an
  `AgentTrace` (reasoning, inputs/outputs, tool calls, confidence, latency)
  and surfaced in the UI's Explainability Panel and Agent Logs page.
- **RBAC + audit trail** — admin/analyst/viewer roles enforced at the API
  dependency layer; every login, ingestion, and approval decision is
  written to an immutable audit log.

## Tech stack

| Layer | Choice |
|---|---|
| Backend | Python, FastAPI, LangGraph, Pydantic, SQLAlchemy |
| AI / LLM | Google Gemini (`google-genai`), deterministic mock fallback, RAG via ChromaDB |
| Frontend | React, Vite, Tailwind CSS, React Router |
| Database | PostgreSQL (SQLite supported for tests/local smoke-testing) |
| Auth | JWT (local), Microsoft Entra ID adapter (design-level, real-mode ready) |
| Deployment | Docker, Docker Compose |

## Quickstart (Docker, recommended)

```bash
cp .env.example .env          # defaults work as-is (LLM_PROVIDER=mock)
cd docker
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API docs (Swagger UI): http://localhost:8000/docs
- Default seeded login: `analyst@techcorp.local` / `ChangeMe123!`

## Quickstart (manual, without Docker)

**Backend** (Python 3.11+ recommended — very new Python releases may lack
prebuilt wheels for some native dependencies like `pydantic-core`):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt

# Either run Postgres locally and set DATABASE_URL in .env, or point at a
# local SQLite file for a zero-dependency smoke test:
#   DATABASE_URL=sqlite:///./dev.db

uvicorn app.main:app --reload
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173, proxies /api to localhost:8000
```

## Default accounts & roles

The backend seeds one **analyst**-role account on first startup — enough
privilege to triage, investigate, and approve/reject proposed actions, but
not enough to manage users or settings. This is deliberate: a fresh
checkout shouldn't hand out full admin for free.

| Email | Password | Role |
|---|---|---|
| `analyst@techcorp.local` | `ChangeMe123!` | analyst |

Change this password (or deactivate/replace the account) immediately in
any environment beyond local development. An `admin` account (needed for
the User Management page) is not seeded automatically — create one
deliberately, e.g. via a one-off Python shell using
`app.auth.password.hash_password` and `app.models.user.User(role=UserRole.ADMIN)`,
or promote the seeded analyst by editing their `role` directly in the DB.

| Role | Can do |
|---|---|
| **admin** | everything, plus user management |
| **analyst** | view alerts/incidents, approve or reject proposed actions, trigger investigations |
| **viewer** | read-only access to alerts and incidents |

## Configuration

All configuration lives in `backend/.env` (copy from `.env.example`). The
platform is designed to run with every field at its default — nothing is
required to get a working demo. Key variables:

| Variable | Purpose |
|---|---|
| `LLM_PROVIDER` | `mock` (default, no key needed) or `gemini` |
| `GEMINI_API_KEY` | required only when `LLM_PROVIDER=gemini` |
| `DATABASE_URL` | PostgreSQL (or SQLite) connection string |
| `USE_MOCK_INTEGRATIONS` | `true` (default) uses fixture data for every enterprise adapter |
| `CHROMA_PERSIST_DIR` | where the local RAG vector store is persisted |
| `RATE_LIMIT_PER_MINUTE` | global per-IP API rate limit |

## Using a real LLM (Google Gemini)

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your-key-here
```

Every agent immediately starts using Gemini instead of the mock — no code
changes required, since agents only ever call the provider-agnostic
`LLMClient` interface (`backend/app/llm/base.py`).

## Enabling real enterprise integrations

By default `USE_MOCK_INTEGRATIONS=true` and every SIEM/EDR/firewall/SOAR
adapter under `backend/app/integrations/` returns realistic fixture data.
To go live against a real product, set `USE_MOCK_INTEGRATIONS=false` and
provide that product's credentials in `.env` — each adapter file's
docstring/`NotImplementedError` message documents exactly which
scopes/permissions and endpoint it needs.

## API overview

Full interactive docs at `/docs` (Swagger) once the backend is running.
Highlights:

| Endpoint | Purpose |
|---|---|
| `POST /api/v1/auth/login` | JWT login |
| `POST /api/v1/alerts/ingest` | submit an alert, runs the full agent pipeline synchronously |
| `POST /api/v1/alerts/sync/{source}` | pull alerts from a (mock) Sentinel/Splunk/Defender adapter |
| `GET /api/v1/incidents/{id}` / `.../traces` | incident detail + full agent explainability trace |
| `GET /api/v1/approvals` / `POST .../{id}/decision` | the Human-in-the-Loop approval queue |
| `POST /api/v1/knowledge/search` | RAG search over the MITRE ATT&CK + threat intel knowledge base |
| `GET /api/v1/analytics/summary` | false-positive rate, risk distribution, KPI dashboard data |
| `GET /api/v1/audit-logs` | full audit trail |

## Project structure

```
TechCorp-AI-SOC/
  backend/app/
    core/            # config, logging, exceptions
    models/           schemas/       # SQLAlchemy + Pydantic
    database/        # session, init_db (table creation + admin seed)
    auth/             security/      # JWT, RBAC, prompt-injection guard, output validation
    llm/              # provider-agnostic LLM interface (Gemini + mock)
    rag/              # ChromaDB vector store, MITRE + threat intel knowledge base, knowledge graph
    tools/             integrations/ # agent tool calls + mock/real enterprise adapters
    agents/           # the 9 SOC agents + LangGraph orchestration (graph.py)
    memory/            evaluation/  # long-term memory, conversation memory, eval pipeline
    api/v1/endpoints/ # FastAPI routes
  frontend/src/
    pages/            components/   context/   api/
  docker/             # docker-compose.yml
  docs/               # architecture diagrams
```

## Testing

```bash
cd backend
pip install -r requirements.txt
pytest
```

Tests run against an isolated in-memory SQLite database and the
deterministic mock LLM (both pinned in `tests/conftest.py` before the app
is imported) — no Postgres, no API key, fully reproducible. Coverage
includes the security layer (prompt-injection screening, output
clamping, RBAC), the full LangGraph pipeline end-to-end on both a benign
and a high-severity alert, and the complete alert → incident → approval →
audit-log HTTP flow.

## Human-in-the-Loop guarantee

`backend/app/integrations/action_dispatcher.py` is the **only** place in
the codebase that calls a containment adapter (isolate host, disable
account, block IP, quarantine email, ...), and it is only ever invoked
from `POST /api/v1/approvals/{id}/decision` after a human analyst
approves. Every agent step, tool call, and approval decision is written
to the audit log and the per-incident agent trace, so every AI action is
explainable after the fact.

## Known limitations / roadmap

- Pipeline execution is synchronous per request; a real high-volume SOC
  would move this behind a task queue (Celery/RQ) — see the trade-offs
  section in `docs/ARCHITECTURE.md`.
- No Alembic migrations yet — schema changes currently require a fresh
  database (`Base.metadata.create_all()` is additive-only).
- Enterprise integrations default to mock mode; going live against a real
  Sentinel/CrowdStrike/etc. tenant requires that product's credentials and
  license.
- Microsoft Entra ID SSO login is designed at the interface level
  (`app/integrations/entra_id_adapter.py`) but the default auth path is
  local JWT; wiring a real OIDC login flow is the natural next step for a
  production rollout.
