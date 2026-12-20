// Implements: work-contracts/WC-220-ai-native-trial.md WC220-R059, R061, R062, R064 (gap G4, task T13)
// Implements: work-contracts/WC-221-ai-native-trial-recovery.md H-03, H-04 (a send is judged by its own POST), J-01 to J-08 (the board's boxes and states)
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import type { Page } from "@playwright/test";
import { BlockedByFlag, NotCovered } from "../../lib/step.ts";
import type { Run } from "./context.ts";
import { sendOwn } from "./dock.ts";
import type { SendBy, SentMessage } from "./dock.ts";
import { existingRelationshipId, settle, startTrial } from "./ui.ts";

/** The Founder switches the AI native pages sit behind; a step that cannot run because one is off names it exactly. */
export const UI_SWITCH = "ai_native_trial_ui";
export const END_HIRE_SWITCH = "trial_end_hire_enabled";
export const SWITCH_OWNER = "(owner: Founder, Feature switches)";

export { REPLY_LABEL } from "./dock.ts";
export const FIRST_MESSAGE = "I am a beauty artist in Viman Nagar, Pune";
export const SECOND_MESSAGE = "40 business enquiries a month";
/** A message that lets the agent infer several tiles at once (a place, the kind of business, customers, rivals); used to make tiles ready to confirm. */
export const RICH_MESSAGE =
  "i am beauty artist from viman nagar, pune. my expertise is in bridal makeup, hair style and nail art. Our customer are 20+ age ladies, preferably working professionals. Our competition is apps like Hello Madam, Urban Clap etc and unisex saloons in neighbourhood.";
export const COMPLETION_LINE = /I have what I need/iu;
export const RECONCILE_ERROR = /must be reconciled/iu;

interface PuzzlePieceJson {
  pieceId?: string;
  categoryId?: string;
  label?: string;
  state?: string;
  value?: string;
}

interface OutputJson {
  componentKind?: string;
  data?: { phase?: string; pieces?: PuzzlePieceJson[]; categories?: Array<{ categoryId?: string }> };
}

interface OutputsJson {
  switchOn?: boolean;
  outputs?: OutputJson[];
  catalogue?: Array<{ componentKind?: string }>;
}

export interface PieceRead {
  id: string;
  categoryId: string;
  label: string;
  /** The platform's own state word, upper case (WAIT, TOLD, SEEN, CHECK, ASKING, MISSING, CONFIRMED). */
  state: string;
  value: string;
}

export interface NativeOutputs {
  status: number;
  switchOn: boolean;
  puzzleDeclared: boolean;
  /** COVER, OPEN or DONE as the platform declares it; undefined when no puzzle output is declared yet. */
  phase?: string;
  pieces: number;
  filledPieces: number;
  /** Every piece as the platform declares it, so a step can pick a tile by its state and read its value. */
  tiles: PieceRead[];
  categories: string[];
}

/** A tile the agent found and the customer has not confirmed: shown light orange with the review icon. */
export const isFoundState = (state: string): boolean => ["SEEN", "CHECK", "REVIEW", "FOUND", "INFERRED"].includes(state);
export const isConfirmedState = (state: string): boolean => state === "CONFIRMED";

export interface TimelineTurn {
  actor: string;
  text: string;
  acceptedAt: string;
}

/** The relationship the run already holds, one this customer already started, or a new trial, so a marketplace probe exists. */
export async function relationshipOf(page: Page, run: Run, seed = true): Promise<string> {
  const known = run.value("relationshipId");
  if (known !== undefined) {
    if (seed) {
      await seedBoard(run, page, known);
    }
    return known;
  }
  let relationship = await existingRelationshipId(page);
  if (relationship === undefined) {
    const handoff = await startTrial(page, run.agent.offer);
    relationship = handoff.relationshipId;
    run.setValue("startConsent", JSON.stringify(handoff.consent));
  }
  run.setValue("relationshipId", relationship);
  if (seed) {
    await seedBoard(run, page, relationship);
  }
  return relationship;
}

