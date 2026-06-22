import { defineConfig, devices } from "@playwright/test";

// Zwei Betriebsarten:
//  - E2E_BASE_URL gesetzt  -> gegen laufende Server testen (z. B. lokale Preview, echtes Backend)
//  - sonst                 -> Playwright startet Mock-Backend (Port 8090) + Frontend (Port 5300) selbst (CI)
const BASE = process.env.E2E_BASE_URL;

export default defineConfig({
  testDir: "./e2e",
  timeout: 120_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  use: {
    baseURL: BASE || "http://localhost:5300",
    trace: "on-first-retry",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: BASE
    ? undefined
    : [
        {
          command: "python -m uvicorn app.main:app --port 8090",
          cwd: "../backend",
          env: { MOCK_MODE: "1", DISABLE_BROWSER: "1" },
          url: "http://localhost:8090/healthz",
          reuseExistingServer: !process.env.CI,
          timeout: 120_000,
        },
        {
          command: "npm run dev",
          env: { VITE_PROXY_TARGET: "http://localhost:8090", VITE_PORT: "5300" },
          url: "http://localhost:5300",
          reuseExistingServer: !process.env.CI,
          timeout: 120_000,
        },
      ],
});
