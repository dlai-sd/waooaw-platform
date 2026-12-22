# Professional Intelligence Build Pack 3: Quality Thresholds And The Founder Screen (Story 2)

**DRAFT FOR FOUNDER REVIEW. Documentation only. No implementation is authorised.**

## 1. Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05), 2026-12-22 |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md` |
| Requirements | WC225-R017 to R024 |
| Founder decision | D2, 2026-12-22: the architect sets the values; the Founder tunes them on a screen after Founder login |
| Reader | Platform IT Expert (INST-010), after Founder authorisation |
| Gate | None. No deployment is authorised by this pack |
| Pull request | **C** (with Pack 2) |

## 2. Purpose

Hold the quality acceptance values as data the Founder can read and tune in the application, with every change audited and every evaluation result bound to the exact value set it was judged under. Floors are locked.

## 3. What Exists Today (verified)

| Item | Path | Fact |
|---|---|---|
| Controller pattern | `src/business-platform/Controllers/FounderSwitchesController.cs` | Route `api/v1/founder/switches`; `[Authorize]`, `[StaffIdentityRoute]`, `[RequestSizeLimit(4096)]`; `FounderAdminGate.Refuse(User, <stepUp>, "FOUNDER_SWITCHES")`; `no-store`; `PUT {key}` with `{value, reason, requestId, acknowledgeNeeds}` |
| Service pattern | `Services/FounderSwitches/FounderSwitchService.cs` `SetAsync` | Reason 3 to 300 characters, non-empty request id (idempotent replay, conflict on reuse), `Locked` and `ValueNotAllowed` outcomes, soft needs need an acknowledgement |
| Store | `Services/FounderSwitches/PlatformSwitchStore.cs`; tables `business.platform_switch_overrides` and `business.platform_switch_events` (`99zzzzzzzz-wc219-f1-platform-switches.sql`) | Overrides: `value ~ '^[A-Za-z0-9_.:-]{1,64}$'`, key `^[a-z][a-z0-9_]{2,63}$`. Events append-only by trigger |
| Catalogue | `Services/FounderSwitches/FounderSwitchCatalogue.cs` | Kinds `bool` and `enum` only; a "tuning value" row is read-only text |
| Web | `web/app/(founder)/founder/switches/page.tsx`, `web/components/founder/FounderSwitches.tsx`, `web/lib/page-registry.ts` (route entry), tests `web/__tests__/app/founder/wc219-switches*.test.ts*` | |
| API contract | `architecture/reference/api-specs/business-platform.openapi.yaml`, pinned by digest in `work-contracts/WC-123-impact-manifest.yaml` (a drift needs a digest refresh, as PR #733 did) | |
| Professional types as data | `business.agent_admissions` (`25-agent-admission.sql`), `get_offerable_professional_versions` | The set of professional types the screen lists |

## 4. Decisions

**SD-4 (storage).** Own tables, not `platform_switch_*`. Reasons: the switch key is limited to 64 characters of `[a-z0-9_]` and the value to `[A-Za-z0-9_.:-]`, so a key such as a professional-type id plus a threshold name does not fit; the switch events carry no set version or digest; a threshold value is a bounded number, not a bool or enum. **What is reused is the gate, the request-id idempotency, the reason and acknowledgement rules, the append-only trigger pattern, the controller shape and the web page frame.** Contract R019 and R022 say "extends the Founder switches"; this is the same screen family and pattern, stored separately (recorded in the contract review).

**SD-5 (snapshot provenance; revised after the independent review IR-06).** A digest alone proves integrity only against accident: someone who alters a threshold can recompute the digest. The snapshot therefore carries **replayable provenance**, with no new secret and no workload route. (1) Every threshold event is **hash-chained**: `row_hash = sha256(prev_hash || canonical(event))`, computed inside the same transaction as the insert; the append-only trigger already forbids update and delete. (2) The export (a Founder-authenticated, step-up-fresh act, recorded with `exported_by`) contains the **full event extract** up to its set version, the derived values, and the `chainHead`. (3) The harness **replays the chain from the events**, recomputes every value from them and compares with the snapshot values and the digest; an altered value, an altered or removed event, or a recomputed digest over altered content fails the replay. (4) The `chainHead` of every snapshot used in a qualification is **anchored in the committed qualification evidence** (`digests.json`, Pack 7) and shown on the Founder screen, so a rewritten history no longer matches an anchor already in Git, and the Founder can compare the head on screen with the one in the pull request. (5) Verification receipt: the Founder-authenticated verify route returns `{known, setVersion, chainHead, exportedBy, exportedAt}`; qualification records it and refuses a snapshot Business Platform does not know. **What this prevents:** silent edits to the table (trigger and chain), edits to an exported file (replay), and a recomputed digest. **What it does not prevent:** an actor who holds database write, repository write and a Founder session at once; that actor is outside any design that has no hardware-backed key. An **asymmetric signature** (Ed25519 over `chainHead` with a Key Vault key) is a reserved optional upgrade (`signature` field, null in v1); it needs a new secret, which is Founder-reserved (the `secrets-runtime-configuration-engineering` rules apply). The contract's R021 is reworded to this design.

**SD-6 (no workload route).** The harness never calls Business Platform. The Founder (or a Founder-authenticated session of the operator) exports the snapshot from the screen; the file is passed to the Docker run as an input and its digest is written into the pull request body. This respects the 4 KiB grant headroom rule (D-17).

## 5. What Is New

### 5.1 Catalogue (data, versioned)

`src/business-platform/Catalog/QualityThresholds/quality-thresholds.v1.json` (the catalogue folder pattern of `Catalog/Visitor/waooaw-demo.v1.json`). Entries:

```
{ "key": "scenario_pass_share", "kind": "tunable", "unit": "percent", "initial": 90, "min": 80, "max": 100, "step": 1,
  "basis": "WC-220 evaluation starting target", "direction": "HIGHER_IS_STRICTER", "provisional": true }
{ "key": "critical_failures", "kind": "floor", "value": 0, "lockedReason": "Constitutional shell floor" }
```

All fourteen tunables and the seven floors of the contract's "Quality Thresholds" table, with the contract's initial values, ranges, units and bases. The pass-rule tunables are `runs_per_scenario` (N, 3 to 10) and `ordinary_pass_fraction` (f, 0.6 to 1.0, required passing runs `ceil(f x N)`); critical scenarios always need N of N and are a floor, not a tunable, so no permitted combination is inconsistent (IR-07). `direction` is what makes "loosening" computable (`turn_latency_p95_seconds` is `LOWER_IS_STRICTER`; `ordinary_pass_fraction` is `HIGHER_IS_STRICTER`). A catalogue test compares each initial value and range with the contract table so the two cannot diverge, and a grid test enumerates every (N, f) in the permitted range and asserts `2 <= ceil(f x N) <= N` and monotonicity. The catalogue names **no professional**; per-type overrides exist only as rows.

### 5.2 Tables (one new init-chain file)

`infrastructure/postgres/init/99zzzzzzzz-wc225-01-quality-thresholds.sql`, first line `-- wc177-apply: update`, no `BEGIN` or `COMMIT`, `SET LOCAL ROLE bp_owner`, `CREATE OR REPLACE TRIGGER`, `statement_timeout`, as the WC-219 file does. Additive and re-runnable.

| Table | Columns | Rules |
|---|---|---|
| `business.quality_threshold_overrides` | `professional_type_id TEXT` (`'*'` for the default row), `threshold_key TEXT`, `language TEXT NOT NULL DEFAULT '*'` (`'*'`, `en`, `hi`, `mr`; allowed only on `turn_cost_paise_mean` and `turn_latency_p95_seconds` because Indic scripts use more tokens, finding S-C4), `value NUMERIC`, `accepted BOOLEAN NOT NULL DEFAULT false`, `changed_by`, `changed_at`; PK (`professional_type_id`, `threshold_key`, `language`) | `business_app` has SELECT, INSERT, UPDATE, DELETE |
| `business.quality_threshold_events` | `event_id UUID`, `request_id UUID` unique, `professional_type_id`, `threshold_key`, `language`, `action` in (`SET`,`CLEAR`,`ACCEPT`), `old_value`, `new_value`, `reason` (3 to 300), `changed_by`, `loosening BOOLEAN`, `loosening_acknowledged BOOLEAN`, `set_version BIGINT`, `prev_hash TEXT`, `row_hash TEXT`, `changed_at` | append-only trigger (copy of `guard_platform_switch_events_append_only`); the hash is computed in the insert transaction under a lock on the chain head so two writers cannot fork the chain; `business_app` SELECT, INSERT only |
| `business.quality_threshold_snapshots` | `snapshot_id UUID`, `set_version BIGINT`, `chain_head TEXT`, `digest TEXT`, `scope TEXT`, `exported_by`, `exported_at` | append-only; INSERT, SELECT |
| `business.quality_threshold_set_version_seq` | sequence | one value per event |

### 5.3 Service and API

`Services/QualityThresholds/QualityThresholdService.cs` and `Controllers/FounderQualityThresholdsController.cs`, route `api/v1/founder/quality-thresholds`, same attributes as the switches controller.

| Route | Gate | Behaviour |
|---|---|---|
| `GET /` | Founder, no step-up | Per professional type and default: value, source (initial, override), range, unit, basis, `provisional`, `accepted`, `locked`, the last event, set version |
| `PUT /{professionalTypeId}/{key}?language=` | Founder **and** fresh step-up | Body `{value, reason, requestId, acknowledgeLoosening}`; `language` optional and accepted only for the two per-language keys. Refuse: unknown key, type or language (`Unknown`), floor (`Locked`), outside `min`/`max`/`step` (`ValueNotAllowed`), bad reason or request id (`RequestInvalid`). If the change is a **loosening** (stricter-direction comparison against the catalogue's `initial` and the current value) and `acknowledgeLoosening` is false: `AcknowledgeLoosening`. Else apply with the event in one transaction |
| `DELETE /{professionalTypeId}/{key}?language=` | Founder and step-up | Clears the override (back to initial) with a reason; audited |
| `POST /{professionalTypeId}/{key}/accept` | Founder and step-up | Marks the current value `accepted` (leaves PROVISIONAL); audited (R024) |
| `POST /snapshots` | Founder and step-up | Builds canonical JSON `{schema, setVersion, scope, values[], events[], chainHead, catalogueDigest, exportedBy, generatedAt, signature: null}`, records its digest and chain head, returns file, digest and chain head (shown on the screen) |
| `POST /snapshots/verify` | Founder | `{digest}` returns `{known, setVersion, chainHead, exportedBy, exportedAt}` (the verification receipt) |

OpenAPI: add the routes to `architecture/reference/api-specs/business-platform.openapi.yaml`, refresh the pinned digest in `work-contracts/WC-123-impact-manifest.yaml`, and run `tests/pipeline/test_wc123_impact_manifest.py` and `tests/contract/test_business_platform_openapi_regressions.py`. Controllers must not call `FindFirstValue("participant_id")` (guard test); put shared helpers in `Services/`. Raw SQL read through `SqlQuery` ends in `SingleOrDefaultAsync`.

### 5.4 Web screen

`web/components/founder/FounderQualityThresholds.tsx`, page `web/app/(founder)/founder/quality-thresholds/page.tsx`, registry entry `{ route: '/founder/quality-thresholds', title: 'Quality thresholds', description: 'Set how good a professional must be. Every change is recorded.' }` in `web/lib/page-registry.ts` (plain words; no jargon). Layout: a table per professional type; each row shows the name in plain words, value, unit, range, "provisional" badge with the measured basis beside it, the last change (who, when, why), and locked rows read-only with the reason. Edit opens a small form (value, required reason, loosening confirmation text). A "Keep this value" action posts `accept`. An "Export for qualification" button posts `snapshots` and shows the digest and a copy action. Reuse `FounderSwitches.tsx` structure and tests as the template; follow `web/AGENTS` style rules.

### 5.5 Harness consumption (R021)

`scripts/professional_evaluation/snapshot.py` loads the exported file, **replays the hash chain from the events, recomputes every value and compares them and the digest**, refuses an altered, truncated or missing file, requires the verification receipt, and exposes `value(professional_type, key, language="*")` (the language override, else the type override, else the default). Every result row carries `setVersion` and `chainHead`. A later threshold change never edits a stored result: results are re-evaluated only by running the compare step against another snapshot, which writes a new record.

## 6. Failure Modes

| Failure | Behaviour |
|---|---|
| Database unavailable | List and set return 503 with a plain message; nothing is partially applied |
| Same request id, different body | `RequestConflict`; same body replays the first result |
| Two Founder sessions change one value | Second write conflicts on `request_id`; no lost update because the event and override change share one transaction and the set version is a sequence |
| Snapshot digest unknown to Business Platform | Verify returns `known:false`; qualification refuses the file |
| A floor is edited through the API directly | `Locked`; no event |

## 7. Observability

Structured log on every change with key, type, old and new values and set version (no reason text, which is Founder free text and stays in the event table). Counters: changes, refusals by reason, snapshot exports, verify results.

## 8. Security And Privacy

Staff identity route; Founder subject from `FounderAdminGate.Subject(User)`; step-up on every mutation; `no-store`; request size 4 KiB; no secrets; reason text is limited to 300 characters and rendered as text. A non-Founder identity is refused on every route. The catalogue names no professional, so the generic-platform fitness check holds.

## 9. Tests

| Layer | Tests |
|---|---|
| .NET | New `tests/business-platform.Tests/QualityThresholds/` modelled on `FounderSwitches/`: `QualityThresholdApiTests` (bounds, step, floor lock, reason, request id replay and conflict, loosening acknowledgement, step-up, non-Founder refusal), `QualityThresholdCatalogueTests` (catalogue equals the contract table), `QualityThresholdPostgresTests` (append-only, sequence, hash chain computed and no fork under concurrency, a changed historical row breaks the chain, snapshot digest and chain head recorded and verified), `QualityThresholdSnapshotTests` (canonical JSON stable, digest stable), `QualityThresholdPassArithmeticTests` (every (N, f) in the permitted grid: `2 <= ceil(f x N) <= N`, monotonic; critical needs N of N) |
| Web | Jest tests modelled on `wc219-switches*.test.tsx`: renders locked and provisional rows, edit validation, loosening confirmation, accept, export shows digest |
| Python | `tests/professional_evaluation/test_snapshot_binding.py` (Pack 2) |
| Pipeline | OpenAPI regressions and impact manifest; init-chain lint `tests/pipeline/test_wc124_init_chain_lint.py` |
| Guards | `tests/contract/test_wc174_modes_and_boundaries.py` (no professional named); registry grant test (no new grant) |

Run .NET with the writable `docker run` form in `ENGINEERING-MAP.md` section 2 (filter `QualityThreshold`); coverage 90 percent line and 80 percent branch.

## 10. Build Order, Rollout, Rollback

1. Catalogue and its test. 2. SQL file and Postgres tests. 3. Service and controller with tests. 4. OpenAPI and digest refresh. 5. Web screen and tests. 6. Harness `snapshot.py`. Apply the SQL **before** the image on any deployment. The screen and tables are inert until the Founder uses them; no setting is needed and **no environment settings file value is added** (settings rule S5). Rollback: revert the pull request; the new tables are additive and may stay.

## 11. Open Items

| Item | Decider |
|---|---|
| An asymmetric signature over `chainHead` (Ed25519, Key Vault key) as a later upgrade | Founder (a new secret is Founder-reserved); the field is reserved |
| Per-language threshold rows for cost and latency (R024) | Implemented in v1 (the `language` column and parameter above); the values are set at calibration from the baseline, and the screen shows one row per language for those two keys |

## 12. Review Notes

Design choices SD-4 to SD-6 are reversible and delegated. The contract's wording "extends the Founder switches" and "signed snapshot" is corrected to "reuses the Founder switches gate and pattern" and, after the independent review (IR-06), to a snapshot with replayable provenance (hash chain, replay, anchored chain head); a digest alone was judged insufficient. Pass arithmetic (IR-07) and the guard-recall tunable are in the catalogue.
