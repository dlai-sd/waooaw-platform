// Implements: work-contracts/WC-221-ai-native-trial-recovery.md H-02 (the pack signs in a synthetic Founder), S-01 (a Founder lands on Founder home)
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation), C-065 (Separation of Duties)
import { chmodSync, existsSync } from "node:fs";
import { join } from "node:path";
import type { Browser, BrowserContext, Page } from "@playwright/test";
import { BlockedByFlag } from "../../lib/step.ts";
import type { Run } from "./context.ts";
import { completeRegistration, settle, signIn } from "./ui.ts";

export const FOUNDER_SESSION = "session-founder.json";
/** The Demo setting that makes an account a Founder. Founders come from this setting only, by design, and the pack cannot change it. */
export const FOUNDER_SETTING = "PlatformAccess:Founders";

export interface FounderSession {
  page: Page;
  context: BrowserContext;
  /** The path the Founder reached when signing in or opening the application's home, before any step asked for a Founder page. */
  landing: string;
}

const isAuthPath = (url: string): boolean => new URL(url).pathname.startsWith("/login") || url.includes("/api/auth");

/**
 * A signed-in Founder page. The harness customer labelled C is the synthetic Founder when run-state holds it; its account must be listed
 * in the Demo setting PlatformAccess:Founders (owner: Founder), which the pack cannot set. A stored session (session-founder.json in the
 * harness private folder) is reused; otherwise C signs in through the real form and the session is saved for the next step. Without a session
 * and without C the step is BLOCKED-BY-FLAG with the reason, never a pass.
 */
export async function openFounder(browser: Browser, run: Run, viewport: { width: number; height: number } = { width: 1365, height: 900 }): Promise<FounderSession> {
  const sessionFile = join(run.privateDir, FOUNDER_SESSION);
  const founder = run.state.customers.C;
  if (!existsSync(sessionFile) && founder === undefined) {
    throw new BlockedByFlag(
      `no Founder session is available: ${FOUNDER_SESSION} is missing from the harness private folder and run-state holds no customer C; create the run with three synthetic customers and list customer C's account in the Demo setting ${FOUNDER_SETTING} (owner: Founder)`,
    );
  }
  // The Founder's pages carry real configuration, so this context is not network-logged or guarded as a synthetic customer is.
  const context = await browser.newContext({ baseURL: run.profile.origins.web, storageState: existsSync(sessionFile) ? sessionFile : undefined, viewport });
  try {
    await run.correlate(context);
    const page = await context.newPage();
    await page.goto("/home");
    await settle(page);
    if (isAuthPath(page.url())) {
      if (founder === undefined) {
        throw new BlockedByFlag(`the Founder session in ${FOUNDER_SESSION} has expired and run-state holds no customer C to sign in again (owner: Founder)`);
      }
      await signIn(page, founder);
      await settle(page);
      if (new URL(page.url()).pathname.startsWith("/register")) {
        await completeRegistration(page, founder);
        await page.goto("/home");
        await settle(page);
      }
    }
    const landing = new URL(page.url()).pathname;
    if (!landing.startsWith("/founder")) {
      await page.goto("/founder");
      await settle(page);
    }
    if (!new URL(page.url()).pathname.startsWith("/founder")) {
      throw new BlockedByFlag(`the signed-in account is not a Founder (it reached ${new URL(page.url()).pathname}): its account must be listed in the Demo setting ${FOUNDER_SETTING} (owner: Founder)`);
    }
    await context.storageState({ path: sessionFile });
    chmodSync(sessionFile, 0o600);
    return { page, context, landing };
  } catch (error) {
    await context.close();
    throw error;
  }
}
