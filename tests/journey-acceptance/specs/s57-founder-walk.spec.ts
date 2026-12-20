// Implements: validation/acceptance/plans/slice-8-ai-native-trial.v1.yaml step S57 (N18)
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows S-01, S-03, S-04, S-07, F-01 to F-12
// Constitutional basis: C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import type { Page } from "@playwright/test";
import { reading } from "../lib/claim.ts";
import { acceptanceStep } from "./support/acceptance.ts";
import { openFounder } from "./support/founder.ts";
import { DESCRIPTION_LIMIT } from "./support/measure.ts";
import { settle } from "./support/ui.ts";

const LAPTOP = { width: 1365, height: 768 };
const PHONE = { width: 390, height: 844 };
const CUSTOMER_ENTRIES = new Set(["/marketplace", "/professionals/mine", "/settings"]);
const CUSTOMER_LABELS = /^(marketplace|my agents|settings)$/iu;
const OFFERABILITY_FORM = /offering id|relationship id|bundle tier|customer price/iu;
const CUSTOMER_ALERT_TEXT = /after you try or hire/iu;
const SWITCHES = "/founder/switches";

interface FrameRead {
  path: string;
  title: string;
  description: string;
  tabTitle: string;
  overflow: boolean;
}

async function readFrame(page: Page, path: string): Promise<FrameRead> {
  await page.goto(path);
  await settle(page);
  await page.waitForTimeout(1_000);
  const read = await page.evaluate(() => ({
    title: (document.querySelector(".app-frame-title h1")?.textContent ?? "").trim(),
    description: (document.querySelector(".app-frame-title p")?.textContent ?? "").trim(),
    tabTitle: document.title.trim(),
    overflow: document.documentElement.scrollWidth > window.innerWidth + 2,
  }));
  return { path, ...read };
}

