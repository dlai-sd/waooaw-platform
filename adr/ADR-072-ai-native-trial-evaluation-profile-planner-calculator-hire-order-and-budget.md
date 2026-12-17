# ADR-072 — AI-Native Trial: Evaluation Profile, Shared Bounded Planner, Goal Calculator Tool, Output Schema, Hire Ordering And Trial Budget (WC-220; Amends ADR-059, ADR-062, ADR-066)

**Status:** ACCEPTED - Founder, 2026-12-17: budget and limit approved ("i approve it from budget perspective and limit. rest is with you"); the remaining design is delegated to the Chief Enterprise Architect, as recorded here  
**Date:** 2026-12-17  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW); C-001 (human override); C-048 (non-exploitation); C-049 (honest limitation); C-101 (AI-Native Operation)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-17 on budget and limit, remaining design delegated), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-220 (R002, R050 and the Enterprise Architect requests ER-1, ER-2, ER-4, ER-5, ER-6 of the Chief Solution Architect's specification index); Founder decisions D1 to D8, FR-4, FR-14, FR-15 (accepted by the Founder on 2026-12-17)  
**Amends:** ADR-059 section C (C.1 wording of "external effect", C.2, C.5; adds C.7 the trial evaluation profile; C.4 and C.6 are unchanged); ADR-062 section 4 (the closed catalogue of nine tools becomes a closed catalogue of ten); ADR-066 (additive: a platform-level trial budget window, and use of the relationship's `TRIAL` account for trial model and observation spend)  
**Relates to:** ADR-034, ADR-043, ADR-052, ADR-065, ADR-070, ADR-071; C-090  
**Companion record:** `architecture/reference/components/ai-native-trial-implementation-start-here.md` and the eight `ai-native-trial-*-build-pack.md` files beside it

---

## Context

The Founder approved WC-220 (2026-12-17): any registered customer starts a trial in which the digital marketing professional evaluates the business and proposes a plan; the customer hires by package; goals are locked and operation begins after payment; the trial is an acquisition opportunity capped at 200 rupees of model and observation spend (a sales and marketing cost). Every agent and touchpoint must be AI-native (D6).

The Chief Solution Architect's review (2026-12-17) found that the approved ADR-059 forbids exactly what an AI-native trial needs:

- **C.1:** "no skill with an external effect (a tool, a post, a spend, a provider or account action) is accepted without the customer".
- **C.2:** a trial conversation skill "declares no tool".
- **C.5:** the Professional Runtime trial path "is deterministic with no model and no paid call".
- `TrialDemonstrationService` (`src/professional-runtime/evaluation_workflow.py`) refuses a capability that is `paid`.

Further findings from code: the tool catalogue is closed at nine (ADR-062 section 4); the experience block is locked to five additive fields by `test_wc174_modes_and_boundaries.py`; the delivered hire setup saves the goal `ACCEPTED` before the contract and payment; `convert_to_paid` is not wired to the hire; the credit guard's `estimate` holds nothing, while reservations against a bounded grant lot do.

The purpose of C.1 is that **the customer is never bound to an effect, a cost or a data release they did not accept**. The trial evaluation changes none of those: every tool in the evaluation set is a read with no effect on the customer's accounts; the model and observation cost is the platform's acquisition cost, not the customer's money; and the customer is told, and records a notice, before anything is read. This ADR keeps that purpose and makes it explicit, instead of leaving a literal reading of "tool" and "spend" to forbid it.

## Decision

### 1. Trial evaluation profile (ER-1, R050; amends ADR-059 C.1, C.2, C.5; adds C.7)

**C.1 clarified.** An *external effect* is an effect on the customer, the customer's accounts or money, or a third party: a post, a message, a spend of the customer's money, a provider or account action, a write to a customer-owned system. A **platform-borne advisory effect** is not an external effect: a read through the closed tool catalogue with no write, send, publish, pay or store on the customer's behalf, and model or observation cost borne by the platform within a bounded trial grant.

**C.7 The trial evaluation profile.** A relationship in `TRIAL_ACTIVE` may run the **evaluation set** the adapter manifest names (for the digital marketing professional: `CUSTOMER_PROFILING`, `MARKET_RESEARCH_AND_MATURITY`, `ACCOUNT_SETUP_AND_HEALTH`, `COMPETITIVE_INTELLIGENCE`, and the planner of decision 2) with these conditions, all fail-closed on any unknown:

(a) the relationship is `TRIAL_ACTIVE`, its trial binding is active and unexpired, it is not stopped, and the mode `TRIAL_ADVISORY` resolves from the authoritative relationship and billing state; an unresolved mode or unconfirmed expiry denies every costed tool;
(b) only tools listed in the adapter's `trial-tools.v1.json` run (default deny); for the digital marketing professional: `context.read`, `observe.read`, `ledger.read`, `llm.complete`, `policy.check`, `credit.estimate`, and `goal.calculate` (decision 3); `contact.read`, `media.estimate` and `media.render` are denied in trial;
(c) every model and observation cost is a **reservation against the relationship's `TRIAL` grant lot before the call and a settlement after** (decision 6); the lot is the hard bound;
(d) the **public-observation notice** (DMA-IND-011) is recorded before any `observe.read`; it replaces per-skill acceptance **for the evaluation set only**, because that set has no external effect;
(e) no connection, credential, contact data, media render or executor is available in trial; any account connection is offered, never required, read-only and consented;
(f) the `TRIAL_ADVISORY` mandate of C.4 is unchanged: advisory actions only; a goal stated in conversation stays a proposal with provenance `INFERRED_PENDING_CONFIRMATION`; no contract, Decision Space or verified goal is fabricated;
(g) model use goes only through governed inference (ADR-065) with its PII scrub and one-tier fallback; Emergency Stop and the skill kill switch apply to every trial invocation;
(h) the profile is switchable: a Founder switch returns the trial to the deterministic ADR-059 reply, and the profile is unavailable for `ACTIVE` (hire) relationships.

**C.2 amended.** A skill is a trial evaluation skill iff it is in the manifest's evaluation set and every tool it declares for the operation is in `trial-tools.v1.json`. (The derivation of the conversation skill, `CUSTOMER_PROFILING` 1.0.0, is unchanged.)

**C.5 amended.** The sentence "the Professional Runtime Trial path is deterministic with no model and no paid call" is replaced by: the trial path has no external effect, runs only the trial-safe tool set, and its model and observation spend is a reservation against a bounded platform grant.

**C.6 unchanged.** The customer still must accept the contract, the Decision Space and budget, the verified goal, every skill with an external effect, credentials and integrations, and every plan and publication approval.

**`TrialDemonstrationService`.** Its refusal of a `paid` capability becomes: refuse a capability that has an external effect, or whose cost is not covered by the trial grant lot; allow a capability listed in the trial tool data whose cost is platform-borne.

### 2. Shared bounded planner (R002)

One platform-generic planner mechanism, declared by each agent's manifest as data (R047): per turn it chooses among `OBSERVE`, `ASK`, `PROPOSE`, `WAIT` and `CELEBRATE`; it uses only declared tools; it takes 6 steps per run by default and never more than 12 (`tool_loop.py`); it records a replayable turn record (what it saw, concluded, asked and why, what changes if answered, its delight moment). The delivered skills remain governed capabilities with their contracts, tool declarations and guard rails; there is **no base class** and no rewrite of the 41 skills. The planner extends the tool loop (ADR-062) and the conversation layer (ADR-070); it does not replace the router or the journey planner.

**OWASP agentic controls adopted:** page text is data, never instructions; tool allow-lists and task-scoped limits; no autonomous irreversible action (trial has no external action at all); step, credit and time bounds; per-turn records for audit and replay; inter-agent messages carry no authority. (The industry references are from web results and are to be verified against primary sources before the standard cites them.)

### 3. Goal calculator as a tenth tool (ER-2; amends ADR-062 section 4)

The closed catalogue becomes ten: the nine of ADR-062 plus `goal.calculate`. It is a **generic, pure, deterministic** funnel-range calculator: closed request and response schemas (no free text), no I/O, no model, no network; it is handled in the Professional Runtime tool handlers (`tool_handlers/goal.py`, new). It returns a range with basis and horizon and **never a single number**; each input carries an evidence class (observed, owner-confirmed, benchmark, assumed); monotonic in package capacity. A second model may only **block** an over-claim, never raise a number. It is trial-safe. The method (R003): a funnel with input ranges, updated by the owner's own history; learning across customers is deferred and needs the Founder's consent (WC214-R026). The benchmark source list remains a separate record to be verified (FR-5, FR-6); no source is chosen here.

### 4. Output window schema (ER-4)

A **sibling** schema `experience-output.v1` with an additive `outputs=` capability key. The experience block is left untouched (a test locks it to five additive fields). Components are declared data drawn by shared code; no model-written code is ever rendered; an undrawable output falls back to a plain card; the output window has no command buttons (R013).

### 5. Hire ordering and the trial-originated hire (ER-5; FR-15 accepted)

For a hire that carries `fromTrialId`: the goal stays `PROPOSED` until the **post-payment confirmation turn**, which makes it `CONFIRMED`; the delivered behaviour of saving the goal `ACCEPTED` before the contract and payment does not apply to a trial-originated hire. A trial-originated hire remains **a new relationship** (as delivered: a trial relationship cannot enter hire setup), linked by `fromTrialId` and `carriedFromRelationshipId`, with an explicit carry-over of the trial picture and previews. **FR-4 accepted:** a conversion offer applies to a payment confirmed on or before the trial end, worded exactly as billing computes it.

### 6. Trial budget (ER-6; FR-14 accepted; amends ADR-066 additively)

- **Per trial:** billing credits the trial's `TRIAL` account with one `GRANT` lot of 20,000 paise (200 rupees) through the existing `credit_trial_grant`; the amount is a Founder-governed grant pricing version, not a code constant; the lot window equals the trial window. Spend is released in engagement tranches by a pure function of timeline events; the cap is a ceiling, not a target. No new ledger.
- **Platform-wide:** a windowed `TRIAL_DAILY` budget level (a ceiling per India-time day) with a queue and the Founder switch `trial_admission_enabled`; at the ceiling new trials are queued with an honest message, never refused silently.
- **Hire start:** the payment provider's confirmation time is recorded as the hire start date (I2).
- **FR-14:** the customer sees plain limits only; the disclosure carries the rupee field either way.

### 7. Open items of the specification packs decided here (Chief Enterprise Architect, delegated)

| Item | Decision |
|---|---|
| OI-2.1 output schema | Sibling schema `experience-output.v1` (decision 4) |
| OI-3.1 order of approvals | This ADR is accepted first; it legalises trial reads and bounded model spend, so stories 2 and 3 may be authorized once the specifications are approved |
| OI-3.3 injection screen | Rules first (a closed rule list over observed text); a model check is added only if the hostile-page fixtures show misses |
| OI-4.4 trial profile | Decision 1 |
| OI-5.3 calculator host | Tenth tool (decision 3) |
| OI-6.2 and OI-6.6 hire | Decision 5: the goal stays `PROPOSED` for a trial-originated hire; a new relationship linked by `fromTrialId` with carry-over by reference |
| OI-8.3 conformance cut-over | The conformance check applies to the first Work Contract created after the control lands, and to any earlier contract that declares the marker |
| OI-8.6 the standard | `standards/AI-NATIVE-STANDARD.md`, with measurement v1 as the declared-tool proxy of its section 3 |

Items that remain with the Founder: FR-1, FR-2, FR-3, FR-5 to FR-11 and FR-13 of WC-220.

## Alternatives Considered


| Alternative | Decision |
|---|---|
| A1. Keep ADR-059 as is: a deterministic trial with no model | Rejected: contradicts the Founder's D2 and D6 and removes the trial's value as the acquisition opportunity |
| A2. Make the customer accept the evaluation skills one by one | Rejected: friction before value, and the set has no external effect; the notice is the informed consent that matters |
| A3. Charge the customer a small fee for the evaluation | Rejected: Founder decision D2 (the trial is acquisition cost) |
| A4. Give the trial the full paid capability set | Rejected: external effects and customer spend need acceptance (C.6) |
| A5. Run the evaluation outside the platform's governed inference and gateway | Rejected: loses the PII scrub, the budget bound and the audit |
| A6. A base class every skill inherits | Rejected: behaviour comes from the loop, evidence and policies, not an inheritance tree; forces a rewrite of 41 skills |
| A7. Keep the catalogue at nine and host the calculator as a skill operation | Declined as the default (a stated fallback remains); a pure tool is reusable by every agent and testable in isolation |
| A8. Extend the experience block to v3 for outputs | Rejected: the block is locked by a test and would break the declared boundary; a sibling schema is additive |
| A9. Accept the goal before payment, as delivered | Rejected: D4 and I1 (goals lock after payment) |

## Consequences

- Story 2 (trial tools and mode check) and story 3 (planner) are unblocked once this ADR is accepted; story 4 depends on decision 3; story 5 on decisions 5 and 6.
- The Platform IT Expert must show, before building, that the AI Runtime and observation reservations resolve to the relationship's `TRIAL` account and are refused when the lot is exhausted; if they resolve elsewhere the fix is a routing rule on the reserve port, not a second ledger (pack 4, OI-4.1).
- The trial can now cost up to 200 rupees: the platform-wide ceiling, the identity binding set to `ENFORCE`, the queue and the Founder pause switch are the exposure controls.
- Reversibility: the Founder switch of C.7(h) restores the deterministic trial; the tenth tool is removable by an addendum; the sibling schema is additive; the budget grant is data.
- Risks accepted: a model-driven trial is less predictable than a deterministic reply (bounded by steps, tools, budget and replay tests); calibration of ranges is unproven until pilots (ranges are shown wide and say "still learning"); declared-tool proxies can be gamed (replay evidence is added).

## Tests And Gates

Specified in the build packs: tool denial for every tool outside the set (pack 4 T4-01 to T4-05); reservation routing and cap (T4-06 to T4-11); planner step limit, declared tools, hostile-page refusal and replay (pack 3); calculator range, monotonic, evidence classes (pack 5 T5-01 to T5-06); renderer refusal of undeclared components and the fixture agent (pack 2); hire ordering and payment time (pack 6 T6-04 to T6-09). The acceptance of this ADR (2026-12-17) and the Founder's approval of the specifications (WC220-R004) are gates before any `src/` file of WC-220 stories 2 to 5; implementation also needs the Founder's current-session authorization.
