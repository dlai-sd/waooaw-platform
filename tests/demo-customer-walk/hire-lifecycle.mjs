// Throwaway-customer Hire lifecycle walk on Demo (WC-187): pause, resume, change plan or end an Active Hire from Billing.
// Run: JOURNEY=lifecycle ACTION=Pause|Resume|"Change plan"|"End this Hire" WALK_USER=A scripts/run_demo_customer_walk.sh <run file> <out dir>
// Every step records a screenshot, the visible text and any API call that failed.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";

const ORIGIN = "https://cp.demo.waooaw.com";
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = run.customers[process.env.WALK_USER || "A"];
const ACTION = process.env.ACTION || "Pause";
const steps = [];
const calls = [];
let shot = 0;

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin !== ORIGIN || !u.pathname.startsWith("/api/") || u.pathname.startsWith("/api/auth/")) return;
  calls.push({
    method: r.request().method(),
    status: r.status(),
    path: u.pathname,
    body: r.status() >= 300 ? (await r.text().catch(() => "")).replace(/eyJ[A-Za-z0-9_.-]{20,}/g, "<jwt>").slice(0, 300) : "",
  });
});

async function snap(name) {
  await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
  await page.screenshot({ path: `/out/life-${String(++shot).padStart(2, "0")}-${name}.png`, fullPage: true }).catch(() => {});
  const text = await page.evaluate(() => document.body.innerText.replace(/\s+/g, " ").slice(0, 1200)).catch(() => "");
  steps.push({ step: name, text });
  writeFileSync("/out/hire-lifecycle.json", JSON.stringify({ steps, calls }, null, 1));
}

await page.goto(ORIGIN + "/login", { waitUntil: "domcontentloaded" });
const started = await page.evaluate(async () => {
  const csrfToken = (await (await fetch("/api/auth/csrf")).json()).csrfToken;
  const r = await fetch("/api/auth/signin/keycloak", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ csrfToken, callbackUrl: "/home", waooawIntent: "LOGIN", json: "true" }) });
  return (await r.json().catch(() => ({}))).url;
});
await page.goto(started);
await page.locator("#username").fill(user.username);
await page.locator("#password").fill(user.password);
await page.locator("#kc-login").click();
await page.waitForURL((u) => u.origin === ORIGIN && !u.pathname.startsWith("/login") && !u.pathname.startsWith("/api/auth"), { timeout: 60000 }).catch(() => {});

await page.goto(`${ORIGIN}/billing`, { waitUntil: "domcontentloaded" });
await page.getByRole("button", { name: ACTION, exact: true }).first().waitFor({ timeout: 45000 }).catch(() => {});
await snap("billing-before");
await page.getByRole("button", { name: ACTION, exact: true }).first().click({ timeout: 8000 }).catch((e) => steps.push({ step: "action-click-failed", error: String(e).slice(0, 160) }));
await page.waitForTimeout(3000);
await snap("consequence-shown");
if (ACTION === "Change plan") {
  steps.push({ step: "change-plan-options", options: await page.evaluate(() => [...document.querySelectorAll("section[aria-label='Change plan'] button")].map((b) => b.textContent.trim())) });
} else if (ACTION === "Export my evidence") {
  // The export is a link to the customer's own session; fetch it as the browser would and record what comes back.
  const link = page.getByRole("link", { name: /download your evidence export/i }).first();
  await link.waitFor({ timeout: 20000 }).catch(() => {});
  const href = await link.getAttribute("href").catch(() => null);
  const fetched = href
    ? await page.evaluate(async (url) => {
        const r = await fetch(url, { cache: "no-store" });
        const body = await r.json().catch(() => ({}));
        return { status: r.status, keys: Object.keys(body), sha: body.documentSha256 ?? null, documentKeys: Object.keys(body.document ?? {}).slice(0, 8) };
      }, href)
    : null;
  steps.push({ step: "export-download", href, fetched });
  await snap("export-link-shown");
} else {
  for (const box of await page.getByRole("checkbox").all()) await box.check({ force: true }).catch(() => {});
  await page.getByRole("button", { name: /^Confirm:/ }).first().click({ timeout: 8000 }).catch((e) => steps.push({ step: "confirm-click-failed", error: String(e).slice(0, 160) }));
  await page.waitForTimeout(8000);
  await snap("after-confirm");
  await page.goto(`${ORIGIN}/billing`, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(5000);
  await snap("billing-after");
}
writeFileSync("/out/hire-lifecycle.json", JSON.stringify({ steps, calls }, null, 1));
console.log("LIFECYCLE", ACTION, steps.length, "steps", calls.filter((c) => c.status >= 300).length, "failed calls");
await browser.close();
