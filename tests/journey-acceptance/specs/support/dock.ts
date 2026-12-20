// Implements: work-contracts/WC-221-ai-native-trial-recovery.md H-03, H-04, K-01 (pack driver: a send is judged by its own POST and its reply)
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)
// The conversation dock and the Guide, driven as a customer drives them. A send is never judged by page text: it is judged by the status of
// its own POST to the platform and by the arrival of its reply (a false pass after a failed send was the old defect, H-03).
import type { Locator, Page, Request, Response } from "@playwright/test";
import { appears } from "./ui.ts";

export const REPLY_LABEL = "Reply from your professional";
export const GUIDE_REPLY_LABEL = "Reply from the guide";

const DOCK = "#persistent-conversation";
const GUIDE_BOX = "#portal-guide-draft";

export interface SendBody {
  action?: string;
  text?: string;
  skillId?: string;
  pointTarget?: { outputId?: string; targetId?: string };
}

export interface SentMessage {
  text: string;
  /** The message's own POST was seen. */
  posted: boolean;
  /** HTTP status of that POST; 0 when none was seen. */
  status: number;
  accepted: boolean;
  body?: SendBody;
  repliesBefore: number;
  previousReply: string;
  replyArrived: boolean;
  reply: string;
  /** What the customer reads as a failure: alerts, the failed-send fold and the check note. */
  errorText: string;
  seconds: number;
}

export function parseBody(raw: string | null): SendBody | undefined {
  if (raw === null) {
    return undefined;
  }
  try {
    return JSON.parse(raw) as SendBody;
  } catch {
    return undefined;
  }
}

/** The send a conversation box makes: a POST to the relationship's conversation with action "send" and exactly this text. */
function isOwnConversationSend(response: Response, text: string): boolean {
  const request = response.request();
  if (request.method() !== "POST" || !/^\/api\/conversations\/[^/]+$/u.test(new URL(response.url()).pathname)) {
    return false;
  }
  const body = parseBody(request.postData());
  return body?.action === "send" && body.text === text.trim();
}

function isOwnGuideSend(response: Response, text: string): boolean {
  const request = response.request();
  return request.method() === "POST" && new URL(response.url()).pathname === "/api/interactions/portal" && parseBody(request.postData())?.text === text.trim();
}

/** Opens the conversation panel when the composer is hidden (a revisit starts it closed on some screens) and returns the message box. */
export async function openConversationPanel(page: Page): Promise<Locator> {
  const draft = page.locator(`${DOCK} textarea`).first();
  if (await appears(draft, 4_000)) {
    return draft;
  }
  const launcher = page.locator("button.conversation-launcher");
  if (await appears(launcher, 10_000)) {
    await launcher.click();
  }
  await draft.waitFor({ state: "visible", timeout: 45_000 });
  return draft;
}

/** With several skills the composer waits for a choice in its options menu; with one it is already chosen. */
async function chooseSkillIfAsked(page: Page): Promise<void> {
  const send = page.locator(`${DOCK} button.send-command`).first();
  if (await send.isEnabled()) {
    return;
  }
  const options = page.locator(`${DOCK} button.composer-skill-button`).first();
  if ((await options.count()) === 0) {
    return;
  }
  await options.click();
  const skill = page.locator(`${DOCK} .composer-skill-menu select`).first();
  if ((await skill.locator("option").count()) > 1) {
    await skill.selectOption({ index: 1 });
  }
  await page.keyboard.press("Escape");
}

async function errorTextOf(page: Page): Promise<string> {
  const lines = await page.locator(`[role="alert"], ${DOCK} .conversation-error, ${DOCK} .check-note, ${DOCK} .failed-fold`).allInnerTexts();
  return lines.join("\n");
}

/** How a message leaves the box: the Send button or the Enter key. */
export type SendBy = "button" | "enter";

/**
 * Types one message into the conversation box, sends it and reads what happens: the status of its own POST and, for an accepted
 * send, whether a reply arrives. `act` replaces the typing and the click when a message is sent by another control (a quick answer).
 */