/** A new trial has no board until the customer says something about the business (the page asks for exactly that), so the first note is sent once. */
async function seedBoard(run: Run, page: Page, relationshipId: string): Promise<void> {
  const before = await readOutputs(run, page, relationshipId);
  if (before.status !== 200 || !before.switchOn || before.puzzleDeclared) {
    return;
  }
  await openNativePage(page, relationshipId);
  await converse(page, "We run a bridal studio in Viman Nagar, Pune. Our customers are women planning their weddings.");
  for (let attempt = 0; attempt < 24; attempt += 1) {
    if ((await readOutputs(run, page, relationshipId)).puzzleDeclared) {
      return;
    }
    await page.waitForTimeout(5000);
  }
}

/** W2: the platform's own answer for the AI native workspace, through the web application's same-origin route. */
export async function readOutputs(run: Run, page: Page, relationshipId: string): Promise<NativeOutputs> {
  const answer = await run.platform(page, `/api/relationships/${relationshipId}/workspace/outputs`);
  const json = answer.json as OutputsJson | undefined;
  const puzzle = json?.outputs?.find((output) => output.componentKind === "PUZZLE");
  const pieces = puzzle?.data?.pieces ?? [];
  return {
    status: answer.status,
    switchOn: json?.switchOn === true,
    puzzleDeclared: puzzle !== undefined || (json?.catalogue ?? []).some((entry) => entry.componentKind === "PUZZLE"),
    phase: puzzle?.data?.phase,
    pieces: pieces.length,
    filledPieces: pieces.filter((piece) => (piece.value ?? "").trim() !== "").length,
    tiles: pieces.map((piece) => ({
      id: piece.pieceId ?? "",
      categoryId: piece.categoryId ?? "",
      label: piece.label ?? piece.pieceId ?? "",
      state: (piece.state ?? "WAIT").trim().toUpperCase(),
      value: (piece.value ?? "").trim(),
    })),
    categories: (puzzle?.data?.categories ?? []).map((category) => category.categoryId ?? ""),
  };
}

/** The pages before the customer's first note: the switch is on and the workspace answers; the board itself is drawn from the first note. */
export function requireNativeSwitch(outputs: NativeOutputs): void {
  if (outputs.status !== 200) {
    throw new BlockedByFlag(`the workspace outputs route answered HTTP ${outputs.status}: the AI native build is not deployed or switch ${UI_SWITCH} is off ${SWITCH_OWNER}`);
  }
  if (!outputs.switchOn) {
    throw new BlockedByFlag(`Founder switch ${UI_SWITCH} is off ${SWITCH_OWNER}`);
  }
}

/** A switch that is off, or a build that is not deployed, is BLOCKED-BY-FLAG with the exact switch name, never a pass or a failure. */
export function requireNativeUi(outputs: NativeOutputs): void {
  if (outputs.status !== 200) {
    throw new BlockedByFlag(`the workspace outputs route answered HTTP ${outputs.status}: the AI native build is not deployed or switch ${UI_SWITCH} is off ${SWITCH_OWNER}`);
  }
  if (!outputs.switchOn) {
    throw new BlockedByFlag(`Founder switch ${UI_SWITCH} is off ${SWITCH_OWNER}`);
  }
  if (!outputs.puzzleDeclared) {
    throw new NotCovered("the agent under test declares no puzzle component, so the AI native pages are not offered for it");
  }
}

/** W2: the trial status route answers `{switchOn: false}` while trial_end_hire_enabled is off; the trial chips depend on it. */
export async function readTrialStatus(run: Run, page: Page, relationshipId: string): Promise<{ switchOn: boolean; active: boolean; daysLeft: number | undefined }> {
  const answer = await run.platform(page, `/api/relationships/${relationshipId}/trial-status`);
  const json = answer.json as { switchOn?: boolean; trial?: { status?: string; daysLeft?: number; billingReadable?: boolean } } | undefined;
  const trial = json?.trial;
  return {
    switchOn: answer.status === 200 && json?.switchOn === true,
    active: trial?.status === "ACTIVE" && trial.billingReadable === true,
    daysLeft: typeof trial?.daysLeft === "number" ? trial.daysLeft : undefined,
  };
}

