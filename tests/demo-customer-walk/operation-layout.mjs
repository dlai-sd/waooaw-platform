// Throwaway-customer walk (WC-195 R001, R018): the workbench fits the screen and nothing overlaps.
// Run: JOURNEY=oplayout WALK_USER=A REL=<relationshipId> scripts/run_demo_customer_walk.sh <run file> <out dir>
// Fails (exit 1) when, at 1366x660, 1366x768 or 1920x1080, the page scrolls as a whole, the workbench is narrower than 320 px,
// or two text elements overlap. On a phone (360 px) the workbench must still be at least 300 px wide.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const MINIMUM_WORKBENCH_PX = 320;
const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;
const browser = await chromium.launch();
const results = [];
let failed = false;

for (const [width, height] of [[1366, 660], [1366, 768], [1920, 1080], [360, 740]]) {
  const page = await (await browser.newContext({ viewport: { width, height } })).newPage();
  await signIn(page, user);
  await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
  await page.waitForSelector("main.wb", { timeout: 30000 }).catch(() => {});
  await page.waitForTimeout(1500);
  const measured = await page.evaluate(() => {
    const wb = document.querySelector("main.wb");
    const items = [...document.querySelectorAll("main.wb *")].filter((e) => e.children.length === 0 && e.textContent.trim().length > 2 && e.offsetParent !== null);
    const overlaps = [];
    for (let i = 0; i < items.length && overlaps.length < 5; i++)
      for (let j = i + 1; j < items.length && overlaps.length < 5; j++) {
        if (items[i].contains(items[j]) || items[j].contains(items[i])) continue;
        const a = items[i].getBoundingClientRect();
        const b = items[j].getBoundingClientRect();
        if (Math.min(a.right, b.right) - Math.max(a.left, b.left) > 4 && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 4)
          overlaps.push([items[i].textContent.trim().slice(0, 28), items[j].textContent.trim().slice(0, 28)]);
      }
    return {
      workbench: wb ? Math.round(wb.getBoundingClientRect().width) : null,
      pageScrolls: document.documentElement.scrollHeight > window.innerHeight + 1,
      overlaps,
    };
  });
  const desktop = width >= 900;
  const minimum = desktop ? MINIMUM_WORKBENCH_PX : 300;
  const ok = measured.workbench !== null && measured.workbench >= minimum && measured.overlaps.length === 0 && (!desktop || !measured.pageScrolls);
  failed = failed || !ok;
  results.push({ width, height, ...measured, ok });
  await page.screenshot({ path: `/out/oplayout-${width}x${height}.png` }).catch(() => {});
  await page.close();
}
writeFileSync("/out/oplayout.json", JSON.stringify(results, null, 1));
console.log("OPLAYOUT", results.map((r) => `${r.width}x${r.height}:${r.workbench}px${r.pageScrolls ? " scrolls" : ""}${r.ok ? " ok" : " FAIL"}`).join(" "));
await browser.close();
process.exit(failed ? 1 : 0);
