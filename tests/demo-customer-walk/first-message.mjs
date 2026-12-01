// Throwaway-customer walk (WC-182 D2 and D3): a Trial customer sends a first message from the composer, the message is
// accepted by the server and the professional's reply appears on the timeline. Run: JOURNEY=firstmessage REL=<relationshipId> scripts/run_demo_customer_walk.sh
// Fails (exit 1) unless the send POST (the one that carries the message, not a read acknowledgement) is 2xx and a new reply
// from the professional appears, or when the composer shows a script error.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;
const MESSAGE = "Hello, my business is a small bakery in Pune. I want more weekday customers.";
const REPLY_WAIT_MS = 60000;
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
const posts = [];
page.on("response", async (r) => {
  const u = new URL(r.url());
  if (u.origin === ORIGIN && u.pathname === `/api/conversations/${REL}` && r.request().method() === "POST")
    posts.push({ status: r.status(), body: (await r.text().catch(() => "")).slice(0, 300), request: (r.request().postData() || "").slice(0, 80), isSend: (r.request().postData() || "").includes(MESSAGE) });
});
await signIn(page, user);
await page.goto(ORIGIN + "/relationships/" + REL, { waitUntil: "domcontentloaded" });
await page.getByText(/open conversation/i).first().click().catch(() => {});
await page.getByRole("button", { name: /use text instead/i }).first().click().catch(() => {});
const draft = page.getByPlaceholder(/describe the outcome you need/i).first();
await draft.waitFor({ timeout: 30000 });
const skill = page.getByLabel(/skill for this message/i).first();
if ((await skill.count()) && !(await skill.inputValue().catch(() => ""))) {
  const first = await skill.locator("option:not([value=''])").first().getAttribute("value").catch(() => null);
  if (first) await skill.selectOption(first);
}
const repliesBefore = await page.locator("article.message-professional").count();
await draft.fill(MESSAGE);
await page.getByRole("button", { name: /^send$/i }).first().click();
const replied = await page
  .waitForFunction(
    (before) => [...document.querySelectorAll("article.message-professional")].filter((a) => a.innerText.replace(/\s+/g, " ").trim().length > 20).length > before,
    repliesBefore,
    { timeout: REPLY_WAIT_MS },
  )
  .then(() => true)
  .catch(() => false);
const view = await page.evaluate(() => ({
  alerts: [...document.querySelectorAll('[role="alert"],[role="status"]')].map((d) => d.innerText.replace(/\s+/g, " ").slice(0, 160)),
  text: document.body.innerText.replace(/\s+/g, " "),
}));
await page.screenshot({ path: "/out/firstmessage.png", fullPage: true }).catch(() => {});
const sends = posts.filter((p) => p.isSend);
const accepted = sends.length > 0 && sends[0].status >= 200 && sends[0].status < 300;
const scriptError = view.alerts.some((a) => /cannot read properties/i.test(a));
const unsent = /unsent on this device/i.test(view.text);
const ok = accepted && replied && !scriptError && !unsent;
writeFileSync("/out/firstmessage.json", JSON.stringify({ posts, alerts: view.alerts, unsent, scriptError, accepted, replied, ok }, null, 1));
console.log("FIRSTMESSAGE", ok ? "ok" : "FAIL", JSON.stringify({ sendPosts: sends.map((p) => p.status), otherPosts: posts.length - sends.length, replied, scriptError, unsent }));
await browser.close();
process.exit(ok ? 0 : 1);
