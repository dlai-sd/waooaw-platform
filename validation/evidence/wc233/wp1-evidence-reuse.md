# WC-233 WP1 evidence: control-plane runner, canonical validation, measured evidence reuse

**Candidate:** branch `ib/233/cicd-optimization-transformation` on `origin/main` `8a9d68206c9a29d849ede418a5bfd5e97eb71b65`. Measured 30 December 2026 in Docker on the Codespace (8 cores, 31 GB). Maps to WC233-R002, R012, R013, R019, R023, R028 (preparation never calls a heavy diagnostic).

## 1. Control-plane runner (F01)

| Item | Before | After |
|---|---|---|
| Container that runs `prepare_pr_body.py` and the catalog-gate wrapper | `waooaw-platform-test-runner-full:local`, **7.58 GB** (Playwright, .NET, Node, Temporal, Docker, Python) | `waooaw-platform-test-runner-control:local`, **572 MB** (Python with PyYAML, git, gh, jq, Docker CLI with Compose and Buildx) |
| Cold build | 7.58 GB image build | 36 s |
| Disk on a machine with 5.3 GB free | not holdable | holdable (about 7.0 GB less than the full runner) |
| New image family | n/a | one image, justified by this measurement; specialised gate runners are unchanged and start only for gates that need them |

The Compose plugin version is part of the contract: nested gate launches pass `--volume ./test-results/...:/workspace/test-results`, which must override the service's own mount. Compose 2.33 kept the service mount and the
gate evidence landed in the wrong directory (the first control-runner run failed at `quality:scripts` with "host cannot atomically publish"); the image therefore pins `docker:29-cli` (Compose 5.8.1, the host's major version).
The full runner (Compose 2.40.3) and the host (5.6.1) behave correctly. Tests pin the new runner contract: `tests/validation_control/test_runner_contracts.py` (no socket in the compose definition, non-root, read-only, no heavy tools in the Dockerfile, digest-pinned bases, preparation and the catalog gate use it).

## 2. Canonical consolidated validation and the reuse defect it exposed (F02)

`scripts/validate_candidate.sh` runs the same staged pre-checks that preparation runs, against the exact staged tree, in the control runner, after the 5-second static preflight, and writes the evidence preparation verifies.
**First measurement showed the existing staged runner bound its candidate to `HEAD` and the staged file list, while preparation binds to `origin/main` and `git diff base..head`.** Different base and changed-file digest meant the web nodes were not reusable:

| Run | Base and changed files | Pre-check stage of preparation |
|---|---|---|
| Staged validation bound to HEAD, then preparation | `HEAD` and the staged files | 4 of 5 nodes re-executed, **297 s** (only `scripts_quality` reused) |
| Staged validation bound to `origin/main` (fix: `run_staged_prechecks.py`, `tests/pipeline/test_wc233_staged_candidate.py`), then preparation | `origin/main` and `base..candidate` | **52 s**, 3 of 5 nodes reused by `identical-tree` provenance, 2 executed |

The two nodes that still execute are `gitleaks` and `typescript_dependency_scan`, marked `reusable: false` because their result depends on the vulnerability or secret-pattern database (speed policy V6). That is the floor of the stage, by design, not a defect.
Validation itself cost 470 s (the five nodes, cold) and 8 s when the static preflight fails first. After a commit that leaves the tree unchanged, preparation costs the 52 s stage plus its 8 s preflight, inside the AC02 target of 60 s for the pre-check stage; the full `prepare_pr_body.sh` including the PR-body steps is measured on the hosted PR once the branch is pushed (it requires a pushed branch).

## 3. Findings fixed on the way (all pre-existing, found by running the validation)

| Finding | Evidence | Fix |
|---|---|---|
| Two earlier WC-233 commit subjects began with "WP0" and "WP4" and would have failed `commitlint` (`subject-case`) in CI | `preflight_changed.sh` failed in 8 s | reworded and re-signed before any push |
| Derived platform state stale after adding WC-233 | `quality:scripts` "Platform state summaries are stale" | `scripts/run_platform_state_refresh.sh` run and committed; the process-control manifest is unchanged (no digest-bound source touched) |
| `git add -A` staged transient `test-results/wc106/...proof` files (not git-ignored) | seen in `git status` | removed; noted for S09: ignore `test-results/wc106/` |

## 4. Negative and boundary checks

| Check | Result |
|---|---|
| Evidence for another base, head, file set, gate or runner is not reused (existing V9 tests) | `tests/pipeline/test_prepare_pr_body.py` passes |
| Staged candidate does not move HEAD or the index, uses the staged tree only, refuses an empty stage | `test_wc233_staged_candidate.py` (4 tests) |
| Security gates never reused | `gitleaks`, `typescript_dependency_scan` executed with reason `gate-not-reusable` |
| Deployment boundary | `protected_boundary.py verify`: unchanged |
