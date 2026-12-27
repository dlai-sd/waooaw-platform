# WC-229 independent implementation-readiness review: handover index

One index of the controlling artifacts and the evidence the independent reviewer needs. The reviewer need not read the historical institutional responses to reconstruct the specification: those are history (superseded content carries a banner). Branch `ib/229/dma-professional-competency-preparation`.

## 1. Read these, in this order
| # | Artifact | Purpose |
|---|---|---|
| 1 | `work-contracts/WC-229-dma-professional-competency-upgrade.md` and `WC-229-requirements.yaml` | Controlling contract: 47 stories, 55 requirements, digest-bound |
| 1a | `registers/independent-review-r3-disposition.csv`, `wc229-cross-contract-dependency-graph.md`, `wc229-financial-state-specification.md`, `wc229-acceptance-coverage-report.md`, `wc229-reproducibility-procedure.md` | Independent review IR3 closure (52 findings) |
| 2 | `architecture/reference/components/dma-professional-competency-wc229-specification.md` **Part III** (Parts I and II are history where Part III differs; banners mark each superseded section) | Complete target and final integrated rules (PI-01 to PI-12, CM-01 to CM-30) |
| 3 | `work-contracts/WC-230-*.md` and `WC-231-*.md` with their ledgers | Corrective contracts |
| 4 | `validation/evidence/wc229/wc229-founder-decision-integration-report.md` and `registers/founder-decision-record.csv` | The Founder's 44 dispositions and what stays open |
| 5 | `validation/evidence/wc229/wc229-final-integration-plan.md` | Execution methodology EM-1 to EM-10, workstreams, dependencies, Docker programme |
| 6 | `validation/evidence/wc229/wc229-preparation-closure-report.md` | Counts, blockers, checks, limits |

## 2. Evidence
| Question | Evidence |
|---|---|
| What exists today? | `wc229-technical-investigation-report.md`, `wc229-commercial-readback-report.md` (source `eef75e34d`) |
| Are all commercial numbers honest? | `registers/commercial-assumptions-register.csv`, `registers/cba-commercial-model.json` (`readBack` block) |
| Is every story testable? | `registers/story-acceptance-binding.csv`, `registers/csa-acceptance-traceability.csv`, `registers/csa-fixtures.csv`, `registers/csa-early-case-verification.csv` |
| Is every story accountable? | `registers/implementation-workstream-map.csv` (55 rows) |
| Are the six cores bound without parallel mechanisms? | `registers/six-core-integration-register.csv`; `registers/pillar-conformance-register.csv` |
| Is the professional complete? | `registers/competency-register.csv`, `registers/skill-disposition-register.csv`, `registers/cba-expertise-authoring-register.csv`, `registers/csa-skill-binding-register.csv` |
| Are findings and decisions closed? | `registers/finding-disposition.csv` (F01 to F40), `registers/cba-r-disposition*.csv`, `registers/ea-disposition.csv`, `registers/ca-conformance-register.csv`, `registers/founder-decision-crosswalk.csv` (195 mappings) |
| What gates remain? | `registers/dependency-and-gate-register.csv` |
| What are the instruments and ADR texts? | `wc229-proposed-founder-instruments-consolidated.md`, `wc229-adr-amendment-texts-for-review.md` (drafts; none issued or accepted) |
| What did the author check? | `wc229-final-author-review.md`; `wc229-contract-simulation.md` and `.json` |

## 3. Questions for the reviewer
1. Can the PIE plan and build the whole target without inventing professional, commercial, architectural or qualification behaviour?
2. Is every story, requirement and Founder disposition accounted for, with evidence and failure cases?
3. Are the institutional boundaries respected (no ratified law amended, no ADR accepted, no instrument effective, no price registered)?
4. Are the open placeholders honest and correctly gated?

## 4. Regeneration (Docker runner)
`PYTHONPATH=scripts python -m professional_evaluation.<module> --check` for `wc229_traceability` (with `--research`), `wc229_csa_register` (with `--research`), `wc229_cba_model` (with `--research`), `wc229_founder_package`, `wc229_workstream_map`; `python scripts/professional_evaluation/wc229_contract_simulation.py --check`; `scripts/validate_requirement_ledger.py` for each ledger. The research bundle path is `/tmp/pit69b` (extracted from `tests/DMA-PIT-Handover-v69.zip`, which is not committed).
