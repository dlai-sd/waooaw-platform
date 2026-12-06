// Throwaway-customer walk (WC-197 R002, R003, R013, R019; WC-195 R018): the workbench on a phone. Read-only.
// Run: JOURNEY=portalmobile WALK_USER=A REL=<relationship id> scripts/run_demo_customer_walk.sh <run file> <out dir>
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const checks = [];
const log = [];
const check = (name, ok, detail = {}) => checks.push({ check: name, ok: Boolean(ok), ...detail });
const browser = await chromium.launch();
for (const [width, height] of [[360, 740], [390, 844], [768, 1024]]) {
  const page = await (await browser.newContext({ viewport: { width, height }, isMobile: width < 700, hasTouch: width < 700 })).newPage();
  await signIn(page, user);
  await page.goto(`${ORIGIN}/relationships/${process.env.REL}?tool=business`, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(5000);
  const key = `${width}x${height}`;
  const boxes = await page.evaluate(() => {
    const r = (s) => {
      const e = document.querySelector(s);
      if (!e) return null;
      const b = e.getBoundingClientRect();
      return { x: Math.round(b.x), y: Math.round(b.y), w: Math.round(b.width), h: Math.round(b.height), display: getComputedStyle(e).display };
    };
    const chain = [];
    for (let e = document.querySelector("main.wb"); e && e !== document.body; e = e.parentElement) {
      const b = e.getBoundingClientRect();
      const cs = getComputedStyle(e);
      chain.push(`${e.tagName.toLowerCase()}.${String(e.className).split(" ")[0]} x${Math.round(b.x)} w${Math.round(b.width)} ${cs.display} cols=${cs.gridTemplateColumns.slice(0, 50)}`);
    }
    const shell = document.querySelector(".app-shell");
    const rules = [];
    for (const sheet of document.styleSheets) {
      let list = [];
      try { list = [...sheet.cssRules]; } catch { continue; }
      const walk = (rs, media) => rs.forEach((rule) => {
        if (rule.cssRules && rule.media) walk([...rule.cssRules], rule.media.mediaText);
        else if (rule.style?.gridTemplateColumns && rule.selectorText && shell?.matches(rule.selectorText.split(",").find((s) => { try { return shell.matches(s.trim()); } catch { return false; } }) ?? ":not(*)"))
          rules.push(`${media ? `@${media} ` : ""}${rule.selectorText.slice(0, 80)} => ${rule.style.gridTemplateColumns}`);
      });
      walk(list, "");
    }
    chain.push(...rules, `shell classes: ${shell?.className}`, `shell inline: ${shell?.getAttribute("style")}`);
    return {
      chain,
      wb: r("main.wb"), plan: r(".wb-plan"), editor: r(".wb-editor, .wb-page"), dock: r("aside"), tools: r(".work-tools"),
      tabs: [...document.querySelectorAll("[role=tab]")].map((t) => { const b = t.getBoundingClientRect(); return [t.textContent.trim().slice(0, 14), Math.round(b.x), Math.round(b.width)]; }),
      sw: document.documentElement.scrollWidth, iw: window.innerWidth,
    };
  });
  check(`workbench-has-width-${key}`, boxes.wb && boxes.wb.w >= Math.min(300, width - 40), boxes);
  check(`tools-have-room-${key}`, boxes.tools && boxes.tools.w >= Math.min(280, width - 20), { tools: boxes.tools });
  check(`no-horizontal-overflow-${key}`, boxes.sw <= boxes.iw + 1, { sw: boxes.sw, iw: boxes.iw });
  check(`dock-does-not-cover-workbench-${key}`, !boxes.dock || boxes.dock.w < width * 0.5 || boxes.dock.x >= width - 4 || boxes.dock.h < 100, { dock: boxes.dock });
  log.push({ step: key, boxes });
  await page.screenshot({ path: `/out/mobile-${key}.png` });
  await page.context().close();
}
const failed = checks.filter((c) => !c.ok);
writeFileSync("/out/portalmobile.json", JSON.stringify({ ok: failed.length === 0, checks, log }, null, 1));
console.log("PORTALMOBILE", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
