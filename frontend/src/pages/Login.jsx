// File: src/pages/Login.jsx
// Purpose: Login screen. Real deployments would route through Microsoft
// Entra ID SSO (see backend/app/integrations/entra_id_adapter.py for the
// design-level hook); local JWT login is the default path for this demo.

import { useState } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Login() {
  const { user, login } = useAuth();
  const [email, setEmail] = useState("analyst@techcorp.local");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (user) {
    return <Navigate to="/" replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(email, password);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-soc-bg">
      <form onSubmit={handleSubmit} className="w-full max-w-sm bg-soc-panel border border-soc-border rounded-xl p-8">
        <div className="mb-6 text-center">
          <div className="text-sky-400 font-bold text-lg tracking-wide">TECHCORP</div>
          <div className="text-slate-500 text-sm">AI SOC Platform</div>
        </div>

        {error && <div className="mb-4 text-sm text-red-400 bg-red-950/40 border border-red-900 rounded p-2">{error}</div>}

        <label className="block text-xs text-slate-400 mb-1">Email</label>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          className="w-full mb-4 px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm focus:outline-none focus:border-sky-500"
          required
        />

        <label className="block text-xs text-slate-400 mb-1">Password</label>
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          className="w-full mb-6 px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm focus:outline-none focus:border-sky-500"
          required
        />

        <button
          type="submit"
          disabled={submitting}
          className="w-full py-2 rounded bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-sm font-semibold"
        >
          {submitting ? "Signing in..." : "Sign in"}
        </button>

        <p className="mt-4 text-[11px] text-slate-600 text-center">
          Default seeded analyst: analyst@techcorp.local / ChangeMe123! (change in any non-local environment)
        </p>
      </form>
    </div>
  );
}
