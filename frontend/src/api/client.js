// File: src/api/client.js
// Purpose: Single fetch wrapper for the whole app - attaches the JWT
// bearer token, normalizes error handling, and centralizes the API prefix
// so every page calls apiRequest(path) instead of raw fetch().

const API_PREFIX = "/api/v1";
const TOKEN_STORAGE_KEY = "techcorp_soc_token";

export function getStoredToken() {
  return localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export async function apiRequest(path, { method = "GET", body, headers = {} } = {}) {
  const token = getStoredToken();
  const response = await fetch(`${API_PREFIX}${path}`, {
    method,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...headers,
    },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });

  if (response.status === 401) {
    setStoredToken(null);
    window.location.href = "/login";
    throw new Error("Session expired - please log in again.");
  }

  const contentType = response.headers.get("content-type") || "";
  const payload = contentType.includes("application/json") ? await response.json() : null;

  if (!response.ok) {
    throw new Error(payload?.detail || `Request to ${path} failed with status ${response.status}.`);
  }
  return payload;
}
