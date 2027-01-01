# Engineering Map (read this first, then stop reading)

**For the Platform IT Expert and any AI agent working in this repository.** It replaces searching the tree. It was added in
WC-212 to cut the tokens and time an agent spends finding where things are. Every run keeps it current (section 5).

## 1. How to use it (three steps, about 2 KB of reading)

1. Pick the **slice** (section 2) the task touches. A slice is one code root, its tests and its Docker command.
2. Run `scripts/run_engineering_map.sh --find <term>` (Docker). It prints one line per matching file or symbol:
   `slice <TAB> path <TAB> sha <TAB> symbols`. Use a class, a function, a table, a requirement stem or part of a path.
   Never open a whole slice file: they are 3 KB to 190 KB each and are meant to be searched, not read.
3. Open only the files the lines name. If the `sha` of a file differs from the file you read, the map is stale: run
   `scripts/run_engineering_map.sh --write` and carry on.

Requirement to file: `architecture/reference/engineering-map/trace/WC-212.json` lists every ledger row with its result and its
evidence files, and `trace/requirement-mentions.json` lists every file that names a `WC212-Rnnn` id.

## 2. Slices

| Slice | Code root | Tests | Run in Docker |
|---|---|---|---|
| professional-runtime | `src/professional-runtime` | `tests/professional-runtime` | `docker compose --profile test-python run --rm test-runner-python pytest tests/professional-runtime` |
| digital-marketing-agent | `src/digital-marketing-agent`, `src/agent-adapters` | `src/digital-marketing-agent/tests` | `... pytest src/digital-marketing-agent/tests` |
| ai-runtime | `src/ai-runtime` | `tests/ai-runtime` | `... pytest tests/ai-runtime` |
| billing-engine | `src/billing-engine` | `tests/billing-engine` | `... pytest tests/billing-engine` |
| safe-fetch-worker | `src/safe-fetch-worker` | `tests/safe-fetch-worker` | `... pytest tests/safe-fetch-worker` |
| trust-layer | `src/trust-layer` | `tests/trust-layer` | `... pytest tests/trust-layer` |
| business-platform | `src/business-platform` (.NET) | `tests/business-platform.Tests` | `docker run --rm --network host -u 0:0 -e TESTCONTAINERS_RYUK_DISABLED=true -e HOME=/tmp -v /var/run/docker.sock:/var/run/docker.sock -v "$PWD":/workspace -w /workspace waooaw-platform-test-runner-dotnet:local dotnet test tests/business-platform.Tests --filter <name>` |
| postgres-init | `infrastructure/postgres/init` | `tests/pipeline/test_wc124_init_chain_lint.py` | `... pytest tests/pipeline/test_wc124_init_chain_lint.py` |
| terraform | `infrastructure/terraform/phase2` | `tests/pipeline/test_goal006_terraform_foundations.py` | `docker run --rm -v "$PWD/infrastructure/terraform/phase2":/w -w /w hashicorp/terraform:1.9.8 fmt -check -recursive modules` |

Run each Python slice in its own pytest invocation: two services share module names (`workload_identity`) and fail when mixed.
Postgres-backed Python tests need `WC134_METER_POSTGRES_ADMIN_URL` and a compose postgres
(`POSTGRES_HOST_PORT=55432 docker compose -p wc212db up -d postgres`; its init chain applies every init file).

## 3. Task routes (first files, then the slice's tests)

