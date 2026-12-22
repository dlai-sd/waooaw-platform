# Professional Intelligence Build Pack 1: Records Reconciliation And Process Control (Story 0)

**DRAFT FOR FOUNDER REVIEW. Documentation only. No implementation is authorised.**

## 1. Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05), 2026-12-22 |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md`, ledger `work-contracts/WC-225-requirements.yaml` |
| Requirements | WC225-R001 to R010 |
| Reader | Platform IT Expert (INST-010), only after the Founder authorises implementation in the current conversation |
| Gate | None. Story 0 touches records and one process-control source; it changes no `src/` file and no behaviour |
| Pull requests | **B** (process control: the standard line and the generator change, merged first) and **A** (records). Two pull requests, never one |

## 2. Purpose

Make the institutional record say what the repository evidence supports, once, through the generators that already exist, so that every later story starts from a true baseline. A merge never becomes a PASS; a failure is never relabelled.

## 3. What Exists Today (verified)

| Item | Path | Fact |
|---|---|---|
| State derivation | `scripts/derive_platform_state.py` (`--refresh-ledger`, `--check-ledger`, `--ref`) | Chooses, for each Work Contract number, the file whose first line is `# WC-NNN - title`; reads the first `Status` row; truncates to 120 characters |
| Refresh | `scripts/run_platform_state_refresh.sh` (Docker) | Rewrites README Platform Status, `SPRINT-REGISTRY.md`, `AGENT-ENTRY.md`, `ARCHITECTURE.md`; `PROJECT_STATE.md` must stay under 200 lines (`tests/platform/test_platform_state_derivation.py`) |
| Delivery ledger | `architecture/reference/work-contract-delivery-ledger.yaml` | Generated from Git history; PR to Work Contract attribution is by commit and branch text, not by authority. Currently lists PRs to #742 |
| Ledger validator | `scripts/validate_requirement_ledger.py` | Row results allowed: PLANNED, PASS, BLOCKED, FOUNDER_RESERVED, NOT_APPLICABLE. PASS, FOUNDER_RESERVED and NOT_APPLICABLE need `evidence_refs`. No FAIL, no NOT_WITNESSED |
| Process control | `validation/process-control.yaml` (revision 21), `scripts/verify_process_control.py` (`--check`, `--refresh`, `--base`) | `standards/AI-NATIVE-STANDARD.md` and `scripts/validate_requirement_ledger.py` are digest-bound sources |
| Status drift | WC-212 to WC-219 headers read "DRAFT ... NOT AUTHORIZED"; WC-220 to WC-223 headers predate their merges; WC-220 to WC-223 ledgers have no row results (68, 16, 9, 13 rows, all `initial_state: new`) | Discrepancies D-01, D-03, D-05 |

## 4. What Is New

### 4.1 The status vocabulary (R002)

One value per dimension, never a single word. A contract's status note is a table with these rows; each value cites evidence.

| Dimension | Values | Evidence that may support it |
|---|---|---|
| Authority | PROPOSED, APPROVED (named scope), WITHHELD | Founder words and time (a quotation), a merged record |
| Implementation | NONE, PARTIAL, IMPLEMENTED | Merged PR numbers and the ledger rows that are PASS |
| Merge | NOT_MERGED, MERGED (PR numbers) | `architecture/reference/work-contract-delivery-ledger.yaml` plus `gh pr view` |
| Deployment | NOT_DEPLOYED, DEPLOYED (environment, run id), NOT_WITNESSED | A recorded Environment Deployment run and read-back. **If the office did not read the environment, write NOT_WITNESSED** |
| Verification | NONE, VERIFIED (requirement ids), PARTIAL | Ledger rows and result files |
| Closure | OPEN, SUPERSEDED (by), CLOSED | Founder record |

Rules: PASS only from executable or recorded evidence at a named commit; "merged" implies Merge and, at most, Implementation PARTIAL; Demo prose in a contract supports Deployment only when it names a run or a read-back. Where evidence conflicts, record both sides and the decision needed (as WC-225 D-20 does).

### 4.2 The additive status note (R003)

Do not edit the original `Status` row text. Add, directly under the Record Control table of each affected contract, one block:

```
### Status note (2026-12-22, Chief Solution Architect, WC-225 Story 0)
The Status row above is the text written at authoring time and is kept. Evidence-supported status: ...
```

`derive_platform_state.py` reads the **first** `Status` row, so the registry keeps showing the original text. Decision SD-1: add a derived line the generator reads, named `| Evidence status | ... |` placed above the original row, and extend `STATUS_ROW` handling in `scripts/derive_platform_state.py` so that an `Evidence status` row, when present, wins. **`scripts/derive_platform_state.py` is a digest-bound source in `validation/process-control.yaml`**, so this change belongs in pull request B with the standard line (section 4.6), and pull request B merges **before** pull request A. Test: a fixture contract with both rows yields the evidence status.

### 4.3 Per-requirement results for WC-220 to WC-223 (R004)

