// Implements: validation/acceptance/plans/slice-8-ai-native-trial.v1.yaml steps S46 (N7), S47 (N8), S48 (N9)
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows C-01, C-02 (S46), K-01, G-11, G-14 (S47), S-02, G-06, G-13 (S48)
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)
import type { Locator } from "@playwright/test";
import { reading, unreadable } from "../lib/claim.ts";
import { acceptanceStep } from "./support/acceptance.ts";
import { imeEnter, openConversationPanel, openGuide, sendOwn, sendToGuide, watchSends } from "./support/dock.ts";
import type { SentMessage } from "./support/dock.ts";
import { SEND_FAILURE_TEXT, SPECIAL_MESSAGES } from "./support/measure.ts";
import { openWorkspace, readTimeline } from "./support/native.ts";
import { settle } from "./support/ui.ts";

const DESKTOP_SHORT = { width: 1365, height: 768 };
const PHONE = { width: 390, height: 844 };

// N7: a message with a plus, an ampersand, quotes, angle brackets, a tab, Hindi, Marathi or an emoji is sent and answered like any other.
// Before WC-221 every one of these was refused with "temporarily unavailable" (the mandate digest differed between the two services).
acceptanceStep("S46", { covers: ["WC220-R040", "WC220-R062"], timeoutMs: 1_500_000 }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const { relationship } = await openWorkspace(page, run, { width: 1365, height: 900 });
  const repliesBefore = (await readTimeline(run, page, relationship)).filter((turn) => turn.actor === "PROFESSIONAL").length;
  const sent: SentMessage[] = [];
  for (const text of SPECIAL_MESSAGES) {
    sent.push(await sendOwn(page, text, "button"));
    // One at a time, with a short pause, as a person types.
    await page.waitForTimeout(1_500);
  }
  await page.screenshot({ path: `${run.out}/s46-special-characters.png` }).catch(() => undefined);
  const turns = await readTimeline(run, page, relationship);
  const stored = SPECIAL_MESSAGES.filter((text) => turns.some((turn) => turn.actor === "CUSTOMER" && turn.text === text.trim()));
  const repliesAfter = turns.filter((turn) => turn.actor === "PROFESSIONAL").length;
  const statuses = sent.map((message) => message.status).join(",");
  const refused = sent.filter((message) => !message.accepted).map((message) => JSON.stringify(message.text));
  const silent = sent.filter((message) => message.accepted && !message.replyArrived).map((message) => JSON.stringify(message.text));
  return {
    reached: "L3",
    readings: {
      "S46-C1": [
        reading(
          "W1",
          { everyOwnPostAccepted: true, everyReplyArrived: true, noUnavailableText: true },
          {
            everyOwnPostAccepted: sent.every((message) => message.accepted),
            everyReplyArrived: sent.every((message) => message.replyArrived && message.reply !== ""),
            noUnavailableText: sent.every((message) => !SEND_FAILURE_TEXT.test(message.errorText)),
          },
          `each message's own POST answered ${statuses}; refused: ${refused.join(" ") || "none"}; accepted with no reply: ${silent.join(" ") || "none"}`,
        ),
        reading(
          "W2",
          { everyTextStoredVerbatim: true, aReplyStoredForEach: true },
          { everyTextStoredVerbatim: stored.length === SPECIAL_MESSAGES.length, aReplyStoredForEach: repliesAfter - repliesBefore >= SPECIAL_MESSAGES.length },
          `the platform holds ${stored.length} of ${SPECIAL_MESSAGES.length} customer turns word for word and ${repliesAfter - repliesBefore} new replies`,
        ),
      ],
    },
  };
});

interface KeyFinding {
  enterSends: boolean;
  shiftEnterAddsLine: boolean;
  altEnterAddsLine: boolean;
  noSendWhileComposing: boolean;
}

