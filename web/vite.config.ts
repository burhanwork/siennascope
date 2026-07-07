import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Relative base so the same static build works at a domain root or under a
// project subpath (e.g. GitHub Pages) with no extra configuration.
export default defineConfig({
  plugins: [react()],
  base: "./",
  build: {
    outDir: "dist",
    chunkSizeWarningLimit: 1200,
  },
});
