// Implements: validation/acceptance/plans/slice-8-ai-native-trial.v1.yaml steps S40 to S45 (journey steps N1 to N6)
// Implements: work-contracts/WC-220-ai-native-trial.md WC220-R031, R036, R056, R059, R061, R062, R064 (gap G4, task T13)
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import { existsSync } from "node:fs";
import { join } from "node:path";
import type { Page } from "@playwright/test";
import { reading } from "../lib/claim.ts";
import { BlockedByFlag, NotCovered } from "../lib/step.ts";
import { acceptanceStep, requirePassed } from "./support/acceptance.ts";
import {
  COMPLETION_LINE,
  END_HIRE_SWITCH,
  FIRST_MESSAGE,
  RECONCILE_ERROR,
  SECOND_MESSAGE,
  SWITCH_OWNER,
  UI_SWITCH,
  converse,
  normalise,
  openNativePage,
  overlaps,
  readOutputs,
  readTimeline,
  readTrialStatus,
  relationshipOf,
  requireNativeUi,
} from "./support/native.ts";
import type { Box } from "./support/native.ts";
import { appears, settle } from "./support/ui.ts";

const DESKTOP = { width: 1365, height: 900 };
const PHONE = { width: 390, height: 844 };
const FOUNDER_SESSION = "session-founder.json";

async function boxOf(page: Page, selector: string): Promise<Box | undefined> {
  const found = await page.locator(selector).first().boundingBox();
  return found ?? undefined;
}

// N1: the marketplace card is wide, shows the four outcome tiles and the business-name logo.
acceptanceStep("S40", { covers: ["WC220-R063", "WC220-R064"] }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const relationship = await relationshipOf(page, run);
  const outputs = await readOutputs(run, page, relationship);
  requireNativeUi(outputs);
  await page.setViewportSize(DESKTOP);
  await page.goto("/marketplace");
  await settle(page);
  const card = page.locator("li.marketplace-offer .nt-offer").filter({ hasText: run.agent.offer }).first();
  const shown = await appears(card, 45_000);
  const width = shown ? Math.round((await card.boundingBox())?.width ?? 0) : 0;
  const tiles = shown ? await card.locator(".nt-tile").count() : 0;
  const logo = shown ? card.locator(".nt-sphere-card").first() : undefined;
  const logoText = logo === undefined ? "" : ((await logo.innerText().catch(() => "")) ?? "").trim();
  const heading = shown ? ((await card.locator("h2").first().innerText()) ?? "").trim() : "";
  await page.screenshot({ path: `${run.out}/s40-marketplace-card.png`, fullPage: false }).catch(() => undefined);
  return {
    reached: "L1",
    readings: {
      "S40-C1": [
        reading(
          "W1",
          { cardShown: true, wideAtLeast960: true, outcomeTiles: 4, businessNameLogo: true },
          { cardShown: shown, wideAtLeast960: width >= 960, outcomeTiles: tiles, businessNameLogo: logoText !== "" && logoText === heading },
          `the marketplace card at a ${DESKTOP.width} wide viewport is ${width}px wide with ${tiles} outcome tile(s) and the logo reads "${logoText.slice(0, 40)}"`,
        ),
        reading(
          "W2",
          { switchOn: true, puzzleDeclared: true },
          { switchOn: outputs.switchOn, puzzleDeclared: outputs.puzzleDeclared },
          `the platform confirms ${UI_SWITCH} is on and the agent declares the puzzle, the two conditions for this card`,
        ),
      ],
    },
  };
});

