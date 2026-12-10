# WC-213 - Move The Graph API Version Off v21.0 (Required Per-Environment Setting)

**DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED.** Slice S0, companion of WC-212 (Founder instruction, 2026-12-10: "S0 shall contain Graph version move and Constitutional Engine hardening contracts"). Founder direction recorded as FD-25: use the latest stable version (v27.0 on 2026-12-10) and keep it a setting. Requirement identifiers were `GVM-` in the reviewed draft and are now `WC213-RNNN`.

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010), authoring, 2026-12-10 |
| Status | DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED |
| Implementing office | Platform IT Expert, only after current-session Founder authorization of this contract and of the per-environment values in "Inputs" |
| Roadmap | Mesh build sequence item 12 (`dma-mesh-implementation-start-here.md`), REQ-08; must finish before item 13 (Instagram publish executor). `ROADMAP.md` is not edited by this draft |
| Facts | `dma-mesh-it-expert-facts-2026-12-10.md` section 1 (Meta documentation read 2026-12-10) |
| Hard date | v21.0 stops being usable on **2027-01-21**. UAT and Production values must be moved by **2027-01-14** |

## Authority And Scope

### Behaviour authorized

The Graph API version used by every Meta Graph call the platform makes is **data**: the per-environment setting `graph_api_version`, one of the closed
`feature_settings` keys (settings policy S1, S2, S4, S6). There is **no default in code**. A missing or malformed value is refused: at deployment input
validation before Terraform, and at Business Platform start-up (pack G GG-R014). Nothing in code names a version, and no code branches on an environment name.

**Founder direction, 2026-12-10:** use the latest stable version as of today, and keep it a setting so a newer version is adopted by a settings change only. As of 2026-12-10 Meta's changelog lists **v27.0** (introduced 2026-11-04) as the latest, so the value is `v27.0` for Demo (re-checked on Meta's changelog today). UAT and Production
values are Founder-authorized in the same change (S5, S8); the behaviour-preserving option is to set them explicitly to `v21.0` first and move them in a settings-only PR
after the Demo proof and no later than 2027-01-14. Fallback if v27.0 fails the Demo proof: `v25.0` (ends 2028-07-29). Adopting a later version tomorrow is one settings value in a pull request, with no code or image change (WC213-R003, WC213-R005).

### Components and exclusions

In scope: deployment-input validation, workload Terraform settings, the per-environment settings files, `MetaConnectionOptions` and `MetaGraphClient` in the Business
Platform, and the Meta Conversions API call in `web/lib/marketing-server.ts` (also pinned to v21.0). Out of scope: WhatsApp (`Binding.ApiVersion` lives in its provider-binding
secret; raise a separate item if it is v21.0), the legacy trust-layer token URLs (unversioned), Instagram publishing and scope extension (pack G), Meta App Dashboard settings
(Founder action), any live provider call, and any deployment (the Founder starts each deployment through the existing path).

### Files to change

