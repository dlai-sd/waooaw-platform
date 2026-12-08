// Throwaway-customer walk (WC-200 to WC-203): the signed-in look and layout system, as a customer sees it.
// Run: JOURNEY=portallook scripts/run_demo_customer_walk.sh <run file> <out dir>   (needs customers A and B in the run file)
//   REL=<relationship id>  also checks the shared edit surface on Our Business (needs a Hire or Trial)
// Covers: the first-visit welcome, My look and feel (skin, palette, density, motion, layout), the top-bar conversation
// toggles and the bottom dock, guide only / agent only, the written guide, step by step sections, the look following the
// person to a second device, an isolated second customer on a 360 wide phone, API refusals, horizontal overflow and axe.
// Never changes anything but the throwaway customers' own look. Exit 1 when a check fails; portallook.json holds the readings.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const userA = run.customers.A;
const userB = run.customers.B;
if (!userA || !userB) throw new Error("the run file needs customers A and B");
const CODE = run.registrationCode || "123456";
const checks = [];
const log = [];
const findings = [];
const check = (name, ok, detail = {}) => checks.push({ check: name, ok: Boolean(ok), ...detail });
const note = (step, detail) => log.push({ step, ...detail });
const browser = await chromium.launch();

// Every non-success answer and every page error the browser saw, per customer, so a defect is never silent.
function watch(page, who) {
  page.on("response", (r) => {
    const status = r.status();
    const url = new URL(r.url());
    if (status >= 400 && url.origin === ORIGIN && !url.pathname.startsWith("/_next/")) findings.push({ who, status, path: url.pathname });
  });
  page.on("pageerror", (e) => findings.push({ who, pageerror: String(e).slice(0, 160) }));
}

async function step(name, fn) {
  try {
    await fn();
  } catch (error) {
    check(`${name}-ran`, false, { error: String(error).slice(0, 220) });
  }
}

// The product's own registration for a throwaway customer (profile, the customer's fictitious WhatsApp number with the
// platform's fixed test code, confirm), so the signed-in portal (conversation, settings, Trial and Hire) is offered. The
// platform answers a synthetic customer with the test code and sends nothing.
async function register(page, user) {
  await page.goto(ORIGIN + "/register?returnTo=%2Fmarketplace", { waitUntil: "domcontentloaded" });
  const name = page.locator('input[autocomplete="name"]');
  const phone = page.locator('input[type="tel"]');
  const finish = page.getByRole("button", { name: /^register$/i });
  const first = await Promise.race([
    name.waitFor({ state: "visible", timeout: 20000 }).then(() => "profile"),
    phone.waitFor({ state: "visible", timeout: 20000 }).then(() => "phone"),
    finish.waitFor({ state: "visible", timeout: 20000 }).then(() => "finish"),
    page.waitForURL((u) => !u.pathname.startsWith("/register"), { timeout: 20000 }).then(() => "done"),
  ]).catch(() => "done");
  note("register-first-screen", { first });
  if (first === "done") return;
  if (first === "profile") {
    await name.fill("Synthetic Customer");
    await page.locator('input[autocomplete="organization"]').fill("Synthetic Test Clinic");
    await page.locator("form input").last().fill("Dental clinic");
    await page.getByRole("button", { name: /save and continue/i }).click();
    await phone.waitFor({ state: "visible", timeout: 30000 });
  }
  if (await phone.isVisible()) {
    await phone.fill(user.mobile);
    await page.getByRole("button", { name: /send whatsapp verification code/i }).click();
    const code = page.locator('input[name="code"]');
    await code.waitFor({ state: "visible", timeout: 30000 });
    await code.fill(CODE);
    await page.getByRole("button", { name: /verify code/i }).click();
    await finish.waitFor({ state: "visible", timeout: 30000 });
  }
  await finish.click();
  await page.waitForURL((u) => !u.pathname.startsWith("/register"), { timeout: 60000, waitUntil: "commit" });
  await page.waitForTimeout(3000);
}

