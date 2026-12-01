// Throwaway-customer Hire lifecycle walk on Demo (WC-187): pause, resume, change plan or end an Active Hire from Billing.
// Run: JOURNEY=lifecycle ACTION=Pause|Resume|"Change plan"|"End this Hire"|"Export my evidence" WALK_USER=A scripts/run_demo_customer_walk.sh <run file> <out dir>
// Every step records a screenshot, the visible text and any API call that failed. Waits for the Billing heading before acting,
// and exits 1 when a state it expects after an action is not there (Paused, Active, Ending/Ended, plan options, export file).
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const ACTION = process.env.ACTION || "Pause";
const EXPECTED_STATE = { Pause: /^paused$/i, Resume: /^active$/i, "End this Hire": /^(ending on |ended$)/i };
const steps = [];
const calls = [];
let shot = 0;
let failed = false;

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

function check(name, ok, detail = {}) {
  steps.push({ step: name, ok, ...detail });
  if (!ok) failed = true;
  return ok;
}

const heading = () => page.getByRole("heading", { name: "Billing", exact: true, level: 1 });
const hireState = () => page.locator("article header span").first().innerText().then((t) => t.replace(/\s+/g, " ").trim()).catch(() => "");

async function openBilling() {
  await page.goto(`${ORIGIN}/billing`, { waitUntil: "domcontentloaded" });
  return heading().waitFor({ timeout: 45000 }).then(() => true).catch(() => false);
}

await signIn(page, user);

check("billing-heading", await openBilling(), { url: page.url().replace(ORIGIN, "") });
const actionButton = page.getByRole("button", { name: ACTION, exact: true }).first();
await actionButton.waitFor({ timeout: 45000 }).catch(() => {});
await snap("billing-before");
const stateBefore = await hireState();
steps.push({ step: "state-before", state: stateBefore });
const clicked = await actionButton.click({ timeout: 8000 }).then(() => true).catch((e) => { steps.push({ step: "action-click-failed", error: String(e).slice(0, 160) }); return false; });
check("action-clicked", clicked);
await page.waitForTimeout(3000);
await snap("consequence-shown");
if (ACTION === "Change plan") {
  const options = await page.evaluate(() => [...document.querySelectorAll("section[aria-label='Change plan'] button")].map((b) => b.textContent.trim()));
  steps.push({ step: "change-plan-options", options });
  check("change-plan-options-shown", options.length > 0);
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
  check("export-file-returned", fetched?.status === 200 && Boolean(fetched.sha));
  await snap("export-link-shown");
} else {
  check("consequence-panel-shown", (await page.locator("section[aria-label$=': what will happen']").count()) > 0);
  for (const box of await page.getByRole("checkbox").all()) await box.check({ force: true }).catch(() => {});
  await page.getByRole("button", { name: /^Confirm:/ }).first().click({ timeout: 8000 }).catch((e) => steps.push({ step: "confirm-click-failed", error: String(e).slice(0, 160) }));
  await page.locator("section[aria-label='Change recorded']").waitFor({ timeout: 20000 }).catch(() => {});
  check("change-recorded", (await page.locator("section[aria-label='Change recorded']").count()) > 0);
  await snap("after-confirm");
  check("billing-heading-after", await openBilling());
  await page.waitForTimeout(2000);
  await snap("billing-after");
  const stateAfter = await hireState();
  check("state-after-action", EXPECTED_STATE[ACTION]?.test(stateAfter) ?? false, { action: ACTION, stateBefore, stateAfter });
}
writeFileSync("/out/hire-lifecycle.json", JSON.stringify({ ok: !failed, steps, calls }, null, 1));
console.log("LIFECYCLE", ACTION, failed ? "FAIL" : "ok", steps.length, "steps", calls.filter((c) => c.status >= 300).length, "failed calls");
await browser.close();
process.exit(failed ? 1 : 0);
