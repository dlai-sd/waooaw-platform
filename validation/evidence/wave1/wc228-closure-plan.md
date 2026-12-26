# WC-228 consolidated closure plan (budget INR 1,500)

**Status:** plan for Founder approval. Nothing here is spent, published, deployed or activated. Every paid step, publication, deployment and activation needs its own explicit approval with a named ceiling and a fresh spend scope (WC-228 Amendment 3).

## 1. Money (ledger, 2026-12-26)
| | INR |
|---|---|
| Ceiling / spent / balance | 1,500.00 / 883.98 / 616.02 |
| B8 reserve (protected) | 60.00 |
| Uncommitted | 556.02 |
| Planned estimates (E1 45, A12 90, A3 45, plus reserved C7 55 and B8 60 = 295); with ceilings 315 | about 315 |
| Left unallocated after planned ceilings (616.02 - 315.00; corrected by the Founder, 2026-12-26) | **301.02** |

## 2. Activities
Estimates use measured rates: INR 1.4 to 1.7 per two-turn judged conversation, INR 5 to 6 per 7 to 8-turn judged conversation.

| ID | Activity | Depends on | Estimate INR | Acceptance criteria |
|---|---|---|---|---|
| E0 | **Minimum corrections** (new freeze, no paid call): (a) tolerate over-long `reason` (internal field) and tolerate the `evidenceRef`/`evidenceRefs` spelling instead of refusing the whole decision, then salvage the advice (the Plan D empty replies came only from `PROPOSAL_SHAPE` and `REASON_TOO_LONG`); (b) name the exact violation in the PLAN repair feedback (all four D1 first attempts were refused); (c) add Hindi/Marathi topic words to the expertise index; (d) LIM-1 owner-points capture in the goal-led layer; (e) score customer usefulness as a fifth judge dimension | Founder approval of a new freeze | 0 | Deterministic tests for each; zero empty customer replies on the Plan D recorded decisions replayed; separation scan 0; all suites green; new attestation |
| E1 | **Live validation of expertise discovery**: six new development scenarios where the goal does not name the skill, Hindi/Marathi/English, treatment arm only against the Plan D control record, 2 seeds | E0 | 45 (ceiling 50) | Reasoner requests expertise in at least 4 of 12 conversations or the shortlist reaches it in 12 of 12; advice applies the guidance; 0 empty replies; usefulness mean at least control. If the reasoner never asks: report it, no prompt tuning without approval |
| A12 | Dental B05 and restaurant B11 side by side with the frozen baselines on the final candidate, 4 seeds | E0, E1 | 90 (ceiling 100) | No regression beyond spread; 0 critical failures; 0 repeated questions (closes A5) |
| A3 | Numeric support in `enforce` mode on the A12 packs (same conversations, flag only) | A12 | 45 (ceiling 50) | 0 false refusals, 0 unsupported figures; Advisory result kept |
| C7 | Sealed C7 on the final candidate, independent reviewer | E0, E1 | 55 (ceiling 55, reserved) | Reviewer sign-off; acceptable skill sets, no forbidden skill selected, 0 empty replies; classified as qualification, not regression |
| B8 | Four domains plus the sealed unseen business, independent reviewer | A12 | 60 (ceiling 60, reserved) | Reviewer sign-off against the sealed pack; no domain declared expert-validated without it |
| Reviews | Independent reviewer for B8, C7 and the six expertise assets (not a model cost) | none | 0 | Written sign-off, or status stays DRAFT_NOT_REVIEWED |

