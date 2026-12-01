// Throwaway-customer Hire setup walk on Demo (WC-187): after the paid Hire, set the agent up and carry it to ACTIVE.
// Run: JOURNEY=hiresetup REL=<relationshipId> WALK_USER=A scripts/run_demo_customer_walk.sh <run file> <out dir>
// Every step records a screenshot, the visible headings, alerts and buttons, and any API call that failed.
// Exits 1 when Billing, after setup, does not show the GST invoice row for the Hire.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;
const steps = [];
const calls = [];
let shot = 0;

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin !== ORIGIN || !u.pathname.startsWith("/api/") || u.pathname.startsWith("/api/auth/")) return;
  calls.push({
    t: new Date().toISOString().slice(11, 19),
    method: r.request().method(),
    status: r.status(),
    path: u.pathname,
    body: r.status() >= 300 ? (await r.text().catch(() => "")).replace(/eyJ[A-Za-z0-9_.-]{20,}/g, "<jwt>").slice(0, 300) : "",
  });
});

const view = () =>
  page.evaluate(() => ({
    url: location.pathname,
    headings: [...document.querySelectorAll("h1,h2,h3")].slice(0, 10).map((h) => h.textContent.trim().slice(0, 80)),
    alerts: [...document.querySelectorAll('[role="alert"],[role="status"],output')].map((d) => d.innerText.replace(/\s+/g, " ").slice(0, 240)).filter(Boolean),
    buttons: [...document.querySelectorAll("button,a[role=button]")].filter((b) => b.offsetParent !== null).map((b) => b.textContent.trim().slice(0, 40) + (b.disabled ? " [disabled]" : "")).filter((t) => t.trim()),
    text: document.body.innerText.replace(/\s+/g, " ").slice(0, 900),
  }));

async function snap(name, note = {}) {
  await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
  const v = await view().catch(() => ({}));
  await page.screenshot({ path: `/out/setup-${String(++shot).padStart(2, "0")}-${name}.png`, fullPage: true }).catch(() => {});
  steps.push({ step: name, ...note, ...v });
  writeFileSync("/out/hire-setup.json", JSON.stringify({ steps, calls }, null, 1));
}

async function fill(label, value) {
  const field = page.getByLabel(label, { exact: false }).first();
  if (!(await field.count())) return steps.push({ step: "missing-field", label });
  await field.fill(value).catch((e) => steps.push({ step: "fill-failed", label, error: String(e).slice(0, 120) }));
}

// Sign in through the real Keycloak form
await signIn(page, user);

await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
await page.getByRole("button", { name: /prepare exact contract|accept exact monthly contract|confirm contract funding|complete paid activation/i }).first().waitFor({ timeout: 45000 }).catch(() => {});
await snap("workspace-before-setup");

// Business setup
await fill("Business name", "Sharma Dental Clinic");
await fill("Service location", "Pune, Maharashtra");
await fill("What your business provides", "Dental check-ups, cleaning and braces for families in Pune");
await fill("Primary goal", "Get 20 new patient bookings a month from social media");
await fill("How success will be measured", "Number of booked appointments from posts and ads each month");
await fill("Monthly authority ceiling", "5000");
for (const box of await page.getByRole("checkbox").all()) await box.check({ force: true }).catch(() => {});
await snap("business-setup-filled");
await page.getByRole("button", { name: /prepare exact contract/i }).first().click({ timeout: 8000 }).catch((e) => steps.push({ step: "prepare-click-failed", error: String(e).slice(0, 160) }));
await page.waitForTimeout(6000);
await snap("after-prepare-contract");

// Employment Contract: read and accept
const accept = page.getByRole("button", { name: /accept|agree|sign/i }).first();
if (await accept.count()) {
  const boxes = await page.getByRole("checkbox").all();
  for (const box of boxes) await box.check({ force: true }).catch(() => {});
  await accept.click({ timeout: 8000 }).catch((e) => steps.push({ step: "accept-click-failed", error: String(e).slice(0, 160) }));
  await page.waitForTimeout(6000);
  await snap("after-accept-contract");
} else steps.push({ step: "no-accept-button" });

await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
await page.getByRole("button", { name: /confirm contract funding|complete paid activation/i }).first().waitFor({ timeout: 45000 }).catch(() => {});
// Funding was captured at checkout; confirming it binds that payment to the contract and activates the Hire.
const fund = page.getByRole("button", { name: /confirm contract funding/i }).first();
if (await fund.count()) {
  await fund.click({ timeout: 8000 }).catch((e) => steps.push({ step: "fund-click-failed", error: String(e).slice(0, 160) }));
  await page.waitForTimeout(8000);
  await snap("after-confirm-funding");
  const activate = page.getByRole("button", { name: /complete paid activation/i }).first();
  if (await activate.count()) {
    await activate.click({ timeout: 8000 }).catch((e) => steps.push({ step: "activate-click-failed", error: String(e).slice(0, 160) }));
    await page.waitForTimeout(10000);
    await snap("after-complete-activation");
  } else steps.push({ step: "no-activation-button" });
}
await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);
await snap("workspace-after-setup");
// Billing after activation: plan, price, renewal, allowance and the GST invoice. The invoice is read from its table row, not
// from a slice of the page text, and is judged here because Billing says "Not started yet" until setup ends.
await page.goto(`${ORIGIN}/billing`, { waitUntil: "domcontentloaded" });
await page.getByRole("heading", { name: "Billing", exact: true, level: 1 }).waitFor({ timeout: 45000 }).catch(() => {});
await page.locator("table tbody tr").first().waitFor({ timeout: 20000 }).catch(() => {});
await snap("billing-after-activation");
const invoiceRows = await page.locator("table tbody tr").allInnerTexts().catch(() => []);
const invoiceRow = invoiceRows.map((t) => t.replace(/\s+/g, " ").trim()).find((t) => /gst tax invoice/i.test(t) && /1,?800/.test(t));
const stillNotStarted = /not started yet/i.test(await page.evaluate(() => document.body.innerText).catch(() => ""));
const invoiceOk = Boolean(invoiceRow) && !stillNotStarted;
steps.push({ step: "billing-shows-invoice", ok: invoiceOk, invoiceRow: invoiceRow ?? null, rows: invoiceRows.length, stillNotStarted });
writeFileSync("/out/hire-setup.json", JSON.stringify({ steps, calls, ok: invoiceOk }, null, 1));
console.log("HIRESETUP", invoiceOk ? "ok" : "FAIL at billing-shows-invoice", steps.length, "steps", calls.filter((c) => c.status >= 300).length, "failed calls");
await browser.close();
process.exit(invoiceOk ? 0 : 1);
