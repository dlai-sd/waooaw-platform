// Returning-customer check on Demo (WC-190): persistent customers who registered earlier sign in again, after a deployment,
// a restart or a nightly Stop, and the platform must still know them. A new throwaway customer cannot show this: it has
// no history to lose. Run: JOURNEY=revisit scripts/run_demo_customer_walk.sh <persistent run file> <out dir>
// (WALK_USER=B limits it to one customer). Each customer is judged by what its state says it should still have:
//   registered: recognised (not shown as a visitor); trial: a Trial agent on My Agents;
//   hire: an ACTIVE Hire in Billing; paused: a Hire Billing reports as Paused.
// Exit 1 when any customer is not recognised or has lost what it had.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, signIn, walkUserLabel } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
if (run.persistent !== true) throw new Error("revisit needs a persistent run file (create --persistent)");
const only = walkUserLabel();
const labels = Object.keys(run.customers).filter((label) => !only || label === only);
const results = [];

const browser = await chromium.launch();
for (const label of labels) {
  const state = run.states?.[label] ?? "registered";
  const checks = [];
  const note = (name, ok, detail = "") => checks.push({ name, ok, detail });
  const page = await (await browser.newContext({ viewport: { width: 1366, height: 900 } })).newPage();
  try {
    await signIn(page, run.customers[label]);
    note("signed-in", new URL(page.url()).origin === ORIGIN && !page.url().includes("/login"));
    const read = (path) => page.evaluate(async (p) => { const r = await fetch(p); return { status: r.status, text: (await r.text()).slice(0, 4000) }; }, path);

    // A visitor is refused here with 403 "A customer account is required"; a recognised customer is answered.
    const connections = await read("/api/provider-connections");
    note("recognised-by-the-platform", connections.status === 200, `GET /api/provider-connections -> ${connections.status}`);
    await page.goto(ORIGIN + "/marketplace", { waitUntil: "domcontentloaded" });
    await page.waitForTimeout(2500);
    const marketplace = await page.evaluate(() => document.body.innerText);
    note("not-shown-as-a-visitor", !/create your account to continue/i.test(marketplace));

    if (state === "trial") {
      await page.goto(ORIGIN + "/professionals/mine", { waitUntil: "domcontentloaded" });
      await page.waitForTimeout(2500);
      note("trial-agent-still-there", /trial mode/i.test(await page.evaluate(() => document.body.innerText)));
    }
    if (state === "hire" || state === "paused") {
      const overview = await read("/api/billing/overview");
      let hires = [];
      try { hires = JSON.parse(overview.text).hires ?? []; } catch { /* the note below reports it */ }
      note("hire-still-listed", overview.status === 200 && hires.length > 0, `billing overview -> ${overview.status}, ${hires.length} hire(s)`);
      if (state === "paused") {
        await page.goto(ORIGIN + "/billing", { waitUntil: "domcontentloaded" });
        await page.getByRole("heading", { name: /^billing$/i }).waitFor({ timeout: 20000 }).catch(() => {});
        note("hire-still-paused", /paused/i.test(await page.evaluate(() => document.body.innerText)));
      } else {
        note("hire-still-active", hires.some((hire) => hire.relationshipState === "ACTIVE"));
      }
    }
  } catch (error) {
    note("journey", false, String(error.message ?? error).slice(0, 200));
  }
  await page.screenshot({ path: `/out/revisit-${label}.png`, fullPage: true }).catch(() => {});
  await page.context().close();
  results.push({ label, username: run.customers[label].username, state, ok: checks.every((check) => check.ok), checks });
}
await browser.close();
const ok = results.length > 0 && results.every((result) => result.ok);
writeFileSync("/out/revisit.json", JSON.stringify({ ok, results }, null, 1));
for (const result of results)
  console.log("REVISIT", result.ok ? "ok" : "FAIL", result.label, result.state, JSON.stringify(result.checks.filter((check) => !check.ok).map((check) => check.name)));
process.exit(ok ? 0 : 1);
