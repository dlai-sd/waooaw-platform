# WC-183 - Demo Hire Walk: Defects Found Before Any Customer Saw A Price

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-183 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-134 (Demo rollout recovery), follows WC-182 |
| Status | IN PROGRESS. Opened 2026-11-30. R001 and R006 built and tested locally in Docker; R002 waits for a Founder decision; R003 and R004 are groomed with a proposed fix, not built; the customer side of Hire (checkout and payment) is the next local round |
| Founder assignment | Current conversation, 2026-11-30: "switch to local testing and push these fixes and continue testing ahead. Give me pr with hire testing round complete in local" |
| Baseline | Branch `ib/183/demo-walk-3-defects` (PR #672) on `origin/main` `53fc213d` |
| Constitutional basis | C-005, C-023, C-049, C-059, C-065, C-088 |
| Relationship to other contracts | WC-179 R018 asked for one end-to-end test before each release; this contract adds the Founder's publish chain to it. WC-169 R014 is the Founder decision that R002 depends on |

## Why This Contract Exists

The Founder tried to open Hire on Demo and met four stops in a row, none of them visible to any test: a package that was never authorized, a rate that could not be authorized, a Founder sign-in that had been wiped, and a package that cannot go on sale. Each lived in the gap between two pieces that were tested apart. The local chain test in this contract runs the real Pricing service, the real database definitions and the real Digital Marketing manifest together, so these stops are found at the desk, not on Demo.

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC183-R001 | [DEFECT, H, BLOCKER] A Founder can authorize a rate and a package on Demo. Billing sends the platform tenant to the Constitutional Engine on every Pricing action, and a failure names its reason in the log. |
| WC183-R002 | [DEFECT, H, BLOCKER] The Digital Marketing Starter package can be put on sale. The components it sells are declared AVAILABLE in the admitted agent declaration, by the Founder's WC-169 R014 decision. |
| WC183-R003 | [DEFECT, H] A deployment does not remove the Founder's password and authenticator; a Founder who has set them can authorize after any deployment without a repair. |
| WC183-R004 | [DEFECT, L] The Pricing screen does not offer the seeded illustrative package for submission, and a component error names the component, not an index. |
| WC183-R005 | [DEFECT, M] The Business Platform shows Hire "not available" only when no package is on sale, and the Founder is told which step is missing. |
| WC183-R006 | The Founder's publish chain (rate, package, authorize, put on sale, a Hire price in the catalogue) runs in Docker on a database built from the real init files, as the real billing role, with the real manifest and the real CE adapter. |

## Defect Register

| Id | Sev | Evidence | Root cause | Proposed or applied fix | Status |
|---|---|---|---|---|---|
| R001 | H | Founder screenshot "Pricing administration is unavailable" at 03:22 UTC; billing log `POST /internal/v1/pricing/drafts/3aacf042.../authorize 503` with `pricing_ce_evidence_unavailable`; no billing call reached the CE in 8 hours while Business Platform calls logged `ValidateAction ALLOW` | `ce_validator.py` called `ValidateAction` with no `x-tenant-id`; the CE answers Unauthenticated to that (`ConstitutionalEngineService.ValidateAction`). The failure log showed only the action name, so it looked like an outage. Every test used a stand-in CE that never checked | Billing sends `BILLING_PLATFORM_TENANT_ID` (the nil UUID, the platform tenant billing already uses elsewhere) on every call; the failure log carries the reason. CE test proves four pricing actions are allowed for that tenant; billing test proves the header is sent | Built; 4 CE tests, 4 billing validator tests, 256 pricing tests passed |
| R002 | H | Local chain test: authorize passes, then `activate_for_sale` raises `PackageComponentNotAvailable`; the manifest declares `CONTENT_PLAN`, `CONTENT_DRAFT`, `CONTENT_ASSET`, `SOCIAL_PUBLICATION`, `SOCIAL_OBSERVATION` and `PROACTIVE_MESSAGE` as `DEFAULT_OFF` | Billing puts a package on sale only when every component is AVAILABLE (architecture 6.11). WC-169 R014 reserved the switch-on as the Founder's decision, applied as a new agent version, and it was never applied. The runbook package cannot be sold without it | Founder decision needed: declare the six components AVAILABLE (as a new agent version that the Founder approves) or sell a package of fewer components. Nothing is switched on without the Founder's word. The chain test models the decision with a temporary manifest copy and proves the same package then opens for sale and appears in the catalogue at 59,900 paise | Test built; fix waits for the Founder |
| R003 | H | Keycloak read-only check: the Founder user `yogesh.khandge@dlaisd.com` was created 2026-11-30 02:24 UTC with no credentials and no required actions; log `LOGIN_ERROR invalid_user_credentials` at 03:05, 03:08, 03:15, 03:17, 03:18; the Founder had set both on 25 Nov | The Demo realm is applied with `kc.sh import --override true` on every deployment, which replaces users that are not in the file. The Founder's Google-linked user is not | Proposed: apply the realm settings (clients, flows, roles) without replacing users, proved with a real Keycloak in Docker; until then, after each deployment run the one-time required-actions repair. Repaired today with a temporary admin job; the Founder set a new password and authenticator at 03:16 UTC | Groomed; repaired by hand today; not built |
| R004 | L | Founder screenshot: the Founder opened the seeded `STARTER` (id `136a0000-...-0007`, labelled illustrative, 7 components including `AD_BOOST`, 2,000 rupees) and got `components[6].recipe[0].threadId: Thread whatsapp_template_utility has no active Founder-authorized catalogue entry` | The seeded illustrative draft is a normal package version, so it can be simulated and submitted; its error text names a list index | Hide or block submission of a version marked ILLUSTRATIVE_NOT_FOR_SALE; name the component and link to Rates in the error | Groomed; not built |
| R005 | M | Demo: customer B sees "Review Hire" disabled with "Hire opens once the monthly price is set up"; billing catalogue answered 200 with no package; database: one package version (seed `STARTER`, SIMULATED) and no `bundle_profiles` row | Correct behaviour while nothing is on sale. The Founder has no screen that says which of the steps (rate, package, authorization, sale) is missing | Show the Founder a publish checklist on the Packages page | Groomed; not built |
| R006 | n/a | `scripts/test-wc179-trial-chain-postgres.sh`: 7 passed (the 6 existing Trial and runtime tests plus the new publish chain) | The chain had no test | `tests/billing-engine/test_wc183_hire_publish_chain_postgres.py` added to the script | Built and tested |

## Not Defects (recorded so they are not re-tested)

| Item | Finding |
|---|---|
| The `whatsapp_template_utility` rate error | Documented Founder step (runbook step 4: authorize the three cost threads first); the rate is now submitted |
| The "effective from" error | The field was typed as 11 Nov 2026, in the past; leaving it blank means effective now |
| The sign-in loop before 03:16 | A stale Keycloak page and no stored password (R003); after the Founder set both, step-up passed |

## Authority And Scope

In scope: Docker-only local tests, the Billing and test changes in this PR, read-only Demo reads and the temporary Keycloak repair job already described. Out of scope: switching components on (the Founder's decision, R002), authorizing or publishing anything on the Founder's behalf, Production, real customers, real money.

## Stop Conditions

- A fix would weaken a trust rule or tenant isolation.
- A change would switch on a component the Founder did not name.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-11-30 | Walk | Customer B explored Hire on Demo (disabled; no package on sale); database and billing-log reads proved nothing was published; the Founder's authorize attempts found R001 and R003 |
| 2026-11-30 | Local build | R001 fix and tests; R006 chain test; CE tests for four pricing actions |
| 2026-11-30 | Docker validation | Chain script 7 passed (6 existing, 1 new); billing validator 4 passed; billing pricing tests 256 passed; CE new tests 4 passed; ruff clean on the changed Python; csharpier clean |
| 2026-11-30 | Disclosure | Temporary Keycloak admin jobs read and then flagged the Founder's user (required actions only, no secret read) and were deleted; one throwaway copy of the database-read script lived in /tmp |

## Next Local Round

The customer side of Hire: quote, checkout, payment and the activation of the employment, against a stand-in for Razorpay, on the same real-database chain.

## Follow-up 2026-11-30 (after the deployment of run 46358605273): R001 had a second cause

| Item | Finding |
|---|---|
| Symptom | The Founder authorized a rate on the deployed Demo and again saw "Pricing administration is unavailable" (billing 503) |
| Evidence | The new log line showed `reason=denied` (my own wording for "no cause", which was wrong); the Constitutional Engine logged no pricing call at all; a probe run inside the live billing app (`az containerapp exec`, one call to `CE.validate_action`) raised `IndexError: 2` at `ce_validator.py:44`, `Path(__file__).parents[2]` |
| Root cause | In the image the module is `/app/ce_validator.py`, which has no grandparent directory. The loader built a source-checkout path for the proto even when the proto sits beside the module, so it raised before the call. The missing tenant header (first cause) was real but was never reached. No test ran the module at the image's depth, and the chain test injected a stand-in CE |
| Fix | The source-checkout path is computed only when the local proto is absent; the failure log names the exception type and says `denied` only for a real refusal |
| Proof | `test_the_validator_loads_its_contract_in_the_image_layout` fails on the old code with the live `IndexError: 2` and passes after; `test_the_log_names_the_real_reason`; billing pricing tests 258 passed |
| Lesson recorded | A fix proved only with stand-ins is not proved. The first R001 fix passed every local test and did not change Demo; the cause was only found by running the real call inside the deployed container |
| Second layer found behind the first | Billing's image copied `architecture/reference/proto/constitutional_service.proto`, which has no `DcmCategory`, while the adapter uses `DCM_CATEGORY_*` and the `dcm_category` field, so the call would have raised `AttributeError` one line after the loader. The engine itself, the Business Platform, the AI Runtime and the Professional Runtime all carry one identical proto (the engine's own). Billing now copies that one |
| Other services (audit, same class of fault) | Scanned every service module for repository-layout paths and checked each Dockerfile copies what its loader reads. Professional Runtime, AI Runtime and the Digital Marketing agent are sound. `tests/pipeline/test_image_layout_paths.py` now fails on a new reach above a service directory, on a proto copy that differs from the engine's, and on a proto missing a name the adapter uses |
| Finding F7 (latent, not fixed here) | `billing-engine/procurement/founder_action.py` writes Founder actions to `/security/FOUNDER-ACTIONS.md`, a repository file that is not in the image, so a procurement runway alert cannot reach the Founder there. Recorded in the guard test's allowlist and taken by WC-186 (a Founder action inbox) |
| Finding F8 (specification) | The architecture reference proto lacks the DCM types and differs from the engine's proto; the specification owner (Enterprise Architect office) should bring it in line. Not edited here |
| Third layer, found by testing the deployed fix (PR #676) inside the live app | After the second deployment the same probe returned `TypeError: the 'package' argument is required to perform a relative import for '.app.proto.constitutional_service_pb2'`. `grpc.protos_and_services` takes a path relative to an entry on `sys.path` (its documentation says so); both Billing and the Professional Runtime passed an absolute path. Billing now puts the proto's directory on `sys.path` and passes the bare file name, and so does the Professional Runtime (same latent fault, no failure logged yet). The test fake now behaves like grpc (rejects an absolute path with the live message) and `test_no_service_passes_an_absolute_path_to_grpc_protos` forbids the pattern in every service |
| Why three layers were found one deployment at a time | Each local test replaced the next real piece (the engine, the proto compiler) with a stand-in. The real `grpcio-tools` cannot be installed in the sandbox (PyPI is unreachable), so the only real proof is the call from inside the deployed container; from now on a fix to this adapter is not reported as working until that probe returns an Allow |
