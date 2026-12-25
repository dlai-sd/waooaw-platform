# WC-228 contract Author Review and simulation record

**Reviewer:** PIT (Office 10), author review only. **Contract:** `work-contracts/WC-228-dma-intelligence-engineering.md`. **Ledger:** `work-contracts/WC-228-requirements.yaml` (40 requirements, validated in Docker). **Result: PASS after one correction cycle.**

## Review against the Founder direction
| Direction | Where it is met |
|---|---|
| One Work Contract, one branch, one PR, 33 stories | Record Control; Stories table (A 13, B 8, C 7, D 5) |
| Roadmap deviation recorded, registry reconciled | `ROADMAP.md` section 9 row of 2026-12-25; generated registry refreshed by `scripts/run_platform_state_refresh.sh` |
| WC-227 obligations transferred with traceability | "Transfer of WC-227 obligations" (all OPEN, NOT MET or NOT EVALUATED) and WC228-R038 |
| Increment gates with frozen SHA, digests and scorecard; separate commits per increment | WC228-R034 |
| Expenditure ceilings and accounting | "Expenditure" section; WC228-R035 |
| Honest test status | WC228-R036 |
| Publication, Demo deployment and migration excluded; Demo acceptance pending | Exclusions; WC228-R033, R037; D5 acceptance |
| Architectural separation, non-compensable | "Architectural separation" section; WC228-R040; `validation/architectural-separation.v1.yaml`; `scripts/check_architectural_separation.py`; `tests/professional_evaluation/test_wc228_architectural_separation.py` |
| Waves 2 and 3 not redefined | Record Control, Exclusions |
| No Wave 4 content | Not present anywhere in the contract |

## Simulation (scripts/professional_evaluation/contract_simulation.py)
A scripted, deterministic dry run of the contract: no model, no network, no spend. It checks story counts, one requirement per story, defined and acyclic dependencies, no dependency on a later increment, substantive acceptance, the 40-requirement index, the spend arithmetic, every WC-227 transfer listed and not completed, the source policy B2 relies on, Demo acceptance pending, gates and exclusions, the AI-native conformance table, and the separation section (eight rules, non-compensable, all stories classified, enforced at four checkpoints).

| Pass | Result | Defects |
|---|---|---|
| 1 | **FAIL** (kept in `wc228-contract-simulation-pass1-FAIL.json`) | C1: spend arithmetic not stated in the contract (only the Increment A ceiling appeared). C2: the source policy that B2 relies on was not defined |
| 2 | **PASS** (`wc228-contract-simulation.json`) | Closed: an Expenditure table (A 45, B 135, C 55, D 40, total 275 against 132.03) and a Source policy section were added. During the same correction the Founder's separation direction was added as WC228-R040 with the declared classification, and the simulation gained three separation cases |

A test asserts the committed result equals a fresh run and passes.

## Author findings recorded, not defects
- The source policy is proposed by PIT and may be amended by the Founder; changes are recorded.
- WBE is named as one of the six cores in the Founder's direction but has no stories of its own in this contract; the Safe Fetch Worker is classified with the observation capability under PR, per `ENGINEERING-MAP.md`.
- The `provider` and test-status reporting limits found in WC-227 carry over and are covered by WC228-R036.
- Discipline note: one command in this step piped output through host `python3 -c "print()"`, a Docker-only breach with no effect on any file; it is recorded here and not repeated.
