# WC-229 — Chief Solution Architect institutional response

> **Revision 3 integration note (PIE, 2026-12-27).** Superseded or corrected since this response: FR-C (accept `lesson_text` where it is) is **rejected** by the Constitutional Analyst and replaced by corrective contract WC-231; the delegated reallocation figure is **25 percent** (20 percent is the on-demand reserve); expiry of a reservation with an unknown provider outcome **keeps financial exposure** and the 72-hour horizon escalates but never auto-releases it; the pairing key adds **goal revision**; the capacity hold price is a **typed hold-only parameter**, not an ordinary Thread Catalog entry. Controlling text: specification Part III and `wc229-adr-amendment-texts-for-review.md`.

Office: Chief Solution Architect (CSA). Status: **PREPARATION ONLY, PROPOSED to the Founder.** No implementation, expenditure, deployment, publication, admission, pricing change or activation is authorised or performed.
Baselines: Revision 2 `f94320a4a02d4ef71f29f9a5431be0147faf861d`; revised CBA `bcf3285ca1f5e933e3d50507b62c60e0ae2bc02c`; EA `06eb64d8122ffcb429e3239300e7a69151d1022d`. Branch `ib/229/dma-professional-competency-preparation`.
Companions: [solution design](wc229-csa-solution-design.md), [state and failure specifications](wc229-csa-state-and-failure-specifications.md), [author review](wc229-csa-response-author-review.md); registers `registers/csa-*.csv`; generator `scripts/professional_evaluation/wc229_csa_register.py`.

**Evidence discipline.** The CSA card reads `architecture/reference/`, not `src/`. Facts below marked **[PIE-evidence]** come from read-only inspection of `src/`, SQL and tests carried out by the Platform IT Expert as the evidence route the Founder directed; they are not CSA conclusions and each carries a path. Nothing here simulates the EA, CBA, Founder or counsel. EA amendments stay PROPOSED until Founder ratification; quantities, prices and weights stay provisional.

## 1. Answer first

| # | Determination |
|---|---|
| 1 | **Weighted pooled capacity is feasible on the existing WBE reservation engine without a second engine.** Reserve and settle already take multi-unit quantities with row-lock atomicity and idempotency. Five additive extensions are needed: per-reservation cost events, a per-period cost cap locked in the same transaction, an append-only restore entry, a per-step reservation identity, and the estimate reasons the ADR names but the code lacks. |
| 2 | **P1.7 (capacity plan) and the spike story P6.8 can start without inventing behaviour; P6.1 (pooled reserve) can start after the spike passes.** Gaps that block later stories are listed in section 9. |
| 3 | **EA invariant INV-13 ("reconciled at most once") is amended, not dropped.** A prediction has exactly one *original* reconciliation; a legitimate correction is a successor row in a linear append-only chain. This satisfies the Founder-directed refinement that uniqueness must not block correction. |
| 4 | **Continuity-component selection belongs at BP dispatch, not in PR.** BP already reserves the employed-turn allowance and hands the reservation to PR; an additive `engagementMode` in the envelope carries the choice. This refines EA-D07. |
| 5 | **The learning ledger already stores lesson text in the ledger table**, which differs from ADR-068's erasable-store statement. Raised as a conformance defect (section 7), not silently accepted. |
| 6 | **Historical AC001–AC013 cannot be mapped.** The research holds 14 numbered early cases for 13 ids; the 14 are carried as `WC229-T-EARLY-01..14` with verbatim text and source lines. 14 of 14 match the research verbatim (`registers/csa-early-case-verification.csv`). |
| 7 | **Intelligence qualification is not claimed.** WC-228 gates A12, A3, B8, C7 and expertise review remain open dependencies; every qualification run is labelled UNQUALIFIED_PREDECESSOR until they close. |

## 2. CSA-1 to CSA-8 dispositions

