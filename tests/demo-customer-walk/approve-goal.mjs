// WC-227: approve a hired Demo relationship's pending goal decision as its synthetic owner, after the product's own forced fresh strong sign-in (acr_values=2, max_age=0, prompt=login).
// Run: JOURNEY=approvegoal WALK_USER=A REL=<relationshipId> scripts/run_demo_customer_walk.sh <run file> <out dir>
// Resolves only decisions whose item is a goal ("goal:..."), with APPROVE, the same call the workbench Confirm button makes.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
const steps = [];
const note = (step, detail = {}) => steps.push({ step, ...detail });

await signIn(page, user);
note("signed-in", { path: new URL(page.url()).pathname });

const started = await page.evaluate(async (rel) => {
  const csrfToken = (await (await fetch("/api/auth/csrf")).json()).csrfToken;
  const response = await fetch("/api/auth/signin/keycloak?acr_values=2&max_age=0&prompt=login", {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ csrfToken, callbackUrl: `${location.origin}/home`, waooawIntent: "LOGIN", json: "true" }),
  });
  const body = await response.json().catch(() => null);
  return { status: response.status, url: body?.url ?? null };
}, REL);
note("step-up-started", { status: started.status, hasUrl: Boolean(started.url) });
if (started.url) {
  await page.goto(started.url);
  const shown = await Promise.race([
    page.locator("#username").waitFor({ state: "visible", timeout: 20000 }).then(() => "username"),
    page.locator("#password").waitFor({ state: "visible", timeout: 20000 }).then(() => "password"),
  ]).catch(() => "none");
  note("step-up-form", { shown, path: new URL(page.url()).pathname });
  if (shown === "username") await page.locator("#username").fill(user.username);
  if (shown !== "none") {
    await page.locator("#password").fill(user.password);
    await page.locator("#kc-login").click();
    if (await page.locator("#otp").waitFor({ state: "visible", timeout: 10000 }).then(() => true).catch(() => false)) {
      const { totp } = await import("./signin.mjs");
      await page.locator("#otp").fill(totp(user.otpSecret));
      await page.locator("#kc-login").click();
    }
    await page.waitForURL((u) => u.origin === ORIGIN && !u.pathname.startsWith("/api/auth"), { timeout: 60000 }).catch(() => {});
  }
  note("step-up-completed", { path: new URL(page.url()).pathname });
}

await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
const outcome = await page.evaluate(async (rel) => {
  const list = await fetch(`/api/relationships/${rel}/workbench/decisions`, { headers: { Accept: "application/json" } });
  const listing = await list.json().catch(() => null);
  const items = (listing?.items ?? listing?.decisions ?? []).filter((item) => String(item.itemRef ?? "").startsWith("goal:") || item.kind === "GOAL");
  const results = [];
  for (const item of items) {
    const response = await fetch(`/api/relationships/${rel}/workbench/decisions/${item.decisionId}/resolve`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Idempotency-Key": crypto.randomUUID() },
      body: JSON.stringify({ schemaVersion: "1.0", expectedVersion: item.version, resolution: "APPROVE", note: "Synthetic owner confirms the goal for the WC-227 evaluation." }),
    });
    results.push({ decisionId: item.decisionId, status: response.status, body: (await response.text()).slice(0, 200) });
  }
  return { listStatus: list.status, found: items.length, results };
}, REL);
note("goal-decisions", outcome);
const ok = outcome.found > 0 ? outcome.results.every((r) => r.status >= 200 && r.status < 300) : outcome.listStatus === 200;
writeFileSync("/out/approve-goal.json", JSON.stringify({ ok, steps }, null, 1));
console.log("APPROVEGOAL", ok ? "ok" : "FAIL", JSON.stringify(steps).slice(0, 900));
await browser.close();
process.exit(ok ? 0 : 1);
