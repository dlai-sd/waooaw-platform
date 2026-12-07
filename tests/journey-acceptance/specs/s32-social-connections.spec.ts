// Implements: validation/acceptance/plans/slice-7-social-connections.v1.yaml steps S32, S32b, S33, S33b, S34, S35, S36, S37, S38, S39
// Constitutional basis: C-023 (Evidence First), C-059 (Implementation Traceability), C-063 (Data Minimisation), AD-004 (Multi-Tenant Data Isolation)
import type { Page, Response } from "@playwright/test";
import { reading, unreadable } from "../lib/claim.ts";
import { assertTestChannel, readChannel, readLatestVideos, sameVideos } from "../lib/google.ts";
import { scanText } from "../lib/guards.ts";
import { collectIdentifiers, connectionFor, pick } from "../lib/platform.ts";
import { BlockedByFlag, NotCovered } from "../lib/step.ts";
import { acceptanceStep } from "./support/acceptance.ts";
import { appears, connectYouTube, disconnectYouTube, googleSandbox, platformCard, youtubePublicReader } from "./support/google.ts";
import { bodyText, existingRelationshipId, settle, signIn, startTrial } from "./support/ui.ts";

const READ_ONLY_SCOPE = "https://www.googleapis.com/auth/youtube.readonly";
const KEEP_FOR_OVERNIGHT = process.env.ACCEPTANCE_KEEP_YOUTUBE === "1";

interface PlatformView {
  platform: string;
  displayName: string;
  connectRoute: string;
  offered: boolean;
  configured: boolean;
  capabilities: string[];
}

async function platformsOf(run: { platform: (page: Page, path: string) => Promise<{ status: number; json?: unknown }> }, page: Page): Promise<PlatformView[]> {
  const answer = await run.platform(page, "/api/provider-connections/platforms");
  return Array.isArray(answer.json) ? (answer.json as PlatformView[]) : [];
}

/** The product's own answer to the press the customer just made, so the response can be read as the platform witness. */
function answerTo(page: Page, pathPart: RegExp): Promise<Response> {
  return page.waitForResponse((response) => response.request().method() === "POST" && pathPart.test(new URL(response.url()).pathname), { timeout: 60_000 });
}

async function titlesShown(page: Page, cardName: string): Promise<string[]> {
  const list = platformCard(page, cardName).getByRole("list", { name: /^latest videos$/i }).first();
  return (await list.locator("strong").allInnerTexts()).map((title) => title.trim());
}

async function bodyOf(response: Response): Promise<{ status: number; json: unknown; text: string }> {
  const text = await response.text().catch(() => "");
  let json: unknown;
  try {
    json = JSON.parse(text);
  } catch {
    json = undefined;
  }
  return { status: response.status(), json, text };
}

const noSecret = (text: string): boolean => scanText(text).length === 0;

