// Throwaway-customer Hire walk on Demo in Razorpay TEST mode (WC-186 R016).
// Run: JOURNEY=hire WALK_USER=A scripts/run_demo_customer_walk.sh <run file> test-results/demo-customer-walk/hire
// Steps: sign in, read the Hire price in the marketplace, accept and continue to Razorpay, pay with the Razorpay TEST card,
// land on the new agent's page. The invoice is checked after setup, by the hiresetup journey (Billing says "Not started yet"
// until setup ends). Exit 1 at the first step that does not hold; every step is
// recorded in hire.json with a screenshot. The Razorpay window is a third-party page: its selectors are best effort and
// were not exercised before the Founder published the package, so a failure at the "pay" step is a script finding to fix,
// not necessarily a platform defect (the screenshot shows which).
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const steps = [];
const calls = [];
let shot = 0;

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
// A failure inside Razorpay's own checkout (for example its payments/create answering 500) is a provider fault, not a platform
// defect; the answer is recorded without the request, which carries the customer's contact details.
page.on("response", async (r) => {
  const url = new URL(r.url());
  if (/(^|\.)razorpay\.com$/.test(url.hostname) && /\/payments\/create|\/payments\/[^/]+\/status/.test(url.pathname) && r.status() >= 400)
    calls.push({ method: r.request().method(), status: r.status(), path: `razorpay ${url.pathname}`, body: (await r.text().catch(() => "")).slice(0, 300) });
});
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin === ORIGIN && /^\/api\/(acquisition|billing|relationships)/.test(u.pathname))
    calls.push({ method: r.request().method(), status: r.status(), path: u.pathname, body: r.status() >= 300 ? (await r.text().catch(() => "")).slice(0, 200) : "" });
});

async function record(name, ok, detail = {}) {
  await page.screenshot({ path: `/out/hire-${String(++shot).padStart(2, "0")}-${name}.png`, fullPage: true }).catch(() => {});
  steps.push({ step: name, ok, ...detail });
  if (!ok) await finish(name);
}

async function finish(failedAt) {
  const ok = !failedAt;
  writeFileSync("/out/hire.json", JSON.stringify({ ok, failedAt: failedAt ?? null, steps, calls }, null, 1));
  console.log("HIRE", ok ? "ok" : `FAIL at ${failedAt}`, JSON.stringify(steps.map((s) => `${s.step}:${s.ok ? "ok" : "FAIL"}`)));
  await browser.close();
  process.exit(ok ? 0 : 1);
}

// Sign in through the real Keycloak form
try {
  await signIn(page, user);
} catch (error) {
  await record("signed-in", false, { error: String(error.message ?? error).slice(0, 200) });
}
await record("signed-in", new URL(page.url()).origin === ORIGIN && !page.url().includes("/login"));

// 2. The Hire price is shown and the control is open
await page.goto(ORIGIN + "/marketplace", { waitUntil: "domcontentloaded" });
await page.waitForSelector("text=/Review Hire/i", { timeout: 30000 }).catch(() => {});
const hireButton = page.getByRole("button", { name: /review hire/i }).first();
const disabled = await hireButton.isDisabled().catch(() => true);
const priceText = await page.evaluate(() => (document.body.innerText.match(/₹\s?[\d,]+(\.\d+)?[^\n]{0,40}/) ?? [""])[0]);
await record("hire-open-with-price", !disabled && /1,?800/.test(priceText), { disabled, priceText });

// 3. Review, accept the Employment Contract, continue to Razorpay
await hireButton.click();
// Optional: apply a coupon on the review step and check the revised amount (COUPON, EXPECT_DUE in rupees).
if (process.env.COUPON) {
  await page.locator("#disclosure-coupon-code").fill(process.env.COUPON);
  await page.getByRole("button", { name: /^apply/i }).first().click();
  await page.waitForTimeout(4000);
  const couponText = await page.evaluate(() => document.body.innerText.replace(/\s+/g, " "));
  const status = (couponText.match(/Coupon applied[^.]*\.[^.]*\./) ?? couponText.match(/That coupon[^.]*\./) ?? ["(no coupon message)"])[0];
  const expected = process.env.EXPECT_DUE;
  await record("coupon-applied", expected ? status.includes(`₹${Number(expected).toLocaleString("en-IN")}`) : /applied/i.test(status), { coupon: process.env.COUPON, status });
}
await page.getByRole("checkbox").first().check();
// The billing form loads after the review opens. A customer with no saved billing details must save a name and a state
// before the payment can start (WC-188 D3), so the script saves them when the form is empty and waits for the load.
await page.waitForFunction(() => !/Loading your billing details/i.test(document.body.innerText), null, { timeout: 30000 }).catch(() => {});
const billingForm = page.locator('form[aria-label="Billing details"]');
if (await billingForm.isVisible().catch(() => false)) {
  if (!(await billingForm.locator('select[name="stateCode"]').inputValue().catch(() => ""))) await billingForm.locator('select[name="stateCode"]').selectOption({ label: "Maharashtra" });
  if (!(await billingForm.locator('input[name="legalName"]').inputValue().catch(() => ""))) await billingForm.locator('input[name="legalName"]').fill(user.username.slice(0, 40));
  await billingForm.getByRole("button", { name: /save billing details/i }).click();
  await page.waitForTimeout(3000);
}
const proceed = page.getByRole("button", { name: /continue to razorpay|confirm hire/i }).first();
await record("review-accepted", await proceed.isEnabled().catch(() => false));
await proceed.click();

