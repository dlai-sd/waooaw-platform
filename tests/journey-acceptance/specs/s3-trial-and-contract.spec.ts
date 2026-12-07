// Implements: validation/acceptance/plans/slice-1-discover-to-connect.v1.yaml steps S3, S3b, S4
// Constitutional basis: C-059 (Implementation Traceability), C-023 (Evidence First)
import type { Page } from "@playwright/test";
import { reading, unreadable } from "../lib/claim.ts";
import { pick } from "../lib/platform.ts";
import { acceptanceStep, requirePassed } from "./support/acceptance.ts";
import type { Run } from "./support/context.ts";
import { acceptTerms, bodyText, existingRelationshipId, openHireReview, openProfessionalDisclosure, saveBillingDetails, settle, startTrial } from "./support/ui.ts";


/**
 * The relationship's state as the redesigned platform exposes it: the skill-decision basis says whether the relationship is in
 * trial, and the workbench reports its phase and evidence state. The old lifecycleState and evidence list are gone.
 */
async function relationshipState(run: Run, page: Page, relationshipId: string): Promise<{ state?: string; evidenceCount?: number }> {
  const summary = await run.platform(page, `/api/relationships/${relationshipId}/workbench`);
  const skills = await run.platform(page, `/api/relationships/${relationshipId}/skill-decisions`);
  const evidence = await run.platform(page, `/api/relationships/${relationshipId}/workbench/evidence`);
  const basis = skills.status === 200 ? pick(skills.json, ["basis"]) : undefined;
  const phase = summary.status === 200 ? pick(summary.json, ["phase"]) : undefined;
  const listed = evidence.status === 200 && Array.isArray((evidence.json as { items?: unknown[] } | undefined)?.items)
    ? ((evidence.json as { items: unknown[] }).items.length)
    : undefined;
  const state = [phase, basis].filter((part) => part !== undefined).map(String).join("/");
  return { state: state === "" ? undefined : state, evidenceCount: listed };
}

acceptanceStep("S3", { covers: ["AE-01-S05", "PG-08", "WC107-R010", "WC107-R011", "WC107-R015"] }, async ({ customer, run }) => {
  requirePassed(run, "S2");
  const { page } = await customer("A");
  // A re-run on the same customers finds the trial already running, which is the state this step proves.
  const relationshipId = (await existingRelationshipId(page)) ?? (await startTrial(page, run.agent.offer)).relationshipId;
  run.setValue("relationshipId", relationshipId);
  const screen = await bodyText(page);
  const platform = await relationshipState(run, page, relationshipId);
  const trialOnScreen = /trial mode/i.test(screen) && /trial ends .*\d+ days? left/i.test(screen);
  return {
    reached: "L3",
    readings: {
      "S3-C1": [
        reading("W1", true, trialOnScreen, "the trial mode and its end date are shown after the page reloads from the platform"),
        platform.state === undefined
          ? unreadable("W2", "the platform exposed neither a phase nor a skill-decision basis for the relationship")
          : reading("W2", true, /trial/i.test(platform.state), `platform phase and basis ${platform.state}; ${platform.evidenceCount ?? "unknown"} work evidence entries (none exist before the agent works)`),
      ],
    },
  };
});

acceptanceStep("S3b", { covers: ["PG-08", "WC107-R011"] }, async ({ customer, run }) => {
  requirePassed(run, "S3");
  const relationshipId = run.value("relationshipId");
  const { page } = await customer("A");
  await openProfessionalDisclosure(page, run.agent.offer);
  const trialOffered = await page.getByRole("button", { name: /review free .*trial/i }).isVisible();
  const refusal = /already|one trial|not available|no longer/i.test(await bodyText(page));
  const platform = relationshipId === undefined ? undefined : await relationshipState(run, page, relationshipId);
  return {
    reached: "L5",
    readings: {
      "S3b-C1": [
        reading("W1", true, !trialOffered || refusal, trialOffered ? "a second trial is still offered" : "no second trial is offered"),
        platform?.state === undefined
          ? unreadable("W2", "the workbench route did not expose the relationship state")
          : reading("W2", true, /trial/i.test(platform.state), `relationship remains ${platform.state}`),
      ],
    },
  };
});

acceptanceStep("S4", { covers: ["AE-01-S06", "AE-01-S07", "PG-10"] }, async ({ customer, run }) => {
  requirePassed(run, "S3");
  const { page } = await customer("A");
  await openHireReview(page, run.agent.offer);
  const hire = page.getByRole("button", { name: /continue to razorpay|confirm hire/i });
  await hire.waitFor({ state: "visible", timeout: 30_000 });
  // The invoice details are saved first: the Hire command stays closed until they are.
  await saveBillingDetails(page);
  const closedBeforeAccepting = await hire.isDisabled();
  const version = /contract version\s+(\S+?)\./iu.exec(await bodyText(page))?.[1];
  const link = await page.getByRole("link", { name: /employment contract/i }).first().getAttribute("href");
  await acceptTerms(page);
  const openAfterAccepting = await hire.isEnabled();
  const contract = link === null ? undefined : await page.request.get(link);
  const contractText = contract === undefined ? "" : await contract.text();
  const linkedVersion = link === null ? undefined : new URL(link, "https://placeholder.invalid").searchParams.get("termsVersion");
  return {
    reached: "L3",
    readings: {
      "S4-C1": [
        reading("W1", { closedBeforeAccepting: true, openAfterAccepting: true }, { closedBeforeAccepting, openAfterAccepting }, "the Hire command is closed until the contract is accepted, then opens"),
        version === undefined || linkedVersion === null || contract === undefined
          ? unreadable("W2", "the contract version or the Employment Contract link was not readable on the Hire review")
          : reading("W2", { version, contractOpens: true }, { version: linkedVersion, contractOpens: contract.status() === 200 && contractText.length > 0 }, "the contract the customer opens is the version the checkout names"),
      ],
    },
  };
});
