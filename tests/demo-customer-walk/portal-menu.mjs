// Throwaway-customer walk (WC-195 R009, WC-197 R007): the section menu in the conversation panel and the Platforms page.
// Run: JOURNEY=portalmenu WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const log = [];
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
await signIn(page, user);
await page.goto(`${ORIGIN}/relationships/${process.env.REL}?tool=business`, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(5000);
const text = async () => (await page.locator("main.wb").first().innerText().catch(() => "")).replace(/\n+/g, " | ").slice(0, 1500);
await page.locator("button, a").filter({ hasText: /open conversation/i }).first().click({ timeout: 8000 }).catch(() => {});
await page.waitForTimeout(2500);
await page.getByText(/your business/i).last().click({ timeout: 5000 }).catch((e) => log.push({ step: "menu-open", error: String(e).slice(0, 100) }));
await page.waitForTimeout(1000);
await page.screenshot({ path: "/out/menu-open.png" });
log.push({ step: "menu", menuitems: await page.getByRole("menuitem").allInnerTexts(), buttons: await page.locator("aside button").allInnerTexts() });
const platforms = page.locator("aside button").filter({ hasText: /profile-platforms/ }).first();
if (await platforms.count()) {
  await platforms.click();
  await page.waitForTimeout(1500);
  await page.screenshot({ path: "/out/platforms-page.png" });
  log.push({ step: "platforms-page", text: await text(), editor: await page.locator("main.wb textarea").first().inputValue().catch(() => null) });
}
writeFileSync("/out/portalmenu.json", JSON.stringify({ log }, null, 1));
console.log("PORTALMENU done");
await browser.close();
