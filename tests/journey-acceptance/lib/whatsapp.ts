// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R012, R013, R014
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import { createHmac } from "node:crypto";
import type { FetchLike } from "./razorpay.ts";

export class WhatsAppDriverRefusal extends Error {}

const WEBHOOK_PATH = "/api/v1/channels/whatsapp/webhook";
const META_DOMAINS = ["facebook.com", "facebook.net", "fb.com", "fbcdn.net", "meta.com", "whatsapp.com", "whatsapp.net", "wa.me", "instagram.com"];

export interface DriverConfig {
  callbackOrigin: string;
  secret: string;
  sandboxNumber: string;
  wabaId: string;
  phoneNumberId: string;
}

const DRIVER_ENVIRONMENT: Array<[keyof DriverConfig, string]> = [
  ["callbackOrigin", "ACCEPTANCE_WHATSAPP_CALLBACK_ORIGIN"],
  ["secret", "ACCEPTANCE_WHATSAPP_WEBHOOK_SECRET"],
  ["sandboxNumber", "ACCEPTANCE_WHATSAPP_SANDBOX_RECIPIENT"],
  ["wabaId", "ACCEPTANCE_WHATSAPP_WABA_ID"],
  ["phoneNumberId", "ACCEPTANCE_WHATSAPP_PHONE_NUMBER_ID"],
];

/** The driver is configured only from the acceptance environment; a missing name is reported, never defaulted. */
export function driverConfig(env: Record<string, string | undefined>): { config?: DriverConfig; missing: string[] } {
  const found: Partial<DriverConfig> = {};
  const missing: string[] = [];
  for (const [key, name] of DRIVER_ENVIRONMENT) {
    const value = env[name];
    if (value === undefined || value === "") {
      missing.push(name);
    } else {
      found[key] = value;
    }
  }
  return missing.length === 0 ? { config: found as DriverConfig, missing } : { missing };
}

export function digitsOf(number: string): string {
  return number.replace(/[^0-9]/gu, "");
}

export function isMetaHost(host: string): boolean {
  const name = host.toLowerCase().replace(/\.$/u, "");
  return META_DOMAINS.some((domain) => name === domain || name.endsWith(`.${domain}`));
}

/** R014: the driver never reaches Meta and sends only from a number the caller registered as the run's sandbox recipient. */
export function assertSandboxSend(callbackOrigin: string, from: string, sandboxNumbers: string[]): void {
  let target: URL;
  try {
    target = new URL(callbackOrigin);
  } catch {
    throw new WhatsAppDriverRefusal("the callback origin is not a URL; refusing to send");
  }
  if (!["https:", "http:"].includes(target.protocol) || isMetaHost(target.hostname)) {
    throw new WhatsAppDriverRefusal("the callback origin is a Meta host or not http(s); the driver never calls Meta");
  }
  const allowed = sandboxNumbers.map(digitsOf).filter((value) => value !== "");
  if (!allowed.includes(digitsOf(from))) {
    throw new WhatsAppDriverRefusal("the sender is not a registered sandbox number; refusing to send");
  }
}

export interface InboundMessage {
  from: string;
  messageId: string;
  text: string;
  timestamp?: number | string;
  wabaId?: string;
  phoneNumberId?: string;
}

/** The exact Meta cloud-api envelope the platform parses (WhatsAppJourneyService.ParseProviderMessages). The same input always gives the same bytes. */
export function buildInbound(message: InboundMessage, env: Record<string, string | undefined> = process.env): string {
  const wabaId = message.wabaId ?? env.ACCEPTANCE_WHATSAPP_WABA_ID;
  const phoneNumberId = message.phoneNumberId ?? env.ACCEPTANCE_WHATSAPP_PHONE_NUMBER_ID;
  if (wabaId === undefined || wabaId === "" || phoneNumberId === undefined || phoneNumberId === "") {
    throw new WhatsAppDriverRefusal("the WhatsApp business account and phone number identifiers are not configured");
  }
  const timestamp = String(message.timestamp ?? Math.floor(Date.now() / 1000));
  return JSON.stringify({
    object: "whatsapp_business_account",
    entry: [
      {
        id: wabaId,
        changes: [
          {
            field: "messages",
            value: {
              messaging_product: "whatsapp",
              metadata: { phone_number_id: phoneNumberId },
              messages: [{ from: digitsOf(message.from), id: message.messageId, timestamp, type: "text", text: { body: message.text } }],
            },
          },
        ],
      },
    ],
  });
}

/** The X-Hub-Signature-256 header value: "sha256=" and the hex HMAC-SHA256 of the raw body. */
export function sign(body: string, secret: string): string {
  return `sha256=${createHmac("sha256", secret).update(body).digest("hex")}`;
}

export interface SendOptions extends InboundMessage {
  callbackOrigin: string;
  secret: string;
  sandboxNumbers: string[];
}

