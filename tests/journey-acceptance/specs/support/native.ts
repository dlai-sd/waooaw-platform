// Implements: work-contracts/WC-220-ai-native-trial.md WC220-R059, R061, R062, R064 (gap G4, task T13)
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import type { Page } from "@playwright/test";
import { BlockedByFlag, NotCovered } from "../../lib/step.ts";
import type { Run } from "./context.ts";
import { appears, existingRelationshipId, settle, startTrial } from "./ui.ts";

/** The Founder switches the AI native pages sit behind; a step that cannot run because one is off names it exactly. */
export const UI_SWITCH = "ai_native_trial_ui";
export const END_HIRE_SWITCH = "trial_end_hire_enabled";
export const SWITCH_OWNER = "(owner: Founder, Feature switches)";

export const REPLY_LABEL = "Reply from your professional";
export const FIRST_MESSAGE = "I am a beauty artist in Viman Nagar, Pune";
export const SECOND_MESSAGE = "40 business enquiries a month";
export const COMPLETION_LINE = /I have what I need/iu;
export const RECONCILE_ERROR = /must be reconciled/iu;

interface PuzzlePieceJson {
  value?: string;
}

interface OutputJson {
  componentKind?: string;
  data?: { phase?: string; pieces?: PuzzlePieceJson[] };
}

interface OutputsJson {
  switchOn?: boolean;
  outputs?: OutputJson[];
  catalogue?: Array<{ componentKind?: string }>;
}

export interface NativeOutputs {
  status: number;
  switchOn: boolean;
  puzzleDeclared: boolean;
  /** COVER, OPEN or DONE as the platform declares it; undefined when no puzzle output is declared yet. */
  phase?: string;
  pieces: number;
  filledPieces: number;
}

export interface TimelineTurn {
  actor: string;
  text: string;
  acceptedAt: string;
}

/** The relationship the run already holds, one this customer already started, or a new trial, so a marketplace probe exists. */
export async function relationshipOf(page: Page, run: Run): Promise<string> {
  const known = run.value("relationshipId");
  if (known !== undefined) {
    return known;
  }
  const relationship = (await existingRelationshipId(page)) ?? (await startTrial(page, run.agent.offer)).relationshipId;
  run.setValue("relationshipId", relationship);
  return relationship;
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
  };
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
  const answer = await run.platform(page, `/api/conversations/${relationshipId}?limit=40`);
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

export interface Exchange {
  repliesBefore: number;
  previousReply: string;
  reply: string;
  errorText: string;
  seconds: number;
}

/** The dock the shell mounts on every /relationships/{id} route: open it, type one message, press Send and read the reply that follows. */
export async function converse(page: Page, text: string): Promise<Exchange> {
  const dock = page.locator("#persistent-conversation");
  const launcher = page.locator("button.conversation-launcher");
  if (await appears(launcher, 5_000)) {
    await launcher.click();
  }
  const draft = dock.locator("textarea").first();
  await draft.waitFor({ state: "visible", timeout: 45_000 });
  const replies = dock.locator(`article[aria-label="${REPLY_LABEL}"]`);
  // The timeline loads after the dock opens; wait for it to settle so an earlier reply is counted as earlier.
  await page.waitForTimeout(3_000);
  const repliesBefore = await replies.count();
  const previousReply = repliesBefore > 0 ? ((await replies.last().innerText()) ?? "").trim() : "";
  await draft.fill(text);
  const send = dock.locator("button.send-command").first();
  const skill = dock.locator("select").first();
  if (!(await send.isEnabled()) && (await skill.count()) > 0 && (await skill.locator("option").count()) > 1) {
    await skill.selectOption({ index: 1 }, { force: true });
  }
  await send.waitFor({ state: "visible", timeout: 20_000 });
  await page.waitForFunction(() => !(document.querySelector("#persistent-conversation button.send-command") as HTMLButtonElement | null)?.disabled, undefined, { timeout: 20_000 });
  const sentAt = Date.now();
  await send.click();
  await page.waitForFunction(
    ({ label, count }) => document.querySelectorAll(`#persistent-conversation article[aria-label="${label}"]`).length > count,
    { label: REPLY_LABEL, count: repliesBefore },
    { timeout: 120_000 },
  );
  // A streamed reply is read once it has stopped growing.
  let reply = ((await replies.last().innerText()) ?? "").trim();
  for (let attempt = 0; attempt < 10; attempt += 1) {
    await page.waitForTimeout(1_500);
    const later = ((await replies.last().innerText()) ?? "").trim();
    if (later === reply) {
      break;
    }
    reply = later;
  }
  const alerts = await page.locator('[role="alert"], .conversation-error').allInnerTexts();
  return { repliesBefore, previousReply, reply, errorText: `${alerts.join("\n")}\n${await dock.innerText()}`, seconds: Math.round((Date.now() - sentAt) / 1000) };
}
