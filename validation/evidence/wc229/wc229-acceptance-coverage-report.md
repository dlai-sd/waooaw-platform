# WC-229 acceptance and requirement coverage report (closes IR3-37 to IR3-42)

Preparation only. Generated registers are authoritative; counts below were taken from them at the closing commit.

## Counts

| Item | Value |
|---|---|
| Acceptance rows in `registers/csa-acceptance-traceability.csv` | 384 (353 BOUND, 14 accepted candidates pending research-author mapping, 13 OPEN_UNBOUND, 4 REPLACED) |
| Rows excluded from executable coverage | 17: AC001 to AC013 (provenance not recoverable, OPEN_UNBOUND) and AC059 to AC062 (REPLACED by the GST-exclusive tests) |
| Stories bound in `registers/story-acceptance-binding.csv` | 69 (47 WC-229, 10 WC-230, 12 WC-231): 63 ADEQUATE, 6 governance completion evidence, 0 GAP |
| Atomic obligations in `registers/atomic-obligation-register.csv` | 211: 155 BOUND with an obligation-level failure case where required, 42 `EM1_PENDING_FAILURE_SPEC` (not fully covered), 14 governance evidence |

## How the IR3 findings are met

- **IR3-37, IR3-38.** Rows with status OPEN_UNBOUND or REPLACED never count toward adequacy or atomic coverage; valid replacements stay bound. P6.3 and P6.1 are no longer adequate because of excluded rows.
- **IR3-39.** Governance completion evidence (P0.1 to P0.4, P2.4, WC230-S09) is classified separately from tests (`GOVERNANCE_COMPLETION_EVIDENCE`); WC230-S09 has no fixture and is not called ADEQUATE; the E5 tests WC230-T14 and WC230-T20 were removed.
- **IR3-40, IR3-41.** Each story's obligations are listed atomically (`wc229_obligations.py`) and bound to specific cases (`COVERS`, `FAMILY_COVERS`); the generator fails if a case id is undefined or an obligation is unbound or has no failure case anywhere in its story.
- **IR3-42.** New cases: escalation (CS-P52-03), consent-safe rollback (WC231-T23), migration mutation (WC231-T25, T26), partial settlement and exposure states (CT-F19), rollback fencing (WC230-T24), late-success quarantine (CT-F27).
- **P6.8 and P6.11.** CT-F03 to CT-F10 moved to P6.11 (WC229-R055); P6.8 keeps CT-C01 to CT-C09 as the feasibility spike.

## Residual limits (stated, not hidden)

- The 42 obligations with status `EM1_PENDING_FAILURE_SPEC` are asserted by positive cases and their story has failure cases, but the obligation has no dedicated failure case. They are **not reported as fully covered**: contract rule EM-1a requires their obligation-specific failure specifications to be authored in the strategic plan before productive implementation of those obligations.
- The 14 accepted candidate rows await research-author mapping.
- No test exists yet: every mechanism path names a file the implementation will author. Nothing here is runtime evidence.
