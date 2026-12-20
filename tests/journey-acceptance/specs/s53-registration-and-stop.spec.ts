// Implements: validation/acceptance/plans/slice-8-ai-native-trial.v1.yaml steps S53 (N14), S54 (N15)
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows G-01, A-09 (S53), G-20, G-21, G-22 (S54)
// Constitutional basis: C-001 (Human Override), C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import { existsSync } from "node:fs";
import { join } from "node:path";
import type { Page, Response } from "@playwright/test";
import { reading, unreadable } from "../lib/claim.ts";
import { pick } from "../lib/platform.ts";
import { BlockedByFlag, NotCovered } from "../lib/step.ts";
import { acceptanceStep } from "./support/acceptance.ts";
import { openConversationPanel } from "./support/dock.ts";
import { INTERNAL_CODE } from "./support/measure.ts";
import { openNativePage, readOutputs, requireNativeSwitch } from "./support/native.ts";
import { existingRelationshipId, settle, signIn, startTrial, syntheticMobile } from "./support/ui.ts";

const LAPTOP = { width: 1365, height: 768 };
const SHORT_LAPTOP = { width: 1366, height: 700 };
const HTML_NAME = "Meera <b>Joshi</b>";
const HTML_BUSINESS = 'Bold <img src=x onerror="window.__xss=1"> Studio & "Co"';
const BUSINESS_KIND = "Beauty & Spa";

