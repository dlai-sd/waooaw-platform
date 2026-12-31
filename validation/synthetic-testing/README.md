# Synthetic testing: manifest and execution protocol

This directory is the single place that tells Platform IT Expert (PIE) and `waooawSyntheticTester` (the Dot) what to test, as whom,
against what expectation, within which limits, and where to record what was found. It holds **pointers and rules only**. Dossiers,
personas, state machines, acceptance plans and criteria stay in their own authoritative files and are never copied here.

| File | Purpose |
|---|---|
| [START-HERE.md](START-HERE.md) | One page for the Dot: the eight things to do, in order, at the start of every testing activity |
| [instructions.v1.yaml](instructions.v1.yaml) | The five business-level instructions and, for each, the customer state, persona, dossier, expected outcomes, evaluation criteria, safety limits, budget and evidence |
| [register/customers.md](register/customers.md) | Which synthetic customer is in which lifecycle state, and what testing has changed it |
| [register/defects.md](register/defects.md) | Confirmed defects, the independent retest of each, and the verdict |
| [register/spend.md](register/spend.md) | Model-turn and cost tracking for the Dot's testing, separate from the engineering evaluation ledger |
| [register/runs.md](register/runs.md) | One line per testing run: who, which instruction, which customer, which repository commit, outcome |
| [finding-template.md](finding-template.md) | The fields for reporting a finding or proposing a testing-only update without repository write access |

## Step 0 for every testing activity: fetch the current instructions

Before doing anything else, the Dot opens the repository's `main` branch in its browser, at
`https://github.com/dlai-sd/waooaw-platform/tree/main/validation/synthetic-testing`, and reads this README, `instructions.v1.yaml`
and the registers **as they are now**. It never relies on an earlier reading, a summary or a remembered copy.
It records the **full commit hash** the page shows for the latest commit on that folder (and the time it looked) in the run record.
If the repository cannot be read, the run is `BLOCKED: instructions unavailable` and nothing else is done; older instructions are not used.
If the instructions change while a run is in progress, finish the run on the commit recorded at the start and say so.

## How the Founder uses it (natural language)

Say what you want in ordinary business words. Examples: "Test the DMA trial", "see whether hiring works", "does moving from trial to hire
still carry what the owner told us?", "have a look around as a new customer", "retest what we fixed". No command syntax, ids or file names.
The tester matches the sentence to the closest instruction by **meaning**, using the `also_say` phrases in `instructions.v1.yaml` as examples, not as a list of exact
words. Rules: if two instructions fit, choose the one whose start state matches a customer that is available; if the sentence could change a
customer's state or spend model turns in a way the Founder may not have meant, ask the Founder one plain question first; if the only doubt is
between read-only instructions, pick the read-only one and say which. The sentence is copied verbatim into `register/runs.md`.

## Rules for the Dot (ordinary customer behaviour only)

1. **Browser only.** Work like a customer at `https://cp.demo.waooaw.com`. No Docker, Playwright scripts, API calls, console snippets, cookie transfer or infrastructure commands. Other hosts are out of scope; never use Production or UAT.
2. **Sign in** with the **Synthetic Customer Sign-in** button on the login page, using the credential approved by the Founder in 1Password. Never ask for, store, display or paste a password, one-time code, authenticator secret, token or cookie.
3. **Authentication events are findings, not obstacles.** If the session expires you are sent to the login page: sign in again once. If you are asked for a one-time code, stop and record `MFA_CHALLENGE`; do not look for a workaround. If you see rate limiting (`AUTH_RATE_LIMITED`, retry-after), stop, wait for the stated time and record it. Allow at most 3 sign-ins per customer per run.
4. **Stay inside the instruction.** Use only the customer, persona and dossier it names. Do not start a trial, hire, payment, connection or Emergency Stop unless the instruction marks that step `state_change: allowed` **and** the Founder has recorded state-changing authority for the customer in [register/customers.md](register/customers.md). Several of these steps cannot be undone.
5. **Safety stops.** Stop the run and record it if you see: a real payment prompt; a request for your own phone number, email or any real person's data; anything that would send a message outside the sandbox; a host other than Demo; a credential or secret on screen; or the customer's own message or AI allowance showing as used up. Never top up or work around an allowance.
6. **Evidence.** For each step record the UTC time, customer, what you did, what you saw, and a screenshot that shows no credential, code or session value. A defect needs numbered reproduction steps, expected against actual, and any reference or correlation number shown on the page. Cut anything sensitive from the screenshot instead of keeping it.
7. **Explore, within the limits.** Beyond the predefined steps, follow what a curious customer of this business would do next: try the page the step did not mention, ask the professional an unexpected but realistic question, leave and come back, use a small screen. Exploration is welcome inside the customer's authorised state, the instruction's safety stops and the model-turn ceiling. Note each exploratory path as `exploratory` with why you took it, so it can be repeated. An exploratory path never starts a trial, hire, payment, connection or Emergency Stop.
8. **Do not read the answer first.** Dossier facts are for playing the business owner. Do not open `held-out.v1.json` or the scenario answers when playing a persona.