| Task | Start at |
|---|---|
| Skill tool loop, adapter protocol | `src/agent-adapters/runtime_contract/{adapter,tool_loop,http}.py`; DMA side `digital_marketing/{tool_loop,operation,owner_message,skill_manifest}.py`; PR side `src/professional-runtime/{tool_loop,tool_catalogue}.py`, `tool_handlers/` |
| Credit guard, estimate, reservations | `src/billing-engine/meter/{credit_guard,allowance_service,reservation_sweeper}.py`, `relationship_workspace.py` |
| Governed inference kinds, PII scrub | `src/ai-runtime/conversation_generation.py`, `pii/scrubber.py`; BP `Services/PromptLayers/` |
| Conversation layer (router, composer, planner, voice) | `src/professional-runtime/conversation_layer/` |
| Observation sources, fetch worker | `src/professional-runtime/{observation/,tool_handlers/observation.py}`, `src/safe-fetch-worker/`, BP `Services/Observation/` |
| Kill switch, prompt layer admin | BP `Controllers/{SkillKillSwitchAdminController,PromptLayerAdminController}.cs`, `Services/PlatformAccess/FounderAdminGate.cs` |
| Feature settings | `scripts/goal006_deployment_inputs.py`, `infrastructure/terraform/phase2/modules/workload/{feature-settings,main}.tf` |
| Synthetic customer testing (what to test, as whom, limits, evidence, defects) | `validation/synthetic-testing/README.md`, `instructions.v1.yaml`, `register/{customers,defects,runs}.md`; it points at the dossiers, plans and criteria and holds none of them |
| Replay fixtures | `tests/fixtures/dma-mesh/` read only through `scripts/extract_dma_mesh_fixtures.py` `load_scenario` / `load_walkthrough` |
| WC-236 (one profiling path, money recovery, stop and release, conversion, readiness, settings register) | `work-contracts/WC-236-*.md` ("Execution plan" maps work packages to requirements, with the ledger), `validation/evidence/wc236/implementation-status.md`; BP `Services/{OperationalMandateResolver,PurchaseReadiness,EmploymentEffectiveStopState}.cs`, `TrialEndHire/`, `TrialPass/`; PR `{trial_measure,trial_spend,turn_degradation}.py`, `conversation_layer/expression.py`; Billing `wallet/hold_reconciliation.py`, `trial/hire_conversion.py`; `scripts/check_admission_register.py` |

## 4. Gotchas that cost time (keep this short; add one line per new surprise)

- Init-chain SQL: first line `-- wc177-apply: update`, no BEGIN/COMMIT, `SET LOCAL ROLE`, no `RESET ROLE`, `CREATE OR REPLACE TRIGGER`.
  A plain psql run ignores `SET LOCAL ROLE`, so a file can pass the chain and fail in the update job: replay it inside
  `BEGIN; ...; COMMIT;` as well. `wbe_owner` cannot create objects in schema `business`; `bp_owner` owns the schema.
- Platform code (`src/business-platform`, `src/professional-runtime`) must not name an agent (`DMA`, `digital marketing`):
  `tests/contract/test_wc174_modes_and_boundaries.py` fails. Env keys `DMA_*` are fine in Python; BP reads `SkillEngine__*`.
- Raw SQL read with `SqlQuery` must end in `SingleOrDefaultAsync`, not `FirstOrDefaultAsync` (BP guard test).
- Anything under `src/business-platform/Controllers` that calls `FindFirstValue("participant_id")` fails a guard test: put shared helpers in `Services/`.
- DMA image copies only `runtime_contract`, `digital_marketing`, `contracts`; the PR image has neither `runtime_contract` nor `jsonschema`,
  so rules are duplicated and a test keeps both copies equal.
- Brainstorm page data are JS literals: never copy scenario text into tests. The count is 38: `tests/fixtures/dma-mesh/scenarios/` holds 38 extracted conformance scenarios and `tests/contract/test_dma_mesh_fixtures.py` requires at least 38. WC-212 R001 says 39; that sentence is stale, the contract is not edited, trust the fixtures.
- Workspace mounts are read-only in `docker compose run`: for coverage set `-e COVERAGE_FILE=/tmp/.cov`; for .NET use the writable `docker run` form in section 2.
- Never run host `python`, `pip`, `pytest`, or `sed -i`. Use Docker runners and the edit tools.
- Disk fills fast (runner images are 1 to 7 GB): when `df -h /` passes about 90%, run `docker container prune -f`, `docker image prune -f`
  and `docker builder prune -af`, and remove old `fwd-*` Demo images; keep the `waooaw-platform-test-runner-*` images. `scripts/preflight_changed.sh` and `preflight_parity.sh` default to `waooaw-platform-test-runner-full:local` (7.6 GB); if you removed it, set `WAOOAW_PREFLIGHT_PYTHON_IMAGE` to the validation Python runner instead of rebuilding.

## 5. Update duty (every run, before the last commit)

1. `scripts/run_engineering_map.sh --write` (Docker) regenerates `architecture/reference/engineering-map/`.
2. Add a task route or a gotcha line above only when you hit something that cost you more than a few searches. Keep this file under 8 KB.
3. If you implement a contract, add its number to `TRACED` in `scripts/build_engineering_map.py` so its ledger rows are traced.
4. `tests/pipeline/test_engineering_map.py` fails the build when the map is stale, a link here is dead, or this file grows past its limit.
