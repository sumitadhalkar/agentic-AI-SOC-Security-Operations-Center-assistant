// File: src/context/AuthContext.jsx
// Purpose: App-wide auth state - current user, login/logout, and the
// permission set used to conditionally render admin/analyst-only UI.

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, getStoredToken, setStoredToken } from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [permissions, setPermissions] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadCurrentUser = useCallback(async () => {
    if (!getStoredToken()) {
      setLoading(false);
      return;
    }
    try {
      const [me, perms] = await Promise.all([
        apiRequest("/auth/me"),
        apiRequest("/users/me/permissions"),
      ]);
      setUser(me);
      setPermissions(perms.permissions || []);
    } catch {
      setStoredToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCurrentUser();
  }, [loadCurrentUser]);

  const login = useCallback(async (email, password) => {
    const result = await apiRequest("/auth/login", { method: "POST", body: { email, password } });
    setStoredToken(result.access_token);
    setUser(result.user);
    const perms = await apiRequest("/users/me/permissions");
    setPermissions(perms.permissions || []);
    return result.user;
  }, []);

  const logout = useCallback(() => {
    setStoredToken(null);
    setUser(null);
    setPermissions([]);
  }, []);

  const hasPermission = useCallback((permission) => permissions.includes(permission), [permissions]);

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, hasPermission }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
