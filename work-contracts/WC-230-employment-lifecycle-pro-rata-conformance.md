# WC-230 - Employment lifecycle and pro-rata billing conformance (PROPOSED NUMBER; corrective contract coordinated with WC-229)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10) prepares this contract; the Founder accepts and merges |
| Status | **PREPARED FOR FOUNDER AUTHORISATION. IMPLEMENTATION NOT AUTHORISED.** Founder disposition WD-41: "Approve lifecycle corrective scope." Execution needs separate implementation authorisation |
| Number | **WC-230 is proposed, not approved.** WD-37 approved WC-229's number; the numbers of the two corrective contracts (WC-230, WC-231) await Founder confirmation. WC-168 to WC-173 stay reserved |
| Roadmap | Not listed in `ROADMAP.md`; follows the WC-229 deviation approved under WD-37; the Founder approves the corrective entries |
| Main baseline | `origin/main` `eef75e34d4dc2cea5f1fbbff3dc0cf18824b6bd6` (no later commits at preparation) |
| Basis | Constitutional Analyst determination `validation/evidence/wc229/wc229-ca-institutional-response.md` section 1 (D2 and the next-period part of D4 conflict with C-038, AD-014 and Art. IX); Founder dispositions WD-01, WD-02, WD-03 (`registers/founder-decision-record.csv`); draft instrument I-1 (**not issued; placeholders open**) |
| Coordination | One coordinated engineering programme with WC-229 and WC-231 (shared foundations, consolidated Docker programme), separate contractual accountability (execution methodology EM-1 to EM-10) |
| Technical evidence | `validation/evidence/wc229/wc229-technical-investigation-report.md` item 5 |
| Current status and decisions (2026-12-27) | **Supersedes the Status row above.** Preparation PR #768 is merged and the Founder's conditional implementation authorisation is effective. ADR-066 Addendum 1 (pooled capacity, top-up lots, which WC230-S05 uses) and Founder Action I-2 (FA-056) are recorded; counsel-dependent values are configuration with no invented value and their operations stay disabled until advice is obtained; unrelated technical implementation proceeds (WD-48). WC-230 and WC-231 numbers: the Founder merged the PR that carries them |
| Preparation pull request | Preparation-only pull request, CI and governance checks, Founder merge approval and a recorded merged-main baseline precede any implementation authorisation; merging issues no instrument. The number WC-230 is confirmed free on `origin/main` and awaits Founder confirmation. Dependency: S05 needs WC-229 P6.11; WC-230 does not depend on WC-229 P6.6 (WC-230 emits the termination event and WBE refuses reserves; P6.6 stops DMA production) |
| Counsel-dependent values | Never defaulted by invention: the dependent operations (listed in Authority And Scope) report BLOCKED while the customer rights fixed by C-038 and AD-014 proceed |

## Outcome

A customer can end an engagement, or any skill, at the instant they choose, and is billed strictly pro rata to the minute from that instant (AD-014), with no minimum period, penalty or forfeiture (C-038, Art. IX). The engine already computes remaining time to the second and refunds the unused fee for a documented service failure (`payment/prorata.py`, `LifecycleService._terminate`); this contract makes that the rule for every termination and corrects the surrounding flows (election, credits, skill removal, top-ups, suspension, credit notes, in-flight migration, customer-facing text).

## Authority And Scope

**In scope:** `src/billing-engine/payment/lifecycle.py`, `lifecycle_policy.py`, `prorata.py`, the lifecycle commands and API, `invoicing/hooks.py`, adjustments and the lifecycle migration, BP lifecycle surfaces that carry the customer's election (through the existing BP-to-WBE path), and the tests listed per story.
**Not in scope (reserved):** changing prices or packages; publishing legal text (counsel); real-customer migration or deployment (Founder); a change of tax treatment (tax adviser); WC-229's top-up product (P6.11; this contract supplies the lifecycle side and an interface).
**Placeholders preserved, not guessed:** refund period (days), payment-processor fee treatment, GST treatment of refunds, credit-claim period, lawfulness of the keep-to-period-end election, the 30-day pause limit against the refund policy's three months. No value is invented. Customer rights that C-038 and AD-014 already fix are never delayed: termination at the customer's instant, the pro-rata refund of the unused fee, no penalty or forfeiture, and export. Only the dependent operations are gated and report BLOCKED until counsel or the tax adviser answers: refund period and cooling-off beyond pro rata (S01 extra refunds), processor-fee treatment (S07 cost record amount), GST treatment of refunds (S07 tax reversal), credit-claim period (S03 expiry), the keep-to-period-end election (S02, offered only when counsel confirms it is lawful; otherwise termination stays immediate), and the pause limit (S06).

