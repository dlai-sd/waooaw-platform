// Implements: architecture/reference/acceptance/customer-journey-acceptance-architecture.md §4 Run Lifecycle
// Constitutional basis: C-059 (Implementation Traceability), C-065 (Separation of Duties)
import { defineConfig, devices } from "@playwright/test";

// ACCEPTANCE_DEVICE picks the viewport: the same journey runs on desktop and on a 360 wide phone (WC107-R019).
// Trace and video are off in v1: they cannot be masked reliably, so evidence is screenshots-free,
// a redacted network log and the schema-validated report (ADR-054 item 7, section 4 step 10).
const device = process.env.ACCEPTANCE_DEVICE === "mobile" ? "mobile" : "desktop";

export default defineConfig({
  testDir: "./specs",
  testMatch: "**/*.spec.ts",
  fullyParallel: false,
  workers: 1,
  retries: 0,
  timeout: 240_000,
  reporter: [["list"]],
  use: {
    ...(device === "mobile" ? { ...devices["Pixel 7"], viewport: { width: 360, height: 800 } } : devices["Desktop Chrome"]),
    trace: "off",
    video: "off",
    screenshot: "off",
    actionTimeout: 45_000,
    navigationTimeout: 60_000,
  },
  projects: [{ name: `customer-journey-${device}` }],
});
