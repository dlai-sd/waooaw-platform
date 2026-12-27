# WC-229 CBA response revision 2: author review

Reviewer: the Chief Business Architect office, as author. Not independent. Reviewed: `wc229-cba-institutional-response.md`, `registers/cba-commercial-model.json`, `registers/cba-r-disposition.csv`, `scripts/professional_evaluation/wc229_cba_model.py`, against `tests/WC-229-CBA-independent-review-CBA-R01-R08.md` and the preserved Founder decisions.

## Defects found and corrected before commit

| # | Severity | Defect | Correction |
|---|---|---|---|
| 1 | High | The first draft of the launch rule used the pool minus the on-demand reserve, which sent appointment services to Runner and produced break-even figures of 13 and 29 for B01 and B13 at INR 10,000 | Rule changed to the full Starter pool; table regenerated from the model; the response is verified against the model by `--check-doc` |
| 2 | High | The stress comparison of "no enforcement" used rates 1.5 times while the enforced case used 1.25, so the two were not comparable | Added the 1.5 times enforced scenario (10.66 percent) beside the unenforced one; wording corrected |
| 3 | Medium | Narrative and model disagreed on the restaurant and WAOOAW packages (the reviewer's point) | One rule, one generated table; restaurant Starter, WAOOAW Runner |
| 4 | Medium | The earlier model sized Starter at 83 units using padded duty ceilings and no continuity reserve | Duties re-costed activity by activity with ceilings; continuity reserve added; pools now 81, 270, 678 PWU |
| 5 | Low | `ruff` flagged closure-over-loop variables and an unused variable in the stress function | Fixed; `ruff` and strict `mypy` pass on the model |
| 6 | Low | The research folder `/tmp/pit69` had been recreated root-owned and empty, so the model could not read the research fixtures | Re-extracted to a writable directory; only the path used for the run changed |

## Checks that pass

Model `--write` then `--check`: current. `--check-doc`: the response agrees with the model (pools, top-up figures, every launch row). `competencyMap`: all 23 competencies covered, 38 pooled activities, 10 standing duties, 6 execution states. Disposition register: eight rows parse and name CBA-R01 to CBA-R08. Quoted figures were recomputed from the model output (duty breakdowns, reserve sizes, credit values, absorbable credits, allocation shares, manufacturer plan shares, top-up lines, survival sizes, stress table).

## Findings against the Founder direction

| Direction item | Disposition |
|---|---|
| Retain the Professional Employment Offer | Retained; PWU replaces creative units; duties, reachability, 60 percent floor, authority and entitlement protection preserved |
| 23-competency work-capacity model | Done (section 5, model) |
| Intelligent allocation policy | Done (section 6) with acceptance conditions; production allocation quality remains to be qualified |
| Full workload costing | Done per duty and per activity; 18 archetype-by-tier plans costed (worst-case margins 68.5 to 69.9 percent, expected 82.6 to 84.7 percent at the 45 percent use assumption) |
| Recalculated top-up | INR 750 withdrawn; INR 784 minimum; INR 865 recommended; provisional |
| Commercial fit assessment | Multi-factor assessment and generated launch table |
| Entitlement remedies | Work-state table with credit calibration and absorption limits |
| Combined stress | Nine scenarios; no universal worst case claimed |
| EA and CSA findings | Commercial requirements and acceptance conditions only (WBE-1 to WBE-7, PR-1 to PR-3, BP-1); no institutional answer simulated |

## Residual deficiencies and risks (not corrected)

1. Every unit cost, the 2 percent payment fee, the INR 150 infrastructure share, the 45 percent expected-use factor and the 10 percent top-up contingency are assumptions; the read-back may move pools and prices materially.
2. Archetype priority vectors and monthly demand per archetype are CBA assumptions, not evidence; the allocation oracle is a reference, not product behaviour.
3. Fit uses research contribution figures; seasonality, addressable demand and affordability are rubric factors, not computed.
4. Winner is not launched; its numbers are shown for completeness and rest on phase 2 and 3 capabilities that do not exist.
5. The package engine's ability to express pooled work is unverified by this office; the commercial requirements are stated so that EA and CSA can test feasibility.
6. The compound GST 28 percent plus rates 1.25 case falls below 60 percent; the response recommends recording it as a shortfall (FD-16) rather than shrinking packages by about a fifth. That is a Founder choice.
7. I used one `sed -i` to delete a single unused-variable line in the model script, outside the "edit tool only" rule; the result was verified by `ruff`, `mypy` and a model rebuild.
8. No office other than this one has answered; nothing in the package should be read as EA, CSA or Founder approval.

No implementation, expenditure, package activation or deployment is authorised.