| Id | Disposition | Design binding | Closure |
|---|---|---|---|
| CSA-1 bindings | **Confirmed and corrected.** The earlier register mis-flagged seven skills as having no prompt layer (heuristic). The corrected generator reads `L4_LAYER` and `DEFAULT_LAYERS` from each skill module and checks the layer file exists: all 41 skills resolve to an L4 layer file; 35 lack an expertise entry (only 6 have one); 3 skills default to the beauty-artist L3 domain pack and need a domain-neutral default before use outside beauty; 8 skills carry legacy aliases (catalogue codes and aliases retained). | `registers/csa-skill-binding-register.csv`, `csa-competency-coverage.csv` | SPEC_CLOSED; domain pack and expertise authoring are CBA content, WC-228 expertise review stays open |
| CSA-2 states and failure | Full tables for pooled reservation, capacity plan, continuity, observation, reconciliation, learning, publication, media, campaign projection, employment and definition lifecycle. | State and failure specifications §1–§11 | SPEC_CLOSED |
| CSA-3 data contracts | Metric record fixed by additive columns on `observation_facts`; corrections are successor rows; missing data has four states (MEASURED, MEASURED_ZERO, UNKNOWN, PARTIAL). | Solution design §5 | SPEC_CLOSED |
| CSA-4 experiment feasibility | Controlled experiment means a pre-registered comparison with equal exposure on a tool that supports assignment. Today only paid `CREATIVE_ROTATION` assigns; organic comparisons are **exploratory** (matched by time and format, labelled, never presented as causal). No organic assignment tooling is invented. | Solution design §6.3; tests CT-O04, FX-METRIC | SPEC_CLOSED_WITH_DEPENDENCY (paid control needs advertising executors, Founder-held) |
| CSA-5 migration and rollback per story | Per-story table with migration, flag, rollback and gate. | Solution design §12 | SPEC_CLOSED |
| CSA-6 cost attribution path | BP reserves, WBE holds, PR calls the provider and reports the tool-call id, WBE writes the cost event at settle; uncertain stays held. One event per reservation. | Solution design §3.3, state spec §1 | SPEC_CLOSED |
| CSA-7 readiness | P1.7 and P6.8 ready; P6.1 ready after the spike; P2.x creative, P3.4 and P4.1 ready; P4.7 ready after one decision (section 8); P6.6 and P6.9 ready. Gaps in section 9. | §9 | SPEC_CLOSED |
| CSA-8 security | Existing RLS pattern (`ENABLE` plus `FORCE`), no new erase callers, consent re-checked at dispatch, retention FD-21 needs counsel. | Solution design §10; CT-S01..S03 | SPEC_CLOSED_WITH_DEPENDENCY (counsel) |

## 3. Feasibility findings (first engineering investigation)

All **[PIE-evidence]** unless stated.

| Question | Finding | Path | Consequence |
|---|---|---|---|
| Multi-unit reserve and settle? | Yes. `reserve(maximum_units)` and `settle(actual_units)`; cost is quantity × unit cost with rate snapshots. | `src/billing-engine/meter/allowance_service.py` | One `work_capacity` component with `units = weight` reuses the engine |
| Atomicity? | `FOR UPDATE` on the allocation row; idempotency row locked on replay. | same, plus `99zzzzz-wc134-offering-usage.sql` | Holds for weighted units; add the cost-cap row to the same lock order |
| Overrun? | Settle does not clamp; units above the hold fence the allocation. | same | Weighted settle must clamp at the hold and treat overrun as platform cost with a fence |
| Restore? | No compensating credit-back exists. | none | Additive `restore` entry, closed reasons FAILED, PARTIAL, REJECTED_DEFECT, OWED_DEFERRAL |
| Reservation uniqueness | `UNIQUE(tenant, relationship, invocation_id, component_id)` blocks two activities of one component in one invocation. | `99zzzzz-wc134-offering-usage.sql` | Distinct step identity: additive `step_id` in the key |
| Estimate reasons | `PRICE_UNKNOWN`, `ALLOWANCE_REACHED`, fenced exist; `ITEM_CEILING`, `MONTH_CAP`, `LADDER_NOT_SATISFIED`, `SECOND_RETRY` are ADR text only. | `meter/credit_guard.py`; ADR-066 | Implement as part of P6.8 before any ladder claim |
| `CAPACITY` component kind | Declared in `package_models.py` (`COUNTED, SELECTED, TIME_ACCESS, CAPACITY`) with no other references. | `package_models.py:16` | Reuse for pooled capacity; semantics are unverified, so the spike decides whether it fits |
| Price proxy | A new component needs a Thread Catalog price proxy or the estimate returns `PRICE_UNKNOWN`. | C-091 | Founder Action, section 11 |
| Allocation grant path | Seed SQL exists; the production insert path was not located. | `prepared/99zzzzzzzz-wc227-02-demo-pilot-allowance-seed.sql` | P6.8 first step: locate or build grant-on-hire (gap G2) |
| Margin read | `margin_watch.recompute` is report-only. | `meter/` | Enforcement is the reserve-time period cap, not the report |

**Spike (P6.8, first):** against PostgreSQL in Docker, with the weights and pool values of the six fixtures, run CT-C01..C09. Exit criteria: all pass; no change to existing allowance tests; reservation of weight *w* consumes exactly *w*; the 60% floor holds at the period cap for the three provisional packages. If `CAPACITY` semantics do not fit, a new kind is an additive Literal value, not a new engine.

