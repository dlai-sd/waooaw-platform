# Groups B And L Build Pack: Customer Context, Results And The Improvement Ledger

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (batch 2, packs B and L, written together because the ledger needs both) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) sections 11, 12; [dma-mesh-decision-record.md](dma-mesh-decision-record.md) FD-21, FD-22, FD-23; packs A, C, F, G; `product/ae02-real-work-solution-contract.md` DC-4, DC-5; C-034, C-048, C-049, C-056(5), C-063 |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | Ledger rows are append-only **with a deletion record** for purge and erasure; ADR-068 applies to the contact data kept here | EA batch 2 |
| U2 | Rows derived from Google data are tagged **`google_derived`** and can be purged by tag | EA batch 2 / BA vendor session |
| U3 | Test fixtures are synthetic or consented only | EA batch 2 |
| U4 | Add requirements GB-R020 to GB-R021 | this update |

| ID | Requirement | Test and where |
|---|---|---|
| GB-R020 | Purge by `google_derived` tag removes tagged rows and writes a deletion record | purge test, Docker |
| GB-R021 | An erasure never rewrites a ledger row; it appends a deletion record | ledger test, Docker |

## 2. The Finding That Shapes This Pack

The mesh blueprint pictured a new "customer context store with provenance" (group B). **It is mostly built** inside the Agent
Operation (WC-174, WC-197): the shared profile field list (`ProfileFieldCatalog`: business, audience, sources, brand), items of
kind `PROFILE_LABEL`, `FINDING`, `GOAL` and `DIGEST`, an `Origin` (`AGENT` or `CUSTOMER`), a `SourceRef`, a `Reason`, a
`Confidence`, and the author states `INFERRED`, `PENDING_CONFIRMATION`, `CONFIRMED`. The agent's only way in is
`AgentOperationService.ProposeAsync`, which stores a suggestion and never applies it. The "result" half of the ledger also has a
base: the real-work timeline and **outcome trace** (WC-170 DC-4 and DC-5) record events and claims with
`derivation: INDEPENDENT | AGENT_STATED`.

What is genuinely new is small and specific: a provenance label that carries the source of every observed fact, a store for
tool-observed facts, and the **improvement ledger** (prediction, result, reconciliation, lesson, score), which no code has.

## 3. What Exists (verified 2026-12-10)

| Item | Where | Use here |
|---|---|---|
| Agent intake | `AgentOperationService.ProposeAsync(caller, OperationProposal[], ct)`; `OperationProposal(ProposalKey, Kind, Layer, LevelId, ParentProposalKey, Title, Body, StartDate, EndDate, SourceRef, Reason, Confidence, PlatformId, ComponentId, Payload)`; at most 100 per call | How DMA's facts, findings and goals enter |
| Item shape | `OperationItem(... Kind, State, AuthorState, VersionNo, ApprovedVersionNo, Origin, SourceRef, Reason, Confidence, Payload ...)` in `AgentOperationModels.cs` | The context record |
| Profile fields | `ProfileFieldCatalog.cs` (one shared list; required fields must be confirmed before the profile is ready) | The facts DMA needs |
| Customer correction | Owner can edit, hide, restore, undo, confirm (`EditAsync`, `HideAsync`, `ConfirmLabelAsync`) | "Correct or remove" is already the owner's right |
| Real-work events and timeline | `POST /internal/v1/real-work/events` (`TIMELINE_EVENT`, `ARTIFACT_PROPOSAL`, `AGENT_CLAIM`); `RealWorkTimelineService`; `RealWorkOutcomeService` | Results and measured outcomes |
| Outcome rule | DC-5: a claim needs at least one work item and one evidence id; `AGENT_STATED` cannot be shown as a business result | The ledger's honesty rule |
| Metrics | `OperationMetrics` counters in AO (`Published`, and others) | Activity counts, not outcomes |
| Workspace | ADR-057 (proposed): one authoritative workspace per relationship | Boundary of what B writes |

## 4. Group B: Customer Context

### 4.1 Provenance mapping (mesh word to repository field)

