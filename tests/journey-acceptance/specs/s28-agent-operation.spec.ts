// Implements: validation/acceptance/plans/slice-6-agent-operation-dma-journey.v1.yaml steps S28 to S31 and the WC-196 switch journeys S28a to S28i
// Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R012, R014, R015
// Constitutional basis: C-001 (Emergency Stop), C-023 (Evidence First), C-049 (Honest Limitation), C-059 (Implementation Traceability)
import { reading, unreadable } from "../lib/claim.ts";
import { BlockedByFlag, NotCovered } from "../lib/step.ts";
import { awaitReplies, waitingItems } from "../lib/whatsapp.ts";
import type { WaitingItem } from "../lib/whatsapp.ts";
import { acceptanceStep, requirePassed } from "./support/acceptance.ts";
import { post, theme, withSwitch } from "./support/switch.ts";
import type { WebItem } from "./support/switch.ts";
import { bodyText, settle, signIn, startTrial } from "./support/ui.ts";

const MODES = ["INDUCT", "GOALS", "OPERATIONS"];

interface Frame {
  modesDeclared?: boolean;
  modes?: Array<{ modeId: string }>;
  home?: string;
}

acceptanceStep("S28", { covers: ["WC174-R001", "WC174-R002"] }, async ({ customer, run }) => {
  const { page } = await customer("A");
  const known = run.value("relationshipId");
  const relationship = known ?? (await startTrial(page, run.agent.offer)).relationshipId;
  run.setValue("relationshipId", relationship);
  const answer = await run.platform(page, `/api/relationships/${relationship}/operation/frame`);
  if (answer.status !== 200) {
    throw new BlockedByFlag(`the operation frame route answered HTTP ${answer.status}; this build is not deployed on Demo yet (owner: Founder deploys, author reads back)`);
  }
  const frame = answer.json as Frame | undefined;
  await page.goto(`/relationships/${relationship}`);
  await page.locator("main.wb").first().waitFor({ state: "visible", timeout: 30_000 }).catch(() => undefined);
  // WC-195 and WC-197 replaced the mode rail with the top-bar tools: Our Business is the first mode (Get to know my business),
  // Set My Goals the second and Tune my performance the third; Who am I is the introduction and is not a mode.
  const MODE_OF_TOOL: Record<string, string> = { "Our Business": "INDUCT", "Set My Goals": "GOALS", "Tune my performance": "OPERATIONS" };
  const toolNames = await page.getByRole("tab").allInnerTexts();
  const railModes = toolNames.map((name) => MODE_OF_TOOL[name.trim()] ?? "");
  const calendarOpen = await page.locator("main.wb").count();
  const frameText = JSON.stringify(frame ?? {}).toLowerCase();
  return {
    reached: "L3",
    readings: {
      "S28-C1": [
        reading(
          "W1",
          { modes: MODES, calendarHome: true },
          { modes: railModes.filter((mode) => MODES.includes(mode)), calendarHome: calendarOpen > 0 },
          "the top bar lists the three declared modes as tools and the workbench is the opening surface",
        ),
        reading(
          "W2",
          { modesDeclared: true, agentNamed: false },
          { modesDeclared: frame?.modesDeclared === true, agentNamed: frameText.includes(run.agent.id.toLowerCase()) },
          "the platform frame carries the agent's declared modes and names no agent",
        ),
      ],
    },
  };
});

acceptanceStep("S29", { covers: ["WC174-R008", "WC174-R009", "WC174-R010", "WC174-R013", "WC174-R014"] }, async () => {
  // Owner: Founder deploys; the author then runs this on Demo with one tester account (development-mode Meta app).
  throw new BlockedByFlag("this build is not deployed on Demo and no tester account is connected (owner: Founder deploys, author reads back)");
});

acceptanceStep("S30", { covers: ["WC174-R025"] }, async () => {
  // Owner: author, after S29 has published one post to the tester account.
  throw new BlockedByFlag("results and the digest need the S29 tester post (owner: author, after Demo deployment)");
});

acceptanceStep("S31", { covers: ["WC174-R015", "WC174-R025"] }, async () => {
  // Owner: Platform IT Expert. The second sealed image exists and runs in compose; its Terraform and CI wiring is not done.
  throw new NotCovered("the fixture agent image has no Terraform or deployment wiring yet (owner: Platform IT Expert, follow-up deployment wiring)");
});

// WC-196 switch journeys J1 to J9 (S28a to S28i). They share one hired agent and its relationship, so the order below is
// deliberate: J4 first (the profile is not yet confirmed; J7's labels confirm it), then J7, J6 last (it stops the relationship).
const LABELS = ["Dental clinic"];