/** W2: the conversation as the platform stored it, oldest first. */
export async function readTimeline(run: Run, page: Page, relationshipId: string): Promise<TimelineTurn[]> {
  const answer = await run.platform(page, `/api/conversations/${relationshipId}?limit=100`);
  const json = answer.json as { items?: Array<{ actor?: string; acceptedAt?: string; content?: Array<{ text?: string }> }> } | undefined;
  return (json?.items ?? [])
    .map((item) => ({ actor: item.actor ?? "", acceptedAt: item.acceptedAt ?? "", text: (item.content ?? []).map((block) => block.text ?? "").join("\n").trim() }))
    .sort((left, right) => left.acceptedAt.localeCompare(right.acceptedAt));
}

export const normalise = (text: string): string => text.toLowerCase().replace(/\s+/gu, " ").trim();

export interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

export function overlaps(first: Box, second: Box): boolean {
  const across = Math.min(first.x + first.width, second.x + second.width) - Math.max(first.x, second.x);
  const down = Math.min(first.y + first.height, second.y + second.height) - Math.max(first.y, second.y);
  return across > 0.5 && down > 0.5;
}

/** Opens the AI Native Conversation page and the conversation dock beside it; a redirect away means the entry is not offered. */
export async function openNativePage(page: Page, relationshipId: string): Promise<void> {
  await page.goto(`/relationships/${relationshipId}/native`);
  await settle(page);
  if (!new URL(page.url()).pathname.endsWith("/native")) {
    throw new BlockedByFlag(`the AI Native Conversation page redirected to ${new URL(page.url()).pathname}: switch ${UI_SWITCH} is off or the agent declares no puzzle ${SWITCH_OWNER}`);
  }
  await page.locator(".nt-page").first().waitFor({ state: "visible", timeout: 45_000 });
}

export interface Exchange extends SentMessage {
  /** The status of the message's own POST was 2xx and a reply arrived (never judged by page text). */
  delivered: boolean;
}

/** The dock the shell mounts on every /relationships/{id} route: open it, type one message, send it and read the reply that follows. */
export async function converse(page: Page, text: string, by: SendBy = "button"): Promise<Exchange> {
  const sent = await sendOwn(page, text, by);
  return { ...sent, delivered: sent.accepted && sent.replyArrived };
}

export interface BoardTile {
  id: string;
  /** The platform's state word as the tile carries it (data-state). */
  state: string;
  classes: string;
  /** The tile's accessible name: its label, its state and its value. */
  label: string;
  box: Box;
  hasWatermark: boolean;
  hasReviewIcon: boolean;
  /** The visible words of the tile. */
  words: { label: string; value: string; caption: string };
  parts: { label?: Box; value?: Box; caption?: Box };
  /** The computed fill of the tile's piece shape. */
  fill: string;
  textOpacity: number;
}

export interface BoardBoxes {
  viewport: { width: number; height: number };
  documentHeight: number;
  /** The board's drawing, the footer under it, the phone's group row and the breadcrumb, when each is on the page. */
  board?: Box;
  below?: Box;
  groups?: Box;
  breadcrumbs: number;
  pressedGroups: number;
  tiles: BoardTile[];
}

/** The boxes of the board and its tiles as the browser lays them out now, read in one pass so nothing moves between two readings. */
export async function boardBoxes(page: Page): Promise<BoardBoxes> {
  return page.evaluate(() => {
    const box = (element: Element | null | undefined) => {
      if (!element) {
        return undefined;
      }
      const rect = element.getBoundingClientRect();
      return { x: rect.x, y: rect.y, width: rect.width, height: rect.height };
    };
    const tiles = Array.from(document.querySelectorAll("g.nt-pc[data-piece]")).map((tile) => {
      const words = (selector: string) => (tile.querySelector(selector)?.textContent ?? "").replace(/\s+/gu, " ").trim();
      const field = tile.querySelector(".nt-pf");
      const shape = tile.querySelector(".nt-pcp");
      return {
        id: tile.getAttribute("data-piece") ?? "",
        state: tile.getAttribute("data-state") ?? "",
        classes: tile.getAttribute("class") ?? "",
        label: tile.getAttribute("aria-label") ?? "",
        box: box(tile) ?? { x: 0, y: 0, width: 0, height: 0 },
        hasWatermark: tile.querySelector(".nt-wm") !== null,
        hasReviewIcon: tile.querySelector(".nt-rev") !== null,
        words: { label: words(".nt-pfl"), value: words(".nt-pfv"), caption: words(".nt-pfs") },
        parts: { label: box(tile.querySelector(".nt-pfl")), value: box(tile.querySelector(".nt-pfv")), caption: box(tile.querySelector(".nt-pfs")) },
        fill: shape ? getComputedStyle(shape).fill : "",
        textOpacity: field ? Number.parseFloat(getComputedStyle(field).opacity) : 1,
      };
    });
    return {
      viewport: { width: window.innerWidth, height: window.innerHeight },
      documentHeight: document.documentElement.scrollHeight,
      board: box(document.querySelector("svg.nt-svg")),
      below: box(document.querySelector(".nt-below")),
      groups: box(document.querySelector(".nt-groups")),
      breadcrumbs: document.querySelectorAll("nav.nt-crumbs").length,
      pressedGroups: document.querySelectorAll('.nt-groups [aria-pressed="true"]').length,
      tiles,
    };
  });
}

