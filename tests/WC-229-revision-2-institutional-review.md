# WC-229 Revision 2 — Independent review and institutional decision brief

Reviewed commit: `f94320a4a02d4ef71f29f9a5431be0147faf861d`  
Branch: `ib/229/dma-professional-competency-preparation`  
Main baseline: `eef75e34d`  
Status: preparation only; implementation-readiness NOT MET.

## 1. Review basis and verdict

Revision 2 materially improves the target professional definition, governed skill evolution, capability inventory, multimedia roadmap, commercial and employment lifecycle, cost enforcement and qualification design. Retain this work; do not restart research or rewrite the specification wholesale.

Reviewed directly at the pinned commit: finding disposition register, institutional decision packages and selected specification sections T13, T15–T17 and T20. This is not an exhaustive audit of 46 stories, 53 requirements, 26 capabilities, individual acceptance fixtures or a replay of 73 simulation checks. All 40 original findings are not independently closed. The original F01–F40 review is already committed at `tests/WC-229-independent-review-F01-F40.md`.

Repository documents (all at the reviewed SHA):
- [Specification](https://github.com/dlai-sd/waooaw-platform/blob/f94320a4a02d4ef71f29f9a5431be0147faf861d/architecture/reference/components/dma-professional-competency-wc229-specification.md)
- [Finding register](https://github.com/dlai-sd/waooaw-platform/blob/f94320a4a02d4ef71f29f9a5431be0147faf861d/validation/evidence/wc229/wc229-finding-disposition-register.md)
- [Institutional decision packages](https://github.com/dlai-sd/waooaw-platform/blob/f94320a4a02d4ef71f29f9a5431be0147faf861d/validation/evidence/wc229/wc229-institutional-decision-packages.md)
- [Contract](https://github.com/dlai-sd/waooaw-platform/blob/f94320a4a02d4ef71f29f9a5431be0147faf861d/work-contracts/WC-229-dma-professional-competency-upgrade.md)

## 2. Additional independent findings — exact controlling wording

| ID | Issue | Required resolution | Proposed routing |
|---|---|---|---|
| R2-01 | Conversation-turn entitlements | Explain whether restricting conversation to 40, 80 or 150 turns is compatible with employing a professional. Distinguish customer entitlements from internal cost-control assumptions. | CBA-1, CBA-6; T16.1; F19/F21 |
| R2-02 | Package value | Demonstrate why these quantities constitute commercially useful marketing employment for the 20 business profiles, rather than a content-production subscription. | CBA-1, CBA-2; T16.1; F19/F21 |
| R2-03 | Margin exception | T16.3 permits a Founder cost-exception. This conflicts with the mandatory 60% minimum unless an explicit policy amendment permits exceptions. | CBA-4, EA-4; T16.3, T20.3 NC-5; F22/F25 |
| R2-04 | Worst-case cost | A 15% retry reserve and assumed average unit costs do not establish a worst-case delivery cost. Define enforceable exposure ceilings and stress scenarios. | CBA-1, EA-4, CSA-6; T15–T16; F21/F24 |
| R2-05 | Credit-note consequences | Refunds reduce net revenue after costs may already have been incurred. Specify how unavoidable realised margin shortfalls are recorded and resolved without misrepresenting compliance. | CBA-3, CBA-4; T15–T16; F20/F22 |
| R2-06 | Quality threshold permits zero in some dimensions | A work product with zero usefulness or professional judgement should not qualify merely because its aggregate score reaches 10/12. | CSA-7; T20.2; F37 |
| R2-07 | Relative model portability | A candidate model must meet absolute professional qualification thresholds as well as relative comparison thresholds. Two poor models being comparable does not establish portability. | CSA-7; T20.4; F38 |
| R2-08 | Commercial pilot scope | One business over two periods can demonstrate bounded commercial feasibility, not general commercial effectiveness across all 20 business profiles. Limit the claim accordingly. | CBA, CSA-7; T13, T20.2; F18/F37 |

Routing is a recommendation, not an institutional decision. Preserve original F01–F40 IDs and append these eight findings rather than replacing the original register.

## 3. Commercial decision evidence

Founder decisions already made during research: hiring fee INR 5,000–20,000 inclusive of GST and inside the customer's marketing expenditure; no assumed advertising spend; minimum 60% margin on GST-exclusive revenue; optimise across skills while preserving purchased entitlements and authority. Formal records are outstanding. Do not reopen these decisions merely to unblock preparation.

PIE's T16.1 proposed 30-day packages (not approved):

| Entitlement | Starter | Runner | Winner |
|---|---:|---:|---:|
| Gross fee INR | 5,000 | 10,000 | 20,000 |
| Conversation turns | 40 | 80 | 150 |
| Calendar plans | 1 | 1 | 1 |
| Organic posts | 12 | 20 | 30 |
| Images | 12 | 20 | 30 |
| Short videos, phase 2 | 0 | 4 | 8 |
| Weekly/monthly reviews | 4/1 | 4/1 | 4/1 |
| Experiments | 1 | 2 | 4 |
| WhatsApp windows | 30 | 60 | 120 |
| Assumed delivery cost INR | 1,044.88 | 1,840.86 | 3,376.43 |
| Cost cap INR at 18% GST | 1,694.91 | 3,389.83 | 6,779.66 |

These are assumed economics, not measured cost or actual configured packages. Existing source reportedly contains only a draft illustrative INR 2,000 Starter. Read-back needs explicit authority. The commercial office should recommend a professional employment offer rather than simply ratify these quotas. Define customer promises, flexible resource allocation, entitlement accounting, availability by phase, refunds and remedies. Do not sell unsupported capabilities. Preserve the mandatory margin floor; a realised shortfall is not compliance and must be recorded truthfully. Do not silently reduce purchased entitlements.

## 4. F16 — ledger reconciliation

Accept the partial disagreement about existing prediction matching, replay, correction and supersession functionality. Do not rebuild verified mechanisms. T13 itself retains concurrent single-use prediction consumption (AC146), interruption after result insert (AC145), unit/work-item alignment beyond metric name (AC133, AC142, AC143), applicability/confidence/measurement scope/supersession fields, contradicted-lesson filtering and applied-lesson-to-work linkage. These remain explicit acceptance obligations. Referenced WC213LedgerTests.cs tests were not independently rerun. F16 is not unconditionally closed.

## 5. AC001–AC013 — research reconciliation

Do not invent historical numbering. Retain the 13 unbound historical references. PIE's fourteen candidate specifications WC229-T-EARLY-01 through -14 are an acceptable reconciliation approach, subject to checking them against the actual early research text. Record source excerpts and coverage; once verified, designate the replacement specifications as controlling acceptance requirements through the applicable approval route. Remove historical numbering recovery as a blocker only after that verification and disposition. This brief does not certify that the fourteen candidates have already been verified.

## 6. Qualification

Retain T20's separation of E0 structural, E1 deterministic, E2 integration, E3 work product, E4 cross-model, E5 human review and E6 commercial evidence. Proposed depth: 69 competency evaluations, 60 integrated journeys across 20 businesses, six cross-model dossiers, two models minimum, three recommended repetitions. Apply R2-06 through R2-08. WC-228 A12, A3, B8, C7 and expertise review remain explicit gates for dependent qualification claims, not necessarily blockers to deterministic work. No synthetic or structural evidence establishes commercial effectiveness.

Minimal evaluation estimate INR 8,491.20; recommended INR 14,265.60. Both are assumed and exclude independent reviewers, later multimedia and pilot expenditure. Retain recommended design for planning, reconcile rates and reusable evidence, seek separate stage ceilings before any paid run. No spend approved here.

## 7. Office-specific assignments

### Chief Business Architect (Office 03)
Answer CBA-1 through CBA-6 in the committed decision package and R2-01–05, R2-08 as relevant. Return a concrete target package and entitlement schedule, business-value rationale across the dossier archetypes, phased customer promises, workload and cost exposure assumptions, margin revenue basis, remedy and suspension policy, billing profile changes and formal record proposals. Distinguish office decisions from Founder-reserved approvals. Do not invent live pricing data or change packages. Recommend one option where possible; identify exact evidence still needed.

### Enterprise Architect (Office 04)
Answer EA-1 through EA-9, confirming evidence-settled items rather than repeating research. Address PR/BP observation ownership, ledger extension, WBE margin enforcement and CE relationship, multimedia and executor addenda, skill admission and architectural conformance. Include R2-03/04 and F16. Identify exact existing contracts and minimal compatible changes; no parallel engine/store/scheduler. Verify whether a formal pillar set exists; do not invent one. Return actual architecture decisions within mandate and separately identify reserved approvals.

### Chief Solution Architect (Office 05)
Answer CSA-1 through CSA-8. Confirm identifier bindings and resolve behaviour-level gaps, map shared fields to actual schemas, supply concrete transition/retry/idempotency tables, metric and evidence contracts, experiment feasibility, cost reservation/settlement/uncertainty flow, security and retention dependencies, migration and rollback design. Include F16 and R2-04/06/07/08. Produce implementable solution decisions rather than restating requirements. Identify dependencies on EA/CBA and do not assume their answers. No productive code.

## 8. Response contract and integration

Each office reads its actual mandate, the pinned revision 2 package and relevant repository evidence. Return one response per existing decision ID and additional finding: decision/recommendation; evidence with pinned paths/sections; exact specification/contract change; acceptance discriminator; residual risk; whether it blocks preparation, implementation or qualification; any Founder-reserved choice. If evidence is insufficient, identify the missing fact and proposed resolution. Do not simulate another office or treat a recommendation as approval.

CBA and EA can proceed in parallel. CSA can complete independent work in parallel and finalise dependent designs after CBA/EA decisions. Founder receives a consolidated register with recommendations, not open-ended technical questions. PIE then integrates actual responses, updates F01–F40 and R2-01–08 dispositions, resolves contradictory old/new specification text, performs author review and reruns affected simulations, and returns a revised SHA with delta and residual blockers for independent final review.

Founder-reserved matters include WC numbering/roadmap deviation, read-back authority, package approvals, vendors, reviewers, paid-run ceilings, remedies, retention, pilot owner and separate execution authorisations. No approval is implied by this brief. No productive implementation, paid calls, package changes, deployment, publication, admission or activation is authorised.
