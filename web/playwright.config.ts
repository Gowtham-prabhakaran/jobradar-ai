import { defineConfig } from "@playwright/test";

// Smoke tests run against the production build (`npm run build` first) on its own port, so they
// don't collide with `npm run dev` on 3000. No browser download: they use an installed browser
// channel (Chrome on CI runners; set PW_CHANNEL=msedge on a Windows machine without Chrome).
const PORT = 3100;

export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? "github" : "list",
  use: {
    baseURL: `http://localhost:${PORT}`,
    channel: process.env.PW_CHANNEL ?? "chrome",
    trace: "retain-on-failure",
  },
  webServer: {
    command: `npm run start -- -p ${PORT}`,
    url: `http://localhost:${PORT}/login`,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
});
