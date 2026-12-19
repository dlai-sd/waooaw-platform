# AI-Native Trial Build Pack 7: Domain Pack Format And Trial Economics

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), after Founder approval of the format and, separately, of each pack |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) |
| Stories served | 3 (domain packs), 6 (board), with measurements for story 4 |

## 2. Purpose

Specify the **domain pack**: what a domain expert's knowledge looks like as data so the trial speaks the owner's trade words, uses
honest priors and season factors, and looks like the owner's world. Provide **skeletons for the three domains FR-1 recommends**
(dental clinic, beauty artist, restaurant) in which **every unknown is marked as unknown**. Specify the **trial economics**: the
acquisition-cost metrics and the Founder board. **No figure is invented anywhere in this document.** A value appears only when a
delivered file in the repository states it, and then with that file as its source.

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R022 (domain pack per launch domain, source and date on every item, Founder approval before use) | 6.1 to 6.6 |
| WC220-R036 (Founder board: acquisition cost, tranche, conversion, cost per hire, payback; hides agency money) | 6.7, 6.8 |
| WC220-R039 (measured unit costs replace placeholders) | 6.9 |
| WC220-R048 (ceiling and its use on the board) | 6.8 |

## 4. What Exists Today (verified 2026-12-17)

| Item | Where | Behaviour that matters |
|---|---|---|
| Domain vocabulary | `src/digital-marketing-agent/contracts/domain-vocabulary.v1.json` (version 3.1, 12 tokens, 13 domains plus `default`; source `architecture/reference/agents/digital-marketing-agent.md#3.1`); `src/professional-runtime/domain_vocabulary.py` | Wording only; an unknown domain falls back to general wording and says so |
| Domain layers (L3) | `src/digital-marketing-agent/contracts/prompt-layers/domain_beauty_artist.l3.md`, `domain_digital_marketing_agency.l3.md` (sections Vocabulary, Allowed claims, Claims never made, Language; "L3 draft for the Founder as domain owner; never published from this repository") | The sections of a pack's text part; two of 13 domains have one |
| Layer publication | `src/business-platform/Controllers/PromptLayerAdminController.cs` (`api/v1/admin/prompt-layers`: draft, publish with a passed report digest, retire; Founder only; writes need fresh step-up) via `src/business-platform/Services/PlatformAccess/FounderAdminGate.cs` | How the text part reaches production, versioned and reversible |
| Claims check | `src/business-platform/Services/Policy/Checks/ClaimsDomainCheck.cs`; `policy.check` | Claims in a pack still pass it |
| Domain knowledge table | `infrastructure/postgres/init/03-enums-and-tables.sql` `institutional.domain_knowledge` (category incl. `SEASONAL`, region, validity, source) | No code uses it; this pack **does not** depend on it |
| Benchmark store | `src/business-platform/Services/Ledger/LedgerModels.cs` `BenchmarkRow(Domain, City, Metric, ValueLow, ValueHigh, ValueText, Source, SourceDate, RetrievedAt)` | Where sourced, dated benchmarks may live (sources chosen by R003) |
| Skins | `web/app/skins.css`, `web/lib/skin.ts` | The look a pack may select |
| Founder surfaces | `web/app/(founder)/founder/page.tsx`, `web/app/(founder)/founder/switches/page.tsx`, `web/app/(founder)/founder/access/page.tsx`; admin `web/app/(application)/admin/pricing/grants/page.tsx`, `.../budgets/page.tsx`, `.../dashboard/page.tsx`, `web/app/(application)/admin/money/page.tsx`, `web/app/(application)/admin/sales/page.tsx`; `src/business-platform/Controllers/FounderController.cs` | Where the board and the grant and ceiling settings sit |
| Acquisition cost view | pack 4 section 6.8 (`trialAcquisitionCost`) | The board's cost source |
| Ledger calibration | `ImprovementLedgerService.cs` | The honesty loop |
| Working-paper unit costs | `work-contracts/WC-220-ai-native-trial.md` Known gaps: about 84 rupees for the four on-ramp skills at full monthly depth and 20 to 40 rupees for a first-week preview, **placeholders** | To be replaced by measurement (R039) |

## 5. What Is New

