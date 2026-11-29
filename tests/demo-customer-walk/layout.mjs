// Throwaway: measure sidebar vs main content geometry at two widths, and probe public pages unauthenticated.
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
const result = { pub: [], layout: [] };

// public pages, no sign-in
{
  const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
  const errs = [];
  page.on("response", (r) => { if (r.status() >= 400 && new URL(r.url()).origin === ORIGIN) errs.push({ s: r.status(), u: r.url().replace(ORIGIN, "").slice(0, 100) }); });
  for (const path of ["/", "/marketplace", "/professionals/digital-marketing-professional", "/login", "/register", "/privacy", "/terms", "/employment-contract", "/pricing", "/robots.txt", "/sitemap.xml", "/health"]) {
    errs.length = 0;
    const r = await page.goto(ORIGIN + path, { waitUntil: "domcontentloaded" }).catch((e) => ({ status: () => "ERR " + String(e).slice(0, 60) }));
    await page.waitForTimeout(1500);
    const t = await page.evaluate(() => ({ title: document.title, h: [...document.querySelectorAll("h1")].map((x) => x.textContent.trim().slice(0, 60)).slice(0, 2), len: document.body.innerText.length })).catch(() => ({}));
    result.pub.push({ path, status: r.status(), final: page.url().replace(ORIGIN, ""), ...t, failed: [...errs] });
  }
}

// signed-in layout
const context = await browser.newContext({ viewport: { width: 1366, height: 900 } });
const page = await context.newPage();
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

for (const width of [1366, 1920, 1024]) {
  await page.setViewportSize({ width, height: 900 });
  for (const path of ["/profile", "/marketplace", "/relationships/" + REL]) {
    await page.goto(ORIGIN + path, { waitUntil: "domcontentloaded" });
    await page.waitForTimeout(2500);
    const m = await page.evaluate(() => {
      const rect = (el) => (el ? (({ left, right, top, width }) => ({ left: Math.round(left), right: Math.round(right), width: Math.round(width) }))(el.getBoundingClientRect()) : null);
      const side = [...document.querySelectorAll("aside,nav")].map((e) => ({ tag: e.tagName, cls: String(e.className).slice(0, 40), ...rect(e), pos: getComputedStyle(e).position })).filter((x) => x.width > 100 && x.width < 400).slice(0, 3);
      const main = document.querySelector("main");
      const h1 = document.querySelector("h1");
      return { side, main: main ? { ...rect(main), padL: getComputedStyle(main).paddingLeft, marL: getComputedStyle(main).marginLeft } : null, h1: h1 ? rect(h1) : null, scrollW: document.documentElement.scrollWidth };
    });
    result.layout.push({ width, path: path.slice(0, 22), ...m });
  }
}
writeFileSync(`${OUT}/layout.json`, JSON.stringify(result, null, 1));
await browser.close();
console.log("LAYOUT done");