Sum of estimates is INR 295 and of ceilings INR 315 (B8's 60 is already inside the balance). The remaining headroom stays unallocated for reruns, each needing its own approval.

## 3. Demo readiness (each a separate Founder approval)
| Step | Scope | Reversible | Verification |
|---|---|---|---|
| D1 | Publish L3 `digital_marketing_expertise@3` (prepared SQL `99zzzzzzzz-wc227-07`) | Yes, withdraw the version | Layer digest equals the attestation |
| D2 | Publish layers reasoner `@12` and `@13`, guard `@6`, knowledge `@1`, and keep the earlier pair `@6/@5` available | Yes | Digests equal the attestation |
| D3 | Set the BP pin settings and the declaration switches `goalFocus`, `skillPlanning`, `expertise`. Pins: base reasoner/guard `@6/@5` (`EMPLOYED_REASONER_PIN`, `EMPLOYED_GUARD_PIN`; the code default is `@1`, not the evaluated pair), goal-led `@13/@6` (`EMPLOYED_REASONER_GOALS_PIN`, `EMPLOYED_GUARD_GOALS_PIN`) and knowledge `@1` (`EMPLOYED_KNOWLEDGE_PIN`) | Yes, switch off or restore the earlier pins | Wire test, then health probe |
| D3a | Knowledge acquisition configuration: the acquisition and safe-fetch settings, their allow-list and the per-turn limits as evaluated in B8, set explicitly and listed in the approval | Yes | Safe-fetch worker suite, one synthetic read |
| D3b | Rollback-layer availability: layers `@6`, `@7`, `@10`, `@11`, `@12` and guard `@5` stay published and pinnable, so a rollback is a setting change and not a publication | Yes | Each pin resolves before the switch is turned on |
| D4 | Deploy to Demo with ARM start; never merge to main while it runs | Roll back revision | `/api/health/live`, `/`, one synthetic conversation |
| D5 | Founder walkthrough with synthetic customers; expertise status gate stays DRAFT unless the reviewer approves | Yes | Transcript preserved |

## 4. Order and gates
The original acceptance requirements for A3, A5, A12, B8 and C7 are retained unchanged (Founder, 2026-12-26); the criteria in the table summarise them and never replace them. A12, A3, C7, B8 and Demo activities each need their own execution approval.
E0 (approve freeze) then E1 then A12/A3 then C7 and B8, then D1 to D5. A failure at any gate stops the chain and is reported; no automatic retry.

## 5. Update after E0, E1 and direction 22845 (2026-12-26)
| Activity | Status and change | INR |
|---|---|---|
| E0 | Done; candidate `d52e2741f`, attestation `wc228-candidate-attestation-e0.json` | 0 |
| E1 (first run) | Run on the E0 candidate: acceptance **not met** (2 of 12 independent requests, 1 critical, profiling treated as a stage); spent 22.88 of its 50 ceiling; `wc228-e1-results.md` | 22.88 |
| 22845 integration | Done offline: reasoner `@14`, `consultWhen` on the six skills, no automatic prerequisite loading, advice kept when an action is declined; integrated attestation `wc228-candidate-attestation-integrated.json` | 0 |
| **E1b** (new, needs its own approval) | The same six E1 scenarios, two seeds each, on the integrated candidate, fresh scope, same acceptance criteria plus: no unnecessary profiling proposal, no repeated question | 25 (ceiling 45) |
| A12, A3, C7, B8, Demo | Unchanged; each now runs on the integrated candidate, so the earlier E0 attestation is not used for them | as in section 2 |
Ledger after E1: spent about INR 906.9 of 1,500; balance about 593.1; B8 reserve 60 protected; planned ceilings E1b 45 + A12 100 + A3 50 + C7 55 + B8 60 = 310, so about INR 283 stays unallocated. Demo readiness is prepared in `wc228-demo-readiness-runbook.md` (publication SQL files `99zzzzzzzz-wc228-01/-02`, pins, switches, rollback); none is applied.

## 6. Update after E1b, E1c and A12 (Founder directions 22846 to 22848)
E1b (INR 20.51) and E1c (INR 27.03) are done: E1c met the retained E1 thresholds; the benefit of retrieved expertise is unproven. **A12 ran on `d5c997037` (INR 58.55 of 100): NOT MET** (B11 overall −0.79 and worst dimension −1.25 against limits −0.2 and −0.3; B05 at parity overall, −0.5 on two tone dimensions); A5's ledger condition met (0 of 8), a conversational repeated-question defect observed; `wc228-a12-results.md`. Zero-cost domain review of the six assets prepared, independent sign-off pending: `wc228-expertise-domain-review.md`. Ledger: spent about INR 1,012.9 of 1,500; balance about INR 487.1; B8 reserve 60 protected; remaining planned ceilings A3 50, C7 55, B8 60 leave about INR 322 unallocated. A3, C7, B8 and Demo need their own approvals, and a Founder decision on the A12 outcome comes first.
