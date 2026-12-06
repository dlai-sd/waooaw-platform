// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R012, R013, R014
// Constitutional basis: C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability), C-063 (Data Minimisation)
import type { Page } from "@playwright/test";
import { Guards } from "../../lib/guards.ts";
import { registerSandboxRecipient } from "../../lib/marker.ts";
import { pick } from "../../lib/platform.ts";
import { BlockedByFlag, recordFindings } from "../../lib/step.ts";
import type { StepResult } from "../../lib/step.ts";
import { awaitReplies, driverConfig, readOutbound, seedPlan, sendInbound } from "../../lib/whatsapp.ts";
import type { DriverConfig, OutboundMessage, SeedItem } from "../../lib/whatsapp.ts";
import type { StepContext } from "./acceptance.ts";
import { bodyText, existingRelationshipId, sandboxNumberFor, settle, signIn, startTrial } from "./ui.ts";

export const OWNER = "(owner: Founder deploys, author reads back)";

/** Makes WhatsApp message ids unique per attempt, so a re-run on the same customers is not read as a replay with a different body. */
const ATTEMPT = Date.now().toString(36);

const IDENTIFIER = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/iu;

export interface WebItem {
  itemId: string;
  kind: string;
  title: string;
  state: string;
  versionNo: number;
  approvedVersionNo: number;
  isApproved: boolean;
  updatedAt: string;
  updatedChannel?: string;
}

export interface Frame {
  stopped?: boolean;
  modes?: Array<{ readiness?: { modeId?: string; state?: string } }>;
}

export interface Call {
  status: number;
  json?: unknown;
}

// The Demo activation admits 6 WhatsApp events a minute, replies included, and a message costs 2 to 3 of them, so the driver
// lets a minute pass between messages. A message past the cap is refused with HTTP 503 whatever the product does.
const MESSAGE_SPACING_MS = 62_000;
let lastMessageAt = 0;

export const theme = (key: string, title: string): SeedItem => ({ key, kind: "PLAN_NODE", levelId: "MASTER_THEME", title, body: "Seeded month theme" });
export const post = (key: string, title: string): SeedItem => ({ key, kind: "CONTENT", levelId: null, title, body: "Seeded draft post" });

/** One synthetic subject of the run, its seeded plan, the web session and the WhatsApp driver, used by one journey. */
export class Switch {
  private counter = 0;
  readonly context: StepContext;
  readonly page: Page;
  readonly journey: string;
  readonly relationshipId: string;
  readonly tenantId: string;
  readonly titles: string[];
  private readonly config: DriverConfig;
  private readonly token: () => Promise<string>;

  constructor(
    context: StepContext,
    page: Page,
    journey: string,
    relationshipId: string,
    tenantId: string,
    config: DriverConfig,
    token: () => Promise<string>,
    titles: string[],
  ) {
    this.context = context;
    this.page = page;
    this.journey = journey;
    this.relationshipId = relationshipId;
    this.tenantId = tenantId;
    this.config = config;
    this.token = token;
    this.titles = titles;
  }

  private get base(): string {
    return `/api/relationships/${this.relationshipId}/operation`;
  }

  async outbound(): Promise<OutboundMessage[]> {
    const { run } = this.context;
    const answer = await readOutbound(run.fetchImpl, { apiOrigin: run.profile.origins.api, runId: run.state.runId, tenantId: this.tenantId, token: await this.token(), limit: 50 });
    return answer.messages;
  }

  async lastSequence(): Promise<number> {
    return (await this.outbound()).reduce((highest, message) => Math.max(highest, message.sequence), 0);
  }

