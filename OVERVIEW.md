# TechCorp AI SOC — Program Overview

This document is a deep-dive companion to [README.md](README.md). Where the
README is a quickstart/reference, this file explains **what the system
actually does, how the pieces fit together, and where it's headed.**

---

## 1. The problem this solves

TechCorp's Security Operations Center has 3 human analysts triaging roughly
**200 security alerts per day**, with an **85% false-positive rate**. That
means analysts spend most of their time manually re-proving that noise is
noise, and the 15% of alerts that are real threats compete for attention
with a flood of junk. This is the classic SOC burnout problem: too much
signal to triage manually, too much risk to automate blindly.

This platform's bet: use a multi-agent AI pipeline to do the triage,
investigation, and threat-intel correlation work automatically and
transparently, but **never let the AI take a consequential action on its
own** — every containment step (isolate a host, disable an account, block
an IP, quarantine an email) still requires a human analyst's explicit
approval.

## 2. What the system does, end to end

1. **Ingestion** — an alert arrives (via `POST /api/v1/alerts/ingest`, or
   pulled from a SIEM/EDR adapter via `POST /api/v1/alerts/sync/{source}`).
2. **Planning** — the Planning Agent decides how to approach this specific
   alert (what data to gather, what depth of investigation it warrants).
3. **Triage** — the Triage Agent makes a fast false-positive/true-positive
   call. If it's a false positive, the pipeline **short-circuits straight to
   report generation** — no wasted investigation cycles.
4. **Investigation** — for anything not dismissed, the Investigation Agent
   gathers context: related events, asset/user info, historical patterns,
   via tool calls into the enterprise integrations layer.
5. **Threat Intelligence (RAG)** — the Threat Intel Agent queries a local
   ChromaDB vector store seeded with MITRE ATT&CK techniques and internal
   threat-intel notes, so technique IDs and context are **retrieved, not
   invented**.
6. **Risk Scoring** — a numeric/qualitative risk score is computed from the
   investigation + threat intel findings.
