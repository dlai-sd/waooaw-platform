// Implements: validation/acceptance/plans/slice-8-ai-native-trial.v1.yaml steps S59, S60 and S61 (N20 to N22)
// Implements: work-contracts/WC-222-ai-native-completion.md WC222-R002, WC222-R003, WC222-R004
// Constitutional basis: C-001 (Human Override), C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import { BlockedByFlag, NotCovered } from "../lib/step.ts";
import { reading } from "../lib/claim.ts";
import { acceptanceStep } from "./support/acceptance.ts";
import { openFounder } from "./support/founder.ts";
import { appears, settle } from "./support/ui.ts";

const PUBLIC_PAGES_SAID = /public (pages|profiles|website)/iu;
const READ_ONLY_SAID = /read only/iu;
const VIEWED_PAGES = ["/professionals/mine", "/marketplace", "/alerts", "/settings"];
const SWITCH = "founder_view_as_enabled";

// N20: reading public pages is agreed in the terms. The terms sentence names the public pages, no separate permission screen follows
// Confirm, and the start request carries the same consent record. The start is made once, by the first step that needs a trial (S40), so this
// step reads what that start showed and sent; a trial started in an earlier run cannot be read again.
acceptanceStep("S59", { covers: ["WC222-R003"] }, async ({ run }) => {
  const raw = run.value("startConsent");
  if (raw === undefined) {
    throw new NotCovered("this customer's trial was started in an earlier run, so its start cannot be read again; run it on a fresh synthetic customer");
  }
  const consent = JSON.parse(raw) as { termsText: string; separateScreenShown: boolean; recordSent: boolean };
  return {
    reached: "L1",
    readings: {
      "S59-C1": [
        reading(
          "W1",
          { termsNameThePublicPages: true, noSeparatePermissionScreen: true, consentRecordSentWithTheStart: true },
          { termsNameThePublicPages: PUBLIC_PAGES_SAID.test(consent.termsText), noSeparatePermissionScreen: !consent.separateScreenShown, consentRecordSentWithTheStart: consent.recordSent },
          `the terms sentence read "${consent.termsText.slice(0, 220)}"; a separate permission screen ${consent.separateScreenShown ? "was" : "was not"} shown after Confirm; the start request ${consent.recordSent ? "carried" : "did not carry"} the consent record`,
        ),
      ],
    },
  };
});

