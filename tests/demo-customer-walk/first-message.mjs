// Throwaway-customer walk (WC-182 D2 and D3): a Trial customer sends a first message from the composer, the message is
// accepted by the server and it appears on the timeline. Run: JOURNEY=firstmessage REL=<relationshipId> scripts/run_demo_customer_walk.sh
// Fails (exit 1) when no message POST is made, the POST is not accepted, or the composer shows a script error.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";

const ORIGIN = "https://cp.demo.waooaw.com";
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = run.customers[process.env.WALK_USER || "A"];
const REL = process.env.REL;
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
const posts = [];
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin === ORIGIN && u.pathname === `/api/conversations/${REL}` && r.request().method() === "POST")
    posts.push({ status: r.status(), body: (await r.text().catch(() => "")).slice(0, 300), request: (r.request().postData() || "").slice(0, 80) });
});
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
await page.goto(ORIGIN + "/relationships/" + REL, { waitUntil: "domcontentloaded" });
await page.getByText(/open conversation/i).first().click().catch(() => {});
await page.getByRole("button", { name: /use text instead/i }).first().click().catch(() => {});
await page.getByPlaceholder(/describe the outcome you need/i).first().fill("Hello, my business is a small bakery in Pune. I want more weekday customers.");
await page.getByRole("button", { name: /^send$/i }).first().click();
await page.waitForTimeout(15000);
const view = await page.evaluate(() => ({
  alerts: [...document.querySelectorAll('[role="alert"],[role="status"]')].map((d) => d.innerText.replace(/\s+/g, " ").slice(0, 160)),
  text: document.body.innerText.replace(/\s+/g, " "),
}));
await page.screenshot({ path: "/out/firstmessage.png", fullPage: true }).catch(() => {});
const accepted = posts.some((p) => p.status === 200 || p.status === 202);
const scriptError = view.alerts.some((a) => /cannot read properties/i.test(a));
const unsent = /unsent on this device/i.test(view.text);
const ok = accepted && !scriptError && !unsent;
writeFileSync("/out/firstmessage.json", JSON.stringify({ posts, alerts: view.alerts, unsent, scriptError, accepted, ok }, null, 1));
console.log("FIRSTMESSAGE", ok ? "ok" : "FAIL", JSON.stringify({ posts: posts.map((p) => p.status), scriptError, unsent }));
await browser.close();
process.exit(ok ? 0 : 1);