// 4. Pay in the Razorpay window with the TEST card (Razorpay publishes 4718 6091 0820 4366 for Test Mode)
const frameElement = await page.waitForSelector('iframe[src*="razorpay"], iframe.razorpay-checkout-frame', { timeout: 60000 }).catch(() => null);
await record("razorpay-opened", Boolean(frameElement));
const checkout = await frameElement.contentFrame();
// The Razorpay window renders after its own scripts load; wait for real content, then record what it shows.
await page.waitForTimeout(8000);
const frameText = await checkout.locator("body").innerText().catch(() => "");
await record("razorpay-rendered", frameText.trim().length > 0, { frameText: frameText.replace(/\s+/g, " ").slice(0, 400) });
// Razorpay asks for a contact number first; Test Mode accepts any ten digits.
const contact = checkout.locator('input[name="contact"]').first();
if (await contact.isVisible().catch(() => false)) {
  await contact.focus();
  await page.keyboard.type("9123456780", { delay: 60 });
  await page.screenshot({ path: "/out/hire-05b-contact-filled.png" });
  await checkout.getByText("Continue", { exact: true }).first().click({ force: true });
  await page.waitForTimeout(3000);
  await page.screenshot({ path: "/out/hire-05b2-after-continue.png" });
}
await checkout.getByText("Cards", { exact: true }).first().click({ force: true, timeout: 20000 }).catch(() => {});
await page.waitForTimeout(1500);
await checkout.locator('input[name="card.number"], input[placeholder*="Card Number" i]').first().fill("4718 6091 0820 4366");
await checkout.locator('input[name="card.expiry"], input[placeholder*="Expiry" i]').first().fill("12/30");
await checkout.locator('input[name="card.cvv"], input[placeholder*="CVV" i]').first().fill("123");
await checkout.locator('input[name="card.name"], input[placeholder*="Name" i]').first().fill("Synthetic Customer").catch(() => {});
await checkout.locator('input[name="email"]').first().fill("synthetic.customer@example.com").catch(() => {});
await page.screenshot({ path: "/out/hire-05c-card-filled.png" });
await checkout.locator('input[name="card.cvv"], input[placeholder*="CVV" i]').first().press("Tab").catch(() => {});
await page.waitForTimeout(1000);
// The pay button is a real button; clicking it by role also works when the contact-details sheet is on top of the card form.
await checkout.getByRole("button", { name: /^continue$/i }).last().click({ timeout: 15000 }).catch(async () => { await checkout.getByText("Continue", { exact: true }).last().click({ force: true }); });
await page.waitForTimeout(3000);
await checkout.getByRole("button", { name: /^continue$/i }).last().click({ timeout: 8000 }).catch(() => {});
await checkout.getByText("Maybe later", { exact: true }).first().click({ force: true, timeout: 8000 }).catch(() => {});
await page.waitForTimeout(4000);
await page.screenshot({ path: "/out/hire-05d-after-card.png" });
// Test Mode bank step: any code is accepted.
const otp = checkout.locator('input[placeholder*="OTP" i]').first();
if (await otp.isVisible({ timeout: 15000 }).catch(() => false)) {
  await otp.focus();
  await page.keyboard.type("123456", { delay: 60 });
  await checkout.getByText("Continue", { exact: true }).last().click({ force: true });
  await page.waitForTimeout(5000);
  await page.screenshot({ path: "/out/hire-05e-after-otp.png" });
}
// Test mode shows a bank page with a Success button
const success = checkout.getByRole("button", { name: /success/i }).first();
await success.click({ timeout: 30000 }).catch(() => {});

// 5. The platform carries the Hire on: the customer lands on the new agent's page
await page.waitForURL((u) => /^\/relationships\/[0-9a-f-]{36}/.test(u.pathname), { timeout: 90000 }).catch(() => {});
const relationship = (page.url().match(/relationships\/([0-9a-f-]{36})/) ?? [])[1];
await record("landed-on-agent", Boolean(relationship), { relationship, providerFailure: calls.find((c) => c.path.startsWith("razorpay")) ?? null });

// The invoice is checked in the hiresetup journey: Billing says "Not started yet" until setup ends, so it cannot be judged here.
await finish(null);