// Makes a rerun start the way a new person does: nothing saved on the account and no look cookies in the browser.
async function freshStart(page, context) {
  await appearancePut(page, "");
  await context.clearCookies({ name: /^waooaw-(skin|palette|density|motion|dock|edit|voice|sections)$/ });
  await page.reload({ waitUntil: "domcontentloaded" });
  await page.waitForTimeout(4000);
}
const rgb = (text) => (text.match(/rgba?\(([^)]+)\)/)?.[1] ?? "").split(",").slice(0, 3).map((x) => Number.parseFloat(x));
const lum = ([r, g, b]) => [r, g, b].map((v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4; }).reduce((t, c, i) => t + c * [0.2126, 0.7152, 0.0722][i], 0);

const shell = (page) => page.locator(".app-shell[data-skin]").first();
const attr = async (page, name) => (await shell(page).getAttribute(name).catch(() => null)) ?? null;
const cookie = async (context, name) => (await context.cookies()).find((c) => c.name === name)?.value ?? null;
const appearanceGet = (page) =>
  page.evaluate(async () => {
    const r = await fetch("/api/identity/appearance", { cache: "no-store" });
    return { status: r.status, body: await r.json().catch(() => null) };
  });
const appearancePut = (page, appearance) =>
  page.evaluate(async (value) => {
    const r = await fetch("/api/identity/appearance", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ appearance: value }) });
    return { status: r.status, body: await r.json().catch(() => null) };
  }, appearance);
const overflowX = (page) => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
const go = async (page, path) => {
  await page.goto(ORIGIN + path, { waitUntil: "domcontentloaded" });
  await shell(page).waitFor({ timeout: 20000 }).catch(() => {});
  await page.waitForTimeout(2500);
};

async function openLook(page) {
  if (await page.locator("dialog.look-menu-panel").count()) return;
  const button = page.locator("button.look-menu-button").first();
  if (!(await button.isVisible().catch(() => false))) await page.getByRole("button", { name: /expand navigation/i }).first().click({ timeout: 5000 }).catch(() => {});
  await button.click({ timeout: 8000 });
  await page.locator("dialog.look-menu-panel").waitFor({ timeout: 5000 });
}
async function pick(page, name) {
  await openLook(page);
  await page.locator("dialog.look-menu-panel").getByRole("button", { name, exact: true }).first().click({ timeout: 6000 });
  await page.waitForTimeout(400);
}
async function closeLook(page) {
  await page.keyboard.press("Escape");
  await page.waitForTimeout(300);
}

// ---------------------------------------------------------------- Customer A, desktop, first sign-in
const ctxA = await browser.newContext({ viewport: { width: 1366, height: 768 } });
const a = await ctxA.newPage();
watch(a, "A-desktop");
await signIn(a, userA);
await a.waitForTimeout(6000);
await freshStart(a, ctxA);
await a.screenshot({ path: "/out/a-landing.png" });
note("landing", { url: a.url(), shell: await shell(a).count() });
check("portal-shell-shown-after-sign-in", (await shell(a).count()) > 0, { url: a.url() });

let accountStore = null;
await step("account-endpoint", async () => {
  const first = await appearanceGet(a);
  accountStore = first.status === 200;
  note("appearance-endpoint", { status: first.status, body: first.body });
  check("account-store-answers", first.status === 200, { status: first.status, hint: "5xx or 404 here usually means the database update has not been applied" });
});

