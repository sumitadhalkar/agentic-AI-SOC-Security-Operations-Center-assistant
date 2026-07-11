// File: src/pages/ApprovalScreen.jsx
// Purpose: The Human-in-the-Loop gate's UI. Every action proposed by the
// Incident Response Agent lands here, pending, until an analyst approves
// or rejects it - nothing in app/integrations/ executes before that.

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";

export default function ApprovalScreen() {
  const [approvals, setApprovals] = useState([]);
  const [notes, setNotes] = useState({});
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");

  async function loadApprovals() {
    const data = await apiRequest("/approvals");
    setApprovals(data);
  }

  useEffect(() => {
    loadApprovals();
  }, []);

  async function handleDecision(approvalId, approve) {
    setBusyId(approvalId);
    setError("");
    try {
      await apiRequest(`/approvals/${approvalId}/decision`, {
        method: "POST",
        body: { approve, review_notes: notes[approvalId] || "" },
      });
      await loadApprovals();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Human Approval Queue</h1>
      <p className="text-sm text-slate-500">
        Every action below was proposed by the AI pipeline and gated by the Governance Agent - none has executed yet.
      </p>

      {error && <div className="text-sm text-red-400 bg-red-950/40 border border-red-900 rounded p-2">{error}</div>}

      {approvals.length === 0 && (
        <div className="text-sm text-slate-500 bg-soc-panel border border-soc-border rounded-xl p-4">
          No pending approvals. Ingest an alert from the Alert Queue to generate one.
        </div>
      )}

      <div className="space-y-3">
        {approvals.map((approval) => (
          <div key={approval.id} className="bg-soc-panel border border-soc-border rounded-xl p-4">
            <div className="flex items-center justify-between mb-2">
              <div>
                <span className="text-sm font-semibold text-sky-300">{approval.proposed_action}</span>
                <Link to={`/incidents/${approval.incident_id}`} className="ml-3 text-xs text-slate-500 hover:text-slate-300">
                  view incident #{approval.incident_id}
                </Link>
              </div>
              <span className="text-xs text-slate-500">requested by {approval.requested_by_agent}</span>
            </div>
            <p className="text-sm text-slate-300 mb-3">{approval.justification}</p>
            <textarea
              placeholder="Review notes (optional)"
              value={notes[approval.id] || ""}
              onChange={(e) => setNotes({ ...notes, [approval.id]: e.target.value })}
              className="w-full mb-3 px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
              rows={2}
            />
            <div className="flex gap-2">
              <button
                disabled={busyId === approval.id}
                onClick={() => handleDecision(approval.id, true)}
                className="px-3 py-1.5 text-sm rounded bg-emerald-700 hover:bg-emerald-600 disabled:opacity-50"
              >
                Approve
              </button>
              <button
                disabled={busyId === approval.id}
                onClick={() => handleDecision(approval.id, false)}
                className="px-3 py-1.5 text-sm rounded bg-red-800 hover:bg-red-700 disabled:opacity-50"
              >
                Reject
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
