# AI-Native Trial Build Pack 5: Goal Calculator, Per-Package Ranges, Track Composer And Previews

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), after Founder approval and the calculator decision record (R003) |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) |
| Story served | 4 |

## 2. Purpose

Specify the **deterministic goal calculator** as a declared tool, its request and response, the evidence classes, ranges (never a
single number) that are **monotonic in package capacity**, the **second-model over-claim check**, the **goal ladder**, the **track
composer** with its Acting, Watching and Off levels drawn from counted units, the two **meters**, the "Our 90 days" plan, and the
**show-ahead previews**. It states the interface only for benchmark sources: **it does not choose any source** (FR-5) and it does
not choose the calculator's statistical method (the decision record R003 does; this interface fits the recommended funnel with input
ranges updated by the owner's own history).

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R024 (two meters, likelihood in words) | 6.6 |
| WC220-R026 (calculator, evidence classes, over-claim check, thin evidence) | 6.1 to 6.4 |
| WC220-R027 (per-package ranges, monotonic, calibration notice) | 6.5 |
| WC220-R028 (ladder, composer, Acting, Watching, Off) | 6.7, 6.8 |
| WC220-R029 (proposed plan, nothing locks in trial) | 6.9 |
| WC220-R030 (show-ahead previews) | 6.10 |
| WC220-R039 (calibration log, measured costs) | 6.11 |

## 4. What Exists Today (verified 2026-12-17)

| Item | Where | Behaviour that matters |
|---|---|---|
| Tools are a closed catalogue of nine | `src/professional-runtime/tool_catalogue.py` (header: "the closed catalogue of nine tools"; ADR-062 decisions 4 and 5) | A **tenth tool** needs a decision (R050, request ER-2) |
| Deterministic code beside the model | `src/digital-marketing-agent/digital_marketing/skill_profiling.py` `profile_measures` ("code, never the model, and always with its coverage") | The pattern for deterministic computation inside a skill |
| `PROPOSE_GOALS` operation | `tool-declarations.v1.json`: `CUSTOMER_PROFILING` / `PROPOSE_GOALS` with tools `context.read`; WC214-R009 (a `PREDICTION` precedes the `GOAL`; a single number is refused) | The host operation for the proposed goal |
| Improvement ledger | `src/business-platform/Services/Ledger/` (`PredictionRecord` range, confidence word and horizon; error `prediction_range_required`; `ResultRecord`; `ReconciliationRecord` with `InRange` and `ErrorSize`; `BenchmarkRow(Domain, City, Metric, ValueLow, ValueHigh, ValueText, Source, SourceDate, RetrievedAt)`) | The calibration log and the benchmark store already exist |
| Counted units | `src/digital-marketing-agent/contracts/experience-components.v1.json` (`CONTENT_PLAN`, `CONTENT_DRAFT`, `CONTENT_ASSET`, `SOCIAL_PUBLICATION`, `SOCIAL_OBSERVATION`, `AD_BOOST` `UNAVAILABLE`, `PROACTIVE_MESSAGE`; `packageComponents` B1 and B2; C, D, E excluded); `src/billing-engine/meter/component_units.py` | The units the composer gates on |
| Package list | `GET /api/v1/marketplace/agents/{agentType}/versions/{agentVersion}/packages` in `agent-experience-workbench.openapi.yaml` (`MarketplacePackageV1.components[]{componentId, quantity, cadence}`) | The capacity of each published package |
| Goal states | `web/lib/agent-operation.ts` `GoalSkill.state` (`NOT_SET`, `PROPOSED`, `PENDING_CONFIRMATION`, `CONFIRMED`, `REJECTED`); ADR-059 C.4 (a trial goal stays a proposal with provenance `INFERRED_PENDING_CONFIRMATION`) | Trial uses `PROPOSED` (I1) |
| Planning contract | `src/digital-marketing-agent/contracts/planning-contract.v1.json`, `outcome-contract.v1.json` | Goal types and outcome rules |
| Output components | pack 2 (`PLAN_WITH_RANGE`, `SCHEDULE`, `ITEM_PREVIEW`) | Where results are shown |
| Evidence tags | `src/professional-runtime/evaluation_workflow.py` `AnswerTag` | Mapped to evidence classes below |

## 5. What Is New

