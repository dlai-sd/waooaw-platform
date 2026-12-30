# WC-233 R039: fresh-session qualification

Two agents with no knowledge of the WC-233 conversation, given only the repository and the instruction "discover the process from repository
instructions", prepared a representative documentation-only change in a scratch worktree on the branch. Neither opened a pull request.

## Pass 1 (instructions as of commit `c69d7584c`): did not complete

The agent found the authoritative process through `.github/copilot-instructions.md`, then `standards/CI-VALIDATION-SPEED-POLICY.md`, then
`standards/ENGINEERING-DELIVERY-PROCESS.md`. It stopped before the prepared body. Defects found, all fixed in commit `0acdd372d`:
refresh must precede validation (it changes the staged tree; 9.5 minutes of evidence were wasted), the preparer needs a named branch that exists on
`origin` even with `--allow-unpushed-head`, the PR template comment still showed `/tmp/pr-body.md` and a hand-passed evidence file, and nothing said how to fill the
template or what an `E` signature status means.

## Pass 2 (instructions as of commit `0acdd372d`): completed

| Required demonstration | Result |
|---|---|
| Discovers and follows the process from repository instructions alone | Yes: copilot instructions, speed policy line 6, the process table |
| Successful preparation of a representative PR | Yes: prepared body bound to pushed commit `28c1b6f3d93307c5fc787deef48c5983ca4e41c3` (scratch branch, deleted afterwards, no PR) |
| Correct gate selection | Five catalogue pre-checks (gitleaks, scripts quality, TypeScript scan, TypeScript quality, web tests) selected against `origin/main`; because the branch carries the WC-233 commits the selection covers the whole branch diff, not only the one documentation file |
| Valid evidence reuse | First validation 574 s with nothing reusable; second validation 329 s with 2 of 5 reused; final preparation 69 s with `reused_count` 3 and `executed_count` 2 (the gitleaks and dependency scans, reason `gate-not-reusable`) |
| Compliant exact-head binding | `**Reviewed Commit:** 28c1b6f3d93307c5fc787deef48c5983ca4e41c3`, `**Author Review Result:** PASS`, `**AI-Native Conformance:** NOT_APPLICABLE (no customer touchpoint or skill touched)` |
| Host Python guard | Two habitual host `python3` calls were blocked by the guard, which pointed to the Docker runner; nothing ran on the host |

## Pass 2 findings and disposition

| Finding | Disposition |
|---|---|
| A new `WC-*.md` needs a requirements ledger; only the template and the validator say so; preflight and the 574 s validation passed without it and preparation failed | Documented in the process ("Things that surprise a first-time author"). Teaching the 5-second preflight to reject a missing ledger is a small improvement not made here (deferred) |
| `.github/copilot-instructions.md` line 121 still showed `/tmp/pr-body.md` and no identity flags | Fixed |
| The process said the Python scripts implement "steps 2 and 6" | Fixed to steps 3 and 5 |
| State refresh rewrites three derived files even for a one-file change; template placeholder handling; first validation reuses nothing | Documented in the process |
| `CI-VALIDATION-SPEED-POLICY.md` V9 and V11 show the older command forms and "about five seconds" | Not edited (digest-bound policy text; the policy points to the process for procedure). Deferred |

## Honest limits

The exercise is two agents, one change shape, run after the last instruction edit except the three small fixes above (committed afterwards and re-prepared).
It shows an agent can follow the process from the repository alone; it is not a statistical result. The cold validation costs of 574 s and 329 s are
real and are counted in the benchmark; the process does not make a first validation cheaper, it makes the second preparation nearly free.