// N21: View as customer. The Founder picks a registered customer, sees the customer pages under a read only banner, a change is refused, and
// Exit view ends it. The viewed customer is whoever is listed first (the synthetic Founder is itself a registered customer); what is checked is the
// mechanism, and the audit record is read from the Demo logs by the office after the run. Behind the Founder switch founder_view_as_enabled.
acceptanceStep("S60", { covers: ["WC222-R002"], timeoutMs: 300_000 }, async ({ browser, run, customer }) => {
  const { page, context } = await openFounder(browser, run, { width: 1365, height: 900 });
  try {
    await page.goto("/founder/view-as");
    await settle(page);
    if ((await page.getByText(/View as customer is off/iu).count()) > 0) {
      throw new BlockedByFlag(`Founder switch ${SWITCH} is off, so the picker says so (owner: Founder, Feature switches)`);
    }
    const start = page.getByRole("button", { name: /^View as customer$/u }).first();
    if (!(await appears(start, 30_000))) {
      throw new NotCovered("the picker lists no registered customer to view");
    }
    await start.click();
    await page.waitForURL((url) => !url.pathname.startsWith("/founder"), { timeout: 30_000 });
    await settle(page);
    const banner = page.getByLabel("Viewing as a customer");
    const bannerShown = await appears(banner, 20_000);
    const bannerText = bannerShown ? ((await banner.innerText()) ?? "").replace(/\s+/gu, " ").trim() : "";

    const loaded: string[] = [];
    const missingBanner: string[] = [];
    for (const path of VIEWED_PAGES) {
      const response = await page.goto(path);
      await settle(page);
      loaded.push(`${path} ${response?.status() ?? "no answer"}`);
      if ((await page.getByLabel("Viewing as a customer").count()) === 0) {
        missingBanner.push(path);
      }
    }
    await page.screenshot({ path: `${run.out}/s60-viewing.png` }).catch(() => undefined);
    const refused = await page.request.put("/api/identity/workspace-layout", {
      data: { expectedVersion: 0, navigationVisibility: "VISIBLE", progressVisibility: "VISIBLE", conversationWidthPercent: 50 },
      failOnStatusCode: false,
    });
    const during = (await (await page.request.get("/api/view-as", { failOnStatusCode: false })).json().catch(() => ({}))) as { viewing?: boolean };

    await page.getByRole("button", { name: /^Exit view$/u }).first().click();
    await page.waitForTimeout(2_000);
    const after = (await (await page.request.get("/api/view-as", { failOnStatusCode: false })).json().catch(() => ({}))) as { viewing?: boolean };
    await page.goto("/professionals/mine");
    await settle(page);
    const bannerGone = (await page.getByLabel("Viewing as a customer").count()) === 0;

    const { page: customerPage } = await customer("A");
    await customerPage.goto("/founder/view-as");
    await settle(customerPage);
    const customerSeesPicker = /registered customers/iu.test(await customerPage.locator("body").innerText());

    return {
      reached: "L1",
      readings: {
        "S60-C1": [
          reading(
            "W1",
            { bannerNamesTheCustomerReadOnly: true, everyCustomerPageLoadsUnderTheBanner: true, bannerGoneAfterExit: true, customerCannotOpenThePicker: true },
            {
              bannerNamesTheCustomerReadOnly: bannerShown && READ_ONLY_SAID.test(bannerText) && /viewing as/iu.test(bannerText),
              everyCustomerPageLoadsUnderTheBanner: loaded.every((entry) => entry.endsWith(" 200")) && missingBanner.length === 0,
              bannerGoneAfterExit: bannerGone,
              customerCannotOpenThePicker: !customerSeesPicker,
            },
            `banner: "${bannerText.slice(0, 160)}"; pages: ${loaded.join(", ")}; pages without the banner: ${missingBanner.join(", ") || "none"}; the customer ${customerSeesPicker ? "saw" : "did not see"} the picker`,
          ),
          reading(
            "W2",
            { aChangeWhileViewingIsRefused: true, viewingWhileOn: true, notViewingAfterExit: true },
            { aChangeWhileViewingIsRefused: refused.status() === 403, viewingWhileOn: during.viewing === true, notViewingAfterExit: after.viewing === false },
            `a change (PUT workspace layout) while viewing answered HTTP ${refused.status()}; the view state read ${String(during.viewing)} while viewing and ${String(after.viewing)} after Exit view`,
          ),
        ],
      },
    };
  } finally {
    await context.close();
  }
});

// N22: an address that is not a page answers a real 404, and the real pages do not. The route list is built from the application at release.
acceptanceStep("S61", { covers: ["WC222-R004"] }, async ({ visitor }) => {
  const page = await visitor();
  const ask = async (path: string) => page.request.get(path, { failOnStatusCode: false, maxRedirects: 0 });
  const unknown = await ask("/no-such-page");
  const unknownText = await unknown.text();
  const known: string[] = [];
  const wrong: string[] = [];
  for (const path of ["/", "/blogs", "/professionals/digital-marketing", "/robots.txt"]) {
    const answer = await ask(path);
    known.push(`${path} ${answer.status()}`);
    if (answer.status() !== 200) {
      wrong.push(path);
    }
  }
  const signedOut = await ask("/marketplace");
  const browser404 = await page.goto("/another-page-that-is-not-there");
  const shown = await page.locator("body").innerText();
  return {
    reached: "L1",
    readings: {
      "S61-C1": [
        reading(
          "W1",
          { unknownAddressAnswers404: true, realPagesAnswerAsBefore: true, signedOutCustomerPageGoesToSignIn: true },
          { unknownAddressAnswers404: unknown.status() === 404, realPagesAnswerAsBefore: wrong.length === 0, signedOutCustomerPageGoesToSignIn: [301, 302, 303, 307, 308].includes(signedOut.status()) },
          `/no-such-page answered ${unknown.status()}; ${known.join(", ")}; signed-out /marketplace answered ${signedOut.status()}`,
        ),
        reading(
          "W2",
          { browserGetsA404: true, theApplicationsOwnWording: true },
          { browserGetsA404: browser404?.status() === 404, theApplicationsOwnWording: /not found/iu.test(shown) || /not found/iu.test(unknownText) },
          `the browser was answered ${browser404?.status() ?? "nothing"} for an unknown address and showed "${shown.replace(/\s+/gu, " ").slice(0, 120)}"`,
        ),
      ],
    },
  };
});