| # | Item | Owner service |
|---|---|---|
| N1 | `goal.calculate` tool: a generic, deterministic funnel-range calculator with handler `src/professional-runtime/tool_handlers/goal.py` (new) | Professional Runtime |
| N2 | `OverClaimCheck` (second-model judge) | Professional Runtime |
| N3 | Agent data: `goal-ladder.v1.json`, `tracks.v1.json` (track names and minimum viable sets), funnel stages in the domain pack | Agent files |
| N4 | `TrackComposer` (deterministic, generic) | Professional Runtime |
| N5 | Meters and the `PLAN_WITH_RANGE` projection | Business Platform, Web |
| N6 | Preview object state and the preview budget rule | Professional Runtime, Business Platform |

**Decision needed (request ER-2, bundled with R050).** The goal calculator is specified as a tool because R026 requires it to be
declared in the tool declarations and the tool registry, reachable only through the tool loop and trial-safe. The closed catalogue
of nine means a tenth tool needs the Enterprise Architect's amendment of ADR-062. **If that is declined, the fallback is
unchanged in everything below except the host:** the same request and response become the input and output of a **skill operation**
`CALCULATE_GOAL_RANGE` of skill `CUSTOMER_PROFILING`, implemented as deterministic code in the DMA adapter (as `profile_measures`
is), declared in `tool-declarations.v1.json` with read-only tools, and trial-safe because its tools are.

## 6. Component And Interface Contract

### 6.1 The calculator request (R026)

```json
{
  "schemaVersion": "1.0",
  "requestId": "calc_01J9",
  "tool": "goal.calculate",
  "rung": "ENQUIRIES",
  "horizonDays": 90,
  "metric": { "metricId": "enquiries_per_month", "unit": "count" },
  "inputs": [
    { "inputId": "review_count", "low": 62, "high": 62, "evidenceClass": "OBSERVED", "evidenceRef": "obs_g1", "asOf": "2026-12-17" },
    { "inputId": "enquiry_rate", "low": null, "high": null, "evidenceClass": "ASSUMED", "priorRef": "pack:dental_clinic@1#priors.enquiry_rate", "asOf": null },
    { "inputId": "typical_fee", "low": 500, "high": 1000, "evidenceClass": "OWNER_CONFIRMED", "evidenceRef": "fct_fee", "asOf": "2026-12-17" }
  ],
  "funnel": { "funnelRef": "pack:dental_clinic@1#funnel", "criticalStages": ["REACH", "ENQUIRY"] },
  "seasonFactors": [ { "month": "2027-01", "low": null, "high": null, "sourceRef": "pack:dental_clinic@1#season.jan" } ],
  "capacity": {
    "packageCode": "B1",
    "source": "marketplace_package",
    "units": [ { "componentId": "CONTENT_DRAFT", "quantity": 12, "cadence": "MONTHLY" } ]
  },
  "levers": [ { "leverId": "posts_per_week", "from": 2, "to": 3 } ],
  "seed": 20261217
}
```

Rules: a number with no `evidenceClass` is refused; `ASSUMED` inputs must name a pack `priorRef` (a prior is a dated, sourced
domain-pack item, never a model guess); `null` bounds mean "unknown" and are propagated, never replaced by a default; the request
carries only the owner's own relationship data and pack data (no pooled customer data, WC214-R026); `seed` makes a randomised
method reproducible.

### 6.2 The calculator response (R026)

```json
{
  "schemaVersion": "1.0",
  "status": "OK",
  "methodVersion": "funnel-ranges@1",
  "range": { "metricId": "enquiries_per_month", "low": 9, "high": 21, "unit": "count", "horizonDays": 90 },
  "likelihoodWord": "POSSIBLE",
  "internal": { "likelihood": 0.58, "renderToOwner": false },
  "evidenceMix": { "OBSERVED": 3, "OWNER_CONFIRMED": 2, "BENCHMARK": 1, "ASSUMED": 2 },
  "basis": [ { "inputId": "review_count", "evidenceClass": "OBSERVED", "weightWords": "strong" } ],
  "widthDrivers": [ { "inputId": "enquiry_rate", "evidenceClass": "ASSUMED" } ],
  "capacityBound": { "limitedBy": "CONTENT_DRAFT", "quantityAvailable": 12 },
  "whatIf": [ { "leverId": "posts_per_week", "change": "2 to 3", "rangeAfter": { "low": 11, "high": 23 } } ],
  "smallestChange": null,
  "calibration": "STILL_LEARNING",
  "inputsDigest": "sha256:..."
}
```