// N8: Enter sends; Shift+Enter and Alt+Enter add a line; no send while an input method editor is composing. The same for the Guide.
acceptanceStep("S47", { covers: ["WC220-R063", "WC220-R061"], timeoutMs: 900_000 }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const { relationship } = await openWorkspace(page, run, { width: 1365, height: 900 });
  const watch = watchSends(page);
  const holds = async (box: Locator, prefix: string) => {
    const sendsBefore = watch.sends.length;
    await box.fill(`${prefix} shift one`);
    await box.press("Shift+Enter");
    await box.pressSequentially(`${prefix} shift two`);
    const shift = (await box.inputValue()).includes("\n");
    await box.fill(`${prefix} alt one`);
    await box.press("Alt+Enter");
    await box.pressSequentially(`${prefix} alt two`);
    const alt = (await box.inputValue()).includes("\n");
    await box.fill(`${prefix} ime word`);
    await imeEnter(box);
    const kept = (await box.inputValue()) === `${prefix} ime word`;
    // A send would have posted within a second; the network, not the screen, says whether one did.
    await page.waitForTimeout(1_500);
    const quiet = watch.sends.length === sendsBefore;
    return { shiftEnterAddsLine: shift && quiet, altEnterAddsLine: alt && quiet, noSendWhileComposing: kept && quiet };
  };

  // The conversation's box, on the workspace page.
  const box = await openConversationPanel(page);
  const first = await holds(box, "conv");
  const enterText = "keyboard check sent with the Enter key";
  const entered = await sendOwn(page, enterText, "enter");
  const conversation: KeyFinding = { enterSends: entered.accepted && entered.replyArrived && (await box.inputValue()) === "", ...first };

  // The Guide's box, on My agents.
  await page.goto("/professionals/mine");
  await settle(page);
  const guideBox = await openGuide(page);
  const second = await holds(guideBox, "guide");
  const guideText = "How can I interview an agent before I hire one?";
  const guideSent = await sendToGuide(page, guideText, "enter");
  const guide: KeyFinding = { enterSends: guideSent.status >= 200 && guideSent.status < 300 && guideSent.replyArrived && (await guideBox.inputValue()) === "", ...second };
  watch.stop();
  await page.screenshot({ path: `${run.out}/s47-guide-keyboard.png` }).catch(() => undefined);

  const unsent = ["conv shift", "conv alt", "conv ime", "guide shift", "guide alt", "guide ime"];
  const turns = await readTimeline(run, page, relationship);
  const portal = await run.platform(page, "/api/interactions/portal?limit=100");
  const portalItems = (portal.json as { items?: Array<{ actor?: string; content?: Array<{ text?: string }> }> } | undefined)?.items;
  const customerTexts = [...turns.filter((turn) => turn.actor === "CUSTOMER").map((turn) => turn.text), ...(portalItems ?? []).filter((item) => item.actor === "CUSTOMER").map((item) => (item.content ?? []).map((block) => block.text ?? "").join("\n"))];
  const unsentStored = unsent.filter((fragment) => customerTexts.some((text) => text.includes(fragment)));
  const enterStored = turns.some((turn) => turn.actor === "CUSTOMER" && turn.text === enterText);
  const guideStored = (portalItems ?? []).some((item) => item.actor === "CUSTOMER" && (item.content ?? []).some((block) => block.text === guideText));
  return {
    reached: "L3",
    readings: {
      "S47-C1": [
        reading(
          "W1",
          { conversation: { enterSends: true, shiftEnterAddsLine: true, altEnterAddsLine: true, noSendWhileComposing: true }, guide: { enterSends: true, shiftEnterAddsLine: true, altEnterAddsLine: true, noSendWhileComposing: true } },
          { conversation, guide },
          `the conversation box and the Guide box were driven with Enter, Shift+Enter, Alt+Enter and a composing Enter; sends the network saw in between: ${watch.sends.length}`,
        ),
        portalItems === undefined
          ? unreadable("W2", `the Guide's stored timeline could not be read (HTTP ${portal.status})`)
          : reading(
              "W2",
              { enterMessageStored: true, guideQuestionStored: true, linesNeverSent: true },
              { enterMessageStored: enterStored, guideQuestionStored: guideStored, linesNeverSent: unsentStored.length === 0 },
              `the platform holds the Enter message ${enterStored ? "once or more" : "not at all"}; fragments of lines that must not have been sent and were stored: ${unsentStored.join(", ") || "none"}`,
            ),
      ],
    },
  };
});

