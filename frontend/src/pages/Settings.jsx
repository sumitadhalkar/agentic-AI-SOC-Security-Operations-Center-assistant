// File: src/pages/Settings.jsx
// Purpose: Account + platform mode overview - which LLM provider is active,
// whether enterprise integrations are mocked, and the current user's role
// and permission set.

import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";
import { useAuth } from "../context/AuthContext";

export default function Settings() {
  const { user, hasPermission } = useAuth();
  const [health, setHealth] = useState(null);

  useEffect(() => {
    fetch("/health")
      .then((res) => res.json())
      .then(setHealth)
      .catch(() => setHealth(null));
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Settings</h1>

      <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
        <h2 className="text-sm font-semibold text-slate-300 mb-3">Account</h2>
        <div className="text-sm text-slate-300">{user?.full_name}</div>
        <div className="text-sm text-slate-500">{user?.email}</div>
        <div className="text-sm text-slate-500">Role: {user?.role}</div>
      </div>

      <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
        <h2 className="text-sm font-semibold text-slate-300 mb-3">Platform Mode</h2>
        {health ? (
          <>
            <div className="text-sm text-slate-300">Environment: {health.environment}</div>
            <div className="text-sm text-slate-300">LLM Provider: {health.llm_provider}</div>
          </>
        ) : (
          <p className="text-sm text-slate-500">Unable to reach backend health endpoint.</p>
        )}
      </div>

      <div className="bg-soc-panel border border-soc-border rounded-xl p-4">
        <h2 className="text-sm font-semibold text-slate-300 mb-2">RBAC Notes</h2>
        <p className="text-xs text-slate-500">
          Roles: admin (full access + user management), analyst (triage + approvals), viewer (read-only).
          You can manage users: {hasPermission("manage_users") ? "yes" : "no"}.
        </p>
      </div>
    </div>
  );
}