export async function sendThrough(page: Page, text: string, act: () => Promise<void>, replyTimeoutMs = 120_000): Promise<SentMessage> {
  const dock = page.locator(DOCK);
  const replies = dock.locator(`article[aria-label="${REPLY_LABEL}"]`);
  // The timeline loads after the dock opens; wait for it to settle so an earlier reply is counted as earlier.
  await page.waitForTimeout(2_500);
  const repliesBefore = await replies.count();
  const previousReply = repliesBefore > 0 ? ((await replies.last().innerText()) ?? "").trim() : "";
  const own = page.waitForResponse((response) => isOwnConversationSend(response, text), { timeout: 45_000 }).then(
    (response) => response,
    () => undefined,
  );
  const sentAt = Date.now();
  await act();
  const response = await own;
  const status = response?.status() ?? 0;
  const accepted = status >= 200 && status < 300;
  let replyArrived = false;
  if (accepted) {
    replyArrived = await page
      .waitForFunction(
        ({ label, count }) => document.querySelectorAll(`#persistent-conversation article[aria-label="${label}"]`).length > count,
        { label: REPLY_LABEL, count: repliesBefore },
        { timeout: replyTimeoutMs },
      )
      .then(
        () => true,
        () => false,
      );
  }
  // A streamed reply is read once it has stopped growing.
  let reply = replyArrived ? ((await replies.last().innerText()) ?? "").trim() : "";
  for (let attempt = 0; replyArrived && attempt < 10; attempt += 1) {
    await page.waitForTimeout(1_500);
    const later = ((await replies.last().innerText()) ?? "").trim();
    if (later === reply) {
      break;
    }
    reply = later;
  }
  return {
    text,
    posted: response !== undefined,
    status,
    accepted,
    body: response === undefined ? undefined : parseBody(response.request().postData()),
    repliesBefore,
    previousReply,
    replyArrived,
    reply,
    errorText: await errorTextOf(page),
    seconds: Math.round((Date.now() - sentAt) / 1000),
  };
}

/** Types the message into the open conversation box and sends it with the Send button or the Enter key. */
export async function sendOwn(page: Page, text: string, by: SendBy = "button", replyTimeoutMs = 120_000): Promise<SentMessage> {
  const draft = await openConversationPanel(page);
  return sendThrough(
    page,
    text,
    async () => {
      await draft.fill(text);
      await chooseSkillIfAsked(page);
      const send = page.locator(`${DOCK} button.send-command`).first();
      await page.waitForFunction(() => !(document.querySelector("#persistent-conversation button.send-command") as HTMLButtonElement | null)?.disabled, undefined, { timeout: 20_000 });
      if (by === "enter") {
        await draft.press("Enter");
      } else {
        await send.click();
      }
    },
    replyTimeoutMs,
  );
}

/** Opens the Guide on a customer page that has no relationship (My agents, Marketplace, Alerts) and returns its box. */
export async function openGuide(page: Page): Promise<Locator> {
  const box = page.locator(`${DOCK} ${GUIDE_BOX}`);
  if (await appears(box, 4_000)) {
    return box;
  }
  const launcher = page.locator("button.conversation-launcher");
  if (await appears(launcher, 10_000)) {
    await launcher.click();
  }
  await box.waitFor({ state: "visible", timeout: 45_000 });
  return box;
}

export interface GuideSent {
  posted: boolean;
  status: number;
  replyArrived: boolean;
  reply: string;
}

/** Sends one question through the Guide's box with the Send button or the Enter key and judges it by its own POST and its reply. */
export async function sendToGuide(page: Page, text: string, by: SendBy): Promise<GuideSent> {
  const box = await openGuide(page);
  const replies = page.locator(`${DOCK} article[aria-label="${GUIDE_REPLY_LABEL}"]`);
  const before = await replies.count();
  const own = page.waitForResponse((response) => isOwnGuideSend(response, text), { timeout: 45_000 }).then(
    (response) => response,
    () => undefined,
  );
  await box.fill(text);
  if (by === "enter") {
    await box.press("Enter");
  } else {
    await page.locator(`${DOCK} button.send-command`).last().click();
  }
  const response = await own;
  const status = response?.status() ?? 0;
  const replyArrived =
    status >= 200 && status < 300
      ? await page
          .waitForFunction(
            ({ label, count }) => document.querySelectorAll(`#persistent-conversation article[aria-label="${label}"]`).length > count,
            { label: GUIDE_REPLY_LABEL, count: before },
            { timeout: 60_000 },
          )
          .then(
            () => true,
            () => false,
          )
      : false;
  return { posted: response !== undefined, status, replyArrived, reply: replyArrived ? ((await replies.last().innerText()) ?? "").trim() : "" };
}

export interface SendWatch {
  /** The text of every send either box made since the watch began. */
  sends: string[];
  stop(): void;
}

/** Records every message either box sends, so "nothing was sent" can be read from the network and not guessed from the screen. */
export function watchSends(page: Page): SendWatch {
  const sends: string[] = [];
  const handler = (request: Request) => {
    if (request.method() !== "POST") {
      return;
    }
    const path = new URL(request.url()).pathname;
    const body = parseBody(request.postData());
    if (path === "/api/interactions/portal" || (/^\/api\/conversations\/[^/]+$/u.test(path) && body?.action === "send")) {
      sends.push(body?.text ?? "");
    }
  };
  page.on("request", handler);
  return { sends, stop: () => page.off("request", handler) };
}

/** An input method editor is choosing characters: its Enter confirms a word and must never send. */
export async function imeEnter(box: Locator): Promise<void> {
  await box.evaluate((element) => {
    element.dispatchEvent(new CompositionEvent("compositionstart", { bubbles: true, data: "" }));
    element.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 229, isComposing: true, bubbles: true, cancelable: true }));
    element.dispatchEvent(new CompositionEvent("compositionend", { bubbles: true, data: "" }));
  });
}