function entry(replies: string[], title: string): WaitingItem {
  const found = waitingItems(replies.join("\n")).find((candidate) => candidate.title === title);
  if (found === undefined) {
    throw new Error(`the WhatsApp plan reply did not list the seeded item ${title}; the replies were: ${JSON.stringify(replies).slice(0, 500)}`);
  }
  return found;
}

const approveText = (item: WaitingItem): string => `APPROVE ${item.number} V${item.version}`;
const stateOf = (items: WebItem[]): string => JSON.stringify(items.map((item) => [item.itemId, item.versionNo, item.approvedVersionNo, item.state]).sort());

// J4: with the business profile not confirmed the customer is told so on both channels. The agent-side refusal needs a signed
// workload call, which the harness cannot make; the Business Platform tests prove it.
acceptanceStep("S28d", { covers: ["WC196-R003", "WC196-R006", "WC196-R009", "WC196-R012"] }, async (context) =>
  withSwitch(context, "J4", { labels: [], items: [post("one", "Post one")], expectProfileGate: true }, async (journey) => {
    const profileState = (await journey.frame())?.modes?.find((mode) => mode.readiness?.modeId === "INDUCT")?.readiness?.state;
    if (profileState === "READY") {
      throw new BlockedByFlag("this customer's business profile was confirmed by an earlier journey, so J4 cannot start: it needs fresh customers and runs first, before J7 (owner: author)");
    }
    const status = (await journey.say("STATUS")).join("\n");
    const screen = await journey.screen();
    const induct = (await journey.frame())?.modes?.find((mode) => mode.readiness?.modeId === "INDUCT")?.readiness?.state;
    return {
      reached: "L5",
      readings: {
        "S28d-C1": [
          reading(
            "W1",
            { whatsappNamesProfile: true, webShowsProfileNotice: true },
            { whatsappNamesProfile: /profile/i.test(status), webShowsProfileNotice: /business profile/i.test(screen) },
            "WhatsApp STATUS and the web conversation both say the business profile is needed",
          ),
          induct === undefined
            ? unreadable("W2", "the operation frame did not expose the Get to know my business readiness")
            : reading("W2", { profileConfirmed: false }, { profileConfirmed: induct === "READY" }, "the platform shows the profile mode as not ready"),
        ],
      },
    };
  }),
);

// J7: outside the 24-hour window the waiting-plan alert uses the template or is held honestly, never silent.
// It runs after J4: its labels confirm the business profile, which J4 needs to be still open.
acceptanceStep("S28g", { covers: ["WC196-R005", "WC196-R009", "WC196-R012"] }, async (context) =>
  withSwitch(context, "J7", { labels: LABELS, items: [post("one", "Post one")] }, async (journey) => {
    await awaitReplies(() => journey.outbound(), 0, { attempts: 3 });
    const recorded = (await journey.outbound()).filter((message) => /plan|approv|waiting/i.test(message.text));
    const screen = await journey.screen("?surface=alerts");
    return {
      reached: "L4",
      readings: {
        "S28g-C1": [
          reading("W1", { portalAlertShown: true }, { portalAlertShown: /approv|waiting/i.test(screen) }, "the portal alert about the waiting plan is on screen"),
          reading(
            "W2",
            { whatsappSilent: false },
            { whatsappSilent: recorded.length === 0 && !/whatsapp|template|24.hour|window/i.test(screen) },
            `${recorded.length} recorded WhatsApp message(s) about the waiting plan; the alert text states any hold`,
          ),
        ],
      },
    };
  }),
);

