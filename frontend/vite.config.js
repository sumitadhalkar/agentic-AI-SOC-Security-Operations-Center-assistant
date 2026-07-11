import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// File: vite.config.js
// Purpose: Vite dev server proxies /api to the FastAPI backend so the
// frontend can call relative paths in both dev and Docker Compose.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: process.env.VITE_API_PROXY_TARGET || "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
