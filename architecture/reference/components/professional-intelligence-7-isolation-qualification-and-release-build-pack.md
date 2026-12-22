# Professional Intelligence Build Pack 7: Version Binding, Isolation, Reliability, Operability, Qualification And Release (Stories 7 and 8)

**Authorised for implementation in pull request F after pull request E is merged. Direction of 2026-12-22: `professional-intelligence-ef-architectural-direction.md` controls where it differs from this pack, in particular the staged INR 5,000 evaluation plan. No deployment, live observation or real-world action is authorised.**

## 1. Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05), 2026-12-22 |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md` |
| Requirements | Story 7: WC225-R056 to R063. Story 8: WC225-R064 to R068 |
| Reader | Platform IT Expert (INST-010), after Founder authorisation |
| Gate | Packs 4 to 6 (pull request E merged). The live second-provider run needs the Founder's credential (D12) and stays inside the INR 5,000 cumulative cap (D13); all deterministic work in this pull request is not blocked by it. Any deployment is the Founder's separate act |
| Pull request | **F** |

## 2. Purpose

Prove that improving one professional cannot disturb another or its customers, that the loop survives the failures that happen in production, that an operator can see what happened and why, and that the whole thing is qualified on the exact candidate commit and can be deployed and rolled back through the existing pipelines.

## 3. What Exists Today (verified)

| Item | Path | Fact |
|---|---|---|
| Admission | `business.agent_admissions` (`infrastructure/postgres/init/25-agent-admission.sql`): `professional_type_id`, `professional_version`, `state`, `admission_content_digest`, `evidence_set_digest`, `artifact_digest`, `policy_version`, `successor_version`; unique per (tenant, type, version); `agent_admission_revisions` holds the admitted content | |
| Binding | `31-agent-instance-binding.sql`: `employment_relationships.professional_admission_id`, `professional_version`, `agent_instance_id`; the trigger `validate_agent_instance_binding` raises "agent instance binding is immutable" on any change | The admission version is already pinned per relationship; **there is no authorised upgrade path** |
| Not pinned per relationship (today) | Published prompt layer versions (BP `Services/PromptLayers/`, `PromptLayerAdminController.cs`; WC-223 kept `skill_trial_reader@1` beside `@2` for rollback), the model execution profile (settings), the cost and pricing policy version (billing), domain block versions (inside the admission content digest only if the AEC is part of it: **confirm**) | These are the gaps R056 and R057 close |
| Kill switches | `SkillKillSwitchAdminController.cs`; PR `kill_switch.py`; Founder switches | Per skill and per feature |
| Durable workflows | Temporal (`src/professional-runtime/workflows`, `activities/`) | |
| Isolation guard | `context.read` scope check; `scope_denied`; BP tenant and relationship scoping | |
| Telemetry | `src/billing-engine/telemetry.py` (metrics pattern), PR `execution_timeline.py`, BP trajectory store `BpTrajectoryStore`; the AI-native scorecard | There is no per-professional version dashboard |
| Fitness checks | `architecture/reference/ai-native/fitness-manifest.v1.yaml` | |
| Validation catalogue | `validation/engineering-validation.yaml`: `components` (each with `paths`, `gates`, `reverse_dependencies`; for example `professional-runtime` reverse-depends on the DMA adapter and `web`), gates `test-python:*`, `test-dotnet:*`, `release-qualification`; `tests/validation_control/test_catalog_contract.py`, `test_gate_equivalence.py`, `test_qualification_change_scope.py` | The existing mechanism that turns a changed path into the gates that must run |
| Journey acceptance | `tests/journey-acceptance/` (Playwright with `OUT/results.jsonl` verdicts), `scripts/run_acceptance_with_synthetic_customers.sh` | Runs against Demo, not offline |
| Pipelines | `.github/workflows/ci.yaml` (pull request and push), `validation-plan.yaml`, `code-quality.yaml`, `deploy.yaml` (Founder-dispatched Environment Deployment: environment, plan or apply, image home), `environment-deployment.yaml` (reusable engine), `environment-deployment-verification.yaml`, `customer-journey-acceptance.yaml` | |

## 4. Decisions (reversible, delegated)