// N18: the Founder walk. The Founder lands on Founder home, the menu holds Founder pages only and lists each once, every page has a frame title
// and a short description and its own tab title, Feature switches is a short searchable, filterable, paged list, no page fails to load or
// overflows at 1365 or 390 wide, and the Founder sees no customer text on Alerts or a form on Founder home.
// The Founder is the harness customer labelled C (support/founder.ts): its account must be listed in the Demo setting PlatformAccess:Founders.
acceptanceStep("S57", { covers: ["WC220-R036", "WC220-R056"], timeoutMs: 900_000 }, async ({ browser, run }) => {
  const { page, context, landing } = await openFounder(browser, run, LAPTOP);
  try {
    const origin = new URL(page.url()).origin;
    const failures: string[] = [];
    page.on("response", (response) => {
      const url = new URL(response.url());
      if (url.origin === origin && response.status() >= 400 && (url.pathname.startsWith("/api/") || response.request().resourceType() === "document")) {
        failures.push(`${response.status()} ${url.pathname}`);
      }
    });
    await page.goto("/founder");
    await settle(page);
    const menu = await page.locator("aside.side-navigation a[href^='/']").evaluateAll((anchors) => anchors.map((anchor) => ({ href: anchor.getAttribute("href") ?? "", label: (anchor.textContent ?? "").replace(/\s+/gu, " ").trim() })));
    const hrefs = menu.map((entry) => entry.href);
    const labels = menu.map((entry) => entry.label.toLowerCase());
    const doubled = [...new Set([...hrefs.filter((href, index) => hrefs.indexOf(href) !== index), ...labels.filter((label, index) => labels.indexOf(label) !== index)])];
    const customerEntries = menu.filter((entry) => CUSTOMER_ENTRIES.has(entry.href) || CUSTOMER_LABELS.test(entry.label)).map((entry) => entry.label);
    const homeText = await page.locator("main").innerText();
    await page.screenshot({ path: `${run.out}/s57-founder-home.png` }).catch(() => undefined);

    const pages = [...new Set(["/founder", ...hrefs])];
    const desktop: FrameRead[] = [];
    for (const path of pages) {
      desktop.push(await readFrame(page, path));
    }
    // Feature switches: its height in screens, and the controls that keep it short.
    await page.goto(SWITCHES);
    await settle(page);
    await page.waitForTimeout(1_000);
    const switches = await page.evaluate(() => ({ screens: document.documentElement.scrollHeight / window.innerHeight, height: document.documentElement.scrollHeight }));
    const search = await page.locator('input[type="search"][aria-label="Search switches"]').isVisible().catch(() => false);
    const group = await page.locator('select[aria-label="Group"]').isVisible().catch(() => false);
    const paging = await page.locator('nav[aria-label="Switch pages"]').isVisible().catch(() => false);
    await page.screenshot({ path: `${run.out}/s57-switches.png` }).catch(() => undefined);

    await page.goto("/alerts");
    await settle(page);
    await page.waitForTimeout(1_000);
    const alertsText = await page.locator("main").innerText();

    await page.setViewportSize(PHONE);
    const phone: FrameRead[] = [];
    for (const path of pages) {
      phone.push(await readFrame(page, path));
    }
    const roles = await run.platform(page, "/api/platform/access/me/roles");
    const founder = (roles.json as { founder?: boolean } | undefined)?.founder === true;

    const withoutFrame = desktop.filter((row) => row.title === "" || row.description === "").map((row) => row.path);
    const tooLong = desktop.filter((row) => row.description.length > DESCRIPTION_LIMIT).map((row) => `${row.path} (${row.description.length})`);
    const tabTitles = desktop.map((row) => row.tabTitle);
    const sharedTitles = desktop.filter((row) => row.tabTitle === "" || tabTitles.filter((title) => title === row.tabTitle).length > 1).map((row) => row.path);
    const overflowing = [...desktop.map((row) => ({ ...row, width: LAPTOP.width })), ...phone.map((row) => ({ ...row, width: PHONE.width }))].filter((row) => row.overflow).map((row) => `${row.path} at ${row.width}`);
    return {
      reached: "L1",
      readings: {
        "S57-C1": [
          reading(
            "W1",
            {
              landsOnFounderHome: true,
              menuHasNoCustomerEntries: true,
              noPageListedTwice: true,
              everyPageHasFrameTitleAndDescription: true,
              descriptionsAtMost60Characters: true,
              tabTitlesUnique: true,
              switchesAtMost1Point6Screens: true,
              switchesHaveSearchGroupAndPaging: true,
              noHorizontalOverflow: true,
              founderAlertsHaveNoCustomerText: true,
              founderHomeIsNotTheOfferabilityForm: true,
            },
            {
              landsOnFounderHome: landing === "/founder",
              menuHasNoCustomerEntries: customerEntries.length === 0,
              noPageListedTwice: doubled.length === 0,
              everyPageHasFrameTitleAndDescription: withoutFrame.length === 0 && desktop.length > 1,
              descriptionsAtMost60Characters: tooLong.length === 0,
              tabTitlesUnique: sharedTitles.length === 0,
              switchesAtMost1Point6Screens: switches.screens <= 1.6,
              switchesHaveSearchGroupAndPaging: search && group && paging,
              noHorizontalOverflow: overflowing.length === 0,
              founderAlertsHaveNoCustomerText: !CUSTOMER_ALERT_TEXT.test(alertsText),
              founderHomeIsNotTheOfferabilityForm: !OFFERABILITY_FORM.test(homeText),
            },
            `signed in, the Founder reached ${landing}; menu: ${menu.map((entry) => entry.label).join(" | ")}; listed twice: ${doubled.join(", ") || "none"}; customer entries: ${customerEntries.join(", ") || "none"}; no frame title or description: ${withoutFrame.join(", ") || "none"}; descriptions over ${DESCRIPTION_LIMIT}: ${tooLong.join(", ") || "none"}; shared tab titles: ${sharedTitles.join(", ") || "none"}; Feature switches is ${switches.screens.toFixed(2)} screens (${switches.height}px) with search ${search}, group ${group}, paging ${paging}; overflow: ${overflowing.join(", ") || "none"}`,
          ),
          reading(
            "W2",
            { founderGrantHeld: true, noFailedRequests: true },
            { founderGrantHeld: founder, noFailedRequests: failures.length === 0 },
            `the platform confirms the Founder grant (${founder}); requests that failed while ${pages.length} pages loaded at ${LAPTOP.width} and ${PHONE.width} wide: ${[...new Set(failures)].slice(0, 8).join(", ") || "none"}`,
          ),
        ],
      },
    };
  } finally {
    await context.close();
  }
});
