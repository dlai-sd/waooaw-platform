# WC-229 independent review — findings F01–F40

**Reviewed commit:** `f9571f0aaca92221ea8b67d0d99370a4136aaea2`  
**Main baseline reported by PIE:** `eef75e34d4dc2cea5f1fbbff3dc0cf18824b6bd6`  
**Verdict:** FAIL — complete specification / implementation-readiness gate. Preparation is useful; implementation approval should be withheld.

## Review basis and limitations

The review retrieved the committed contract, specification, author review and EA/CSA requests. It is a document-level independent challenge, not an exhaustive source-to-test audit. The reviewer did not independently replay PIE's simulation, audit every CSV row or repository dependency, or reopen every Revision 69 artifact. Findings are review challenges requiring evidence-backed disposition, not proof that every corresponding capability is absent from the platform. No repository change or spend was authorised or performed.

Sources at the reviewed commit:
- [Contract](https://github.com/dlai-sd/waooaw-platform/blob/f9571f0aaca92221ea8b67d0d99370a4136aaea2/work-contracts/WC-229-dma-professional-competency-upgrade.md)
- [Specification](https://github.com/dlai-sd/waooaw-platform/blob/f9571f0aaca92221ea8b67d0d99370a4136aaea2/architecture/reference/components/dma-professional-competency-wc229-specification.md)
- [Author review](https://github.com/dlai-sd/waooaw-platform/blob/f9571f0aaca92221ea8b67d0d99370a4136aaea2/validation/evidence/wc229/wc229-author-review.md)
- [EA/CSA requests](https://github.com/dlai-sd/waooaw-platform/blob/f9571f0aaca92221ea8b67d0d99370a4136aaea2/validation/evidence/wc229/wc229-ea-csa-review-requests.md)

## Executive assessment

The submitted package is a credible preparation draft for a DMA competency upgrade, not yet the complete DMA professional specification expected by the Founder. Separate the target professional definition, WC-229 implementation increments, and Founder-controlled execution gates. Excluding actual deployment and paid execution from preparation is correct; omitting their design and readiness requirements from the complete specification is not. Preserve existing architecture and reuse verified capabilities rather than duplicate specifications or mechanisms.

## A. Professional identity, skills and intelligence

| Finding | Severity | Evidence and required correction |
|---|---|---|
| F01 — No complete target professional definition | P0 | Specification §3 defines competency changes, not the complete employed DMA. Produce a consolidated target definition covering identity, responsibilities, capabilities, operating cycles, authority and deliverables. |
| F02 — Existing 41 skills protected prematurely | P0 | R034 prohibits adding, removing or renaming skills. Our research established that neither 23 nor 41 is a target. Permit evidence-driven consolidation, extension, replacement or retirement through the existing admission process. |
| F03 — Intelligence foundation assumed sufficient | P0 | The contract says WC-228 reasoning mechanisms are reused unchanged, although A12 and other qualification obligations remain open. Reuse the architecture, but establish whether the delivered intelligence satisfies the new professional requirements. |
| F04 — Domain expertise under-specified | P1 | Twenty-business knowledge requirements are carried into fixtures. Fixtures are not runtime expertise. Specify the actual expertise assets, discovery triggers, applicability, knowledge acquisition, maintenance and qualification. |
| F05 — Employed capabilities lack target inventory | P0 | Existing employed behaviour exposes one capability. The contract says to extend declarations but does not enumerate the complete target capability set, triggers, eligible actions and expected outputs. |
| F06 — Communication intelligence insufficient | P1 | Language and script are included in the shared contract, but professional tone, questioning economy, contextual communication, proactive contact and customer interaction quality lack comprehensive specifications. |
| F07 — Skill composition insufficient | P1 | Individual competency mappings do not define how DMA combines skills to complete a business assignment, manage dependencies and recover when an intermediate skill fails. |

Avoiding a parallel registry is correct; freezing the existing skill catalogue is not necessarily correct. Competencies should determine professional responsibilities, not be forced into historical skill identities.

## B. Marketing work and professional delivery

| Finding | Severity | Evidence and required correction |
|---|---|---|
| F08 — Creative intelligence reduced to production checks | P1 | P2.2 and P2.3 emphasise copy, screenplay, digest binding and inspection. Add explicit requirements for campaign themes, subthemes, narration, visual storytelling, brand differentiation and platform-native creative decisions. |
| F09 — Multimedia target unresolved | P0 | Video, avatar and voice are deferred. Define their target professional capabilities, supported formats, production lifecycle, inspection, costing and admission requirements, even if implementation is phased. |
| F10 — Distribution capability matrix missing | P1 | Specification §6 acknowledges unsupported channels but does not enumerate target channel operations, actual connector availability, formats, permissions, observations and fallback behaviour. |
| F11 — Specialist competencies reduced to advice | P1 | P5.1–P5.4 concentrate on drafts, advice and handoffs. Define the complete intended operational responsibilities for search, website, conversion, lifecycle, reputation, leads and paid marketing. |
| F12 — Publication changes prematurely excluded | P1 | Specification §8 says approvals and executors require qualification only, with no behaviour changes. Earlier research identified media-format and publication-contract limitations. Verify these before deciding that no changes are necessary. |
| F13 — Campaign operating model incomplete | P1 | P3.3 establishes accountability but needs an explicit lifecycle for planning, approval, production, scheduled delivery, monitoring, exception management, revision and closure. |

Producing an image and checking its exact text does not establish persuasive, distinctive, commercially appropriate or platform-native creative quality. The research identified this weakness in its own specimens.

## C. Performance intelligence and learning

| Finding | Severity | Evidence and required correction |
|---|---|---|
| F14 — Daily observation coverage undefined | P1 | P4.1 says supported incremental metrics will be collected. Specify the actual source-by-source metric availability, permissions, collection cost, freshness, pagination, cumulative counters and unavailable observations. |
| F15 — Monthly and quarterly semantics incomplete | P1 | Existing weekly/monthly windows are seven and 28 days. Define calendar months versus employment billing periods, partial periods, quarterly comparability and timezone boundaries. |
| F16 — Improvement ledger correctness unresolved | P0 | P4.6 addresses lesson applicability and supersession, but earlier research also identified prediction matching, unit/work-item alignment, corrected results and reconciliation atomicity. These need explicit source-level dispositions and acceptance tests. |
| F17 — Learning application insufficiently specified | P1 | Define how relevant lessons enter the reasoning request, how competing or invalidated lessons are handled, and how applied lessons are linked to subsequent work products. |
| F18 — Commercial learning qualification missing | P1 | Demonstrate improvement in business-relevant outcomes, not merely changes in generated content or higher engagement metrics. |

P4 is one of the stronger sections. Specify the closed loop: business objective and baseline → prediction and professional work → independent observation → evidence reconciliation → applicable professional lesson → changed subsequent work → independent outcome evaluation. Each transition requires evidence, ownership, identity, failure handling and qualification. Synthetic tests cannot establish realised commercial improvement.

## D. Commercial architecture, taxation and billing

| Finding | Severity | Evidence and required correction |
|---|---|---|
| F19 — Commercial package definition absent | P0 | P0.2 reads existing packages, but the contract excludes changing packages. Define the target employment packages, entitlements, capabilities, cadence, limits and customer promises through the appropriate commercial authority. |
| F20 — GST treatment incomplete | P1 | GST-exclusive revenue calculation is correct in principle. Complete the tax applicability, invoicing, discounts, credit notes, refunds, rounding, tax-rate versioning and reconciliation requirements, identifying existing WBE reuse. |
| F21 — Cost model not entitlement-derived | P0 | Specification §7 assumes 123 planner calls and 12 images. Derive workload scenarios from actual purchased entitlements, professional operating cycles and realistic customer interactions. |
| F22 — Margin enforcement and entitlement conflict | P0 | The contract requires both a hard margin floor and preservation of entitlements. Specify what happens when fulfilment of purchased obligations would breach the cost ceiling. |
| F23 — Commercial lifecycle missing | P1 | Specify trial economics, conversion to employment, billing periods, renewals, upgrades, downgrades, cancellation, failed payments, suspension and outstanding obligations. |
| F24 — Cost attribution incomplete | P1 | Include retries, failed generations, inspections, observation calls, storage, third-party operations and shared infrastructure allocation. Verify that every cost is attributed exactly once. |
| F25 — Unsafe rollback possibility | P0 | Specification §8 permits switching cost enforcement to report-only. This must not allow continued cost-bearing execution in violation of the mandatory margin policy. |

At an assumed 18% GST rate, the proposed caps are mathematically consistent with the agreed 60% margin floor:

| GST-inclusive fee | Net revenue | Maximum delivery cost |
|---:|---:|---:|
| ₹5,000 | ₹4,237.29 | ₹1,694.91 |
| ₹10,000 | ₹8,474.58 | ₹3,389.83 |
| ₹15,000 | ₹12,711.86 | ₹5,084.74 |
| ₹20,000 | ₹16,949.15 | ₹6,779.66 |

Example: a customer purchases 20 creative assets but allowable cost is exhausted after 15. DMA cannot silently reduce purchased entitlements or independently override the margin floor. Specify prevention, escalation and authorised resolution. Correct arithmetic alone is not a complete commercial specification.

## E. WAOOAW architecture, pillars and reuse

| Finding | Severity | Evidence and required correction |
|---|---|---|
| F26 — Pillar-level fitment missing | P1 | Specification §5 maps responsibilities to components. Extend this into explicit conformance with WAOOAW's institutional mandates, architectural pillars, constitutional principles and applicable design policies. |
| F27 — Reuse assertions not sufficiently bound | P0 | P0.1 and CSA-1 defer exact source, schema, declaration and test binding. Complete this before declaring the specification implementation-ready. |
| F28 — Architecture decisions outstanding | P0 | Seven EA questions remain unanswered, including proposal vocabulary, improvement ledger, cost enforcement and multimedia architecture. |
| F29 — Solution design outstanding | P0 | Eight CSA requests remain unanswered, including data contracts, state transitions, failure handling and implementation readiness. |
| F30 — CE treated as read-only without full conformance disposition | P1 | Preserve CE ownership and avoid unnecessary modifications, but demonstrate that all new professional behaviours are compatible with existing governance and admission contracts. |

Retain no-parallel-engine and reusable-versus-professional separation. Reuse must be demonstrated through fitment, not merely instructed.

## F. Employment lifecycle, customer experience and operations

| Finding | Severity | Evidence and required correction |
|---|---|---|
| F31 — Employment lifecycle confused with software lifecycle | P0 | Specification §8 addresses version pins, migration and rollback. It does not comprehensively define trial, induction, hiring, recurring work, renewal, suspension and termination. |
| F32 — Customer experience under-specified | P1 | Web ownership is limited to stories that mention it. Specify how customers see professional work, review creative assets, understand performance, manage entitlements and resolve exceptions. |
| F33 — Operational observability insufficient | P1 | Define professional decision traces, execution status, cost visibility, evidence lineage, alerts, operational health and incident handling. |
| F34 — Deployment design deferred | P1 | Deployment execution is correctly unauthorised, but environment configuration, feature switches, migration order, compatibility, rollout and rollback design must exist before implementation. |
| F35 — Security requirements not yet concrete | P1 | Specification §6 provides principles. CSA-8 must translate them into concrete data flows, authorisation boundaries, retention, erasure and isolation tests. |

## G. Research coverage and qualification

Inherited evidence: 47 of 460 candidate cells have bounded work-product evidence; 413 are specification-only. Independent and runtime qualification are zero in the inherited research register. These are not claims that no other repository tests exist.

| Finding | Severity | Required correction |
|---|---|---|
| F36 — Acceptance cases not executable | P0 | The author review confirms 164 recovered excerpts are one-line locators and 13 remain unbound. Convert them into concrete test specifications before implementation, or explicitly justify their disposition. |
| F37 — Qualification depth unspecified | P0 | P6.3 says cases will be run at stated depth. Define the depth for each competency and business assignment, mandatory evidence, pass thresholds and non-compensable failures. |
| F38 — Cross-model qualification insufficiently concrete | P1 | Specify comparable inputs, model configurations, repetitions, blind judging, statistical interpretation, quality thresholds, latency and cost comparison. |
| F39 — WC-228 obligations carried but not resolved | P0 | Define dependency and release gates for A3, A12, B8, C7 and expertise review. Do not build a qualification claim on an unqualified predecessor. |
| F40 — Evaluation estimate incomplete | P1 | The ₹6,255.60 estimate is assumption-based. Reconcile it against actual qualification depth, model rates, repetitions, media production, independent review and reusable evidence. |

Do not inflate 177 historical acceptance cases into 177 mandatory live model tests. Choose deterministic, integration or professional work-product evaluation as appropriate.

## Author review and simulation assessment

Repository reconciliation, limitation disclosure and commercial discrepancy identification are good. Register preservation is reported but not fully audited independently. Architecture and solution reviews are requested, not completed. Contract simulation is useful but limited; runtime feasibility and professional qualification are not demonstrated. PIE acknowledges family-level test mapping, no professional content generation in its 20-business simulation, and unresolved architecture questions. Its simulation PASS and this readiness FAIL measure different things.

## Preserve these strengths

- Hiring fee inside customer marketing expenditure; 60% margin on GST-exclusive revenue; no assumed ad spend.
- No parallel reasoning engine, memory store, scheduler, billing system or evaluation framework.
- Exact approval and receipt requirements.
- Distinction between merged, published, admitted, activated and deployed.
- Honest disclosure of unavailable capabilities and unverified outcomes.
- Founder authority and institutional ownership.

## Disposition and next checkpoint

This document supplies the exact finding wording from the prior review; it does not replace the existing contract or commission another research cycle. PIE should use existing evidence and amend existing specifications wherever possible. For each finding, record agreement or evidence-backed disagreement, exact source and corrected section, story/requirement/test binding, residual dependency and closure status. A verified existing capability can close a finding without new implementation. Do not close a finding merely by assigning it to future work.

PIE may complete independently resolvable preparation now. EA, CSA and Chief Business Architect decisions must come from their authorised offices, not simulated responses. Prepare concise evidence-backed decision packages only for unresolved matters within their mandates. Consolidate Founder decisions, distinguishing already-made decisions requiring formal recording from genuinely new decisions. Commercial read-back requires appropriate read-only authorisation. Do not reopen established decisions without evidence. Multimedia can be phased without omitting target requirements; no provider or entitlement is approved by this review.

Return revised SHA, disposition register, corrected specifications, institutional decision packages and remaining blockers. No productive implementation, paid evaluation, deployment, publication, admission or activation is authorised. WC-229 numbering and roadmap deviation remain Founder-reserved.

## Final verdict

| Gate | Verdict |
|---|---|
| Research direction alignment | Broadly aligned |
| Commercial completeness | FAIL |
| Professional intelligence completeness | FAIL |
| Full DMA functional specification | FAIL |
| Architectural separation | Good direction; review pending |
| Engineering implementation readiness | FAIL |
| Preparation work quality | Useful foundation |
| Implementation authorisation | Withhold |
