# WC-233 S04 results: key-level impact classification, the settings gate and the state gate

**Status:** implemented and qualified locally in Docker; hosted measurement follows the branch's pull request. Maps to WC233-R004 (affected fan-out, required-status compatibility), R014, R018, R023, R019 (rejection of unclassified and malformed input) and R033 (governance parity). The protected deployment boundary, V7 and the unknown-impact fallback are unchanged.

## 1. Benchmark: PR #771 (WC-232 two-switch Demo activation, nine files)

Reproduced with the repository's own `scripts/validation_policy.py` on the PR's real change list, base `8a9d68206` and head `be31d12fb`, before and after:

| | Before | After |
|---|---|---|
| Gates selected | 43 | **7**: `secrets`, `constitutional-commit-gate`, `author-review-gate`, `authorization-tier-check`, `quality:commitlint` (admission), `quality:settings`, `quality:state` |
| Service image builds | 7 | **0** |
| .NET and Python test matrices | all legs | **none** |
| Runners required | python, dotnet, typescript, full, azure | python, typescript (commit lint) |
| Active validation beyond admission | about 41 job-minutes in CI plus 17 in Code Quality (hosted run 52712701631 and 52712701628) | `quality:settings` 8.2 s and `quality:state` about 34 s end to end in the python runner locally (container start, tests); hosted figures come from the branch's run |

Why each decision is safe, path by path (the reasons the planner prints):

| Changed path | Decision | Why it is safe |
|---|---|---|
| `infrastructure/platform-settings/demo.json`, keys `wc232_experience_enabled` and `wc232_intent_first_enabled` (added) | `quality:settings` only | Both keys are declared in the reviewable contract (`config_dependencies`). No Dockerfile copies the file and no service embeds it (the engine applies it at deploy time, outside the pull-request gates). The tests that read it (schema and propagation) run in the gate. No behavioural consumer test reads either key |
| `tests/pipeline/test_wc232_experience_switches.py` | `quality:settings` | The scope `settings-contract-tests` names the gate that runs it |
| `README.md`, `ARCHITECTURE.md`, `SPRINT-REGISTRY.md`, `knowledge/index.md`, `constitution/AGENT-ENTRY.md`, `constitution/PROJECT_STATE.md`, the delivery ledger | `quality:state` | Derived surfaces are checked for currency (`sync_platform_state.py --check`), process control, governance and the tests that read them. They are no longer "documentation only" by filename |

## 2. Three kinds of validation kept apart (and what each one does not prove)

| Kind | What it checks | Gate | Not a substitute for |
|---|---|---|---|
| Schema | the settings file has the expected shape and values are in range | `quality:settings` (`test_wc212`, `wc213`, `wc218`, `wc225_employed_settings`) | behaviour of any consumer |
| Propagation | values reach deployment inputs and the Terraform feature-settings contract | `quality:settings` (`test_goal006_deployment_inputs`, `test_wc232_experience_switches`) | the deployment itself, which stays in the protected engine |
| Consumer behaviour | a consumer behaves correctly under the value | the consumer's own gate, selected **directly**: `feature_settings.acceptance_synthetic_tenants_enabled` selects `test-dotnet:business-platform` (reader `SyntheticEffectsTests.cs`) and builds no image | keys with "behaviour: none declared" have no consumer test; the contract says so instead of implying coverage |

A key can select **gates**, never components: `validate_policy` fails a mapping that names `components`, and a test proves it. So a configuration key that needs Business Platform tests selects the test gate and no image build (verified: `service_builds == []`, `selected_components == []`, `dotnet_test_matrix == [test-dotnet:business-platform]`).

## 3. Conservative fallbacks (all tested)

Unmapped new key, new or undeclared reader, malformed head or base JSON, deleted file, non-object JSON, missing base or head revision, a settings change beside any unclassified path, shared dependencies (`pyproject.toml`, `requirements-test.txt`, `docker-compose.yml`, `.github/workflows/ci.yaml`) and unknown paths each broaden to the full inventory. Comparison is strict and type-aware (`true` is not `1`, `1` is not `1.0`, a list is compared whole and in order). A semantic no-op (reordered keys, reformatting) selects only the file-level gate and states "content unchanged".

## 4. Hosted execution ownership (verified, not only selected)

