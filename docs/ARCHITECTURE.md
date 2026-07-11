# Architecture

## 1. System overview

```mermaid
flowchart TB
    subgraph Client
        UI[React SPA]
    end

    subgraph Backend[FastAPI Backend]
        API[API Layer /api/v1]
        Graph[LangGraph SOC Pipeline]
        RAG[RAG: ChromaDB + MITRE/TI knowledge base]
        Tools[Tool Layer: VirusTotal/AbuseIPDB/OTX/NVD/MITRE]
        Integrations[Integration Adapters: Sentinel/Splunk/CrowdStrike/Defender/PaloAlto/Entra/SOAR - mock or real]
        Dispatcher[Action Dispatcher - HITL choke point]
    end

    DB[(PostgreSQL)]

    UI -->|JWT bearer| API
    API --> Graph
    Graph --> RAG
    Graph --> Tools
    API -->|after human approval only| Dispatcher
    Dispatcher --> Integrations
    API --> DB
    Graph -.writes traces.-> DB
```

**Design decision:** the API layer runs the LangGraph pipeline
synchronously inside the request/response cycle. At TechCorp's current
~200 alerts/day this is simple and auditable; at higher volume this would
move behind a task queue (Celery/RQ) without changing agent code, since
agents only depend on `SOCState`, not on how they're invoked.

## 2. Multi-agent pipeline (LangGraph)

```mermaid
flowchart TD
    Start([Alert ingested]) --> Planning[Planning Agent]
    Planning --> Triage[Alert Triage Agent]
    Triage -->|false positive| Report[Report Generation Agent]
    Triage -->|genuine| Investigation[Investigation Agent<br/>reputation/malware-analysis tool calls]
    Investigation --> ThreatIntel[Threat Intelligence Agent<br/>RAG + MITRE mapping]
    ThreatIntel --> Risk[Risk Scoring Agent]
    Risk --> Reflection[Reflection Agent<br/>consistency self-check]
    Reflection -->|inconsistent, retry budget left| Investigation
    Reflection -->|consistent| IR[Incident Response Agent<br/>proposes action]
    IR --> Governance[Governance Agent<br/>policy gate + confidence floor]
    Governance --> Report
    Report --> End([Incident + Approval persisted])
```

Nine agents, distinct responsibilities:

| Agent | Responsibility | LLM? |
|---|---|---|
| Planning | decide which investigation tools this alert needs | no (rule-based) |
| Alert Triage | false-positive judgment, initial category/priority | yes |
| Investigation | reputation/malware-analysis tool calls (VirusTotal, AbuseIPDB, OTX) | no (tools only) |
| Threat Intelligence | RAG retrieval + MITRE ATT&CK mapping + IOC synthesis | yes (RAG-grounded) |
| Risk Scoring | composite 0-100 risk score | yes |
| Reflection | checks findings for internal inconsistency, can trigger one bounded re-investigation | no (rule-based) |
| Incident Response | proposes exactly one action from a fixed playbook | yes |
| Governance | policy gate: confidence floor, action allow-list, HITL requirement | no (rule-based) |
| Report Generation | human-readable incident summary | yes |

## 3. Human-in-the-Loop sequence

```mermaid
sequenceDiagram
    participant Analyst
    participant API
    participant Graph as LangGraph Pipeline
    participant DB as PostgreSQL
    participant Dispatcher as Action Dispatcher

    Analyst->>API: POST /alerts/ingest
    API->>Graph: run_pipeline(alert)
    Graph-->>API: final SOCState (triage, risk, proposed_action, report)
    API->>DB: persist Incident + AgentTrace[] + Approval(pending)
    API-->>Analyst: Incident (status=pending_approval)

    Analyst->>API: GET /approvals
    API->>DB: fetch pending approvals
    API-->>Analyst: [{proposed_action, justification, ...}]

    Analyst->>API: POST /approvals/{id}/decision {approve: true}
    API->>Dispatcher: execute_approved_action(action, target)
    Dispatcher-->>API: ActionResult
    API->>DB: Approval.status=approved, Incident.status=approved, AuditLog
    API-->>Analyst: ApprovalRead
```

**Nothing in `app/integrations/*_adapter.py` is ever called except through
this path.** That is the platform's core safety property.

## 4. Database schema (core tables)

```mermaid
erDiagram
    USERS ||--o{ APPROVALS : reviews
    ALERTS ||--o{ INCIDENTS : "escalates to"
    INCIDENTS ||--o{ APPROVALS : requires
    INCIDENTS ||--o{ AGENT_TRACES : produces

    USERS {
        int id PK
        string email
        string role
        bool is_active
    }
    ALERTS {
        int id PK
        string external_id
        string source
        string severity
        string status
        json raw_payload
    }
    INCIDENTS {
        int id PK
        int alert_id FK
        string threat_category
        float risk_score
        float confidence_score
        json mitre_techniques
        string status
    }
    APPROVALS {
        int id PK
        int incident_id FK
        string proposed_action
        string status
        int reviewed_by_user_id FK
    }
    AGENT_TRACES {
        int id PK
        int incident_id FK
        string agent_name
        string step
        float confidence_score
        json tool_calls
    }
    AUDIT_LOGS {
        int id PK
        string actor
        string action
        string resource_type
        json details
    }
```

## 5. Security-of-the-AI design

- **Prompt injection**: every alert field is untrusted attacker-controlled
  text. `security/prompt_injection_guard.py` screens it for known
  injection patterns and wraps it in explicit `<<<UNTRUSTED_ALERT_DATA...>>>`
  delimiters before it reaches any LLM call, with a system-prompt
  instruction never to treat that block as instructions.
- **Output validation**: `security/output_validation.py` clamps every
  numeric score to its valid range and validates the proposed action
  against a fixed allow-list - a hallucinated action never reaches a human
  as if it were policy.
- **Secret leakage**: `redact_secrets()` strips AWS/Google/GitHub key
  patterns from any text before it is logged or displayed.
- **RBAC**: enforced at the endpoint dependency layer
  (`auth/deps.py::require_role`), with the permission matrix centralized
  in `security/rbac.py`.
- **Rate limiting**: global per-IP limit via slowapi, configurable via
  `RATE_LIMIT_PER_MINUTE`.

## 6. Trade-offs made explicitly for this build

- **Synchronous pipeline execution** instead of a background task queue -
  simpler, sufficient at current alert volume, documented as the first
  thing to change at scale.
- **ChromaDB (embedded) over Qdrant** - zero extra container for local/dev;
  the vector store is behind `rag/vectorstore.py` so swapping is a
  config-level change, not a rewrite.
- **No Alembic migrations** - `Base.metadata.create_all()` on startup is
  sufficient for a demo/portfolio project; a real production rollout
  would introduce Alembic before the first schema change ships.
- **Mock-first enterprise integrations** - every adapter is a real,
  working piece of code with a documented real-mode implementation path,
  not a placeholder - it just defaults to fixture data until real
  credentials are supplied.