// J1: lock on the web, read and approve on WhatsApp, see it on the web.
acceptanceStep("S28a", { covers: ["WC196-R001", "WC196-R003", "WC196-R004", "WC196-R012", "WC196-R013", "WC196-R014"] }, async (context) =>
  withSwitch(context, "J1", { labels: LABELS, items: [theme("theme", "Month theme"), post("one", "Post one")] }, async (journey) => {
    const title = "J1 Post one";
    await journey.approveOnWeb("J1 Month theme");
    const plan = await journey.say("PLAN");
    const listed = entry(plan, title);
    const approvedReplies = await journey.say(approveText(listed));
    const approved = approvedReplies.join("\n");
    const platform = await journey.item(title);
    const locked = (await journey.item("J1 Month theme"))?.isApproved === true;
    const screen = await journey.openLink(approvedReplies);
    return {
      reached: "L4",
      readings: {
        "S28a-C1": [
          reading(
            "W1",
            { planShownOnWhatsApp: true, approvalAcknowledged: true, webShowsApprovedViaWhatsApp: true },
            {
              planShownOnWhatsApp: /needs approval/i.test(plan.join("\n")) && /approve \d+ v\d+/i.test(plan.join("\n")),
              approvalAcknowledged: /approved/i.test(approved),
              webShowsApprovedViaWhatsApp: /locked/i.test(screen) && /approved on whatsapp/i.test(screen),
            },
            `the plan reply on WhatsApp, the approval acknowledgement and the web screen (it ends: ${screen.replace(/\s+/g, " ").slice(-420)})`,
          ),
          reading(
            "W2",
            { lockedOnWeb: true, approvedVersion: listed.version + 1, approvedVia: "WHATSAPP" },
            { lockedOnWeb: locked, approvedVersion: platform?.isApproved === true ? platform.approvedVersionNo : 0, approvedVia: platform?.updatedChannel ?? "NONE" },
            "the platform item shows the version approved and the channel that approved it",
          ),
        ],
      },
    };
  }),
);

// J2: approve on WhatsApp, edit on the web as a new version, WhatsApp shows the new draft.
acceptanceStep("S28b", { covers: ["WC196-R001", "WC196-R008", "WC196-R012"] }, async (context) =>
  withSwitch(context, "J2", { labels: LABELS, items: [post("one", "Post one")] }, async (journey) => {
    const title = "J2 Post one";
    const first = entry(await journey.say("PLAN"), title);
    await journey.say(approveText(first));
    const approvedBefore = (await journey.item(title))?.approvedVersionNo ?? 0;
    await journey.editOnWeb(title, "Edited on the web");
    const second = entry(await journey.say("PLAN"), title);
    const platform = await journey.item(title);
    return {
      reached: "L4",
      readings: {
        "S28b-C1": [
          reading("W1", { newDraftOnWhatsApp: first.version + 2 }, { newDraftOnWhatsApp: second.version }, "the next plan reply on WhatsApp lists the edited page as the new version"),
          reading(
            "W2",
            { approvedBeforeEdit: first.version + 1, newVersion: first.version + 2 },
            { approvedBeforeEdit: approvedBefore, newVersion: platform?.versionNo ?? 0 },
            "the platform kept the WhatsApp approval and holds the web edit as a new version",
          ),
        ],
      },
    };
  }),
);

// J3: a decision on a version that changed on the web is refused with the new version.
acceptanceStep("S28c", { covers: ["WC196-R008", "WC196-R009", "WC196-R012"] }, async (context) =>
  withSwitch(context, "J3", { labels: LABELS, items: [post("one", "Post one")] }, async (journey) => {
    const title = "J3 Post one";
    const shown = entry(await journey.say("PLAN"), title);
    await journey.editOnWeb(title, "Edited on the web");
    const refusal = (await journey.say(approveText(shown))).join("\n");
    const platform = await journey.item(title);
    return {
      reached: "L5",
      readings: {
        "S28c-C1": [
          reading("W1", { refusedWithNewVersion: true }, { refusedWithNewVersion: new RegExp(`\\bv${shown.version + 1}\\b`, "i").test(refusal) }, "the WhatsApp refusal names the new version"),
          reading(
            "W2",
            { approved: false, versionNo: shown.version + 1 },
            { approved: platform?.isApproved === true || (platform?.approvedVersionNo ?? 0) > 0, versionNo: platform?.versionNo ?? 0 },
            "the platform approved nothing and holds the edited version",
          ),
        ],
      },
    };
  }),
);