// N2: the My agents card shows the trial chips and the "We are here" tag does not overlap the step title.
acceptanceStep("S41", { covers: ["WC220-R031", "WC220-R064"] }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const relationship = await relationshipOf(page, run);
  requireNativeUi(await readOutputs(run, page, relationship));
  const status = await readTrialStatus(run, page, relationship);
  if (!status.switchOn) {
    throw new BlockedByFlag(`Founder switch ${END_HIRE_SWITCH} is off, so the trial chips have no billing days to show ${SWITCH_OWNER}`);
  }
  const overlapAt: Record<string, boolean | string> = {};
  let chips: string[] = [];
  for (const [name, viewport] of [["desktop", DESKTOP], ["phone", PHONE]] as const) {
    await page.setViewportSize(viewport);
    await page.goto("/professionals/mine");
    await settle(page);
    const card = page.locator(`[data-relationship-id="${relationship}"] .nt-offer`).first();
    if (!(await appears(card, 45_000))) {
      overlapAt[name] = "card not shown";
      continue;
    }
    if (name === "desktop") {
      chips = (await card.locator(".nt-offer-chip").allInnerTexts()).map((chip) => chip.trim());
    }
    const tag = await boxOf(page, `[data-relationship-id="${relationship}"] .nt-phases li.now .nt-here`);
    const title = await boxOf(page, `[data-relationship-id="${relationship}"] .nt-phases li.now b`);
    overlapAt[name] = tag === undefined || title === undefined ? "tag or title not drawn" : !overlaps(tag, title);
    await page.screenshot({ path: `${run.out}/s41-my-agents-${name}.png` }).catch(() => undefined);
  }
  const daysShown = status.daysLeft === undefined || status.daysLeft <= 1 ? true : (chips[1] ?? "").includes(String(status.daysLeft));
  return {
    reached: "L1",
    readings: {
      "S41-C1": [
        reading(
          "W1",
          { trialChips: 2, daysLeftOnChip: true, tagClearOfTitleDesktop: true, tagClearOfTitlePhone: true },
          { trialChips: chips.filter((chip) => chip !== "").length, daysLeftOnChip: daysShown, tagClearOfTitleDesktop: overlapAt.desktop, tagClearOfTitlePhone: overlapAt.phone },
          `chips read: ${chips.join(" | ").slice(0, 120)}; the We are here tag and the step title boxes were compared at ${DESKTOP.width} and ${PHONE.width} wide`,
        ),
        reading("W2", { trialActive: true, daysLeftKnown: true }, { trialActive: status.active, daysLeftKnown: status.daysLeft !== undefined }, `billing's trial status gives the days left (${status.daysLeft ?? "none"}) the chip shows`),
      ],
    },
  };
});

// N3: the AI Native Conversation page draws the puzzle box at its full size, or a start prompt when no puzzle is declared.
acceptanceStep("S42", { covers: ["WC220-R059", "WC220-R061"] }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const relationship = await relationshipOf(page, run);
  const outputs = await readOutputs(run, page, relationship);
  if (outputs.status !== 200 || !outputs.switchOn) {
    requireNativeUi(outputs);
  }
  await page.setViewportSize(DESKTOP);
  if (!outputs.puzzleDeclared) {
    // No puzzle is declared: the entry is hidden and the delivered relationship page is the place to be, so the start prompt is the conversation's own.
    await page.goto(`/relationships/${relationship}`);
    await settle(page);
    const prompt = await appears(page.locator("#persistent-conversation textarea, button.conversation-launcher").first(), 30_000);
    return {
      reached: "L1",
      readings: {
        "S42-C1": [
          reading("W1", { startPromptExists: true }, { startPromptExists: prompt }, "with no puzzle declared the conversation offers its start prompt"),
          reading("W2", { puzzleDeclared: false }, { puzzleDeclared: outputs.puzzleDeclared }, "the platform declares no puzzle for this agent"),
        ],
      },
    };
  }
  if (outputs.phase !== "COVER") {
    throw new NotCovered(`the puzzle is already ${outputs.phase ?? "unreadable"}, so its cover cannot be measured on this customer; run the journey with a fresh synthetic customer`);
  }
  await openNativePage(page, relationship);
  const box = page.locator(".nt-box").first();
  const drawn = await appears(box, 30_000);
  // The cover animates in; measure after it has settled.
  await page.waitForTimeout(2_000);
  const size = drawn ? await box.boundingBox() : null;
  await page.screenshot({ path: `${run.out}/s42-puzzle-box.png` }).catch(() => undefined);
  return {
    reached: "L1",
    readings: {
      "S42-C1": [
        reading(
          "W1",
          { boxVisible: true, atLeast480x300: true },
          { boxVisible: drawn, atLeast480x300: size !== null && size.width >= 480 && size.height >= 300 },
          `the puzzle box measures ${Math.round(size?.width ?? 0)}x${Math.round(size?.height ?? 0)} at a ${DESKTOP.width} wide viewport`,
        ),
        reading("W2", { puzzleDeclared: true, phase: "COVER" }, { puzzleDeclared: outputs.puzzleDeclared, phase: outputs.phase }, "the platform declares the puzzle as a cover, the state that shows the box"),
      ],
    },
  };
});