await step("welcome", async () => {
  const dialog = a.locator("dialog.edit-surface").first();
  const shown = await dialog.waitFor({ timeout: 8000 }).then(() => true).catch(() => false);
  check("welcome-offered-once-to-a-new-person", shown);
  if (!shown) return;
  await a.screenshot({ path: "/out/a-welcome-1.png" });
  check("welcome-step-1-of-3", /Step 1 of 3/.test(await dialog.innerText()));
  check("welcome-can-be-skipped", (await dialog.getByRole("button", { name: /skip for now/i }).count()) >= 1);
  check("welcome-does-not-hide-the-top-bar", await a.locator("header.app-topbar").isVisible());
  await dialog.getByRole("button", { name: "Classic" }).click();
  const bg = (loc) => loc.evaluate((e) => getComputedStyle(e).backgroundColor + "|" + getComputedStyle(e).borderColor);
  check("welcome-selected-skin-looks-selected", (await bg(dialog.getByRole("button", { name: "Classic" }))) !== (await bg(dialog.getByRole("button", { name: "Sunrise" }))), { classic: await bg(dialog.getByRole("button", { name: "Classic" })), sunrise: await bg(dialog.getByRole("button", { name: "Sunrise" })) });
  check("welcome-applies-the-skin-at-once", (await attr(a, "data-skin")) === "classic");
  await dialog.getByRole("button", { name: /^next$/i }).click();
  await dialog.locator(".skin-swatch").nth(3).click();
  await dialog.getByRole("button", { name: /^next$/i }).click();
  await dialog.getByRole("button", { name: "Bottom", exact: true }).click();
  await dialog.getByRole("button", { name: "Pop-up", exact: true }).click();
  check("welcome-applies-the-layout-at-once", (await attr(a, "data-dock")) === "bottom" && (await attr(a, "data-edit")) === "modal");
  await a.screenshot({ path: "/out/a-welcome-3.png" });
  const scrim = await dialog.evaluate((e) => getComputedStyle(e).boxShadow);
  const scrimColour = rgb(scrim);
  check("pop-up-backdrop-is-dark-on-a-dark-theme", scrimColour.length === 3 && lum(scrimColour) < 0.3, { boxShadow: scrim.slice(0, 120) });
  await dialog.getByRole("button", { name: /^done$/i }).click();
  await a.waitForTimeout(2200);
  check("welcome-closes", (await a.locator("dialog.edit-surface").count()) === 0);
  const saved = await appearanceGet(a);
  note("saved-after-welcome", saved);
  const text = saved.body?.appearance ?? "";
  check("welcome-choices-saved-on-the-account", /skin=classic/.test(text) && /dock=bottom/.test(text) && /edit=modal/.test(text) && /welcomed=1/.test(text), { saved: text });
  await a.reload({ waitUntil: "domcontentloaded" });
  await a.waitForTimeout(4000);
  check("welcome-not-shown-again", (await a.locator("dialog.edit-surface").count()) === 0);
});

await step("register-a", async () => {
  await register(a, userA);
  await go(a, "/marketplace");
  check("customer-a-sees-the-registered-portal", (await a.locator(".layout-tools").count()) > 0, { url: a.url() });
});

await step("look-and-feel", async () => {
  await go(a, "/marketplace");
  await openLook(a);
  const panel = a.locator("dialog.look-menu-panel");
  const text = await panel.innerText();
  for (const label of ["Conversation dock", "Editing a record", "Who you hear from", "Long pages", "Density", "Skin"]) {
    check(`look-panel-has-${label.toLowerCase().replace(/\s+/g, "-")}`, new RegExp(label, "i").test(text));
  }
  await a.screenshot({ path: "/out/a-look-panel.png" });
  const swatch = await panel.locator(".skin-swatch").first().evaluate((e) => ({ bg: getComputedStyle(e).backgroundColor, v: getComputedStyle(e).getPropertyValue("--swatch"), w: e.getBoundingClientRect().width }));
  const panelBg = await panel.evaluate((e) => getComputedStyle(e).backgroundColor);
  check("accent-swatches-show-their-colour", swatch.bg !== "rgba(0, 0, 0, 0)" && swatch.bg !== panelBg, { swatch, panelBg });
  const head = await panel.locator("h2").first().boundingBox();
  const bar = await a.locator("header.app-topbar").boundingBox();
  check("look-panel-heading-is-not-under-the-top-bar", head && bar && head.y >= bar.y + bar.height, { head, bar });
  check("look-panel-copy-says-it-is-saved-on-the-account", !/on this device|this browser/i.test(text), { help: (text.match(/[^.]*remembered[^.]*\./i) ?? [""])[0] });
  await pick(a, "Sunrise");
  check("skin-changes-live", (await attr(a, "data-skin")) === "sunrise");
  check("skin-cookie-written", (await cookie(ctxA, "waooaw-skin")) === "sunrise");
  await pick(a, "Compact");
  check("density-compact-live", (await attr(a, "data-density")) === "compact");
  await pick(a, "Reduce motion");
  check("reduce-motion-live", (await attr(a, "data-motion-choice")) === "reduce");
  await pick(a, "Normal");
  await pick(a, "Right");
  await pick(a, "Side panel");
  check("layout-reset-to-right-and-panel", (await attr(a, "data-dock")) === "right" && (await attr(a, "data-edit")) === "panel");
  await closeLook(a);
  await a.waitForTimeout(1800);
  check("look-panel-closes-on-escape", (await a.locator("dialog.look-menu-panel").count()) === 0);
});