| Mesh provenance | Repository representation | Rule |
|---|---|---|
| `SAID` | `Origin = CUSTOMER`, or an item the owner typed in chat (`ChatFieldCapture`) | The owner's own words |
| `OBSERVED` | `Origin = AGENT`, `SourceRef = observation:{observationId}`, state `INFERRED` until the owner confirms | The platform read it (pack C); DMA only interprets |
| `INFERRED` | `Origin = AGENT`, `SourceRef` names the evidence, `Confidence` set | A conclusion; always carries its evidence |
| `OWNER` | State `CONFIRMED` by the owner | Confirmed or corrected by her |

Observed facts (pack C) are written by the platform, not by DMA. DMA reads them with `context.read` and may **propose** a
`FINDING` or `PROFILE_LABEL` that cites them. Saying a fact twice (Said and Observed) stores **both**, side by side; neither
overwrites the other (level 1 case 1).

### 4.2 What is new for B

| # | Item | Description |
|---|---|---|
| B1 | `observation_facts` surfaced to context | Pack C's facts are readable through `context.read` kind `facts` with provenance, evidence reference and retention |
| B2 | `context.read` kinds | `facts`, `profile`, `goals`, `connections` (pack H), `approved_offers` (price list and offers the owner approved: input to `offer.terms`), `brand` |
| B3 | Baselines | The first measured starting point of each goal is stored as a `GOAL` item payload `{measure, baseline, asOf, source}`; a goal is an improvement from a baseline, never an activity count |
| B4 | Provenance on `Payload` | `payload.provenance` is required for `FINDING` and `PROFILE_LABEL` proposals from DMA; a proposal without it is refused (`DMA_PROVENANCE_MISSING`) |
| B5 | Single-relationship scope | Every read is tenant and relationship scoped; DMA is never given another relationship's data (FD-22) |

### 4.3 API

| Method and route | Use | New? |
|---|---|---|
| `GET /internal/v1/relationships/{relationshipId}/context?kinds=facts,profile,goals,connections,approved_offers,brand` | PR reads context for `context.read` and for the invocation payload | New (signed workload call) |
| `ProposeAsync` (BP internal wrapper `POST /internal/v1/relationships/{relationshipId}/agent-proposals`) | PR applies DMA's proposals; response is `ProposalOutcome(Stored, Refused[])` | Wrapper new; service exists |

Response shape of the context read: per kind an array of `{ id, kind, title, value, provenance, sourceRef, confidence, state,
observedAt, retention }`. No field holds a credential. A contract test fails on any credential-like value.

## 5. Group L: Events, Results And The Improvement Ledger

### 5.1 Principle

DMA writes what it **expects**; the platform writes what **happened**; the gap is the lesson. DMA never writes a result.
Predictions are ranges with a confidence, written **before** acting; "not enough data" is an allowed answer.

### 5.2 Ledger records (new, BP, row security by relationship)

| Record | Fields | Written by | Rule |
|---|---|---|---|
| Prediction | `predictionId, relationshipId, skillId, skillVersion, operation, invocationId, metric, low, high, unit, confidence, horizonDays, basis[], createdAt` | PR, from a DMA proposal of kind `PREDICTION` | Before acting; range only; basis cites evidence ids |
| Result | `resultId, relationshipId, metric, value, unit, measuredAt, source, workItemId, evidenceId, derivation` | Platform, from events (receipts, insights, bookings) | `derivation` is `INDEPENDENT` for ledger scoring; an `AGENT_STATED` value never reconciles |
| Reconciliation | `reconciliationId, predictionId, resultId, inRange, errorSize, computedAt` | Ledger service | Computed, never supplied |
| Lesson | `lessonId, relationshipId, skillId, text, experiment{hypothesis,outcome}, createdFromReconciliationId` | PR, from a DMA proposal of kind `LESSON` | Read by the skill before its next run |
| Improvement score | derived: change against the baseline over 90 days with confidence | Ledger service | Not shown below the minimum data: **60 days (placeholder from the worked cases)**; otherwise `not_enough_data` |

