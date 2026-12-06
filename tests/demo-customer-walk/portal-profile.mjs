// Throwaway-customer walk (WC-195 R010 to R012, R015; WC-197 R014 to R018): fills the business profile, checks it, locks it, and
// opens Set My Goals and Tune my performance. Changes only this throwaway customer's profile on Demo.
// Run: JOURNEY=portalprofile WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;
const checks = [];
const log = [];
const check = (name, ok, detail = {}) => checks.push({ check: name, ok: Boolean(ok), ...detail });
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
const calls = [];
page.on("response", (r) => {
  const u = new URL(r.url());
  if (u.pathname.startsWith("/api/") && r.request().method() !== "GET") calls.push({ m: r.request().method(), s: r.status(), p: u.pathname.slice(0, 90) });
});
await signIn(page, user);
await page.goto(`${ORIGIN}/relationships/${REL}?tool=business`, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(5000);
const panel = () => page.locator("main.wb").first();
const text = async () => (await panel().innerText().catch(() => "")).replace(/\n+/g, " | ").slice(0, 2400);
const snap = (n) => page.screenshot({ path: `/out/${n}.png` });

const ITEMS = {
  "business outcomes": "40 more patient bookings in three months",
  "account mode": "Single business",
  "business identity": "Smile Care Dental Clinic",
  "primary location": "Kothrud, Pune, Maharashtra, India",
  "prospective customers": "Families and working adults within 5 km of the clinic",
  "three-month aspiration": "Become the first choice for family dentistry in Kothrud",
  "offering and pricing": "General dentistry, scaling from 800 rupees, root canal from 4500 rupees",
  "domain and specialization": "Dentistry, family and cosmetic dentistry",
  "legal form, pan and compliance": "Sole proprietorship, registered clinic",
};
for (const [label, value] of Object.entries(ITEMS)) {
  const input = page.getByPlaceholder(new RegExp(`add ${label.replace(/[,]/g, ",?")}`, "i")).first();
  if (!(await input.count())) { log.push({ step: `add-box-${label}`, note: "already given" }); continue; }
  await input.fill(value);
  const row = input.locator("xpath=ancestor::*[.//button[normalize-space()='Add']][1]");
  await row.getByRole("button", { name: /^add$/i }).first().click({ timeout: 5000 }).catch((e) => log.push({ step: `add-${label}`, error: String(e).slice(0, 100) }));
  await page.waitForTimeout(1500);
}
log.push({ step: "after-adds", text: await text() });
await snap("profile-after-adds");
check("adds-ok", calls.filter((c) => c.p.includes("/items") || c.p.includes("relationships")).every((c) => c.s < 400), { failed: calls.filter((c) => c.s >= 400) });

// Platforms: answer each on its own row (WC-197 R015); a present platform then asks for its link, posting frequency and ad budget.
const PRESENT = ["Facebook", "Instagram", "WhatsApp Business", "Google Business Profile", "Website"];
const ABSENT = ["YouTube", "LinkedIn"];
for (const [name, button] of [...PRESENT.map((n) => [n, "We are on it"]), ...ABSENT.map((n) => [n, "Not on it"])]) {
  const group = page.getByRole("group", { name: `Is your business on ${name}?` });
  const found = await group.count();
  check(`platform-buttons-${name}`, found > 0);
  if (!found) continue;
  await group.getByRole("button", { name: button }).click({ timeout: 5000 }).catch((e) => log.push({ step: `answer-${name}`, error: String(e).slice(0, 100) }));
  await page.waitForTimeout(1500);
}
for (const name of ["Facebook", "Instagram", "WhatsApp Business", "Google Business Profile"]) {
  const input = page.getByPlaceholder(new RegExp(`add ${name} link`, "i")).first();
  if (!(await input.count())) { check(`link-box-${name}`, false); continue; }
  await input.fill(`https://example.org/${name.toLowerCase().replace(/\W+/g, "")}`);
  await input.locator("xpath=ancestor::*[.//button[normalize-space()='Add']][1]").getByRole("button", { name: /^add$/i }).first().click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(1200);
}
log.push({ step: "platform-rows", text: await text() });
await snap("profile-platforms");

await page.getByRole("button", { name: /check i have enough/i }).click({ timeout: 6000 }).catch((e) => log.push({ step: "check-enough", error: String(e).slice(0, 100) }));
await page.waitForTimeout(2500);
log.push({ step: "after-check-enough", text: await text() });
await snap("profile-check-enough");
const run1 = page.getByRole("button", { name: /run my digital marketing assessment/i });
if (await run1.isEnabled().catch(() => false)) {
  await run1.click();
  await page.waitForTimeout(2500);
  log.push({ step: "assessment", text: await text() });
  await snap("profile-assessment");
}
check("calls-ok", calls.every((c) => c.s < 500), { failed: calls.filter((c) => c.s >= 500) });
log.push({ step: "calls", calls });

for (const tool of ["Set My Goals", "Tune my performance"]) {
  await page.getByRole("tab", { name: new RegExp(tool, "i") }).click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(3000);
  await snap(`tool-${tool.replace(/\W+/g, "-")}`);
  log.push({ step: `tool-${tool}`, url: page.url(), text: await text() });
}

const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portalprofile.json", JSON.stringify({ ok: failed.length === 0, checks, log }, null, 1));
console.log("PORTALPROFILE", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