await step("toggles-and-dock", async () => {
  await go(a, "/marketplace");
  const tools = a.locator(".layout-tools button");
  check("topbar-has-two-layout-toggles", (await tools.count()) === 2, { count: await tools.count() });
  const topbar = await a.locator("header.app-topbar").boundingBox();
  const stop = a.locator(".stop-control").first();
  const stopBefore = (await stop.count()) ? await stop.boundingBox() : null;
  await a.getByRole("button", { name: "Conversation", exact: true }).first().click();
  await a.waitForTimeout(800);
  const dock = a.locator("#persistent-conversation");
  check("conversation-toggle-opens-the-dock", (await dock.getAttribute("data-open")) === "true");
  const right = await dock.boundingBox();
  check("dock-right-sits-at-the-end", right && right.x > 600, { box: right });
  await a.screenshot({ path: "/out/a-dock-right.png" });
  await a.getByRole("button", { name: /Conversation dock: Right/ }).click();
  await a.waitForTimeout(800);
  check("move-button-switches-to-bottom", (await attr(a, "data-dock")) === "bottom");
  const bottom = await dock.boundingBox();
  const vh = a.viewportSize().height;
  check("dock-bottom-is-anchored-to-the-bottom", bottom && Math.abs(bottom.y + bottom.height - vh) <= 2 && bottom.width > 900, { box: bottom, vh });
  check("dock-bottom-stays-under-the-top-bar", bottom && topbar && bottom.y >= topbar.y + topbar.height, { dock: bottom, topbar });
  await a.evaluate(() => window.scrollTo(0, document.documentElement.scrollHeight));
  await a.waitForTimeout(500);
  const main = await a.locator("main.main-content").boundingBox();
  check("page-keeps-room-above-the-bottom-dock", main && bottom && main.y + main.height <= bottom.y + 2, { mainBottom: main && Math.round(main.y + main.height), dockTop: Math.round(bottom.y) });
  await a.evaluate(() => window.scrollTo(0, 0));
  if (stopBefore) {
    const stopAfter = await stop.boundingBox();
    check("emergency-stop-not-moved-or-covered", stopAfter && stopAfter.x === stopBefore.x && stopAfter.y === stopBefore.y);
  } else note("emergency-stop", { present: false, why: "no Hire on this customer" });
  check("no-sideways-scroll-with-bottom-dock", (await overflowX(a)) <= 1, { overflow: await overflowX(a) });
  await a.screenshot({ path: "/out/a-dock-bottom.png" });
  // Who you hear from
  await pick(a, "Guide only");
  await closeLook(a);
  check("guide-only-hides-the-conversation", !(await dock.isVisible()) && (await a.locator(".layout-tools").count()) === 0 && !(await a.locator(".conversation-launcher").isVisible().catch(() => false)));
  check("guide-only-keeps-the-guide", (await a.locator("aside.guide-strip, button.guide-restore").count()) >= 1);
  await pick(a, "Agent only");
  await closeLook(a);
  check("agent-only-hides-the-guide", (await a.locator("aside.guide-strip").count()) === 0 && (await a.locator("button.guide-restore").count()) === 0);
  await pick(a, "Agent and guide");
  await pick(a, "Right");
  await closeLook(a);
  check("voice-and-dock-back-to-defaults", (await attr(a, "data-voice")) === "both" && (await attr(a, "data-dock")) === "right");
  await a.waitForTimeout(1800);
  // A change followed at once by a full page load must not be lost.
  await pick(a, "Bottom");
  await closeLook(a);
  await a.reload({ waitUntil: "domcontentloaded" });
  await a.waitForTimeout(4500);
  check("quick-reload-keeps-the-latest-choice", (await attr(a, "data-dock")) === "bottom", { dock: await attr(a, "data-dock"), cookie: await cookie(ctxA, "waooaw-dock") });
  await pick(a, "Right");
  await closeLook(a);
  await a.waitForTimeout(1800);
});

