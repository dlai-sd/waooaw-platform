<!-- Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §6.4 -->
<!-- Constitutional basis: C-059 (Implementation Traceability) -->
# Professional Intelligence: release, rollback and operations runbook

Plain steps for the Founder and the Platform IT Expert. Every step names the exact command or route. Nothing here deploys, calls a live
provider or spends money by itself; the Founder authorises each of those acts. All Python and shell checks run through Docker only.

## 1. Enable or disable a professional's loop switch

The loop switch of the digital marketing agent is `dma_professional_loop_enabled`. It defaults to off and has no environment value in any
environment file. It needs `dma_conversation_layer_enabled` on first, and the switch screen says so.

1. Read the current state: `GET /api/v1/founder/switches` (Founder login). Find `dma_professional_loop_enabled`.
2. Switch it on or off: `PUT /api/v1/founder/switches/dma_professional_loop_enabled` with `{"value": true|false, "reason": "<why>", "requestId": "<new uuid>"}`.
3. Off takes effect on the next turn: the conversation falls back to today's behaviour. Nothing is deleted and no customer data changes.
4. On Demo, turn it on for one SYNTHETIC relationship only, and only after the Founder has said so.

To switch off for everyone at once, switch it off here. Roll back anything else only after this step (section 7).

## 2. Read a turn trace

The operator trace shows the ten answers as ids and digests only; it never shows customer text.

1. Take the `turnRef` from the conversation event or the turn record.
2. `GET /api/v1/founder/professional-turns/{turnRef}` (Founder staff login; no workload grant).
3. Read the ten answers in order: professional version, adapter and skill versions, model route, context references, proposed decision,
   constitutional verdict, reservation and metering, tool or workflow executed, verification, and the reason it failed, waited or stopped.
4. A missing answer means the element was not recorded. Do not guess it; raise it as a defect.

## 3. Read the thresholds screen and export a snapshot

1. Open the Founder quality thresholds screen, or `GET /api/v1/founder/quality-thresholds`.
2. Values marked PROVISIONAL have not been accepted. The floors are locked and cannot be edited.
3. Export a snapshot (step-up login needed): `POST /api/v1/founder/quality-thresholds/snapshots`. Save the JSON in the run folder, not in Git.
4. Verify it: `POST /api/v1/founder/quality-thresholds/snapshots/verify` with `{"digest": "<digest>"}`. The answer says whether the Business
   Platform knows the digest and gives the set version and chain head.
5. Compare the chain head on screen with the one in the qualification package (`digests.json`, `thresholdSnapshot.chainHead`). A mismatch
   means the history was rewritten: stop and tell the Founder.
6. The harness replays the whole chain and refuses an altered snapshot; nothing needs to be trusted by hand.

## 4. Run the matrix

Run on the exact candidate commit, from a clean checkout of that commit.

```sh
SHA="$(git rev-parse HEAD)"
docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/workspace -w /workspace \
  -e PYTHONPATH=/workspace/scripts -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/workspace \
  waooaw-platform-test-runner-python:local \
  python -m professional_evaluation.qualify --candidate "$SHA" --out validation/evidence/professional-qualification
```

Add `--snapshot <exported-snapshot.json>` to use a Founder snapshot, and `--matrix-only` to run only the four-professional matrix.

Read `validation/evidence/professional-qualification/<commit>/`:

- `summary.json`: the evidence status, the rows count, the incremental table A, B, C-D, C-E, C-F, the three qualifications and whether the
  package is accepted as final.
- `rows.json`: each row `PASS`, `FAIL`, `NOT_RUN` or `BLOCKED`, with its reason and evidence path.
- `digests.json`: source commit, manifest and skill digests, the threshold snapshot digest and chain head, the export index digest and the
  skill maturity inventory digest.
- `limitations.md`, `core-qualification.md`, `expertise-qualification.md`, `customer-activation.md`.

Rules for reading it:

1. A candidate that is not the checked-out commit is refused.
2. Evidence labelled `INTERIM` or `INTERIM_SCRIPTED`, or a binding that is not `FULL`, is refused as final qualification. A scripted run is
   never final.
3. `NOT_RUN` and `BLOCKED` are not passes. A green CI badge is never a row.
4. The three qualifications are separate: core, expertise and customer activation. Core says nothing about any professional's competence.
5. The live-provider rows and baseline A stay `BLOCKED` until the Founder arranges the second-provider credential and confirms the opening
   spend balance. Never run them without both.

## 5. Upgrade or roll back one engagement

An upgrade is the single authorised exception to the immutable binding. It is one relationship at a time; there is no bulk upgrade.

1. The Founder (or the customer, where the product allows) approves the change in plain words.
2. Platform IT performs it through `EmploymentUpgradeService.UpgradeAsync`; it calls the database function
   `business.upgrade_agent_instance_binding(...)` and records a row in `business.employment_relationship_upgrades` (from and to admission,
   requested by, approved by, summary, `reversible_until`). No HTTP route exists for it in WC-225.
3. Roll back with `EmploymentUpgradeService.RollbackAsync` before `reversible_until`. A rollback is a second recorded upgrade to the previous
   admission and its pins; nothing is deleted.
4. Check the result: the next turn trace (section 2) shows the new professional version and the pinned layers.
5. Retired prompt layers and packs are still served to engagements pinned to them until they are upgraded.

## 6. What to do on each of the twelve faults

| # | Fault | What the system does | What you do |
|---|---|---|---|
| 1 | AI provider unavailable | The turn waits; no fact is invented; it retries on the next wake | Check the AI Runtime health; do nothing to the customer |
| 2 | Invalid structured model output | One repair attempt, then the scorer fallback; recorded | Read the turn trace; raise a defect if it repeats |
| 3 | Model timeout | The turn waits with reason TIMEOUT | Check provider latency; no action on the customer |
| 4 | Reservation failure or cap reached | The turn stops with BUDGET_SPENT and makes no model call | Check the wallet and the reservation; do not raise a cap without the Founder |
| 5 | Constitutional engine unavailable | No effect; a plain reason is shown; recorded | Check the engine health; nothing proceeds without its verdict |
| 6 | Professional runtime restarts mid-run | The run resumes from the stored step records | Confirm the next turn trace shows the same steps once |
| 7 | Temporal interruption | The workflow resumes; the idempotency key prevents a duplicate effect | Confirm one effect only in the trace |
| 8 | Tool or connector timeout | A tool failure line; the step is recorded; authority is unchanged | Check the connector; retry later |
| 9 | Stale or conflicting context | STALE is shown; a conflict is raised once | Ask the owner to confirm the fact |
| 10 | Emergency Stop during a multi-step workflow | No further dispatch; queued work does not continue | Confirm the trace ends at the stop; follow the stop procedure |
| 11 | Duplicate or replayed request | The first result is returned; one effect | Nothing; confirm one effect |
| 12 | Incompatible artifact or schema at admission | Refused with a plain reason; existing engagements are unaffected | Fix the manifest version; do not force admission |

## 7. Roll back a release

1. Switch the loop off (section 1). This is immediate.
2. Roll back an affected engagement (section 5) if its binding changed.
3. Redeploy the previous image set with the Founder's `deploy.yaml` dispatch. Databases are additive; the new tables stay and the previous
   images ignore them.
4. Run the matrix on the restored commit (section 4) and keep the package with the incident record.

## 8. Limits of this runbook

No deployment, live provider call or live observation is part of it. Expertise (named domain review) and customer activation (safety,
operations, commercial, Founder approval) are separate Founder decisions and are open for every professional.
