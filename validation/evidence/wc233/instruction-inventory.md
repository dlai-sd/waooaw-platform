# WC-233 R039: instruction inventory, retirement ledger and deferred technical debt

## 1. One authoritative process

`standards/ENGINEERING-DELIVERY-PROCESS.md` is the single procedure (edit, fast check, staged validation, state refresh, signed commit,
push, prepare and bind, Founder merge; evidence rules; release and deployment boundary). Policy rules stay in
`standards/CI-VALIDATION-SPEED-POLICY.md`; the validation catalogue stays the only gate definition. Agent-specific surfaces point at the
process; they do not restate it.

## 2. Inventory of active instruction surfaces (enforced by `tests/pipeline/test_wc233_instruction_drift.py`)

| Surface | Who reads it | State |
|---|---|---|
| `.github/copilot-instructions.md` | Copilot, Codespaces, every agent | Points at the process |
| `.github/agent-context/office-platform-it-expert.md` | PIE and Office sessions (digest-bound) | Points at the process; digest refreshed in the final commit (D6) |
| `.github/skills/forward-fix-demo-iteration/SKILL.md` | Forward-fix sessions | Hand-written body instruction retired; points at the process |
| `architecture/reference/implementation-working-patterns.md` | Engineering sessions | Points at the process; "about 15 minutes" claim removed |
| `architecture/reference/agents/platform-it-expert-agent.md` | PIE agent spec | Points at the process |
| `standards/CI-VALIDATION-SPEED-POLICY.md` | Policy (digest-bound) | Points at the process for procedure |
| `.github/pull_request_template.md` | PR authors | Already prescribes `prepare_pr_body.sh` and the exact-head binding; unchanged |
| `.githooks/pre-commit`, `.githooks/pre-push` | Every commit and push | Usage text names the candidate identity flags; binding hook unchanged |

Not scanned, by design: work contracts, reviews, blockers, evidence and sprint records. They describe what was true when written.

## 3. Enforced by tests, not by memory

- Every procedure surface references the process path (`test_every_procedure_surface_points_at_the_one_authoritative_process`).
- No active surface instructs a direct call of `prepare_pr_body.py`, `precheck_orchestrator.py` or `run_staged_prechecks.py`, endorses
  `--no-verify`, or a hand-written PR body.
- Every command the process names exists; there is exactly one `prepare*pr*body*.sh`.
- `validate_candidate.sh` and the staged orchestrator refuse without the exact worktree, HEAD and staged tree
  (`test_wc233_staged_candidate.py`); `prepare_pr_body.py` already requires `--expected-worktree` and `--expected-head`, and the
  pre-push hook already refuses an unbound head.

## 4. Retirement ledger

| Superseded | Replacement | Disposition |
|---|---|---|
| Hand-written PR body for forward-fix PRs (skill) | `prepare_pr_body.sh` | Instruction removed (this commit) |
| "PR preparation takes about 15 minutes" | Measured preparation (WP1) | Claim removed |
| Full 7.58 GB runner for the preparation control plane | `Dockerfile.test-runner-control` (572 MB) | Replaced in WP1 |
| Inline CodeQL query suite in `ci.yaml` | `.github/codeql/codeql-config.yml` | Replaced in WP2 |
| Tag-based "promotion" variable path | Fingerprint carry-forward with attestation and scan checks | The promotion variable path stays disabled and unused; removal is deferred (below) |

## 5. Deferred technical debt (not part of WC-233)

- Retire `scripts/image_promotion.sh` and the `WAOOAW_IMAGE_PROMOTION` candidate-publish steps after the carry-forward path has run on
  `main` for a release or two (WC-141 reconciliation).
- Remove the label and timestamp variance experiments from the scope: carry-forward removes churn for unchanged members; changed members
  still get new digests, which is correct.
- Hosted admission without runner supply, CodeQL build-mode study, compile-once and duration-balanced test sharding: only if the hosted
  measurement shows they are needed for the ten-minute objective.
- Deployment optimisation (DO1 to DO6), the five SQL authoring defects and the init-chain ratchet wiring: the separate deployment contract.
- V7 amendment: Founder ratification, unchanged.
