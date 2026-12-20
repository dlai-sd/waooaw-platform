// Implements: validation/acceptance/plans/slice-8-ai-native-trial.v1.yaml steps S49 (N10), S50 (N11), S51 (N12), S52 (N13)
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md rows J-01, E-01, G-07 (S49), J-02, J-03, G-08, G-09 (S50),
//   G-02, G-25, G-03 (S51), J-06, J-07, G-04, G-10 (S52)
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)
import { reading } from "../lib/claim.ts";
import { NotCovered } from "../lib/step.ts";
import { acceptanceStep } from "./support/acceptance.ts";
import { openConversationPanel, sendOwn, sendThrough } from "./support/dock.ts";
import { hueOf, isGreen, isWarm } from "./support/measure.ts";
import {
  FIRST_MESSAGE,
  RICH_MESSAGE,
  awaitBoardTile,
  awaitTile,
  boardBoxes,
  converse,
  isConfirmedState,
  isFoundState,
  normalise,
  openNativePage,
  openWorkspace,
  overlaps,
  pointAtTile,
  readOutputs,
  requireOpenInduction,
  requirePuzzleOpen,
  tileName,
} from "./support/native.ts";
import type { Box } from "./support/native.ts";

const DESKTOP_SHORT = { width: 1365, height: 768 };
const DESKTOP_TALL = { width: 1365, height: 900 };
const PHONE = { width: 390, height: 844 };

// N10: the board comes first on a laptop (nothing above it, all of it and its footer on one screen) and a phone shows one category at a time.
acceptanceStep("S49", { covers: ["WC220-R061", "WC220-R063"] }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const { relationship, outputs } = await openWorkspace(page, run, DESKTOP_SHORT);
  requirePuzzleOpen(outputs);
  // The panel and the first paint settle before anything is measured.
  await page.waitForTimeout(2_500);
  await page.evaluate(() => window.scrollTo(0, 0));
  const desktop = await boardBoxes(page);
  const factsAboveBoard = await page.evaluate(() => {
    const top = document.querySelector("svg.nt-svg")?.getBoundingClientRect().top ?? 0;
    return Array.from(document.querySelectorAll("h1, h2, h3, h4, p, b, strong")).filter((element) => /what i can see now/iu.test(element.textContent ?? "") && element.getBoundingClientRect().top < top).length;
  });
  await page.screenshot({ path: `${run.out}/s49-board-desktop.png` }).catch(() => undefined);
  const board = desktop.board;
  const desktopLooks = {
    boardTopWithin200: board !== undefined && board.y <= 200,
    noBreadcrumb: desktop.breadcrumbs === 0,
    noWhatICanSeeNowAboveBoard: factsAboveBoard === 0,
    wholeBoardAndFooterInViewport: board !== undefined && board.y + board.height <= desktop.viewport.height + 1 && (desktop.below === undefined || desktop.below.y + desktop.below.height <= desktop.viewport.height + 1),
  };

  await page.setViewportSize(PHONE);
  await openNativePage(page, relationship);
  await page.waitForTimeout(2_500);
  const phone = await boardBoxes(page);
  await page.screenshot({ path: `${run.out}/s49-board-phone.png` }).catch(() => undefined);
  const categoryOf = new Map(outputs.tiles.map((tile) => [tile.id, tile.categoryId]));
  const drawnCategories = new Set(phone.tiles.map((tile) => categoryOf.get(tile.id)));
  const phoneLooks = {
    groupRowShown: phone.groups !== undefined && phone.groups.width > 0,
    oneCategoryAtATime: phone.pressedGroups === 1 && phone.tiles.length > 0 && phone.tiles.length < desktop.tiles.length,
  };
  return {
    reached: "L1",
    readings: {
      "S49-C1": [
        reading(
          "W1",
          { desktop: { boardTopWithin200: true, noBreadcrumb: true, noWhatICanSeeNowAboveBoard: true, wholeBoardAndFooterInViewport: true }, phone: { groupRowShown: true, oneCategoryAtATime: true } },
          { desktop: desktopLooks, phone: phoneLooks },
          `at ${DESKTOP_SHORT.width}x${DESKTOP_SHORT.height} the board starts at y=${Math.round(board?.y ?? -1)} and ends at y=${Math.round((board?.y ?? 0) + (board?.height ?? 0))}, the footer ends at y=${Math.round((desktop.below?.y ?? 0) + (desktop.below?.height ?? 0))}; at ${PHONE.width}x${PHONE.height} ${phone.tiles.length} of ${desktop.tiles.length} tiles are drawn with ${phone.pressedGroups} category chosen`,
        ),
        reading(
          "W2",
          { puzzleIsOpen: true, drawnTilesBelongToOneCategory: true },
          { puzzleIsOpen: outputs.phase !== "COVER", drawnTilesBelongToOneCategory: drawnCategories.size === 1 },
          `the platform declares the puzzle ${outputs.phase ?? "unreadable"} with ${outputs.categories.length} categories; the tiles drawn on the phone belong to ${drawnCategories.size} of them`,
        ),
      ],
    },
  };
});

