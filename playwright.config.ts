import { defineConfig } from "@playwright/test";

// The tests run on their own ports and database, apart from npm run dev.
const backend = "http://127.0.0.1:8001";
const dashboard = "http://localhost:5174";

export default defineConfig({
  testDir: "e2e",
  outputDir: "e2e/test-results",
  reporter: "list",
  use: { baseURL: dashboard },
  webServer: [
    {
      command:
        "uv run -m backend.seed && uv run -m uvicorn backend.main:app --port 8001",
      env: { UNDERCOVER_DB: "e2e/e2e.db" },
      url: `${backend}/api/health`,
    },
    {
      command: "npx vite dashboard --port 5174 --strictPort",
      env: { BACKEND_URL: backend },
      url: dashboard,
    },
  ],
});