// J5: a contract or payment decision is never taken on WhatsApp; the reply carries the secure link and nothing changes.
acceptanceStep("S28e", { covers: ["WC196-R009", "WC196-R012"] }, async (context) =>
  withSwitch(context, "J5", { labels: LABELS, items: [post("one", "Post one")] }, async (journey) => {
    const before = stateOf(await journey.items());
    const contract = (await journey.say("APPROVE CONTRACT")).join("\n");
    const payment = (await journey.say("PAY NOW")).join("\n");
    const after = stateOf(await journey.items());
    return {
      reached: "L5",
      readings: {
        "S28e-C1": [
          reading("W1", { contractLink: true, paymentLink: true }, { contractLink: /https?:\/\//i.test(contract), paymentLink: /https?:\/\//i.test(payment) }, "each WhatsApp reply carries a secure link"),
          reading("W2", { planChanged: false }, { planChanged: before !== after }, "no plan item changed state or version"),
        ],
      },
    };
  }),
);

// J8: the same webhook delivery repeated approves once.
acceptanceStep("S28h", { covers: ["WC196-R004", "WC196-R009", "WC196-R012"] }, async (context) =>
  withSwitch(context, "J8", { labels: LABELS, items: [post("one", "Post one")] }, async (journey) => {
    const title = "J8 Post one";
    const listed = entry(await journey.say("PLAN"), title);
    const delivery = { messageId: `wamid.acc-${context.run.state.runId}-J8-repeat-${Date.now().toString(36)}`, timestamp: Math.floor(Date.now() / 1000) };
    await journey.say(approveText(listed), delivery);
    const once = await journey.item(title);
    const again = await journey.say(approveText(listed), { ...delivery, attempts: 2 });
    const twice = await journey.item(title);
    return {
      reached: "L4",
      readings: {
        "S28h-C1": [
          reading("W1", { secondDeliveryApprovesAgain: false }, { secondDeliveryApprovesAgain: again.some((text) => /approved/i.test(text) && !/already/i.test(text)) }, "the repeated delivery gives no second approval"),
          reading(
            "W2",
            { approvedVersion: listed.version + 1, rewritten: false },
            { approvedVersion: twice?.approvedVersionNo ?? 0, rewritten: twice?.updatedAt !== once?.updatedAt },
            "the platform item was approved once and not written again",
          ),
        ],
      },
    };
  }),
);

// J9 also satisfies WC-195 R019: a returning customer (an existing relationship and plan, a second and separate sign-in).
acceptanceStep("S28i", { covers: ["WC195-R019", "WC196-R001", "WC196-R012"] }, async (context) => {
  requirePassed(context.run, "S28a");
  return withSwitch(context, "J9", { labels: LABELS, items: [theme("theme", "Month theme"), post("one", "Post one")] }, async (journey) => {
    const { run } = context;
    const title = "J9 Post one";
    await journey.approveOnWeb("J9 Month theme");
    const listed = entry(await journey.say("PLAN"), title);
    const approvedReplies = await journey.say(approveText(listed));
    const customerA = run.state.customers.A;
    if (customerA === undefined) {
      throw new BlockedByFlag("synthetic customer is not provisioned");
    }
    const returning = await context.browser.newContext({ baseURL: run.profile.origins.web });
    run.observe(returning, "A");
    await run.correlate(returning);
    try {
      const page = await returning.newPage();
      await signIn(page, customerA);
      const screen = await journey.openLink(approvedReplies, page);
      const platform = await journey.item(title, page);
      const today = new Date().toISOString().slice(0, 10);
      const firstDay = run.value("j9.firstDay") ?? today;
      run.setValue("j9.firstDay", firstDay);
      const witnessed = reading(
        "W2",
        { approvedVersion: listed.version + 1, approvedVia: "WHATSAPP" },
        { approvedVersion: platform?.isApproved === true ? platform.approvedVersionNo : 0, approvedVia: platform?.updatedChannel ?? "NONE" },
        "the second sign-in reads the approval recorded through WhatsApp",
      );
      return {
        reached: "L4",
        readings: {
          "S28i-C1": [
            reading("W1", { returningSeesApproval: true }, { returningSeesApproval: /locked/i.test(screen) && /approved on whatsapp/i.test(screen) }, "the second sign-in shows the page approved via WhatsApp"),
            witnessed.holds === true && firstDay >= today
              ? unreadable("W2", "the second-day leg needs this customer's state from an earlier UTC day; re-run J9 on the next day (owner: author)")
              : witnessed,
          ],
        },
      };
    } finally {
      await returning.close();
    }
  });
});

// J6: Emergency Stop on the web stops approvals on WhatsApp. It runs last because the relationship stays stopped.
acceptanceStep("S28f", { covers: ["WC196-R009", "WC196-R012"] }, async (context) =>
  withSwitch(context, "J6", { labels: LABELS, items: [post("one", "Post one")] }, async (journey) => {
    const title = "J6 Post one";
    const listed = entry(await journey.say("PLAN"), title);
    await journey.stopOnWeb();
    const refusal = (await journey.say(approveText(listed))).join("\n");
    const platform = await journey.item(title);
    const stopped = (await journey.frame())?.stopped === true;
    return {
      reached: "L5",
      readings: {
        "S28f-C1": [
          reading("W1", { refusedHonestly: true }, { refusedHonestly: /stop|halt|paus/i.test(refusal) }, "the WhatsApp reply says approvals are stopped"),
          reading("W2", { approved: false, stopped: true }, { approved: platform?.isApproved === true, stopped }, "the platform shows the relationship stopped and the item unapproved"),
        ],
      },
    };
  }),
);
