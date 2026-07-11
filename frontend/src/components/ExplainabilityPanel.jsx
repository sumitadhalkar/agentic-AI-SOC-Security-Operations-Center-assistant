// File: src/components/ExplainabilityPanel.jsx
// Purpose: Renders the ordered list of agent reasoning traces for a single
// incident - the platform's core "explainability" surface, showing what
// each agent saw, decided, and how confident it was.

import ConfidenceScore from "./ConfidenceScore";

export default function ExplainabilityPanel({ traces }) {
  if (!traces || traces.length === 0) {
    return <p className="text-sm text-slate-500">No agent trace recorded yet.</p>;
  }

  return (
    <div className="space-y-3">
      {traces.map((trace) => (
        <div key={trace.id} className="border border-soc-border rounded-lg p-3 bg-soc-panel">
          <div className="flex items-center justify-between mb-1">
            <div>
              <span className="text-sm font-semibold text-sky-300">{trace.agent_name}</span>
              <span className="text-xs text-slate-500 ml-2">{trace.step}</span>
            </div>
            <ConfidenceScore value={trace.confidence_score} />
          </div>
          <p className="text-sm text-slate-300">{trace.reasoning}</p>
          {trace.tool_calls?.length > 0 && (
            <div className="mt-2 flex flex-wrap gap-1">
              {trace.tool_calls.map((call, idx) => (
                <span
                  key={idx}
                  className="text-[11px] px-1.5 py-0.5 rounded bg-slate-800 border border-soc-border text-slate-400"
                >
                  {call.tool || call.tool_name} · {call.success ? "ok" : "failed"}
                  {call.used_mock ? " (mock)" : ""}
                </span>
              ))}
            </div>
          )}
          <div className="mt-1 text-[11px] text-slate-600">{trace.duration_ms}ms</div>
        </div>
      ))}
    </div>
  );
}
