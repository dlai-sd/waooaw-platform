# WC-233 Demo deployment assessment (read-only)

**Status:** characterisation only. WC-233 implements **no** deployment change (Founder clarification, 30 December 2026). Any
optimisation below needs its own Work Contract and explicit Founder authorisation.
**Subject:** Environment Deployment run 52418988844 (`deploy.yaml`, Demo, apply, 29 December 2026, success, 44 min 49 s).
**Method:** GitHub Actions job and step timestamps and the `Apply demo` job log, read through the API with a read-only token.
Nothing was dispatched, changed or re-run. One run is one observation; the six earlier runs below show the spread.

## 1. Where the 44 min 49 s went

| Stage (job) | Seconds | Share |
|---|---|---|
| authorize, resolve-environment | 20 | 1% |
| start-broker | 201 | 7% |
| **Apply demo** | **2227** | **83%** |
| cleanup-private | 169 | 6% |
| verify | 135 | 5% |
| publish-url | 2 | 0% |

Earlier `deploy.yaml` runs (wall clock, API): 26, 30, 30, 31 (failed), 32, 45, 45 minutes; the 29 December run is at the slow end.

## 2. The 37-minute Apply step: largest sub-steps (25 steps total 2010 s, 90% of the job)

| Seconds | Step | Nature |
|---|---|---|
| 234 | Run vendor schema migrations against private PostgreSQL | data migration |
| 215 | Activate Demo WhatsApp under the standing Founder policy | provider operation |
| 168 | Qualify exact Temporal startup through PgBouncer | qualification |
| 104 | Terraform workload plan | plan |
| 104 | Issue workload credentials and prove Business Platform uses them | credentials |
| 100 | Open bounded WC-124 schema reconciliation authority | database authority |
| 91 | Run WC-124 database provisioner | database |
| 86 / 83 | Apply / plan application activation | Container Apps |
| 84 | Retire obsolete Demo revisions after healthy activation | revisions |
| 75 | Terraform dormant workload and migration dependency apply | Terraform |
| 72 / 62 / 51 | Wait for revisions ready, runtime dependency revisions, activate runtime dependencies | readiness |
| 69 / 46 / 24 | Finalize and remove WC-124 authority, delete provisioner | database authority |
| 66 / 66 | Foundation plan; quiesce Demo consumers before database reset | plan, reset |

Terraform plans recorded in the log: foundation `1 to add` then `1 to destroy` (a temporary PostgreSQL administrator bootstrap, created
and removed within the run); workload `25 to change`, `5 to change` and later `21 to change`; one `No changes` for a plan that matched.

## 3. Evidence on the Founder's question: unnecessary reconciliation, transfer or revisions

| Observation | Evidence | Reading |
|---|---|---|
| **Every one of the seven services changed image in the same run** | The workload plan shows `image = ...@sha256:<old> -> ...@sha256:<new>` for all seven members and for the Billing, Constitutional Engine and other migration or verification jobs | Each `main` CI run republishes all seven images (WC-233 F06), so every release carries seven new digests even when a service's inputs did not change. Container Apps then receive seven new revisions and the dependent jobs update as well |
| 25 plus 5 plus 21 in-place changes across the run | `Plan: 0 to add, 25 to change`, `5 to change`, `21 to change` | Mostly image and revision updates on Container Apps and Container Apps Jobs; the same resources are planned more than once in one run (plan, activation, later activation) |
| Temporary resources created and destroyed | Foundation `1 to add` then `1 to destroy` | By design (bootstrap authority); about 2.5 minutes of Terraform each way. Not an inefficiency of the release |
| Image transfer | Container App images read `acrwaooawdemo2ed118.azurecr.io/dlai-sd/<service>@sha256:...` | Images are pulled from Azure Container Registry; the mirror step is in the engine, not in the Apply log. Whether unchanged digests are re-mirrored was **not** measured here |
| Revision retirement | `Retire obsolete Demo revisions after healthy activation` 84 s | Cleanup of the previous revisions created by the seven image changes |

**Finding:** the strongest upstream cause is the one WC-233 already addresses on the CI side. If an unchanged service kept its previously
attested digest in the manifest (S06, verified carry-forward), the Apply step would see no image change for it. WC-233 does not change
`deploy.yaml` or the engine to benefit from this, and it does not claim a deployment saving; it only makes the manifest honest about
which members changed. The deployment-side effect must be measured in a separate Work Contract.

