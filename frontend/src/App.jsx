// File: src/App.jsx
// Purpose: Top-level route table.

import { BrowserRouter, Route, Routes } from "react-router-dom";
import Layout from "./components/Layout";
import ProtectedRoute from "./components/ProtectedRoute";
import { AuthProvider } from "./context/AuthContext";
import AgentLogs from "./pages/AgentLogs";
import AlertQueue from "./pages/AlertQueue";
import Analytics from "./pages/Analytics";
import ApprovalScreen from "./pages/ApprovalScreen";
import AuditLogs from "./pages/AuditLogs";
import Dashboard from "./pages/Dashboard";
import IncidentDetail from "./pages/IncidentDetail";
import KnowledgeSearch from "./pages/KnowledgeSearch";
import Login from "./pages/Login";
import Settings from "./pages/Settings";
import UserManagement from "./pages/UserManagement";

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            element={
              <ProtectedRoute>
                <Layout />
              </ProtectedRoute>
            }
          >
            <Route path="/" element={<Dashboard />} />
            <Route path="/alerts" element={<AlertQueue />} />
            <Route path="/incidents/:incidentId" element={<IncidentDetail />} />
            <Route path="/approvals" element={<ApprovalScreen />} />
            <Route path="/agent-logs" element={<AgentLogs />} />
            <Route path="/knowledge" element={<KnowledgeSearch />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/audit-logs" element={<AuditLogs />} />
            <Route
              path="/users"
              element={
                <ProtectedRoute requirePermission="manage_users">
                  <UserManagement />
                </ProtectedRoute>
              }
            />
            <Route path="/settings" element={<Settings />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}
