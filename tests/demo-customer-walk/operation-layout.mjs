// Throwaway-customer walk (WC-182 D4): the calendar workspace gives the calendar a usable column and nothing overlaps.
// Run: JOURNEY=oplayout REL=<relationshipId> scripts/run_demo_customer_walk.sh
// Fails (exit 1) when the calendar column is narrower than 320 px at 1024, 1366 or 1920 pixels, or when two text elements overlap.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";

const ORIGIN = "https://cp.demo.waooaw.com";
const MINIMUM_CALENDAR_PX = 320;
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = run.customers[process.env.WALK_USER || "A"];
const REL = process.env.REL;
const browser = await chromium.launch();
const results = [];
let failed = false;

for (const width of [1024, 1366, 1920]) {
  const page = await (await browser.newContext({ viewport: { width, height: 900 } })).newPage();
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
  await page.waitForSelector(".op-body", { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(500);
  const measured = await page.evaluate(() => {
    const main = document.querySelector(".op-main");
    const items = [...document.querySelectorAll(".op-shell *")].filter((e) => e.children.length === 0 && e.textContent.trim().length > 2 && e.offsetParent !== null);
    const overlaps = [];
    for (let i = 0; i < items.length && overlaps.length < 5; i++) for (let j = i + 1; j < items.length && overlaps.length < 5; j++) {
      if (items[i].contains(items[j]) || items[j].contains(items[i])) continue;
      const a = items[i].getBoundingClientRect(), b = items[j].getBoundingClientRect();
      if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 4 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 4)
        overlaps.push([items[i].textContent.trim().slice(0, 28), items[j].textContent.trim().slice(0, 28)]);
    }
    return { calendarColumn: main ? Math.round(main.getBoundingClientRect().width) : null, overlaps };
  });
  const ok = measured.calendarColumn !== null && measured.calendarColumn >= MINIMUM_CALENDAR_PX && measured.overlaps.length === 0;
  failed = failed || !ok;
  results.push({ width, ...measured, ok });
  await page.screenshot({ path: `/out/oplayout-${width}.png` }).catch(() => {});
  await page.close();
}
writeFileSync("/out/oplayout.json", JSON.stringify(results, null, 1));
console.log("OPLAYOUT", results.map((r) => `${r.width}:${r.calendarColumn}px${r.ok ? " ok" : " FAIL"}`).join(" "));
await browser.close();
process.exit(failed ? 1 : 0);