  /** Sends one signed inbound message from the sandbox number and returns the reply texts the platform recorded. */
  async say(text: string, options: { messageId?: string; timestamp?: number; attempts?: number } = {}): Promise<string[]> {
    const { run } = this.context;
    const wait = MESSAGE_SPACING_MS - (Date.now() - lastMessageAt);
    if (wait > 0) await new Promise((resolve) => setTimeout(resolve, wait));
    lastMessageAt = Date.now();
    const after = await this.lastSequence();
    this.counter += 1;
    const sent = await sendInbound(run.fetchImpl, {
      ...this.config,
      sandboxNumbers: [this.config.sandboxNumber],
      from: this.config.sandboxNumber,
      messageId: options.messageId ?? `wamid.acc-${run.state.runId}-${this.journey}-${this.counter}-${ATTEMPT}`,
      text,
      timestamp: options.timestamp,
    });
    if (sent.status !== 200) {
      throw new Error(`the WhatsApp webhook answered HTTP ${sent.status} for a signed sandbox message`);
    }
    const replies = (await awaitReplies(() => this.outbound(), after, { attempts: options.attempts })).map((message) => message.text);
    const guards = new Guards({ foreignIdentifiers: () => run.foreignIds, allowedEmailDomains: [run.profile.keycloak.email_domain, "waooaw.com"] });
    for (const reply of replies) {
      guards.observe("WhatsApp reply to the synthetic tenant", reply);
    }
    recordFindings(run.out, guards.findings());
    return replies;
  }

  async call(method: string, path: string, body?: unknown): Promise<Call> {
    return this.page.evaluate(
      async ({ method: verb, url, payload }) => {
        const response = await fetch(url, {
          method: verb,
          credentials: "same-origin",
          headers: payload === undefined ? {} : { "Content-Type": "application/json" },
          body: payload === undefined ? undefined : JSON.stringify(payload),
        });
        const json: unknown = await response.json().catch(() => undefined);
        return { status: response.status, json };
      },
      { method, url: path, payload: body },
    );
  }

  async items(page: Page = this.page): Promise<WebItem[]> {
    const answer = await this.context.run.platform(page, `${this.base}/items`);
    const list = Array.isArray(answer.json) ? answer.json : (answer.json as { items?: unknown[] } | undefined)?.items;
    return Array.isArray(list) ? (list as WebItem[]) : [];
  }

  async item(title: string, page: Page = this.page): Promise<WebItem | undefined> {
    // A repeated attempt on the same customer leaves hidden items of the same title; only the visible one is the journey's own.
    return (await this.items(page)).find((candidate) => candidate.title === title && candidate.state !== "HIDDEN");
  }

  async frame(): Promise<Frame | undefined> {
    const answer = await this.context.run.platform(this.page, `${this.base}/frame`);
    return answer.status === 200 ? (answer.json as Frame) : undefined;
  }

  async approveOnWeb(title: string): Promise<void> {
    const found = await this.item(title);
    const answer = found === undefined ? undefined : await this.call("POST", `${this.base}/items/${found.itemId}/approve`, { version: found.versionNo });
    if (answer?.status !== 200) {
      throw new Error(`the web approval of a seeded item answered HTTP ${answer?.status ?? "none (item missing)"}`);
    }
  }

  async editOnWeb(title: string, body: string): Promise<void> {
    const found = await this.item(title);
    const answer = found === undefined ? undefined : await this.call("PATCH", `${this.base}/items/${found.itemId}`, { title: found.title, body, expectedVersion: found.versionNo });
    if (answer?.status !== 200) {
      throw new Error(`the web edit of a seeded item answered HTTP ${answer?.status ?? "none (item missing)"}`);
    }
  }

  async screen(path = ""): Promise<string> {
    await this.page.goto(`/relationships/${this.relationshipId}${path}`);
    await settle(this.page);
    return bodyText(this.page);
  }

  /** Follows the link a WhatsApp reply carries, as a customer does, and returns what the web then says about that item. */
  async openLink(replies: string[], page: Page = this.page): Promise<string> {
    const link = replies.join("\n").match(/https?:\/\/[^\s]+/)?.[0];
    if (link === undefined) return "";
    const target = new URL(link);
    await page.goto(`${target.pathname}${target.search}`);
    await settle(page);
    await page.getByText(/approved on whatsapp/i).first().waitFor({ state: "visible", timeout: 10_000 }).catch(() => undefined);
    return bodyText(page);
  }