7. **Reflection (self-critique loop)** — the Reflection Agent reviews the
   work so far and can send the case **back to Investigation** if it judges
   the evidence insufficient (bounded — it won't loop forever). This is the
   pipeline's built-in quality gate.
8. **Incident Response** — once reflection is satisfied, this agent
   *proposes* containment actions (isolate host, disable account, block IP,
   quarantine email, etc.) — it does not execute them.
9. **Governance** — a policy/compliance pass over the proposed actions.
10. **Report Generation** — a human-readable incident report is produced
    regardless of which path the alert took through the graph.
11. **Human approval** — proposed actions sit in an approval queue
    (`GET /api/v1/approvals`). An analyst reviews the full reasoning trace
    and either approves or rejects via
    `POST /api/v1/approvals/{id}/decision`. **Only approval triggers
    `action_dispatcher.py`**, the single chokepoint in the entire codebase
    that is allowed to call a real containment adapter.
12. **Audit** — every step above (agent reasoning, tool calls, scores,
    approval decisions) is persisted as an `AgentTrace` and an audit log
    entry, so the whole decision chain is reconstructable after the fact.

This flow is implemented as an explicit **LangGraph `StateGraph`**
(`backend/app/agents/graph.py`) — the routing (false-positive short-circuit,
re-investigation loop) is enumerable Python conditional-edge logic, not an
LLM improvising what to do next. That's a deliberate design choice: you can
draw the entire set of possible paths through the SOC pipeline on a
whiteboard, which is what makes it auditable and testable.

## 3. Why "human-in-the-loop by construction" matters

A lot of "agentic SOC" demos let the AI take action directly and just log
it afterward. This system inverts that: the capability to act is
architecturally cut off from the agents. `action_dispatcher.py` is the only
code path that can call `isolate_host`, `disable_account`,
`block_ip`, `quarantine_email`, etc., and it is only reachable from the
approval-decision endpoint, which requires an authenticated `analyst` or
`admin` role. An agent can be wrong, hallucinate, or be manipulated by a
prompt-injection attempt embedded in alert text — and the worst outcome is
a bad *recommendation* sitting in a queue, never a bad action taken.

## 4. Defense-in-depth around the AI itself

Because alert text (log lines, email bodies, filenames) is attacker-
controlled input flowing into LLM prompts, the platform treats it as
hostile by default:

- **Prompt-injection screening** on every piece of untrusted alert text
  before it reaches an agent.
- **Output validation/clamping** on every LLM-produced score or proposed
  action — a hallucinated action can't escape a fixed allow-list.
- **Secret-leakage redaction** on agent outputs.
- **Provider-agnostic LLM layer** (`app/llm/base.py`) — every agent talks to
  one interface; the concrete implementation (deterministic mock or Google
  Gemini) is swapped via `.env`, so there's a single place to audit
  prompt-construction and response-parsing behavior regardless of provider.

## 5. Why it runs fully local with zero API keys

The default `LLM_PROVIDER=mock` is a **deterministic** mock — same alert
in, same reasoning/output out, every time. Combined with
`USE_MOCK_INTEGRATIONS=true` (realistic fixture data for Sentinel, Splunk,
CrowdStrike, Defender, Palo Alto, Entra ID, a generic SOAR, and an email
gateway), this means:

- The entire 9-agent pipeline, RAG retrieval, approval workflow, and audit
  trail can be demoed, tested, and developed against with no external
  dependency and no cost.
- Tests (`pytest`) run against this same deterministic mock + an in-memory
  SQLite DB, so CI is fast, free, and reproducible.
- Going to a real deployment is a **config change, not a rewrite**: flip
  `LLM_PROVIDER=gemini` (+ API key) and `USE_MOCK_INTEGRATIONS=false` (+
  each product's credentials) and the exact same code path now talks to
  real systems.

## 6. What the human analyst actually sees (frontend)

The React frontend gives analysts a workflow, not just a data dump:

| Page | Purpose |
|---|---|
| Dashboard | KPIs — alert volume, false-positive rate, open incidents |
| Alert Queue | Incoming alerts, ingest/sync status |
| Incident Detail | Full incident view — timeline, findings, proposed actions |
| Approval Screen | The Human-in-the-Loop queue — approve/reject proposed containment |
| Agent Logs / Explainability Panel | Per-agent reasoning, inputs/outputs, confidence, latency for a given incident — this is the "why did the AI say this" view |
| Knowledge Search | Direct RAG search over MITRE ATT&CK + threat intel notes |
| Analytics | False-positive rate trends, risk distribution |
| Audit Logs | Immutable record of logins, ingestions, approval decisions |
| User Management | Admin-only: create/manage analyst/viewer accounts (RBAC) |

The Explainability Panel is the feature that makes this different from a
black-box classifier: an analyst approving or rejecting a proposed action
can see the full chain of agent reasoning that led to it, not just a final
score.

## 7. Current shape of the codebase (at a glance)

```
backend/app/
  agents/          9 SOC agents + graph.py (LangGraph orchestration)
  llm/             provider-agnostic interface: gemini_client.py, factory.py, mock
  rag/             ChromaDB vectorstore + MITRE ATT&CK / threat-intel knowledge base
  integrations/    action_dispatcher.py (the one chokepoint) + 8 SIEM/EDR/SOAR adapters
  security/        prompt_injection_guard, output_validation, rbac, rate_limiter, audit
  tools/           agent-callable tools (VirusTotal, AbuseIPDB, OTX, NVD, MITRE lookups)
  memory/          long-term + conversation memory
  evaluation/       pipeline evaluator
  api/v1/endpoints/ FastAPI routes (auth, alerts, incidents, approvals, audit, agents, knowledge, analytics, users)
frontend/src/       React + Vite + Tailwind SPA (pages above)
docs/ARCHITECTURE.md  full sequence diagrams + DB schema
```

## 8. Known gaps today

- **Synchronous pipeline** — each alert ingestion runs the full 9-agent
  graph inline in the request. Fine for a demo/low volume; a real
  200-alerts/day+ SOC would move this behind a task queue (Celery/RQ) so
  ingestion returns immediately and processing happens asynchronously.
- **No DB migrations** — schema evolves via `Base.metadata.create_all()`
  (additive only); no Alembic yet, so schema changes currently require a
  fresh database in dev.
- **Mock-mode integrations by default** — the adapters are real, working
  code, but going live requires the target product's own credentials/
  license; nothing about that is faked, but nothing is connected out of
  the box either.
- **Entra ID SSO is interface-level only** — `entra_id_adapter.py` defines
  the contract; local JWT is still the only wired-up login path.

## 9. Future insight — where this naturally goes next

Roughly in order of what would matter most for turning this from a strong
prototype into something a real SOC could run:

1. **Async task queue for the pipeline.** Decouple "alert received" from
   "alert fully processed" with Celery/RQ + a result-polling or
   webhook/websocket push to the frontend. This is the single highest-
   leverage change for real alert volume, and the LangGraph node structure
   doesn't need to change — only how `run_pipeline` gets invoked.
2. **Alembic migrations.** Needed before this can be safely operated as a
   long-lived service rather than a rebuild-on-schema-change demo.
3. **Real SSO (Entra ID).** The adapter contract already exists; wiring an
   actual OIDC login flow is what makes this deployable inside an org that
   already federates identity through Entra/Azure AD.
4. **Feedback loop from analyst decisions back into the agents.** Right
   now approve/reject decisions are recorded for audit but don't yet
   change future agent behavior. A natural next step is using the
   `long_term_memory` module to let the Triage/Risk Scoring agents learn
   from "the analyst rejected this incident-response proposal for reason
   X" over time — closing the loop from human judgment back into the
   pipeline rather than treating each alert as independent.
5. **Multi-tenant / multi-SOC support.** Current design assumes one
   organization; a SaaS-style deployment would need tenant isolation in
   the DB layer, RAG knowledge base, and integration credentials.
6. **Streaming agent traces.** The Explainability Panel currently reads
   completed traces; streaming partial agent output as the graph executes
   (via websockets) would make long investigations feel responsive instead
   of showing a spinner.
7. **Additional LLM providers.** The provider-agnostic `LLMClient`
   interface (`app/llm/base.py`) was built specifically so adding OpenAI,
   Anthropic Claude, or a self-hosted model is a new client class, not a
   pipeline rewrite — worth doing once there's a concrete reason to
   compare providers on this workload.
8. **Expanded evaluation harness.** `app/evaluation/evaluator.py` exists as
   a starting point; growing this into a real regression suite (does a
   change to the Triage Agent's prompt shift the false-positive rate on a
   fixed alert corpus?) is what would let this evolve safely over time
   instead of relying on manual spot-checks.

---

For full architecture diagrams, agent-by-agent responsibilities, sequence
diagrams, and the complete DB schema, see
**[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.