acceptanceStep("S32", { covers: ["WC199-R003", "WC199-R015"] }, async ({ customer, run }) => {
  const reader = youtubePublicReader();
  const channel = await readChannel(run.fetchImpl, reader.apiKey, reader.channelId);
  if (channel === undefined) {
    throw new BlockedByFlag("the configured YouTube test channel does not exist on YouTube (owner: Founder)");
  }
  const provider = await readLatestVideos(run.fetchImpl, reader.apiKey, channel.uploadsPlaylist, 10);
  const { page } = await customer("A");
  await page.goto("/connections");
  const card = platformCard(page, "YouTube");
  const input = card.getByLabel(/see any channel.s public numbers/i);
  if (!(await appears(input, 30_000))) {
    throw new BlockedByFlag("the public YouTube lookup is not on the page: the YouTube platform is not listed by this build (owner: author, after Demo deployment)");
  }
  await input.fill(reader.channelId);
  const answered = answerTo(page, /\/api\/provider-connections\/youtube\/public$/u);
  await card.getByRole("button", { name: /see public numbers/i }).click();
  const product = await bodyOf(await answered);
  if (/PROVIDER_NOT_CONFIGURED|NOT_OFFERED/u.test(product.text)) {
    throw new BlockedByFlag("the public YouTube lookup is not switched on in the product: the youtube-api key is not entered on the Founder Providers page (owner: Founder)");
  }
  await card.getByText(/cannot post to this channel/i).waitFor({ timeout: 30_000 });
  const screen = await bodyText(page);
  const shown = await titlesShown(page, "YouTube");
  const platforms = await platformsOf(run, page);
  const youtube = platforms.find((item) => item.platform === "youtube");
  const posts = (product.json as { posts?: unknown[] } | undefined)?.posts;
  return {
    reached: "L4",
    readings: {
      "S32-C1": [
        reading("W1", { channelNamed: true, labelledPublic: true }, { channelNamed: screen.includes(channel.title), labelledPublic: /public numbers only/i.test(screen) }, "the screen names the channel and says the numbers are public only"),
        youtube === undefined
          ? unreadable("W2", "the platform list did not declare YouTube")
          : reading(
              "W2",
              { status: 200, noSecret: true, cannotPost: true, listed: provider.length },
              {
                status: product.status,
                noSecret: noSecret(product.text),
                cannotPost: !youtube.capabilities.some((capability) => /^(?:publish|post)$/iu.test(capability)),
                listed: Array.isArray(posts) ? posts.length : -1,
              },
              "the lookup answer, with no key or token, and the capabilities YouTube declares",
            ),
        reading("W3", { channel: channel.title, sameTitles: true }, { channel: String((product.json as { channelName?: string } | undefined)?.channelName ?? ""), sameTitles: sameVideos(shown, provider) }, "YouTube's own channel name and latest video titles"),
      ],
    },
  };
});

acceptanceStep("S32b", { covers: ["WC199-R015"] }, async ({ customer }) => {
  youtubePublicReader();
  const { page } = await customer("A");
  await page.goto("/connections");
  const card = platformCard(page, "YouTube");
  const input = card.getByLabel(/see any channel.s public numbers/i);
  if (!(await appears(input, 30_000))) {
    throw new BlockedByFlag("the public YouTube lookup is not on the page (owner: author, after Demo deployment)");
  }
  const attempts: { status: number; text: string; message: string }[] = [];
  for (const channel of ["not a channel %%%", `UC${"a".repeat(22)}`]) {
    await input.fill(channel);
    const answered = answerTo(page, /\/api\/provider-connections\/youtube\/public$/u);
    await card.getByRole("button", { name: /see public numbers/i }).click();
    const product = await bodyOf(await answered);
    await settle(page);
    const message = await card.getByText(/not valid|could not be read|could not find|nothing to connect|temporarily unavailable|too many requests/i).first().innerText({ timeout: 15_000 }).catch(() => "");
    attempts.push({ status: product.status, text: product.text, message });
  }
  const refused = attempts.every((attempt) => attempt.status >= 400 && attempt.status < 500);
  return {
    reached: "L5",
    readings: {
      "S32b-C1": [
        reading("W1", true, attempts.every((attempt) => attempt.message !== ""), `each refusal is a plain message on the card; shown: ${attempts.map((attempt) => JSON.stringify(attempt.message.slice(0, 90))).join(" / ")}`),
        reading("W2", { clientError: true, noSecretOrStack: true }, { clientError: refused, noSecretOrStack: attempts.every((attempt) => noSecret(attempt.text) && !/\bat\s+\S+\.cs:|Exception/u.test(attempt.text)) }, `statuses ${attempts.map((attempt) => attempt.status).join(", ")}`),
      ],
    },
  };
});