## 4. Optimisation opportunities for a separate Work Contract (not implemented)

| Id | Opportunity | Expected effect | Risk and authority needed |
|---|---|---|---|
| DO1 | Skip image, revision and activation work for members whose digest is unchanged since the last deployed release | Removes the per-service revision, wait and retire cycle for unchanged members | Changes lifecycle behaviour; needs deployment-engine work, rollback proof, Founder authorisation |
| DO2 | Plan each resource once per run instead of foundation, workload, activation and later plans | Up to several minutes of Terraform plan time (about 104 s, 83 s, 66 s observed) | Touches Terraform sequencing; blast radius is environment state |
| DO3 | Overlap independent readiness waits (Temporal 168 s, revisions 72 s, runtime dependencies 62 s) | Wall-clock reduction without fewer checks | Ordering controls exist for safety; needs proof of independence |
| DO4 | Run the WhatsApp activation (215 s) outside the image-release critical path when no provider change is requested | About 3.5 minutes | Provider authority is a separate Founder-controlled policy |
| DO5 | Reduce vendor migration (234 s) and database provisioning (91 s + 100 s + 69 s) when the planner reports no schema change | Up to about 8 minutes | Data integrity; the engine already chooses reuse, update or full |
| DO6 | Instrument per-step timing in the run summary so every deployment is measured the same way | Makes regressions visible | Read-only addition, but it edits the protected engine, so it also needs authorisation |

Not recommended without evidence: larger runners (no spend authorised, and the time is mostly waiting on Azure and PostgreSQL), and removing
verification or qualification steps.

## 5. Protected boundary recorded by WC-233

`validation/evidence/wc233/protected-deployment-boundary.json` records the SHA-256 of `deploy.yaml`
(`34d4cabe95d7c3a47d17b8dae815471f45de2a3ec52f074f0d9e21c9904dc76d`) and digests of the deployment engine
(`environment-deployment.yaml`), the verification and lifecycle workflows, `scripts/goal006_*` and `infrastructure/`.
`scripts/ci_metrics/protected_boundary.py verify` must pass at every work package and at closure.

## 6. Consolidated evidence for the separate deployment transformation (all read-only, from run 52418988844)

Sources: job and step timestamps from the Actions API, the `Apply demo` job log (job 162151675519), the engine
`.github/workflows/environment-deployment.yaml` and `deploy.yaml` at `fd68585bb`, and the release manifests of the last six
successful `main` CI runs (downloaded as artifacts). No deployment was triggered.

### 6.1 Complete timing: the 25 steps that make up 90% of Apply demo (2010 of 2227 s)

| # | Seconds | Step | Cause category |
|---|---|---|---|
| 1 | 234 | Run vendor schema migrations against private PostgreSQL | database path (6.3) |
| 2 | 215 | Activate Demo WhatsApp under the standing Founder policy | provider policy (6.5) |
| 3 | 168 | Qualify exact Temporal startup through PgBouncer | database path (6.4) |
| 4 | 104 | Terraform workload plan | Terraform (6.7) |
| 5 | 104 | Issue workload credentials and prove Business Platform uses them | credentials |
| 6 | 100 | Open bounded WC-124 schema reconciliation authority | database path |
| 7 | 91 | Run WC-124 database provisioner | database path |
| 8 | 86 | Apply application activation | image and revision (6.8) |
| 9 | 84 | Retire obsolete Demo revisions after healthy activation | image and revision |
| 10 | 83 | Plan application activation after migration | Terraform |
| 11 | 75 | Terraform dormant workload and migration dependency apply | Terraform |
| 12 | 72 | Require every activated Container Apps revision to become ready | image and revision |
| 13 | 69 | Finalize WC-124 PostgreSQL authority handoff | database path |
| 14 | 66 | Terraform foundation plan | Terraform |
| 15 | 66 | Quiesce Demo consumers before database reset | database path |
| 16 | 62 | Require runtime dependency revisions before application activation | image and revision |
| 17 | 62 | Preflight PgBouncer from private ACA environment | database path |
| 18 | 51 | Activate runtime dependencies before application revisions | image and revision |
| 19 | 48 | Resume PgBouncer before migration preflight | database path |
| 20 | 46 | Remove WC-124 Entra bootstrap authority | database path |
| 21 | 37 | Run additive Billing authority migration through PgBouncer | database path |
| 22 | 24 | Delete WC-124 database provisioner | database path |
| 23 | 23 | Check credential inventory | credentials |
| 24 | 21 | Exclude old Demo dispatch replicas before candidate activation | image and revision |
| 25 | 19 | Reclaim PostgreSQL connection budget before vendor migrations | database path |