Guarantees, each tested: (1) the response is a **range with basis and horizon**; there is no field that can carry a single number
(`low` equals `high` is refused as `RANGE_REQUIRED` unless the input was an observed fact); (2) **determinism**: the same request
returns the same response byte for byte; (3) every `range` bound traces to inputs through `basis`; (4) `internal.likelihood` is stored
but `renderToOwner` is always `false` and the web projection omits it (R024); (5) `likelihoodWord` is one of `NOT_SURE_YET`,
`POSSIBLE`, `FAIRLY_SURE`, `VERY_SURE`, chosen by thresholds held as **data** in the agent's `goal-ladder` file (thresholds are
unknown until pilots; see OI-5.2); (6) a **thin-evidence** request returns `status: "NOT_ENOUGH_INFORMATION"` with no range and a
`missing[]` list; the rule is: a critical funnel stage whose only inputs are `ASSUMED` yields `NOT_ENOUGH_INFORMATION`, unless the
agent's file sets a wider-but-honest rule, in which case the range is shown wide and labelled "still learning". The owner then sees
"not enough information yet" and the **one question** that would narrow most (the code names the input with the largest width share).

### 6.3 Evidence classes (R026)

| Class | Meaning | Mapping to the delivered `AnswerTag` |
|---|---|---|
| `OBSERVED` | Read from a public source with source and date | `PUBLIC_EVIDENCE` |
| `OWNER_CONFIRMED` | Stated or confirmed by the owner | `CUSTOMER_CONFIRMED_FACT` |
| `BENCHMARK` | A dated, sourced benchmark (`BenchmarkRow`) | new tag (added by R050 text) |
| `ASSUMED` | A domain-pack prior, dated and sourced | `INFERENCE` is not enough: a prior is its own class |

Range width follows the class mix: only `ASSUMED` inputs give the widest bounds. The class travels with every number to the output
(`PLAN_WITH_RANGE.basis`).

### 6.4 The over-claim check (R026)

Before an owner sees a goal, three gates run in order: **(a) deterministic**: a range exists, basis and source present, no
single number, no likelihood number in the words, the range lies inside `capacityBound`; **(b) vocabulary** (pack 2); **(c) a second
model** (`OverClaimCheck`, a separate `llm.complete` with a fixed checker prompt) that sees the owner-facing wording and the
calculator response and returns a closed verdict `OK`, `OVERCLAIM` or `UNSOURCED` with the offending spans. It can **only block or
require a rewrite**; it cannot create or raise a number. A failed check triggers one rewrite, then the neutral wording "I can
show a range once I know a little more". Its cost is inside the trial budget (pack 4) and its verdict is in the turn record.

### 6.5 Per-package ranges, monotonic and honest (R027, FR-8)

For each **published package** returned by the marketplace packages read, the calculator is run with the **same inputs and the same
method**, changing only `capacity.units` from that package's `components[]`. Rules: no uplift factor depends on the package; a
package can only **cap** (`capacityBound`) the result. **Monotonic property:** if package B has at least the quantity of every unit of
package A, then `range.low(B) >= range.low(A)` and `range.high(B) >= range.high(A)`. A property test samples random requests and
random capacity increases and asserts it. The view says the ranges are still being calibrated (`calibration: STILL_LEARNING`).
Showing per-package ranges to a trial customer is FR-8 (the contract recommends yes, with the same method for every package).

### 6.6 The two meters (R024)

| Meter | Shows | Source | Rendered as |
|---|---|---|---|
| How well I know us | picture completeness | `profile_measures` (`completenessPercent`, with coverage; code, not model) | a bar and a word (`JUST_STARTED`, `SOME`, `WELL`, `VERY_WELL`); the percentage is not shown |
| How likely the goal | likelihood | `likelihoodWord` | the word only ("fairly sure", "not sure yet") |

The numeric likelihood is stored internally and never serialised to a client; a test inspects the web projection and the rendered
DOM for any digit near a likelihood word.

### 6.7 The goal ladder (R028)