await step("guide-cards", async () => {
  for (const path of ["/professionals/mine", "/marketplace", "/alerts", "/settings", "/profile", "/billing"]) {
    await go(a, path);
    const strip = a.locator("aside.guide-strip").first();
    const shown = await strip.isVisible().catch(() => false);
    const text = shown ? (await strip.innerText()).replace(/\s+/g, " ") : "";
    check(`guide-card-on-${path}`, shown && text.length > 30, { text: text.slice(0, 140), url: a.url() });
    if (path === "/settings") check("settings-guide-copy-matches-account-saving", !/this browser/i.test(text), { text: text.slice(0, 160) });
  }
  await go(a, "/marketplace");
  await a.getByRole("button", { name: "Got it" }).click();
  await a.reload({ waitUntil: "domcontentloaded" });
  await a.waitForTimeout(3000);
  check("guide-hidden-stays-hidden-after-reload", (await a.locator("aside.guide-strip").count()) === 0 && (await a.locator("button.guide-restore").count()) === 1);
  await a.locator("button.guide-restore").click();
  check("guide-can-be-brought-back", (await a.locator("aside.guide-strip").count()) === 1);
});

await step("settings-sections", async () => {
  await go(a, "/settings");
  const tabs = await a.getByRole("tab").allInnerTexts();
  note("settings-tabs", { tabs });
  check("settings-is-split-into-sections", tabs.length >= 4, { tabs });
  const intro = (await a.locator("header.portal-heading").innerText().catch(() => "")).replace(/\s+/g, " ");
  check("settings-intro-points-to-the-right-place", !/Language and theme controls are available in the application header/i.test(intro), { intro: intro.slice(0, 200) });
  check("settings-no-sideways-scroll-tabs", (await overflowX(a)) <= 1);
  await a.screenshot({ path: "/out/a-settings-tabs.png" });
  await pick(a, "Step by step");
  await closeLook(a);
  check("settings-step-by-step-shows-position", /Step 1 of \d/.test(await a.locator(".section-steps-bar").innerText().catch(() => "")));
  check("settings-step-by-step-has-no-tabs", (await a.getByRole("tab").count()) === 0);
  await a.getByRole("button", { name: /^next$/i }).first().click();
  check("settings-next-moves-on", /Step 2 of \d/.test(await a.locator(".section-steps-bar").innerText().catch(() => "")));
  await a.screenshot({ path: "/out/a-settings-steps.png" });
  await pick(a, "Tabs");
  await closeLook(a);
  check("settings-back-to-tabs", (await a.getByRole("tab").count()) >= 4);
});

