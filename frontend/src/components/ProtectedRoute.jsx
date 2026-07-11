// File: src/components/ProtectedRoute.jsx
// Purpose: Route guard - redirects to /login when unauthenticated, and can
// additionally require a specific permission (e.g. "manage_users").

import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ children, requirePermission }) {
  const { user, loading, hasPermission } = useAuth();

  if (loading) {
    return <div className="p-8 text-slate-400">Loading...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (requirePermission && !hasPermission(requirePermission)) {
    return <div className="p-8 text-red-400">You do not have permission to view this page.</div>;
  }
  return children;
}