| # | Item | Owner |
|---|---|---|
| N1 | `domain-pack.v1` format and its validator | Agent files, contract test |
| N2 | Pack data files for dental clinic, beauty artist and restaurant (skeletons here; content by the domain owner) | Founder as domain owner, AI-assisted drafting |
| N3 | Pack-use rule: only an approved pack is used; otherwise the general look and wording, said once | Professional Runtime, web |
| N4 | `trialEconomics` read model and the Founder board page | Business Platform, Web |
| N5 | Measurement protocol for unit costs | Tests, Founder |

## 6. Component And Interface Contract

### 6.1 The pack envelope (R022)

A pack is **data**, versioned and digest-bound by the agent manifest (`experience.workspace.look.source = DOMAIN_PACK`; pack 2).
Files: `src/digital-marketing-agent/contracts/domain-packs/<domain>.v1.json` (the structured sections) and, for the text
sections, the layer `prompt-layers/domain_<domain>.l3.md` published through the prompt-layer admin API. Every leaf **item** has this
envelope, so "source and date on every item" is checked by one validator:

```json
{
  "status": "KNOWN",
  "value": null,
  "source": { "ref": "<file path or public source name>", "date": "<ISO date the source states, or null>", "retrievedAt": "<ISO date>" },
  "unknownReason": null,
  "approvedBy": null,
  "approvedAt": null
}
```

`status` is exactly one of `KNOWN` (a stated value with source and date), `DRAFT` (stated by a repository file or a person but not
yet approved), `PROPOSED` (suggested, evidence not yet found), `UNKNOWN` (no value; `unknownReason` required, `value` must be `null`).
A `KNOWN` or `DRAFT` item with no `source.ref` fails the validator; an `UNKNOWN` item with a value fails it.

### 6.2 The sections

| Section | Content | Used by |
|---|---|---|
| `vocabulary` | Reference to the 12 tokens for the domain in `domain-vocabulary.v1.json` (not copied) | composer, linter (pack 2) |
| `allowedClaims`, `claimsNeverMade`, `language` | The text part (layer L3), published through the prompt-layer admin API; a pack names its layer id (`domain_<slug>@<n>`) | policy and claims checks |
| `seasonCalendar` | `items[]{label, months or dates, factor{low,high}}` | goal calculator season factors, plan curve, foreseeing moments |
| `serviceAreaRule` | radius or travel time or delivery zone, and what counts as "nearby" | competitor proposals, local reads |
| `priors` | `items[]{priorId, metric, low, high, unit}` such as typical ticket and close-rate ranges | calculator `ASSUMED` inputs (`priorRef`) |
| `funnel` | `stages[]{stageId, inputRefs}` and `criticalStages[]` | calculator |
| `channelOrder` | ordered channels that matter first | composer, planner |
| `competitorTypes` | what counts as a comparable business | `PROPOSE_COMPARISON_SET` |
| `look` | `skin` (a delivered skin), `motif` token, celebration flavour | workspace shell (pack 2), moments (pack 3) |
| `ownerWords` | optional good examples in the owner's trade words | composer |

### 6.3 Pack use rule and approval (R022)

A pack is **used only when approved** (`approval.status = APPROVED` with a step-up Founder approval recorded, digest and version).
Otherwise the platform uses the general look and wording and says so once (R010). An `UNKNOWN` item in `seasonCalendar` or `priors`
is passed to the calculator as a null-bounded `ASSUMED` input, so the range is wide or the result is `NOT_ENOUGH_INFORMATION` (pack 5):
an unknown never becomes a guess. A pack may carry sources, ranges and wording; **it is never a constitutional claim**, and any rule
that restricts or promises something to a customer still passes the claims check and the ratified claims (D7).

### 6.4 Skeleton: dental clinic (domain key `dental_clinic`)

Health-adjacent: **counsel reviews the claims before this pack is used (FR-7).** No L3 layer exists today.

