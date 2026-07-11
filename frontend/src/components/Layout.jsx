// File: src/components/Layout.jsx
// Purpose: App shell - left navigation sidebar + top bar with the current
// user and logout, wrapping every authenticated page via <Outlet/>.

import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", end: true },
  { to: "/alerts", label: "Alert Queue" },
  { to: "/approvals", label: "Human Approval" },
  { to: "/agent-logs", label: "Agent Logs" },
  { to: "/knowledge", label: "Knowledge Search" },
  { to: "/analytics", label: "Analytics" },
  { to: "/audit-logs", label: "Audit Logs" },
  { to: "/users", label: "User Management", permission: "manage_users" },
  { to: "/settings", label: "Settings" },
];

export default function Layout() {
  const { user, logout, hasPermission } = useAuth();

  return (
    <div className="flex min-h-screen bg-soc-bg">
      <aside className="w-60 shrink-0 border-r border-soc-border bg-soc-panel flex flex-col">
        <div className="px-4 py-4 border-b border-soc-border">
          <div className="text-sky-400 font-bold text-sm tracking-wide">TECHCORP</div>
          <div className="text-slate-500 text-xs">AI SOC Platform</div>
        </div>
        <nav className="flex-1 py-2">
          {NAV_ITEMS.filter((item) => !item.permission || hasPermission(item.permission)).map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.end}
              className={({ isActive }) =>
                `block px-4 py-2 text-sm border-l-2 ${
                  isActive
                    ? "border-sky-400 bg-slate-800 text-sky-300"
                    : "border-transparent text-slate-400 hover:bg-slate-800/60 hover:text-slate-200"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="px-4 py-3 border-t border-soc-border text-xs text-slate-500">
          <div className="text-slate-300">{user?.full_name}</div>
          <div>{user?.role}</div>
          <button onClick={logout} className="mt-2 text-red-400 hover:text-red-300">
            Log out
          </button>
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <div className="p-6 max-w-7xl mx-auto">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