export async function sendInbound(fetchImpl: FetchLike, options: SendOptions): Promise<{ status: number; sent: string }> {
  assertSandboxSend(options.callbackOrigin, options.from, options.sandboxNumbers);
  const body = buildInbound(options);
  const response = await fetchImpl(`${new URL(options.callbackOrigin).origin}${WEBHOOK_PATH}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Hub-Signature-256": sign(body, options.secret) },
    body,
  });
  return { status: response.status, sent: body };
}

export interface OutboundMessage {
  sequence: number;
  text: string;
  recordedAt: string;
}

export interface AcceptanceRouteOptions {
  apiOrigin: string;
  runId: string;
  token: string;
}

function authorised(token: string, extra: Record<string, string> = {}): Record<string, string> {
  return { Authorization: `Bearer ${token}`, ...extra };
}

/** Reads what the platform recorded for WhatsApp replies to the synthetic tenant, newest last. Delivery itself is suppressed for non-sandbox numbers. */
export async function readOutbound(
  fetchImpl: FetchLike,
  options: AcceptanceRouteOptions & { tenantId: string; limit?: number },
): Promise<{ status: number; messages: OutboundMessage[] }> {
  const query = new URLSearchParams({ tenantId: options.tenantId, limit: String(options.limit ?? 20) });
  const response = await fetchImpl(`${options.apiOrigin}/internal/v1/acceptance/runs/${options.runId}/whatsapp-outbound?${query.toString()}`, {
    method: "GET",
    headers: authorised(options.token),
  });
  if (response.status !== 200) {
    return { status: response.status, messages: [] };
  }
  const parsed = JSON.parse(await response.text()) as { messages?: OutboundMessage[] };
  return { status: response.status, messages: Array.isArray(parsed.messages) ? parsed.messages : [] };
}

export interface SeedItem {
  key: string;
  kind: "CONTENT" | "PLAN_NODE";
  levelId: string | null;
  title: string;
  body: string;
}

export interface SeedRequest {
  relationshipId: string;
  labels: string[];
  items: SeedItem[];
  expectProfileGate?: boolean;
}

export interface SeededItem {
  number: number;
  itemId: string;
  kind: string;
  title: string;
  versionNo: number;
}

/** Acceptance-only; the platform answers 404 when acceptance mode is off or this build lacks the route. It finds the synthetic tenant itself and returns its id. */
export async function seedPlan(
  fetchImpl: FetchLike,
  options: AcceptanceRouteOptions & { request: SeedRequest },
): Promise<{ status: number; tenantId: string | undefined; labelsConfirmed: number; itemsStored: number; items: SeededItem[]; code?: string }> {
  const response = await fetchImpl(`${options.apiOrigin}/internal/v1/acceptance/runs/${options.runId}/operation-seed`, {
    method: "POST",
    headers: authorised(options.token, { "Content-Type": "application/json" }),
    body: JSON.stringify(options.request),
  });
  if (response.status !== 200) {
    let code: string | undefined;
    try {
      code = (JSON.parse(await response.text()) as { code?: string }).code;
    } catch {
      code = undefined;
    }
    return { status: response.status, tenantId: undefined, labelsConfirmed: 0, itemsStored: 0, items: [], code };
  }
  const parsed = JSON.parse(await response.text()) as { tenantId?: string; labelsConfirmed?: number; itemsStored?: number; items?: SeededItem[] };
  return { status: response.status, tenantId: parsed.tenantId, labelsConfirmed: parsed.labelsConfirmed ?? 0, itemsStored: parsed.itemsStored ?? 0, items: parsed.items ?? [] };
}

/** Polls the recorded outbound text until something newer than `after` appears or the attempts run out. */
export async function awaitReplies(
  read: () => Promise<OutboundMessage[]>,
  after: number,
  options: { attempts?: number; delayMs?: number; sleep?: (ms: number) => Promise<void> } = {},
): Promise<OutboundMessage[]> {
  const attempts = options.attempts ?? 10;
  const delayMs = options.delayMs ?? 1500;
  const sleep = options.sleep ?? ((ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms)));
  for (let attempt = 0; attempt < attempts; attempt += 1) {
    const fresh = (await read()).filter((message) => message.sequence > after);
    if (fresh.length > 0) {
      return fresh;
    }
    await sleep(delayMs);
  }
  return [];
}

export interface WaitingItem {
  number: number;
  title: string;
  version: number;
}

/** Reads the numbered lines of a plan reply: "1. Title (v2) - needs approval". */
export function waitingItems(text: string): WaitingItem[] {
  return [...text.matchAll(/^\s*(\d+)\.\s+(.+?)\s+\(v(\d+)\)/gmu)].map((match) => ({
    number: Number(match[1]),
    title: match[2].trim(),
    version: Number(match[3]),
  }));
}
