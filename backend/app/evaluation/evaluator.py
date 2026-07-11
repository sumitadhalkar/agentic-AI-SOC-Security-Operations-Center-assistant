"""
File: app/evaluation/evaluator.py
Purpose: Evaluation pipeline for agent output quality. Two levels:
(1) per-run evaluation of a single SOCState right after the graph finishes
    (used to flag low-quality runs for analyst attention), and
(2) aggregate evaluation over historical incidents (used by the Analytics
    dashboard to track whether AI confidence correlates with analyst
    approval decisions over time - a proxy for model calibration).
"""
from collections import defaultdict

from sqlalchemy.orm import Session

from app.agents.state import SOCState
from app.models.approval import Approval, ApprovalStatus
from app.models.incident import Incident


def evaluate_pipeline_run(state: SOCState) -> dict:
    traces = state.get("traces", [])
    confidences = [t["confidence_score"] for t in traces if t.get("confidence_score") is not None]
    reflection = state.get("reflection", {})

    return {
        "step_count": len(traces),
        "avg_confidence": round(sum(confidences) / len(confidences), 3) if confidences else 0.0,
        "min_confidence": round(min(confidences), 3) if confidences else 0.0,
        "total_duration_ms": sum(t.get("duration_ms", 0) for t in traces),
        "flagged_for_review": bool(reflection.get("concerns")) or (confidences and min(confidences) < 0.4),
        "reflection_concerns": reflection.get("concerns", []),
    }


def evaluate_historical_calibration(db: Session, limit: int = 500) -> dict:
    """Compares the AI's proposed-action confidence against whether analysts
    actually approved that action - a simple calibration signal: well
    calibrated means high-confidence proposals get approved more often."""
    rows = (
        db.query(Approval, Incident)
        .join(Incident, Approval.incident_id == Incident.id)
        .filter(Approval.status != ApprovalStatus.PENDING)
        .order_by(Approval.created_at.desc())
        .limit(limit)
        .all()
    )

    buckets = defaultdict(lambda: {"approved": 0, "total": 0})
    for approval, incident in rows:
        confidence_bucket = "high" if incident.confidence_score >= 0.7 else "medium" if incident.confidence_score >= 0.4 else "low"
        buckets[confidence_bucket]["total"] += 1
        if approval.status == ApprovalStatus.APPROVED:
            buckets[confidence_bucket]["approved"] += 1

    calibration = {
        bucket: {
            **counts,
            "approval_rate": round(counts["approved"] / counts["total"], 2) if counts["total"] else None,
        }
        for bucket, counts in buckets.items()
    }
    return {"sample_size": len(rows), "calibration_by_confidence_bucket": calibration}