| Test family | Hosted owner before | Finding | Now |
|---|---|---|---|
| `tests/professional_evaluation` (794 tests, 18.7 s) and `qualify.py --matrix-only` | `quality:scripts` (`pytest tests/professional_evaluation -q`) | **Wired.** My earlier suspicion that these were unwired was wrong: the catalog command and the 794-test group in the PR #770 run confirm it | unchanged; `test_wc225_readiness.py` also runs in `quality:settings` |
| `test_wc212_dma_settings`, `test_wc213_approval_window_setting`, `test_wc218_media_infrastructure`, `test_wc225_employed_settings`, `test_wc232_experience_switches` | none | **Unwired** (0 references in the catalog and in release qualification) | `quality:settings` |
| `test_goal006_deployment_inputs` | `quality:scripts`, release-qualification lane (main) | wired | also in `quality:settings` (kept in `quality:scripts`: parity, see section 6) |
| `tests/scripts/test_constitutional_fast_path.py` (reads `knowledge/index.md`) | none | **Unwired** | `quality:state` |
| `tests/pipeline/test_validation_policy.py`, `test_ci_validation_efficiency.py` | none | **Unwired**; three assertions in `test_validation_policy.py` were stale on `main` (one expectation had drifted, two needed this change) | wired into `quality:scripts` and corrected |
| WC-233's own `test_wc233_*.py` | none | would never run | `quality:scripts` |

Actual execution is checked, not only catalogue selection: tests assert the gate is defined, in `full_gates`, in the authoritative gate baseline, run by a hosted job guarded by its own `execution_gates` entry and listed in the shadow comparison, that every test file the settings and state commands name exists (a rename cannot shrink a gate silently), and that every pytest reader the contract claims is in the gate command. The hosted run of the branch's pull request supplies the execution evidence per gate.

## 5. Drift detection and reader discovery

Source scanning discovers readers; the contract decides. `test_a_new_or_removed_reader_of_the_settings_files_fails_until_it_is_classified` scans the repository for files that mention `platform-settings` and requires the set to equal the declared readers (eleven today, each with a role and, where it validates something, the gate that does). A new reader fails the test until someone classifies it; a stale entry fails too. `test_every_key_in_every_committed_settings_file_has_an_owner` requires every leaf key of `demo.json`, `uat.json` and `prod.json` to have an owner, so a new key cannot be committed without a decision. Mutation checks: removing a key mapping fails four tests; shrinking the settings command fails the claim test.

## 6. Parity and what was not removed

Nothing was removed from `quality:scripts`. `quality:state` is a strict subset of what `quality:scripts` already ran (governance script and test, `sync_platform_state --check`, `verify_process_control --check`, the platform-state and process-control tests, the `prepare_pr_body -k platform_state` test) plus `test_constitutional_fast_path`, which nothing ran. `quality:settings` adds tests that nothing ran, and keeps `test_goal006_deployment_inputs` in both gates. A test asserts every required check is present in both commands and that the state gate contains none of the heavy parts (ruff, mypy, professional evaluation, visitor simulation, blast radius). Removing the duplicates from `quality:scripts` is left until the hosted runs show identical coverage; it is a pure saving of seconds and is not needed for the benchmark.

## 7. Required-check compatibility

No existing job was renamed or removed (a pinned list of 28 job names in `ci.yaml` and `code-quality.yaml` is asserted). The two new jobs (`Settings — contract (quality:settings)`, `State — derived documents and governance (quality:state)`) are conditional on their own gate, so they are **skipped, not failed,** when not selected. Both aggregators run under `always()`, and the QA campaign blocks only on a `failure` result, so skipped heavy jobs never block a merge; GitHub counts a skipped required check as passing. Branch protection could not be read (D2); the names above are the compatibility contract until it is.

## 8. Local qualification results

| Check | Result |
|---|---|
| `tests/pipeline/test_wc233_impact_classification.py` | 55 passed (added, modified, removed, nested, multiple, new reader, generic consumer, mapping drift, semantic no-op, type change, list order, mixed settings and source, malformed, missing revisions, deleted, derived documents, shared dependencies, hosted wiring, required-check names) |
| `tests/validation_control`, `test_validation_policy`, `test_ci_validation_efficiency`, `test_wc233_deploy_interface`, `test_wc233_runner_capacity` | 641 passed; 2 fail only because the container cannot read a linked worktree's git directory (`test_image_promotion` and `test_wc109_baseline`), and one preparation test fails for the same reason; they run on a normal clone in CI |
| `quality:settings` through the python runner | 359 tests, 1.17 s of tests, 8.2 s total |
| `quality:state` through the python runner | about 34 s total with one worktree-only failure (the `-k platform_state` preparation test) |
| `protected_boundary.py verify` | unchanged after re-baselining on `680062abf` (the branch changes no protected path) |