// N11: choosing a tile does not move the board; a chip names the tile in the composer; Escape lets it go; the sent message says which tile
// it was about and the request carries the target.
acceptanceStep("S50", { covers: ["WC220-R013", "WC220-R061"], timeoutMs: 400_000 }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const { outputs } = await openWorkspace(page, run, DESKTOP_SHORT);
  requirePuzzleOpen(outputs);
  const draft = await openConversationPanel(page);
  await page.waitForTimeout(2_000);
  const before = await boardBoxes(page);
  const target = before.tiles.find((tile) => tile.id === "name") ?? before.tiles[0];
  if (target === undefined) {
    throw new NotCovered("the board draws no tile to point at");
  }
  const label = tileName(target);
  const chip = page.locator("#persistent-conversation .composer-chip-label");
  await pointAtTile(page, target.id);
  await chip.first().waitFor({ state: "visible", timeout: 10_000 }).catch(() => undefined);
  await page.waitForTimeout(1_000);
  const pointed = await boardBoxes(page);
  const shift = Math.abs((pointed.board?.y ?? 0) - (before.board?.y ?? 0));
  const chipText = ((await chip.first().textContent().catch(() => "")) ?? "").trim();
  const placeholder = (await draft.getAttribute("placeholder")) ?? "";
  await draft.click();
  await draft.press("Escape");
  await page.waitForTimeout(600);
  const chipGone = (await chip.count()) === 0;
  const dockStaysOpen = await draft.isVisible();
  await pointAtTile(page, target.id);
  await chip.first().waitFor({ state: "visible", timeout: 10_000 });
  const text = target.id === "name" ? "The business name is My Beauty Studio" : `Here is what I can tell you about ${label}`;
  const sent = await sendOwn(page, text, "enter");
  const tag = ((await page.locator('#persistent-conversation article[aria-label="Your message"] .message-pointing').last().textContent().catch(() => "")) ?? "").trim();
  await page.screenshot({ path: `${run.out}/s50-pointing.png` }).catch(() => undefined);
  const point = sent.body?.pointTarget;
  return {
    reached: "L2",
    readings: {
      "S50-C1": [
        reading(
          "W1",
          { boardDidNotMove: true, chipNamesTile: true, placeholderNamesTile: true, escapeClearsChip: true, dockStaysOpen: true, sentMessageShowsPointingTag: true },
          {
            boardDidNotMove: shift <= 2,
            chipNamesTile: normalise(chipText) === normalise(label),
            placeholderNamesTile: normalise(placeholder).includes(normalise(label)),
            escapeClearsChip: chipGone,
            dockStaysOpen,
            sentMessageShowsPointingTag: /pointing at/iu.test(tag) && normalise(tag).includes(normalise(label)),
          },
          `pointing at "${label}" moved the board by ${shift.toFixed(1)}px; the chip read "${chipText}"; the placeholder read "${placeholder.slice(0, 60)}"; the sent message was tagged "${tag.slice(0, 60)}"`,
        ),
        reading(
          "W2",
          { ownSendAccepted: true, requestCarriesPointTarget: true, targetIsTheTile: true },
          { ownSendAccepted: sent.accepted, requestCarriesPointTarget: point?.targetId !== undefined && (point.outputId ?? "") !== "", targetIsTheTile: point?.targetId === target.id },
          `the message's own POST answered ${sent.status} and its body carried pointTarget ${JSON.stringify(point ?? null)} for tile ${target.id}`,
        ),
      ],
    },
  };
});