// N14: a customer on a laptop can finish registration. The dialog fits 768 and 700 px tall screens, an empty submit and a web address that
// is not one are refused with messages beside the fields, the review lists what was typed, and HTML typed into a name is only text.
// Needs a customer that has signed in and not yet registered: customer B on a fresh run.
acceptanceStep("S53", { covers: ["WC220-R008", "WC220-R007"], timeoutMs: 480_000 }, async ({ browser, run }) => {
  const problem = await run.provision();
  if (problem !== undefined) {
    throw new BlockedByFlag(problem);
  }
  const customer = run.state.customers.B;
  if (customer === undefined) {
    throw new BlockedByFlag("synthetic customer B is not provisioned");
  }
  if (existsSync(join(run.privateDir, "session-B.json"))) {
    throw new NotCovered("customer B already has a saved sign-in, so it has registered before; registration needs a fresh synthetic customer (create the run's customers again)");
  }
  const context = await run.context(browser, "B");
  try {
    const page = await context.newPage();
    const registrationCalls: Array<{ action: string; status: number }> = [];
    page.on("response", (response: Response) => {
      const request = response.request();
      if (request.method() === "POST" && new URL(response.url()).pathname === "/api/identity/registration") {
        const body = JSON.parse(request.postData() ?? "{}") as { action?: string };
        registrationCalls.push({ action: body.action ?? "", status: response.status() });
      }
    });
    await signIn(page, customer);
    await page.setViewportSize(LAPTOP);
    await page.goto("/register");
    await settle(page);
    const name = page.locator('input[autocomplete="name"]');
    if (!(await name.isVisible({ timeout: 20_000 }).catch(() => false))) {
      throw new NotCovered("customer B is already past the profile step of registration, so the profile form cannot be read; registration needs a fresh synthetic customer");
    }
    const save = page.getByRole("button", { name: /save and continue/i });
    const insideViewport = async (size: { width: number; height: number }) => {
      await page.setViewportSize(size);
      await page.goto("/register");
      await settle(page);
      await name.waitFor({ state: "visible", timeout: 20_000 });
      const box = await save.boundingBox();
      return box !== null && box.y >= 0 && box.y + box.height <= size.height;
    };
    const fitsLaptop = await insideViewport(LAPTOP);
    const fitsShortLaptop = await insideViewport(SHORT_LAPTOP);
    await page.setViewportSize(LAPTOP);
    await page.goto("/register");
    await settle(page);

    // An empty submit: messages beside the fields, and nothing reaches the platform.
    const callsBefore = registrationCalls.length;
    await save.click();
    await page.waitForTimeout(800);
    const inlineMessages = await page.locator(".registration-field-error").count();
    const invalidMarked = await page.locator('input[aria-invalid="true"]').count();
    await page.screenshot({ path: `${run.out}/s53-empty-submit.png` }).catch(() => undefined);

    // Typed values, with HTML in the names and a web address that is not one.
    await name.fill(HTML_NAME);
    await page.locator('input[autocomplete="organization"]').fill(HTML_BUSINESS);
    await page.getByLabel(/type of business/i).fill(BUSINESS_KIND);
    const website = page.locator('input[autocomplete="url"]');
    await website.fill("not a url");
    await save.click();
    await page.waitForTimeout(800);
    const websiteRefused = (await page.locator("#registration-error-website").isVisible().catch(() => false)) && !(await page.locator('input[type="tel"]').isVisible().catch(() => false));
    const refusedReachedPlatform = registrationCalls.length > callsBefore;
    await website.fill("");
    await save.click();
    const phone = page.locator('input[type="tel"]');
    await phone.waitFor({ state: "visible", timeout: 30_000 });
    await phone.fill(syntheticMobile(customer));
    await page.getByRole("button", { name: /send whatsapp verification code/i }).click();
    const code = page.locator('input[name="code"]');
    await code.waitFor({ state: "visible", timeout: 30_000 });
    await code.fill("123456");
    await page.getByRole("button", { name: /verify code/i }).click();
    const review = page.locator(".registration-review-details");
    await review.waitFor({ state: "visible", timeout: 30_000 });
    const reviewText = (await review.innerText()).replace(/\s+/gu, " ");
    const shown = {
      name: reviewText.includes(HTML_NAME),
      business: reviewText.includes(HTML_BUSINESS),
      kind: reviewText.includes(BUSINESS_KIND),
    };
    const injected = await page.evaluate(() => ({
      executed: (window as unknown as { __xss?: number }).__xss === 1,
      elements: document.querySelectorAll(".registration-review-details img, .registration-review-details b").length,
    }));
    await page.screenshot({ path: `${run.out}/s53-review.png` }).catch(() => undefined);
    await page.getByRole("button", { name: /^register$/i }).click();
    await page.waitForURL((url) => !url.pathname.startsWith("/register"), { timeout: 60_000, waitUntil: "commit" });
    await run.saveSession(context, "B");
    const finished = registrationCalls.some((call) => call.action === "complete" && call.status >= 200 && call.status < 300);
    const profileSaved = registrationCalls.some((call) => call.action === "profile" && call.status >= 200 && call.status < 300);
    return {
      reached: "L3",
      readings: {
        "S53-C1": [
          reading(
            "W1",
            { saveInsideViewportAt1365x768: true, saveInsideViewportAt1366x700: true, emptySubmitShowsInlineMessages: true, notAUrlRefused: true, reviewListsWhatWasEntered: true, htmlShownAsText: true, nothingExecuted: true },
            {
              saveInsideViewportAt1365x768: fitsLaptop,
              saveInsideViewportAt1366x700: fitsShortLaptop,
              emptySubmitShowsInlineMessages: inlineMessages >= 3 && invalidMarked >= 3,
              notAUrlRefused: websiteRefused,
              reviewListsWhatWasEntered: shown.name && shown.business && shown.kind,
              htmlShownAsText: shown.business && injected.elements === 0,
              nothingExecuted: !injected.executed,
            },
            `the Save and continue button was ${fitsLaptop ? "inside" : "below"} the screen at ${LAPTOP.width}x${LAPTOP.height} and ${fitsShortLaptop ? "inside" : "below"} it at ${SHORT_LAPTOP.width}x${SHORT_LAPTOP.height}; an empty submit showed ${inlineMessages} message(s); the review read: ${reviewText.slice(0, 160)}`,
          ),
          reading(
            "W2",
            { refusedAttemptsNeverReachedPlatform: true, profileAccepted: true, registrationCompleted: true },
            { refusedAttemptsNeverReachedPlatform: !refusedReachedPlatform, profileAccepted: profileSaved, registrationCompleted: finished },
            `the platform's registration answers, in order: ${registrationCalls.map((call) => `${call.action}:${call.status}`).join(" ") || "none"}`,
          ),
        ],
      },
    };
  } finally {
    await context.close();
  }
});

async function pageTextOf(page: Page, path: string): Promise<{ text: string; finalPath: string }> {
  await page.goto(path);
  await settle(page);
  await page.waitForTimeout(1_500);
  return { text: await page.locator("body").innerText(), finalPath: new URL(page.url()).pathname };
}