// N4: the first message is understood: no reconcile error, a reply that is not the completion line, and the puzzle is drawn within 20 seconds.
acceptanceStep("S43", { covers: ["WC220-R040", "WC220-R061", "WC220-R062"] }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const relationship = await relationshipOf(page, run);
  requireNativeUi(await readOutputs(run, page, relationship));
  await page.setViewportSize(DESKTOP);
  await openNativePage(page, relationship);
  const exchange = await converse(page, FIRST_MESSAGE);
  const drawn = await appears(page.locator("[data-piece], .nt-svg, .nt-box").first(), 20_000);
  const pieceCount = await page.locator("[data-piece]").count();
  await page.screenshot({ path: `${run.out}/s43-first-message.png` }).catch(() => undefined);
  // The platform's board fills as the reader's facts land; poll for the same 20 seconds.
  let outputs = await readOutputs(run, page, relationship);
  for (let attempt = 0; attempt < 10 && outputs.filledPieces === 0; attempt += 1) {
    await page.waitForTimeout(2_000);
    outputs = await readOutputs(run, page, relationship);
  }
  const turns = await readTimeline(run, page, relationship);
  const customerTurn = turns.some((turn) => turn.actor === "CUSTOMER" && turn.text.includes(FIRST_MESSAGE));
  const lastReply = [...turns].reverse().find((turn) => turn.actor === "PROFESSIONAL")?.text ?? "";
  return {
    reached: "L3",
    readings: {
      "S43-C1": [
        reading(
          "W1",
          { noReconcileError: true, replyShown: true, replyIsNotCompletionLine: true, puzzleOrBoxDrawnWithin20s: true },
          {
            noReconcileError: !RECONCILE_ERROR.test(exchange.errorText),
            replyShown: exchange.reply !== "",
            replyIsNotCompletionLine: !COMPLETION_LINE.test(exchange.reply),
            puzzleOrBoxDrawnWithin20s: drawn,
          },
          `the reply came ${exchange.seconds}s after Send and began: "${exchange.reply.slice(0, 80)}"; ${pieceCount} jigsaw piece(s) drawn`,
        ),
        reading(
          "W2",
          { customerTurnStored: true, replyStored: true, replyIsNotCompletionLine: true, pieceFilled: true },
          { customerTurnStored: customerTurn, replyStored: lastReply !== "", replyIsNotCompletionLine: !COMPLETION_LINE.test(lastReply), pieceFilled: outputs.filledPieces > 0 },
          `the platform holds the turn and its reply, and the puzzle has ${outputs.filledPieces} filled piece(s) of ${outputs.pieces}`,
        ),
      ],
    },
  };
});

