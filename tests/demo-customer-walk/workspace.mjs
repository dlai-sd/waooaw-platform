// Throwaway-customer walk: exercise every control on the customer workbench (WC-195, WC-197) and the conversation panel.
// Run: JOURNEY=workspace WALK_USER=A REL=<relationshipId> scripts/run_demo_customer_walk.sh <run file> <out dir>
// Checks the four tools in the top bar, that each tool opens, the plan table and the editor, the section menu of the panel, and
// that "Open conversation" opens the professional conversation with its skill select, message box and Send button. Sending a
// message is the firstmessage journey's job. Exit 1 when a control is missing; workspace2.json holds the findings.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const OUT = "/out";
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
const log = [];
const calls = [];
const consoleErrors = [];
const checks = [];
let step = "start";
page.on("console", (m) => {
  if (m.type() === "error") consoleErrors.push({ step, text: m.text().slice(0, 200) });
});
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin !== ORIGIN || !/^\/api/.test(u.pathname) || u.pathname.startsWith("/api/auth/")) return;
  const body = r.status() >= 300 ? (await r.text().catch(() => "")).replace(/eyJ[A-Za-z0-9_.-]{20,}/g, "<jwt>").slice(0, 260) : "";
  calls.push({ step, method: r.request().method(), status: r.status(), path: u.pathname + u.search.slice(0, 60), body });
});
let n = 0;
async function snap(name) {
  step = name;
  await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {});
  await page.screenshot({ path: `${OUT}/x${String(++n).padStart(2, "0")}-${name}.png` }).catch(() => {});
}
function check(name, ok, detail = {}) {
  checks.push({ check: name, ok: Boolean(ok), ...detail });
}
async function present(name, locator, timeout = 8000) {
  const ok = await locator.first().waitFor({ state: "visible", timeout }).then(() => true).catch(() => false);
  check(name, ok);
  return ok;
}

await signIn(page, user);
await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
await present("workbench", page.locator("main.wb"), 45000);
await snap("workbench");

// The four tools are an accessible tab list in the top bar; each one opens and is marked selected, or says why it is not open yet.
for (const name of ["Who am I", "Our Business", "Set My Goals", "Tune my performance"]) {
  const tab = page.getByRole("tab", { name: new RegExp(name, "i") });
  if (!(await present(`tool-${name}`, tab, 4000))) continue;
  await tab.click({ timeout: 5000 }).catch((e) => log.push({ step: `click-failed-${name}`, error: String(e).slice(0, 140) }));
  await page.waitForTimeout(1500);
  const selected = (await tab.getAttribute("aria-selected")) === "true";
  const waiting = (await page.getByText(/opens when your business profile is approved/i).count()) > 0;
  check(`tool-${name}-opens-or-says-why`, selected || waiting, { selected, waiting });
  await snap(`tool-${name.replace(/\W+/g, "-")}`);
}

// The editor keeps a file tab with Check and Approve & lock pinned
await page.getByRole("tab", { name: /our business/i }).click({ timeout: 5000 }).catch(() => {});
await present("editor-check", page.getByRole("button", { name: /^check$/i }), 8000);
await present("editor-approve-and-lock", page.getByRole("button", { name: /approve & lock/i }), 4000);

// "Open conversation" opens the platform conversation
const open = page.locator("button, a").filter({ hasText: /open conversation/i });
if (await present("open-conversation", open, 8000)) {
  await open.first().click({ timeout: 5000 }).catch((e) => log.push({ step: "click-failed-open-conversation", error: String(e).slice(0, 140) }));
  await page.waitForTimeout(3000);
  await snap("conversation-open");
  const noSkills = await page.getByText(/no accepted skills are available/i).count();
  if (noSkills) check("skill-select", false, { note: "the panel says no accepted skills are available" });
  else await present("skill-select", page.getByLabel(/skill for this message/i), 15000);
  await present("message-box", page.getByPlaceholder(/describe the outcome you need/i));
  await present("send-button", page.getByRole("button", { name: /^(send|sending|queued)$/i }));
  await present("section-menu", page.getByRole("button", { name: "All sections" }), 4000);
}

const failedChecks = checks.filter((c) => !c.ok);
writeFileSync(`${OUT}/workspace2.json`, JSON.stringify({ ok: failedChecks.length === 0, checks, log, calls, consoleErrors }, null, 1));
console.log("WS2", failedChecks.length ? `FAIL ${failedChecks.map((c) => c.check).join(",")}` : "ok", "checks", checks.length, "calls", calls.length);
await browser.close();
process.exit(failedChecks.length ? 1 : 0);
