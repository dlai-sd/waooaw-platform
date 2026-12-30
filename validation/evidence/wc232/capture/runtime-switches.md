# WC-232 runtime activation switches

The five WC-232 switches are runtime configuration through the existing platform settings mechanism. They are off when absent, the same immutable image runs in every environment, and no environment JSON carries a value.

## Mechanism traced (existing, reused)

1. `infrastructure/platform-settings/<env>.json` `feature_settings` (demo, uat, prod).
2. `scripts/goal006_deployment_inputs.py:240` `FEATURE_SETTING_TYPES` (closed table; `feature_settings_inputs`, line 327, refuses unknown keys and wrong types by name). The five keys are `bool` here and are not in `NON_PRODUCTION_FEATURE_SETTINGS` (they exist in every environment).
3. `infrastructure/terraform/phase2/modules/workload/feature-settings.tf:22-28` `optional(bool, false)` attributes; the per-app env map `feature_settings_runtime` (line 371), `"web"` entry (line 465), next to `WC120_CONVERSATION_ENABLED`.
4. Container env read at request time: `web/lib/experience/flags.ts` `readExperienceFlags()` (exact string `'true'` only), the same pattern as `WC120_CONVERSATION_ENABLED` in `web/lib/api/conversation.ts:70`.

## The five switches (bool, default false)

| `feature_settings` key | Web env name | Effect |
| --- | --- | --- |
| `wc232_experience_enabled` | `WC232_EXPERIENCE_ENABLED` | relationship and native pages wrap in the experience shell |
| `wc232_intent_first_enabled` | `WC232_INTENT_FIRST_ENABLED` | composer sends intent-first |
| `wc232_retire_legacy_skill_selector` | `WC232_RETIRE_LEGACY_SKILL_SELECTOR` | retires the skill selector (also intent-first) |
| `wc232_retire_legacy_relationship_body` | `WC232_RETIRE_LEGACY_RELATIONSHIP_BODY` | retires the legacy relationship body |
| `wc232_retire_legacy_maturity_score` | `WC232_RETIRE_LEGACY_MATURITY_SCORE` | retires the legacy maturity score |

Retirement stays doubly gated: the switch AND the parity record in `web/lib/experience/retirement.ts`. All parity statuses remain `NOT_DEMONSTRATED`, so turning a retirement switch on retires nothing until the Founder-evidenced parity change.

Plumbing: `web/app/(application)/layout.tsx` reads the flags per request and mounts `ExperienceFlagsProvider`; `ConversationExperience` uses `useExperienceFlags()`; the pages call `readExperienceFlags()`. The former build-time `NEXT_PUBLIC_WC232_*` names are removed from `web/`.

## Authority statement

The switches are presentation only and are visible to the client. They are not an authorisation mechanism: server-side authority enforcement is unchanged, and Business Platform and Professional Runtime never read these names (guarded by `test_the_backend_never_reads_a_switch_so_client_visible_configuration_is_not_authority`). Terraform maps them to the `web` app only.

## Validated

- Python runner: `tests/pipeline/test_wc232_experience_switches.py` (new) plus `test_goal006_deployment_inputs`, `test_goal006_terraform_foundations`, `test_wc213_approval_window_setting`, `test_wc225_employed_settings`, `test_wc212_dma_settings`: 381 passed. `ruff format` and `ruff check` clean on the touched Python.
- Terraform 1.9.8 (the pinned version): `fmt -check` clean for the workload module; `init -backend=false`, `validate` and `terraform test` (mocked providers, in a temp copy, deleted afterwards) passed, 25 of 25, including two new native tests (all five off by default and only on `web`; a stated switch turns on alone).
- Web: `tsc --noEmit` clean; focused jest (lib/experience, components/experience, ConversationExperience, relationships including native page): all passed; biome format and lint clean.

## Not validated

- No deployment, no `terraform plan` against real state, no live container check.
- The full CI workflow was not run; the full web jest suite was not run.
- There is no layout-level jest test (no existing layout test harness); the layout wrapper is covered by `tsc` only.
- `terraform fmt -check -recursive` over the whole tree reports unrelated, pre-existing single-line blocks in `environments/prod/main.tf` and `modules/core`; the workload module is clean.

## Demo configuration (do NOT apply here; needs a Founder-authorised PR)

Add to `feature_settings` in `infrastructure/platform-settings/demo.json`:

```json
"wc232_experience_enabled": true,
"wc232_intent_first_enabled": true
```

The three retirement keys stay absent until the parity records are demonstrated.

## Rollback

Set the key to `false` or remove it, then apply the settings; no image change. The page returns to the delivered legacy presentation at the next request.
