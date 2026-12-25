// WC-227: register a throwaway Demo customer through the real registration form with the synthetic verification code, so it can reach the marketplace.
// Run: JOURNEY=registerfull WALK_USER=A scripts/run_demo_customer_walk.sh <run file> <out dir>
// Mirrors tests/journey-acceptance/specs/support/ui.ts completeRegistration (same form, same synthetic number rule and code); no real WhatsApp is sent.
// Records register-full.json with each step and the marketplace text a registered customer sees afterwards.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const steps = [];
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();

const syntheticMobile = (customer) => {
  const digits = String(customer.userId).replace(/[^0-9a-f]/gi, "").slice(0, 7);
  return `+1555${String(Number.parseInt(digits, 16) % 10_000_000).padStart(7, "0")}`;
};

async function finish(failedAt) {
  writeFileSync("/out/register-full.json", JSON.stringify({ ok: !failedAt, failedAt: failedAt ?? null, steps }, null, 1));
  console.log("REGISTER", failedAt ? `FAIL at ${failedAt}` : "ok", JSON.stringify(steps.map((s) => `${s.step}:${s.ok ? "ok" : "FAIL"}`)));
  await browser.close();
  process.exit(failedAt ? 1 : 0);
}
async function record(step, ok, detail = {}) {
  steps.push({ step, ok, ...detail });
  if (!ok) await finish(step);
}

try {
  await signIn(page, user);
  await record("signed-in", !page.url().includes("/login"));
} catch (error) {
  await record("signed-in", false, { error: String(error.message ?? error).slice(0, 200) });
}

await page.goto(ORIGIN + "/register?returnTo=%2Fmarketplace", { waitUntil: "domcontentloaded" });
const name = page.locator('input[autocomplete="name"]');
const phone = page.locator('input[type="tel"]');
const finishButton = page.getByRole("button", { name: /^register$/i });
const first = await Promise.race([
  name.waitFor({ state: "visible", timeout: 20000 }).then(() => "profile"),
  phone.waitFor({ state: "visible", timeout: 20000 }).then(() => "phone"),
  finishButton.waitFor({ state: "visible", timeout: 20000 }).then(() => "finish"),
  page.waitForURL((url) => !url.pathname.startsWith("/register"), { timeout: 20000 }).then(() => "done"),
]).catch(() => "done");
await record("registration-form", true, { first });
if (first !== "done") {
  if (first === "profile") {
    await name.fill("Synthetic Customer");
    await page.locator('input[autocomplete="organization"]').fill("Synthetic Test Business");
    await page.getByLabel(/type of business/i).fill("Local business");
    await page.getByRole("button", { name: /save and continue/i }).click();
    await phone.waitFor({ state: "visible", timeout: 30000 });
  }
  if (await phone.isVisible()) {
    await phone.fill(syntheticMobile(user));
    await page.getByRole("button", { name: /send whatsapp verification code/i }).click();
    const code = page.locator('input[name="code"]');
    await code.waitFor({ state: "visible", timeout: 30000 });
    await code.fill("123456");
    await page.getByRole("button", { name: /verify code/i }).click();
    await finishButton.waitFor({ state: "visible", timeout: 30000 });
  }
  await finishButton.click();
  await page.waitForURL((url) => !url.pathname.startsWith("/register"), { timeout: 60000, waitUntil: "commit" }).catch(() => {});
}
await record("registered", !new URL(page.url()).pathname.startsWith("/register"), { path: new URL(page.url()).pathname });

await page.goto(ORIGIN + "/marketplace", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);
const text = (await page.evaluate(() => document.body.innerText)).replace(/\s+/g, " ");
const hire = page.getByRole("button", { name: /review hire/i }).first();
await record("marketplace", true, {
  packagesNotSetUp: /packages will show here once they are set up/i.test(text),
  reviewHireVisible: await hire.isVisible().catch(() => false),
  reviewHireDisabled: await hire.isDisabled().catch(() => null),
  trialOffered: /free trial/i.test(text),
});
await page.screenshot({ path: "/out/register-full-marketplace.png", fullPage: true }).catch(() => {});
await finish();
