// File: src/pages/Analytics.jsx
// Purpose: Analytics Dashboard - breakdowns by severity, status, and
// threat category, backing TechCorp's headline "false positive reduction"
// story with real numbers from ingested data.

import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

function BreakdownTable({ title, data }) {
  const entries = Object.entries(data || {});
  return (
    <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
      <h2 className="text-sm font-semibold text-slate-300 mb-3">{title}</h2>
      {entries.length === 0 && <p className="text-sm text-slate-500">No data yet.</p>}
      <div className="space-y-1">
        {entries.map(([key, value]) => (
          <div key={key} className="flex items-center justify-between text-sm">
            <span className="text-slate-400">{key}</span>
            <span className="text-slate-200 font-mono">{value}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function Analytics() {
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    apiRequest("/analytics/summary").then(setSummary);
  }, []);

  if (!summary) return <div className="text-slate-500">Loading analytics...</div>;

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Analytics</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
          <div className="text-xs text-slate-500">Total Alerts</div>
          <div className="text-2xl font-bold">{summary.total_alerts}</div>
        </div>
        <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
          <div className="text-xs text-slate-500">Total Incidents</div>
          <div className="text-2xl font-bold">{summary.total_incidents}</div>
        </div>
        <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
          <div className="text-xs text-slate-500">False Positive Rate</div>
          <div className="text-2xl font-bold">{Math.round(summary.false_positive_rate * 100)}%</div>
        </div>
        <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
          <div className="text-xs text-slate-500">Avg Risk Score</div>
          <div className="text-2xl font-bold">{summary.avg_risk_score}</div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <BreakdownTable title="Alerts by Severity" data={summary.alerts_by_severity} />
        <BreakdownTable title="Incidents by Status" data={summary.incidents_by_status} />
        <BreakdownTable title="Incidents by Threat Category" data={summary.incidents_by_threat_category} />
      </div>
    </div>
  );
}
