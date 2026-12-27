# WC-229 — CSA response author review

Reviewed: [response](wc229-csa-institutional-response.md), [solution design](wc229-csa-solution-design.md), [state and failure specifications](wc229-csa-state-and-failure-specifications.md), `registers/csa-*.csv`, `scripts/professional_evaluation/wc229_csa_register.py`.

## Checks run (Docker `waooaw-platform-test-runner-python:local`)
| Check | Result |
|---|---|
| `python -m professional_evaluation.wc229_csa_register --research /tmp/pit69b --write` then `--check` | registers written; current |
| `ruff check` and `ruff format` on the generator | clean after one fix of an unused import and loop variable |
| Early cases against research v69 lines 3139–3144 and 3285–3292 | 14 of 14 VERBATIM_MATCH |
| Traceability: 237 rows | 206 BOUND, 14 candidate pending author mapping, 13 OPEN_UNBOUND (AC001–AC013 retained), 4 REPLACED_BY_WC229-T-GST; none lacks a requirement where a fixture is bound |
| Skill binding: 41 skills | all have an L4 layer file; 35 lack an expertise entry; 3 default to the beauty-artist L3 pack |

## Requirement coverage
CSA-1..8, WBE-1..7, PR-1..3, BP-1, INV-01..22 (INV-13 amended; INV-23..26 proposed), R2-06, R2-07 and each refinement in the direction are answered in the response sections 2–6 with test ids.

## Defects found and corrected during review
1. The first draft of the early-case list paraphrased the research; replaced with verbatim text and line numbers.
2. Earlier "7 skills have no prompt layer" claim was a heuristic artefact; corrected in CSA-1.
3. Section cross-references in the response and design were wrong (G6, campaign projection); fixed.
4. The generator's unused import and unused loop variable removed.

## Limitations and honest statements
- The proposed design has not been executed; the P6.8 spike is the first executable proof. Fixture and test paths are **locations to author**, not existing files.
- `src/` facts are PIE evidence from read-only inspection, not CSA reads; the production allocation grant path and owner balance endpoint were not found.
- The contract and ledger were **not** edited, so the contract digest is unchanged; the amendments in design §13 are for PIE integration.
- No other institution's answer is simulated; Founder, counsel and PIE responses are open.
- No intelligence qualification is claimed; WC-228 A12, A3, B8, C7 and expertise review remain open.
- One earlier-session edit used `sed -i` on the generator contrary to the file-edit rule; the result was reviewed and re-linted.
