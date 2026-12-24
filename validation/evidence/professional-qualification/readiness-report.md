# WC-225 Configuration And Live Qualification Readiness Report

Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md sections 8, 10 and 12 (CS-QUAL-01, CS-14).
Constitutional basis: C-059 (Implementation Traceability).
Evidence class: repository inspection and Docker runs at the closure candidate. No live provider was called, no rupee was spent, nothing was applied, deployed, published or activated.

## 1. Where each gate stands

| Gate | State | Why |
|---|---|---|
| 1 Engineering closure | **Not yet closed** | EC-10 (WC-174) and EC-12 (distinctness) are closed by their tests. EC-03 and EC-04 are prepared, not applied (FD-A). EC-13 has its mechanism but no admitted skill declares a published L3 layer. EC-07 needs the hosted Postgres results. |
| 2 Controlled configuration and no-spend readiness | **Not entered** | Needs FD-A and FD-C. The readiness checker reports 4 PASS, 2 FAIL, 7 NOT_ATTESTED and refuses a live run. |
| 3 Deterministic qualification | **Delivered, pending hosted CI** | CS-QUAL-01 to 09 are implemented. The simulation shows 24 of 24 cases meeting expectation and no defect; S-06, S-08, S-10b, S-11, S-12, S-14d and S-15b are executable and correct. |
| 4 Live intelligence qualification | **Blocked** | Gates 1 and 2, the reviewers (FD-B) and the spend decisions (FD-C). |
| 5 Synthetic end-to-end experience | **Not started** | Needs a separate Founder deployment authority. |

## 2. What the readiness checker says today (`python -m professional_evaluation.readiness`)

| Check | Result | Reason |
|---|---|---|
| Layer text files equal the prepared SQL | PASS | Both layers |
| Catalogue and Demo seed SQL present | PASS | Prepared, not applied |
| The three employed settings declared and off | PASS | Terraform and the Demo settings only |
| Manifest and tuple at 1.4.0 | PASS | |
| A skill manifest declares its L3 layer | **FAIL** | No admitted skill names a published L3 layer; naming one is a content and publication decision, so none was guessed |
| Spend ledger opening balance confirmed | **FAIL** | PENDING_FOUNDER_CONFIRMATION |
| Second provider declared | NOT_ATTESTED | The Founder's choice (FD-C) |
| Six Demo-state checks (layers published with digests, catalogue row active, unfenced allocation, two providers resolvable, switches off, no secret in the status) | NOT_ATTESTED | They need an attested Demo status |

## 3. Reserved decisions, together

| Id | Decision | Recommended default | Gates |
|---|---|---|---|
| FD-A | One sequenced, reversible Demo update: (1) publish `professional_reasoner@1` and `professional_guard@1` after the content review; (2) register `professional_reasoning_turn` (one unit is one bounded reasoning turn) and price it in the Pricing Console; (3) seed synthetic-relationship allocations, with the Founder setting calls and tokens per unit, included units and price. The prepared files in `infrastructure/postgres/prepared` move into the init chain only on this approval. | Approve after review; the loop stays off | R025 to R030, R033, R051, R053, R056; Gate 2 step 3 |
| FD-A2 | No code path writes an allocation row. Either add a grant inside the billing service (Chief Enterprise Architect) or accept the Demo seed only | Accept the Demo seed for synthetic relationships; decide the grant before any real allocation | R051, R053 |
| FD-A3 | Name the L3 layer each admitted skill declares, and publish it, so a binding can be FULL | Declare it in the skill manifest, then publish with FD-A | R056 and final evidence |
| FD-B | Name independent Hindi and Marathi reviewers and domain practitioners, or keep every candidate label | Keep `CANDIDATE - NOT EXPERT VALIDATED` | Any validation claim; Gate 4 |
| FD-C | Confirm the opening spend balance (amount, date, statement), choose the second provider, supply its credential through the secret store only, authorise the stage 0 probe (at most INR 250), and later each live stage separately | Confirm the balance first | Every live call; Gate 4 |

## 4. Expenditure projection (unchanged by this change)

The projection is computed by `closure_simulation.projection()` and is at **assumed** prices; no price has been measured.

| Priced workload | Turn equivalents |
|---|---|
| Probe (20 turns, two providers) | 40 |
| Baseline A, two providers | 750 |
| Attribution control A-S, one provider | 375 |
| C-D and C-E interim, one provider | 900 |
| C-F final, governed chain, two providers | 2,250 |
| **Priced total** | **4,315** |

At 17 / 40 / 80 / 120 paise per turn this is INR 734 / 1,726 / 3,452 / 5,178 (14.7% / 34.5% / 69.0% / 103.6% of INR 5,000). The six-skill workload is still unpriced: 12 draft scenarios (2 per skill) are authored here against the 4 per skill the manifest describes, the manifest stays `NOT_AUTHORED_UNPRICED`, and the claim that INR 5,000 suffices stays **NOT SUPPORTED** until the probe measures prices and the full workload is authored and priced. The opening balance is unknown, and every prior rupee reduces the headroom one for one.

## 5. What this change does not claim

- No behavioural qualification. The scripted subject and the simulation prove that the qualification process catches what it is built to catch; they do not show reasoning, expertise or learning.
- No language or domain validation. Hindi and Marathi wording is AI-authored; domain text is `DRAFT - NOT DOMAIN REVIEWED`.
- No FULL binding, no FINAL evidence, and no PASS for R025 to R030, R051, R056, R057, R061 or the live rows until their complete criteria are evidenced.
- Checkpoint B is recorded from a clean worktree of `55881e0b` (109 scripted harness tests passed, INTERIM_SCRIPTED, no spend). Baseline A stays BLOCKED on FD-C.
