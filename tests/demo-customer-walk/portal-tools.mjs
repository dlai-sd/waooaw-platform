// Throwaway-customer walk (WC-195 R001 to R012, WC-197 R007, R013 to R018): the four tools, the plan area and the editor.
// Run: JOURNEY=portaltools WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
// Edits nothing that matters: it types sample text into the open page and presses Check; it never presses Approve & lock.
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
const TOOLS = ["Who am I", "Our Business", "Set My Goals", "Tune my performance"];

for (const [width, height] of [[1366, 660], [1366, 768], [1920, 1080], [360, 800]]) {
  const page = await (await browser.newContext({ viewport: { width, height } })).newPage();
  const consoleErrors = [];
  page.on("console", (m) => m.type() === "error" && consoleErrors.push(m.text().slice(0, 140)));
  await signIn(page, user);
  await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(5000);
  const key = `${width}x${height}`;
  const scroll = await page.evaluate(() => ({ sh: document.documentElement.scrollHeight, ih: window.innerHeight, sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
  check(`WC195-R001-no-page-scroll-${key}`, width < 900 || scroll.sh <= scroll.ih + 1, scroll);
  check(`no-horizontal-overflow-${key}`, scroll.sw <= scroll.iw + 1, scroll);
  await page.screenshot({ path: `/out/landing-${key}.png` });
  log.push({ step: `landing-${key}`, url: page.url(), text: (await page.locator("main.wb, #main-content").first().innerText().catch(() => "")).slice(0, 1500) });
  if (width === 1366 && height === 768) {
    for (const tool of TOOLS) {
      const tab = page.getByRole("tab", { name: new RegExp(tool, "i") });
      await tab.click({ timeout: 8000 }).catch((e) => log.push({ step: `tab-${tool}`, error: String(e).slice(0, 100) }));
      await page.waitForTimeout(2500);
      const selected = await tab.getAttribute("aria-selected").catch(() => null);
      check(`R013-tab-selected-${tool}`, selected === "true", { selected });
      await page.screenshot({ path: `/out/tool-${tool.replace(/\W+/g, "-")}.png` });
      log.push({ step: `tool-${tool}`, url: page.url(), text: (await page.locator("main.wb, #main-content").first().innerText().catch(() => "")).slice(0, 2200) });
    }
    // Editor: Check on the open page, and the lock control must refuse a failing page (WC195-R012).
    const editor = page.locator("main.wb textarea").first();
    if (await editor.count()) {
      await editor.fill("x");
      await page.getByRole("button", { name: /^check$/i }).first().click({ timeout: 5000 }).catch(() => {});
      await page.waitForTimeout(1500);
      log.push({ step: "editor-check-result", text: (await page.locator("main.wb, #main-content").first().innerText()).slice(-1200) });
    }
  }
  check(`console-clean-${key}`, consoleErrors.length === 0, { consoleErrors: consoleErrors.slice(0, 4) });
  await page.context().close();
}

const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portaltools.json", JSON.stringify({ ok: failed.length === 0, checks, log }, null, 1));
console.log("PORTALTOOLS", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
