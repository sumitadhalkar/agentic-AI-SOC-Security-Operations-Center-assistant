// File: src/pages/IncidentDetail.jsx
// Purpose: Incident Detail + Investigation + MITRE Mapping + Explainability
// Panel, all on one page - everything an analyst needs to review a single
// incident before it reaches the Human Approval screen.

import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { apiRequest } from "../api/client";
import ExplainabilityPanel from "../components/ExplainabilityPanel";
import RiskBadge from "../components/RiskBadge";

export default function IncidentDetail() {
  const { incidentId } = useParams();
  const [incident, setIncident] = useState(null);
  const [traces, setTraces] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      apiRequest(`/incidents/${incidentId}`),
      apiRequest(`/incidents/${incidentId}/traces`),
    ])
      .then(([incidentData, traceData]) => {
        setIncident(incidentData);
        setTraces(traceData);
      })
      .catch((err) => setError(err.message));
  }, [incidentId]);

  if (error) return <div className="text-red-400">{error}</div>;
  if (!incident) return <div className="text-slate-500">Loading incident...</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">{incident.title}</h1>
          <p className="text-sm text-slate-500">
            {incident.threat_category} · {incident.status}
          </p>
        </div>
        <RiskBadge score={incident.risk_score} />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
          <h2 className="text-sm font-semibold text-slate-300 mb-2">Incident Summary</h2>
          <p className="text-sm text-slate-300 whitespace-pre-wrap">{incident.summary || "No summary generated."}</p>
          <div className="mt-3 text-xs text-slate-500">
            Confidence: {Math.round(incident.confidence_score * 100)}% · Recommended response:{" "}
            <span className="text-sky-300">{incident.recommended_response || "n/a"}</span>
          </div>
        </div>

        <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
          <h2 className="text-sm font-semibold text-slate-300 mb-2">MITRE ATT&CK Mapping</h2>
          {incident.mitre_techniques?.length ? (
            <ul className="space-y-1">
              {incident.mitre_techniques.map((t) => (
                <li key={t.id} className="text-sm text-slate-300">
                  <span className="text-sky-300 font-mono">{t.id}</span> - {t.name}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-slate-500">No techniques mapped.</p>
          )}
        </div>

        <div className="bg-soc-panel border border-soc-border rounded-xl p-4 lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-300 mb-2">Threat Intelligence</h2>
          <pre className="text-xs text-slate-400 whitespace-pre-wrap overflow-x-auto">
            {JSON.stringify(incident.threat_intel, null, 2)}
          </pre>
        </div>

        <div className="lg:col-span-2">
          <h2 className="text-sm font-semibold text-slate-300 mb-2">Agent Explainability Panel</h2>
          <ExplainabilityPanel traces={traces} />
        </div>
      </div>
    </div>
  );
}
