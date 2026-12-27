# WC-229 author review

## Revision 2 (2026-12-27): response to the independent review F01 to F40

Reviewer: Platform IT Expert, as author; still **not independent**. Scope: the whole revised package (contract 46 stories and 53 requirements, specification Part I and Part II T1 to T21, registers, finding disposition, decision packages, generators and simulation). Evidence for the repository facts used came from my own reads and from three read-only evidence searches (commercial and lifecycle, channels and media, intelligence and governance); where a search reported a file as missing that I had already read (`measurement.py`, `content-social-manifest.v1.json`, `print_plan.py`), I treated the search report as wrong and kept my reading. Every "not found" in the specification means *not found in the files searched*, not proof of absence.

| ID | Sev | Finding | Evidence | Correction | Residual |
|---|---|---|---|---|---|
| R2-01 | High | Revision 1 froze skill identities and described a competency upgrade, not the target professional (F01, F02) | contract R034 as committed; ADR-071 section A.1 | Part II T1, T2, T6; R034 rewritten; R053; target, increment and authorisation separated | Founder accepts the target |
| R2-02 | High | Revision 1 said publication needed qualification only; source shows no carousel, non-JPEG or caption-length refusal (F12) | `MetaPublishPorts.cs`, `PublicationService.cs`, media-output rule set | T10, P3.4, R045, D-13 | none |
| R2-03 | High | Revision 1 treated the ledger as needing the lesson fields only; in fact prediction idempotency, matching, replay, supersession and correction are implemented and tested, so part of F16 is disagreed with | `ImprovementLedgerService.cs`, `WC213LedgerTests.cs` | T13 splits closed-by-evidence from open gaps; D-14 | Lesson fields, contradicted filter, applied-lesson link, concurrency tests |
| R2-04 | High | Entitlement-versus-margin and enforcement rollback were unspecified or unsafe (F22, F25) | revision 1 section 8 allowed report-only | T16.3, T16.4; section 8 corrected; ladder simulated, including the 20-images case | Remedy choice is a decision (CBA-4, FD-11) |
| R2-05 | High | Cost model was not entitlement-derived (F21) | 123-call assumption | T16.1, T16.2: schedule, workload model, break-even factors (1.82, 2.04, 2.20) | Unit costs are assumptions until the read-back |
| R2-06 | Medium | Intelligence sufficiency was assumed (F03) | WC-228 closure status | T3 gap analysis; T20.5 release gates; no qualification claim on an open predecessor | A12 closure is a WC-228 matter |
| R2-07 | Medium | Acceptance cases were locators (F36) | reconciliation CSV | `acceptance-test-specifications.csv`: class, given, verbatim expected assertion, evidence, pass rule for all 177 plus 14 early candidates and 4 replacements; only 7 live, 14 work-product | **Family-level given only; per-case fixture data is not authored.** AC001 to AC013 remain unbound |
| R2-08 | Medium | Bindings were deferred (F27) | revision 1 P0.1 | Skill binding register generated from source: 41 skills, manifest proposal kind and payload type with schema digest, module, layer, expertise, declaration, tests | Identifier-level only; 7 skills have no prompt layer found; field-level schema mapping not done |
| R2-09 | Medium | Evaluation estimate was incomplete (F40) | INR 6,255.60 | T20.7: minimal INR 8,491.20, recommended INR 14,265.60, with depth, repetitions and exclusions | Assumed rates; reviewer fees unknown |
| R2-10 | Medium | The simulation passed while readiness was NOT MET (reviewer's point) | revision 1 report | Simulation now checks completeness (73 checks), finding register integrity, capability payload names against the 145 schemas, ladder behaviour; it still measures structure, not readiness | Readiness stays NOT MET until institutional answers arrive |
| R2-11 | Low | A first draft of the capability inventory could have named payload types that do not exist | simulation check against the schema directory | check added; all names verified | none |
| R2-12 | Low | Engineering map on main remains stale for three slices; not regenerated | `run_engineering_map.sh --check` | reported only | independent of this change |
| R2-13 | Info | No EA, CSA or Chief Business Architect response exists; none is simulated | decision packages | Packages isolate EA-1, 3, 4, 5, 8, 9, CSA-2 to 8, CBA-1 to 6 and Founder items | **Implementation readiness NOT MET** |

Finding disposition (see `wc229-finding-disposition-register.md`): 40 findings; 31 agreed, 9 agreed in part, none disputed outright; closure: 13 SPEC_CLOSED, 24 SPEC_CLOSED_WITH_DEPENDENCY, 3 OPEN_DEPENDENCY (F19, F28, F29). No finding is closed by assignment to future work alone; each names corrected text now. None is EVIDENCE_CLOSED in full, because the review's challenges were about specification completeness and existing capabilities answer them only in part.

Not verified in revision 2: behaviour of any existing test against the research cases; field-level mapping of the shared contract to schemas; actual packages, rates and tax configuration; independent domain validity; every runtime behaviour listed in the simulation report section 6. No paid call, live write or publication occurred.

## Revision 1 review (retained)
Reviewer: Platform IT Expert (Office 10), as author. This is an author review, **not an independent review**. The research author (ChatGPT) reviews alignment with revision 69; the Enterprise Architect and Chief Solution Architect are asked separately (`wc229-ea-csa-review-requests.md`). Nothing below claims PASS for unverified work.

Reviewed: the contract `work-contracts/WC-229-dma-professional-competency-upgrade.md` (digest `346e126d...a0ff`), its ledger, the specification, the registers, the generator and simulation scripts. Against: the v69 bundle, `origin/main` `eef75e34d`, Constitution claims C-059, C-088 to C-091, ADR-043 to ADR-074, WC-228 and its closure status, the DMA contracts, the billing package engine, the demo pricing baseline.

## 1. Findings

Severity: High = blocks implementation or could mislead the Founder; Medium = would cause rework or a false claim; Low = accuracy or hygiene.

| ID | Sev | Finding | Evidence | Correction | Residual risk |
|---|---|---|---|---|---|
| F-01 | High | Starter, Runner and Winner entitlements and costs cannot be validated from the repository: one DRAFT illustrative Starter (INR 2,000, below the Founder's range, prices unavailable `AD_BOOST`); no Runner or Winner; production values live in the Pricing Console | demo pricing baseline SQL; simulation `repositoryPackageFacts` | Made a gate (P0.2, R002, FD-4, FD-5); no entitlement or price is asserted anywhere | Every cost conclusion is an assumption until the read-back |
| F-02 | High | The 60 percent margin decision is not recorded; C-089 requires a Founder Action in the Procurement Ledger | `knowledge/claims/C-089.md`; no repository record | FD-3; the cap is computed, not enforced, until recorded | Policy could differ from the research statement |
| F-03 | High | Bundle text promises reels, avatar and voice; AIR media has only an image vendor | `src/ai-runtime/media/vendors` | Video deferred (P2.4, R013, FD-6); EA-5 | Entitlement and capability disagree until the Founder decides |
| F-04 | Medium | Simulation pass 1 found story P5.5 with no competency in the registers | simulation report section 2 | Bound to S06, S08, S11, S17, S22 per G1 | None |
| F-05 | Medium | Costed stories lacked a dependency on the cost control story | simulation report section 2 | Dependencies added; checked | None |
| F-06 | Medium | Draft claimed approval, executors and receipts "exist"; only the declaration and the sandbox guard were read | source read | Reworded to declared, behaviours to be qualified | Behaviour against the research cases is untested |
| F-07 | Medium | Research marks three of AC059 to AC062 superseded; its own review names all four | `DMA-v69-acceptance-reconciliation.csv`, F69-04 | All four replaced by WC229-T-GST-01 to 04; difference recorded (D-10) | Research author to confirm |
| F-08 | Medium | Research cap names no payment fee or infrastructure share | G3 commercial rules; illustrative Starter infrastructure share INR 150 | Cap governs all attributable cost (D-12, R028) | Payment-fee basis unknown |
| F-09 | Medium | Daily collection does not exist; cadence supports weekly and monthly only; quarterly is a separate skill | `skill_performance_report.py:74`; `skill_quarterly_review.py` | P4.1 and P4.4; EA-1 | Ownership question open |
| F-10 | Medium | Employed behaviour exposes one capability of 41 skills, default off | `employed-capabilities.v1.json`; manifest 1.4.0 | R001: extend the existing declaration, add no mechanism | Activation is a Founder step |
| F-11 | Medium | 164 recovered acceptance excerpts are one-line locators, not executable tests; 13 are unbound | reconciliation CSV | Case register maps by family to story and test layer; unbound stay open, not guessed | Per-case test design remains implementation work |
| F-12 | Medium | Disposition `REUSE_VERIFY` was assigned by family without binding each existing test | no per-test read | Candidate tests named only as leads; CSA-1 must bind them | Some reuse claims may fail on binding |
| F-13 | Low | Research decision function lacks corrected-evidence and missing-data gates | `DMA-v69-simulation.py` | Reference gate extended and tested (REMEASURE, PARTIAL_AND_ASK) | Reference oracle, not product code |
| F-14 | Low | Estimate figures were typed by hand and one was wrong (926 vs 941.80) | simulation text check | Corrected; check asserts equality | None |
| F-15 | Low | GST rate was hard-coded in the draft | `package_models.py` `gst_rate_percent` | Contract ties the rate to the package body and invoicing | The simulation still uses 18 as the only value in source |
| F-16 | Low | `wc228-closure-status.md` still says the pull request is not yet opened (PR #766 merged) | file | Recorded as D-01; correction proposed in the first implementation increment, not edited here | Stale text on main |
| F-17 | Low | The engineering map on `main` is already stale for three slices (business-platform, professional-runtime, safe-fetch-worker) unrelated to this change | `scripts/run_engineering_map.sh --check` | Not regenerated here: the diff would be unrelated to this preparation; reported | A pipeline test may fail on main independently |
| F-18 | Low | 20-business depth: only the decision gate and cell routing were simulated; no per-business content generated | simulation report section 3 | Stated plainly | Per-business professional quality is untested |
| F-19 | Info | The author ran one host `python3` command by mistake; the repository guard blocked it and nothing executed. All Python ran in the Docker runner | tool log | Disclosed | None |

## 2. Checks of the requested outcomes

| Mandate item | Disposition |
|---|---|
| Verify checksums, references, missing inputs | 56 files match `SHA256SUMS.txt`; the v63 plan is present; unrecovered inputs: original 20-business roster, 13 case wordings |
| Latest main at an exact commit; WC-228 merge, publication, activation, open items separately | Pinned to `eef75e34d`; #766 merged, #765 closed; publication, activation, A12/A3/C7/B8 and the expertise review open (R037) |
| Reconcile G3 with delivered code | Done at module level (specification section 2); no common-engine research repeated; gaps D-05, D-06 |
| Disposition 20 dossiers, 23 competencies, 460 and 820 cells, 177 cases | Registers; nothing marked qualified |
| Do not create parallel engines | R034; stories reuse existing owners |
| Scope covers understanding to learning, missing data, consent, provenance, channels, autonomy, portability, security | Stories P1 to P6; specification section 6 |
| Validate packages and costing; fee inside marketing budget; 60 percent on GST-exclusive; no assumed ads | Cap verified with delivered functions; package validation blocked (F-01); fee-inside-budget in R007 |
| Research-to-story-to-test matrix | Registers: competency to stories; cells to stories; cases to stories and test layers |
| Author review, repair, repeat | This file; repairs F-04, F-05, F-06, F-13 to F-15; affected checks rerun |
| Simulation incl. induction to adaptation, capacity, missing data, corrections, unavailable channels, budget exhaustion, cross-model design, failure recovery | Simulation report sections 3 and 5 |
| No paid calls or live writes | None made |

## 3. Unresolved Founder decisions and architectural dependencies

Founder: FD-1 to FD-10 in the contract. Architects: EA-1 to EA-7 and CSA-1 to CSA-8 in the review requests. None is answered here.

## 4. Re-review of changed sections

After repairs F-04 to F-06 and F-13 to F-15 the contract digest changed once; the ledger digest was recomputed, `scripts/validate_requirement_ledger.py` passed (38 requirements), the registers regenerate identically (`--check`), the simulation passes (`--check`) and the generated Python passes `ruff` and strict `mypy` apart from a missing YAML stub note.

## 5. Not verified

Independent domain validity of any competency; actual DMA outputs against the research specimens; the original roster; live package, tax and cost data; every runtime behaviour listed in the simulation report section 6; the pull-request preparation path (`scripts/prepare_pr_body.sh`), which is not run because no pull request is requested.
