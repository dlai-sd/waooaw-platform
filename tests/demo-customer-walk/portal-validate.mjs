// Throwaway-customer walk (WC-197 R015, WC-195 R010): field validation and the links between the chat, the Our Business rows and the page editor.
// Run: JOURNEY=portalvalidate WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
// Adds a few lines to one throwaway customer's profile, so use a throwaway customer. Records what each surface did; exits 1 when a check fails.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const checks = [];
const log = [];
const check = (name, ok, detail = {}) => checks.push({ check: name, ok: Boolean(ok), ...detail });
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
await signIn(page, user);
await page.goto(`${ORIGIN}/relationships/${process.env.REL}?tool=business`, { waitUntil: "domcontentloaded" });
await page.locator("main.wb").first().waitFor({ timeout: 30000 });
await page.waitForTimeout(3000);
const panel = async () => (await page.locator("main.wb").first().innerText()).replace(/\n+/g, " | ");
const rowOf = (label) => page.locator("main.wb li").filter({ has: page.getByText(label, { exact: true }) }).first();

// 1. Field validation on an Add box (Competition is a helpful, not required, row)
const box = page.getByPlaceholder(/add competition/i).first();
if (await box.count()) {
  const add = box.locator("xpath=ancestor::*[.//button[normalize-space()='Add']][1]").getByRole("button", { name: /^add$/i }).first();
  await box.fill("   ");
  check("blank-text-cannot-be-added", await add.isDisabled());
  await box.fill("x".repeat(300));
  check("over-long-text-is-cut-at-140", (await box.inputValue()).length <= 140, { length: (await box.inputValue()).length });
  await box.fill('<img src=x onerror=alert(1)> Two rival clinics nearby');
  await add.click();
  await page.waitForTimeout(2500);
  const text = await panel();
  log.push({ step: "after-html-add", text: text.slice(0, 600) });
  check("html-is-shown-as-text-not-run", !(await page.locator("main.wb img[src='x']").count()));
} else log.push({ step: "no-competition-box", note: "Competition is already given for this customer" });

// 2. The page editor validates its own grammar and says why
await page.locator("aside button").filter({ hasText: /profile-business/ }).first().click({ timeout: 3000 }).catch(async () => {
  await page.locator("button, a").filter({ hasText: /open conversation/i }).first().click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(1500);
  await page.getByRole("button", { name: "All sections" }).click({ timeout: 4000 }).catch(() => {});
  await page.locator("aside button").filter({ hasText: /profile-business/ }).first().click({ timeout: 4000 }).catch(() => {});
});
await page.waitForTimeout(1500);
const editor = page.locator("main.wb textarea").first();
if (await editor.isEditable().catch(() => false)) {
  await editor.fill("this line has no separator");
  await page.getByRole("button", { name: /^check$/i }).first().click().catch(() => {});
  await page.waitForTimeout(1200);
  const verdict = await panel();
  check("editor-rejects-a-malformed-line-in-plain-words", /not in the form|✕/.test(verdict), { sample: verdict.slice(-260) });
} else log.push({ step: "editor-read-only", note: "the open page is locked" });

// 3. Chat to field: a location given in the chat must appear on the Business location row (WC-197 R009/R015)
const rowBefore = await rowOf("Business location").innerText().catch(() => "");
await page.locator("button, a").filter({ hasText: /open conversation/i }).first().click({ timeout: 4000 }).catch(() => {});
await page.waitForTimeout(2000);
const composer = page.getByPlaceholder(/describe the outcome you need/i).first();
if (await composer.count()) {
  await composer.fill("My clinic is in Baner, Pune and it is a dental clinic.");
  await page.getByRole("button", { name: /^(send|sending|queued)$/i }).first().click({ timeout: 6000 }).catch(() => composer.press("Enter"));
  await page.waitForTimeout(25000);
  await page.reload({ waitUntil: "domcontentloaded" });
  await page.locator("main.wb").first().waitFor({ timeout: 30000 });
  await page.waitForTimeout(3000);
  const rowAfter = await rowOf("Business location").innerText().catch(() => "");
  log.push({ step: "chat-to-field", rowBefore, rowAfter });
  check("chat-answer-reaches-the-business-location-row", /baner/i.test(rowAfter), { rowBefore: rowBefore.replace(/\n+/g, " "), rowAfter: rowAfter.replace(/\n+/g, " ") });
}
await page.screenshot({ path: "/out/validate-end.png" });

const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portalvalidate.json", JSON.stringify({ ok: failed.length === 0, checks, log }, null, 1));
console.log("PORTALVALIDATE", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
