const { defineConfig, devices } = require("@playwright/test");
const { execSync } = require("child_process");

// Use system Chromium on Alpine Linux (musl libc) which is incompatible
// with the glibc-based Chromium downloads from Playwright's CDN.
function resolveExecutablePath() {
  if (process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE) {
    return process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE;
  }
  try {
    return execSync("which chromium-browser", { encoding: "utf8" }).trim();
  } catch {
    return undefined;
  }
}

module.exports = defineConfig({
  testDir: "./browser-tests",
  fullyParallel: true,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:4173",
    trace: "retain-on-failure",
    ...devices["Desktop Chrome"],
    launchOptions: {
      executablePath: resolveExecutablePath()
    }
  },
  webServer: {
    command: "python3 -m http.server 4173 --bind 127.0.0.1",
    url: "http://127.0.0.1:4173",
    reuseExistingServer: !process.env.CI,
    timeout: 30_000
  }
});