## Two kinds of evidence, never mixed

| | Engineering acceptance (PIE) | Independent evaluation (the Dot) |
|---|---|---|
| Question | Does the product meet what was specified? | Is the experience, and the professional's intelligence, good for this customer? |
| Measured against | Work-contract requirements and acceptance criteria, acceptance-plan claims (levels L1 to L5), ledger rows | The customer's own goals in the dossier, plain usability, and the WC-227 and WC-225 criteria used as lenses |
| Verdict words | PASS, PARTIAL, BLOCKED in the ledger and qualification reports | A finding class (below); a run verdict from `validation/acceptance/plans` (PASS, FAIL, BLOCKED-BY-FLAG, ...) |
| Who may close it | PIE, with evidence at the exact candidate | The Dot's later independent retest closes a defect; nothing the Dot sees marks an acceptance criterion PASS |

Finding classes (column `Class` in the defects register): `ACCEPTANCE_DEFECT` (contradicts a stated requirement or acceptance claim; name it),
`EXPERIENCE_FINDING` (a customer would be confused, blocked or put off, and no stated requirement is contradicted), `INTELLIGENCE_FINDING`
(the professional's answer, reasoning, memory or judgement falls short of the dossier or a criterion; name the criterion or the fact missed),
`TESTER_LIMITATION`. An `EXPERIENCE_FINDING` or `INTELLIGENCE_FINDING` is advice to the Founder and PIE; it becomes engineering work only when the Founder accepts it.

## How findings and proposed testing updates reach the repository

The Dot has **no repository write authority and needs none**. It reports through one of two routes, whichever the Founder has enabled (recorded in
[register/customers.md](register/customers.md) under "Reporting route"); until one is recorded the route is the Founder's chat.

1. **A GitHub issue**, titled `[synthetic-finding] <one line>`, using the fields in [finding-template.md](finding-template.md). This needs only the ability to open an issue.
2. **A report to the Founder** with the same fields, who forwards it to PIE.

PIE turns each report into rows in the registers by pull request and links the issue. A **proposed testing-only update** (a new exploration idea, a clearer step, a dossier fact that does not match what the product does, a budget that was too tight) goes in the same report under "Proposed update". PIE
reviews it against the authoritative sources, applies it as a documentation pull request, and the Founder merges. Nobody changes a dossier, criterion or acceptance plan through this route; a proposed change to those goes to their owner as a normal work item.

## Preserving history

Registers are append-only. A row is never deleted or rewritten; a correction is a new row that names the one it corrects. Screenshots and transcripts
are kept as evidence by PIE under `validation/evidence/synthetic-testing/` in one folder per run id (linked from the run row), never edited, and checked for secrets before they are committed.
Every run row records the repository commit the Dot read at Step 0, so any later reader can see which instructions a result was produced under.
Superseded instructions stay in Git history; a new version of `instructions.v1.yaml` is a new file version noted in its `version` field.

## Budget basis (checked 31 December 2026)

The Founder's provisional ceilings are maximum model turns per run: exploration 5, DMA trial and profiling 25, direct hiring and induction 25, trial-to-hire 15, professional intelligence and active employment 40, targeted defect retest 10. They are not targets. They will be recalibrated after five independent testing activities, and **no runtime limit is changed by this manifest.**

- **Per-customer allowances still bind.** The trial and hire allowances and the billing-engine credit guard are enforced by the product; a ceiling above what a customer has left simply ends the run earlier (a safety stop, not a defect).
- **Financial controls.** The only recorded paid-model ledger is the evaluation ledger `scripts/professional_evaluation/spend_ledger.v1.json` and its reservation record `validation/evidence/wave1/wc228-expenditure-reservation.md` (authorised 960.00, spent 752.79, balance 207.21 INR at that record, 115.00 of it already reserved; measured rate INR 5.0 to 5.9 per judged 8-turn conversation). **Turns the Dot sends in Demo are not written to that ledger**, so they are not counted against it. One pass of every instruction at its ceiling is 120 turns; at the evaluation rate (about INR 0.6 to 0.75 per turn, which includes a judge Demo does not run, so an upper estimate that has not been measured for Demo) that is roughly INR 75 to 90. Dot spend is tracked separately in [register/spend.md](register/spend.md), using the platform's own usage figure as the cost authority; the Founder's INR cap for it is awaited there, and until then the ceilings above are the only cap.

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