By category (seconds of the 2010): database path 1 + 3 + 6 + 7 + 13 + 15 + 17 + 19 + 20 + 21 + 22 + 25 = 234 + 168 + 100 + 91 + 69 + 66 + 62 + 48 + 46 + 37 + 24 + 19 = **964 s (48%)**; Terraform 104 + 83 + 75 + 66 = **328 s (16%)**; image and revision 86 + 84 + 72 + 62 + 51 + 21 = **376 s (19%)**; provider policy 215 s (11%); credentials 127 s (6%).

### 6.2 Image digest changes and the resulting revisions

| Evidence | Finding |
|---|---|
| Manifests of six successful `main` CI runs | Every one of the seven members has a different digest in every release. Releases `eef75e34d` and `c9dc12340` differ by **no change under `src/`, `web/`, `infrastructure/postgres`, the Dockerfiles or `.github`** (only evidence, evaluation scripts, architecture documents and work contracts), and all seven digests still differ |
| Cause 1 (proven from `ci.yaml`) | The publish step stamps commit-specific labels on every image: `org.waooaw.spec_version=<commit sha>`, `org.waooaw.build_date=<run id>`, `org.opencontainers.image.revision=<commit sha>`. A label is part of the image configuration, so a new commit changes the image digest even when nothing in the image changed |
| Cause 2 (build behaviour) | `provenance: mode=max` and `sbom: true` add attestation manifests to the image index, each carrying build time and invocation data. BuildKit also records a build-time `created`. Both change the index digest on every build |
| Cause 3 (security freshness by design) | The runtime stages run `apt-get upgrade` or `apk upgrade` keyed on `SECURITY_REFRESH` (daily). An unchanged component built on a different day can legitimately differ. This is a control to preserve, not remove |
| Cause 4 (policy) | `main` always rebuilds all seven (`publish` job matrix) unless the optional promotion variable is `on`, which on the 30 December PR run was off in effect |
| Consumers of the labels | None in code or tests (search of `scripts/`, `src/`, `tests/`, `.github`); one human instruction, `architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md` line 104 ("compare Demo image revisions with `main`"), which the manifest `source_commit` already satisfies |
| Effect on Container Apps | The workload plan of 29 December lists an `image` change for all seven members plus Billing and Constitutional Engine job images, 25 in-place changes in the first workload plan, 5 in the activation plan and 21 in the final plan. Latest revisions after the run: Business Platform `--0000345`, Billing `--0000175`, Professional Runtime `--0000186`, Web `--0000200`, AI Runtime `--0000164`, Constitutional Engine `--0000160`, DMA `--0000130` |
| What this does **not** show | The deployment time saved if unchanged members kept their digest. That is not claimed until measured; WC-233 will record the revision names before and after the authorised closing Demo qualification |

### 6.3 Database path selection and why vendor migrations ran

The engine step `database-chain` read `DATABASE_PATH=auto` and decided `{"path": "full", "reuse": false}`. Recorded reason: *new init files cannot use
the update path*: `99zzzzzzzz-wc229-08-lesson-claims-cause.sql`, `99zzzzzzzz-wc229-09-shared-cost-period.sql`,
`99zzzzzzzz-wc230-05-suspension-reporting.sql`, `99zzzzzzzz-wc231-02-lesson-payload-store-erasure-and-consent-gate.sql` and
`99zzzzzzzz-wc231-03-match-identity-and-reconciliation-chain.sql`, flagged `add-constraint-without-do-guard` and
`statement-without-set-local-role` (8 findings across the five files). The vendor plan then recorded `vendor_reuse: false`, reason *the database chain ran in
full or no record exists*. Every vendor migration and Temporal qualification step is conditioned on `vendor_reuse != 'true'`
(engine lines 2992, 3198, 3268, 3505, 3513, 3936). **Root cause is repository-side (the five init SQL files do not satisfy the update-path
guards), not Azure.** Once a full run records the chain in `demo/wc143-database-chain-record.json`, a later run can choose the update or reuse path,
which is consistent with, but not proven by, the 30 to 32 minute runs of 20 to 24 December against the 44 to 45 minute runs of 19 and 29 December. Those SQL files and
the engine are protected paths for WC-233: any fix belongs to the separate deployment Work Contract.