| # | File | Change |
|---|---|---|
| 1 | `scripts/goal006_deployment_inputs.py` | `FEATURE_SETTING_TYPES` gains `graph_api_version` with a pattern type `^v[0-9]{1,2}\.[0-9]{1,2}$` (the same pattern the C# client uses today; a new, closed value kind beside bool, int and enumerations); `feature_settings_inputs` validates it; `create_inputs` requires it in the merged settings for every environment |
| 2 | `infrastructure/terraform/phase2/modules/workload/feature-settings.tf` | `graph_api_version = optional(string)` in `var.feature_settings` (no default value), a validation that a present value matches the pattern, `META_GRAPH_API_VERSION = var.feature_settings.graph_api_version` in the `"web"` map; emitted only when non-null |
| 3 | `infrastructure/terraform/phase2/modules/workload/provider-credentials.tf` (line 52) | Replace `"v21.0"` with `var.feature_settings.graph_api_version`; keep the env name `ProviderConnections__Meta__GraphVersion`; omit the entry when null |
| 4 | `infrastructure/platform-settings/demo.json`, `uat.json`, `prod.json` | Add `graph_api_version` with the Founder-authorized values (quote the authorization in the PR, S8) |
| 5 | `src/business-platform/Services/MetaGraphClient.cs` (lines 13, 24, 38) | Delete `DefaultGraphVersion`; `GraphVersion` has no initializer; `From()` throws `InvalidOperationException` (key name only, never the value) when missing or malformed. `SendAsync` and `AuthorizationUrl` already take the version from the options |
| 6 | `src/business-platform/Program.cs` (line 465) | No change expected; `MetaConnectionOptions.From` is called eagerly, so start-up fails. Confirm by the start-up test |
| 7 | `web/lib/marketing-server.ts` (line 111) | Read `META_GRAPH_API_VERSION` from the environment; when absent or malformed, do not deliver to Meta and record the skip through the existing delivery result |
| 8 | `standards/PLATFORM-SETTINGS-AND-ACCESS-POLICY.md` | New row after S9 listing `graph_api_version` as a required, no-default setting (a policy edit: needs the Founder's approval) |
| 9 | Tests (see the index) | `tests/pipeline/test_goal006_deployment_inputs.py`, `tests/pipeline/test_goal006_terraform_foundations.py` (line 1821), new `tests/pipeline/test_graph_version_pins.py`, `tests/business-platform.Tests/ProviderConnectionHttpTests.cs` (lines 29, 85, 113, 180-183, 269), `tests/business-platform.Tests/SocialProviderClientTests.cs` (line 602), `web/lib/marketing-server.test.ts` |

No file under `src/`, `web/`, `infrastructure/` or `tests/` is changed by this draft; the list is for the implementing session after authorization.

### Rollout and rollback

Because the Terraform environment-variable name `ProviderConnections__Meta__GraphVersion` does not change, the order is infrastructure first, image second, and the old image keeps working throughout.

1. **Story 1, plumbing (no behaviour change for UAT and Production):** WC213-R001 to WC213-R004. Settings files carry demo `v27.0` (Founder-authorized) and UAT and Production explicit `v21.0`. Deploy Demo through the existing path; the old image now runs on v27.0 by configuration alone.
2. **Demo proof (Founder-started, tester app, the Founder's own test account):** Facebook read, Facebook text publish, Instagram media read; no customer data; evidence recorded. If the proof fails, roll back (below) and stop.
3. **Story 2, fail closed:** WC213-R005 to WC213-R010 (images). Safe to promote once every environment has a value, because Story 1 delivered it.
4. **Story 3, UAT and Production:** settings-only PRs, each with the Founder's authorization quoted, by 2027-01-14. No code change.

**Rollback:** set the value back through the deployment path (a settings change, no image change, no data migration, tokens are not rewritten). Before 2027-01-21 the previous value may be `v21.0`; after that date the rollback target must be a version the app has already
called or newer, for example `v25.0`. Whether stored Page tokens are version-independent is UNVERIFIED and is part of the Demo proof. The fail-closed image (Story 2) is rolled back by the previous image digest; it needs no setting change because the value stays present.

## Inputs

- Facts file section 1 and 5.1 (G15, G17); `dma-platform-mesh-adr-requests.md` REQ-08; `standards/PLATFORM-SETTINGS-AND-ACCESS-POLICY.md` S1 to S8.
- Founder authorization of: this contract; the value per environment (demo, uat, prod); the Demo proof start; whether the web Conversions API is in scope (the default here is yes).
- Docker runners: `test-runner-python` (profile `test-python`), `test-runner-dotnet` (profile `test-dotnet`), `test-runner-ts` (profile `test-ts`) from `docker-compose.yml`. No host Python, pip or pytest.
- No secret, no provider credential and no live Meta call is needed. The private settings blob is changed only through the deployment path (S7).
- Review of the Graph changelogs v22.0 to v25.0 (not yet read) against the call inventory in WC213-R010.

Test runners used below: **PY** = `docker compose --profile test-python run --rm test-runner-python python -B -m pytest <file> -q`;
**BP** = `docker compose --profile test-dotnet run --rm test-runner-dotnet dotnet test tests/business-platform.Tests/business-platform.Tests.csproj --filter "FullyQualifiedName~<class>"`;
**TS** = `docker compose --profile test-ts run --rm test-runner-ts sh -lc "cd web && jest --runInBand <file>"`.

## Canonical Requirement Index

| ID | Requirement | One test | Docker location |
|---|---|---|---|
| WC213-R001 | `graph_api_version` is a closed `feature_settings` key that accepts only a well-formed version (`v27.0`, `v9.1`) and rejects `27.0`, `v27`, `../evil`, an empty string, a boolean and surrounding spaces, before Terraform (S4, S6) | `test_graph_api_version_accepts_only_well_formed_versions` (parametrized) in `tests/pipeline/test_goal006_deployment_inputs.py` | PY, that file |
| WC213-R002 | `create_inputs` refuses any environment (demo, uat, prod) whose merged settings lack `graph_api_version`, naming the key; there is no default | `test_every_environment_requires_graph_api_version` in the same file | PY, that file |
| WC213-R003 | The workload module takes `ProviderConnections__Meta__GraphVersion` and web `META_GRAPH_API_VERSION` from `var.feature_settings.graph_api_version`; no version literal remains in the module; a null value emits no variable | `test_wc149_connection_settings_and_warm_ai_runtime_reach_every_environment` updated (line 1821: assert the variable reference, assert `v21.0` absent) in `tests/pipeline/test_goal006_terraform_foundations.py` | PY, that file |
| WC213-R004 | The three settings files carry Founder-authorized values and pass the closed-key validation and the base-plus-override merge (S3) | `test_platform_settings_files_carry_a_valid_graph_api_version` in `tests/pipeline/test_goal006_deployment_inputs.py` | PY, that file |
| WC213-R005 | `MetaConnectionOptions.From` returns the configured well-formed version and throws, without echoing the value, when it is missing or malformed; `DefaultGraphVersion` no longer exists | `OnlyWellFormedGraphVersionsAreAccepted` rewritten (cases `v27.0`, `v9.1` accepted; `""`, missing, `../evil`, `27.0` throw) in `ProviderConnectionHttpTests.cs` | BP, `ProviderConnectionHttpTests` |
| WC213-R006 | The Business Platform host does not start without `ProviderConnections:Meta:GraphVersion` | `BusinessPlatformDoesNotStartWithoutAGraphVersion` (existing `WebApplicationFactory` pattern in `InfrastructureWorkflowCoverageTests.cs`) | BP, `InfrastructureWorkflowCoverageTests` |
| WC213-R007 | Every URL the Meta client builds (OAuth dialog, `oauth/access_token`, `me/accounts`, page posts, Instagram media, page feed) carries the configured version, and no test fixture names a real version (fixtures use `v99.0`) | `EveryGraphCallCarriesTheConfiguredVersion` (theory over all client methods) in `ProviderConnectionHttpTests.cs`; fixtures at lines 29, 85, 113, 269 and `SocialProviderClientTests.cs:602` updated | BP, `ProviderConnectionHttpTests` and `SocialProviderClientTests` |
| WC213-R008 | The Conversions API delivery uses `META_GRAPH_API_VERSION`; without a well-formed value it does not call Meta | `deliversToMetaOnlyWithAConfiguredGraphVersion` in `web/lib/marketing-server.test.ts` | TS, `lib/marketing-server.test.ts` |
| WC213-R009 | No Graph version literal (`graph.facebook.com/v\d`, `ProviderConnections__Meta__GraphVersion = "v`, `GraphVersion = "v`) remains in runtime sources: `src/**/*.cs`, `web/lib`, `web/app`, `infrastructure/terraform` | `test_no_graph_version_is_pinned_in_runtime_sources` in new `tests/pipeline/test_graph_version_pins.py` | PY, that file |
| WC213-R010 | The set of Graph calls the client can make equals a reviewed inventory (`POST oauth/access_token`, `GET me/accounts`, `GET {page}/posts`, `GET {page}?fields=instagram_business_account`, `GET {ig}/media`, `POST {page}/feed`, the OAuth dialog), and the Meta changelogs v22.0 to v27.0 were read against it; the review result is attached to the PR | `MetaGraphClientIssuesOnlyTheReviewedCalls` in `ProviderConnectionHttpTests.cs` (the inventory constant is the reviewed list) | BP, `ProviderConnectionHttpTests` |

Before implementation: create `work-contracts/WC-NNN-requirements.yaml` (schema `waooaw.requirement-evidence-ledger/v1`), bind it to this file's SHA-256 and validate it with
`scripts/validate_requirement_ledger.py` in the repository Docker test runner. The contract may not reach `IMPLEMENTATION_AUTHORIZED` before that passes.

## Definition Of Done

- WC213-R001 to WC213-R010 pass in Docker at the recorded head; the existing Meta, Provider connection and settings tests are otherwise unchanged and green.
- `scripts/preflight_changed.sh` is clean (CI Validation Speed Policy V11); the PR body is prepared only through `scripts/prepare_pr_body.sh --body-file <path> --base origin/main` (V9) and uses `.github/pull_request_template.md`.
- Demo carries the authorized value; the Demo proof (Founder-started) is recorded with its result read from the results file; UAT and Production values are either moved by 2027-01-14 or the Founder has recorded the decision.
- Author review is done by the implementing office; no other office or reviewer agent is invoked unless the Founder asks. The PR is not merged by the implementing office: `@dlai-sd Ready for Founder review and merge. PR is complete.`

## Stop Conditions

- The Founder has not authorized the values per environment (S5, S8), or only some of them: stop; do not invent a value.
- Any design that puts a version in code, branches on the environment name, or adds a second settings mechanism (S1, S6).
- The changelog review (WC213-R010) finds a change that breaks a call the client makes on the target version: stop and report; do not choose another version without the Founder.
- The Demo proof fails on the new version, or a stored Page token stops working: roll back by settings and stop.
- A change would touch WhatsApp provider binding, a secret, the private blob outside the deployment path (S7), or a live provider call.
- Host Python, pip or pytest would be needed; use the Docker runners only. If an accepted runner is missing or fails before executing, stop and report.
- The date 2027-01-14 passes with UAT or Production still on v21.0: tell the Founder in one sentence.
