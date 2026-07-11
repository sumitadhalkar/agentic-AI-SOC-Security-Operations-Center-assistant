// File: src/pages/Dashboard.jsx
// Purpose: SOC Dashboard - the landing page. Headline KPIs plus the
// highest-risk open incidents, so an analyst's first five seconds answer
// "what needs my attention right now."

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { apiRequest } from "../api/client";
import RiskBadge from "../components/RiskBadge";

function StatCard({ label, value, hint }) {
  return (
    <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="text-2xl font-bold text-slate-100 mt-1">{value}</div>
      {hint && <div className="text-xs text-slate-500 mt-1">{hint}</div>}
    </div>
  );
}

export default function Dashboard() {
  const [summary, setSummary] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([apiRequest("/analytics/summary"), apiRequest("/incidents")])
      .then(([summaryData, incidentData]) => {
        setSummary(summaryData);
        setIncidents(incidentData.slice(0, 8));
      })
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="text-red-400">{error}</div>;
  if (!summary) return <div className="text-slate-500">Loading dashboard...</div>;

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">SOC Dashboard</h1>

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <StatCard label="Total Alerts" value={summary.total_alerts} />
        <StatCard
          label="False Positive Rate"
          value={`${Math.round(summary.false_positive_rate * 100)}%`}
          hint="auto-dismissed by AI triage"
        />
        <StatCard label="Pending Approvals" value={summary.pending_approvals} hint="awaiting analyst review" />
        <StatCard label="Avg Risk Score" value={summary.avg_risk_score} />
      </div>

      <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
        <h2 className="text-sm font-semibold text-slate-300 mb-3">Highest-Risk Incidents</h2>
        <div className="space-y-2">
          {incidents.length === 0 && <p className="text-sm text-slate-500">No incidents yet - ingest an alert to get started.</p>}
          {incidents.map((incident) => (
            <Link
              key={incident.id}
              to={`/incidents/${incident.id}`}
              className="flex items-center justify-between px-3 py-2 rounded border border-soc-border hover:bg-slate-800/60"
            >
              <div>
                <div className="text-sm text-slate-200">{incident.title}</div>
                <div className="text-xs text-slate-500">{incident.threat_category} · {incident.status}</div>
              </div>
              <RiskBadge score={incident.risk_score} />
            </Link>
          ))}
        </div>
      </div>
    </div>
  );
}
