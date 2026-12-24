import { defineConfig } from "@playwright/test";

// E2E tests against DEMO API (tests/e2e/demo_api.py: real API + in-memory runner) and Next.js build.
// Requires prior `npm run build`. Browsers path: PLAYWRIGHT_BROWSERS_PATH (e.g. /tmp/pw-browsers).
export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  use: { baseURL: "http://127.0.0.1:3000" },
  webServer: [
    {
      command: "cd ../.. && PYTHONPATH=src:. .venv/bin/python -m tests.e2e.demo_api",
      url: "http://127.0.0.1:8000/healthz",
      reuseExistingServer: true,
    },
    { command: "npx next start -p 3000", url: "http://127.0.0.1:3000/login", reuseExistingServer: true },
  ],
});
