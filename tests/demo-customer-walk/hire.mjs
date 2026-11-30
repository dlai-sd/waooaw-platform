// Throwaway-customer Hire walk on Demo in Razorpay TEST mode (WC-186 R016).
// Run: JOURNEY=hire WALK_USER=A scripts/run_demo_customer_walk.sh <run file> test-results/demo-customer-walk/hire
// Steps: sign in, read the Hire price in the marketplace, accept and continue to Razorpay, pay with the Razorpay TEST card,
// land on the new agent's page, find the invoice in Billing. Exit 1 at the first step that does not hold; every step is
// recorded in hire.json with a screenshot. The Razorpay window is a third-party page: its selectors are best effort and
// were not exercised before the Founder published the package, so a failure at the "pay" step is a script finding to fix,
// not necessarily a platform defect (the screenshot shows which).
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";

const ORIGIN = "https://cp.demo.waooaw.com";
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = run.customers[process.env.WALK_USER || "A"];
const steps = [];
const calls = [];
let shot = 0;

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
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

// 1. Sign in through the real Keycloak form
await page.goto(ORIGIN + "/login", { waitUntil: "domcontentloaded" });
const started = await page.evaluate(async () => {
  const csrfToken = (await (await fetch("/api/auth/csrf")).json()).csrfToken;
  const r = await fetch("/api/auth/signin/keycloak", { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" }, body: new URLSearchParams({ csrfToken, callbackUrl: "/home", waooawIntent: "LOGIN", json: "true" }) });
  return (await r.json().catch(() => ({}))).url;
});
await page.goto(started);
await page.locator("#username").fill(user.username);
await page.locator("#password").fill(user.password);
await page.locator("#kc-login").click();
await page.waitForURL((u) => u.origin === ORIGIN && !u.pathname.startsWith("/login") && !u.pathname.startsWith("/api/auth"), { timeout: 60000 }).catch(() => {});
await record("signed-in", new URL(page.url()).origin === ORIGIN && !page.url().includes("/login"));

// 2. The Hire price is shown and the control is open
await page.goto(ORIGIN + "/marketplace", { waitUntil: "domcontentloaded" });
await page.waitForSelector("text=/Review Hire/i", { timeout: 30000 }).catch(() => {});
const hireButton = page.getByRole("button", { name: /review hire/i }).first();
const disabled = await hireButton.isDisabled().catch(() => true);
const priceText = await page.evaluate(() => (document.body.innerText.match(/₹\s?[\d,]+(\.\d+)?[^\n]{0,40}/) ?? [""])[0]);
await record("hire-open-with-price", !disabled && /599/.test(priceText), { disabled, priceText });

// 3. Review, accept the Employment Contract, continue to Razorpay
await hireButton.click();
await page.getByRole("checkbox").first().check();
const proceed = page.getByRole("button", { name: /continue to razorpay|confirm hire/i }).first();
await record("review-accepted", await proceed.isEnabled().catch(() => false));
await proceed.click();

// 4. Pay in the Razorpay window with the TEST card (Razorpay publishes 4111 1111 1111 1111 for Test Mode)
const frameElement = await page.waitForSelector('iframe[src*="razorpay"], iframe.razorpay-checkout-frame', { timeout: 60000 }).catch(() => null);
await record("razorpay-opened", Boolean(frameElement));
const checkout = await frameElement.contentFrame();
await checkout.getByText(/card/i).first().click({ timeout: 20000 }).catch(() => {});
await checkout.locator('input[name="card.number"], input[placeholder*="Card Number" i]').first().fill("4111 1111 1111 1111");
await checkout.locator('input[name="card.expiry"], input[placeholder*="Expiry" i]').first().fill("12/30");
await checkout.locator('input[name="card.cvv"], input[placeholder*="CVV" i]').first().fill("123");
await checkout.locator('input[name="card.name"], input[placeholder*="Name" i]').first().fill("Synthetic Customer").catch(() => {});
await checkout.getByRole("button", { name: /pay/i }).first().click();
// Test mode shows a bank page with a Success button
const success = checkout.getByRole("button", { name: /success/i }).first();
await success.click({ timeout: 30000 }).catch(() => {});

// 5. The platform carries the Hire on: the customer lands on the new agent's page
await page.waitForURL((u) => /^\/relationships\/[0-9a-f-]{36}/.test(u.pathname), { timeout: 90000 }).catch(() => {});
const relationship = (page.url().match(/relationships\/([0-9a-f-]{36})/) ?? [])[1];
await record("landed-on-agent", Boolean(relationship), { relationship });

// 6. Billing shows the plan and the invoice
await page.goto(ORIGIN + "/billing", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(3000);
const billing = await page.evaluate(() => document.body.innerText.replace(/\s+/g, " ").slice(0, 600));
await record("billing-shows-invoice", /invoice/i.test(billing) && /599/.test(billing) && !/not available yet/i.test(billing), { billing: billing.slice(0, 300) });

await finish(null);