/** The words of a tile's accessible name before its state: the label the composer chip shows when the tile is pointed at. */
export const tileName = (tile: BoardTile): string => tile.label.split(":")[0].trim();

/** A puzzle that is still a cover has no board to measure; a fresh customer's first message opens it. */
export function requirePuzzleOpen(outputs: NativeOutputs): void {
  requireNativeUi(outputs);
  if (outputs.phase === "COVER") {
    throw new NotCovered("the puzzle is still a cover, so there is no board to measure; run the journey through its first message (S43) on this customer");
  }
}

/** Found tiles exist only while the induction is open; once it is approved they read as in place. */
export function requireOpenInduction(outputs: NativeOutputs): void {
  requirePuzzleOpen(outputs);
  if (outputs.phase === "DONE") {
    throw new NotCovered("the induction is already approved, so found tiles read as in place; this step needs a customer whose puzzle is still open");
  }
}

/** Points at one tile as a customer does, by choosing it on the board; the composer chip then names it. */
export async function pointAtTile(page: Page, pieceId: string): Promise<void> {
  const tile = page.locator(`svg.nt-svg g.nt-pc[data-piece="${pieceId}"]`).first();
  await tile.scrollIntoViewIfNeeded().catch(() => undefined);
  await tile.click({ force: true });
}

/** Polls the platform's declaration until a tile reaches the wanted state or the time is up; returns the tile as last read. */
export async function awaitTile(run: Run, page: Page, relationshipId: string, pieceId: string, wanted: (tile: PieceRead) => boolean, timeoutMs = 60_000): Promise<PieceRead | undefined> {
  const until = Date.now() + timeoutMs;
  let last: PieceRead | undefined;
  while (Date.now() < until) {
    last = (await readOutputs(run, page, relationshipId)).tiles.find((tile) => tile.id === pieceId);
    if (last !== undefined && wanted(last)) {
      return last;
    }
    await page.waitForTimeout(2_000);
  }
  return last;
}

/** Polls the drawn board until a tile reaches the wanted look or the time is up; returns the tile as last drawn. */
export async function awaitBoardTile(page: Page, pieceId: string, wanted: (tile: BoardTile) => boolean, timeoutMs = 30_000): Promise<BoardTile | undefined> {
  const until = Date.now() + timeoutMs;
  let last: BoardTile | undefined;
  while (Date.now() < until) {
    last = (await boardBoxes(page)).tiles.find((tile) => tile.id === pieceId);
    if (last !== undefined && wanted(last)) {
      return last;
    }
    await page.waitForTimeout(1_000);
  }
  return last;
}

/** A customer A page set up for a board or conversation step: the native build is on, the viewport is set and the workspace is open. */
export async function openWorkspace(page: Page, run: Run, viewport: { width: number; height: number }): Promise<{ relationship: string; outputs: NativeOutputs }> {
  const relationship = await relationshipOf(page, run);
  const outputs = await readOutputs(run, page, relationship);
  requireNativeUi(outputs);
  await page.setViewportSize(viewport);
  await openNativePage(page, relationship);
  return { relationship, outputs };
}
