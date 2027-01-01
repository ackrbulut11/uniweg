import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "localhost", // not reachable from the network
    port: 5173,
    strictPort: true,
    // xfwd passes on the real client address, which the review API checks.
    proxy: { "/api": { target: "http://127.0.0.1:8000", xfwd: true } },
  },
  test: { environment: "jsdom", globals: true, setupFiles: "./src/test-setup.ts" },
});
