// Throwaway-customer walk (WC-195, WC-197, WC-198): measures the signed-in portal and the customer workbench on Demo.
// Run: JOURNEY=portal WALK_USER=A scripts/run_demo_customer_walk.sh <run file> <out dir>     (read-only; the customer needs a Trial)
// Writes portal.json (every check with its measured value) and a screenshot per page and width. Exits 1 when a check fails.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const checks = [];
const log = [];
const consoleErrors = [];
const check = (name, ok, detail = {}) => checks.push({ check: name, ok: Boolean(ok), ...detail });
const browser = await chromium.launch();

async function open(width, height, scheme = "light") {
  const context = await browser.newContext({ viewport: { width, height }, colorScheme: scheme });
  const page = await context.newPage();
  page.on("console", (m) => m.type() === "error" && consoleErrors.push({ width, text: m.text().slice(0, 160) }));
  await signIn(page, user);
  return page;
}

const box = (page, selector) =>
  page.evaluate((s) => {
    const e = document.querySelector(s);
    if (!e) return null;
    const r = e.getBoundingClientRect();
    return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) };
  }, selector);

// Portal shell at three widths: logo height (R002), rail hidden by default and its opener (R003), no horizontal overflow.
for (const [width, height] of [[1440, 900], [768, 900], [360, 800]]) {
  const page = await open(width, height);
  await page.goto(`${ORIGIN}/professionals/mine`, { waitUntil: "domcontentloaded" });
  await page.waitForSelector(".app-topbar", { timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(1500);
  const logo = await box(page, ".app-topbar .brand-link img");
  const bar = await box(page, ".app-topbar");
  const opener = await page.locator(".navigation-opener").count();
  const rail = await page.evaluate(() => {
    const e = document.querySelector("nav, [data-navigation-rail], .navigation-rail");
    if (!e) return null;
    const r = e.getBoundingClientRect();
    return { w: Math.round(r.width), visible: r.width > 0 && getComputedStyle(e).visibility !== "hidden" };
  });
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  check(`R002-logo-height-${width}`, logo && logo.h >= 56 && logo.h <= 64, { logo, bar });
  check(`R003-rail-hidden-by-default-${width}`, !rail?.visible && opener > 0, { rail, opener });
  check(`no-horizontal-overflow-${width}`, overflow <= 1, { overflow });
  await page.screenshot({ path: `/out/mine-${width}.png` }).catch(() => {});
  if (width === 1440) {
    // The picker lists only the models the Founder switched on, so it is checked only when the list holds at least one.
    const enabled = await page.evaluate(async () => ((await (await fetch("/api/models")).json())?.items ?? []).length);
    const modelPicker = (await page.getByRole("button", { name: /model/i }).count()) + (await page.getByLabel(/model/i).count());
    check("WC198-R005-model-picker-in-top-bar", enabled === 0 || modelPicker > 0, { enabled, count: modelPicker });
    const endDate = await page.getByText(/trial ends/i).count();
    check("R005-end-date-on-card", endDate > 0);
    const open = page.locator("a, button").filter({ hasText: /open conversation/i }).first();
    await open.click({ timeout: 8000 }).catch((e) => log.push({ step: "open-click", error: String(e).slice(0, 140) }));
    const pending = await open.getAttribute("aria-busy").catch(() => null);
    log.push({ step: "open-conversation-aria-busy", value: pending });
    await page.waitForURL(/\/relationships\//, { timeout: 30000 }).catch(() => {});
    await page.waitForTimeout(4000);
    log.push({ step: "relationship-url", url: page.url() });
    await page.screenshot({ path: "/out/workbench-1440.png" }).catch(() => {});
    const tools = await page.getByRole("tab").allInnerTexts();
    check("R013-four-tools-in-top-bar", ["Who am I", "Our Business", "Set My Goals", "Tune my performance"].every((t) => tools.some((x) => x.includes(t))), { tools });
    check("WC195-R001-no-whole-page-scroll-1440", await page.evaluate(() => document.documentElement.scrollHeight <= window.innerHeight + 1), {
      scrollHeight: await page.evaluate(() => document.documentElement.scrollHeight),
    });
    const text = (await page.locator("body").innerText()).slice(0, 3500);
    log.push({ step: "workbench-text", text });
    log.push({ step: "workbench-buttons", buttons: await page.getByRole("button").allInnerTexts() });
    // WC-205: the repainted pages. Read only; nothing is changed.
    const base = page.url().split("?")[0];
    const visit = async (tool) => {
      await page.goto(base + "?tool=" + tool, { waitUntil: "domcontentloaded" });
      await page.waitForTimeout(3500);
    };
    await visit("who");
    const slideTabs = await page.getByRole("tab").allInnerTexts();
    check("WC205-R005-five-slides", ["Who I am", "Induction", "Goals", "Tune my performance", "What I never do"].every((t) => slideTabs.some((x) => x.includes(t))), { slideTabs });
    check("WC205-R003-naming-or-greeting", (await page.getByLabel("My name").count()) + (await page.getByRole("heading", { name: /^Hello/ }).count()) > 0);
    check("WC205-R005-no-second-next", (await page.getByRole("button", { name: /^Next:/ }).count()) === 0);
    check("WC205-R005-one-forward-arrow", (await page.getByRole("button", { name: /^Next step/ }).count()) === 1);
    await page.screenshot({ path: "/out/workbench-who.png" }).catch(() => {});
    await visit("business");
    const businessTabs = await page.getByRole("tab").allInnerTexts();
    check("WC205-R007-wizard-tabs", ["Basics", "Market", "Money", "Online", "Connect accounts", "Review"].every((t) => businessTabs.some((x) => x.includes(t))), { businessTabs });
    await page.getByRole("tab", { name: /Connect accounts/ }).click({ timeout: 8000 }).catch(() => {});
    check("WC205-R008-journey-steps", (await page.getByText("Authorise").count()) > 0 && (await page.getByText("Verify").count()) > 0);
    await page.screenshot({ path: "/out/workbench-business-accounts.png" }).catch(() => {});
    await visit("tune");
    check("WC205-R010-no-sample-play", (await page.getByRole("button", { name: /sample month|play the month/i }).count()) === 0);
    check("WC205-R010-eight-checkpoints", (await page.getByRole("button", { name: /^Checkpoint \d/ }).count()) === 8);
    await page.screenshot({ path: "/out/workbench-tune.png" }).catch(() => {});
    for (const tool of ["who", "business", "goals", "tune"]) {
      await visit(tool);
      check("WC205-R013-no-sideways-scroll-" + tool, await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1));
    }
  }
  await page.context().close();
}

const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portal.json", JSON.stringify({ ok: failed.length === 0, checks, log, consoleErrors }, null, 1));
console.log("PORTAL", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