`PREDICTION` and `LESSON` are added to the agent-proposable kinds as **ledger kinds routed to the ledger**, not to the owner's calendar.

### 5.3 Events DMA needs (delivered inside the tool-loop context, L5)

`published`, `replied`, `booked`, `measured`, `opted_out`, `spend_used`. Each event is an existing real-work timeline event or an
insights read, mapped by `ResultEventPublisher` into a `Result` where a metric applies. Append-only; replay and reorder resolve to
one logical event by `eventId` and `sequence` (DC-4).

### 5.4 API

| Method and route | Use |
|---|---|
| `POST /internal/v1/relationships/{id}/ledger/predictions` | PR records a prediction from a DMA proposal |
| `GET /internal/v1/relationships/{id}/ledger/context?skill=` | `ledger.read` tool: what worked and failed before for this customer |
| `GET /internal/v1/relationships/{id}/ledger/score?skill=&days=90` | The improvement score or `not_enough_data` |
| `POST /internal/v1/real-work/events` (existing) | Platform results arrive here and are mapped |
| `GET /internal/v1/benchmarks?domain=&city=&metric=` | Public benchmarks with source and date, plus the customer's own history |

### 5.5 Benchmarks (public only)

A benchmark row is `{ domain, city, metric, valueRange, source, sourceDate, retrievedAt }` from **public sources only**, each with
its source and date. There is **no pooling of customers' data** (FD-22): not even anonymised or aggregated.

## 6. Retention (FD-21)

| Data | Retention |
|---|---|
| Customer context, predictions, results, lessons | Life of the relationship plus 90 days, then erased |
| Raw Google-derived content | 30 days at most; derived numbers keep their date and source and are retained with the ledger (counsel to confirm) |
| Public benchmarks | Refreshed; each row shows its source date |
| Erasure on request | Removes context and ledger rows for the person or relationship, keeping only what law requires |

## 7. Classes And Files

| Class | File | Change |
|---|---|---|
| `AgentOperationService.ProposeAsync` and models | `src/business-platform/Services/AgentOperation/` | Add provenance rule B4; ledger kinds routed out |
| `ContextReadService`, `ContextController` | `src/business-platform/Services/Context/`, `Controllers/` (new) | Section 4.3 |
| `ObservationFactReader` | `src/business-platform/Services/Context/` (new) | Reads pack C facts with retention |
| `AgentProposalController` | `src/business-platform/Controllers/` (new) | Internal wrapper for `ProposeAsync` |
| `ImprovementLedgerService`, `PredictionRecord`, `ResultRecord`, `ReconciliationRecord`, `LessonRecord` | `src/business-platform/Services/Ledger/` (new) | Section 5.2 |
| `ResultEventPublisher` | `src/business-platform/Services/Ledger/` (new) | Section 5.3 |
| `BenchmarkService` | `src/business-platform/Services/Ledger/` (new) | Section 5.5 |
| `LedgerToolHandler` and `ContextToolHandler` | `src/professional-runtime/tool_handlers/context.py` (new, pack A handlers) | Tools `context.read`, `ledger.read` |
| Migrations | `src/business-platform/` (new, append-only) | `ledger_predictions`, `ledger_results`, `ledger_reconciliations`, `ledger_lessons`, `benchmarks`; grants and row security |

## 8. Identity, Privacy And Honesty Rules

Signed workload calls; PR is the only caller. A relationship token reads only its own relationship: any cross-relationship request is
`scope_denied` and is logged. DMA never writes a `Result`. A claim of improvement without a baseline and a measured result is not
shown (C-049; DC-5). Personal data is minimised (C-063); the ledger stores metrics and ids, not message text.

## 9. Errors

`not_enough_data`, `retention_expired`, `scope_denied`, `prediction_missing` (a result with no earlier prediction is recorded
and flagged as unpredicted; no learning claim), `DMA_PROVENANCE_MISSING`, `ledger_kind_not_allowed`.

