// Implements: work-contracts/WC-221-ai-native-trial-recovery.md L-01, A-06, A-07 (language and theme on the customer pages)
// Constitutional basis: C-059 (Implementation Traceability), C-063 (Data Minimisation)
// Reads and changes the account's language and theme through the Settings page as a customer does, so a step can restore them afterwards.
import type { Page } from "@playwright/test";
import { appears, settle } from "./ui.ts";

export interface Look {
  /** The language code the Settings page holds (en, hi, mr ...). */
  locale: string;
  /** DARK or LIGHT. */
  theme: string;
}

/** The customer pages every look is checked on: the same list the accessibility and language walks use. */
export const CUSTOMER_PAGES = ["/marketplace", "/professionals/mine", "/alerts", "/settings", "/profile", "/billing"] as const;

/** Opens Settings and brings the Preferences section (language and theme) into view, whatever layout the person chose for sections. */
export async function openPreferences(page: Page): Promise<void> {
  await page.goto("/settings");
  await settle(page);
  const locale = page.locator('select[name="locale"]');
  if (await appears(locale, 3_000)) {
    return;
  }
  const tab = page.locator("#settings-tab-preferences");
  const picker = page.locator(".section-picker select");
  if ((await tab.count()) > 0) {
    await tab.click();
  } else if ((await picker.count()) > 0) {
    await picker.selectOption("preferences");
  }
  // The steps layout shows one section at a time: walk forward until the language control is on screen.
  const next = page.locator(".section-steps-bar button").last();
  for (let step = 0; step < 4 && !(await appears(locale, 1_500)); step += 1) {
    if (!(await next.isEnabled().catch(() => false))) {
      break;
    }
    await next.click();
  }
  await locale.waitFor({ state: "visible", timeout: 15_000 });
}

/** What the Settings page holds now for the signed-in account. */
export async function readLook(page: Page): Promise<Look> {
  await openPreferences(page);
  return { locale: await page.locator('select[name="locale"]').inputValue(), theme: await page.locator('select[name="theme"]').inputValue() };
}

/** Chooses a language and/or theme in Settings, saves, and waits for the page's own confirmation. */
export async function applyLook(page: Page, change: Partial<Look>): Promise<void> {
  await openPreferences(page);
  if (change.locale !== undefined) {
    await page.locator('select[name="locale"]').selectOption(change.locale);
  }
  if (change.theme !== undefined) {
    await page.locator('select[name="theme"]').selectOption(change.theme);
  }
  // The page is in the customer's own language, so the button and the confirmation are found by what they do, not by their English words.
  const saved = page.waitForResponse((response) => response.url().includes("/api/identity/settings") && ["PUT", "PATCH", "POST"].includes(response.request().method()), { timeout: 30_000 });
  await page.locator('form:has(select[name="locale"]) button[type="submit"]').first().click();
  await saved;
  await page.reload();
  await settle(page);
}