Declared as data in `src/digital-marketing-agent/contracts/goal-ladder.v1.json`:

```json
{
  "schemaVersion": "1.0",
  "ladderVersion": "1.0.0",
  "rungs": [
    { "rungId": "FOUND", "observable": ["profile_completeness", "listing_presence"], "ownerGives": ["service_area", "main_offer"], "earlyConfidence": "HIGH" },
    { "rungId": "TRUSTED", "observable": ["review_count", "rating", "reply_rate"], "ownerGives": [], "earlyConfidence": "HIGH" },
    { "rungId": "ENQUIRIES", "observable": ["posting_rhythm", "competitor_activity"], "ownerGives": ["enquiry_volume", "how_they_arrive"], "earlyConfidence": "WIDE" },
    { "rungId": "BOOKINGS", "observable": [], "ownerGives": ["close_rate"], "earlyConfidence": "WIDE" },
    { "rungId": "REVENUE", "observable": [], "ownerGives": ["typical_fee"], "earlyConfidence": "WIDE" }
  ],
  "selectionRule": "HIGHEST_RUNG_WITH_OBSERVED_OR_CONFIRMED_INPUTS_ON_ITS_CRITICAL_STAGES",
  "likelihoodThresholds": null,
  "reframeOnce": true
}
```

Selection is deterministic code. If the owner asks for a rung or amount the evidence cannot support (`UNREALISTIC_GOAL`), the planner
reframes **once** into stages ("first be found, then trusted, then enquiries") and does not lecture. `likelihoodThresholds` is
`null` here deliberately: **no threshold is invented** (OI-5.2).

### 6.8 The track composer and gating (R028)