```json
{
  "schema": "waooaw.domain-pack/v1",
  "domain": "dental_clinic",
  "packVersion": "0.1.0-skeleton",
  "approval": { "status": "NOT_APPROVED", "approvedBy": null, "approvedAt": null, "counselReview": "REQUIRED_BEFORE_USE" },
  "sections": {
    "vocabulary": { "status": "DRAFT", "value": { "tokensRef": "domain-vocabulary.v1.json#dental_clinic", "customerPlural": "patients", "visitNoun": "appointment" },
      "source": { "ref": "src/digital-marketing-agent/contracts/domain-vocabulary.v1.json", "date": null, "retrievedAt": "2026-12-17" } },
    "textLayer": { "status": "UNKNOWN", "value": null, "unknownReason": "No domain L3 layer exists for dental_clinic; allowed claims and claims never made are not yet written" },
    "seasonCalendar": { "items": [
      { "label": "Diwali season", "status": "DRAFT", "value": { "months": null, "factor": null }, "source": { "ref": "domain-vocabulary.v1.json#SEASONAL_HIGHLIGHT", "date": null, "retrievedAt": "2026-12-17" } },
      { "label": "School admissions", "status": "DRAFT", "value": { "months": null, "factor": null }, "source": { "ref": "domain-vocabulary.v1.json#SEASONAL_HIGHLIGHT", "date": null, "retrievedAt": "2026-12-17" } },
      { "label": "month-by-month demand factors", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced season data yet" } ] },
    "serviceAreaRule": { "status": "UNKNOWN", "value": null, "unknownReason": "Radius or travel time for a clinic not yet sourced" },
    "priors": { "items": [
      { "priorId": "typical_ticket", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced range" },
      { "priorId": "enquiry_to_booking_rate", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced range" } ] },
    "funnel": { "status": "UNKNOWN", "value": null, "unknownReason": "Stages and critical stages not yet authored" },
    "channelOrder": { "status": "DRAFT", "value": ["google", "practo", "justdial", "sulekha"],
      "source": { "ref": "domain-vocabulary.v1.json#REPUTATION_PLATFORMS", "date": null, "retrievedAt": "2026-12-17" } },
    "competitorTypes": { "status": "UNKNOWN", "value": null, "unknownReason": "Not yet authored" },
    "look": { "skin": { "status": "UNKNOWN", "value": null, "unknownReason": "Founder choice" },
      "motif": { "status": "PROPOSED", "value": "HEARTS", "source": { "ref": "WC-220 brainstorm record, Chief Enterprise Architect, 2026-12-17", "date": "2026-12-17", "retrievedAt": "2026-12-17" } } }
  }
}
```

### 6.4a The general pack, pack layers, domain resolution and the benchmark section (Amendment A2, wave 6C; WC220-R066, R047, R010)

**Nothing in shared code is dental-shaped.** Dental is the first pack, as data. A customer's trade is resolved in this order, and an unknown or unmapped domain never silently becomes another trade:

1. the payload's `domain` (normalised: lower case, spaces and hyphens to underscores);
2. the business profile's domain when the payload carries one (`profile.businessDomain`, `businessProfile.domain` or `relationship.domain`);
3. `general_local_business`, the neutral default.

