// WC-227: sign in as a throwaway Demo customer and store the web session cookie header (mode 600) so an API driver can use the customer's own session.
// Run: JOURNEY=sessiontoken WALK_USER=A TOKEN_OUT=/out/cookie.txt scripts/run_demo_customer_walk.sh <run file> <out dir>
// Prints only whether the session is authenticated and the cookie names; never a cookie value.
import { chromium } from "@playwright/test";
import { readFileSync, writeFileSync, chmodSync } from "node:fs";
import { ORIGIN, pickUser, signIn } from "./signin.mjs";

const run = JSON.parse(readFileSync("/users/run.json", "utf8"));
const user = pickUser(run);
const browser = await chromium.launch();
const context = await browser.newContext();
const page = await context.newPage();
await signIn(page, user);
const session = await page.evaluate(async () => (await fetch("/api/auth/session")).json().catch(() => null));
const cookies = (await context.cookies(ORIGIN)).filter((cookie) => /next-auth|authjs|session/i.test(cookie.name));
console.log("SESSION", JSON.stringify({ authenticated: Boolean(session?.authenticated), cookieNames: cookies.map((cookie) => cookie.name), expires: session?.expires ?? null }));
if (process.env.TOKEN_OUT && cookies.length > 0) {
  writeFileSync(process.env.TOKEN_OUT, cookies.map((cookie) => `${cookie.name}=${cookie.value}`).join("; "));
  chmodSync(process.env.TOKEN_OUT, 0o600);
}
await browser.close();
