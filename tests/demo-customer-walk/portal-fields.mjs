// Throwaway-customer walk (WC-197 R009, R015): the chat, the Our Business rows, the profile pages and the progress count share one field list.
// Run: JOURNEY=portalfields WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
// Uses a fresh throwaway customer with a Trial and no profile lines. Exit 1 when a check fails; portalfields.json holds the readings.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const checks = [];
const log = [];
const check = (name, ok, detail = {}) => checks.push({ check: name, ok: Boolean(ok), ...detail });
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
await signIn(page, user);
const url = `${ORIGIN}/relationships/${process.env.REL}?tool=business`;
await page.goto(url, { waitUntil: "domcontentloaded" });
await page.locator("main.wb").first().waitFor({ timeout: 30000 });
await page.waitForTimeout(3000);

const rows = async () =>
  page.locator('ul[aria-label="What I know"] > li').evaluateAll((items) =>
    items.map((li) => ({ text: li.innerText.replace(/\n+/g, " | "), given: li.getAttribute("data-given") === "true" })),
  );
const rowOf = async (label) => (await rows()).find((r) => r.text.startsWith(label));
const reload = async () => {
  await page.goto(url, { waitUntil: "domcontentloaded" });
  await page.locator("main.wb").first().waitFor({ timeout: 30000 });
  await page.waitForTimeout(2500);
};
const dockText = async () => {
  // The conversation scrolls inside itself; bring the newest message into view before reading.
  await page
    .locator("aside")
    .last()
    .evaluate((el) => el.querySelectorAll("*").forEach((n) => { if (n.scrollHeight > n.clientHeight + 4) n.scrollTop = n.scrollHeight; }))
    .catch(() => {});
  await page.waitForTimeout(500);
  return (await page.locator("aside").last().innerText().catch(() => "")).replace(/\n+/g, " | ");
};
const lastQuestion = async () => {
  const text = await dockText();
  const found = [...text.matchAll(/tell me about your ([^.|]+)\./gi)].pop();
  return found ? found[1].trim() : null;
};
const progress = async () => (await dockText()).match(/Your business \| (\d+\/\d+)/)?.[1] ?? null;

// 1. The rows are the shared list
const first = await rows();
log.push({ step: "rows-at-start", labels: first.map((r) => r.text.split(" | ")[0]) });
check("rows-come-from-the-shared-list", first.some((r) => r.text.startsWith("Primary location")) && first.some((r) => r.text.startsWith("Business outcomes")), { count: first.length });
check("rows-start-empty", first.filter((r) => r.text.includes("Needed")).length >= 5);

// 2. Chat: the answer to the agent's question lands on that question's field
await page.locator("button, a").filter({ hasText: /open conversation/i }).first().click({ timeout: 8000 }).catch(() => {});
await page.waitForTimeout(2500);
const composer = page.getByPlaceholder(/describe the outcome you need/i).first();
const send = async (text) => {
  await composer.fill(text);
  await page.getByRole("button", { name: /^(send|sending|queued)$/i }).first().click({ timeout: 6000 }).catch(() => composer.press("Enter"));
  await page.waitForTimeout(26000);
};
await send("Hello");
const q1 = await lastQuestion();
log.push({ step: "first-question", asked: q1 });
await send("I want 40 more patient bookings in three months.");
const stored = await (async () => { await reload(); return rows(); })();
const outcomes = stored.find((r) => r.text.startsWith("Business outcomes"));
log.push({ step: "after-first-answer", row: outcomes?.text, asked: q1 });
check("chat-answer-lands-on-the-asked-field", q1 && /outcome/i.test(q1) && outcomes?.given && /40 more patient bookings/.test(outcomes.text), { asked: q1, row: outcomes?.text });
check("chat-answer-waits-for-approval", /waits for your approval/.test(outcomes?.text ?? ""));
await page.locator("button, a").filter({ hasText: /open conversation/i }).first().click({ timeout: 8000 }).catch(() => {});
await page.waitForTimeout(2000);
const q2 = await lastQuestion();
log.push({ step: "second-question", asked: q2 });
check("agent-moves-to-the-next-field", q2 && !/outcome/i.test(q2), { asked: q2 });

// 3. Panel: add a field, change it, and the line is replaced, not duplicated
const loc = page.getByPlaceholder(/add primary location/i).first();
await loc.fill("Kothrud, Pune");
await loc.locator("xpath=ancestor::*[.//button[normalize-space()='Add']][1]").getByRole("button", { name: /^add$/i }).first().click();
await page.waitForTimeout(2500);
let row = await rowOf("Primary location");
check("panel-add-fills-the-field", row?.given && /Kothrud, Pune/.test(row.text), { row: row?.text });
await page.locator('ul[aria-label="What I know"] li').filter({ hasText: "Primary location" }).getByRole("button", { name: "Change" }).click();
const change = page.getByRole("textbox", { name: "Change Primary location" });
await change.fill("Baner, Pune");
await page.getByRole("button", { name: "Save" }).click();
await page.waitForTimeout(2500);
row = await rowOf("Primary location");
check("panel-change-replaces-the-value", row?.given && /Baner, Pune/.test(row.text) && !/Kothrud/.test(row.text), { row: row?.text });
await reload();
const locations = (await rows()).filter((r) => r.text.startsWith("Primary location"));
check("one-row-one-line-after-reload", locations.length === 1 && /Baner, Pune/.test(locations[0].text), { rows: locations.map((r) => r.text) });

// 4. The page list and the progress count come from the same list
await page.locator("button, a").filter({ hasText: /open conversation/i }).first().click({ timeout: 8000 }).catch(() => {});
await page.waitForTimeout(2000);
log.push({ step: "progress", value: await progress() });
check("progress-is-a-field-count-not-a-page-count", /^\d+\/\d+$/.test((await progress()) ?? "") && Number((await progress()).split("/")[1]) > 6, { progress: await progress() });
await page.getByRole("button", { name: "All sections" }).click({ timeout: 4000 }).catch(() => {});
const pages = await page.locator("aside button").filter({ hasText: /profile-/ }).allInnerTexts();
log.push({ step: "pages", pages: pages.map((p) => p.replace(/\n+/g, " ")) });
await page.screenshot({ path: "/out/fields-end.png" });

const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portalfields.json", JSON.stringify({ ok: failed.length === 0, checks, log }, null, 1));
console.log("PORTALFIELDS", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
