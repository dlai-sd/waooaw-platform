// Throwaway: customer B registers using customer A's WhatsApp number (duplicate), and then B registers again to see the resumed state.
import { chromium } from "@playwright/test";
import { createHmac } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";

const ORIGIN = "https://cp.demo.waooaw.com";
const OUT = "/out";
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = run.customers[process.env.WALK_USER || "B"];
const dupMobile = run.customers[process.env.DUP_FROM || "A"].mobile;

function b32(text) { const a = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"; let bits = ""; for (const c of text.replace(/=+$/, "")) bits += a.indexOf(c).toString(2).padStart(5, "0"); const out = []; for (let i = 0; i + 8 <= bits.length; i += 8) out.push(parseInt(bits.slice(i, i + 8), 2)); return Buffer.from(out); }
function totp(secret, now = Date.now()) { const counter = Buffer.alloc(8); counter.writeBigUInt64BE(BigInt(Math.floor(now / 30000))); const h = createHmac("sha1", b32(secret)).update(counter).digest(); const o = h[h.length - 1] & 15; const code = ((h[o] & 127) << 24 | h[o + 1] << 16 | h[o + 2] << 8 | h[o + 3]) % 1000000; return String(code).padStart(6, "0"); }

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
const log = [];
const calls = [];
let step = "start";
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin !== ORIGIN || !/^\/api/.test(u.pathname) || u.pathname.startsWith("/api/auth/")) return;
  const body = r.status() >= 300 ? (await r.text().catch(() => "")).slice(0, 300) : "";
  calls.push({ step, t: new Date().toISOString().slice(11, 19), method: r.request().method(), status: r.status(), path: u.pathname, body });
});
const view = () => page.evaluate(() => ({ url: location.pathname, alerts: [...document.querySelectorAll('[role="alert"],[role="status"],.portal-error,.error')].map((d) => d.innerText.replace(/\s+/g, " ").slice(0, 300)), buttons: [...document.querySelectorAll("button,a")].filter((b) => b.offsetParent !== null).map((b) => b.textContent.trim().slice(0, 40)).filter(Boolean).slice(0, 14), text: document.body.innerText.replace(/\s+/g, " ").slice(0, 500) }));
let n = 0;
async function snap(name, note = {}) { step = name; await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {}); const v = await view().catch(() => ({})); await page.screenshot({ path: `${OUT}/d${String(++n).padStart(2, "0")}-${name}.png`, fullPage: true }).catch(() => {}); log.push({ step: name, t: new Date().toISOString().slice(11, 19), ...note, ...v }); }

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
if (await page.locator("#otp").waitFor({ state: "visible", timeout: 8000 }).then(() => true).catch(() => false)) { await page.locator("#otp").fill(totp(user.otpSecret)); await page.locator("#kc-login").click(); }
await page.waitForURL((u) => u.origin === ORIGIN && !u.pathname.startsWith("/login") && !u.pathname.startsWith("/api/auth"), { timeout: 60000 }).catch(() => {});
await snap("signed-in");

await page.goto(ORIGIN + "/register?returnTo=%2Fmarketplace", { waitUntil: "domcontentloaded" });
await page.waitForTimeout(3000);
await snap("register-form");
const name = page.locator('input[autocomplete="name"]');
if (await name.count()) {
  await name.fill("Duplicate Tester");
  await page.locator('input[autocomplete="organization"]').fill("Duplicate Test Clinic");
  await page.locator("form input").last().fill("Dental clinic");
  await page.getByRole("button", { name: /save and continue/i }).click();
  await page.waitForTimeout(6000);
  await snap("profile-saved");
  const phone = page.locator('input[type="tel"]');
  if (await phone.count()) {
    await phone.fill(dupMobile);
    await page.getByRole("button", { name: /send whatsapp verification code/i }).click().catch(() => {});
    await page.waitForTimeout(8000);
    await snap("mobile-start-with-duplicate-number");
    const code = page.locator('input[name="code"]');
    if (await code.count()) {
      await code.fill("123456");
      await page.getByRole("button", { name: /verify code/i }).click().catch(() => {});
      await page.waitForTimeout(6000);
      await snap("mobile-confirmed");
      const finish = page.getByRole("button", { name: /^register$|complete|finish|continue/i }).first();
      if (await finish.count()) { await finish.click().catch(() => {}); await page.waitForTimeout(6000); await snap("register-completed-or-refused"); }
    }
  }
} else log.push({ step: "register", note: "no name field" });

writeFileSync(`${OUT}/dup.json`, JSON.stringify({ log, calls }, null, 1));
await browser.close();
console.log("DUP steps", log.length, "calls", calls.length);
