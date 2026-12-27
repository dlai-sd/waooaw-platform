# WC-229 — Independent review finding register

Candidate: `ffd89cd0976e67685561462d237fce95760a2767`. Verdict: HOLD. 52 findings: 9 blockers, 33 major corrections, 10 gated dependencies. Gated items require explicit enforceable dependencies, not premature approval. Findings may be challenged with exact evidence.

| ID | Severity | Finding and required correction |
|---|---|---|
| IR3-01 | Blocker | WC-231 rollback disables consent gate. Preserve consent enforcement through rollback; fail closed. |
| IR3-02 | Blocker | WC-230 S01 immediate default conflicts with implementation note 2 rejecting absent choice. Default immediate; period-end requires explicit election. |
| IR3-03 | Major | Minute billing vs second refund precision. Establish authoritative timestamp, precision, rounding and boundary tests. |
| IR3-04 | Blocker | Mutable erasure_status conflicts with append-only lesson row. Derive state from payload and append-only erasure evidence or compliant mechanism. |
| IR3-05 | Blocker | Flagged text/payload updates insufficiently restrict migration. Restrict role, operation, transition and audit; close exception after migration. |
| IR3-06 | Major | Withdrawal omits loaded context, caches, queued work and in-flight inference. Invalidate and revalidate before use/effects. |
| IR3-07 | Major | Counsel-directed digest removal conflicts with append-only evidence. Specify lawful digest-erasure mechanism before permanent representation. |
| IR3-08 | Blocker | WC-230 rollback restores nonconformant lifecycle. Preserve termination/refund/credit rights; fence affected operations. |
| IR3-09 | Major | Old pending terminations retained until election. Specify notices, remedies and previously denied immediate termination, subject to counsel. |
| IR3-10 | Gated | Refund timing, cooling-off, retention, consent and tax require counsel. Preserve gates; no invented defaults. |
| IR3-11 | Gated | Starter 59.39% sensitivity fails 60%. Block package approval until compliant sizing and value; no provisional 81-PWU activation. |
| IR3-12 | Major | No live price/transition claim exceeds repository-only evidence. Correct wording and retain deployed verification. |
| IR3-13 | Major | ADR-066 hold ceiling used in pooled floor yet excluded from economic cost. Separate conservative sizing from actual cost; no double count. |
| IR3-14 | Major | Exposure formula insufficient for partial settlements/open overruns. Define disjoint partial, uncertain, late and excess exposure. |
| IR3-15 | Major | Carried top-ups raise cap without lot-level revenue/cost authority attribution. Specify carry-over, consumption, no expiry and refunds without double revenue. |
| IR3-16 | Major | D6 1.5x mean/30 samples not hard maximum. Separate statistical sizing from enforceable attempt/token/media/retry/activity ceilings. |
| IR3-17 | Major | CM-08 refunds as delivery costs risks double deduction. Refund principal reduces revenue; processing fees separate. |
| IR3-18 | Major | Essential/emergency platform costs incompletely allocated. Attribute overhead and actual costs without blocking rights. |
| IR3-19 | Gated | No measured costs/payment rate/complete minimum-tier schedule. Keep assumptions provisional; sensitivity passes not qualification. |
| IR3-20 | Gated | 60% Founder Action unissued. Complete exact wording separating buffers and realised economic costs. |
| IR3-21 | Major | PI-04 DMA owns goal risks authority confusion. Customer owns objective; DMA accountable for pursuit and recommendations. |
| IR3-22 | Major | Expertise precedence insufficient for conflicts/staleness. Specify applicability, freshness, uncertainty and refusal. |
| IR3-23 | Major | P1.9 mixes authoring, independent review and qualification. Separate buildable infrastructure, content and gated review/qualification. |
| IR3-24 | Major | PI-12 identical model quality contradicts bounded variation. Apply approved absolute and relative thresholds. |
| IR3-25 | Major | P2.4 permits removing multimedia promise. Preserve video, voice and avatar target; defer availability/vendor implementation. |
| IR3-26 | Major | Learning comparison metric/unit/window insufficient. Include population, context, goal revision and uncertainty. |
| IR3-27 | Gated | Expertise/work products not authored or independently qualified. Preserve scope; skeletons not admitted expertise. |
| IR3-28 | Gated | Dormant/unavailable specialist execution and multimedia. Retain target, dependencies and pre-hire disclosures. |
| IR3-29 | Blocker | WC230 S05 depends on P6.8 top-up behaviour but P6.8 is feasibility. Bind actual production dependency separately. |
| IR3-30 | Major | P6.6 and WC230 mutual dependency. Produce story DAG proving no circular gates. |
| IR3-31 | Major | SKIP LOCKED may select different prediction under contention. Specify deterministic locking, retry and concurrency tests. |
| IR3-32 | Major | Chain constraints insufficient for scope/identity/cycles. Enforce same prediction, relationship and measurement lineage; test failures. |
| IR3-33 | Major | Historical records lack goal revision keys. Specify migration, unknowns, non-pairable records and replay; no fabricated identities. |
| IR3-34 | Major | Late settlement after write-off may auto-deliver despite changed authority. Separate finance from release; revalidate. |
| IR3-35 | Major | CE read-only claim conflicts with wider governance bindings. Clarify invocation vs modification and dependencies. |
| IR3-36 | Gated | Exact ADR texts unaccepted. Preserve review and formal acceptance before dependent implementation. |
| IR3-37 | Blocker | P6.3 counts unresolved AC001–004. Exclude all AC001–013 from executable coverage. |
| IR3-38 | Blocker | P6.1 counts superseded AC059–062. Exclude and bind valid GST-exclusive replacements. |
| IR3-39 | Major | WC230-S09 ADEQUATE without fixture; counsel/Founder obligation. Classify governance completion evidence. |
| IR3-40 | Major | Positive/negative presence insufficient for broad P1.9/P5.1. Cover every atomic obligation. |
| IR3-41 | Major | Shared test families may not exercise each mapped requirement. Trace specific assertions. |
| IR3-42 | Major | Missing dedicated failure coverage for escalation, consent-safe rollback, migration mutation and partial settlement. Add regression specifications. |
| IR3-43 | Gated | WC228 A12/A3/B8/C7/expertise open. Preserve qualification gates. |
| IR3-44 | Gated | Paid estimates assumed; reviewers unappointed. Rebase costs and seal cases before authorised evaluation. |
| IR3-45 | Blocker | Uncommitted research ZIP/temp path prevents clean regeneration. Durable checksum-verified input and clean-checkout procedure. |
| IR3-46 | Blocker | Record Control omits preparation PR/merge gate. Include PR, CI, Founder merge approval and merged-main baseline throughout. |
| IR3-47 | Major | WC230/231 numbers proposed; roadmap incomplete. Verify registry and Founder confirmation. |
| IR3-48 | Major | Generator truncation/restoration and prohibited edits disclosed. Inspect complete diff and clean regeneration. |
| IR3-49 | Major | Obsolete FD IDs and findings remain current despite supersession banners. Normative consistency pass. |
| IR3-50 | Major | Author review claims no contradiction despite identified defects. Correct verdict and regenerate. |
| IR3-51 | Major | Failed spike/dependency may block all-story completion before testing. Preserve consolidated testing per authorised scope and explicit blocked dispositions. |
| IR3-52 | Gated | Draft instruments/ADRs not effective by merge. Preserve formal acceptance records. |

## Evidence locations (at pinned candidate)
- `work-contracts/WC-229-dma-professional-competency-upgrade.md`
- `work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md`
- `work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md`
- `architecture/reference/components/dma-professional-competency-wc229-specification.md` (Part III)
- Under `validation/evidence/wc229/`: `registers/story-acceptance-binding.csv`, `wc229-commercial-readback-report.md`, `wc229-adr-amendment-texts-for-review.md`, `wc229-independent-review-handover-index.md`, `wc229-preparation-closure-report.md`, `wc229-final-author-review.md`.

## Review limitations
Prior review inspected the controlling specification Part III, substantial portions of WC229, both corrective contracts and the listed evidence. It did not exhaustively audit all YAML ledgers, 336 acceptance rows, 195 historical mappings, source evidence or generator diffs; no independent runtime or preparation checks were executed. HOLD is supported by identified defects, not an exhaustive certification. Verify corrections before PASS. No implementation or expenditure authorised.