  async stopOnWeb(): Promise<void> {
    await this.page.goto(`/relationships/${this.relationshipId}`);
    await this.page.getByRole("button", { name: /stop all agent work now/i }).click({ timeout: 30_000 });
    // The confirmation shows twice (the disabled button and a screen-reader line), so the first match is enough.
    await this.page.getByText(/emergency stop confirmed/i).first().waitFor({ timeout: 30_000 });
  }

  /** Seeded items are hidden afterwards so the next journey's numbered list holds only its own items. */
  async finish(): Promise<void> {
    for (const title of this.titles) {
      const found = await this.item(title).catch(() => undefined);
      if (found !== undefined) {
        await this.call("POST", `${this.base}/items/${found.itemId}/hide`, {}).catch(() => undefined);
      }
    }
  }
}

/**
 * Opens one journey on the deployed build: the driver must be configured, the web must serve the operation frame and the
 * acceptance seeding route must exist. Each missing piece is a BLOCKED-BY-FLAG with its owner, never a failure (C-049).
 */
/**
 * Links the sandbox number to the customer's relationship the way a customer does: start the link in the portal, approve it,
 * send the confirmation message from the number, then approve channel access for the relationship with consent.
 * Customer A registered with the sandbox number, which is what the portal link asks for.
 */
async function linkSandboxNumber(
  context: StepContext,
  page: Page,
  relationshipId: string,
  config: DriverConfig,
  mark: (what: string) => void,
): Promise<void> {
  const { run } = context;
  await page.goto("/profile");
  await settle(page);
  if (await page.getByText(/whatsapp is connected to this relationship/i).isVisible().catch(() => false)) {
    return;
  }
  // The platform confirms a WhatsApp link only during guest service hours (09:00 to 21:00 India time) and answers "we are closed"
  // at other times. That is a product rule, so the run says so instead of failing, and spends none of the portal's link allowance.
  const indiaMinutes = (() => {
    const parts = new Intl.DateTimeFormat("en-GB", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit", hour12: false }).formatToParts(new Date());
    return Number(parts.find((part) => part.type === "hour")?.value) * 60 + Number(parts.find((part) => part.type === "minute")?.value);
  })();
  if (indiaMinutes < 9 * 60 || indiaMinutes >= 21 * 60) {
    throw new BlockedByFlag("the WhatsApp link can only be confirmed during guest service hours, 09:00 to 21:00 India time (03:30 to 15:30 UTC); run again then (owner: author)");
  }
  const linkCalls: string[] = [];
  page.on("response", (response) => {
    if (!response.url().includes("account-link")) return;
    void response
      .text()
      .then((body) => linkCalls.push(`${response.request().method()} ${new URL(response.url()).pathname} ${response.status()} ${body.replace(/\s+/g, " ").slice(0, 200)}`))
      .catch(() => undefined);
  });
  await page.getByRole("button", { name: /start whatsapp link/i }).click();
  const approve = page.getByRole("button", { name: /approve linking this number/i });
  const alreadyLinked = page.getByText(/your number is linked/i);
  try {
    await approve.or(alreadyLinked).first().waitFor({ state: "visible", timeout: 45_000 });
  } catch (error) {
    const section = await page.locator('section[aria-labelledby="whatsapp-link-heading"]').innerText().catch(() => "");
    // The portal's own words come after the phone-change block, so the answer of the link call is what names the cause.
    throw new Error(
      `the portal link did not start: link call answers [${linkCalls.join("; ") || "none seen"}]; ${section.replace(/\s+/g, " ").slice(-400)}`,
      { cause: error },
    );
  }
  let linked = await alreadyLinked.isVisible().catch(() => false);
  let confirmation = "";
  if (!linked) {
    await approve.click();
    confirmation = await page.getByLabel("WhatsApp confirmation message").inputValue();
    mark("link started and approved in the portal");
  }
  // The portal limits link actions to 10 per hour per address, so: the consent question and answer, the confirmation, then a few
  // spaced status checks (the Demo activation also admits only 6 inbound messages a minute, so sends are paced 11 s apart) (and one repeat of the confirmation, which the platform treats as a safe replay) rather than a check per message.
  // One id per link attempt: journeys of one run each try the link, and a repeated id with a new confirmation text is a conflict.
  const linkNonce = Math.random().toString(36).slice(2, 8);
  const sends = linked ? [] : [confirmation, "YES"];
  const send = async (text: string, index: number) => {
    const sent = await sendInbound(run.fetchImpl, {
      ...config,
      sandboxNumbers: [config.sandboxNumber],
      from: config.sandboxNumber,
      messageId: `wamid.acc-${run.state.runId}-link-${index}-${ATTEMPT}-${linkNonce}`,
      text,
    });
    if (sent.status !== 200) {
      throw new Error(`the WhatsApp webhook answered HTTP ${sent.status} for the link confirmation`);
    }
  };
  for (const [index, text] of sends.entries()) {
    await send(text, index + 1);
    await page.waitForTimeout(11_000);
  }
  // Two exchanges fill the activation's 6-events-a-minute budget (a third message gets a rate-limit notice, not the confirmation), so the confirmation waits out the minute.
  if (!linked) {
    await page.waitForTimeout(62_000);
    await send(confirmation, 3);
  }
  for (const waitMs of linked ? [] : [3000, 8000, 20_000]) {
    await page.waitForTimeout(waitMs);
    const check = page.getByRole("button", { name: /check link status/i });
    if (await check.isVisible().catch(() => false)) {
      await check.click();
      await page.waitForTimeout(1500);
    }
    if (await page.getByText(/your number is linked/i).isVisible().catch(() => false)) {
      linked = true;
      break;
    }
  }
  if (!linked) {
    const section = await page.locator('section[aria-labelledby="whatsapp-link-heading"]').innerText().catch(() => "");
    throw new Error(`the sandbox number did not become linked; the portal showed: ${section.replace(/\s+/g, " ").slice(0, 300)}`);
  }
  mark("number linked");
  // Approving channel access needs a sign-in made in the last 5 minutes (ADR-060 Amendment 1). The portal says so ("A fresh
  // sign-in is required") and the customer signs in again; here that is a new browser context, which Keycloak always asks to sign in.
  // Nothing reads the synthetic label to relax the check: the customer proves the fresh sign-in the way a real one does.
  const customer = run.state.customers.A;
  const savedLinkId = await page.evaluate(() => sessionStorage.getItem("waooaw:whatsapp-account-link-id"));
  if (customer === undefined || savedLinkId === null) {
    throw new Error("the linked number or the customer is not available for the channel approval");
  }
  const freshContext = await context.browser.newContext({ baseURL: run.profile.origins.web });
  run.observe(freshContext, "A");
  await run.correlate(freshContext);
  try {
    const fresh = await freshContext.newPage();
    await signIn(fresh, customer);
    await fresh.goto("/profile");
    await fresh.evaluate((id) => sessionStorage.setItem("waooaw:whatsapp-account-link-id", id), savedLinkId);
    await fresh.reload();
    await settle(fresh);
    await approveChannelAccess(fresh, relationshipId);
  } finally {
    await freshContext.close();
  }
  mark("channel approved");
}

async function approveChannelAccess(page: Page, relationshipId: string): Promise<void> {
  await page.locator("#whatsapp-relationship").selectOption(relationshipId);
  await page.getByRole("checkbox").check();
  const attached = page.waitForResponse((reply) => reply.request().method() === "POST" && reply.url().includes("whatsapp-channel"), { timeout: 45_000 });
  await page.getByRole("button", { name: /approve whatsapp channel access/i }).click();
  const answer = await attached.catch(() => undefined);
  if (answer !== undefined && !answer.ok()) {
    throw new Error(`channel access was refused: HTTP ${answer.status()} ${(await answer.text().catch(() => "")).slice(0, 300)}`);
  }
  try {
    await page.getByText(/whatsapp is connected to this relationship/i).waitFor({ state: "visible", timeout: 45_000 });
  } catch (error) {
    const seen = (await page.locator('[role="alert"]').allInnerTexts().catch(() => [])).join(" | ").replace(/\s+/g, " ").slice(0, 400);
    throw new Error(`channel access was not approved: ${seen}`, { cause: error });
  }
}

export async function openSwitch(context: StepContext, journey: string, plan: { labels: string[]; items: SeedItem[]; expectProfileGate?: boolean }): Promise<Switch> {
  const { config: configured, missing } = driverConfig(process.env);
  if (configured === undefined) {
    throw new BlockedByFlag(`the WhatsApp driver is not configured (${missing.join(", ")}) ${OWNER}`);
  }
  const { run } = context;
  const customerA = run.state.customers.A;
  if (customerA === undefined) {
    throw new BlockedByFlag("synthetic customer is not provisioned");
  }
  const config: DriverConfig = { ...configured, sandboxNumber: sandboxNumberFor(customerA) };
  const { page } = await context.customer("A");
  const mark = (what: string) => process.stderr.write(`[switch ${journey}] ${new Date().toISOString().slice(11, 19)} ${what}\n`);
  mark("customer ready");
  const relationshipId = run.value("relationshipId") ?? (await existingRelationshipId(page)) ?? (await startTrial(page, run.agent.offer)).relationshipId;
  run.setValue("relationshipId", relationshipId);
  mark("trial started");
  const frame = await run.platform(page, `/api/relationships/${relationshipId}/operation/frame`);
  mark(`frame ${frame.status}`);
  if (frame.status !== 200) {
    throw new BlockedByFlag(`the operation frame route answered HTTP ${frame.status}; this build is not deployed on Demo yet ${OWNER}`);
  }
  const provisioner = run.provisioner();
  if (provisioner === undefined) {
    throw new BlockedByFlag(`the acceptance provisioner token is not readable, so the plan cannot be seeded (owner: author)`);
  }
  const token = await provisioner.serviceToken();
  mark("token read");
  await registerSandboxRecipient(run.fetchImpl, run.profile.origins.api, token, run.state.runId, config.sandboxNumber);
  mark("recipient registered");
  const items = plan.items.map((item) => ({ ...item, key: `${journey.toLowerCase()}-${item.key}-${ATTEMPT}`, title: `${journey} ${item.title}` }));
  // The web exposes no tenant or participant identifier (and should not), so the platform finds the synthetic tenant from the run
  // and the relationship, and returns the tenant id for the outbound read.
  const seeded = await seedPlan(run.fetchImpl, {
    apiOrigin: run.profile.origins.api,
    runId: run.state.runId,
    token,
    request: { relationshipId, labels: plan.labels, items, ...(plan.expectProfileGate === true ? { expectProfileGate: true } : {}) },
  });
  if (seeded.status === 404) {
    throw new BlockedByFlag(`the acceptance seeding route answered 404: acceptance mode is off or this build is not deployed ${OWNER}`);
  }
  // J4 asks for the profile-gate refusal: the agent proposes a post, the platform refuses it and posts the notice, nothing is stored.
  const expectedStored = plan.expectProfileGate === true ? 0 : items.length;
  if (seeded.status !== 200 || seeded.tenantId === undefined || seeded.itemsStored !== expectedStored) {
    throw new Error(`the acceptance seeding route answered HTTP ${seeded.status}${seeded.code === undefined ? "" : ` (${seeded.code})`} and stored ${seeded.itemsStored} of ${expectedStored} expected items`);
  }
  const seededTenant = seeded.tenantId;
  mark("plan seeded");
  if (run.value("whatsappLinked") !== "yes") {
    await linkSandboxNumber(context, page, relationshipId, config, mark);
    run.setValue("whatsappLinked", "yes");
  }
  return new Switch(context, page, journey, relationshipId, seededTenant, config, () => provisioner.serviceToken(), items.map((item) => item.title));
}

/** Runs a journey on a seeded subject and always tidies the seeded items, whatever the outcome. */
export async function withSwitch(
  context: StepContext,
  journey: string,
  plan: { labels: string[]; items: SeedItem[]; expectProfileGate?: boolean },
  body: (journeySwitch: Switch) => Promise<StepResult>,
): Promise<StepResult> {
  const journeySwitch = await openSwitch(context, journey, plan);
  try {
    return await body(journeySwitch);
  } finally {
    await journeySwitch.finish();
  }
}
