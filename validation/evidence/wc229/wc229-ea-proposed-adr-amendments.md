# WC-229 proposed ADR amendments and addenda (Enterprise Architect)

> **SUPERSEDED for text by `wc229-adr-amendment-texts-for-review.md`** (revision 3, corrected for the chain model, free-text storage, hold-only estimate, uncertain exposure, top-up conditions and the urgent advisory path). Retained as history. Nothing here is accepted.

**Status of every item: PROPOSED.** Author: Chief Enterprise Architect (INST-004). **Acceptance belongs to the Founder (C-031); an ADR cannot be self-accepted.** Nothing below is in force, built or approved. Text is written to be pasted under the named ADR as a dated amendment when the Founder accepts it. All values named (ceilings, percentages, prices) are configuration records, not decisions of these amendments.

## A. ADR-066 Addendum 1: pooled work capacity (amends ADR-066; extends ADR-034 and the package model of WC-136)

**Authority:** C-088, C-089, C-090, C-091, C-051, C-043, C-038. **Founder decisions preserved:** D6 (allowance basis), D7 (top-up at 25 percent of the monthly hire), the Founder-set minimum margin on GST-exclusive revenue.

1. **One chain, one ledger (unchanged).** Pooled capacity uses the offering-usage chain of decision 1. No service, no second ledger.
2. **Component kinds.** A package may carry a component `WORK_CAPACITY` whose unit is the Professional Work Unit (PWU), and separate components `STANDING_DUTY_ENVELOPE`, `CONVERSATION_ENVELOPE` and `CONTINUITY_RESERVE`. Allowances remain per component (decision 9); one component never draws on another.
3. **Activity catalogue (declaration of the billing profile, C-088).** `{activityId, competency, weight, threadRecipe[{threadId, maxUnits}], phase}`. A skill block names the activity or component ids it may cause (`billingComponents`, ADR-064); it never states a rupee amount or a weight (decision 3 unchanged).
4. **Weight rule (rejected at configuration).** For every activity, `weight x pwu_ceiling_paise` must be at least the sum over its thread recipe of the Thread Catalog rate times `maxUnits`. `pwu_ceiling_paise` is a Founder-configurable platform value. WBE rejects a violating activity.
5. **Pooled floor test (C-089, at configuration).** A package is authorised only if the worst-case cost (pool units times `pwu_ceiling_paise`, plus the ceilings of the standing-duty, conversation and continuity components, plus fixed items) is within the configured sizing share of the period cost cap, where the cap is `floor((100 - minimum_margin_pct) percent of GST-exclusive net)` with the minimum margin read from the Founder-set platform configuration. No margin literal appears in code.
6. **Weighted consumption.** `reserve` and `settle` accept a positive integer number of units per call and are atomic against the component balance and the period cost cap. Replay is idempotent by the existing key.
7. **Ladder and attempt limits.** The ladder of decision 4 is unchanged: one controlled automatic retry inside the allowance; a further attempt returns `NEEDS_OWNER_YES` and, if agreed, consumes units again. The per-activity ceiling is therefore two automatic attempts.
8. **Closed reasons.** The set of decision 2 gains `PERIOD_COST_CAP` (the per-hire per-period cost cap). `ITEM_CEILING` applies to the per-activity ceiling.
9. **Restore.** A `restore` operation writes a compensating entry that returns units to the pool with a closed reason (`FAILED`, `PARTIAL`, `REJECTED_DEFECT`, `OWED_DEFERRAL`) and references the original settlement. Nothing is updated or deleted. `release` still frees an unsettled reservation. Restoration of work after settlement never changes a receipt.
10. **Work state.** The activity receipt records a closed work state: `UNATTEMPTED`, `FAILED`, `PARTIAL`, `REJECTED_DEFECT`, `REJECTED_PREFERENCE`, `DELIVERED`. The customer remedy follows the state; it never depends on WAOOAW's margin position.
11. **Margin read model.** A derived per-hire per-period view over settlement receipts (each cost event once, keyed by reservation id), late settlements (decision 5, absorbed by the platform), invoices and credit notes computes realised margin and a status `COMPLIANT` or `SHORTFALL_RECORDED` with a closed cause code. It is never supplied by an agent and never changes an invoice. **No code path may override the margin floor for a hire, package or period.** Only a Founder Action on the global minimum margin changes it (C-089).
12. **Owner language.** No unit name, including PWU, reaches the owner (decision 6, C-051). The balance line is composed in the owner's operational language from the professional's plan and the remaining units, at regular intervals and at material thresholds.
13. **Allowance basis.** The granted allowance of a pooled component is the lesser of the D6 allowance (reverse-journey estimate plus 50 percent, when measured) and the margin-capacity bound of item 5; the basis is recorded on the component grant. A reduction for an existing customer during a contract is a price change (C-090).
14. **Top-up.** D7 stands: price at 25 percent of the monthly hire; contents are the largest unit count that keeps the minimum margin after payment fee and the configured contingency; WBE rejects a configuration that cannot; none is sold while a pilot runs without a customer price; a top-up never funds ad spend.
15. **Enforcement mode.** The only production mode is ENFORCE. A cost-bearing capability is rolled back by switching it off; a failed switch reload keeps it off.