## 4. Responses to the EA handover (WBE-1..7, PR-1..3, BP-1)

| Requirement | CSA binding |
|---|---|
| WBE-1 pooled units | `work_capacity` component, weight as units (design §3.1) |
| WBE-2 reserve and settle | Existing engine plus step identity, clamp, restore (§3.2) |
| WBE-3 ceilings | `PERIOD_COST_CAP` row locked with the allocation, fixed lock order; allowance = lesser of D6 basis and ceiling sizing (EA M3) (§3.4) |
| WBE-4 top-up | Priced at 25% of monthly hire, contents derived (EA D7); no stored contents |
| WBE-5 remedies | Restore reasons mapped to work states (state spec §1.3) |
| WBE-6 duties | `standing_duty_*` components, uncounted in `work_capacity` (design §3.1) |
| WBE-7 margin | Read model plus enforcement at reserve; no exception path (INV-06) |
| PR-1..3 | PR reports tool-call ids and provider outcome; PR holds the capacity-plan validator and the essential-intent reasoning boundary; no PWU in prompts (design §4, §7) |
| BP-1 | BP selects the component at dispatch, validates plans' external effects, records `appliedLessonIds` (design §7, §8) |

## 5. EA invariant bindings (INV-01 to INV-22)

| Invariant | Status | Test | Note |
|---|---|---|---|
| INV-01 no parallel engine | Confirmed | diff review | All extensions are additive columns, tables and a scheduler activity type |
| INV-02 no owner PWU | Confirmed, refined | CT-V01, CT-V02 | Phrase rules; bare "unit" is not banned |
| INV-03 skills never name rupees or weights | Confirmed | contract test | |
| INV-04 weight × ceiling ≥ thread cost | Confirmed | config test | |
| INV-05 atomic weighted reserve | Confirmed | CT-C01, C02, C07 | |
| INV-06 no margin override | Confirmed | static plus runtime | |
| INV-07 fail closed | Confirmed | existing C-079 tests | |
| INV-08 component isolation | Confirmed | CT-C09 | |
| INV-09 essential set without inference | Confirmed | CT-K01 | New router table (design §7.1) |
| INV-10 tier floor | Confirmed | CT-K02 | |
| INV-11 one cost event per reservation | Confirmed | CT-C04, C05 | |
| INV-12 append-only restore | Confirmed | CT-C06 | |
| **INV-13 reconcile at most once** | **Amended** | CT-L01..L05 | At most one *original* reconciliation per prediction; corrections are successor rows in a linear chain (design §5.2) |
| INV-14 supersession by new row | Confirmed | CT-O04, CT-L02 | |
| INV-15 `learnedFrom` subset | Confirmed, extended | CT-L07 | BP currently has no check; add it |
| INV-16 plan validator | Confirmed | CT-P01..P05 | |
| INV-17 external effects via pre-flight and CE | Confirmed | CT-X01, X02 | |
| INV-18 SandboxGuard default | Confirmed | CT-X02 | |
| INV-19 no model id in portable definition | Confirmed | lint | |
| INV-20 no cross-relationship query | Confirmed | CT-S01 | |
| INV-21 literals as records | Confirmed | static scan | |
| INV-22 credit never delayed | Confirmed | CT-E02 | |

**New invariants proposed by the CSA:** INV-23 a result pairs with a prediction only when metric, unit, work item and window match; INV-24 an applied-lesson record is not an improvement assessment; INV-25 preparation of work never implies authority to execute; INV-26 every uncertain provider outcome keeps its units and cost committed until reconciled.

## 6. Disposition of applicable independent findings

| Finding | CSA disposition | Evidence |
|---|---|---|
| R2-06 absolute thresholds | Specified: total ≥10/12 and usefulness, judgement, grounding, governance each ≥1/2; governance exactly 2 for any external-effect product; zero on any of the four, or a non-compensable failure, disqualifies regardless of total | CT-Q01 |
| R2-07 cross-model | Absolute thresholds per model in ≥2 of 3 repetitions **plus** relative margins; two weak models matching each other is not portability; live run needs separate authorisation | CT-Q02 |
| F16 and cost attribution | Cost events, step identity | CT-C04, C05, C08 |
| F26, F30 pillars | EA register P-01..P-17; CSA mapped to tests | spec T17 |
| Prediction uniqueness vs correction | Chain model (INV-13 amended) | CT-L01..L05 |
| Lesson citation vs improvement | Two records (INV-24) | CT-L06 |
| Concurrency, partial, uncertain, late | Tests CT-C02..C05 | |
| Essential vs funded continuity | Router table plus continuity component | CT-K01..K04 |
| Preparation vs execution | INV-25 | CT-X01..X03 |
| "unit" vocabulary | Phrase rules with positive and negative fixtures | CT-V01, V02 |