`TrackComposer` is generic code reading `tracks.v1.json` (the agent's four tracks and what each needs) and the capacity. Track
names and the skills behind them are the agent's declaration; the owner sees stage names only.

```json
{
  "schemaVersion": "1.0",
  "tracks": [
    { "trackRef": "TRACK_FOUND", "stageId": "FOUND", "skills": ["PRESENCE_BUILDER", "GOOGLE_BUSINESS_PROFILE", "LISTINGS_AND_CITATIONS"],
      "minimumViableSet": [ { "componentId": "CONTENT_PLAN", "quantity": 1 } ], "watchingNeeds": ["SOCIAL_OBSERVATION"] },
    { "trackRef": "TRACK_CALLS", "stageId": "CALLS", "skills": ["PAID_MEDIA_MANAGEMENT"],
      "minimumViableSet": [ { "componentId": "AD_BOOST", "quantity": 1 } ], "watchingNeeds": ["SOCIAL_OBSERVATION"] }
  ]
}
```

Composition output (never shown with skill ids):

```json
{
  "composition": [
    { "trackRef": "TRACK_FOUND", "level": "ACTING", "unitsNeeded": [ { "componentId": "CONTENT_PLAN", "needed": 1, "available": 4 } ] },
    { "trackRef": "TRACK_CALLS", "level": "WATCHING", "reasonKey": "track.calls.boost_not_in_plan" }
  ],
  "saidOnce": [ "TRACK_CALLS" ]
}
```

Level rule: **Acting** when every unit of the `minimumViableSet` is available in the package this month; **Watching** when the
agent can observe and advise (`watchingNeeds` available) but not act; **Off** otherwise. Units come from the packages read (6.5) and,
after hire, from `component_units.py`. What is outside the plan is said **once**, never repeated as an upsell loop (C-049, C-048); the
record `saidOnce` is kept as a fact so the planner does not repeat it. `AD_BOOST` is `UNAVAILABLE` in `experience-components.v1.json`,
so any track needing it is `WATCHING` at best. **Unit exhausted or entitlement unavailable:** if the entitlement read fails the
composer returns every track `WATCHING` with the honest line "I cannot see what your package includes right now" and never claims
`ACTING` (fail closed). The monthly re-check after hire is a scheduler job (pack 6). The composer never changes prices or packages.

### 6.9 "Our 90 days" and nothing locks in trial (R029)

The `PLAN_WITH_RANGE` output (pack 2) shows: the one-line goal, the tracks (stage names), the range in words with basis and horizon,
what DMA needs from the owner, and a **monthly curve** that uses the domain pack's season factors (`seasonFactorRef`). It is labelled
**"a proposal"**, its goal state is `PROPOSED`, and in a trial **no goal can be locked**: a Business Platform test asserts that the
goal-decision and verification routes refuse a relationship in `TRIAL_ACTIVE` (consistent with ADR-059 C.4: no verified goal exists
in trial). Locking happens after payment (pack 6).

### 6.10 Show-ahead previews (R030)

Previews of the first week (the calendar from `CONTENT_STRATEGY_AND_CALENDAR` / `PROPOSE_CONTENT_CALENDAR`, and two or three drafts)
appear as `SCHEDULE` and `ITEM_PREVIEW` outputs in the state `PREVIEW`. Rules: they are **never published** (no publish route accepts
`PREVIEW`); they use only trial-safe tools (text drafts, no media); they are produced inside the trial budget (reserved and settled
like any step, pack 4) and **do not consume a package unit** (units count on `DRAFT_DELIVERED_FOR_APPROVAL`, which a preview never
reaches); they pass the claims check (`policy.check`, domain layer allowed and never-made lists) and the philosophy fit check (pack 3
section 6.9); an owner edit of a preview is a learning signal (R049). Preview cost estimates are working-paper figures (20 to 40
rupees for a first week) that **R039 replaces with measured costs**; none is asserted here.

### 6.11 Calibration log and benchmark interface (R039, FR-5, FR-9)

Every range shown is written to the ledger as a `PredictionRecord` (range, confidence word, horizon, basis); platform-observed
results arrive as `ResultRecord`; `ReconciliationRecord.InRange` gives the calibration data. The calibration report is a read over
these (share of outcomes inside stated ranges, by domain and horizon) with the notice "no claim of calibration before pilots". The
benchmark interface, **listing the shape only**:

```json
{
  "benchmarkSourceDeclaration": {
    "sourceId": "<to be chosen by the decision record R003 and FR-5>",
    "metrics": ["<metricId>"],
    "providesRange": true,
    "source": "<name>",
    "sourceDate": "<date>",
    "costToUse": "<unknown until checked>",
    "licence": "<unknown until checked>",
    "needsConsent": false,
    "storesInto": "BenchmarkRow"
  }
}
```

A source with `needsConsent: true` (anything derived from other customers) is **not usable** without the Founder's written consent
(FR-6, WC214-R026); the calculator refuses a `BENCHMARK` input whose row lacks source, date or licence.

## 7. Test Plan

| Test | Proves | Where (Docker) | Fixture |
|---|---|---|---|
| T5-01 response is a range with basis and horizon; no single number; `low==high` refused | R026 | `tests/professional-runtime` (handler) or `src/digital-marketing-agent/tests` (fallback host) | `calc-range-required` |
| T5-02 determinism: same request, identical response | R026 | same | `calc-deterministic` |
| T5-03 every input carries an evidence class; an unclassed number is refused; an `ASSUMED` input must name a pack prior | R026 | same | `calc-evidence-class` |
| T5-04 thin evidence returns `NOT_ENOUGH_INFORMATION`, names the one question, shows no range | R026 | same | `calc-thin-evidence` |
| T5-05 over-claim fixtures: guarantee wording, a likelihood number, a range outside capacity, an unsourced claim are blocked; a clean text passes | R026 | PR tests | `overclaim-*` |
| T5-06 monotonic in package capacity (property test) with no package uplift | R027 | same | `calc-monotonic` |
| T5-07 per-package view has the calibration notice and the same method for each package | R027 | web and BP tests | `packages-ranges-view` |
| T5-08 the numeric likelihood never reaches a client; meters show words | R024 | BP and web tests | `meters-words-only` |
| T5-09 ladder selection and one reframe for an unrealistic goal | R028 | DMA tests | `ladder-unrealistic-goal` |
| T5-10 composer: Acting, Watching, Off from counted units; entitlement unavailable gives all `WATCHING`; said once; no skill id in any owner-facing output | R028 | PR tests | `composer-units`, `composer-entitlement-down` |
| T5-11 a goal cannot be locked in a trial; the plan is labelled a proposal; the curve uses season factors | R029 | BP and web tests | `trial-goal-lock-refused` |
| T5-12 previews are `PREVIEW`, unpublishable, budgeted, uncounted as units, claims and fit checked | R030 | PR and BP tests | `preview-guards` |
| T5-13 predictions and results reconcile; the calibration report states "no claim before pilots" | R039 | BP ledger tests | `calibration-report` |
| T5-14 a `BENCHMARK` input without source, date or licence, or needing consent, is refused | R003, FR-5, FR-6 | handler tests | `benchmark-refused` |

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Thin evidence | `NOT_ENOUGH_INFORMATION`; the one narrowing question; wide labelled range only where the agent's rule allows |
| Over-claim by the model | Blocked by the three gates; one rewrite; neutral phrase |
| Missing package units or entitlement read fails | All tracks `WATCHING` and an honest line; never `ACTING` |
| Season factor or prior missing in the pack | The input stays `ASSUMED` with null bounds; the range widens; the pack gap is reported to the Founder board |
| Package changes mid-trial | Ranges and plan recomputed and re-shown (the path `PACKAGE_CHANGES`) |
| Goal needs more than a package gives | Shows what fits and what would change, once (`PACKAGE_TOO_SMALL`); no upsell loop |
| Calculator method version changes | `methodVersion` recorded; old predictions keep theirs; the report groups by version |
| Calculator tool unavailable | The planner proposes no goal and says so; no number is invented |

## 9. Observability

`goal.calc{status}`, `goal.calc.thin_evidence`, `overclaim.blocked{verdict}`, `composer.level{trackRef,level}`, `preview.drawn`,
`calibration.in_range_share` (with the "no claim yet" flag until pilots). The scorecard (pack 8) counts skills whose goals pass the gates.

## 10. Security And Privacy

The calculator reads only the owner's own relationship data and pack data; it has no network and no write; benchmark rows carry
source and date; no pooled data; the numeric likelihood is not exposed; the over-claim check sees wording and the response, not owner
contact data; the preview never leaves the platform.

## 11. Build Order Inside Story 4 (needs story 3)

1. The decision R003 (method) and the ER-2 outcome (tool or operation host).
2. Calculator, evidence classes, thin-evidence rule and the property tests (T5-01 to T5-04, T5-06, T5-14).
3. Over-claim gates (T5-05); the meters and the numeric-likelihood guard (T5-08).
4. Ladder and composer with the packages read (T5-09, T5-10); per-package view (T5-07); plan output and trial lock refusal (T5-11).
5. Previews and the improvement loop (T5-12, pack 3 T3-12); calibration log and report (T5-13).

## 12. Gates

Leave story 4 when T5-01 to T5-14 pass in Docker at the recorded head, the delivered ledger and planning tests are unchanged, no
owner-facing fixture shows a single-number promise, an unsourced claim or an inflated range, and the ratchet passes. Flag `trial_ai_native_enabled`.

## 13. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-5.1 | Calculator method and benchmark sources | Founder (FR-5, FR-6) on the record R003 | Funnel with input ranges updated by the owner's own history; no cross-customer learning now |
| OI-5.2 | The thresholds that turn an internal likelihood into the four words, and the thin-evidence rule width | Founder, from pilots (FR-9) | Start with the strict rule (`NOT_ENOUGH_INFORMATION`) and no thresholds claimed; set after two or three pilots per domain |
| OI-5.3 | Tenth tool or operation-level host | Enterprise Architect (ER-2) | Tenth tool if the closed-catalogue amendment is approved; otherwise the operation host |
| OI-5.4 | Whether the over-claim check may use a cheaper model tier | Platform IT Expert measures, Founder approves cost | Same tier as drafting until measured |
| OI-5.5 | FR-8: per-package ranges visible to a trial customer | Founder | Yes, same method for every package |

## 14. Review Notes

Author review (Chief Solution Architect, 2026-12-17). Checked against rules 5 and 9, R003 and FR-5, FR-6. Choices recorded: ranges only; the
numeric likelihood is stored and never sent; the over-claim model can only block; the tenth-tool question has a stated fallback so story 4 is not
hostage to the decision; no benchmark source and no threshold is chosen (the interface and the strict default are). Verified in code: the
closed catalogue of nine, `profile_measures` as the deterministic precedent, ledger prediction and benchmark shapes, the packages read.
Residual: the statistical method (R003), likelihood thresholds and thin-evidence width (pilots), tool or operation host (ER-2). No PASS is claimed.