if (process.env.REL) {
  await step("edit-surface", async () => {
    const url = `${ORIGIN}/relationships/${process.env.REL}?tool=business`;
    await a.goto(url, { waitUntil: "domcontentloaded" });
    await a.locator("main.wb").first().waitFor({ timeout: 30000 });
    await a.waitForTimeout(3000);
    const add = a.getByPlaceholder(/add primary location/i).first();
    if (await add.count()) {
      await add.fill("Kothrud, Pune");
      await a.locator("xpath=//input[contains(@placeholder,'primary location')]/ancestor::*[.//button[normalize-space()='Add']][1]").getByRole("button", { name: /^add$/i }).first().click();
      await a.waitForTimeout(2500);
    }
    for (const [label, style] of [["Side panel", "panel"], ["Pop-up", "modal"], ["Below the list", "inline"]]) {
      await pick(a, label);
      await closeLook(a);
      await a.locator('ul[aria-label="What I know"] li').filter({ hasText: "Primary location" }).getByRole("button", { name: "Change" }).click();
      const dialog = a.getByRole("dialog", { name: /Change Primary location/ });
      check(`edit-surface-${style}-opens`, (await dialog.getAttribute("data-edit")) === style);
      await a.screenshot({ path: `/out/a-edit-${style}.png` });
      await a.keyboard.press("Escape");
      await a.waitForTimeout(400);
      check(`edit-surface-${style}-closes-on-escape`, (await a.getByRole("dialog", { name: /Change Primary location/ }).count()) === 0);
    }
  });
} else note("edit-surface", { covered: false, why: "needs a Hire or Trial (REL); not run on the fast track" });

await step("account-api", async () => {
  const bad = [];
  for (const value of ["skin=neon", "skin=classic;x", "accent=%23zzzzzz", "x".repeat(600), "skin=classic&skin=pulse"]) bad.push((await appearancePut(a, value)).status);
  check("invalid-appearance-refused-400", bad.every((s) => s === 400), { statuses: bad });
  const nothing = await a.evaluate(async () => (await fetch("/api/identity/appearance", { method: "PUT", headers: { "Content-Type": "application/json" }, body: "{}" })).status);
  check("missing-value-refused-400", nothing === 400, { status: nothing });
  const crossOrigin = await a.evaluate(async (origin) => {
    try { return (await fetch(origin + "/api/identity/appearance", { method: "PUT", mode: "same-origin", headers: { "Content-Type": "application/json", Origin: "https://evil.test" }, body: JSON.stringify({ appearance: "skin=pulse" }) })).status; } catch { return 0; }
  }, ORIGIN);
  note("cross-origin-put", { status: crossOrigin });
  const ok = await appearancePut(a, "skin=sunrise&density=compact&dock=bottom&welcomed=1");
  check("valid-appearance-saved-200", ok.status === 200, { status: ok.status });
  const read = await appearanceGet(a);
  check("saved-appearance-read-back", read.body?.appearance === "skin=sunrise&density=compact&dock=bottom&welcomed=1", { read: read.body });
  const unauth = await fetch(ORIGIN + "/api/identity/appearance").then((r) => r.status).catch(() => 0);
  check("appearance-needs-a-session", unauth === 401 || unauth === 403, { status: unauth });
});

// ---------------------------------------------------------------- axe on the new surfaces (desktop)
await step("axe", async () => {
  let AxeBuilder;
  try {
    ({ default: AxeBuilder } = await import("@axe-core/playwright"));
  } catch {
    note("axe", { covered: false, why: "@axe-core/playwright is not in the runner image" });
    return;
  }
  await go(a, "/settings");
  await openLook(a);
  for (const [name, scope] of [["look-panel-open", null], ["settings", null]]) {
    if (name === "settings") await closeLook(a);
    const result = await new AxeBuilder({ page: a }).withTags(["wcag2a", "wcag2aa", "wcag21aa"]).analyze();
    const serious = result.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
    note(`axe-${name}`, { violations: result.violations.map((v) => ({ id: v.id, impact: v.impact, nodes: v.nodes.length })) });
    check(`axe-no-serious-violations-${name}`, serious.length === 0, { serious: serious.map((v) => `${v.id}(${v.nodes.length})`) });
  }
});