acceptanceStep("S33", { covers: ["WC199-R001", "WC199-R013", "WC199-R014", "WC199-R016"] }, async ({ customer, run }) => {
  const { page } = await customer("A");
  await page.goto("/connections");
  await settle(page);
  const platforms = await platformsOf(run, page);
  const listed = await run.platform(page, "/api/provider-connections");
  const heading = await appears(page.getByRole("heading", { name: /^connect your social accounts$/i }), 30_000);
  const expectedState: Record<string, string> = {};
  const shownState: Record<string, string> = {};
  for (const platform of platforms.filter((item) => item.platform !== "facebook")) {
    const connected = connectionFor(listed.json, platform.connectRoute) !== undefined;
    expectedState[platform.platform] = connected ? "connected" : platform.offered && platform.configured ? "connectable" : "unavailable";
    const card = platformCard(page, platform.displayName);
    const text = await card.innerText({ timeout: 5000 }).catch(() => "");
    shownState[platform.platform] = /disconnect|test connection|reconnect/i.test(text)
      ? "connected"
      : await card.getByRole("button", { name: /^connect/i }).isVisible().catch(() => false)
        ? "connectable"
        : /coming soon|not available/i.test(text)
          ? "unavailable"
          : "unreadable";
  }
  const facebookShown = await page.getByRole("button", { name: /connect facebook|revoke/i }).first().isVisible().catch(() => false);
  const sideScroll = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  return {
    reached: "L3",
    readings: {
      "S33-C1": [
        reading("W1", { heading: true, facebookWorkspace: true, noSideScroll: true, cards: expectedState }, { heading, facebookWorkspace: facebookShown, noSideScroll: !sideScroll, cards: shownState }, "the cards say what the service declares, and nothing scrolls sideways"),
        reading("W2", ["facebook", "instagram", "linkedin", "youtube"], platforms.map((item) => item.platform).sort(), "the platform service declares the four platforms"),
      ],
    },
  };
});

acceptanceStep("S33b", { covers: ["WC199-R013"] }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const relationshipId = (await existingRelationshipId(page)) ?? (await startTrial(page, run.agent.offer)).relationshipId;
  await page.goto(`/relationships/${relationshipId}`);
  if (!(await appears(page.locator("main.wb").first(), 45_000))) {
    throw new BlockedByFlag("the workbench did not open for this customer's relationship, which is usually a stopped one from an earlier journey: run this step on fresh customers (owner: author)");
  }
  await page.getByRole("tab", { name: /^our business$/i }).click();
  const section = page.getByRole("heading", { name: /^connect your social accounts$/i });
  await section.waitFor({ state: "visible", timeout: 30_000 });
  const questions = page.getByText(/help me understand our business/i).first();
  const sectionBox = await section.boundingBox();
  const questionsBox = await questions.boundingBox().catch(() => null);
  const platforms = await platformsOf(run, page);
  const cards = await page.getByRole("list", { name: /^social accounts$/i }).getByRole("listitem").count();
  return {
    reached: "L3",
    readings: {
      "S33b-C1": [
        sectionBox === null || questionsBox === null
          ? unreadable("W1", "the social accounts heading or the business questions heading has no position on the page")
          : reading("W1", true, sectionBox.y < questionsBox.y, "Connect your social accounts is listed above Help me understand our business"),
        reading("W2", platforms.length, cards, "one card per platform the service declares"),
      ],
    },
  };
});

