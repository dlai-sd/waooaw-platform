// Throwaway-customer walk (WC-195 R010 to R012, WC-197 R015 to R017): answers the platforms, checks and locks the profile pages,
// then opens Set My Goals and Tune my performance. Changes only this throwaway customer's profile on Demo.
// Run: JOURNEY=portallock WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const log = [];
const checks = [];
const check = (name, ok, detail = {}) => checks.push({ check: name, ok: Boolean(ok), ...detail });
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
const calls = [];
page.on("response", (r) => {
  const u = new URL(r.url());
  if (u.pathname.startsWith("/api/") && r.request().method() !== "GET") calls.push({ m: r.request().method(), s: r.status(), p: u.pathname.slice(0, 100) });
});
await signIn(page, user);
await page.goto(`${ORIGIN}/relationships/${process.env.REL}?tool=business`, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(5000);
const text = async () => (await page.locator("main.wb").first().innerText().catch(() => "")).replace(/\n+/g, " | ").slice(0, 1800);
const snap = (n) => page.screenshot({ path: `/out/${n}.png` });
await page.locator("button, a").filter({ hasText: /open conversation/i }).first().click({ timeout: 8000 }).catch(() => {});
await page.waitForTimeout(2000);
await page.getByText(/your business/i).last().click({ timeout: 5000 }).catch(() => {});

async function openPage(file) {
  await page.locator("aside button").filter({ hasText: file }).first().click({ timeout: 6000 });
  await page.waitForTimeout(1500);
}
async function lockOpenPage(name) {
  await page.getByRole("button", { name: /^check$/i }).first().click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(1500);
  log.push({ step: `${name}-check`, text: (await text()).slice(-700) });
  await page.getByRole("button", { name: /approve & lock/i }).first().click({ timeout: 5000 }).catch((e) => log.push({ step: `${name}-lock-click`, error: String(e).slice(0, 100) }));
  await page.waitForTimeout(3000);
  log.push({ step: `${name}-after-lock`, text: (await text()).slice(-700) });
  await snap(`lock-${name}`);
}

await openPage("profile-platforms");
// Answering every platform on the Our Business rows already locks this page; it is then read only.
const platformsText = page.locator("main.wb textarea").first();
if (await platformsText.isEditable().catch(() => false)) {
  await platformsText.fill(
    "Facebook | present\nInstagram | present\nWhatsApp Business | present\nYouTube | not present\nLinkedIn | not present\nGoogle Business Profile | present\nWebsite | present",
  );
  await lockOpenPage("platforms");
} else {
  log.push({ step: "platforms-already-locked", text: (await text()).slice(-300) });
}
await page.getByText(/your business|profile/i).last().click({ timeout: 3000 }).catch(() => {});
// Lines sit on the page of their field's group, so each page that has lines is approved and locked.
for (const file of ["profile-business", "profile-audience", "profile-sources", "profile-brand"]) {
  await page.getByRole("button", { name: "All sections" }).click({ timeout: 3000 }).catch(() => {});
  await openPage(file);
  const value = await page.locator("main.wb textarea").first().inputValue().catch(() => "");
  if (!value.trim()) {
    log.push({ step: `${file}-empty`, note: "no lines on this page" });
    continue;
  }
  if (await page.getByText(/🔒 Locked/).count()) {
    log.push({ step: `${file}-already-locked` });
    continue;
  }
  await lockOpenPage(file.replace("profile-", ""));
}

await page.reload({ waitUntil: "domcontentloaded" });
await page.waitForTimeout(5000);
log.push({ step: "business-after-reload", text: await text() });
for (const tool of ["Set My Goals", "Tune my performance"]) {
  await page.getByRole("tab", { name: new RegExp(tool, "i") }).click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(3500);
  await snap(`tool-${tool.replace(/\W+/g, "-")}`);
  check(`tab-open-${tool}`, new URL(page.url()).searchParams.get("tool") !== "business", { url: page.url() });
  log.push({ step: `tool-${tool}`, url: page.url(), text: await text() });
}
log.push({ step: "calls", calls });
check("no-5xx", calls.every((c) => c.s < 500), { failed: calls.filter((c) => c.s >= 500) });
const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portallock.json", JSON.stringify({ ok: failed.length === 0, checks, log }, null, 1));
console.log("PORTALLOCK", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