const OVERLAP_SAMPLE = 3;

// N13: the tiles show their state (found is light orange with the review icon, confirmed is green), carry a watermark icon, hold their text
// apart, and the board shows one thinking indicator while a reply is on its way and none after it.
// This step is declared before S51 on purpose: S51 confirms and clears the found tiles this step needs to see.
acceptanceStep("S52", { covers: ["WC220-R061", "WC220-R063"], timeoutMs: 400_000 }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const { relationship, outputs } = await openWorkspace(page, run, DESKTOP_TALL);
  requireOpenInduction(outputs);
  await page.waitForTimeout(2_500);
  const boxes = await boardBoxes(page);
  const foundDrawn = boxes.tiles.filter((tile) => isFoundState(tile.state));
  const confirmedDrawn = boxes.tiles.filter((tile) => isConfirmedState(tile.state));
  if (foundDrawn.length === 0) {
    throw new NotCovered("no tile is in the found (light orange, review me) state on this customer, so the state look cannot be read; run S43 on a fresh customer first");
  }
  const orangeWrong = foundDrawn.filter((tile) => !(isWarm(hueOf(tile.fill)) && tile.hasReviewIcon));
  const greenWrong = confirmedDrawn.filter((tile) => !(isGreen(hueOf(tile.fill)) && !tile.hasReviewIcon && /in place/iu.test(tile.words.caption)));
  const noMark = boxes.tiles.filter((tile) => !tile.hasWatermark);
  const parts = boxes.tiles.flatMap((tile) => (Object.entries(tile.parts) as Array<[string, Box | undefined]>).flatMap(([part, box]) => (box === undefined ? [] : [{ id: `${tile.id}.${part}`, box }])));
  const touching: string[] = [];
  for (let index = 0; index < parts.length; index += 1) {
    for (let other = index + 1; other < parts.length; other += 1) {
      if (overlaps(parts[index].box, parts[other].box)) {
        touching.push(`${parts[index].id} with ${parts[other].id}`);
      }
    }
  }
  await page.screenshot({ path: `${run.out}/s52-tiles.png` }).catch(() => undefined);

  // The thinking indicator is watched from before the send until after the reply.
  const watched = (async () => {
    const brain = page.locator(".nt-brain").first();
    const seen = await brain.waitFor({ state: "visible", timeout: 90_000 }).then(
      () => true,
      () => false,
    );
    if (!seen) {
      return { seen, thoughtLines: 0, lowestTextOpacity: 1 };
    }
    return { seen, thoughtLines: await page.getByText(/thinking about what this tells me/iu).count(), lowestTextOpacity: Math.min(...(await boardBoxes(page)).tiles.map((tile) => tile.textOpacity)) };
  })();
  const sent = await sendOwn(page, "we also get most of our customers by word of mouth", "enter");
  const thinking = await watched;
  const cleared = await page.locator(".nt-brain").first().waitFor({ state: "detached", timeout: 15_000 }).then(
    () => true,
    () => false,
  );

  const platformFound = outputs.tiles.filter((tile) => isFoundState(tile.state)).map((tile) => tile.id).sort();
  const platformConfirmed = outputs.tiles.filter((tile) => isConfirmedState(tile.state)).map((tile) => tile.id).sort();
  return {
    reached: "L2",
    readings: {
      "S52-C1": [
        reading(
          "W1",
          { foundTilesOrangeWithReviewIcon: true, confirmedTilesGreenInPlace: true, everyTileHasWatermark: true, noTileTextOverlaps: true, thinkingShown: true, oneThoughtLine: true, tileTextStaysReadable: true, thinkingClearedAfterReply: true },
          {
            foundTilesOrangeWithReviewIcon: orangeWrong.length === 0,
            confirmedTilesGreenInPlace: greenWrong.length === 0,
            everyTileHasWatermark: boxes.tiles.length > 0 && noMark.length === 0,
            noTileTextOverlaps: touching.length === 0,
            thinkingShown: thinking.seen,
            oneThoughtLine: thinking.thoughtLines <= 1,
            tileTextStaysReadable: thinking.lowestTextOpacity >= 0.45,
            thinkingClearedAfterReply: sent.replyArrived && cleared,
          },
          `${foundDrawn.length} found and ${confirmedDrawn.length} confirmed tile(s) of ${boxes.tiles.length}; found tiles off-colour or without the icon: ${orangeWrong.map((tile) => `${tile.id} ${tile.fill}`).join("; ") || "none"}; confirmed tiles off: ${greenWrong.map((tile) => `${tile.id} ${tile.fill}`).join("; ") || "none"}; no watermark: ${noMark.map((tile) => tile.id).join(",") || "none"}; touching: ${touching.slice(0, OVERLAP_SAMPLE).join(" | ") || "none"}; thought lines at once: ${thinking.thoughtLines}`,
        ),
        reading(
          "W2",
          { foundTilesMatchPlatform: true, confirmedTilesMatchPlatform: true, ownSendAccepted: true },
          {
            foundTilesMatchPlatform: foundDrawn.map((tile) => tile.id).sort().join(",") === platformFound.join(","),
            confirmedTilesMatchPlatform: confirmedDrawn.map((tile) => tile.id).sort().join(",") === platformConfirmed.join(","),
            ownSendAccepted: sent.accepted,
          },
          `the platform declares ${platformFound.length} found and ${platformConfirmed.length} confirmed tile(s) for ${relationship.slice(0, 8)}, and the board draws the same; the thinking message's own POST answered ${sent.status}`,
        ),
      ],
    },
  };
});

