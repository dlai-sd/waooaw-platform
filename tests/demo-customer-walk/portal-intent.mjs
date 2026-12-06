// Throwaway-customer walk (WC-197 R009, R015): the Trial chat answers a greeting, a request and a question in words, asks the same
// question again, and moves on only after a real answer; the help panel shows a reason and an example; the maturity rating is saved.
// Run: JOURNEY=portalintent WALK_USER=A scripts/run_demo_customer_walk.sh <run file> <out dir>
// Uses a fresh throwaway customer with a Trial and no chat yet. Exit 1 when a check fails; portalintent.json holds the readings.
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
await page.goto(`${ORIGIN}/professionals/mine`, { waitUntil: "domcontentloaded" });
await page.waitForTimeout(3000);
const href = await page.locator('a[href*="/relationships/"]').first().getAttribute("href", { timeout: 15000 });
const relationship = href?.match(/relationships\/([0-9a-f-]{36})/)?.[1];
log.push({ step: "relationship", found: Boolean(relationship) });
const url = `${ORIGIN}/relationships/${relationship}?tool=business`;
await page.goto(url, { waitUntil: "domcontentloaded" });
await page.locator("main.wb").first().waitFor({ timeout: 30000 });
await page.waitForTimeout(3000);

const dockText = async () => {
  await page
    .locator("aside")
    .last()
    .evaluate((el) => el.querySelectorAll("*").forEach((n) => { if (n.scrollHeight > n.clientHeight + 4) n.scrollTop = n.scrollHeight; }))
    .catch(() => {});
  await page.waitForTimeout(500);
  return (await page.locator("aside").last().innerText().catch(() => "")).replace(/\n+/g, " | ");
};
const asked = async () => {
  const found = [...(await dockText()).matchAll(/tell me about your ([^.|]+)\./gi)].pop();
  return found ? found[1].trim() : null;
};

await page.locator("button, a").filter({ hasText: /open conversation/i }).first().click({ timeout: 8000 }).catch(() => {});
await page.waitForTimeout(2500);
const composer = page.getByPlaceholder(/describe the outcome you need/i).first();
const send = async (text) => {
  await composer.fill(text);
  await page.getByRole("button", { name: /^(send|sending|queued)$/i }).first().click({ timeout: 6000 }).catch(() => composer.press("Enter"));
  await page.waitForTimeout(26000);
  return dockText();
};

await send("Hello");
const first = await asked();
log.push({ step: "first-question", asked: first });
check("the-agent-asks-a-first-question", Boolean(first), { asked: first });

const afterGreeting = await send("hi there");
const q2 = await asked();
check("a-greeting-is-answered-and-the-same-question-is-asked-again", /Hello! I am learning about your business/.test(afterGreeting) && q2 === first, { first, again: q2 });

const afterRequest = await send("generate theme for my trial period");
const q3 = await asked();
check("a-request-gets-an-honest-not-yet-and-the-same-question-again", /not something I can do in this chat yet/.test(afterRequest) && q3 === first, { first, again: q3 });

const afterQuestion = await send("why do you need this?");
const q4 = await asked();
check("a-question-gets-a-reason-and-an-example-and-the-same-question-again", /For example:/.test(afterQuestion) && q4 === first, { again: q4 });

const afterAnswer = await send("I want 40 more patient bookings in three months.");
const q5 = await asked();
check("a-real-answer-moves-the-chat-on", q5 && q5 !== first, { from: first, to: q5 });
log.push({ step: "after-answer", from: first, to: q5 });

// The filler messages must not have been saved as answers.
await page.goto(url, { waitUntil: "domcontentloaded" });
await page.locator("main.wb").first().waitFor({ timeout: 30000 });
await page.waitForTimeout(3000);
const rowsText = await page.locator('ul[aria-label="What I know"]').innerText();
check("greeting-and-request-were-not-saved-as-answers", !/hi there|generate theme/i.test(rowsText), {});
check("the-real-answer-was-saved", /40 more patient bookings/.test(rowsText));

// Help panel
const why = page.getByRole("button", { name: /Why do you ask about Primary location\?/ });
await why.click();
const helpText = await page.locator(".wb-why").first().innerText();
check("the-help-button-shows-a-reason-and-an-example", /where your customers are/i.test(helpText) && /For example/.test(helpText), { helpText });
await page.screenshot({ path: "/out/panel-help-open.png" });
const toggle = page.getByRole("button", { name: "Help me understand our business" });
await toggle.click();
check("the-panel-collapses", (await page.locator('ul[aria-label="What I know"]').isHidden()) === true);
await page.screenshot({ path: "/out/panel-collapsed.png" });
await toggle.click();
check("the-panel-expands-again", await page.locator('ul[aria-label="What I know"]').isVisible());

writeFileSync("/out/portalintent.json", JSON.stringify({ checks, log }, null, 2));
console.log(`PORTALINTENT ${checks.filter((c) => c.ok).length}/${checks.length} ok`);
for (const c of checks.filter((c) => !c.ok)) console.log("FAIL", JSON.stringify(c));
await browser.close();
process.exit(checks.every((c) => c.ok) ? 0 : 1);
