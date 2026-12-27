# CI/CD parity: simulation and result (branch ib/228/ci-local-gate-parity)

Founder request: review the proposal against industry practice, apply fixes, simulate; goal: deploy within 15 minutes of a green local run.

## Industry practice checked against

- **Shift-left parity** (one gate definition, same commands locally and in CI): the local script reuses the CI gate commands (`run_python_quality_gate.sh`, `customer_forbidden_responses.py`, `-warnaserror` build, the web gate checks and thresholds).
- **Fail-all, not fail-fast, for pre-merge feedback** (Google/Meta pre-submit, trunk-based practice): the script runs every selected gate to the end and prints all failures in one list.
- **Change-based test selection with a safe fallback** (Bazel and Nx affected-graph; fail closed on unknown inputs): the existing policy already does this; the fix is to teach it paths it did not know, not to loosen the fallback.
- **Hermetic, content-addressed evidence** (SLSA-style provenance bound to inputs): already present (`inputs` and `reusable` on prechecks); CI not consuming it is the remaining gap and is not changed here (needs the Founder and a design review).
- **Parallelism in the test runner**: the web gate ran jest serially (`--runInBand`) on an 8-core machine.

## Changes (this branch)

1. `scripts/preflight_parity.sh` (new): selects the CI-only gates that can run locally by changed path, runs them concurrently, prints every failure with its log tail. Gates: mypy strict, OpenAPI forbidden-response rule, OpenAPI validation, strict .NET build, web gate (tsc, eslint, jest with the same coverage thresholds), and the existing static preflight.
2. `validation/engineering-validation.yaml`: ten paths that forced a full 43-gate run now have an owner (`.gitleaksignore`, evaluation and safe-fetch code and tests, the shared professional-runtime tests, recorded evidence, the generated engineering map, `ROADMAP.md`, `SPRINT-REGISTRY.md`, the AGENT-ENTRY file, the delivery ledger, the agent-skills index, prepared SQL). The blanket `validation/**` global trigger is replaced by the explicit list of pipeline files (every tracked file under `validation/` except evidence and acceptance still forces a full run; a test enforces it).
3. `tests/validation_control/test_qualification_change_scope.py`: 25 new cases: the released paths select a subset; pipeline files still force the full run; no tracked pipeline file under `validation/` can slip out of the trigger list.
4. The frozen web gate script is **not** changed (it is pinned in `validation/authoritative-gate-baseline.yaml`); the local script runs the same checks with jest on parallel workers.

## Simulation results

| Measure | Before | After |
|---|---|---|
| Local CI-parity run for the whole #766 change set (7 gates) | not available; defects found one at a time | **118 s**, one failure list |
| Web gate alone | 307 s (serial jest) | 113 s with 3 gates running concurrently; about 65 s alone (tsc 17, eslint 13, jest 35) |
| Fault injection: a type error plus a missing 403 together | found in two separate cycles | both reported in **12 s** in one pass |
| CI selection over the 11 fix events of #766 | 11 of 11 full (96.8 min of CI wall time) | 11 of 11 selective, **70.0 min** (the mypy fix is 7.0 min, not 8.8) |
| Local gate run plus prepare (about 15 min) plus CI | repeated per defect | one local pass (2 min), then prepare once, then CI once |

Modelled time to deployable after a green local run for a typical single-component fix: prepare run about 15 min today (not changed here; the evidence-reuse design is a separate approval) plus selective CI about 4 to 7 min. The 15-minute target is met only if the prepare run is also shortened or skipped for evidence already produced locally; that is the next step and needs the Founder.

## Failed merge run (52033687004) and its fix

Cause: `tests/pipeline/test_wc123_impact_manifest.py::test_accepted_source_digests_are_current`. The WC-123 impact manifest pins the sha256 of `business-platform.openapi.yaml`; #766 added the missing 403 responses to that file without refreshing the pin. The PR preparation and my local gates did not run `tests/pipeline`, so the first run to check it was the hosted merge run. Fixed by refreshing the pinned digest; the local parity script now runs this test (and the catalogue and promotion tests and gate equivalence) whenever specs, work contracts, validation files, `scripts/validation_control`, or `.github` change. Reproduced: with the stale digest the parity run fails in 29 s on exactly this test.

## Build once, validate once, promote the same image

Where an image was built more than once:

| Stage | Before | After |
|---|---|---|
| Local lifecycle gate (and every prepare run) | `SECURITY_REFRESH=$(date +%s%N)` busts the pip and apt layers every run: 47 s for the runtime image, every time | the CI's daily key: 45 s once, then **0 s** (measured on the real image) |
| PR CI | builds, smoke-tests and scans each service, then throws the image away | same validation, then publishes the validated image as `cand-<git tree>` (sbom and provenance included, layers from the same job's cache) |
| Merge CI (`main`) | builds every service again from a cold cache (a cache written on a PR branch is not readable from `main`); business-platform alone about 3.5 min | looks up `cand-<tree of the checked-out commit>`; if present, **promotes that digest** with a registry-side copy (228 ms measured, identical digest) and attests it for the merge commit as before; if not, builds exactly as before |
| Deploy | pulls `sha-<merge>` | unchanged; it is the same digest that was scanned in the PR |

Safety properties (each pinned by a test in `tests/validation_control/test_image_promotion.py`):
- Off unless the repository variable `WAOOAW_IMAGE_PROMOTION` is `on` (default off, so merging this changes nothing until the Founder enables it).
- Only for PRs from this repository; a fork token cannot write packages.
- Neither the candidate publish nor the lookup can fail a run (`continue-on-error`); no candidate means the existing build step runs.
- The lookup is by git tree: a squash merge of an up-to-date branch has the tree the PR merge ref had; if `main` moved, nothing resolves and the merge job builds. The script can only skip a build, never substitute a different image.
- The release attestation (`attest-build-provenance`, SBOM and provenance collection, ACR mirror, digest artifact) now reads the digest that was actually published, and is bound to the merge commit as before. Runner images are untouched.
- Simulated end to end against a local registry: publish candidate, resolve digest, promote (228 ms, same digest), miss returns empty, malformed digest rejected. actionlint is clean on the changed workflow. The hosted behaviour itself can only be proven by a real PR and merge with the variable on.

Limits: if `main` advances between the PR run and the merge, the tree differs and the merge builds (safe, but no saving). `cand-*` tags accumulate in GHCR and need a retention rule. The merge run's matrix still builds in parallel jobs; promotion replaces only the build step.

## Runner supply ("Supply <runner> validation runner" jobs)

These are not prechecks: reusable-workflow CI jobs that make sure each digest-pinned validation runner image (python, dotnet, typescript, full, azure) exists, verified by attestation, before any gate runs inside it. They were already build-once by content identity (resolve the trusted identity tag, verify the attestation, build only on a miss; a hit reports `build_count=0`).

Measured on #767 (10 supply jobs per push, because `ci.yaml` and `code-quality.yaml` each call the workflow for the same runners): a hit costs 20 to 35 s per job, of which checkout 3 s, creating a buildx builder 6 s (+1 s post), resolve and attestation verify 5 s, upload 1 s. The supply sits in front of every gate (`needs`), but it is about 35 s of wall time and about 4 runner-minutes per push, not the long pole (the longest CI job is 6 min).

Change: the buildx builder is now created only on a miss (`if: steps.resolve.outputs.hit != 'true'`, after the resolve step); a hit resolves with the preinstalled buildx CLI. Saves about 7 s per job (about 70 s of runner time per push), changes nothing about what is trusted, and is pinned by a test. Not changed: the two callers still supply the same runners twice per push; one supply per push would need the two workflows to share a manifest across a workflow boundary, a redesign of the runner-identity chain.

## Not changed, and why

- CI still does not consume the precheck evidence (design change to the signed-build chain: Founder approval).
- CodeQL, container builds, deployment and hosted checks stay in CI.
- Selective CI still needs a full run at the merge boundary.
- The web gate in CI still runs serially (frozen baseline); moving it to workers is a governed baseline change.
- Flaky tests (for example the timestamp test) can still cost a cycle.

## Publication policy decision (Founder, 2026-12-27)

`tests/pipeline/test_goal006_six_member_packaging.py` pinned "exactly two publication points, both main-only". Build-once promotion needs the pull request to push its validated image, so the Founder chose to allow a third publication point: the PR-side candidate (`cand-<git tree>`), only after smoke test and scan, only for a pull request from this repository, only while `WAOOAW_IMAGE_PROMOTION` is `on`, never blocking. The policy test now names the three points and pins those conditions. Two other pinned tests were updated for the same change: the mirror step reads the digest that was published, and the local lifecycle gate pins the daily refresh key (the Trivy scan before start is unchanged).

## What the hosted merge and PR runs found that local gates had not (and the parity gate now covers)

| Hosted failure | Cause | Parity gate that now reproduces it |
|---|---|---|
| Merge run 52033687004: `test_accepted_source_digests_are_current` | stale pinned OpenAPI digest | `pipeline-contracts` (29 s) |
| PR run: a test that shells out to git failed in the runner image (no `.git`) | my own test | `pipeline-contracts` now runs in a copy without `.git` |
| PR run: WC-124 gate, two pinned pipeline tests | tests pinned the old publication and refresh behaviour | `wc124-pipeline-gate`, built from the same file list in `ci.yaml` (745 tests, 60 s) |
