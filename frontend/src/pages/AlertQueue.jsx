// File: src/pages/AlertQueue.jsx
// Purpose: Alert Queue - lists ingested alerts, lets an analyst pull fresh
// mock alerts from a source adapter, or submit a fully custom alert for
// the pipeline to triage. This is "Step 12: Alert Ingestion" made visible.

import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

const SOURCES = ["microsoft_sentinel", "splunk", "microsoft_defender"];
const SEVERITIES = ["low", "medium", "high", "critical"];

const EMPTY_FORM = {
  external_id: "",
  source: "microsoft_sentinel",
  title: "",
  description: "",
  severity: "medium",
  entity_ip: "",
  entity_user: "",
  entity_host: "",
};

export default function AlertQueue() {
  const [alerts, setAlerts] = useState([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [form, setForm] = useState(EMPTY_FORM);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");

  async function loadAlerts() {
    const query = statusFilter ? `?status=${statusFilter}` : "";
    const data = await apiRequest(`/alerts${query}`);
    setAlerts(data);
  }

  useEffect(() => {
    loadAlerts();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter]);

  async function handleSync(source) {
    setBusy(true);
    setMessage("");
    try {
      const created = await apiRequest(`/alerts/sync/${source}`, { method: "POST" });
      setMessage(`Synced ${created.length} new incident(s) from ${source}.`);
      await loadAlerts();
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function handleIngest(event) {
    event.preventDefault();
    setBusy(true);
    setMessage("");
    try {
      await apiRequest("/alerts/ingest", {
        method: "POST",
        body: { ...form, external_id: form.external_id || `manual-${Date.now()}` },
      });
      setMessage("Alert ingested and triaged by the agent pipeline.");
      setForm(EMPTY_FORM);
      await loadAlerts();
    } catch (err) {
      setMessage(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Alert Queue</h1>

      <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
        <h2 className="text-sm font-semibold text-slate-300 mb-3">Pull alerts from a source</h2>
        <div className="flex gap-2 flex-wrap">
          {SOURCES.map((source) => (
            <button
              key={source}
              disabled={busy}
              onClick={() => handleSync(source)}
              className="px-3 py-1.5 text-sm rounded bg-slate-800 border border-soc-border hover:bg-slate-700 disabled:opacity-50"
            >
              Sync {source}
            </button>
          ))}
        </div>
        {message && <p className="mt-3 text-xs text-sky-300">{message}</p>}
      </div>

      <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
        <h2 className="text-sm font-semibold text-slate-300 mb-3">Submit a custom alert</h2>
        <form onSubmit={handleIngest} className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <input
            placeholder="Title"
            required
            value={form.title}
            onChange={(e) => setForm({ ...form, title: e.target.value })}
            className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm md:col-span-2"
          />
          <textarea
            placeholder="Description"
            value={form.description}
            onChange={(e) => setForm({ ...form, description: e.target.value })}
            className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm md:col-span-2"
            rows={3}
          />
          <select
            value={form.severity}
            onChange={(e) => setForm({ ...form, severity: e.target.value })}
            className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
          >
            {SEVERITIES.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <input
            placeholder="Source"
            value={form.source}
            onChange={(e) => setForm({ ...form, source: e.target.value })}
            className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
          />
          <input
            placeholder="Entity IP (optional)"
            value={form.entity_ip}
            onChange={(e) => setForm({ ...form, entity_ip: e.target.value })}
            className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
          />
          <input
            placeholder="Entity Host (optional)"
            value={form.entity_host}
            onChange={(e) => setForm({ ...form, entity_host: e.target.value })}
            className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
          />
          <button
            type="submit"
            disabled={busy}
            className="md:col-span-2 py-2 rounded bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-sm font-semibold"
          >
            {busy ? "Running agent pipeline..." : "Ingest & Triage"}
          </button>
        </form>
      </div>

      <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold text-slate-300">Alerts</h2>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-2 py-1 text-xs rounded bg-slate-900 border border-soc-border"
          >
            <option value="">All statuses</option>
            <option value="new">new</option>
            <option value="triaged">triaged</option>
            <option value="pending_approval">pending_approval</option>
            <option value="dismissed_false_positive">dismissed_false_positive</option>
            <option value="closed">closed</option>
          </select>
        </div>
        <table className="w-full text-sm">
          <thead className="text-slate-500 text-xs uppercase">
            <tr>
              <th className="text-left py-1">Title</th>
              <th className="text-left py-1">Source</th>
              <th className="text-left py-1">Severity</th>
              <th className="text-left py-1">Status</th>
            </tr>
          </thead>
          <tbody>
            {alerts.map((alert) => (
              <tr key={alert.id} className="border-t border-soc-border">
                <td className="py-2 text-slate-200">{alert.title}</td>
                <td className="py-2 text-slate-500">{alert.source}</td>
                <td className="py-2 text-slate-500">{alert.severity}</td>
                <td className="py-2 text-slate-500">{alert.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
