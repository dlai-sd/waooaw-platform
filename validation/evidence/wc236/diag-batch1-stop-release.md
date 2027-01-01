# WC-236 diagnostic batch 1: emergency stop during inference, then release

> **Status (WC236-R019 implemented):** the tests named below were converted to assertions of the desired behaviour and renamed `R019_...` / `test_r019_...`. The tables
> record the diagnostic finding against the unchanged implementation and are kept as evidence. Behaviour now: the effective stop state is the newest version of
> `business.employment_effective_stop_states` (init `99zzzzzzzz-wc236-01-effective-stop-state.sql`, append-only), read by every consumer; a release appends RELEASED, clears
> `StoppedAt` and restores dispatch without re-authorising halted work; a repeated stop re-arms the latch and appends STOPPED; a release authority is single-use; a stop before
> dispatch releases the AIR reservation and is reported to the caller (`executionOccurred`) so the trial hold is released at zero, a stop after dispatch stays unknown for
> reconciliation; the trial planner and employed turn read `STOP_STATE` live; the emergency-stop router sets the adapter barrier. CE with no Temporal client still reports in-flight
> sessions PENDING (truthful) and never blocks the database fence. Residual: the interval from the WhatsApp adapter's last fence check to the provider response.
>
> **WhatsApp stop boundary (what a stop can and cannot guarantee).** Closed in our code: the dispatch decision (`BeginDispatchAsync`) reads the effective stop and records
> DISPATCHING in one transaction under the relationship's dispatch lock (the lock a stop takes), so a stop either commits first (the row is BLOCKED `SUPPRESSED_BY_STOP`, never
> sent) or finds DISPATCHING already recorded; a stop also suppresses every PENDING row at once; the adapter re-checks before the provider call and a stop seen there is
> NOT_SENT (suppressed), not UNKNOWN; the result is recorded after a re-read of the effective stop, so an answer arriving after a stop is recorded truthfully and never triggers a
> retry or resend. Not closable by any code of ours: a message whose provider call had begun before the stop (including the interval from the last check to the provider's
> response) is already with Meta; it cannot be recalled and may still be delivered after the stop. Such a row is reported apart (`AlreadyDispatching`, `UncertainAtProvider` in the stop
> outbox report; signal `DISPATCHED_BEFORE_STOP`), stays UNRESOLVED, and is resolved only by `ReconcileAsync` from the provider's own status evidence under its original outbox identity:
> there is no resend after a stop, and no resend of an uncertain send.
>
> **Migration `99zzzzzzzz-wc236-01-effective-stop-state.sql`: prerequisites, compatibility, rollback.**
> - *Prerequisites:* runs as `bp_owner` (update class) after 36 (latch table), 82 (latch grants), 85 (fence table, `lock_employment_dispatch`, key function, the latch trigger it replaces) and 87
>   (business_app grants); needs `bp_owner` CREATE on schema `business` (98) and SELECT on `business.employment_relationships` and `business.relationship_emergency_stop_latches`
>   (ownership/grants per the WC-124 principals; the diag fixtures grant it explicitly), and the runtime logins `business_app`, `constitutional_app`, `ai_runtime_app`. Apply it BEFORE the CE, BP and AIR
>   deploys that read or write the record. Idempotent.
> - *Mutation authority:* `record_employment_stop_state` (EXECUTE: `business_app`, `constitutional_app`, `bp_owner`) needs the tenant setting to equal the tenant argument, the relationship to exist for that
>   tenant, and for STOPPED the relationship's latch (authority = latch id or a re-arm of it; the CE login alone may stop without a latch, and for a contract that is no relationship of the tenant it
>   writes nothing); for RELEASED the latch must be EVIDENCE_CONFIRMED with evidence id equal to the origin authority (the CURRENT stop's evidence), unused and not stale. The ordered append
>   (`append_employment_stop_state`) and the table are closed to every login. Residual, shared with every RLS table: the tenant setting is set by the connection, so a fully compromised service
>   login could assert its own tenant; it cannot act on another tenant's rows without that tenant's latch evidence.
> - *Compatibility:* new code against an OLD database: the BP/AIR/CE reads of the record fail with "relation does not exist", which refuses the operation (fail closed: the stop read is an error, so
>   the planner stops and dispatch is refused) except `LatchIsCurrentAsync`, which treats a missing table as "latch current" (stopped stays stopped); the dispatch lock step skips silently when the lock function is
>   missing. Old CE/BP against the NEW database: they never write versions, so a release leaves old readers unaffected and a stop after a release by an OLD service is not versioned: deploy CE/BP
>   together after the migration; until then a legacy fence row with no version is a stop, and a relationship released under the new code is read as released only by new readers.
> - *Rollback:* do not drop the additive table or functions; leave them. To fall back, redeploy the previous service images (they read only the fence row and the latch); a relationship whose latest version is
>   RELEASED would then read as stopped again (the fence row still exists), which is fail-closed, and can be re-released after re-deploying the new code. No data migration is undone.

Scope: characterisation tests against the UNCHANGED implementation (src/ and infrastructure/ at origin/main b2c9970d3; no product change).
Each test asserts the actual behaviour and carries its PREDICTION and INVARIANT in a comment. Predictions come from
`architecture/reference/as-implemented-reference-architecture.md` sections 8 and 12.5. Interpretation rules applied: missing interruption is not
a completed stop; reservation expiry is not proof of non-consumption; a reserved amount is not actual cost.

## Headline: predictions disproved or qualified

| # | Prediction | Result |
|---|-----------|--------|
| 1 | WhatsApp: a stop after `BeginDispatchAsync` still sends (no re-check) | **DISPROVED IN PART** (source level). The provider adapter re-checks the latch three times after BeginDispatch and before the HTTP send. Only the interval from the last check to the HTTP response is unfenced. The worker itself has no check. Not run (harness too heavy). |
| 2 | CE without a Temporal client makes a stop "pending" | **Qualified**: only when executions are in flight. With none, the stop completes (CE and BP tests). |
| 3 | Release only changes relationship state; fence persists | Confirmed, and stronger: `StoppedAt` also persists, so BP ingestion refuses on a third indicator. Restoration of authority does not restore dispatch. |
| 4 | Release from the pending-stop state | **New fact**: Active -> Paused with the release flag set is accepted as an ordinary transition (no stop evidence checked); relationship is then Active again with the latch still LATCHED. |
| Others (S1 pending/503, S3, S4, S5) | Confirmed as predicted | see tables |

## Tables

Reproducible commands are in the last section. Test ids are short names; the class is given once.

### S1 Stop with in-flight executions and no Temporal client

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| CE response, null client, in-flight | returns success with all sessions in PendingSessions, evidence row written | as predicted; call does not throw; `TemporalSignalledAt` null | none (evidence-first holds) | ConstitutionalEngineService.cs:1033, 1073-1082 | CE `Wc236DiagEmergencyStopTemporalTests.S1_WithNoTemporalClientEveryInFlightSessionIsReportedPending...` |
| CE null client, nothing in flight | (refinement) nothing pending | empty PendingSessions; BP may confirm | none; the defect is invisible until an execution exists | same | CE `S1_WithNoTemporalClientAndNoInFlightExecutions...`; BP `S1_NoTemporalButNothingInFlight_TheStopCompletes` |
| CE registers no Temporal client | Program.cs has none | confirmed (no "temporal" in Program.cs) | none | constitutional-engine/Program.cs | CE `S1_TheConstitutionalEngineProgramRegistersNoTemporalClient` |
| CE with working client | signalled, none pending | confirmed; NotFound workflow tolerated (not pending), other failure pending | "signalled or absent" is not "halted" (an absent workflow counts as handled) | ConstitutionalEngineService.cs:1036-1072 | CE `S1_WithAWorkingTemporalStub...`, `S1_ATemporalSignalFailure...` |
| BP gateway mapping | PendingSessions -> RpcException Unavailable | confirmed | none | RelationshipEmergencyStopService.cs:61-66 | BP `S1_NoTemporalWithAnInFlightExecution_...` |
| BP service outcome | EmergencyStopReconciliationPendingException; HTTP 503 | confirmed: exception thrown, signal `EMERGENCY_STOP/EVIDENCE_RECONCILIATION_PENDING` stored; controller has a generic catch to 503 and no dedicated mapping | completion missing, not a success | service :251-258; controller :874-915 | BP `S1_NoTemporal...`, `S5_TheControllerMapsEveryStopFailure...` |
| Final states (real Postgres) | latch LATCHED, relationship Active, dispatch-stop row present | confirmed; a retry is pending again (2 CE calls); still Active | relationship can never reach StoppedEmergency while CE has no client and work is in flight; customer protected by the fence anyway | trigger in init/85 | BP `S1_NoTemporal...` |
| With a working stub | stop completes | confirmed; a pending stop reconciles on retry using the original latch and correlation id | none | service :175-200, :284 | BP `S1_AWorkingTemporalClient...` |

### S2 Release

| Item | Predicted | ACTUAL | Invariant | Source | Test |
|------|-----------|--------|-----------|--------|------|
| Release after completed stop | Active/Paused, evidence recorded | confirmed (`RELEASE_EMERGENCY_STOP` evidence, state Active) | none | EmploymentRelationshipService.cs:898-958, 1158-1185 | BP `S2_AfterACompletedStopAndAValidRelease_...` |
| BP fence after release | still refuses | `IsLatchedAsync` true; `ThrowIfLatchedAsync` throws; latch EVIDENCE_CONFIRMED; `StoppedAt` still set | **Release does not restore authority**: a released Active relationship cannot dispatch | ConversationStopFence.cs:13-42; EmploymentRelationshipService.cs:953-956 | same |
| Ingestion after release | refuses | refuses on three independent indicators (latch, StoppedAt, dispatch-stop row); checked by indicator, not by running ingestion | same | ConversationRuntimeEventIngestion.cs:157-172, 235 | same |
| AIR store after release | refuses | confirmed for every store call (claim, lookup, begin_dispatch, save) against real Postgres and the real script | same | conversation_generation_store.py:22-31 | AIR `test_s2_air_store_refuses_every_entry_...` |
| CE ValidateAction | refuses | same row, plain SELECT, no lock; by source only (CE tests have no Postgres) | same; read is unlocked | ConstitutionalEngineService.cs:430-445 | BP `S2_ConstitutionalEngineValidateActionReadsTheSameRow...` |
| Clearing the fence | no runtime role can UPDATE/DELETE the dispatch-stop row | confirmed: SQLSTATE 42501 for ai_runtime_app, constitutional_app, bp_owner, business_app; **table owner `ce_owner` holds DELETE/UPDATE**; no src file deletes/updates the table | fence can be cleared only by hand by the owner/migration principal | init/85 (grants) | BP `S2_TheAirLoginSeesTheStopRow...` |
| Latch states | only LATCHED and EVIDENCE_CONFIRMED | confirmed (CHECK; no RELEASED state; business_app no DELETE, column-limited UPDATE) | none | init/36, 82 | same |
| Stop retry after release | rejected as evidence reuse | confirmed `ConstitutionalActionDeniedException` | none; a second real emergency after a release cannot be stopped through this path | service :175-190; relationship service :1085-1100 | BP `S2_AfterACompleted...` |
| Release when never StoppedEmergency (S1 case) | refused or ordinary | Active->Active: IllegalRelationshipTransitionException. Active->Paused (+ release flag) and Paused->Active: **accepted as ordinary transitions** (`TRANSITION_EMPLOYMENT_RELATIONSHIP`); latch stays LATCHED; fence stays | relationship lifecycle is not gated by a pending stop | EmploymentRelationshipService.cs:877-880, 898-920 | BP `S2_ReleaseOfARelationshipThatNeverReached...` |

### S3 AIR: stop during generation

| Item | Predicted | ACTUAL | Invariant | Source | Test |
|------|-----------|--------|-----------|--------|------|
| Stop between reserve and begin_dispatch | `EmploymentDispatchStoppedError` not caught; reservation neither released nor settled; HTTP 423 | confirmed in memory and on real Postgres: reserve 1, release 0, settle 0, provider 0; claim row stays `admission_claimed=true, dispatch_claimed=false, result NULL`; a redelivery is refused at the claim; nothing persists a terminal result | **a reservation with no terminal financial state** (stranded until an unverified sweeper/expiry) | conversation_generation.py:803-807, 842 (except list), handler 1049-1051 | AIR `test_s3_stop_between_reserve_and_begin_dispatch_*` |
| Stop after provider started | actual tokens settled, text discarded, 423 | confirmed: settle(10,7) then save raises; no stored text; 423 `GENERATION_STOPPED`; release not called | none on money (settled at actual); cost of discarded work is incurred | conversation_generation.py:827-887 | AIR `test_s3_stop_after_the_provider_started_*`, `..._real_store_postgres` |
| Order in the hosted gateway | settle precedes post-call authorize | confirmed (dispatch, settle, then resolve) | none | provider/gateway via conversation_generation.py:827 | AIR `test_s3_hosted_gateway_settles_actual_usage_before_...` |

### S4 Trial path consequence

| Item | Predicted | ACTUAL | Invariant | Source | Test |
|------|-----------|--------|-----------|--------|------|
| Settlement of a call AIR discarded with 423 | PR settles the full reserve (540/70 paise) | confirmed: 423 is non-200, mapped to UNRESOLVED then FAILED `model_unavailable`, `TimeoutError`, `finally` releases with `actual = reserve`; same result for 503 | **a reserved amount is charged as cost**; no stop-aware settlement; the same call is also settled at actual tokens on the AIR/BP allowance path (two ledgers) | trial_model_pass.py:226-227; tool_handlers/inference.py:105-111; trial_planner_runtime.py:627-705 | PR `test_s4_a_model_call_discarded_by_a_stop_...[540,70]`, `..._any_non_200...`, `..._read_words_...` |
| Planner observes a mid-turn BP stop | not seen; continues | confirmed: with the snapshot `stopped=False`, a 4-step run reserves **4 model calls (540) and 3 observations (100) after the stop** landed; control with a visible stop halts with EMERGENCY_STOP and reserves only the in-flight step's observation | no new work after a stop (not upheld inside a running turn) | trial_planner_runtime.py:365-369 | PR `test_s4_a_stop_made_through_bp_mid_turn_...`, `..._control_...`, `..._bound_turn_is_a_snapshot...` |

Caveat for S4: the provider boundary is a stub; in production the AIR claim would refuse the later model calls with 423 (each then charged at the full reserve, per the first row). The count above is the planner's own behaviour, not spend that reached a provider.

### S5 Adapter gateway barrier

| Item | Predicted | ACTUAL | Invariant | Source | Test |
|------|-----------|--------|-----------|--------|------|
| `AgentRuntimeAdapterGateway.emergency_stop` callers | none in src | confirmed by AST scan of all `.emergency_stop` calls under src (non-test): only the 1-argument StopPort queries and adapter-client forwards; nothing calls the 4-argument gateway method; `_stop_barriers` is written only there | the barrier is never set in production; running turns are unfenced by a BP stop | adapter_gateway.py:179-190, 223-229 | PR `test_s5_the_adapter_gateway_emergency_stop_has_no_caller_in_src_...` |
| Router claim | wiring doc says the PR router sets the barrier | confirmed wrong: router never references the gateway or barrier | documentation drift | intelligence/wiring.py:210; routers/emergency_stop.py | PR `test_s5_no_route_of_the_pr_emergency_stop_router_...` |
| Employed-turn kill switch | open after a BP stop | confirmed at port level: `RuntimeKillSwitch.held` False with stale snapshot and empty barrier; True only if the barrier is set directly | same | intelligence/wiring.py:223-236 | PR `test_s5_a_bp_stop_leaves_the_running_turns_kill_switch_open...` |

### S6 WhatsApp outbox

See headline row 1. Test: BP `S6_TheWhatsAppProviderAdapterRechecksTheFence...` (source order: 3 checks, the last before the HTTP read; no advisory lock; worker has no check). Adapter refs: WhatsAppCloudProviderAdapter.cs:407, 558, 619, send at ~650; WhatsAppOutboxWorker.cs:129. **Not exercised at runtime**: the real adapter needs protected credentials, data protection and HTTP wiring; the closest level is source ordering.

## Corrections to the reference architecture document

1. Section 12.5 "WhatsApp gap": replace "a stop in that window still sends" with: the adapter re-checks the latch after `BeginDispatchAsync` (three checks, the last for a customer route just before the HTTP call); the unfenced interval is last-check to provider response; the worker has no check.
2. Section 12.5 CE paragraph: add that "pending" arises only when executions are in flight; with none a no-client CE lets the stop complete.
3. Section 12.5 restoration: add `StoppedAt` persisting (third refusal indicator); release in S1 state is an ordinary transition, not a release; the table owner role (`ce_owner`) can delete rows (statement "no UPDATE or DELETE" is true for the runtime grants only).
4. Section 12.5: a stop retry after release is confirmed rejected; so a second real emergency after a release cannot use the stop path (consequence to state).
5. Section 12.5 settlement: state that the trial model pass settles the full reserve for any non-200 including 423 (confirmed run), and that two ledgers (PR wallet, AIR/BP allowance) can both charge one discarded call.
6. Section 12.5 in-flight: the trial planner reserves further model calls after a BP stop (confirmed run: 4 x 540 and 3 x 100 paise in a 4-step run); correct wiring.py comment that the router sets the barrier.
7. Newly confirmed: the CE gRPC deadline in BP is 200 ms with a channel per call; a cold first call missed it in the test (CE's own budget is 100 ms): treat cold-start exposure as unverified in production.

## Unverified / not exercised

- WhatsApp provider send under a real stop (S6): source-level only.
- CE `ValidateAction` against real Postgres: source-level only (CE tests lack a Postgres package).
- BP `ConversationService.SendAsync` and `ConversationRuntimeEventIngestion` were not executed; their refusal was derived from the three durable indicators and source lines.
- Row-level security is bypassed by the superuser in the BP tests (AIR twin runs as the real `ai_runtime_app` login).
- Whether a BP conversation reservation sweeper ever releases the stranded S3 reservation (no sweeper found; the flag-gated allowance sweeper is not exercised).
- The fake CE reproduces the real CE rule for pending sessions; the real rule is proven separately in the CE tests.
- Whether the deployed CE workflow ids equal execution ids (NotFound tolerance would mask a mismatch).

## Reproducible commands (Docker only; long-lived containers `wc236-diag-pg` and `wc236-diag-dotnet`)

```
# Postgres (throwaway): docker run -d --name wc236-diag-pg -e POSTGRES_PASSWORD=wc236diagpw -p 55436:5432 pgvector/pgvector:pg16
# Python (PR, no database): 
docker compose --profile test-python run --rm --no-deps -e HOME=/tmp --user "$(id -u):$(id -g)" test-runner-python \
  python3 -m pytest tests/professional-runtime/test_wc236_diag_stop_release_pr.py -p no:cacheprovider -q --no-cov     # 10 passed
# Python (AIR; the 3 real-store tests run only with the URL):
docker compose --profile test-python run --rm --no-deps -e HOME=/tmp \
  -e WC236_DIAG_DATABASE_URL=postgresql://postgres:wc236diagpw@host.docker.internal:55436/postgres --user "$(id -u):$(id -g)" \
  test-runner-python python3 -m pytest tests/ai-runtime/test_wc236_diag_stop_release_air.py -p no:cacheprovider -q --no-cov   # 6 passed
# .NET, in the long-lived runner (started with WAOOAW_RUNNER_DOTNET_IMAGE=waooaw-validation-runner-dotnet:local-b362...,
#   docker compose --profile test-dotnet run -d --name wc236-diag-dotnet --no-deps --pull never test-runner-dotnet sleep infinity,
#   then: docker exec wc236-diag-dotnet sh -c 'mkdir -p /tmp/nuget && cp -a /opt/nuget/packages/. /tmp/nuget/'):
docker exec -e NUGET_PACKAGES=/tmp/nuget wc236-diag-dotnet dotnet test tests/constitutional-engine.Tests/constitutional-engine.Tests.csproj \
  --artifacts-path /tmp/artifacts/ce --filter "FullyQualifiedName~Wc236Diag"                                            # 5 passed
docker exec -e NUGET_PACKAGES=/tmp/nuget -e "WC236_DIAG_NPGSQL=Host=host.docker.internal;Port=55436;Username=postgres;Password=wc236diagpw;Database=postgres" \
  wc236-diag-dotnet dotnet test tests/business-platform.Tests/business-platform.Tests.csproj --artifacts-path /tmp/artifacts/bp \
  --filter "FullyQualifiedName~Wc236Diag"                                                                               # 9 passed
```
Without `WC236_DIAG_NPGSQL` the BP tests start their own Testcontainers PostgreSQL (needs the Docker socket), like the neighbouring Postgres tests.
Neighbours run to prove nothing broke: CE `EmergencyStop` 19 passed; BP `CeFit13StopResilienceTests`, `EmploymentRelationshipServiceTests` and related 42 passed (2 `RelationshipEmergencyStop...` Testcontainers tests cannot start here: no Docker socket in the long-lived runner, pre-existing and unrelated); PR `test_wc220_trial_eyes_and_pass`, `test_wc225_stop_fence`, `test_wc225_stop_during_workflow` 55 passed with the new file; AIR `test_conversation_generation`, `test_employment_persistence` 103 passed.