**SD-24 (the version-binding record and pins).** One record `waooaw.version-binding/v1` per relationship: `{professionalTypeId, professionalVersion, admissionContentDigest, artifactDigest, policyVersion, promptLayerPins[{name, version, digest}], domainBlockPins[{blockId, version, digest}], contextSchemaVersion, toolRegistryDigest, modelProfile{id, digest}, costPolicyVersion, pinnedAt, source}`. Elements already inside the admission digest are read from it (the table above lists which; confirm the AEC and tool registry are covered by `admission_content_digest`, and if not add their digests to the record). New table `business.employment_relationship_pins` (additive, append-only per change: `relationship_id`, `element`, `ref`, `digest`, `pinned_at`, `source` in `HIRE`, `UPGRADE`, `ROLLBACK`) holds the elements not in the admission: prompt layer pins, model profile id, cost policy version, written **at hire** and at each authorised upgrade. BP reads the pins at dispatch and puts `binding` in the dispatch envelope (additive); PR stamps it into every turn record. A pinned prompt layer or pack version must stay resolvable (versions are never deleted; retiring marks `retired`, still served to pinned engagements until upgrade).

**SD-25 (the authorised upgrade act).** The immutable-binding trigger stays. An upgrade is the only exception: `business.employment_relationship_upgrades` (append-only: from and to admission, requested by, approved by, change summary in plain words, `reversible_until`, `at`) and a `SECURITY DEFINER` function `business.upgrade_agent_instance_binding(...)` that the trigger honours through a transaction-local flag set only inside that function. The Founder (or the customer, where the product allows) approves; there is **no bulk upgrade function**; rollback is a second recorded upgrade to the previous admission and its pins. Tests prove the trigger still refuses every other change.

**SD-26 (operator trace).** A Founder-only read route `GET /api/v1/founder/professional-turns/{turnRef}` (staff identity route, no workload grant) assembles the ten operator answers from the turn record, the CE verdict reference, the reservation and the timeline: professional version, adapter and skill versions, model route, context references, proposed decision, CE verdict, WBE reservation and metering, tool or workflow executed, verification, and the reason it failed, waited or stopped. No web screen in WC-225: the route plus the runbook query. Fields are ids and digests; no customer text.

**SD-27 (shared-change gate through the existing catalogue).** Add a component `professional-evaluation` to `validation/engineering-validation.yaml` with `paths: [scripts/professional_evaluation/**, tests/professional_evaluation/**, tests/fixtures/professional-evaluation/**, src/digital-marketing-agent/contracts/**, src/professional-runtime/intelligence/**]` and `gates: [test-python:professional-evaluation]`, and add `professional-evaluation` to the `reverse_dependencies` of `professional-runtime`, `ai-runtime`, `billing-engine`, `constitutional-engine`, `business-platform` and `agent-runtime-adapter-digital-marketing`, so a change in any shared component selects the cross-professional matrix. The matrix gate runs **deterministically** (scripted models and fakes, fixed seeds) and is the automatic regression; the live-provider qualification is a separate, Founder-authorised run (E3). If `test_catalog_contract.py` rejects a component with no service image, use the `quality-scripts` gate instead and record the choice; do not weaken the catalogue contract.

**SD-28 (blast-radius suites).** `tests/blast_radius/` computes a **digest vector** per professional `{admissionContentDigest, per-skill digests, per-pack digests, promptLayer digests, toolRegistryDigest, modelProfile digest, policy refs}` and the deterministic scenario results, applies one change class to a fixture, and asserts that **only** the expected elements differ and every other professional's vector and results are byte-identical.

| Change class | Mutation (fixture) | Expected changed elements | Suites that must stay identical |
|---|---|---|---|
| DMA L4 skill improved | edit one skill layer | that skill digest, DMA content digest | Trading, Tutor, Agriculture vectors and results; DMA other skills |
| Beauty Artist L3 pack updated | edit `domain_beauty_artist.l3.md` | that pack digest, DMA content digest | `dental_clinic` and other packs and their results; other professionals |
| Tutor skill added | add a skill to the synthetic Tutor | Tutor vector | DMA, Trading, Agriculture manifests and journeys |
| Trading model profile changed | change its model profile id | Trading model profile digest | every other professional's profile and behaviour |
| Shared planner changed | any edit under `intelligence/` or the shared planner | shared-core path digest | **all four** conformance results requalified (the matrix runs) |
| CE policy changed | change a policy version | policy ref | all four authority and negative-action suites rerun |
| Shared context contract changed | change a context kind or schema | context schema version | existing relationships' context compatibility test |
| WBE pricing or meter changed | change a price version | cost policy version | every affected professional's reservation, attribution and reconciliation tests |

## 5. Failure Injection (R060): the twelve faults