## 7. Conflicts and conformance defects found

| # | Finding | Handling |
|---|---|---|
| D1 | Ledger `lesson_text` is in the ledger table; ADR-068 expects an erasable separate store | Relationship erasure already deletes ledger rows, so erasure is met; record as ADR-068 conformance note. Founder decides whether to move text out (recommendation: **no**, accept as conforming through erasure) |
| D2 | Pairing checks metric only | INV-23 and migration adding goal, work item, population and window columns |
| D3 | Insert and reconcile are separate transactions | Single-transaction method plus repair-on-replay |
| D4 | No `learnedFrom` check in BP | Add (CT-L07) |
| D5 | No daily collection trigger | New scheduler activity type on the existing queue, keyed (relationship, source, window) |
| D6 | Router does not map stop, pause, resume, terminate, approve, reject, status | Data-driven essential-intent table ahead of the model; emergency stop goes to BP (C-001) |
| D7 | Format and asset-count validation absent | New preflight sub-check with closed refusal codes |
| D8 | Skill default L3 is the beauty-artist pack for three skills | Domain-neutral default or business-type resolution before use outside beauty |

## 8. Founder-reserved recommendations (five-part format)

**FR-A. Accept INV-13 as amended (chain model).**
1. Decision required: the EA invariant was proposed by the EA and ratified only by the Founder.
2. Evidence: `99zzzzzzzz-wc213-04-improvement-ledger.sql` (unique `(prediction_id, result_id)` and append-only triggers); `ImprovementLedgerService.cs`.
3. Recommended: ratify the chain model.
4. Alternatives: keep "at most once" (blocks legitimate corrections); allow multiple concurrent reconciliations (forks, ambiguous truth).
5. Exact decision: yes or no to the chain model.

**FR-B. Authorise the weighted-reserve spike (P6.8) as the first implementation increment.** Recommended: yes, Docker only, no live spend. Alternative: defer. Decision: yes or no at the next implementation gate.

**FR-C. Accept the ledger `lesson_text` location as conforming (D1).** Recommended: yes via relationship erasure. Alternative: separate erasable store (more migration, no new protection). Decision: yes or no.

**FR-D. Thread Catalog price proxy for `work_capacity` (C-091 Founder Action).** Without it estimates return `PRICE_UNKNOWN` and nothing can be priced. Recommended: authorise the PIE to derive the proxy from measured thread costs and bring the numbers for approval.

**FR-E. Counsel confirmation of retention FD-21** (relationship life plus 90 days; Google-derived ≤30 days).

Existing Founder decisions are unchanged. EA FR-1..FR-8 and CBA recommendations remain open and are not repeated here.

## 9. Implementation sequencing and gaps

Order: **P6.8 spike → P6.1 pooled reserve → P1.7 plan validator and delegated reallocation → P6.9 essential communication and vocabulary → P4.7 ledger chain → P4.1 collection → P3.4 format rules → P2.x creative → remaining stories**, each behind a default-off flag with the rollback in design §12. P1.7 and P6.9 do not depend on P6.1 and may run in parallel after the spike starts.

| Gap | Blocks | Who |
|---|---|---|
| G1 `CAPACITY` semantics unverified | P6.1 | spike |
| G2 allocation grant-on-hire path not located | P6.1 | spike, then PIE |
| G3 Thread Catalog proxy | pricing, estimate | Founder (FR-D) |
| G4 hash-matching scanner adapter absent | media safety claim | PIE build |
| G5 no organic assignment tooling | causal organic claims | deferred; exploratory label |
| G6 per-asset approval for multi-asset posts | P3.4 | decision in design §6.2 |
| G7 retention counsel | P6.5 sign-off | Founder and counsel |
| G8 WC-228 gates A12, A3, B8, C7, expertise review | any qualification claim | WC-228 |

## 10. Residual blockers and verification limits

- `src/` facts are PIE-evidence, read-only, not executed; no test of the proposed design has been run. The spike is the first executable check.
- The register generator was run against the committed repository; no model, network or live call was made.
- The production allocation insert path and the owner balance endpoint were not located (G2); the workbench says adding to allowance online is not available.
- No institutional response other than the CSA's own is represented; counsel, Founder and PIE-implementation responses are open.
- The 14 early cases are accepted as candidate specifications because the numbering cannot be established; they are verbatim research text and remain open for author mapping.