A domain counts only when both its induction and goals files exist; otherwise the next step applies. The PUZZLE declaration states the pack in `data.pack = {packId, isGeneral, text}`; `text` is one plain line (the pack's `generalLook`) only when the general pack is used, so the web can say it once (R010). The goal flow returns `goalFlow.packId` and `goalFlow.packSource` (`PAYLOAD`, `PROFILE` or `GENERAL_FALLBACK`).

**Files.** Each domain has `<domain>.induction.v1.json`, `<domain>.goals.v1.json` and `<domain>.benchmarks.v1.json`. `general_local_business` is the neutral base (categories: our business, our customers, competitors, where we are online, our brand and claims, money and visits, sources and measuring; neutral labels and example). A launch-domain skeleton (`beauty_artist`, `restaurant`) or any new trade may carry `"extends": "general_local_business"` and only its own words: objects merge key by key, pieces and categories merge by id, other lists are replaced, and the base is never changed. Adding a trade is three data files and no code (tested with a fixture trade). Skeletons are marked `skeleton.status = UNREVIEWED`, `approval = NOT_APPROVED`, and hold every domain value as `UNKNOWN`.

**Benchmark layers.** `general_local_business.benchmarks.v1.json` is the general layer (`layer: general`): sources that apply to any local business (Google Business Profile behaviour, the India small-business adoption survey, the Google Trends method, every cross-trade unknown). `<domain>.benchmarks.v1.json` is the domain layer (`layer: domain`, `extends: general_local_business`) with only that trade's researched values. The calculator reads the domain value where the domain layer has one and the general layer wherever it has none; a domain item marked `UNKNOWN` never hides a known general value. A research value for one trade lives only in that trade's layer.

**The value envelope (every stated value, R066).** `itemId`, `status` (`KNOWN` or `UNKNOWN`) and, for `KNOWN`: `value` (a number or `{low, high}`), `unit`, `source`, `url` (https), `retrievedOn`, `licence` (free to read; redistribution rights not verified; attribution where the source requires it), `class` (`observed`, `owner_confirmed`, `benchmark` or `assumed`), `classLabel` (a benchmark is `contextual` unless a national source exists) and `useAs` (`prior`, `range`, `context` or `method`). A contextual benchmark is never a `prior`: it is a wide range or background. An `UNKNOWN` item has `value: null`, `useAs: unknown`, `retrievedOn` and `unknownReason`. One validator checks every layer (`goal_benchmarks.validate_layer`). A `band` joins two sourced range endpoints into one wide range the funnel may read through an input's `benchmarkBand`; it enters the calculator as class `BENCHMARK` with source, date and licence and never needs consent.

**Seasonality.** `seasonality` is `UNKNOWN` until a Founder-run Google Trends export fills it. It carries the method (exact term, India, Web Search, 2021-01-01 to 2025-12-31, monthly CSV, average each calendar month across years, divide by the largest monthly average times 100; sampled normalised interest, not volumes), the Google attribution and terms links, and `how_to_fill` (the steps and where the factors go: `goals.seasonCalendar.months[].factor`). Until then the calculator draws a flat season and the plan says "No seasonal view yet, so the months are drawn flat". A season calendar with a factor and no `KNOWN` seasonality source is refused.

**The customer line (R066).** Wherever a benchmark-class figure appears (a goal, the plan, the profile) the output carries `benchmarkNote = {key, text, figures[]}`; `text` is the one short sentence of the general layer's `customerLine` ("This is a starting point from similar businesses, and our own results may differ, so we will check it together."), in the shared-team voice, under 25 words, passing the vocabulary linter. Hindi and Marathi lines exist and are `UNREVIEWED`; English is shown until a speaker reviews them. Figures are built only from the owner's own number through a sourced band, shown as counts (never a percentage or a likelihood number), and pass the over-claim gate. Where a funnel prior is `UNKNOWN` the output gives the stage-based direction the pack states (`directionWhenUnknown`) and the range stays "not enough information" for that goal.

### 6.5 Skeleton: beauty artist (domain key `beauty_artist`)

An L3 layer exists; its sections are reused by reference.

```json
{
  "schema": "waooaw.domain-pack/v1",
  "domain": "beauty_artist",
  "packVersion": "0.1.0-skeleton",
  "approval": { "status": "NOT_APPROVED", "approvedBy": null, "approvedAt": null, "counselReview": "NOT_REQUIRED_BY_THIS_DOCUMENT_FOUNDER_DECIDES" },
  "sections": {
    "vocabulary": { "status": "DRAFT", "value": { "tokensRef": "domain-vocabulary.v1.json#beauty_artist", "customerPlural": "clients", "visitNoun": "booking" },
      "source": { "ref": "src/digital-marketing-agent/contracts/domain-vocabulary.v1.json", "date": null, "retrievedAt": "2026-12-17" } },
    "textLayer": { "status": "DRAFT", "value": { "layerId": "domain_beauty_artist@1", "file": "src/digital-marketing-agent/contracts/prompt-layers/domain_beauty_artist.l3.md" },
      "source": { "ref": "src/digital-marketing-agent/contracts/prompt-layers/domain_beauty_artist.l3.md", "date": null, "retrievedAt": "2026-12-17" } },
    "seasonCalendar": { "items": [
      { "label": "Bridal season", "status": "DRAFT", "value": { "months": ["Oct", "Nov", "Dec", "Mar", "Apr", "May"], "factor": null },
        "source": { "ref": "domain-vocabulary.v1.json#SEASONAL_HIGHLIGHT", "date": null, "retrievedAt": "2026-12-17" } },
      { "label": "Diwali fashion looks", "status": "DRAFT", "value": { "months": null, "factor": null }, "source": { "ref": "domain-vocabulary.v1.json#SEASONAL_HIGHLIGHT", "date": null, "retrievedAt": "2026-12-17" } },
      { "label": "Valentine's", "status": "DRAFT", "value": { "months": null, "factor": null }, "source": { "ref": "domain-vocabulary.v1.json#SEASONAL_HIGHLIGHT", "date": null, "retrievedAt": "2026-12-17" } },
      { "label": "demand factors by month", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced season data yet" } ] },
    "serviceAreaRule": { "status": "UNKNOWN", "value": null, "unknownReason": "Travel radius for on-location bridal work not yet sourced" },
    "priors": { "items": [
      { "priorId": "typical_ticket", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced range" },
      { "priorId": "enquiry_to_booking_rate", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced range" } ] },
    "funnel": { "status": "UNKNOWN", "value": null, "unknownReason": "Stages and critical stages not yet authored" },
    "channelOrder": { "status": "DRAFT", "value": ["google", "justdial", "instagram_ratings"],
      "source": { "ref": "domain-vocabulary.v1.json#REPUTATION_PLATFORMS", "date": null, "retrievedAt": "2026-12-17" } },
    "competitorTypes": { "status": "UNKNOWN", "value": null, "unknownReason": "Not yet authored" },
    "look": { "skin": { "status": "UNKNOWN", "value": null, "unknownReason": "Founder choice" },
      "motif": { "status": "PROPOSED", "value": "FLOWERS", "source": { "ref": "WC-220 brainstorm record, Chief Enterprise Architect, 2026-12-17", "date": "2026-12-17", "retrievedAt": "2026-12-17" } } }
  }
}
```

### 6.6 Skeleton: restaurant (domain key `restaurant`)

```json
{
  "schema": "waooaw.domain-pack/v1",
  "domain": "restaurant",
  "packVersion": "0.1.0-skeleton",
  "approval": { "status": "NOT_APPROVED", "approvedBy": null, "approvedAt": null, "counselReview": "FOUNDER_DECIDES" },
  "sections": {
    "vocabulary": { "status": "DRAFT", "value": { "tokensRef": "domain-vocabulary.v1.json#restaurant", "customerPlural": "guests", "visitNoun": "reservation" },
      "source": { "ref": "src/digital-marketing-agent/contracts/domain-vocabulary.v1.json", "date": null, "retrievedAt": "2026-12-17" } },
    "textLayer": { "status": "UNKNOWN", "value": null, "unknownReason": "No domain L3 layer exists for restaurant; allowed claims and claims never made are not yet written" },
    "seasonCalendar": { "items": [
      { "label": "Festival dining (Diwali, Eid, Christmas)", "status": "DRAFT", "value": { "months": null, "factor": null }, "source": { "ref": "domain-vocabulary.v1.json#SEASONAL_HIGHLIGHT", "date": null, "retrievedAt": "2026-12-17" } },
      { "label": "Monsoon specials", "status": "DRAFT", "value": { "months": null, "factor": null }, "source": { "ref": "domain-vocabulary.v1.json#SEASONAL_HIGHLIGHT", "date": null, "retrievedAt": "2026-12-17" } },
      { "label": "demand factors by month", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced season data yet" } ] },
    "serviceAreaRule": { "status": "UNKNOWN", "value": null, "unknownReason": "Dine-in catchment and delivery zone not yet sourced" },
    "priors": { "items": [
      { "priorId": "typical_ticket", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced range" },
      { "priorId": "enquiry_to_visit_rate", "status": "UNKNOWN", "value": null, "unknownReason": "No sourced range" } ] },
    "funnel": { "status": "UNKNOWN", "value": null, "unknownReason": "Stages and critical stages not yet authored" },
    "channelOrder": { "status": "DRAFT", "value": ["google", "zomato", "swiggy", "dineout", "justdial"],
      "source": { "ref": "domain-vocabulary.v1.json#REPUTATION_PLATFORMS", "date": null, "retrievedAt": "2026-12-17" } },
    "competitorTypes": { "status": "UNKNOWN", "value": null, "unknownReason": "Not yet authored" },
    "look": { "skin": { "status": "UNKNOWN", "value": null, "unknownReason": "Founder choice" },
      "motif": { "status": "PROPOSED", "value": "STEAM", "source": { "ref": "WC-220 brainstorm record, Chief Enterprise Architect, 2026-12-17", "date": "2026-12-17", "retrievedAt": "2026-12-17" } } }
  }
}
```

**Honest reading of the skeletons.** Only wording, the channel order (taken from the order of the delivered `REPUTATION_PLATFORMS`
token), the named seasons (taken from the delivered `SEASONAL_HIGHLIGHT` token) and one brainstorm motif are stated, and each is a
`DRAFT` or `PROPOSED` item with its file as source and **no date because the file states none**. Season factors, service areas,
priors, funnel stages, competitor types, the dental and restaurant text layers and every skin are `UNKNOWN`. Until the domain owner fills and
the Founder approves a pack, the trial for that domain uses the general look and wording and wide or "not enough information"
ranges, **which is the designed safe state**, not a failure.

### 6.7 Trial economics: definitions (R036)

All metrics are computed from the `trialAcquisitionCost` view (pack 4 section 6.8), the billing trial status and the hire records. A **cohort**
is the set of trials started in one India-time week. Definitions only; no value is asserted.

| Metric | Definition | Source |
|---|---|---|
| Acquisition cost per trial | sum of settled paise of the trial's `TRIAL` account reservations (mean and spread per cohort) | `trialAcquisitionCost.settledPaise` |
| Spend by tranche | settled paise grouped by tranche `T1` to `T4` | `byTranche` |
| Cap use | settled paise divided by the cap, per trial | settled and `capPaise` |
| Trial-to-hire conversion | trials in the cohort whose billing status is `CONVERTED`, or whose owner hired within the retention window with `fromTrialId`, divided by trials started | billing status, hire intents (pack 6) |
| Cost per hire | total acquisition cost of every trial in the cohort divided by the hires from the cohort | cost view, hire records |
| Payback | cost per hire divided by the monthly contribution of a hire, in months; the contribution is the package price excluding tax minus the measured delivery cost, **read from pricing and billing records, never typed** | pricing, billing |
| Cuts | by `domainTag` and by journey path tag (`pathTags`, pack 3) | the cost view and the turn records |
| Ceiling use | today's remaining ceiling, queued starts, pause state (R048) | pack 1 section 6.6 |
| Fallback share | share of hires whose start came from `SERVER_FALLBACK` (pack 6) | billing |

A cut with fewer trials than the Founder's first-review count (FR-13, recommended 50 overall) is marked "too few to read" and shows no
percentage. The decision rule "keep, raise or lower the 200-rupee cap" is FR-13 and uses these measures; this document does not set a
threshold.

### 6.8 The Founder board (R036, R048)

A Founder-only page `web/app/(founder)/founder/trials/page.tsx` (new; beside `founder/switches`) reading one Business Platform
endpoint, `GET api/v1/founder/trial-economics?cohort=<week>`, guarded by `FounderAdminGate` (a read; step-up is needed only for the
two settings it links to). It follows the Founder surface pattern: a daily digest of **what needs me, what is risky, what changed**,
the cost against budget, the pack health (which sections are `UNKNOWN`), the calibration board, and the AI-native scorecard link
(pack 8). It links, never duplicates, to `admin/pricing/grants` (the trial grant), `admin/pricing/budgets` (the daily ceiling) and
`founder/switches` (the pause switch).

```json
{
  "trialEconomics": {
    "cohortWeek": "2026-W52",
    "trialsStarted": 0,
    "acquisitionCostPerTrial": { "meanPaise": null, "readable": false, "reason": "TOO_FEW_TO_READ" },
    "conversion": { "ratio": null, "readable": false },
    "costPerHire": { "paise": null, "readable": false },
    "paybackMonths": { "value": null, "readable": false },
    "ceiling": { "remainingTodayPaise": null, "queued": 0, "paused": false },
    "packHealth": [ { "domain": "dental_clinic", "approved": false, "unknownSections": ["seasonCalendar", "priors", "funnel", "serviceAreaRule", "textLayer"] } ],
    "redaction": ["agencyMoney", "credentials", "perCustomerAdSpend", "customerText"]
  }
}
```

**The board hides agency money, credentials, tokens and per-customer ad spend**, and shows no customer text; a redaction test scans
the endpoint response and the page for those fields. Reads are audited.

### 6.9 Measured unit costs replace placeholders (R039)

The working-paper figures (about 84 rupees for the on-ramp skills at full monthly depth; 20 to 40 rupees for a first-week preview) are
**placeholders**. The measurement protocol: (1) a Docker run of the golden journeys (pack 8) with the model **stubbed** gives the
count of model calls and tokens per capability; (2) a Demo run with the real provider on the synthetic customer of R040 gives the
settled paise per capability from the wallet; (3) both are recorded in the calibration report with date and method, and the
tranche shares and the cap review (FR-13) use them. The Founder approves any real-provider spend before the run (out of scope until
authorised).

## 7. Test Plan

| Test | Proves | Where (Docker) | Fixture |
|---|---|---|---|
| T7-01 every leaf item has a valid `status`; `KNOWN` and `DRAFT` carry a `source.ref`; `UNKNOWN` carries a reason and a null value | R022 | `src/digital-marketing-agent/tests` contract test | `domain-pack-skeletons` |
| T7-02 the three skeletons validate; each unknown listed in section 6.6 is present as `UNKNOWN` | R022 | same | `pack-dental`, `pack-beauty`, `pack-restaurant` |
| T7-03 an unapproved pack is not used: general look and wording and a one-time statement | R022, R010 | web and PR tests | `unapproved-pack-general-look` |
| T7-04 an `UNKNOWN` season or prior reaches the calculator as a null-bounded `ASSUMED` input and the result is wide or `NOT_ENOUGH_INFORMATION` | R022, R026 | PR tests | `unknown-prior-never-guessed` |
| T7-05 pack claims pass the claims check; a pack cannot add a claim the layer forbids | R022, D7 | BP policy tests | `pack-claims-check` |
| T7-06 the dental pack is blocked from use until a counsel-review record exists | R022, FR-7 | contract test | `dental-counsel-gate` |
| T7-07 the board endpoint computes each metric as defined, marks small cohorts "too few to read", and contains no agency money, credential or customer text | R036 | `tests/business-platform.Tests` | `board-metrics`, `board-redaction` |
| T7-08 board shows the ceiling, the queue and the pause state | R048 | BP and web tests | `board-ceiling` |
| T7-09 the measurement protocol output records method and date, and replaces a placeholder only with a measured value | R039 | tests | `unit-cost-measure` |

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Pack missing or unapproved | General look and wording, said once; calculator wide; Founder board shows the gap |
| Stale pack source | Each item has a date; the board flags items older than the Founder's freshness rule (a pack setting, unknown until set) |
| Contradiction between a pack and a ratified claim | The claims check wins; the item is flagged |
| Board cohort too small | "Too few to read"; no percentage |
| Cost view unavailable | The board says so; no stale number is shown as current |
| Pack text layer unpublished | The text sections are unavailable; the planner uses the general layer and says so |

## 9. Observability

`pack.used{domain,version}`, `pack.general_fallback{domain}`, `pack.unknown_items{domain}`, board access audit events. The scorecard (pack 8)
may include pack health as a signal.

## 10. Security And Privacy

Packs hold no customer data and no pooled data; sources are public or owner-curated and dated; approval needs step-up; a pack
change is versioned, digest-bound and reversible (retire restores the previous version); the board is Founder-only with redaction and
audit; no figure on the board is typed by hand.

## 11. Build Order

Story 3: (1) `domain-pack.v1` validator and the three skeleton files (T7-01, T7-02); (2) the pack-use rule (T7-03, T7-04); (3) claims
and counsel gate (T7-05, T7-06). Story 6: (4) `trialEconomics` and the board page (T7-07, T7-08); (5) measurement (T7-09).
Filling the packs is the domain owner's work, outside the build.

## 12. Gates

Leave story 3 (packs) when T7-01 to T7-06 pass in Docker at the recorded head and the Founder has approved the format. No pack is
used in a customer-visible trial until the Founder approves that pack (and counsel for dental). Leave story 6 when T7-07 to T7-09 pass.

## 13. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-7.1 | FR-1 launch domains | Founder | Dental clinic, beauty artist, restaurant |
| OI-7.2 | FR-7 counsel review for the dental pack | Founder | Before the dental pack is used |
| OI-7.3 | Who fills the unknowns and from what sources (benchmarks are R003 and FR-5) | Founder as domain owner, AI-assisted drafting | Two or three pilot owners per domain (FR-9) help confirm priors |
| OI-7.4 | The first-review count and the thresholds for the cap | Founder (FR-13) | Review after the first 50 trials; keep the cap while payback is three months or less |
| OI-7.5 | The freshness rule for a pack item | Founder | Set after the first pack is filled |
| OI-7.6 | The one-button domain upgrade | A later contract | Out of scope here |

## 14. Review Notes

Author review (Chief Solution Architect, 2026-12-17). Checked against R022 and "no figure invented". Every stated value in the skeletons comes
from a delivered file and is a `DRAFT` with that file as source; every other item is `UNKNOWN` with a reason, so the safe state (general look,
wide ranges) is the designed default. Metrics are definitions only. Verified in code: vocabulary tokens, the two existing domain layers, the
prompt-layer admin path, the Founder pages, the ledger benchmark shape. Residual: content for every unknown section (domain owner and pilots),
counsel review for dental (FR-7), freshness rule, the first-review count (FR-13). No PASS is claimed.