// N5: a second, different message gets a different reply.
acceptanceStep("S44", { covers: ["WC220-R040", "WC220-R062"] }, async ({ customer, run }) => {
  requirePassed(run, "S43");
  const { page } = await customer("A");
  const relationship = await relationshipOf(page, run);
  requireNativeUi(await readOutputs(run, page, relationship));
  const before = await readOutputs(run, page, relationship);
  await page.setViewportSize(DESKTOP);
  await openNativePage(page, relationship);
  const exchange = await converse(page, SECOND_MESSAGE);
  if (exchange.repliesBefore === 0) {
    throw new NotCovered("the conversation shows no earlier reply to compare with");
  }
  await page.screenshot({ path: `${run.out}/s44-second-message.png` }).catch(() => undefined);
  const after = await readOutputs(run, page, relationship);
  const replies = (await readTimeline(run, page, relationship)).filter((turn) => turn.actor === "PROFESSIONAL");
  const [previous, latest] = [replies.at(-2)?.text ?? "", replies.at(-1)?.text ?? ""];
  return {
    reached: "L3",
    readings: {
      "S44-C1": [
        reading(
          "W1",
          { replyShown: true, differsFromPrevious: true, noReconcileError: true },
          { replyShown: exchange.reply !== "", differsFromPrevious: normalise(exchange.reply) !== normalise(exchange.previousReply), noReconcileError: !RECONCILE_ERROR.test(exchange.errorText) },
          `the second reply came ${exchange.seconds}s after Send and began: "${exchange.reply.slice(0, 80)}"`,
        ),
        reading(
          "W2",
          { twoRepliesStored: true, differ: true, piecesKept: true },
          { twoRepliesStored: previous !== "" && latest !== "", differ: normalise(previous) !== normalise(latest), piecesKept: after.filledPieces >= before.filledPieces },
          `the platform stored both replies and the puzzle holds ${after.filledPieces} filled piece(s), from ${before.filledPieces}`,
        ),
      ],
    },
  };
});

// N6: a Founder session sees Feature switches and Trial economics and no customer entries. The harness holds no Founder sign-in of its own,
// so the Founder places a signed-in storage state next to the run's private sign-in files; without it the step says so and passes nothing.
acceptanceStep("S45", { covers: ["WC220-R036", "WC220-R056"] }, async ({ browser, run }) => {
  const sessionFile = join(run.privateDir, FOUNDER_SESSION);
  if (!existsSync(sessionFile)) {
    throw new BlockedByFlag(`no Founder session is available to the harness: put a signed-in Playwright storage state at ${FOUNDER_SESSION} in the harness private folder (owner: Founder)`);
  }
  // The Founder's pages carry real configuration, so this context is not network-logged or guarded as a synthetic customer is.
  const context = await browser.newContext({ baseURL: run.profile.origins.web, storageState: sessionFile, viewport: DESKTOP });
  try {
    await run.correlate(context);
    const page = await context.newPage();
    await page.goto("/founder");
    await settle(page);
    if (new URL(page.url()).pathname.startsWith("/login") || page.url().includes("/api/auth")) {
      throw new BlockedByFlag(`the Founder session in ${FOUNDER_SESSION} has expired (owner: Founder)`);
    }
    const links = page.locator("nav a");
    const hrefs = await links.evaluateAll((anchors) => anchors.map((anchor) => anchor.getAttribute("href") ?? ""));
    const switches = page.locator('nav a[href="/founder/switches"]').first();
    const trials = page.locator('nav a[href="/founder/trials"]').first();
    const labels = {
      featureSwitches: /feature switches/iu.test(await switches.innerText().catch(() => "")),
      trialEconomics: /trial economics/iu.test(await trials.innerText().catch(() => "")),
    };
    await page.locator("nav").filter({ has: switches }).first().screenshot({ path: `${run.out}/s45-founder-menu.png` }).catch(() => undefined);
    const roles = await run.platform(page, "/api/platform/access/me/roles");
    const founder = (roles.json as { founder?: boolean } | undefined)?.founder === true;
    return {
      reached: "L1",
      readings: {
        "S45-C1": [
          reading(
            "W1",
            { featureSwitches: true, trialEconomics: true, myAgents: false, marketplace: false },
            { ...labels, myAgents: hrefs.includes("/professionals/mine"), marketplace: hrefs.includes("/marketplace") },
            "the Founder menu lists Feature switches and Trial economics and no customer entry",
          ),
          reading("W2", { founder: true }, { founder }, "the platform confirms the session holds the Founder grant"),
        ],
      },
    };
  } finally {
    await context.close();
  }
});
