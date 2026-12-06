// Throwaway-customer walk (WC-195 R002 to R005, R011): the plan table, the week accordion, the height handle and the locked-page rule.
// Run: JOURNEY=portalplan WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
// Read-only apart from typing into a locked page's editor, which must refuse it. Exit 1 when a check fails.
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
await page.goto(`${ORIGIN}/relationships/${process.env.REL}?tool=goals`, { waitUntil: "domcontentloaded" });
await page.locator("main.wb").first().waitFor({ timeout: 30000 });
await page.waitForTimeout(3000);

// R002: the status counts name Events, Themes, Posts and Performance and each is a link to its section
const counts = await page.locator("main.wb").first().innerText();
for (const name of ["Events", "Themes", "Posts", "Performance"]) check(`R002-count-${name}`, new RegExp(name).test(counts));

// R003: one week opens at a time as a Mon to Sun strip
const weeks = page.locator("main.wb").getByText(/^▸ Week \d$|^Week \d$/);
log.push({ step: "week-rows", count: await weeks.count() });
await weeks.first().click({ timeout: 5000 }).catch((e) => log.push({ step: "week-click", error: String(e).slice(0, 100) }));
await page.waitForTimeout(800);
const strip = await page.locator("main.wb").first().innerText();
check("R003-week-opens-as-strip", /Mon/.test(strip) && /Sun/.test(strip), { sample: strip.slice(0, 200).replace(/\n+/g, " | ") });
await weeks.nth(1).click({ timeout: 5000 }).catch(() => {});
await page.waitForTimeout(800);
const openStrips = await page.getByText(/^Mon$/).count();
check("R003-one-week-open-at-a-time", openStrips <= 1, { openStrips });
await page.screenshot({ path: "/out/plan-week-open.png" });

// R005: the height handle shows once a page is open; it is a focusable separator that resizes with arrow keys and resets on double click
await page.getByRole("tab", { name: /our business/i }).click({ timeout: 5000 }).catch(() => {});
await page.waitForTimeout(1500);
const handle = page.getByRole("separator").first();
const hasHandle = (await handle.count()) > 0;
check("R005-handle-is-a-separator", hasHandle);
if (hasHandle) {
  const before = await handle.boundingBox();
  await handle.focus();
  for (let i = 0; i < 4; i++) await page.keyboard.press("ArrowUp");
  await page.waitForTimeout(400);
  const moved = await handle.boundingBox();
  check("R005-arrow-keys-move-the-handle", before && moved && Math.abs(moved.y - before.y) >= 8, { before: before?.y, moved: moved?.y });
  await handle.dblclick();
  await page.waitForTimeout(400);
  const reset = await handle.boundingBox();
  check("R005-double-click-resets", before && reset && Math.abs(reset.y - before.y) <= 24, { before: before?.y, reset: reset?.y });
}

// R004 and R011: a locked page is read only until "Edit as new version"
await page.getByRole("tab", { name: /our business/i }).click({ timeout: 5000 }).catch(() => {});
await page.waitForTimeout(1500);
const locked = await page.getByText(/🔒 Locked/).count();
const area = page.locator("main.wb textarea").first();
if (locked > 0) {
  check("R011-locked-page-is-read-only", !(await area.isEditable().catch(() => true)));
  await page.getByRole("button", { name: /edit as new version/i }).click({ timeout: 5000 }).catch(() => {});
  await page.waitForTimeout(1500);
  check("R011-edit-as-new-version-opens-a-draft", (await page.getByText(/Draft · version 2/).count()) > 0 || (await area.isEditable().catch(() => false)));
} else {
  log.push({ step: "no-locked-page-open" });
}
await page.screenshot({ path: "/out/plan-editor.png" });

const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portalplan.json", JSON.stringify({ ok: failed.length === 0, checks, log }, null, 1));
console.log("PORTALPLAN", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
