// File: src/pages/KnowledgeSearch.jsx
// Purpose: RAG-backed Knowledge Search - lets an analyst query the local
// MITRE ATT&CK + threat intel knowledge base directly, same retrieval path
// the Threat Intelligence Agent uses internally.

import { useState } from "react";
import { apiRequest } from "../api/client";

export default function KnowledgeSearch() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function handleSearch(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const response = await apiRequest("/knowledge/search", { method: "POST", body: { query, top_k: 5 } });
      setResults(response.results);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">Knowledge Search</h1>
      <form onSubmit={handleSearch} className="flex gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="e.g. ransomware containment, phishing indicators, T1078"
          className="flex-1 px-3 py-2 rounded bg-slate-900 border border-soc-border text-sm"
          required
        />
        <button
          type="submit"
          disabled={busy}
          className="px-4 py-2 rounded bg-sky-600 hover:bg-sky-500 disabled:opacity-50 text-sm font-semibold"
        >
          {busy ? "Searching..." : "Search"}
        </button>
      </form>

      {error && <div className="text-sm text-red-400">{error}</div>}

      {results && (
        <div className="space-y-3">
          {results.length === 0 && <p className="text-sm text-slate-500">No matches found.</p>}
          {results.map((chunk, idx) => (
            <div key={idx} className="bg-soc-panel border border-soc-border rounded-xl p-4">
              <div className="flex items-center justify-between mb-1">
                <span className="text-xs text-sky-300 uppercase">{chunk.source}</span>
                <span className="text-xs text-slate-500">score {chunk.score}</span>
              </div>
              <p className="text-sm text-slate-300">{chunk.text}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
