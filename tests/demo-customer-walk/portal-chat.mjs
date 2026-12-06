// Throwaway-customer walk (WC-197 R001, R004 to R006, R009 to R012): the conversation panel on a Trial agent's workbench.
// Run: JOURNEY=portalchat WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
// Sends two short customer messages, so use a throwaway customer. Writes portalchat.json and screenshots; exits 1 on a failed check.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;
const checks = [];
const log = [];
const check = (name, ok, detail = {}) => checks.push({ check: name, ok: Boolean(ok), ...detail });
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
const calls = [];
page.on("response", (r) => {
  const u = new URL(r.url());
  if (u.pathname.startsWith("/api/") && r.request().method() !== "GET") calls.push({ m: r.request().method(), s: r.status(), p: u.pathname });
});
await signIn(page, user);
await page.goto(`${ORIGIN}/relationships/${REL}?tool=business`, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(4000);

const dockToggle = page.locator("button, a").filter({ hasText: /open conversation/i }).first();
await dockToggle.click({ timeout: 10000 }).catch((e) => log.push({ step: "dock-open", error: String(e).slice(0, 120) }));
await page.waitForTimeout(3000);
await page.screenshot({ path: "/out/chat-open.png" });
const dock = page.getByRole("complementary").filter({ has: page.getByPlaceholder(/./) }).last();
const dockText = async () => (await page.locator("aside").last().innerText().catch(() => "")).slice(0, 2500);
log.push({ step: "dock-after-open", text: await dockText() });
log.push({ step: "dock-buttons", buttons: await page.getByRole("button").allInnerTexts() });

const box = page.getByPlaceholder(/describe the outcome|message|ask/i).first();
const boxFound = await box.count();
check("composer-present", boxFound > 0);
if (boxFound) {
  const send = async (text, name) => {
    await box.fill(text);
    await page.getByRole("button", { name: /^(send|sending|queued)$/i }).first().click({ timeout: 8000 }).catch(() => box.press("Enter"));
    await page.waitForTimeout(25000);
    await page.screenshot({ path: `/out/chat-${name}.png` });
    return dockText();
  };
  const first = await send("Hello. I run a small dental clinic in Pune and want more patients from Instagram.", "after-first");
  log.push({ step: "after-first", text: first });
  const second = await send("My clinic is called Smile Care and it is in Kothrud, Pune.", "after-second");
  log.push({ step: "after-second", text: second });
  const trialNotices = (second.match(/trial/gi) || []).length;
  check("R009-trial-notice-once", (second.match(/trial (mode|agent|reply|notice)|this is a trial/gi) || []).length <= 1, { trialNotices });
  check("R009-reply-not-same-question-again", second.split("\n").filter((l) => l.trim().endsWith("?")).length === new Set(second.split("\n").filter((l) => l.trim().endsWith("?"))).size);
  const unread = (second.match(/unread messages/gi) || []).length;
  check("R010-unread-marker-at-most-once", unread <= 1, { unread });
}
check("composer-api-calls-ok", calls.filter((c) => c.s >= 400).length === 0, { failed: calls.filter((c) => c.s >= 400) });
log.push({ step: "calls", calls });

const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portalchat.json", JSON.stringify({ ok: failed.length === 0, checks, log }, null, 1));
console.log("PORTALCHAT", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
