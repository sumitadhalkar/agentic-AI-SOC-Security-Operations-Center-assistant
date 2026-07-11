// File: src/pages/UserManagement.jsx
// Purpose: Admin-only user management - create SOC accounts and assign
// RBAC roles (admin/analyst/viewer). Gated by the "manage_users"
// permission via ProtectedRoute in App.jsx.

import { useEffect, useState } from "react";
import { apiRequest } from "../api/client";

const ROLES = ["admin", "analyst", "viewer"];

const EMPTY_FORM = { email: "", full_name: "", password: "", role: "viewer" };

export default function UserManagement() {
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");

  async function loadUsers() {
    setUsers(await apiRequest("/users"));
  }

  useEffect(() => {
    loadUsers();
  }, []);

  async function handleCreate(event) {
    event.preventDefault();
    setError("");
    try {
      await apiRequest("/users", { method: "POST", body: form });
      setForm(EMPTY_FORM);
      await loadUsers();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDeactivate(userId) {
    await apiRequest(`/users/${userId}/deactivate`, { method: "PATCH" });
    await loadUsers();
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">User Management</h1>

      <form onSubmit={handleCreate} className="bg-soc-panel border border-soc-border rounded-xl p-4 grid grid-cols-1 md:grid-cols-4 gap-3">
        <input
          placeholder="Full name"
          required
          value={form.full_name}
          onChange={(e) => setForm({ ...form, full_name: e.target.value })}
          className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
        />
        <input
          placeholder="Email"
          type="email"
          required
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
        />
        <input
          placeholder="Temporary password"
          type="password"
          required
          value={form.password}
          onChange={(e) => setForm({ ...form, password: e.target.value })}
          className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
        />
        <select
          value={form.role}
          onChange={(e) => setForm({ ...form, role: e.target.value })}
          className="px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
        >
          {ROLES.map((role) => (
            <option key={role} value={role}>{role}</option>
          ))}
        </select>
        <button type="submit" className="md:col-span-4 py-2 rounded bg-sky-600 hover:bg-sky-500 text-sm font-semibold">
          Create user
        </button>
        {error && <div className="md:col-span-4 text-sm text-red-400">{error}</div>}
      </form>

      <div className="bg-soc-panel border border-soc-border rounded-xl overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="text-slate-500 text-xs uppercase">
            <tr>
              <th className="text-left px-3 py-2">Name</th>
              <th className="text-left px-3 py-2">Email</th>
              <th className="text-left px-3 py-2">Role</th>
              <th className="text-left px-3 py-2">Status</th>
              <th className="text-left px-3 py-2"></th>
            </tr>
          </thead>
          <tbody>
            {users.map((user) => (
              <tr key={user.id} className="border-t border-soc-border">
                <td className="px-3 py-2 text-slate-200">{user.full_name}</td>
                <td className="px-3 py-2 text-slate-400">{user.email}</td>
                <td className="px-3 py-2 text-slate-400">{user.role}</td>
                <td className="px-3 py-2 text-slate-400">{user.is_active ? "active" : "deactivated"}</td>
                <td className="px-3 py-2">
                  {user.is_active && (
                    <button onClick={() => handleDeactivate(user.id)} className="text-xs text-red-400 hover:text-red-300">
                      Deactivate
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
