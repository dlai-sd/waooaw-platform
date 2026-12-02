// Shared sign-in for the Demo customer walk scripts: the customer choice and the NextAuth + Keycloak form sign-in.
// One fetch of the csrf token; the start is retried once when it answers 503 or returns a URL without a state parameter.
import { createHmac } from "node:crypto";

export const ORIGIN = "https://cp.demo.waooaw.com";

// `||` and not `??`: scripts/run_demo_customer_walk.sh always passes WALK_USER, empty when the caller set none.
export function pickUser(run, fallback = "A") {
  const label = process.env.WALK_USER || fallback;
  const user = run.customers[label];
  if (!user) throw new Error(`no customer "${label}" in the run file (has: ${Object.keys(run.customers).join(", ")})`);
  return user;
}

// The customer a script was limited to, or empty for all of them.
export const walkUserLabel = () => process.env.WALK_USER || "";

function b32(text) {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const c of text.replace(/=+$/, "")) bits += alphabet.indexOf(c).toString(2).padStart(5, "0");
  const out = [];
  for (let i = 0; i + 8 <= bits.length; i += 8) out.push(parseInt(bits.slice(i, i + 8), 2));
  return Buffer.from(out);
}

export function totp(secret, now = Date.now()) {
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(now / 30000)));
  const h = createHmac("sha1", b32(secret)).update(counter).digest();
  const o = h[h.length - 1] & 15;
  const code = (((h[o] & 127) << 24) | (h[o + 1] << 16) | (h[o + 2] << 8) | h[o + 3]) % 1000000;
  return String(code).padStart(6, "0");
}

export function hasState(url) {
  try {
    return new URL(url).searchParams.has("state");
  } catch {
    return false;
  }
}

export const needsRetry = (started) => started.status === 503 || started.status === 429 || !started.url || !hasState(started.url);

// Starts the plain Keycloak provider the way NextAuth's own form does. The page must already be on the product origin.
export async function startSignIn(page, { callbackUrl = "/home", retryDelaysMs = [1500, 5000, 15000] } = {}) {
  // WC-190: a start answers a csrf-rejected URL (no state) when the page's own csrf fetch races ours and the cookie ends up
  // holding the other token, so every attempt, a retry included, reads a fresh token. The page first settles so its own
  // requests are done; a 429 (too many starts in a short time) is answered by waiting longer, not by hurrying.
  await page.waitForLoadState("networkidle", { timeout: 5000 }).catch(() => {});
  const start = async () => {
    const csrfToken = await page.evaluate(async () => (await (await fetch("/api/auth/csrf")).json()).csrfToken);
    return page.evaluate(
      async ({ csrfToken: token, callbackUrl: callback }) => {
        const r = await fetch("/api/auth/signin/keycloak", {
          method: "POST",
          headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({ csrfToken: token, callbackUrl: callback, waooawIntent: "LOGIN", json: "true" }),
        });
        const body = await r.json().catch(() => null);
        return { status: r.status, code: body?.code ?? null, url: typeof body?.url === "string" ? body.url : null };
      },
      { csrfToken, callbackUrl },
    );
  };
  let started = await start();
  let attempts = 1;
  for (const delay of retryDelaysMs) {
    if (!needsRetry(started)) break;
    await page.waitForTimeout(delay);
    started = await start();
    attempts += 1;
  }
  return { ...started, attempts, ok: Boolean(started.url) && hasState(started.url) };
}

// Fills the Keycloak form (and the one-time code when asked) and waits until the browser is back in the product.
export async function completeSignIn(page, user, { origin = ORIGIN, landed } = {}) {
  await page.locator("#username").fill(user.username);
  await page.locator("#password").fill(user.password);
  await page.locator("#kc-login").click();
  if (user.otpSecret && (await page.locator("#otp").waitFor({ state: "visible", timeout: 8000 }).then(() => true).catch(() => false))) {
    await page.locator("#otp").fill(totp(user.otpSecret));
    await page.locator("#kc-login").click();
  }
  const back = landed ?? ((u) => u.origin === origin && !u.pathname.startsWith("/login") && !u.pathname.startsWith("/api/auth"));
  await page.waitForURL(back, { timeout: 60000 }).catch(() => {});
}

// Goes to /login, starts the sign-in, fills the form. Throws when the start does not give a usable URL.
export async function signIn(page, user, { origin = ORIGIN, callbackUrl = "/home", landed } = {}) {
  await page.goto(origin + "/login", { waitUntil: "domcontentloaded" });
  const started = await startSignIn(page, { callbackUrl });
  if (!started.ok) throw new Error(`sign-in start failed: status ${started.status} code ${started.code} after ${started.attempts} attempts`);
  await page.goto(started.url);
  await completeSignIn(page, user, { origin, landed });
  return started;
}