// N12: a customer confirms what the agent found. Pointing at a found tile and saying yes makes it green and keeps its value; a no clears it;
// the Yes chip does what the typed yes does.
acceptanceStep("S51", { covers: ["WC220-R062", "WC220-R020"], timeoutMs: 900_000 }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const { relationship, outputs: opened } = await openWorkspace(page, run, DESKTOP_TALL);
  requireOpenInduction(opened);
  await openConversationPanel(page);
  const found = async () => (await readOutputs(run, page, relationship)).tiles.filter((tile) => isFoundState(tile.state));
  let ready = await found();
  if (ready.length < 2) {
    // The agent finds tiles from a message that states things plainly; send one that does.
    await converse(page, ready.length === 0 ? RICH_MESSAGE : FIRST_MESSAGE);
    for (let attempt = 0; attempt < 15 && ready.length < 2; attempt += 1) {
      await page.waitForTimeout(2_000);
      ready = await found();
    }
  }
  if (ready.length < 2) {
    throw new NotCovered(`the agent has found ${ready.length} tile(s) on this customer and two are needed to confirm one and clear another; the reader inferred too little from the messages`);
  }
  const first = ready.find((tile) => tile.id === "where") ?? ready[0];
  const second = ready.find((tile) => tile.id !== first.id) ?? ready[1];
  const chips = page.locator("#persistent-conversation fieldset.composer-quick button");

  // A typed yes about the pointed tile.
  await pointAtTile(page, first.id);
  await chips.first().waitFor({ state: "visible", timeout: 10_000 }).catch(() => undefined);
  const chipsOffered = (await chips.count()) === 2;
  const yes = await sendOwn(page, "yes, that is right", "enter");
  const confirmed = await awaitTile(run, page, relationship, first.id, (tile) => tile.state === "CONFIRMED", 60_000);
  const confirmedDrawn = await awaitBoardTile(page, first.id, (tile) => tile.state === "CONFIRMED", 30_000);
  await page.screenshot({ path: `${run.out}/s51-confirmed.png` }).catch(() => undefined);

  // A typed no about another found tile.
  await pointAtTile(page, second.id);
  const no = await sendOwn(page, "no", "enter");
  const cleared = await awaitTile(run, page, relationship, second.id, (tile) => tile.state !== "SEEN" && tile.value === "", 60_000);
  const clearedDrawn = await awaitBoardTile(page, second.id, (tile) => !isFoundState(tile.state) && !normalise(tile.words.value).includes(normalise(second.value)), 30_000);

  // The Yes chip needs a found tile again; a message that states things plainly makes the agent find one.
  await converse(page, RICH_MESSAGE);
  let again = (await found()).find((tile) => tile.id !== first.id);
  for (let attempt = 0; attempt < 15 && again === undefined; attempt += 1) {
    await page.waitForTimeout(2_000);
    again = (await found()).find((tile) => tile.id !== first.id);
  }
  const outcome = `typed yes on ${first.id}: ${yes.status}, platform ${confirmed?.state ?? "unread"} with value "${confirmed?.value ?? ""}" (was "${first.value}"); typed no on ${second.id}: ${no.status}, platform ${cleared?.state ?? "unread"}`;
  if (again === undefined) {
    throw new NotCovered(`${outcome}; but no tile reached the found state again, so the Yes chip could not be pressed on this customer`);
  }
  await pointAtTile(page, again.id);
  const quick = chips.first();
  await quick.waitFor({ state: "visible", timeout: 10_000 });
  const quickText = ((await quick.textContent()) ?? "").trim();
  const viaChip = await sendThrough(page, quickText, () => quick.click());
  const chipConfirmed = await awaitTile(run, page, relationship, again.id, (tile) => tile.state === "CONFIRMED", 60_000);
  const chipDrawn = await awaitBoardTile(page, again.id, (tile) => tile.state === "CONFIRMED", 30_000);
  await page.screenshot({ path: `${run.out}/s51-after-answers.png` }).catch(() => undefined);
  return {
    reached: "L3",
    readings: {
      "S51-C1": [
        reading(
          "W1",
          { quickAnswersOffered: true, typedYesTileGreenInPlace: true, valueShownUnchanged: true, typedNoClearedOnBoard: true, chipYesTileGreen: true },
          {
            quickAnswersOffered: chipsOffered,
            typedYesTileGreenInPlace: confirmedDrawn !== undefined && confirmedDrawn.state === "CONFIRMED" && /\bok\b/u.test(confirmedDrawn.classes) && /in place/iu.test(confirmedDrawn.words.caption),
            valueShownUnchanged: confirmedDrawn !== undefined && normalise(confirmedDrawn.words.value) === normalise(first.value) && !/yes, that is right/iu.test(confirmedDrawn.words.value),
            typedNoClearedOnBoard: clearedDrawn !== undefined && !isFoundState(clearedDrawn.state),
            chipYesTileGreen: chipDrawn !== undefined && chipDrawn.state === "CONFIRMED" && /in place/iu.test(chipDrawn.words.caption),
          },
          `${outcome}; the Yes chip "${quickText}" on ${again.id}: ${viaChip.status}`,
        ),
        reading(
          "W2",
          { typedYesConfirmed: true, valueUnchanged: true, typedNoCleared: true, chipYesConfirmed: true },
          {
            typedYesConfirmed: yes.accepted && confirmed?.state === "CONFIRMED",
            valueUnchanged: confirmed?.value === first.value && !/yes, that is right/iu.test(confirmed?.value ?? ""),
            typedNoCleared: no.accepted && cleared !== undefined && cleared.state !== "SEEN" && cleared.value === "",
            chipYesConfirmed: viaChip.accepted && chipConfirmed?.state === "CONFIRMED" && chipConfirmed.value === again.value,
          },
          `the platform declares ${first.id} ${confirmed?.state ?? "unread"} holding "${confirmed?.value ?? ""}", ${second.id} ${cleared?.state ?? "unread"} holding "${cleared?.value ?? ""}", ${again.id} ${chipConfirmed?.state ?? "unread"}`,
        ),
      ],
    },
  };
});