// ---------------------------------------------------------------- Customer A on a second device
await step("second-device", async () => {
  const ctx = await browser.newContext({ viewport: { width: 1366, height: 768 } });
  const d = await ctx.newPage();
  watch(d, "A-device-2");
  const t0 = Date.now();
  await signIn(d, userA);
  await shell(d).waitFor({ timeout: 30000 }).catch(() => {});
  let applied = false;
  for (let i = 0; i < 20 && !applied; i += 1) {
    applied = (await attr(d, "data-skin")) === "sunrise" && (await attr(d, "data-dock")) === "bottom";
    if (!applied) await d.waitForTimeout(500);
  }
  note("second-device", { appliedAfterMs: Date.now() - t0, skin: await attr(d, "data-skin"), dock: await attr(d, "data-dock"), density: await attr(d, "data-density") });
  check("look-follows-the-person-to-a-new-device", applied, { skin: await attr(d, "data-skin"), dock: await attr(d, "data-dock") });
  check("density-follows-the-person", (await attr(d, "data-density")) === "compact");
  check("new-device-cookie-written-from-account", (await cookie(ctx, "waooaw-skin")) === "sunrise");
  check("no-welcome-on-the-second-device", (await d.locator("dialog.edit-surface").count()) === 0);
  await d.screenshot({ path: "/out/a-device-2.png" });
  await ctx.close();
});