### 6.4 Why Temporal startup qualification ran (168 s)

The engine step `Qualify exact Temporal startup through PgBouncer` runs `if: inputs.apply && inputs.environment == 'demo' && vendor_reuse != 'true'`
(engine line 3512 and 3513). It ran because the vendor migrations ran (6.3), to prove the exact Temporal image starts against the migrated schema through
PgBouncer. It is skipped when vendor reuse is proven. Cause: database path, not image change.

### 6.5 WhatsApp activation (215 s) and the standing policy

`scripts/wc134_demo_whatsapp_autopilot.py run` executes under `release/wc134/demo-whatsapp-activation-policy.json` (Founder-merged standing policy, engine
lines 4179 to 4196: step timeout 25 minutes, activates, checks and stops again if any check fails). Evidence: step 01:19:07 to 01:22:42; result
`{"status": "ACTIVE", ...}` with a window starting 01:19:00Z. **Not measured:** the sub-phase breakdown, because the script logs only its start and its
final JSON. Instrumenting it is opportunity DO6 and is a protected-file change. Applies to Demo apply only; independent of image digests.

### 6.6 Foundation cache

Step `Resolve foundation cache` took 12 s. The engine fingerprints the foundation inputs, downloads `demo/foundation-cache.json`, validates the
fingerprint and the live resources (resource group, Container App environment, Key Vault, deployment identity, private endpoint and DNS record). Later steps
carry `CACHE_HIT: true`: **hit, verified.** A hit still ran a 66 s foundation plan and a temporary PostgreSQL administrator create (1 to add) and destroy
(1 to destroy), about 2.5 minutes in total.

### 6.7 Terraform planning and application

| Item | Seconds |
|---|---|
| Foundation plan | 66 |
| Foundation apply, temporary administrator (1 add, then 1 destroy) | about 80 and 28 (plan 1 to add at 00:49:48, apply complete 00:51:09; plan 1 to destroy 00:55:38, apply complete 00:56:06) |
| Workload plan | 104 |
| Dormant workload and migration dependency apply | 75 |
| Application activation plan and apply | 83 and 86 |
| Plans per run | five distinct `Plan:` results (1 add, 1 destroy, 25 change, 5 change, 21 change) plus one `No changes` |

### 6.8 Private broker, runner and cleanup

| Job and step | Seconds |
|---|---|
| `start-broker`: Start private signing broker | 98 |
| `start-broker`: mirror release images to ACR | 43 |
| `start-broker`: verify tuple and GitHub attestation | 22 |
| `start-broker`: install pinned Azure CLI extensions | 20 |
| `start-broker` job total | 201 |
| `cleanup-private`: Start private cleanup broker | 119 |
| `cleanup-private`: install pinned Azure CLI extensions | 25 |
| `cleanup-private`: verify zero active private executions | 9 |
| `cleanup-private` job total | 169 |
| `verify`: independent deployment verification | 115 (job 135) |

### 6.9 Opportunities DO1 to DO6 with references and evidence

| Id | Opportunity | Repository reference | Supporting evidence |
|---|---|---|---|
| DO1 | Keep unchanged members' digests so no image or revision work is planned for them | `ci.yaml` `publish` job and labels (lines 285 to 368); engine workload plan | 6.2: seven image changes with no source change between two releases; 376 s image and revision category |
| DO2 | Reduce repeated plans per run | engine Terraform steps (foundation, workload, activation) | 6.7: five distinct plans |
| DO3 | Overlap independent readiness waits | engine readiness steps | 6.1 rows 12, 16, 18 (72, 62, 51 s) |
| DO4 | Run the WhatsApp activation off the image-release path when no provider change is requested | engine lines 4179 to 4196; `scripts/wc134_demo_whatsapp_autopilot.py` | 6.5: 215 s (11% of the 2010 s) |
| DO5 | Make the update or reuse path available by correcting the five init SQL files so the guards pass (section 8), and wire the init-chain ratchet | `infrastructure/postgres/init/99zzzzzzzz-wc229-08`, `wc229-09`, `wc230-05`, `wc231-02`, `wc231-03`; `scripts/wc124_init_chain_lint.py`; `scripts/wc143_database_chain_record.py`; `tests/pipeline/test_wc124_init_chain_lint.py` | 6.3, 6.4 and section 7: the `full` path put 964 s of step time in the database category, of which at most 678 to 817 s is avoidable on a reuse path (not 48%) |
| DO6 | Per-step timing in a run summary, including the WhatsApp autopilot phases and the private broker phases | engine; `scripts/wc134_demo_whatsapp_autopilot.py` | 6.5 and 6.8: only start and end are logged |