**Consequences:** additive records and one read model; no new service; weighted reserve and `restore` are the compatible extensions. **Rejected alternatives:** fixed per-component quantities (removes the owner-visible flexibility the Founder requested, and is not adopted as a fallback); a second pooled ledger (two money ledgers); a per-hire margin exception (forbidden by C-089); CE enforcement of margin (CE bounds the customer's spend, not WAOOAW's cost).

## B. ADR-068 Amendment 1: lesson metadata, uniqueness and observation metric record (amends ADR-068 decisions 7 and 9)

**Authority:** C-049, C-059, DP-005, DP-007.
1. **Lesson metadata (additive, optional, read-compatible).** A lesson row may carry `applicability` (closed tags: skill, metric, population, interval), `confidence` (closed scale), `measurementScopeRef` and `supersedes` (a lesson id). Existing rows read as null.
2. **Append-only supersession.** A superseded or contradicted lesson is represented by a new row referencing the old; whether a lesson is active is a **computed** read-model filter. No update or delete path is added.
3. **Single-use prediction.** A prediction is reconciled at most once, enforced by a database uniqueness constraint on the reconciliation's prediction id. A result insert and its reconciliation are idempotent as a pair under the existing idempotency key, so an interruption between them recovers without duplicating either row.
4. **Corrections.** A correction of a result is a successor row; a lesson derived from the superseded result is excluded from later requests and any plan that cited it is flagged for revision.
5. **Applied-lesson link.** The link is the existing proposal field `learnedFrom` (ADR-074 decision 3); the platform rejects a proposal whose `learnedFrom` ids are not a subset of the lesson ids in its request.
6. **Observation metric record.** `observation_facts` gains, additively, `metric`, `unit`, `population`, `numerator`, `denominator`, `interval_start`, `interval_end`, `time_zone`, `aggregation_type` and `revision`; a correction is a successor fact. Owner-stated counts are stored with provenance `OWNER` or `SAID`, never `OBSERVED`.
7. **Unchanged:** no cross-customer pooling, even anonymised (decision 8); retention (decision 6, counsel to confirm); the minimum-data rule (below the minimum, scores return `not_enough_data`).

## C. ADR-074 Amendment 1: continuity mode and plan validation (amends ADR-074 decisions 1 and 4)

**Authority:** C-051, C-049, C-048, AD-022, ADR-065, ADR-066 decision 6.
1. **Continuity mode.** `EngagementPolicy` gains a mode selected when the conversation envelope returns `DENY` with `ALLOWANCE_REACHED`: the turn reserves from the `CONTINUITY_RESERVE` component instead of the conversation envelope. Tier selection follows AD-022 for the prompt class and ADR-065 decision 4 (one tier down at most, stated in the result); brevity is a layer-6 limit; a disclosure line is shown to the owner.
2. **Essential set.** Stop, pause, resume, terminate, approve, reject, status and platform-composed notices are deterministic and are never metered or blocked (ADR-066 decision 6, ADR-070).
3. **Exhaustion.** When the continuity component is exhausted the owner receives a platform-composed notice (no inference); an urgent owner request raises `ESCALATE` through the delivered alert policy; the essential set remains live.
4. **Plan validation port.** The planner's `PLAN` output of type `CAPACITY_PLAN` is validated by a reusable port before the owner sees it: planned units plus reserve not above the pool; activities within admitted capability, consent and channel; reallocation, reserve and experiment bounds read from the professional's declaration; every item cites objective and evidence. The port contains no professional-specific identifier.
5. **Decision trace.** Plan versions and delegated reallocations are recorded in the replayable turn record (decision 8).

## D. ADR-069 Addendum 1: capability admission procedure (extends ADR-069 and ADR-063 decision 4)

1. **Procedure for any new operation:** (a) if its effect class is `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST` or `RESERVATION`, or it is a deletion or a new executor, an ADR addendum by the Enterprise Architect; otherwise a publication-contract amendment by the Solution Architect; (b) the closed operation list and the `REAL_WORK_EXECUTE_STEP` binding; (c) a `SandboxGuard` family on by default, lifted only by the Founder per family, relationship and environment; (d) Thread Catalog entries before any cost (C-091); (e) skill block `operations[]` and `billingComponents`; (f) manifest digest admission (ADR-064); (g) Founder lift.
2. **Candidates, in dependency order (none admitted by this addendum):** Instagram carousel and reel formats and caption limits (publication-contract amendment, same effect class `PUBLIC_POST`); Facebook media; website publish; audience upload and deletion; Google Ads execution. Website publish, audience upload and Google Ads each need their own addendum and, where the pack names it, counsel.
3. **Format validation (admitted operations):** unsupported media type, asset count or caption length is refused before any provider call with a disclosed reason, inside pre-flight.

## E. ADR-061 Addendum 1 (deferred until the Founder chooses video, voice or avatar; FD-6): safety of non-image media

1. Video, audio and avatar each need their own scanner adapter qualification before their registry rows are enabled (ADR-061 already states they are separate decisions).
2. The first build remains images; `mediaUploads` stays off until the qualification level is reached or counsel has answered.
3. A written, revocable owner consent is required for any likeness or voice; any cloned voice or avatar of a person needs counsel.
4. Provider, model and tokenizer selection for these kinds is a technology selection and needs an authorised ADR; this addendum selects none.

## F. ADR-071

No amendment. New deliverables are payload types under existing kinds. A new or retired stable skill id is the only vocabulary amendment WC-229 could cause.
