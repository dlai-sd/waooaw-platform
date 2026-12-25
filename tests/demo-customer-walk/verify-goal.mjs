// WC-227: verify every pending goal of a hired Demo relationship through the workspace's own "Verify goal" control (the customer's decision, as a person would make it).
// Run: JOURNEY=verifygoal WALK_USER=A REL=<relationshipId> scripts/run_demo_customer_walk.sh <run file> <out dir>
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
const calls = [];
page.on("response", (r) => {
  const u = new URL(r.url());
  if (u.origin === ORIGIN && /goal-verifications/.test(u.pathname)) calls.push({ method: r.request().method(), status: r.status() });
});
await signIn(page, user);
await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(6000);
await page.getByRole("tab", { name: /set my goals/i }).click({ timeout: 8000 }).catch(() => {});
await page.waitForTimeout(5000);
const goalsText = (await page.evaluate(() => document.body.innerText)).replace(/\s+/g, " ").slice(0, 900);
console.log("GOALSTAB", goalsText);
let verified = 0;
for (let attempt = 0; attempt < 8; attempt += 1) {
  const button = page.getByRole("button", { name: /^verify goal$/i }).first();
  if (!(await button.isVisible().catch(() => false))) break;
  await button.click();
  verified += 1;
  await page.waitForTimeout(4000);
}
const left = await page.getByRole("button", { name: /^verify goal$/i }).count();
const result = { ok: verified > 0 && left === 0, verified, left, calls };
writeFileSync("/out/verify-goal.json", JSON.stringify(result, null, 1));
await page.screenshot({ path: "/out/verify-goal.png", fullPage: true }).catch(() => {});
console.log("VERIFYGOAL", JSON.stringify(result));
await browser.close();
process.exit(result.ok || (verified === 0 && left === 0) ? 0 : 1);
