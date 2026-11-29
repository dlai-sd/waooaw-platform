// Throwaway-customer walk (WC-180 R009): exercise every control on the agent workspace. Run: JOURNEY=workspace REL=<relationshipId> scripts/run_demo_customer_walk.sh
import { chromium } from "@playwright/test";
import { createHmac } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";

const ORIGIN = "https://cp.demo.waooaw.com";
const OUT = "/out";
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = run.customers[process.env.WALK_USER || "A"];
const REL = process.env.REL;

function b32(text) { const a = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"; let bits = ""; for (const c of text.replace(/=+$/, "")) bits += a.indexOf(c).toString(2).padStart(5, "0"); const out = []; for (let i = 0; i + 8 <= bits.length; i += 8) out.push(parseInt(bits.slice(i, i + 8), 2)); return Buffer.from(out); }
function totp(secret, now = Date.now()) { const counter = Buffer.alloc(8); counter.writeBigUInt64BE(BigInt(Math.floor(now / 30000))); const h = createHmac("sha1", b32(secret)).update(counter).digest(); const o = h[h.length - 1] & 15; const code = ((h[o] & 127) << 24 | h[o + 1] << 16 | h[o + 2] << 8 | h[o + 3]) % 1000000; return String(code).padStart(6, "0"); }

const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
const log = [];
const calls = [];
const consoleErrors = [];
let step = "start";
page.on("console", (m) => { if (m.type() === "error") consoleErrors.push({ step, text: m.text().slice(0, 200) }); });
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin !== ORIGIN || !/^\/api/.test(u.pathname) || u.pathname.startsWith("/api/auth/")) return;
  const body = r.status() >= 300 ? (await r.text().catch(() => "")).replace(/eyJ[A-Za-z0-9_.-]{20,}/g, "<jwt>").slice(0, 260) : "";
  calls.push({ step, t: new Date().toISOString().slice(11, 19), method: r.request().method(), status: r.status(), path: u.pathname + u.search.slice(0, 60), body });
});
const view = () => page.evaluate(() => ({
  url: location.pathname,
  h: [...document.querySelectorAll("h1,h2,h3")].slice(0, 8).map((h) => h.textContent.trim().slice(0, 80)),
  alerts: [...document.querySelectorAll('[role="alert"],[role="status"]')].map((d) => d.innerText.replace(/\s+/g, " ").slice(0, 240)).filter(Boolean),
  buttons: [...document.querySelectorAll("button,a[role=button],[role=tab]")].filter((b) => b.offsetParent !== null).map((b) => b.textContent.trim().slice(0, 36) + (b.disabled ? " [disabled]" : "")).filter(Boolean).slice(0, 26),
  text: document.body.innerText.replace(/\s+/g, " ").slice(0, 700),
}));
let n = 0;
async function snap(name, note = {}) { step = name; await page.waitForLoadState("networkidle", { timeout: 8000 }).catch(() => {}); const v = await view().catch(() => ({})); await page.screenshot({ path: `${OUT}/x${String(++n).padStart(2, "0")}-${name}.png`, fullPage: true }).catch(() => {}); log.push({ step: name, t: new Date().toISOString().slice(11, 19), ...note, ...v }); }
async function click(label, locator) {
  if (!(await locator.count())) { log.push({ step: "missing-" + label }); return false; }
  await locator.first().click({ timeout: 5000 }).catch((e) => log.push({ step: "click-failed-" + label, error: String(e).slice(0, 140) }));
  await page.waitForTimeout(3500);
  await snap(label);
  return true;
}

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

await page.goto(ORIGIN + "/relationships/" + REL, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);
await snap("workspace");
for (const [label, name] of [["tab-plan", /^plan$/i], ["tab-decisions", /^decisions$/i], ["tab-work", /^work$/i], ["tab-overview", /^overview$/i]]) {
  await click(label, page.getByRole("button", { name }).or(page.getByRole("tab", { name })));
}
await click("refresh", page.getByRole("button", { name: /^refresh$/i }));
await click("talk-to-professional", page.getByRole("button", { name: /talk to your professional/i }).or(page.getByRole("link", { name: /talk to your professional/i })));
await click("dock-open-conversation", page.getByRole("button", { name: /professional conversation/i }));
const box = page.getByRole("textbox").last();
if (await box.count()) {
  await box.fill("Hello. We are a small dental clinic in Pune. Please introduce yourself and tell me what you can do for us.").catch(() => {});
  const send = page.getByRole("button", { name: /^(send|submit)/i }).first();
  log.push({ step: "composer", sendPresent: (await send.count()) > 0 });
  if (await send.count()) { await send.click().catch(() => {}); await page.waitForTimeout(25000); await snap("after-first-message"); }
}
await click("back-to-calendar", page.getByRole("link", { name: /back to your calendar/i }).or(page.getByRole("button", { name: /back to your calendar/i })));
writeFileSync(`${OUT}/workspace2.json`, JSON.stringify({ log, calls, consoleErrors }, null, 1));
await browser.close();
console.log("WS2 steps", log.length, "calls", calls.length);