Procedure per contract: (1) list its Canonical Requirement Index rows; (2) for each row, find the evidence in the contract's own Evidence and Forward-fix sections, the named test files, and the pack results; (3) set `result` and `evidence_refs`; (4) every row not shown PASS stays PLANNED or becomes BLOCKED with a `note: "FAIL: <what failed, where recorded>"` or `note: "NOT_WITNESSED: <why>"`. The validator accepts a free `note`. Example, from WC-223's own text: scenario `long_conversation_stays_in_allowance` (one check failed) maps to the requirement it exercises as BLOCKED with `note: "FAIL: one check, a non-consecutive re-ask worded identically"`; the Slice-8 pack steps S51 and S55 likewise. Top-level `result` stays PLANNED until every row is PASS or FOUNDER_RESERVED.

Decision SD-2: do **not** extend the validator enum (it is a process-control source; D-07). Use the note convention and record it in this pack.

### 4.4 Generated files (R005, R006)

Run `sh scripts/run_platform_state_refresh.sh`, then `git checkout goals logs CSharpier` as the working-patterns note says. Never type a generated value. PR #743 is absent from the delivery ledger because it was generated before #743 merged; the refresh adds it with an empty Work Contract list, which is correct (it declares none). The WC-225 contract appears in the registry on the same refresh.

### 4.5 README autonomous-merging text (R007)

`README.md` section 5.6 (the "Autonomous Execution Engine" paragraphs that promise merged features "without ... reviewing a single PR") is replaced by text that states: the autonomous pipeline proposes pull requests; the Founder reviews and merges every one; no agent merges its own work. The exact replacement is shown in the pull request body for the Founder's review. README Platform Status is generated; do not touch it by hand.

### 4.6 AI-Native Standard line (R008) and the generator change (SD-1), pull request B

Change only the header authority text `ADR-072 (proposed)` to the accepted status (`ADR-072, accepted by the Founder 2026-12-17`). No normative section changes. Add the SD-1 generator change and its test. Then `verify_process_control.py --refresh` (Docker) raises the manifest revision and version and updates the digests; `--check --base origin/main` must pass. The Founder reviews and merges this pull request first and on its own.

### 4.7 Roadmap audit (R009)

A table, in the Story 0 record only: each `ROADMAP.md` statement that evidence contradicts (for example the "Last updated 2026-11-26", the iteration 2 to 5 status lines), the evidence, and the proposed text. **`ROADMAP.md` is not edited** (Founder-reserved; escalation E5).

### 4.8 Inherited constraints (R010)

Already in the contract's Stop Conditions and Scope. This pack adds one test: `tests/pipeline/test_wc225_inherited_constraints.py` asserts the contract file still contains the two stop-condition sentences (WC-224 sequencing, WC-213 removal boundary), so a later edit cannot drop them silently.

## 5. Failure Modes

| Failure | Behaviour |
|---|---|
| Evidence conflicts (for example the WC-224 Milestone B authority) | Record both records, the impact and the decision needed; set nothing to APPROVED |
| A requirement has code but no test or readback | PLANNED with note `NOT_WITNESSED`, never PASS |
| The refresh changes `PROJECT_STATE.md` over 200 lines | Fail the test; shorten generated rows only through the generator |
| Manifest digest stale after the standard edit | `verify_process_control.py --check` fails the pull request |

## 6. Observability And Evidence

Each pull request body carries: the baseline block (`origin/main` SHA, merge base, dirty state), the status table old and new per contract, the list of ledgers touched with the validator output, and for pull request B the manifest revision before and after.

## 7. Security And Privacy

No secrets. Quote Founder words only from this repository's records or the conversation; never invent an authorisation. Session-store lookups by an office are evidence for the Founder to confirm, not authority.

## 8. Tests (all in Docker)

| Test | Command (inside the Python runner) | Fixture |
|---|---|---|
| Status derivation with an `Evidence status` row | `pytest tests/platform/test_platform_state_derivation.py` | new case in the same file |
| Ledger validation of every changed ledger | `python scripts/validate_requirement_ledger.py --ledger ... --contract ...` | the WC-220 to WC-223 files |
| Process control | `python scripts/verify_process_control.py --check --base origin/main` | n/a |
| Inherited-constraint guard | `pytest tests/pipeline/test_wc225_inherited_constraints.py` | the WC-225 contract |

## 9. Build Order

1. Baseline block. 2. Pull request B: standard line, SD-1 generator change with its test, manifest refresh. 3. After B merges, branch A from fresh `origin/main`: status notes for WC-212 to WC-219. 4. Ledgers and notes for WC-220 to WC-224 from evidence. 5. README text. 6. Refresh. 7. Pull request A.

## 10. Rollout And Rollback

Documents and one generator change; no deployment. Rollback is `git revert` of the pull request; the generator change is additive and reversible.

## 11. Open Items

| Item | Decider |
|---|---|
| Whether to correct `ROADMAP.md` after the audit | Founder (E5) |
| Whether to extend the validator enum later | Founder (process control; not recommended now) |
| WC-224 Milestone B authority record (D-20) | Founder, one sentence with the words and time |

## 12. Review Notes

Author review by the Chief Solution Architect against the contract's R001 to R010 and the Founder's objective: every row is mapped; SD-1 is the only design choice and is reversible. This office wrote the contract's counterpart in the same session; an independent reviewer is available at the Founder's request.
