"""
File: app/memory/long_term_memory.py
Purpose: Long-term memory over analyst decisions. Every Approval row IS the
platform's persisted long-term memory - this module summarizes it into a
form agents/analysts can act on: "analysts have historically approved 80%
of isolate_host proposals for ransomware incidents". The API service layer
computes this once per pipeline run and injects it into the initial graph
state (state["long_term_memory_context"]), keeping agents DB-free while
still benefiting from institutional memory that accumulates over time.
"""
from collections import defaultdict

from sqlalchemy.orm import Session

from app.models.approval import Approval, ApprovalStatus
from app.models.incident import Incident


def summarize_recent_feedback(db: Session, limit: int = 500) -> dict:
    """Returns {threat_category: {"approved": n, "rejected": n, "approval_rate": f}}
    over the most recent reviewed approvals, joined back to their incident's
    threat_category."""
    rows = (
        db.query(Approval, Incident)
        .join(Incident, Approval.incident_id == Incident.id)
        .filter(Approval.status != ApprovalStatus.PENDING)
        .order_by(Approval.created_at.desc())
        .limit(limit)
        .all()
    )

    tally: dict = defaultdict(lambda: {"approved": 0, "rejected": 0})
    for approval, incident in rows:
        category = incident.threat_category or "uncategorized"
        if approval.status == ApprovalStatus.APPROVED:
            tally[category]["approved"] += 1
        elif approval.status == ApprovalStatus.REJECTED:
            tally[category]["rejected"] += 1

    summary = {}
    for category, counts in tally.items():
        total = counts["approved"] + counts["rejected"]
        summary[category] = {
            **counts,
            "approval_rate": round(counts["approved"] / total, 2) if total else None,
        }
    return summary
