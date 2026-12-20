// Implements: architecture/reference/acceptance/customer-journey-acceptance-architecture.md §4 Run Lifecycle step 7
// Constitutional basis: C-059 (Implementation Traceability)
import { test } from "@playwright/test";
import type { Browser, BrowserContext, Page } from "@playwright/test";
import type { PlanStep } from "../../lib/plan.ts";
import { planStep } from "../../lib/plan.ts";
import { BlockedByFlag, NotCovered, executeStep, readOutcomes, recordOutcome } from "../../lib/step.ts";
import type { StepResult } from "../../lib/step.ts";
import { getRun } from "./context.ts";
import type { Run } from "./context.ts";
import { completeRegistration, dismissWelcome, sandboxNumberFor, signIn } from "./ui.ts";

export interface StepContext {
  run: Run;
  step: PlanStep;
  browser: Browser;
  /** A signed-in page for the synthetic customer; provisioning problems are reported as a blocked step, not a failure. */
  customer(label: "A" | "B"): Promise<{ page: Page; context: BrowserContext }>;
  /** A page with no session, for what an anonymous visitor sees. */
  visitor(): Promise<Page>;
}

export interface StepMeta {
  covers: string[];
  retries?: number;
  /** A step that sends many real messages needs more than the default 240 seconds. */
  timeoutMs?: number;
}

/** The step needs earlier state; if that step did not pass, this one reports NOT-COVERED rather than guessing. */
export function requirePassed(run: Run, stepId: string): void {
  const earlier = readOutcomes(run.out).find((outcome) => outcome.stepId === stepId);
  if (earlier === undefined || !["PASS", "FLAKY"].includes(earlier.verdict)) {
    throw new NotCovered(`prerequisite step ${stepId} did not pass (${earlier?.verdict ?? "not run"})`);
  }
}

export function acceptanceStep(stepId: string, meta: StepMeta, body: (context: StepContext) => Promise<StepResult>): void {
  // A step that belongs to another journey is skipped, so one spec tree serves every journey plan.
  const declare = getRun().plan.steps.some((candidate) => candidate.id === stepId) ? test : test.skip;
  declare(`${stepId} covers ${meta.covers.join(", ")}`, async ({ browser }) => {
    if (meta.timeoutMs !== undefined) {
      test.setTimeout(meta.timeoutMs);
    }
    const run = getRun();
    const step = planStep(run.plan, stepId);
    const opened: BrowserContext[] = [];
    const context: StepContext = {
      run,
      step,
      browser,
      async customer(label) {
        const problem = await run.provision();
        if (problem !== undefined) {
          throw new BlockedByFlag(problem);
        }
        const browserContext = await run.context(browser, label);
        opened.push(browserContext);
        const page = await browserContext.newPage();
        await page.goto("/home");
        if (page.url().includes("/login") || page.url().includes("/api/auth")) {
          const customer = run.state.customers[label];
          if (customer === undefined) {
            throw new BlockedByFlag("synthetic customer is not provisioned");
          }
          await signIn(page, customer);
          // Customer A registers with the run's sandbox number so a WhatsApp message from it reaches A's relationship (see
          // sandboxNumberFor); the platform answers a synthetic customer with its fixed test code and sends no verification message.
          await completeRegistration(page, customer, label === "A" ? sandboxNumberFor(customer) : undefined);
          await run.saveSession(browserContext, label);
        }
        await dismissWelcome(page);
        return { page, context: browserContext };
      },
      async visitor() {
        const browserContext = await browser.newContext({ baseURL: run.profile.origins.web });
        await run.correlate(browserContext);
        opened.push(browserContext);
        return browserContext.newPage();
      },
    };
    const outcome = await executeStep(step, () => body(context), { retries: meta.retries ?? 0 });
    for (const browserContext of opened) {
      await browserContext.close();
    }
    recordOutcome(run.out, outcome);
  });
}