## Existing versus proposed (evidence)
| Behaviour | Existing (`eef75e34d`) | Proposed |
|---|---|---|
| Terminate without service-failure evidence | Scheduled to the paid-period end, `PENDING`, zero refund (`lifecycle.py:1161-1191`) | Terminate at the customer's instant; refund `refund_fee_paise` pro rata to the second; credit note |
| Terminate with service-failure evidence | Immediate with pro-rata refund | Unchanged; same code path, cause code retained |
| Minute-level pro-rata | Exists (whole seconds) (`prorata.py:21-105`) | Reused |
| Pause | Credit to next invoice; at most 30 days (`lifecycle.py:1024-1058`) | Unchanged; unredeemed credit refunded as money at termination |
| Downgrade | Next period (`lifecycle.py:1210-1238`) | Skill removal is pro rata at once; next-period downgrade only by the customer's choice |
| Failed renewal | Grace, then `SUSPENDED`, wallet credit expires (`lifecycle.py:907-920`) | Earned credit never lapses; no charge accrues while suspended; evidence preserved |
| Refund and credit notes | Adjustments queued; hooks issue credit notes (`invoicing/hooks.py:78-175`) | Add cause codes and the platform-borne processing cost record |

## Stories
| Story | Requirement | Owner; class | Acceptance | Dependencies |
|---|---|---|---|---|
| WC230-S01 Immediate termination and minute-level refund | WC230-R001 | WBE; R | Immediate termination is the default. Service ends at the customer's request instant, taken from the authoritative server clock in UTC; the instant is never earlier than the request nor later than the period end (a retroactive or future-beyond-period instant is refused). Precision is whole seconds (finer than the minute-level minimum); the refund is fee times remaining seconds over period seconds, rounded half up once per invoice; period start refunds the full fee and period end refunds nothing. No fee, minimum period or forfeiture; export 90 days; nothing deleted; WBE refuses any reserve after the instant | none |
| WC230-S02 Customer election | WC230-R002 | WBE with BP and Web; R | Keeping service to the period end with no refund is an explicit election only: never preselected, never defaulted, plain words, absent choice means immediate termination; revocable until period end with pro-rata refund from that instant | S01 |
| WC230-S03 Credits | WC230-R003 | WBE; R | Unredeemed fee credit is refunded as money at termination; no earned credit lapses on suspension (inspection first confirms which ledger accounts `expire` touches) | S01 |
| WC230-S04 Skill removal | WC230-R004 | WBE; R | Removing a skill stops its billing at that instant with a pro-rata credit; next-period change only by choice | S01 |
| WC230-S05 Top-up lifecycle | WC230-R005 | WBE; R | A top-up lot carries over while the hire lives and its unused part is refunded at termination in proportion to unused capacity; consumed capacity is not refunded; the refund reduces revenue once | S01; WC-229 P6.11 (top-up lots) |
| WC230-S06 Failed payment, grace, suspension | WC230-R006 | WBE, BP; R | During grace DMA stays reachable and continues approved items with no new cost-bearing production; suspension preserves evidence, allows termination, accrues no charge, credits a platform suspension beyond 24 hours | S03 |
| WC230-S07 Credit notes and cost records | WC230-R007 | WBE; R | One credit note per refund, linked to the original invoice, tax reversed in proportion (rate and treatment read from configuration); credit above the invoice refused; platform-borne processing cost recorded as `REFUND_PROCESSING_COST`; `TERMINATION_REFUND` shortfall cause recorded | S01 |
| WC230-S08 Migration | WC230-R008 | WBE; R | A termination pending under the old rule receives a notice; the default remedy is pro rata from the original request instant unless the customer confirms continuing to period end (the exact remedy is counsel-dependent and reports BLOCKED, never an invented value, where counsel's answer is needed); no completed period or issued tax document is altered; none left in the old state silently | S02 |
| WC230-S09 Customer-facing text | WC230-R009 | Founder, counsel; F | The Refund Policy and pause window match the Resolution; closure evidence is governance evidence (the recorded counsel advice and the Founder's approval), not a test | counsel (WD-43) |
| WC230-S10 Regression, rollback, observability | WC230-R010 | WBE, BP; R | The existing lifecycle, invoicing and pro-rata suites pass with the corrected behaviour; rollback is fenced: termination, refund and credit operations are queued with the request instant preserved and are never processed under the old rule, and the old rule can never be re-enabled; no billing event or refund is deleted; in-flight items are reconciled; any old-rule operation is a conformance incident | S01 to S08 |
Acceptance specifications: `registers/csa-acceptance-traceability.csv` (tests `WC230-T01` to `WC230-T27`, with T14 and T20 removed to governance completion evidence), binding and adequacy `registers/story-acceptance-binding.csv`.

## Implementation notes (for the strategic plan; confirmed by inspection at EM-1)
1. Reuse `refund_fee_paise(package.body, fee_paid, None, period_start, period_end, at)` for ordinary termination (as in the service-failure branch); remove the `service_ends_at(period.period_end)` default for the no-evidence branch.
2. The election is an explicit command field for continuing to the period end only; the absence of a choice means immediate termination and is accepted, never rejected and never defaulted to continuation.
3. Credit-note issuing stays in the existing hooks; the processing-cost record is a margin-ledger event, not an invoice line.
4. S05 ships the lot interface and tests with a fixture top-up lot; closure needs the WC-229 top-up purchase records.
5. No new service, store or scheduler.

## Migration and rollback
Additive: new columns or tables only for election state and cause codes; flag `wc230_lifecycle_conformance` default off until authorised. Rollback is a fenced code rollback for defects only: operations are queued with the request instant preserved, never processed under the old rule, and never delete a billing event, refund or credit note; terminations processed under the corrected rule stay valid.

## Gates and safeguards
No implementation, real-customer data change, deployment or publication without separate written authorisation. The Resolution (I-1) is not effective until the Founder issues it. Counsel-dependent values are configuration with no invented default: the dependent operations listed in Authority And Scope report BLOCKED, while the customer rights fixed by C-038 and AD-014 proceed. Docker only; no live payment.

## Expenditure
No external expenditure. Docker execution inside the consolidated programme (EM-5); no paid call.

## Coordinated programme
Shared foundations with WC-229 (SF-4 lifecycle state tables, SF-6 fixtures and harness) and WC-231 (none). Regression runs once for all three contracts at tier T3.

## Canonical Requirement Index
| ID | Requirement |
|---|---|
| WC230-R001 | WC230-S01 immediate termination, minute-level refund, no penalty or forfeiture |
| WC230-R002 | WC230-S02 customer election to keep service to period end |
| WC230-R003 | WC230-S03 unredeemed credit refunded; no lapse on suspension |
| WC230-R004 | WC230-S04 skill removal pro rata |
| WC230-R005 | WC230-S05 top-up carry-over and termination refund |
| WC230-R006 | WC230-S06 failed payment, grace and suspension rules |
| WC230-R007 | WC230-S07 credit notes, tax reversal, refund cost records |
| WC230-R008 | WC230-S08 migration of pending terminations without silent change |
| WC230-R009 | WC230-S09 customer-facing text matches the Resolution |
| WC230-R010 | WC230-S10 regression, rollback and observability |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC230-R001 | |
| 2 | The agent decides | exempt | The customer decides to terminate; billing is deterministic law (C-038) |
| 3 | Observe before asking | WC230-R008 | |
| 4 | Speak the owner's language | WC230-R002 | |
| 5 | Simulate | WC230-R010 | |
| 6 | Act inside the Decision Space | WC230-R001 | |
| 7 | Improve | exempt | A lifecycle correction has no learning loop |
| 8 | Two windows, one channel | exempt | Refund and election notices use the existing owner channel |
| 9 | The WAOOAW factor | WC230-R002 | |
| 10 | The constitutional shell holds | WC230-R003 | |

## Definition Of Done
Every story closed in the register with Docker test evidence at the recorded commit (consolidated programme); counsel advice recorded for S09; nothing implemented, merged or deployed without authorisation; WC-229 P6.6 consumes this contract's behaviour.

## Stop Conditions
Stop and report if a story needs a new service or store; the existing second-level pro-rata cannot reproduce a stated refund; a counsel answer contradicts a recorded Founder disposition; or a change would alter a completed period or issued tax document.

## Author Review
`validation/evidence/wc229/wc229-final-author-review.md`.
