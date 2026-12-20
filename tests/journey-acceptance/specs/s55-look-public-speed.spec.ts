// Implements: validation/acceptance/plans/slice-8-ai-native-trial.v1.yaml steps S55 (N16), S56 (N17), S58 (N19)
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows L-01, A-07 (S55), P-07, A-10, A-01 (S56), A-08, A-01 (S58)
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { reading } from "../lib/claim.ts";
import { acceptanceStep } from "./support/acceptance.ts";
import { CUSTOMER_PAGES, applyLook, readLook } from "./support/look.ts";
import type { Look } from "./support/look.ts";
import { devanagariShare } from "./support/measure.ts";
import { readOutputs, relationshipOf, requireNativeUi } from "./support/native.ts";
import { settle } from "./support/ui.ts";

const DESKTOP = { width: 1365, height: 900 };
const LAPTOP = { width: 1365, height: 768 };
const AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"];

/** Runs axe on each page and lists the violated rules; an empty list is a pass. */
async function axeViolations(page: Page, paths: readonly string[]): Promise<string[]> {
  const found: string[] = [];
  for (const path of paths) {
    await page.goto(path);
    await settle(page);
    await page.waitForTimeout(2_000);
    const result = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
    for (const violation of result.violations) {
      found.push(`${path.replace(/[0-9a-f-]{36}/u, "{id}")}: ${violation.id} (${violation.nodes.length})`);
    }
  }
  return found;
}

// N16: the trial pages read in Marathi (at least 80 percent of the visible lines), and pass axe in the light and the dark theme.
// The account's language and theme are put back at the end, and a second browser reads them from the platform's own record.
acceptanceStep("S55", { covers: ["WC220-R006", "WC220-R063"], timeoutMs: 1_200_000 }, async ({ customer, browser, run }) => {
  const { page } = await customer("A");
  const relationship = await relationshipOf(page, run);
  requireNativeUi(await readOutputs(run, page, relationship));
  await page.setViewportSize(DESKTOP);
  const native = `/relationships/${relationship}/native`;
  const original = await readLook(page);
  // What Settings holds for the account, read by a browser that never changed it: the platform's stored setting, not this page's cookie.
  const stored = async (): Promise<Look> => {
    const context = await run.context(browser, "A");
    try {
      return await readLook(await context.newPage());
    } finally {
      await context.close();
    }
  };
  let restored = false;
  try {
    await applyLook(page, { locale: "mr" });
    const storedMarathi = await stored();
    const language = await page.evaluate(() => document.documentElement.lang);
    const shares: string[] = [];
    let lowest = 100;
    for (const path of ["/marketplace", "/professionals/mine", native, "/alerts"]) {
      await page.goto(path);
      await settle(page);
      await page.waitForTimeout(2_000);
      const share = devanagariShare(await page.locator("main").first().innerText());
      lowest = Math.min(lowest, share.percent);
      shares.push(`${path.replace(/[0-9a-f-]{36}/u, "{id}")} ${share.percent}% of ${share.lines}`);
    }
    await page.screenshot({ path: `${run.out}/s55-marathi.png` }).catch(() => undefined);

    await applyLook(page, { locale: original.locale, theme: "LIGHT" });
    const storedLight = await stored();
    const lightApplied = (await page.evaluate(() => document.documentElement.getAttribute("data-theme"))) === "light";
    const pages = [...CUSTOMER_PAGES, native];
    const light = await axeViolations(page, pages);
    await page.screenshot({ path: `${run.out}/s55-light.png` }).catch(() => undefined);

    await applyLook(page, { theme: "DARK" });
    const dark = await axeViolations(page, pages);

    await applyLook(page, original);
    restored = true;
    const storedAfter = await stored();
    return {
      reached: "L1",
      readings: {
        "S55-C1": [
          reading(
            "W1",
            { pageLanguageIsMarathi: true, atLeast80PercentDevanagari: true, lightThemeApplied: true, lightThemeZeroViolations: true, darkThemeZeroViolations: true },
            { pageLanguageIsMarathi: language === "mr", atLeast80PercentDevanagari: lowest >= 80, lightThemeApplied: lightApplied, lightThemeZeroViolations: light.length === 0, darkThemeZeroViolations: dark.length === 0 },
            `html lang "${language}"; lines in Devanagari or brand words: ${shares.join("; ")}; light theme violations: ${light.slice(0, 6).join("; ") || "none"}; dark theme violations: ${dark.slice(0, 6).join("; ") || "none"}`,
          ),
          reading(
            "W2",
            { storedLanguageIsMarathi: true, storedThemeIsLight: true, restoredToOriginal: true },
            { storedLanguageIsMarathi: storedMarathi.locale === "mr", storedThemeIsLight: storedLight.theme === "LIGHT", restoredToOriginal: storedAfter.locale === original.locale && storedAfter.theme === original.theme },
            `a second browser read the account's stored setting as ${storedMarathi.locale} (language), ${storedLight.theme} (theme) and, after the restore, ${storedAfter.locale} and ${storedAfter.theme} (the account began with ${original.locale} and ${original.theme})`,
          ),
        ],
      },
    };
  } finally {
    if (!restored) {
      await applyLook(page, original).catch(() => undefined);
    }
  }
});