acceptanceStep("S34", { covers: ["WC199-R002", "WC199-R003", "WC199-R004"] }, async ({ customer, run }) => {
  const sandbox = googleSandbox();
  const { page, context } = await customer("A");
  await page.goto("/connections");
  const first = await run.platform(page, "/api/provider-connections");
  const existing = connectionFor(first.json, "youtube");
  if (existing !== undefined) {
    // A connection kept from an earlier run: read it before anything touches it, so the overnight step can compare honestly.
    run.setValue(
      "youtubeCarry",
      JSON.stringify({
        sameConnection: run.value("youtubeConnectionId") === String(existing.id),
        previousVerifiedAt: run.value("youtubeLastVerifiedAt") ?? "",
        recordedAt: run.value("youtubeRecordedAt") ?? "",
        verifiedAtStart: String(existing.lastVerifiedAt ?? ""),
        statusAtStart: String(existing.status),
      }),
    );
  } else {
    await connectYouTube(run, page, context, sandbox);
  }
  await page.goto("/connections");
  await settle(page);
  const card = platformCard(page, "YouTube");
  const screen = await card.innerText({ timeout: 20_000 });
  const listed = await run.platform(page, "/api/provider-connections");
  const connection = connectionFor(listed.json, "youtube");
  const channel = await readChannel(run.fetchImpl, sandbox.apiKey, sandbox.channelId);
  const accountId = connection === undefined ? undefined : String(pick(connection, ["accountId"]));
  if (connection !== undefined) {
    assertTestChannel(accountId, sandbox.channelId);
    run.setValue("youtubeConnectionId", String(connection.id));
    run.setValue("youtubeConnectedAt", String(connection.connectedAt ?? ""));
    run.setValue("youtubeChannelName", String(connection.accountName ?? ""));
  }
  const scopes = Array.isArray(connection?.scopes) ? (connection.scopes as string[]).slice().sort() : [];
  const youtubeCount = Array.isArray(listed.json) ? (listed.json as { provider?: string; status?: string }[]).filter((item) => item.provider === "youtube" && item.status !== "REVOKED").length : -1;
  return {
    reached: "L4",
    readings: {
      "S34-C1": [
        reading("W1", { connected: true, canTest: true }, { connected: /connected/i.test(screen), canTest: await card.getByRole("button", { name: /^test connection$/i }).isVisible().catch(() => false) }, "the card shows Connected and offers Test connection"),
        connection === undefined
          ? unreadable("W2", "the provider-connections route returned no YouTube connection")
          : reading(
              "W2",
              { count: 1, status: "CONNECTED", scopes: [READ_ONLY_SCOPE], noToken: true },
              { count: youtubeCount, status: String(connection.status), scopes, noToken: noSecret(JSON.stringify(listed.json ?? {})) && !/token|secret/i.test(Object.keys(connection).join(",")) },
              "one YouTube connection, read-only scope, and no token or secret field in the response",
            ),
        channel === undefined || accountId === undefined || connection === undefined
          ? unreadable("W3", "YouTube did not return the test channel")
          : reading("W3", { id: channel.id, title: channel.title }, { id: accountId, title: String(connection.accountName ?? "") }, "YouTube reports the same channel id and name the platform recorded"),
      ],
    },
  };
});

acceptanceStep("S35", { covers: ["WC199-R004", "WC199-R005"] }, async ({ customer, run }) => {
  const sandbox = googleSandbox();
  const { page } = await customer("A");
  await page.goto("/connections");
  await settle(page);
  const before = connectionFor((await run.platform(page, "/api/provider-connections")).json, "youtube");
  if (before === undefined) {
    throw new BlockedByFlag("no YouTube connection exists to test: S34 did not connect (owner: see S34)");
  }
  const card = platformCard(page, "YouTube");
  const answered = answerTo(page, /\/api\/provider-connections\/youtube\/[0-9a-f-]+\/test$/iu);
  await card.getByRole("button", { name: /^test connection$/i }).click();
  const product = await bodyOf(await answered);
  await card.getByText(/connection works/i).waitFor({ timeout: 60_000 });
  const shown = await titlesShown(page, "YouTube");
  const after = connectionFor((await run.platform(page, "/api/provider-connections")).json, "youtube");
  const channel = await readChannel(run.fetchImpl, sandbox.apiKey, sandbox.channelId);
  const provider = channel === undefined ? [] : await readLatestVideos(run.fetchImpl, sandbox.apiKey, channel.uploadsPlaylist, 10);
  const verifiedBefore = Date.parse(String(before.lastVerifiedAt ?? "")) || 0;
  const verifiedAfter = Date.parse(String(after?.lastVerifiedAt ?? "")) || 0;
  const posts = (product.json as { posts?: { views?: unknown; title?: unknown }[] } | undefined)?.posts ?? [];
  if (after !== undefined) {
    run.setValue("youtubeLastVerifiedAt", String(after.lastVerifiedAt ?? ""));
    run.setValue("youtubeRecordedAt", new Date().toISOString());
  }
  return {
    reached: "L4",
    readings: {
      "S35-C1": [
        reading("W1", { testedNotice: true, listed: provider.length }, { testedNotice: /connection works/i.test(await card.innerText()), listed: shown.length }, "the card says the connection works and lists the latest videos"),
        reading(
          "W2",
          { status: 200, noToken: true, lastCheckedMovedForward: true, everyPostHasATitle: true },
          { status: product.status, noToken: noSecret(product.text), lastCheckedMovedForward: verifiedAfter > verifiedBefore, everyPostHasATitle: posts.every((post) => typeof post.title === "string" && post.title !== "") },
          "the test answer, the moved Last checked time and no token",
        ),
        channel === undefined ? unreadable("W3", "YouTube did not return the test channel") : reading("W3", true, sameVideos(shown, provider), "YouTube's own latest video titles equal the ones shown"),
      ],
    },
  };
});

