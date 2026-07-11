// File: src/pages/AgentLogs.jsx
// Purpose: Cross-incident feed of every agent's reasoning trace - lets an
// analyst watch the whole SOC's AI activity, filterable by agent name.

import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import ConfidenceScore from "../components/ConfidenceScore";

const AGENTS = [
  "planning_agent", "triage_agent", "investigation_agent", "threat_intel_agent",
  "risk_scoring_agent", "reflection_agent", "incident_response_agent", "governance_agent",
  "report_generation_agent",
];

export default function AgentLogs() {
  const [traces, setTraces] = useState([]);
  const [agentFilter, setAgentFilter] = useState("");

  useEffect(() => {
    const query = agentFilter ? `?agent_name=${agentFilter}` : "";
    apiRequest(`/agents/traces${query}`).then(setTraces);
  }, [agentFilter]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Agent Logs</h1>
        <select
          value={agentFilter}
          onChange={(e) => setAgentFilter(e.target.value)}
          className="px-2 py-1 text-xs rounded bg-slate-900 border border-soc-border"
        >
          <option value="">All agents</option>
          {AGENTS.map((agent) => (
            <option key={agent} value={agent}>{agent}</option>
          ))}
        </select>
      </div>

      <div className="space-y-2">
        {traces.map((trace) => (
          <div key={trace.id} className="bg-soc-panel border border-soc-border rounded-xl p-3">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-sm font-semibold text-sky-300">{trace.agent_name}</span>
                <span className="text-xs text-slate-500 ml-2">{trace.step}</span>
                {trace.incident_id && (
                  <span className="text-xs text-slate-600 ml-2">incident #{trace.incident_id}</span>
                )}
              </div>
              <ConfidenceScore value={trace.confidence_score} />
            </div>
            <p className="text-sm text-slate-300 mt-1">{trace.reasoning}</p>
            <div className="text-[11px] text-slate-600 mt-1">
              {new Date(trace.created_at).toLocaleString()} · {trace.duration_ms}ms
            </div>
          </div>
        ))}
        {traces.length === 0 && <p className="text-sm text-slate-500">No agent activity recorded yet.</p>}
      </div>
    </div>
  );
}