const SEVEN_DAYS = /\b(7|seven)[- ]days?\b/iu;
const FOURTEEN_DAYS = /\b(14|fourteen)[- ]days?\b/iu;
const UNKNOWN_ROUTE = "/no-such-page";

/** The page's visible HTML without its script blocks, found by scanning for the tags (an end tag may carry spaces: `</script >`). */
function withoutScripts(html: string): string {
  const lower = html.toLowerCase();
  let kept = "";
  let at = 0;
  for (;;) {
    const open = lower.indexOf("<script", at);
    if (open < 0) {
      return kept + html.slice(at);
    }
    kept += html.slice(at, open);
    const close = lower.indexOf("</script", open);
    const end = close < 0 ? -1 : lower.indexOf(">", close);
    if (end < 0) {
      return kept;
    }
    at = end + 1;
  }
}

// N17: what the public pages promise is true and reachable: a 14 day trial (never 7), navigation links that answer, a missing page that says
// so, and one tab title for each page.
acceptanceStep("S56", { covers: ["WC220-R009", "WC220-R064"], timeoutMs: 300_000 }, async ({ run, visitor }) => {
  const page = await visitor();
  await page.setViewportSize(DESKTOP);
  await page.goto("/");
  await settle(page);
  const home = await page.locator("body").innerText();
  const navigation = await page.locator("header nav a[href]").evaluateAll((anchors) => [...new Set(anchors.map((anchor) => anchor.getAttribute("href") ?? ""))].filter((href) => href.startsWith("/")));
  const footer = await page.locator("footer a[href]").evaluateAll((anchors) => [...new Set(anchors.map((anchor) => anchor.getAttribute("href") ?? ""))].filter((href) => href.startsWith("/")));
  await page.screenshot({ path: `${run.out}/s56-home.png` }).catch(() => undefined);

  const answers: string[] = [];
  let notOk = 0;
  for (const href of navigation) {
    const status = (await page.request.get(href, { failOnStatusCode: false })).status();
    answers.push(`${href} ${status}`);
    notOk += status === 200 ? 0 : 1;
  }
  const raw = withoutScripts((await (await page.request.get("/", { failOnStatusCode: false })).text()));
  const unknown = await page.goto(UNKNOWN_ROUTE);
  const unknownText = await page.locator("body").innerText();
  const unknownStatus = (await page.request.get(UNKNOWN_ROUTE, { failOnStatusCode: false })).status();

  const titles = new Map<string, string[]>();
  for (const href of [...new Set(["/", ...navigation, ...footer])].slice(0, 24)) {
    await page.goto(href);
    const title = (await page.title()).trim();
    titles.set(title, [...(titles.get(title) ?? []), href]);
  }
  const shared = [...titles.entries()].filter(([title, paths]) => title === "" || paths.length > 1).map(([title, paths]) => `"${title.slice(0, 40)}" on ${paths.join(" and ")}`);
  return {
    reached: "L1",
    readings: {
      "S56-C1": [
        reading(
          "W1",
          { homeStates14DayTrial: true, homeNeverSays7Days: true, navigationShown: true, missingPageSaysSo: true, tabTitlesUnique: true },
          { homeStates14DayTrial: FOURTEEN_DAYS.test(home), homeNeverSays7Days: !SEVEN_DAYS.test(home), navigationShown: navigation.length >= 3, missingPageSaysSo: /not found/iu.test(unknownText), tabTitlesUnique: shared.length === 0 },
          `the home page ${FOURTEEN_DAYS.test(home) ? "states" : "does not state"} a 14-day trial${SEVEN_DAYS.test(home) ? " and says 7 days" : ""}; navigation: ${navigation.join(" ")}; pages sharing a tab title: ${shared.join("; ") || "none"}`,
        ),
        reading(
          "W2",
          { serverHtmlStates14DayNot7: true, everyNavigationLinkAnswers200: true, missingPageAnswers404: true },
          { serverHtmlStates14DayNot7: FOURTEEN_DAYS.test(raw) && !SEVEN_DAYS.test(raw), everyNavigationLinkAnswers200: notOk === 0 && answers.length > 0, missingPageAnswers404: unknown?.status() === 404 && unknownStatus === 404 },
          `HTTP answers: ${answers.join(", ")}; ${UNKNOWN_ROUTE} answered ${unknown?.status() ?? "nothing"} to the browser and ${unknownStatus} to a plain request (WC-222 R004: a route list built at release answers a real 404)`,
        ),
      ],
    },
  };
});

