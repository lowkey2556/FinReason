import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// GitHub Pages serves the site under /<repo>/; override with VITE_BASE for other hosts.
export default defineConfig({
  base: process.env.VITE_BASE ?? "/FinReason/",
  plugins: [react(), tailwindcss()],
  build: {
    rollupOptions: {
      output: { manualChunks: { charts: ["recharts"], vendor: ["react", "react-dom", "framer-motion"] } },
    },
  },
  test: { environment: "node", include: ["src/**/*.test.ts"] },
});
