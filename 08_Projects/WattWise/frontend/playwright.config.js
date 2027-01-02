import { defineConfig } from '@playwright/test'

const API = 'http://localhost:8001/api/v1'
const WEB = 'http://localhost:5174'

// Own ports and database, so a running copy of the app is left alone.
export default defineConfig({
  testDir: 'e2e',
  // The tests share one database and build on each other's forecasts.
  workers: 1,
  // Uses the installed Google Chrome, so no browser has to be downloaded.
  use: { baseURL: WEB, channel: 'chrome', trace: 'retain-on-failure' },
  webServer: [
    {
      command: '../.venv/bin/python ../backend/scripts/e2e_server.py',
      env: { PYTHONPATH: '../ml:../backend' },
      url: `${API}/health`,
      timeout: 120_000,
      reuseExistingServer: false,
    },
    {
      // --bypass-lock: allow this beside a dev server you already have running.
      command: 'npx vite --port 5174 --bypass-lock',
      env: { VITE_API_BASE_URL: API },
      url: WEB,
      reuseExistingServer: false,
    },
  ],
})
