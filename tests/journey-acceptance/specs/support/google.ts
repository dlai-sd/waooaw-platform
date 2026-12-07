// Implements: architecture/reference/acceptance/customer-journey-acceptance-architecture.md §7 W3 Provider (Google, YouTube test channel)
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation), AD-006 (sandbox only)
import type { BrowserContext, Locator, Page } from "@playwright/test";
import { assertTestChannel } from "../../lib/google.ts";
import { connectionFor, pick } from "../../lib/platform.ts";
import { BlockedByFlag } from "../../lib/step.ts";
import { environment } from "./context.ts";
import type { Run } from "./context.ts";
import { settle } from "./ui.ts";

export interface GoogleSandbox {
  apiKey: string;
  channelId: string;
  session: { cookies: { name: string; value: string; domain: string; path: string }[] };
}

/** The Founder's YouTube test channel, its saved Google session and the harness's own public API key, all from the acceptance vault. */
export function googleSandbox(): GoogleSandbox {
  const apiKey = environment("ACCEPTANCE_YOUTUBE_API_KEY");
  const channelId = environment("ACCEPTANCE_YOUTUBE_TEST_CHANNEL_ID");
  const session = environment("ACCEPTANCE_GOOGLE_TEST_SESSION");
  if (apiKey === undefined || channelId === undefined || session === undefined) {
    throw new BlockedByFlag("the YouTube test channel, its API key or its saved Google session is not readable from the environment's Key Vault (owner: Founder)");
  }
  return { apiKey, channelId, session: JSON.parse(session) as GoogleSandbox["session"] };
}

/** Only the public lookup needs this pair, so it can run without the saved Google session. */
export function youtubePublicReader(): { apiKey: string; channelId: string } {
  const apiKey = environment("ACCEPTANCE_YOUTUBE_API_KEY");
  const channelId = environment("ACCEPTANCE_YOUTUBE_TEST_CHANNEL_ID");
  if (apiKey === undefined || channelId === undefined) {
    throw new BlockedByFlag("the YouTube test channel or the harness's API key is not readable from the environment's Key Vault (owner: Founder)");
  }
  return { apiKey, channelId };
}

const SIGN_IN_PATH = /^\/(?:v3\/)?(?:signin\/(?:challenge|identifier|rejected|v2\/(?:challenge|identifier))|ServiceLogin)/u;

/** Google's own sign-in pages, judged by the exact host and the path, never by text anywhere in the address. */
function asksToSignIn(address: string): boolean {
  const url = new URL(address);
  return url.hostname === "accounts.google.com" && SIGN_IN_PATH.test(url.pathname);
}

/** Waits for the control to appear. Playwright's isVisible answers at once and ignores a timeout, so a page still loading would read as absent. */
export async function appears(locator: Locator, timeout = 20_000): Promise<boolean> {
  return locator.waitFor({ state: "visible", timeout }).then(
    () => true,
    () => false,
  );
}

/** The card for one platform on the Connections page, found by its heading as a screen-reader user would. */
export function platformCard(page: Page, displayName: string) {
  return page.getByRole("region", { name: new RegExp(`^${displayName}$`, "i") });
}

/**
 * Connects the test channel through the product's own YouTube card, as a customer would. Google is driven only as far as its own
 * pages allow: a sign-in or extra-verification page means the saved session has gone stale, which is a blocked step and never a
 * pass or a failure of the product. The unverified-app screen is expected while Google's review is open and is clicked through.
 */
export async function connectYouTube(run: Run, page: Page, context: BrowserContext, sandbox: GoogleSandbox): Promise<void> {
  await page.goto("/connections");
  const card = platformCard(page, "YouTube");
  const connect = card.getByRole("button", { name: /^connect youtube$/i });
  if (!(await appears(connect, 20_000))) {
    throw new BlockedByFlag("YouTube Connect is not offered: the Google credential or the verification setting is not switched on in the product (owner: Founder)");
  }
  await context.addCookies(sandbox.session.cookies);
  await connect.click();
  const webHost = new URL(run.profile.origins.web).host;
  // The press only starts the hand-off; wait until the browser has really left for the provider before judging where it is.
  await page.waitForURL((url) => url.host !== webHost, { timeout: 60_000, waitUntil: "commit" });
  for (let attempt = 0; attempt < 10; attempt += 1) {
    const url = page.url();
    if (new URL(url).host === webHost && new URL(url).pathname.startsWith("/connections")) {
      break;
    }
    if (asksToSignIn(url)) {
      throw new BlockedByFlag("Google asked for a sign-in or extra verification, so the saved test session is stale; save a fresh one (owner: Founder)");
    }
    const advanced = page.getByRole("link", { name: /^advanced$/i });
    if (await appears(advanced, 1500)) {
      await advanced.click();
      await page.getByRole("link", { name: /^go to .*\(unsafe\)$/i }).click({ timeout: 15_000 });
      continue;
    }
    const account = page.locator("[data-identifier], [data-email]").first();
    if (await appears(account, 1500)) {
      await account.click();
      continue;
    }
    const consent = page.getByRole("button", { name: /^(continue|allow)$/i }).first();
    if (await appears(consent, 1500)) {
      await consent.click();
      continue;
    }
    await page.waitForTimeout(2000);
  }
  await page.waitForURL((url) => url.pathname.startsWith("/connections"), { timeout: 60_000 });
  await settle(page);
  const listed = await run.platform(page, "/api/provider-connections");
  const connection = connectionFor(listed.json, "youtube");
  if (connection === undefined) {
    throw new Error("the YouTube connection is not listed after the consent was given");
  }
  try {
    assertTestChannel(String(pick(connection, ["accountId"])), sandbox.channelId);
  } catch (error) {
    // A channel other than the test channel must not stay connected on a Demo customer.
    await disconnectYouTube(page);
    throw error;
  }
}

/** Disconnects through the card and its confirmation, as a customer would. */
export async function disconnectYouTube(page: Page): Promise<void> {
  await page.goto("/connections");
  const card = platformCard(page, "YouTube");
  await card.getByRole("button", { name: /^disconnect\b/i }).click({ timeout: 20_000 });
  await card.getByRole("button", { name: /^confirm disconnect$/i }).click();
  await card.getByRole("button", { name: /^connect youtube$/i }).waitFor({ timeout: 30_000 });
}
