// Throwaway-customer walk: exercise every control on the current agent workspace (WC-174 calendar workspace and the
// conversation dock). Run: JOURNEY=workspace REL=<relationshipId> scripts/run_demo_customer_walk.sh
// Checks the "Your agent at work" heading, the calendar views, the guide panel's next-step actions, and that "Ask for
// anything" opens the professional conversation with its skill select, message box and Send button. Sending a message is
// the firstmessage journey's job. Exit 1 when a control is missing; workspace2.json holds the findings.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const OUT = "/out";
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
const log = [];
const calls = [];
const consoleErrors = [];
const checks = [];
let step = "start";
page.on("console", (m) => { if (m.type() === "error") consoleErrors.push({ step, text: m.text().slice(0, 200) }); });
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin !== ORIGIN || !/^\/api/.test(u.pathname) || u.pathname.startsWith("/api/auth/")) return;
  const body = r.status() >= 300 ? (await r.text().catch(() => "")).replace(/eyJ[A-Za-z0-9_.-]{20,}/g, "<jwt>").slice(0, 260) : "";
  calls.push({ step, t: new Date().toISOString().slice(11, 19), method: r.request().method(), status: r.status(), path: u.pathname + u.search.slice(0, 60), body });
});
const view = () => page.evaluate(() => ({
  url: location.pathname,
  h: [...document.querySelectorAll("h1,h2,h3")].slice(0, 8).map((h) => h.textContent.trim().slice(0, 80)),
  alerts: [...document.querySelectorAll('[role="alert"],[role="status"]')].map((d) => d.innerText.replace(/\s+/g, " ").slice(0, 240)).filter(Boolean),
  buttons: [...document.querySelectorAll("button,a[role=button],[role=tab]")].filter((b) => b.offsetParent !== null).map((b) => b.textContent.trim().slice(0, 36) + (b.disabled ? " [disabled]" : "")).filter(Boolean).slice(0, 30),
  text: document.body.innerText.replace(/\s+/g, " ").slice(0, 700),
}));
let n = 0;
async function snap(name, note = {}) { step = name; await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {}); const v = await view().catch(() => ({})); await page.screenshot({ path: `${OUT}/x${String(++n).padStart(2, "0")}-${name}.png`, fullPage: true }).catch(() => {}); log.push({ step: name, t: new Date().toISOString().slice(11, 19), ...note, ...v }); }
function check(name, ok, detail = {}) { checks.push({ check: name, ok, ...detail }); }
async function present(name, locator, timeout = 8000) {
  const ok = await locator.first().waitFor({ state: "visible", timeout }).then(() => true).catch(() => false);
  check(name, ok);
  return ok;
}

await signIn(page, user);
await page.goto(ORIGIN + "/relationships/" + REL, { waitUntil: "domcontentloaded" });
await page.getByRole("heading", { name: "Your agent at work", level: 1 }).waitFor({ timeout: 45000 }).catch(() => {});
await snap("workspace");
await present("heading", page.getByRole("heading", { name: "Your agent at work", level: 1 }), 2000);

// Calendar views: each is a pressed-state button in the Views group
const views = page.getByRole("group", { name: "Views" });
for (const name of ["Month", "Week", "Platforms", "Storyboard"]) {
  const button = views.getByRole("button", { name, exact: true });
  if (!(await present(`view-${name.toLowerCase()}`, button, 4000))) continue;
  await button.click({ timeout: 5000 }).catch((e) => log.push({ step: "click-failed-view-" + name, error: String(e).slice(0, 140) }));
  await page.waitForTimeout(1500);
  check(`view-${name.toLowerCase()}-selected`, (await button.getAttribute("aria-pressed")) === "true");
  await snap(`view-${name.toLowerCase()}`);
}
for (const name of ["Today", "Previous month", "Next month"]) await present(name.toLowerCase().replace(/ /g, "-"), page.getByRole("button", { name }));

// The guide panel beside the calendar
const guide = page.getByRole("complementary", { name: "Conversation", exact: true });
await present("guide-panel", guide);
await present("guide-next-step", guide.getByRole("button", { name: /do it for me|let me do it|explain/i }));
const explain = guide.getByRole("button", { name: "Explain", exact: true });
if (await explain.count()) {
  await explain.click({ timeout: 5000 }).catch(() => {});
  check("explain-expands", (await explain.getAttribute("aria-expanded")) === "true");
  await snap("guide-explain");
}

// "Ask for anything" opens the platform conversation
const ask = page.getByRole("button", { name: /ask for anything/i });
if (await present("ask-for-anything", ask)) {
  await ask.first().click({ timeout: 5000 }).catch((e) => log.push({ step: "click-failed-ask", error: String(e).slice(0, 140) }));
  const dock = page.getByRole("complementary", { name: "Professional conversation", exact: true });
  await present("conversation-dock", dock, 15000);
  await page.waitForTimeout(3000);
  await snap("conversation-open");
  const select = dock.getByLabel(/skill for this message/i);
  const noSkills = await dock.getByText(/no accepted skills are available/i).count();
  if (noSkills) check("skill-select", false, { note: "the dock says no accepted skills are available" });
  else await present("skill-select", select, 15000);
  await present("message-box", dock.getByPlaceholder(/describe the outcome you need/i));
  await present("send-button", dock.getByRole("button", { name: /^(send|sending|queued)$/i }));
}

const failedChecks = checks.filter((c) => !c.ok);
writeFileSync(`${OUT}/workspace2.json`, JSON.stringify({ ok: failedChecks.length === 0, checks, log, calls, consoleErrors }, null, 1));
console.log("WS2", failedChecks.length ? `FAIL ${failedChecks.map((c) => c.check).join(",")}` : "ok", "checks", checks.length, "calls", calls.length);
await browser.close();
process.exit(failedChecks.length ? 1 : 0);
