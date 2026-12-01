// Signs in as a throwaway customer and calls the listed same-origin API paths (PROBE_PATHS, comma separated), printing status,
// time and a short body for each. Read-only GETs; the throwaway customer is deleted afterwards. Run by scripts/run_demo_customer_walk.sh probe.
import { chromium } from "@playwright/test";
import { readFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run, "B");
const paths = (process.env.PROBE_PATHS || "/api/alert-controls/categories,/api/alert-controls/alerts").split(",");

const browser = await chromium.launch();
const page = await (await browser.newContext()).newPage();
await signIn(page, user);
for (const path of paths) {
  const result = await page.evaluate(async (p) => {
    const t0 = performance.now();
    const r = await fetch(p, { credentials: "same-origin" });
    return { status: r.status, ms: Math.round(performance.now() - t0), body: (await r.text()).replace(/eyJ[A-Za-z0-9_.-]{20,}/g, "<jwt>").slice(0, 300) };
  }, path);
  console.log("PROBE", path, JSON.stringify(result));
}
await browser.close();