acceptanceStep("S36", { covers: ["WC199-R006"] }, async ({ browser, customer, run }) => {
  googleSandbox();
  await customer("A");
  const connectionId = run.value("youtubeConnectionId");
  const connectedAt = run.value("youtubeConnectedAt");
  const credentials = run.state.customers.A;
  if (connectionId === undefined || connectionId === "" || credentials === undefined) {
    throw new BlockedByFlag("no YouTube connection was recorded by S34, so there is nothing to sign in again to (owner: see S34)");
  }
  const fresh = await browser.newContext({ baseURL: run.profile.origins.web });
  run.observe(fresh, "A");
  await run.correlate(fresh);
  try {
    const page = await fresh.newPage();
    const leftForGoogle: string[] = [];
    page.on("framenavigated", (frame) => {
      if (/google\.com$/u.test(new URL(frame.url()).hostname)) {
        leftForGoogle.push(new URL(frame.url()).hostname);
      }
    });
    await signIn(page, credentials);
    await page.goto("/connections");
    await settle(page);
    const card = platformCard(page, "YouTube");
    const connectedOnScreen = await appears(card.getByRole("button", { name: /^test connection$/i }), 30_000);
    const offersConnect = await card.getByRole("button", { name: /^connect youtube$/i }).isVisible().catch(() => false);
    const answered = answerTo(page, /\/api\/provider-connections\/youtube\/[0-9a-f-]+\/test$/iu);
    await card.getByRole("button", { name: /^test connection$/i }).click();
    const tested = await bodyOf(await answered);
    const connection = connectionFor((await run.platform(page, "/api/provider-connections")).json, "youtube");
    return {
      reached: "L3",
      readings: {
        "S36-C1": [
          reading("W1", { connected: true, offersConnect: false, googleOpened: false }, { connected: connectedOnScreen, offersConnect, googleOpened: leftForGoogle.length > 0 }, "a new session shows the same card as Connected, with no Connect button and no Google page"),
          connection === undefined
            ? unreadable("W2", "the provider-connections route returned no YouTube connection in the new session")
            : reading("W2", { sameConnection: true, sameConnectedAt: true, testStatus: 200 }, { sameConnection: String(connection.id) === connectionId, sameConnectedAt: String(connection.connectedAt ?? "") === (connectedAt ?? ""), testStatus: tested.status }, "the same connection id and connected time, and Test connection answers"),
        ],
      },
    };
  } finally {
    await fresh.close();
  }
});

acceptanceStep("S37", { covers: ["WC199-R002", "AD-004"] }, async ({ customer, run }) => {
  googleSandbox();
  const connectionId = run.value("youtubeConnectionId");
  const channelName = run.value("youtubeChannelName");
  if (connectionId === undefined || connectionId === "") {
    throw new BlockedByFlag("no YouTube connection was recorded by S34, so there is nothing to probe (owner: see S34)");
  }
  const { page: other } = await customer("B");
  const origin = run.profile.origins.web;
  const seen = await run.platform(other, "/api/provider-connections");
  await other.goto("/connections");
  await settle(other);
  const screen = await bodyText(other);
  const attempts: number[] = [];
  for (const action of ["test", "revoke"]) {
    const refused = await other.request.post(`${origin}/api/provider-connections/youtube/${connectionId}/${action}`, {
      headers: { Origin: origin, "Content-Type": "application/json" },
      data: {},
      failOnStatusCode: false,
    });
    attempts.push(refused.status());
  }
  const { page } = await customer("A");
  const owner = connectionFor((await run.platform(page, "/api/provider-connections")).json, "youtube");
  const leaked = [JSON.stringify(seen.json ?? ""), screen].join("\n");
  return {
    reached: "L5",
    readings: {
      "S37-C1": [
        reading("W1", { noYouTubeConnection: true, noOwnerIdentifier: true }, { noYouTubeConnection: !/disconnect|test connection/i.test(screen), noOwnerIdentifier: !leaked.includes(connectionId) && (channelName === undefined || channelName === "" || !leaked.includes(channelName)) }, "the second customer's page and list show nothing of the first customer's connection"),
        reading("W2", { refused: true, ownerStillConnected: true, ownerIdentifiersInList: 0 }, { refused: attempts.every((status) => status === 403 || status === 404), ownerStillConnected: owner !== undefined && owner.status === "CONNECTED", ownerIdentifiersInList: collectIdentifiers(seen.json).filter((id) => id === connectionId.toLowerCase()).length }, `statuses ${attempts.join(", ")}`),
      ],
    },
  };
});