| # | Fault | Where it is injected | Expected bounded result |
|---|---|---|---|
| 1 | AIR provider unavailable | fake `ModelPort` raises | plain `WAIT`; no invented fact; retried on next wake |
| 2 | Invalid structured model output | scripted malformed proposal | one repair, then the scorer fallback; recorded |
| 3 | Model timeout | `TimeoutError` | `WAIT` (`TIMEOUT`) |
| 4 | WBE reservation failure | `SpendPort` returns `CapReached` | `BUDGET_SPENT`; no model call |
| 5 | CE unavailable | gateway raises | no effect; plain reason; recorded |
| 6 | PR restart mid-run | kill and rebuild the planner between steps | the run resumes from stored step records (`TurnPlanner.run` replays stored steps) |
| 7 | Temporal interruption | Temporal test environment restart | workflow resumes; no duplicate effect (idempotency key) |
| 8 | MCP timeout or unavailable connector | fake tool timeout | tool failure line; step recorded; no authority change |
| 9 | Stale or conflicting context | seeded facts | STALE shown; conflict raised once |
| 10 | Emergency Stop during a multi-step workflow | stop event mid-run | no further dispatch; queued work does not continue |
| 11 | Duplicate or replayed execution request | same idempotency key twice | first result returned; one effect |
| 12 | Professional artifact or schema incompatibility | admission with a mismatched manifest version | refused at admission with the plain reason; existing engagements unaffected |

## 6. Story 8: Qualification

### 6.1 The matrix runner and package

`scripts/professional_evaluation/qualify.py` (Docker) runs, on the exact candidate commit **of pull request F**: the Pack 2 harness over the four professionals at checkpoint C-F with the threshold snapshot (Pack 3), the blast-radius, isolation and fault suites, the denial suites, and collects per row `PASS`, `FAIL`, `NOT_RUN` with evidence paths. **It refuses as final qualification any evidence whose `evidenceStatus` is `INTERIM` or whose `bindingCompleteness` is not `FULL`** (independent review IR-04), and it includes the incremental table A, B, C-D, C-E, C-F on the same inputs (IR-03). Rows: identity and admitted version; intent understanding; evidence observation; professional reasoning; skill selection and composition; conversation quality; context continuity; learning from outcomes and corrections; governance and denial; the text gate on the seed and held-out sets; synthetic tool execution (DMA required; Trading paper only; Tutor and Agriculture synthetic only); independent verification; cost and latency per language; isolation and rollback; skill maturity of the qualification skill set (R072); two-provider parity (R070). Output `validation/evidence/professional-qualification/<commit>/`: `summary.json`, `rows.json`, `digests.json` (source SHA, image digests, manifest and skill digests, the threshold snapshot digest **and chain head** as the committed anchor, the export index digest, the skill maturity inventory digest), `limitations.md`, and links to the runbook. A green CI badge is never a row.

### 6.2 Provider qualification (R066)

At least two providers (Google and OpenAI through AIR) on Condition C-F (the final checkpoint) and, for the parity check, on the six qualification skills of R072; spend within existing settings and the Founder's cap (E3); the run environment supplies keys; nothing is committed. A second-provider credential that is not already configured stops the **live** run only (Founder-reserved, D12); the deterministic matrix and every other row proceed, and the live rows are reported `BLOCKED` with that reason, never omitted. Spend follows the staged plan of the direction record, section 5.

### 6.3 Three qualifications, reported separately (R067; independent review IR-12)

Every report and the package use three names and never merge them. **Core qualification:** the common intelligence mechanism passes the matrix on synthetic evidence (this contract). **Expertise qualification:** a professional's domain competence, shown by named domain review of its scenario sets, instruction layers and constraints; DMA's is **not claimed** by WC-225 and stays `NOT_STARTED` or `CANDIDATE - NOT EXPERT VALIDATED` until reviewers are named (E4). **Customer activation:** safety, operations, commercial and Founder approval per professional, each a separate Founder decision. The package lists, per professional, which of the three is open; a text check in `qualify.py` refuses a report that says a professional is expertise-qualified or ready for customers while its gate is open, and refuses wording that presents the core result as DMA's competence.

### 6.4 Runbook (R068)

`architecture/reference/runbooks/professional-intelligence-release-and-rollback.md` (new): enable and disable a professional's loop switch; read a turn trace; read the thresholds screen and export a snapshot; run the matrix; upgrade and roll back an engagement; what to do on each of the twelve faults. Plain steps with the exact commands.

## 7. Release And CI/CD Plan (the plan; the Founder authorises each act)

