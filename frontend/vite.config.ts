import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Backend-Ziel des Dev-Proxys – ueberschreibbar per VITE_PROXY_TARGET (z. B. fuer E2E gegen Mock-Backend).
const target = process.env.VITE_PROXY_TARGET || "http://localhost:8077";
const port = Number(process.env.VITE_PORT || 5247);

export default defineConfig({
  plugins: [react()],
  server: {
    port,
    strictPort: true,
    proxy: {
      "/api": { target, changeOrigin: true },
      "/screenshots": { target, changeOrigin: true },
      "/share": { target, changeOrigin: true },
    },
  },
});