// N9: the dock stays inside the visible area. On a laptop the page does not grow and the composer stays in view; on a phone the
// conversation is a bottom sheet over a page that does not scroll.
acceptanceStep("S48", { covers: ["WC220-R063", "WC220-R061"], timeoutMs: 900_000 }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const { relationship } = await openWorkspace(page, run, DESKTOP_SHORT);
  const customerTurns = async () => (await readTimeline(run, page, relationship)).filter((turn) => turn.actor === "CUSTOMER").length;
  // Six messages make the list longer than the pane; earlier steps usually left them, and any missing ones are sent here.
  for (let sent = await customerTurns(), n = 1; sent < 6 && n <= 6; n += 1) {
    await sendOwn(page, `note number ${n} about our business, plain words only`, "enter");
    sent = await customerTurns();
  }
  const turnsStored = await customerTurns();
  await openWorkspace(page, run, DESKTOP_SHORT);
  await openConversationPanel(page);
  await page.waitForTimeout(1_500);
  const measure = () =>
    page.evaluate(() => {
      const dock = document.querySelector("#persistent-conversation")?.getBoundingClientRect();
      const composer = document.querySelector("#persistent-conversation textarea")?.getBoundingClientRect();
      const heading = document.querySelector("#persistent-conversation .conversation-heading")?.getBoundingClientRect();
      return {
        viewport: window.innerHeight,
        documentHeight: document.documentElement.scrollHeight,
        dockBottom: dock?.bottom,
        composerBottom: composer?.bottom,
        headingTop: heading?.top,
        headingBottom: heading?.bottom,
      };
    });
  // Everything is scrolled to its end first: a pane that grows or loses its header shows it only after it has scrolled.
  await page.evaluate(() => {
    const list = document.querySelector("#persistent-conversation .conversation-timeline");
    if (list) {
      list.scrollTop = list.scrollHeight;
    }
    window.scrollTo(0, document.documentElement.scrollHeight);
  });
  await page.waitForTimeout(500);
  const open = await measure();
  await page.getByRole("button", { name: "Close conversation", exact: true }).first().click();
  await page.waitForTimeout(800);
  const closed = await measure();
  await openConversationPanel(page);
  const desktop = {
    // The board reflows to the narrower column beside the dock and can need a few pixels more; the dock itself must add nothing.
    // The page's own content (the board and its footer, now with the trial line) may need more than the window at the narrower column; the dock
    // itself is measured by where it ends, so the allowance here is for that content and not for the dock.
    pageDoesNotGrowBecauseOfDock: open.documentHeight <= closed.documentHeight + 60,
    composerInsideViewport: open.composerBottom !== undefined && open.composerBottom <= open.viewport + 1,
    paneHeaderVisible: open.headingTop !== undefined && open.headingTop >= -1 && (open.headingBottom ?? 0) > 0,
    dockEndsInsideViewport: open.dockBottom !== undefined && open.dockBottom <= open.viewport + 1,
  };
  await page.screenshot({ path: `${run.out}/s48-dock-desktop.png` }).catch(() => undefined);

  await page.setViewportSize(PHONE);
  await page.goto(`/relationships/${relationship}/native`);
  await settle(page);
  await page.locator(".nt-page").first().waitFor({ state: "visible", timeout: 45_000 });
  await page.getByRole("button", { name: "Close conversation", exact: true }).first().click({ timeout: 3_000 }).catch(() => undefined);
  await page.waitForTimeout(500);
  await openConversationPanel(page);
  await page.waitForTimeout(1_000);
  const sheet = await page.evaluate(() => {
    const dock = document.querySelector("#persistent-conversation") as HTMLElement | null;
    const composer = document.querySelector("#persistent-conversation textarea")?.getBoundingClientRect();
    const before = window.scrollY;
    window.scrollBy(0, 400);
    const after = window.scrollY;
    const locked = [document.documentElement, document.body].some((element) => getComputedStyle(element).overflow === "hidden");
    return {
      position: dock ? getComputedStyle(dock).position : "",
      isOpen: dock?.getAttribute("data-open") === "true",
      composerTop: composer?.top,
      composerBottom: composer?.bottom,
      viewport: window.innerHeight,
      pageBehindFixed: locked && after === before,
    };
  });
  await page.screenshot({ path: `${run.out}/s48-dock-phone.png` }).catch(() => undefined);
  const phone = {
    isBottomSheet: sheet.isOpen && sheet.position === "fixed",
    composerInsideViewport: sheet.composerTop !== undefined && sheet.composerTop >= 0 && (sheet.composerBottom ?? Number.POSITIVE_INFINITY) <= sheet.viewport + 1,
    pageBehindDoesNotScroll: sheet.pageBehindFixed,
  };
  return {
    reached: "L1",
    readings: {
      "S48-C1": [
        reading(
          "W1",
          {
            desktop: { pageDoesNotGrowBecauseOfDock: true, composerInsideViewport: true, paneHeaderVisible: true, dockEndsInsideViewport: true },
            phone: { isBottomSheet: true, composerInsideViewport: true, pageBehindDoesNotScroll: true },
          },
          { desktop, phone },
          `at ${DESKTOP_SHORT.width}x${DESKTOP_SHORT.height}: document ${open.documentHeight}px open and ${closed.documentHeight}px closed, composer bottom ${Math.round(open.composerBottom ?? -1)}, pane header top ${Math.round(open.headingTop ?? -1)}; at ${PHONE.width}x${PHONE.height}: dock is ${sheet.position}, composer ${Math.round(sheet.composerTop ?? -1)} to ${Math.round(sheet.composerBottom ?? -1)}`,
        ),
        reading("W2", { sixCustomerTurnsStored: true }, { sixCustomerTurnsStored: turnsStored >= 6 }, `the platform holds ${turnsStored} customer turn(s) in this conversation, so the layout was measured with a list longer than the pane`),
      ],
    },
  };
});