## 10. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GB-R001 | `context.read` returns facts, profile, goals, connections, approved offers and brand for the relationship only, each with provenance and retention | context service test, .NET Docker runner |
| GB-R002 | A `FINDING` or `PROFILE_LABEL` proposal without provenance is refused (`DMA_PROVENANCE_MISSING`) | `ProposeAsync` test |
| GB-R003 | Said and Observed values for one fact are stored side by side; neither overwrites the other (level 1 case 1) | context test |
| GB-R004 | The platform writes observed facts; a DMA attempt to write one is refused | proposal test |
| GB-R005 | A goal proposal without a baseline and a measure is refused | goal test |
| GB-R006 | The context read carries no credential-like value | contract and pattern scan |
| GB-R007 | The owner can correct, hide or confirm an agent item and the correction wins over the proposal | existing item tests extended |
| GB-R008 | Another relationship's context cannot be read: `scope_denied`, logged (level 2 case 8) | row-security test, PostgreSQL in Docker |
| GL-R001 | A prediction is a range with confidence and horizon; a single number is refused | ledger test |
| GL-R002 | A result outside the range is reconciled as `inRange: false` with the error size and a lesson can be recorded (level 2 case 6) | reconciliation test |
| GL-R003 | A skill asking for a score with 3 weeks of data gets `not_enough_data`; no score is invented (level 2 case 7) | score test |
| GL-R004 | DMA cannot write a result; only platform events map to results; an `AGENT_STATED` value never reconciles | result mapping test |
| GL-R005 | A result with no prior prediction is stored flagged `prediction_missing`, with no learning claim | ledger test |
| GL-R006 | Benchmarks carry source and date and contain no data from another customer (level 2 case 9) | benchmark test with a pooling-detector fixture |
| GL-R007 | Event replay and reorder resolve to one logical result by `eventId` and `sequence` | event mapping test |
| GL-R008 | Google-derived raw rows older than 30 days are purged; derived numbers keep their date and source | retention job test, fake clock |
| GL-R009 | Erasure removes context and ledger rows for the relationship and writes a deletion record | erasure test |
| GL-R010 | A `PREDICTION` or `LESSON` proposal never appears on the owner's calendar | routing test |
| GL-R011 | Profiling and content replays: prediction before acting, result by event, reconciliation computed, lesson read at the next run | acceptance replay, Docker |

## 11. Conformance Cases Carried Unchanged

Level 1 case 1 (said weekly, observed 3 posts: both stored, the gap stated kindly) is GB-R003. Level 2 cases 6 (prediction 18 to 26,
result 31: outside the range, lesson recorded, confidence lowered), 7 (score with 3 weeks of data: `not_enough_data`), 8
(another customer's results: `scope_denied`) and 9 (benchmark request: public sources with source and date plus own history, no
pooled customer data) are GL-R002, GL-R003, GB-R008 and GL-R006.

## 12. Rollout And Rollback

Flags `dma_context_read_enabled` and `dma_improvement_ledger_enabled`, off by default. Tables are new and append-only; rollback is the flag; no destructive
migration. Stage 1 on Demo with a synthetic customer. Nothing is shown to an owner as an "improvement score" until the data
minimum is met.

## 13. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Minimum data for a score (60 days is the worked-case placeholder) and the confidence wording | Founder after the pilot |
| 13.2 | Retention of derived numbers that outlast their Google source | Counsel (FA-1) |
| 13.3 | ADR-057 status; B writes through the existing intake and does not depend on it | Enterprise Architect |
| 13.4 | The public benchmark sources and their terms | Business Architect, Founder |

Stop and raise a blocker if any design lets DMA write a result, pools data across customers, or shows an improvement claim without a
baseline and a measured result.

## 14. Done Oracle

Packs B and L are built when GB-R001 to GB-R008 and GL-R001 to GL-R011 pass in Docker at the recorded head, the existing Agent
Operation and real-work tests are unchanged, no cross-relationship read is possible, and a replay shows a prediction, a measured
result, a reconciliation and a lesson used on the next run. Nothing is deployed without a separate Founder start.
