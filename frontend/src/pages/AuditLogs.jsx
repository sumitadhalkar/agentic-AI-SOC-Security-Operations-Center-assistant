// File: src/pages/AuditLogs.jsx
// Purpose: Read-only audit trail viewer - every login, approval decision,
// and alert ingestion is recorded here for compliance/forensics.

import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

export default function AuditLogs() {
  const [logs, setLogs] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    apiRequest("/audit-logs").then(setLogs).catch((err) => setError(err.message));
  }, []);

  if (error) return <div className="text-red-400">{error}</div>;

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Audit Logs</h1>
      <div className="bg-soc-panel border border-soc-border rounded-xl overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-slate-500 text-xs uppercase">
            <tr>
              <th className="text-left px-3 py-2">Time</th>
              <th className="text-left px-3 py-2">Actor</th>
              <th className="text-left px-3 py-2">Action</th>
              <th className="text-left px-3 py-2">Resource</th>
            </tr>
          </thead>
          <tbody>
            {logs.map((log) => (
              <tr key={log.id} className="border-t border-soc-border">
                <td className="px-3 py-2 text-slate-500 whitespace-nowrap">
                  {new Date(log.created_at).toLocaleString()}
                </td>
                <td className="px-3 py-2 text-slate-300">{log.actor}</td>
                <td className="px-3 py-2 text-sky-300">{log.action}</td>
                <td className="px-3 py-2 text-slate-500">
                  {log.resource_type} {log.resource_id}
                </td>
              </tr>
            ))}
            {logs.length === 0 && (
              <tr>
                <td colSpan={4} className="px-3 py-4 text-center text-slate-500">
                  No audit events yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