// N19: the trial pages do not jump while they load and they load quickly. Each page is visited once to warm it, then measured.
acceptanceStep("S58", { covers: ["WC220-R063", "WC220-R006"], timeoutMs: 600_000 }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const relationship = await relationshipOf(page, run);
  requireNativeUi(await readOutputs(run, page, relationship));
  await page.setViewportSize(LAPTOP);
  await page.addInitScript(() => {
    const holder = window as unknown as { __cls: number };
    holder.__cls = 0;
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries() as Array<PerformanceEntry & { value: number; hadRecentInput: boolean }>) {
        if (!entry.hadRecentInput) {
          holder.__cls += entry.value;
        }
      }
    }).observe({ type: "layout-shift", buffered: true });
  });
  const native = `/relationships/${relationship}/native`;
  const paths = [...CUSTOMER_PAGES, native];
  const rows: Array<{ path: string; status: number; wallMs: number; loadMs: number; shift: number; title: string }> = [];
  for (const path of paths) {
    await page.goto(path);
    await settle(page);
    const started = Date.now();
    const response = await page.goto(path, { waitUntil: "load" });
    const wallMs = Date.now() - started;
    // Shifts that come after the load event count too.
    await page.waitForTimeout(4_000);
    const measured = await page.evaluate(() => {
      const navigation = performance.getEntriesByType("navigation")[0] as PerformanceNavigationTiming | undefined;
      return { loadMs: Math.round(navigation?.loadEventEnd ?? 0), shift: Math.round((window as unknown as { __cls: number }).__cls * 1000) / 1000, title: document.title };
    });
    rows.push({ path, status: response?.status() ?? 0, wallMs, ...measured });
  }
  const label = (path: string) => path.replace(/[0-9a-f-]{36}/u, "{id}");
  const stable = rows.filter((row) => row.path === native || row.path === "/settings");
  const titles = rows.map((row) => row.title.trim());
  return {
    reached: "L1",
    readings: {
      "S58-C1": [
        reading(
          "W1",
          { workspaceAndSettingsShiftUnder01: true, everyPageLoadsUnder2500ms: true, everyPageHasItsOwnTabTitle: true },
          {
            workspaceAndSettingsShiftUnder01: stable.length === 2 && stable.every((row) => row.shift < 0.1),
            everyPageLoadsUnder2500ms: rows.every((row) => row.loadMs > 0 && row.loadMs < 2_500),
            everyPageHasItsOwnTabTitle: titles.every((title) => title !== "") && new Set(titles).size === titles.length,
          },
          rows.map((row) => `${label(row.path)}: load ${row.loadMs}ms, shift ${row.shift}, title "${row.title.slice(0, 30)}"`).join("; "),
        ),
        reading(
          "W2",
          { everyPageAnswered200: true, harnessStopwatchUnder4s: true },
          { everyPageAnswered200: rows.every((row) => row.status === 200), harnessStopwatchUnder4s: rows.every((row) => row.wallMs < 4_000) },
          `the harness's own stopwatch and the HTTP answer: ${rows.map((row) => `${label(row.path)} ${row.status} in ${row.wallMs}ms`).join("; ")}`,
        ),
      ],
    },
  };
});
