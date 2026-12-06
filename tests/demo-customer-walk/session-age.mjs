// Throwaway-customer walk: how long does a signed-in browser session keep working? (WC-195 J6 saw a 401 after about 17 minutes.)
// Run: JOURNEY=sessionage WALK_USER=A REL=<relationshipId> MINUTES=25 scripts/run_demo_customer_walk.sh <run file> <out dir>
// Signs in once, then every INTERVAL_SECONDS (default 180) calls the operation frame and the session route and records the status and the session expiry.
// Read-only. Exit 1 when the frame answers 401 while the page was not reloaded.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const REL = process.env.REL;
const minutes = Number(process.env.MINUTES || 25);
const browser = await chromium.launch();
const page = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
await signIn(page, user);
await page.goto(`${ORIGIN}/relationships/${REL}`, { waitUntil: "domcontentloaded" });
const started = Date.now();
const samples = [];
let unauthorised = false;
while ((Date.now() - started) / 60000 <= minutes) {
  const reading = await page.evaluate(async (rel) => {
    const frame = await fetch(`/api/relationships/${rel}/operation/frame`, { cache: "no-store" });
    const session = await (await fetch("/api/auth/session", { cache: "no-store" })).json().catch(() => null);
    return { frame: frame.status, sessionExpires: session?.expires ?? null, hasUser: Boolean(session?.user), authenticated: session?.authenticated ?? null };
  }, REL);
  const age = Math.round((Date.now() - started) / 60000);
  samples.push({ minute: age, ...reading });
  unauthorised = unauthorised || reading.frame === 401;
  await page.waitForTimeout(Number(process.env.INTERVAL_SECONDS || 180) * 1000);
}
writeFileSync("/out/sessionage.json", JSON.stringify({ samples }, null, 1));
console.log("SESSIONAGE", samples.map((s) => `${s.minute}m:${s.frame}`).join(" "));
await browser.close();
process.exit(unauthorised ? 1 : 0);