// ---------------------------------------------------------------- Customer B on a 360 wide phone
await step("phone-customer-b", async () => {
  const ctx = await browser.newContext({ viewport: { width: 360, height: 800 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  const b = await ctx.newPage();
  watch(b, "B-phone");
  await signIn(b, userB);
  await b.waitForTimeout(6000);
  await b.screenshot({ path: "/out/b-phone-landing.png" });
  await freshStart(b, ctx);
  const before = await appearanceGet(b);
  check("customer-b-starts-with-nothing-saved", before.status === 200 && !/sunrise/.test(before.body?.appearance ?? ""), { read: before.body });
  const dialog = b.locator("dialog.edit-surface").first();
  const shown = await dialog.waitFor({ timeout: 8000 }).then(() => true).catch(() => false);
  check("phone-welcome-offered", shown);
  if (shown) {
    const box = await dialog.boundingBox();
    check("phone-welcome-fits-the-screen", box && box.x >= -1 && box.x + box.width <= 361, { box });
    note("phone-welcome-small-targets", { count: await dialog.locator("button").evaluateAll((bs) => bs.filter((x) => x.offsetParent && x.getBoundingClientRect().height < 44).map((x) => (x.getAttribute("aria-label") || x.textContent || "").trim().slice(0, 20))) });
    await b.screenshot({ path: "/out/b-phone-welcome.png" });
    await dialog.getByRole("button", { name: /skip for now/i }).last().click();
    await b.waitForTimeout(2200);
    const saved = await appearanceGet(b);
    check("phone-skip-is-remembered-on-the-account", /welcomed=1/.test(saved.body?.appearance ?? ""), { saved: saved.body });
    await b.reload({ waitUntil: "domcontentloaded" });
    await b.waitForTimeout(3500);
    check("phone-welcome-not-shown-again", (await b.locator("dialog.edit-surface").count()) === 0);
  }
  await step("register-b", async () => {
    await register(b, userB);
  });
  const mine = await appearanceGet(b);
  check("customer-b-sees-only-their-own-look", !/classic|sunrise|compact/.test(mine.body?.appearance ?? ""), { read: mine.body });
  for (const path of ["/professionals/mine", "/marketplace", "/alerts", "/settings", "/profile", "/billing"]) {
    await go(b, path);
    const over = await overflowX(b);
    check(`phone-no-sideways-scroll-${path}`, over <= 1, { overflow: over });
  }
  await go(b, "/settings");
  await b.screenshot({ path: "/out/b-phone-settings.png" });
  const logo = await b.locator("header.app-topbar .brand-link img").first().boundingBox().catch(() => null);
  const opener = await b.locator("header.app-topbar .navigation-opener").first().boundingBox().catch(() => null);
  check("phone-menu-button-does-not-cover-the-logo", !logo || !opener || opener.x >= logo.x + logo.width - 1, { logo, opener });
  const topbarOut = await b.evaluate(() => [...document.querySelectorAll("header.app-topbar button, header.app-topbar a, header.app-topbar summary, header.app-topbar .stop-control, header.app-topbar [class*=model]")].filter((e) => e.offsetParent).map((e) => ({ n: (e.getAttribute("aria-label") || e.textContent || "").trim().slice(0, 24), right: Math.round(e.getBoundingClientRect().right) })).filter((x) => x.right > 361));
  check("phone-top-bar-fits-360", topbarOut.length === 0, { outside: topbarOut });
  const account = await b.locator("header.app-topbar summary[aria-label=Account], header.app-topbar [aria-label=Account]").first().boundingBox().catch(() => null);
  check("phone-account-control-is-on-screen", account && account.x + account.width <= 361, { account });
  await b.screenshot({ path: "/out/b-phone-topbar.png", clip: { x: 0, y: 0, width: 360, height: 130 } });
  const menu = b.getByRole("button", { name: /^menu$/i }).first();
  if (await menu.count()) {
    await menu.click();
    await b.waitForTimeout(800);
    await b.screenshot({ path: "/out/b-phone-menu.png" });
    const nav = await b.locator("aside.side-navigation").evaluate((e) => ({ expanded: e.getAttribute("data-expanded"), x: Math.round(e.getBoundingClientRect().x), w: Math.round(e.getBoundingClientRect().width), vis: getComputedStyle(e).visibility, tr: getComputedStyle(e).transform }));
    note("phone-menu-drawer", nav);
    check("phone-menu-drawer-is-on-screen-after-tapping-menu", nav.w > 0 && nav.x >= 0 && nav.x < 360 && nav.vis !== "hidden", nav);
    const look = b.locator("button.look-menu-button").first();
    check("phone-menu-reaches-my-look-and-feel", await look.isVisible().catch(() => false));
    if (await look.isVisible().catch(() => false)) {
      await look.click();
      await b.waitForTimeout(600);
      await b.screenshot({ path: "/out/b-phone-look.png" });
      const panel = await b.locator("dialog.look-menu-panel").boundingBox();
      check("phone-look-panel-fits", panel && panel.x >= -1 && panel.x + panel.width <= 361, { box: panel });
    }
  } else check("phone-has-a-menu-button", false);
  const small = await b.locator("header.app-topbar button, header.app-topbar a").evaluateAll((els) => els.filter((e) => e.offsetParent).map((e) => ({ n: (e.getAttribute("aria-label") || e.textContent || "").trim().slice(0, 20), h: Math.round(e.getBoundingClientRect().height), w: Math.round(e.getBoundingClientRect().width) })).filter((x) => x.h < 40 || x.w < 40));
  note("phone-small-targets", { small });
  await appearancePut(b, "").catch(() => {});
  await ctx.close();
});

// Restore the throwaway customer's look to the defaults so a rerun starts clean.
await appearancePut(a, "").catch(() => {});

const failed = checks.filter((c) => !c.ok);
const noise = findings.filter((f) => !(f.path === "/api/identity/appearance" && f.status === 400));
writeFileSync("/out/portallook.json", JSON.stringify({ ok: failed.length === 0, accountStore, checks, log, networkFindings: noise }, null, 1));
console.log("PORTALLOOK", failed.length ? `FAIL ${failed.map((c) => c.check).join(",")}` : "ok", "checks", checks.length, "network-findings", noise.length);
await browser.close();
process.exit(failed.length ? 1 : 0);