// N15: after Emergency Stop every customer page says in plain words that work is stopped, shows no internal code, shows the trial as paused,
// and says how to restart. One-way: a stopped relationship cannot be released by the pack, so this needs a fresh customer (B on a fresh run).
acceptanceStep("S54", { covers: ["WC220-R054", "WC220-R015"], timeoutMs: 480_000 }, async ({ customer, run }) => {
  const { page } = await customer("B");
  await page.setViewportSize(LAPTOP);
  if (run.value("stoppedB") !== undefined) {
    throw new NotCovered("customer B was stopped by an earlier run of this step, and Emergency Stop cannot be undone by the pack; create fresh synthetic customers");
  }
  let relationship = run.value("relationshipIdB");
  if (relationship === undefined) {
    if ((await existingRelationshipId(page)) !== undefined) {
      throw new NotCovered("customer B already has a relationship, so it is not fresh; Emergency Stop is one-way and needs a customer that has never been used");
    }
    relationship = (await startTrial(page, run.agent.offer)).relationshipId;
    run.setValue("relationshipIdB", relationship);
  }
  requireNativeSwitch(await readOutputs(run, page, relationship));
  await openNativePage(page, relationship);
  const stop = page.getByRole("button", { name: /stop all agent work now/i });
  await stop.waitFor({ state: "visible", timeout: 30_000 });
  await stop.click();
  await page.getByText(/emergency stop confirmed/i).first().waitFor({ timeout: 30_000 });
  run.setValue("stoppedB", "1");

  const customerPages = ["/marketplace", "/professionals/mine", `/relationships/${relationship}`, `/relationships/${relationship}/native`, "/alerts", "/settings", "/profile", "/billing"];
  const withCodes: string[] = [];
  const read: Record<string, { text: string; finalPath: string }> = {};
  for (const path of customerPages) {
    const answer = await pageTextOf(page, path);
    if (path.endsWith("/native")) {
      await openConversationPanel(page);
      answer.text = await page.locator("body").innerText();
    }
    read[path] = answer;
    const code = INTERNAL_CODE.exec(answer.text)?.[0];
    if (code !== undefined) {
      withCodes.push(`${path} shows ${code}`);
    }
  }
  const card = read["/professionals/mine"].text;
  const workspace = read[`/relationships/${relationship}/native`].text;
  const relationshipPage = read[`/relationships/${relationship}`];
  await pageTextOf(page, "/professionals/mine");
  const cardChip = ((await page.locator(".nt-offer-chip.paused").first().innerText().catch(() => "")) ?? "").trim();
  await pageTextOf(page, `/relationships/${relationship}/native`);
  const trialLine = ((await page.locator(".nt-trialchip").first().innerText().catch(() => "")) ?? "").trim();
  const stopControlLeft = await page.getByRole("button", { name: /stop all agent work now/i }).count();
  const restartShown = /restart/iu.test(workspace) && (await page.locator('.nt-stopped a[href^="mailto:"]').count()) > 0;
  const saysStopped = (text: string) => /work is stopped/iu.test(text);
  const contradiction = /days? left[^\n]*\bactive\b|\bactive\b[^\n]*days? left/iu.test(relationshipPage.text);
  await page.screenshot({ path: `${run.out}/s54-stopped-workspace.png` }).catch(() => undefined);
  const state = pick((await run.platform(page, `/api/relationships/${relationship}/workbench/`)).json, ["phase", "lifecycleState", "state", "status"]);
  return {
    reached: "L5",
    readings: {
      "S54-C1": [
        reading(
          "W1",
          { noInternalCodeOnAnyCustomerPage: true, cardSaysStopped: true, workspaceSaysStopped: true, relationshipPageSaysStopped: true, trialLineSaysPaused: true, stopControlReplaced: true, restartPathShown: true },
          {
            noInternalCodeOnAnyCustomerPage: withCodes.length === 0,
            cardSaysStopped: saysStopped(card) && /paused/iu.test(cardChip),
            workspaceSaysStopped: saysStopped(workspace),
            relationshipPageSaysStopped: saysStopped(relationshipPage.text) && !contradiction,
            trialLineSaysPaused: /paused/iu.test(trialLine),
            stopControlReplaced: stopControlLeft === 0,
            restartPathShown: restartShown,
          },
          `codes on screen: ${withCodes.join("; ") || "none"}; the card's trial chip read "${cardChip}", the workspace's trial line "${trialLine}"; the relationship page ended at ${relationshipPage.finalPath}; the stop control was offered ${stopControlLeft} time(s) after the stop`,
        ),
        state === undefined
          ? unreadable("W2", "the workbench route did not expose the relationship state needed to witness the stop")
          : reading("W2", { platformStateIsStopped: true }, { platformStateIsStopped: /stop|pause|halt/iu.test(String(state)) }, `the platform reports the relationship state ${String(state)}`),
      ],
    },
  };
});