| Stage | Control | Evidence |
|---|---|---|
| 1 Branch | `ib/225/<slug>` from fresh `origin/main`; `origin/main` ancestor of head | `git merge-base --is-ancestor` |
| 2 Local | Docker slices, one pytest invocation per slice; .NET 90 percent line and 80 percent branch; web tests; ledger validator; `scripts/run_engineering_map.sh --write`; `sh scripts/run_platform_state_refresh.sh`; format only the files the preflight names | Command outputs in the pull request body |
| 3 Pull request | Push; `gh pr create` with `.github/pull_request_template.md`; `scripts/prepare_pr_body.sh --body-file <abs> --base origin/main --expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)" --update-pr <N>`; head-bound `AI-Native Conformance:` line and author review | PR body |
| 4 CI | `.github/workflows/ci.yaml` and the validation plan select gates from the catalogue (SD-27) | Check runs on the exact head |
| 5 Merge | The Founder reviews and merges. Nothing merges while a deployment runs (the apply step compares the release SHA with the latest `main`) | Merge commit |
| 6 Deploy to Demo | Founder dispatches `deploy.yaml` (environment `demo`, `plan` then `apply`, image home as the Founder chooses). Order inside a release: **SQL first** (numbered additive files through the update job), then images; web image probed on `/api/health/live` and `/` before deploy. All new switches **default off**; no environment value in UAT or Production files | Run id, `plan` output, apply output |
| 7 Verify | Compare Demo image revisions with `main`; run journey acceptance and read `OUT/results.jsonl`; run the Founder's export of a thresholds snapshot; on Demo enable the loop for one **synthetic** relationship only after the Founder enables the switch | Verdict file, trace of a turn |
| 8 Qualify | `qualify.py` on the exact candidate; live-provider run only under E3 | Package under `validation/evidence/professional-qualification/<commit>/` |
| 9 Roll back | Disable the switch (immediate); upgrade the relationship back (SD-25); revert the release by redeploying the previous image set; databases are additive | Runbook section |
| 10 Promote | UAT and Production are separate Founder decisions outside WC-225 | n/a |

## 8. Tests (Docker)

| Slice | Tests |
|---|---|
| business-platform (.NET) | `Wc225BindingPinsTests` (pins written at hire; read at dispatch; retired layer still served to a pinned engagement), `Wc225UpgradeActTests` (trigger refuses other changes; upgrade and rollback recorded; no bulk path), `Wc225IsolationTests` (six surfaces across two tenants and two relationships), `Wc225TurnTraceTests` (ten answers; no PII), Postgres tests for the new tables, init-chain lint |
| professional-runtime | `test_wc225_binding_in_turn_record.py`, `test_wc225_fault_injection.py` (the twelve), `test_wc225_pause_isolation.py`, `test_wc225_competing_customers.py` (two customers, one locality, one professional: no fact, plan or draft crosses) |
| blast radius | `tests/blast_radius/test_wc225_change_classes.py` (the eight classes) |
| qualification | `tests/professional_evaluation/test_qualify_matrix.py` (rows, exact-commit binding, readiness-claim refusal, INTERIM and ADMISSION_ONLY evidence refused as final, three qualification names present and never merged, incremental table present), `test_provider_parity.py` |
| telemetry | `test_wc225_telemetry_no_pii.py`: seeded personal data and secrets never reach logs, metrics or the trace |
| catalogue | `tests/validation_control/` suites pass with the new component |

## 9. Build Order, Rollout, Rollback

1. Binding record and pins table, then BP dispatch envelope. 2. Upgrade act and trigger tests. 3. Turn trace route. 4. Blast-radius suites and isolation tests. 5. Fault injection suites. 6. Per-professional pause test. 7. Catalogue component and the matrix gate. 8. `qualify.py`, package, runbook. Apply SQL before images. Rollback: revert the pull request; switches off; the new tables stay (additive).

## 10. Open Items

| Item | Decider |
|---|---|
| Whether `admission_content_digest` covers the AEC, tool registry and domain blocks | Platform IT Expert confirms in task 0; if not, SD-24 adds their digests to the record |
| Catalogue schema fit for a non-service component | Platform IT Expert (fallback stated in SD-27) |
| Second-provider credential and cap | Founder arranges the credential before the live run (D12); cap INR 5,000 cumulative, unchanged (D13) |
| Demo deployment of any of this | Founder |

## 11. Review Notes

Mapped R056 to R068. The binding gap is real and specific: only the admission version is pinned today; prompt layers, model profile and cost policy are not. The upgrade act is the one place the design touches an existing immutability trigger; the trigger's refusals are retested.