DO5 is the largest and the cheapest to reason about; it needs no Azure change and does not weaken any guard. All of DO1 to DO6 touch protected paths, so none is implemented here.

### 6.10 Existing deployment optimisation work contracts and outstanding obligations (status as recorded in each file)

| Work Contract | Subject | Recorded status |
|---|---|---|
| WC-124 | Demo and UAT persistent-state lifecycle | `IMPLEMENTATION_AUTHORIZED` |
| WC-127 | ACR image home and in-region mirroring | no `Status` row in the file; the mirror step is live in `ci.yaml` and the engine |
| WC-134 | WhatsApp Demo rollout and standing activation policy | repository implementation qualified; public and live acceptance not complete |
| WC-140, WC-142, WC-143, WC-145, WC-146 | Demo deployment-time reduction phases 1 to 3, database-chain evidence reuse, CI layer-cache reuse | implemented, Founder review pending as written |
| WC-141 | **Digest-gated reuse of PR validation on merge** (reuse of gate results, not images) | scoped only, implementation not started (PR #609). Its requirements `WC141-R001` to `R007` are the design that WC-233 D3 package implements, by reference. Its decision table explicitly leaves "image retag instead of rebuild" to a separate Work Contract, which is S06 of WC-233 |
| WC-177 | Deployment time and database update path | recorded as "groomed and verified locally, awaiting Founder review, implementation not started", but **implemented and merged**: PRs #660 (contract), #661 (update path), #662, #664, #666. The vendor-plan and update-path code is live in the engine (6.3). The recorded status is stale |

Reconciliation record and proposed status corrections: `validation/evidence/wc233/wc141-wc177-reconciliation.md`.

## 7. Reconciliation of the 964 seconds with the 37-minute Apply step

| Base | Seconds | 964 s as a share |
|---|---|---|
| The 25 listed steps | 2010 | 48% |
| The whole `Apply demo` job | 2227 (37 min 7 s) | 43% |
| The whole run | 2689 (44 min 49 s) | 36% |
| Remaining 217 s of Apply | steps shorter than 19 s | not categorised |

The 964 s is the time of the database-category steps, **not** the time a better path would save. Each step carries its own run condition in the engine:

| Condition (engine `if:`) | Steps | Seconds | Avoidable by a reuse path |
|---|---|---|---|
| `vendor_reuse != 'true'` | vendor migrations 234, Temporal qualification 168, connection budget reclaim 19 | 421 | yes, when the vendor digest is proven unchanged |
| `database-chain reuse != 'true'` (and for the first, schema reconciliation required) | open reconciliation authority 100, database provisioner 91, quiesce consumers 66 | 257 | yes, when the chain is reused |
| Tied to authority transitions (`handoff_required` or `revocation_required`, always-run cleanup) | finalize handoff 69, remove bootstrap authority 46, delete provisioner 24 | 139 | only if the authority was never opened |
| Unconditional on Demo and UAT apply | PgBouncer preflight 62, resume PgBouncer 48, additive Billing migration 37 | 147 | no |

**Upper bound of avoidable time: 421 + 257 = 678 s, up to 817 s with the authority steps (30% to 37% of Apply; 25% to 30% of the run).** The 48% figure is a share of
categorised step time, not an achievable saving. A saving must be measured on a run that takes the reuse or update path.

## 8. The five SQL files: precise guard failures and their nature

The engine reason string comes from `scripts/wc143_database_chain_record.py`, which applies `scripts/wc124_init_chain_lint.py` (the idempotent standard, plus the update-class rules for
files whose first line is `-- wc177-apply: update`). All five files declare that header. Re-running the lint in Docker reproduces the engine's findings exactly:

| File (added in commit `9993a98be`, 28 December) | Line | Rule | The statement and the reason it fails |
|---|---|---|---|
| `99zzzzzzzz-wc229-08-lesson-claims-cause.sql` | 10 | `add-constraint-without-do-guard` | `ALTER TABLE ... ADD CONSTRAINT ledger_lesson_assertions_assertion_check CHECK (...)` is preceded by `DROP CONSTRAINT IF EXISTS` of the **same name in a separate statement** (line 9) |
| `99zzzzzzzz-wc229-09-shared-cost-period.sql` | 13 | `add-constraint-without-do-guard` | same pattern for `shared_cost_events_period_check` (drop on line 12, add on line 13) |
| `99zzzzzzzz-wc230-05-suspension-reporting.sql` | 15 | `add-constraint-without-do-guard` | same pattern for `platform_suspension_events_event_check` (drop on line 14) |
| `99zzzzzzzz-wc231-02-lesson-payload-store-erasure-and-consent-gate.sql` | 11, 12, 124, 125 | `statement-without-set-local-role` | `GRANT USAGE, CREATE ON SCHEMA payload_store TO bp_owner` and `GRANT USAGE ON SCHEMA payload_store TO business_app` run before `SET LOCAL ROLE`; two `GRANT ... TO business_app` run after `RESET ROLE` |
| `99zzzzzzzz-wc231-03-match-identity-and-reconciliation-chain.sql` | 215 | `statement-without-set-local-role` | one `GRANT SELECT, INSERT ON business.ledger_* ... TO business_app` runs after `RESET ROLE` |

**Classification: unintended migration-authoring defects, not legitimate incompatible migrations.**

| Files | Evidence | Why the guard is right and the file is wrong |
|---|---|---|
| wc229-08, wc229-09, wc230-05 | Each file runs inside one transaction (the update job wraps it) and the `DROP CONSTRAINT IF EXISTS` immediately precedes the `ADD CONSTRAINT` of the same name, so the effect **is** repeatable. The lint accepts the pair only when both appear in **one** `ALTER TABLE` statement (`scripts/wc124_init_chain_lint.py`, `added - dropped` within one statement) | The files are semantically idempotent but written in the two-statement form the standard does not accept. They are compliant in intent, non-conforming in form. The form the lint accepts is `ALTER TABLE t DROP CONSTRAINT IF EXISTS c, ADD CONSTRAINT c CHECK (...)` |
| wc231-02 lines 11, 12, 124, 125; wc231-03 line 215 | The update job runs as a login role that holds `bp_owner` and `wbe_owner` **without a default role** (docstring of `update_rule_findings`), so a statement outside `SET LOCAL ROLE` runs with no owner rights. `payload_store` is owned by `bp_owner` (`infrastructure/postgres/init/60-wc124-principal-handoff.sql` line 39) and the `ledger_*` tables are created under `bp_owner`, so each `GRANT` is within the owner's rights **if** it runs under `SET LOCAL ROLE bp_owner`. `GRANT USAGE, CREATE ON SCHEMA payload_store TO bp_owner` is redundant: an owner already holds those rights | A grant outside the owner role would be refused on the update path at run time (permission denied), so the guard prevents a failure rather than a style issue. The same statements succeed on the full path because the provisioner has wider rights, which is why the files "worked" before |

The guards are correct and must not be weakened. The corrections that satisfy them without changing the migrations' effect are: merge each drop and add into one `ALTER TABLE` statement (three
files); move the four-plus-one `GRANT` statements inside the `SET LOCAL ROLE bp_owner` scope and drop the redundant grant to `bp_owner` (two files). **Not applied here:** these files are under
`infrastructure/`, a protected path, and editing an applied init file changes its recorded digest (`test_wc124_init_chain_lint.py` header comment), so the correction and its Demo effect belong
to the separate deployment Work Contract.

### 8.1 Why this was not caught: a CI wiring gap

`tests/pipeline/test_wc124_init_chain_lint.py::test_repository_init_chain_meets_the_idempotent_authoring_standard` is a ratchet: it fails on any finding that is not in `KNOWN_FINDINGS`, and
its header says "every new init file must be clean". **On `main` at `fd68585bb` that test fails** (reproduced in Docker: 5 new findings, exactly the five files above). It did not block PR #769
because the hosted catalog runs only the pipeline tests that a gate names explicitly (151 files in `tests/pipeline`; the init-chain test is named by no gate, only by the engineering map and the
office card). The same gap would leave WC-233's own new tests unexecuted in CI; WC-233 wires them into a catalog gate (contract S09, R034). Wiring the init-chain ratchet is deferred to the deployment
Work Contract together with the SQL correction, because wiring it alone would fail `main` CI.

Outstanding obligation for the separate Work Contract: correct the five files, wire the ratchet, correct the WC-141 and WC-177 records, and measure the update path before claiming any saving.
