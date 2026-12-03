import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const api = "http://localhost:8000";
const paths = ["/health", "/sessions", "/ledger", "/anchors", "/benchmark", "/live", "/demo"];

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      ...Object.fromEntries(paths.map((p) => [p, api])),
      "/ws": { target: "ws://localhost:8000", ws: true },
    },
  },
});
