# Synthetic testing: manifest and execution protocol

This directory is the single place that tells Platform IT Expert (PIE) and `waooawSyntheticTester` (the Dot) what to test, as whom,
against what expectation, within which limits, and where to record what was found. It holds **pointers and rules only**. Dossiers,
personas, state machines, acceptance plans and criteria stay in their own authoritative files and are never copied here.

| File | Purpose |
|---|---|
| [instructions.v1.yaml](instructions.v1.yaml) | The five business-level instructions and, for each, the customer state, persona, dossier, expected outcomes, evaluation criteria, safety limits, budget and evidence |
| [register/customers.md](register/customers.md) | Which synthetic customer is in which lifecycle state, and what testing has changed it |
| [register/defects.md](register/defects.md) | Confirmed defects, the independent retest of each, and the verdict |
| [register/runs.md](register/runs.md) | One line per testing run: who, which instruction, which customer, outcome |

## How the Founder uses it

Say one sentence, for example "Test the DMA trial", "Test direct hiring", "Explore customer experience and retest defects".
The tester finds the instruction by its `id` in `instructions.v1.yaml`, follows it, and records the run. The Founder does not need to
name files, customers, dossiers or budgets; the instruction carries them.

## Rules for the Dot (ordinary customer behaviour only)

1. **Browser only.** Work like a customer at `https://cp.demo.waooaw.com`. No Docker, Playwright scripts, API calls, console snippets, cookie transfer or infrastructure commands. Other hosts are out of scope; never use Production or UAT.
2. **Sign in** with the **Synthetic Customer Sign-in** button on the login page, using the credential approved by the Founder in 1Password. Never ask for, store, display or paste a password, one-time code, authenticator secret, token or cookie.
3. **Authentication events are findings, not obstacles.** If the session expires you are sent to the login page: sign in again once. If you are asked for a one-time code, stop and record `MFA_CHALLENGE`; do not look for a workaround. If you see rate limiting (`AUTH_RATE_LIMITED`, retry-after), stop, wait for the stated time and record it. Allow at most 3 sign-ins per customer per run.
4. **Stay inside the instruction.** Use only the customer, persona and dossier it names. Do not start a trial, hire, payment, connection or Emergency Stop unless the instruction marks that step `state_change: allowed` **and** the Founder has recorded state-changing authority for the customer in [register/customers.md](register/customers.md). Several of these steps cannot be undone.
5. **Safety stops.** Stop the run and record it if you see: a real payment prompt; a request for your own phone number, email or any real person's data; anything that would send a message outside the sandbox; a host other than Demo; a credential or secret on screen; or the customer's own message or AI allowance showing as used up. Never top up or work around an allowance.
6. **Evidence.** For each step record the UTC time, customer, what you did, what you saw, and a screenshot that shows no credential, code or session value. A defect needs numbered reproduction steps, expected against actual, and any reference or correlation number shown on the page. Cut anything sensitive from the screenshot instead of keeping it.
7. **Do not read the answer first.** Dossier facts are for playing the business owner. Do not open `held-out.v1.json` or the scenario answers when playing a persona.

## How PIE uses it

PIE is the maintainer. When a run finds a defect, PIE confirms it in [register/defects.md](register/defects.md) (`CONFIRMED`), fixes it under its own work contract, and records `FIXED` with the pull request. **Only an independent retest by the Dot, in a later run, moves a defect to `RETEST_PASSED`**; PIE's own check is recorded separately as `PIE_VERIFIED` and never replaces it. Limitations that belong to the Dot or its tooling are recorded as `TESTER_LIMITATION` and do not trigger application changes.

## Cumulative knowledge, kept simple

- **Customer lifecycle tracking** is the table in `register/customers.md`: one row per customer, updated whenever a run changes its state.
- **Confirmed defects and retests** are rows in `register/defects.md`; a defect is never deleted, only closed with its retest evidence.
- **Run history** is one line per run in `register/runs.md`.
- Each new instruction or profession is a new block in `instructions.v1.yaml` that points at that profession's own dossiers, criteria and acceptance plans. DMA (Digital Marketing Agent) is the first; nothing in the protocol above is DMA-specific.

## Authoritative sources this manifest points at

| Need | Source |
|---|---|
| Customer lifecycle states and transitions | `architecture/reference/state-machines/customer-journeys.v1.yaml` |
| Customer journey steps, claims and verdicts | `validation/acceptance/plans/slice-*.v1.yaml` (architecture: `architecture/reference/acceptance/customer-journey-acceptance-architecture.md`) |
| Business dossiers (the owner to play) | `tests/fixtures/professional-evaluation/wave1/dossiers.v1.json` |
| Visitor personas | `scripts/visitor_simulation/personas.yaml` |
| Professional-intelligence criteria | `tests/fixtures/professional-evaluation/wave1/wave1-criteria.v1.json` (WC-227), plus the WC-225 floors and tunable thresholds the Founder sets on the quality-thresholds screen |
| Product expectations | `work-contracts/WC-157-customer-journey-acceptance-architecture.md`, `WC-220-ai-native-trial.md`, `WC-221-ai-native-trial-recovery.md`, `WC-227-wave1-professional-intelligence-and-employment-value.md` |
| Synthetic safety | `adr/ADR-055-synthetic-acceptance-tenants-and-evidence.md`, `.github/skills/whatsapp-journey-testing/SKILL.md` |
| Sign-in qualification and known limits | `validation/evidence/wc234/qualification-report.md` |