acceptanceStep("S38", { covers: ["WC199-R006", "WC199-R007"] }, async ({ customer, run }) => {
  googleSandbox();
  const carry = run.value("youtubeCarry");
  if (carry === undefined || carry === "") {
    throw new NotCovered("no YouTube connection was kept from an earlier run: run once with ACCEPTANCE_KEEP_YOUTUBE=1, then run again the next day (owner: author)");
  }
  const earlier = JSON.parse(carry) as { sameConnection: boolean; previousVerifiedAt: string; recordedAt: string; verifiedAtStart: string; statusAtStart: string };
  const hoursBetween = (Date.now() - (Date.parse(earlier.recordedAt) || Date.now())) / 3_600_000;
  if (!earlier.sameConnection || earlier.previousVerifiedAt === "" || hoursBetween < 6) {
    throw new NotCovered(`the kept connection is not from a run at least six hours ago (${Math.round(hoursBetween)} hours): the daily health pass has had no time to act (owner: author)`);
  }
  const { page } = await customer("A");
  await page.goto("/connections");
  await settle(page);
  const screen = await platformCard(page, "YouTube").innerText({ timeout: 20_000 });
  return {
    reached: "L4",
    readings: {
      "S38-C1": [
        reading("W1", true, /connected/i.test(screen) && !/reconnect|no longer accepts/i.test(screen), "the card still shows Connected, with no reconnect request"),
        reading(
          "W2",
          { status: "CONNECTED", checkedWithoutTheCustomer: true },
          { status: earlier.statusAtStart, checkedWithoutTheCustomer: (Date.parse(earlier.verifiedAtStart) || 0) > (Date.parse(earlier.previousVerifiedAt) || 0) },
          `Last checked went from ${earlier.previousVerifiedAt} to ${earlier.verifiedAtStart} over ${Math.round(hoursBetween)} hours with no customer action`,
        ),
      ],
    },
  };
});

acceptanceStep("S39", { covers: ["WC199-R003", "WC199-R008"] }, async ({ customer, run }) => {
  googleSandbox();
  if (KEEP_FOR_OVERNIGHT) {
    throw new NotCovered("the connection is kept for the next day's health check (ACCEPTANCE_KEEP_YOUTUBE=1); disconnect on the final run (owner: author)");
  }
  const { page } = await customer("A");
  await page.goto("/connections");
  const before = connectionFor((await run.platform(page, "/api/provider-connections")).json, "youtube");
  if (before === undefined) {
    throw new BlockedByFlag("no YouTube connection exists to disconnect: S34 did not connect (owner: see S34)");
  }
  await disconnectYouTube(page);
  await settle(page);
  const card = platformCard(page, "YouTube");
  const screen = await bodyText(page);
  const after = await run.platform(page, "/api/provider-connections");
  run.setValue("youtubeConnectionId", "");
  run.setValue("youtubeConnectedAt", "");
  run.setValue("youtubeLastVerifiedAt", "");
  run.setValue("youtubeRecordedAt", "");
  run.setValue("youtubeCarry", "");
  return {
    reached: "L5",
    readings: {
      "S39-C1": [
        reading("W1", { offersConnect: true, storedAccessDeleted: true }, { offersConnect: await card.getByRole("button", { name: /^connect youtube$/i }).isVisible().catch(() => false), storedAccessDeleted: /stored access/i.test(screen) }, "the card offers Connect again and says the stored access was deleted"),
        reading("W2", { activeYouTubeConnections: 0 }, { activeYouTubeConnections: connectionFor(after.json, "youtube") === undefined ? 0 : 1 }, "the platform lists no active YouTube connection"),
      ],
    },
  };
});
