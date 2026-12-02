# WC-190 - Returning Customers, Secret Visibility And Demo Revisit Checks

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-190 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-192 (Demo rollout recovery: what a returning customer meets), follows WC-188 and WC-189 |
| Status | BUILT and tested in Docker together; the live proof is a Founder-started deployment followed by the Demo revisit walk (see Implementation Record) |
| Founder assignment | Current conversation, 2026-12-02: "append these points to table, create a new work contract for these defects. Implement all defects fixes and then proceed with docker testing for all fixes together to save time and money instead of doing testing for each fix. do not run pre checks on commit and let it happen on pr." |
| Founder decisions (2026-12-02) | Re-link is a Founder-approved action after the customer's fresh Google sign-in; Key Vault screen lists names, versions and who/when, shows identifiers in full, shows a credential as last four characters plus a fingerprint, and shows it in full only after a fresh Google sign-in with an audit line; Razorpay: build the key check and diagnostics only, no guessed fix; Emergency Stop becomes a small quiet control and the text overlap is fixed, the full redesign (D14) stays later |
| Baseline | `origin/main` at `9e66d64c` (merge of PR #681) |
| Method | Throwaway customers (run `s12010e60`) on Demo build `9e66d64c`, Azure Log Analytics, Keycloak and platform database reads with the Founder's approval (2026-12-02), code reading |
| Constitutional basis | C-005, C-023, C-026, C-049, C-059, C-063, C-065 |

## Defects (the walk of 2026-12-01 plus the two the Founder reported on 2026-12-02)

| Id | Defect | Evidence | Proposed fix | Requirement |
|---|---|---|---|---|
| 1 | Paid Hire cannot complete: Razorpay Test Mode answers "Payment could not be completed" | Five runs 14:00 to 14:25 UTC on 2026-12-01: `POST /v1/standard_checkout/payments/create/ajax` answered 500 `SERVER_ERROR`, source `internal`; our `hire-checkout` answered 200 each time with key `rzp_test_Th7z...`; payments worked at 01:26 and 01:50 and `capture_reconciliation` timed out calling Razorpay 8 times from 13:56 | Cause not proved. Key check (R004) and Razorpay dashboard comparison first; no guessed fix | R004 (diagnostics only) |
| 2 | Sign-in start fails about 40 percent of the time (503 `IDENTITY_DEPENDENCY_UNAVAILABLE`), retry fails too | 12 or more `identity.provider_start.protocol_incomplete` log events in pairs; `returnedPath /api/auth/signin`, `csrfCookiePresent true`: a csrf-rejected start (the page's own csrf fetch races the script's and the cookie holds the other token); the walk helper retried with the same token and then got 429 | Every attempt reads a fresh csrf token, the page settles first, 429 waits longer; the start log says whether the csrf was rejected | R007 |
| 3 | Walk scripts drifted from the screens: `hire.mjs` fails at the review step, Razorpay Continue not clicked, `/employment-contract` is "Page not found" without a contract | Screenshots `t9d-hireB/hire-03` ("Loading your billing details..."), `t16-hireB`; walk finding for `/employment-contract` | Wait for the billing form, save a name and state when empty, click Continue by role twice, record a provider failure, drop the route that needs a contract id | R008 |
| 4 | The synthetic-customer launcher fails: `FileNotFoundError: demo.parameters.json` | The launcher ran the utility from `/scripts`, the utility reads a repo-relative path | The utility resolves the path from its own file; the launcher mounts the repository root at `/repo` and runs from it | R009 |
| 5 | The Trial reply's evidence stays "pending" | Reply #2 `evidenceState: PENDING` and no evidence record about 15 minutes after completion; `ConversationRuntimeEventIngestion` says "PR evidence is not CE confirmation; the customer projection remains pending" and no code ever sets RECORDED for a professional reply | By design today: a Constitutional Engine confirmation path for professional replies does not exist. Needs a Founder decision on the confirmation design (see Open Questions) | R010 (Founder-reserved) |
| 6 | Workspace layout and Emergency Stop | Screenshot `t6-firstmessage/firstmessage.png`: conversation dock drawn over the calendar layers panel at 1366x900; the Emergency Stop is a large red button. Cause: the three-column layout was chosen from the window width, but with the conversation panel open the workspace is about 620px wide | Layout follows the workspace width (container query); Emergency Stop is a small quiet pill that turns red only when used | R006 |
| 7 | Registered customers are shown as visitors after sign-in | Rupali Khandge registered 2026-11-28 20:58 (Operations, Customers: "Registered", last active = registered time). Her Keycloak user was created 2026-11-30 05:49:36 UTC (read from `waooaw_keycloak`); the platform holds no binding or registration for that Keycloak id (read under row security); about 35 deployments 2026-11-19 to 11-29 logged "Realm 'waooaw' already exists. Removing it before import" (every user wiped); Business Platform logged `Customer session decision kind=registration-required` 20 times 03:50 to 03:57 UTC on 2026-12-02. Membership is keyed on Keycloak issuer and `sub` (`CustomerWorkspaceProvisioningService.cs`). Re-registering is refused because the number belongs to the old account | Founder-approved re-link (R001); a deployment that changes the id of a kept user stops (R002) | R001, R002 |
| 7b | Synthetic testing never covers returning customers | The utility only creates and deletes; every run deletes its customers at the end | Persistent customers in named states that `delete --all` keeps, a revisit journey and an id check after every deployment (R005) | R005 |
| 8 | The Founder cannot see or check secrets | The Key Vault screen is write-only: it answers only `SAVED`, cannot list names, and the app keeps the value it read at its last start with no sign of it | List with version and last update, reveal rules, key check, restart hint (R003, R004) | R003, R004 |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC190-R001 | A registered customer whose Keycloak user was deleted and created again is recognised after the Founder re-links the account to the new sign-in. The Founder action (Operations, Customers, "Re-link sign-in") needs a fresh step-up, asks Keycloak which one enabled, email-verified user holds the customer's stored Google subject, retires the old binding and binds the same login method and account to that user in one transaction, and changes nothing when the answer is none, more than one, already current, already bound to another account, or the registration is not a completed account |
| WC190-R002 | A deployment stops when a user that was kept by the realm import no longer has its Keycloak id after the import |
| WC190-R003 | The Key Vault screen lists secret names with type, last update and who wrote them; shows an identifier in full and a credential as its last four characters, length and fingerprint with its version history; shows a credential in full only after a fresh Google or multi-factor sign-in, logs the name and version of every reveal and never the value; says that a changed value reaches an app only when it restarts or is deployed; a save returns the version |
| WC190-R004 | The Founder can ask whether the Razorpay key pair in the vault is accepted: one read-only call to Razorpay, answered as OK, refused, provider error, timeout or unreachable with the key id and mode and never a secret |
| WC190-R005 | Persistent throwaway customers (run id `persistentNN`, states registered, trial, hire, paused) survive `delete --all` unless asked, `verify-persistent` names any whose Keycloak id changed or is missing, and a revisit journey signs each in and checks it is recognised and still has what its state says |
| WC190-R006 | The workspace layout follows the width of the workspace so the layers panel is never drawn under the conversation dock, and Emergency Stop is a small quiet control that is red only when used |
| WC190-R007 | The sign-in start used by the walk reads a fresh csrf token on every attempt, waits for the page to settle and waits longer after a 429; the web sign-in start log says whether the csrf token was rejected |
| WC190-R008 | The Hire walk waits for the billing form, saves a name and state when empty, clicks Razorpay Continue by role, records a provider failure, and the page walk no longer visits a route that needs a contract id |
| WC190-R009 | The throwaway-customer launcher runs the utility from the repository root and the utility finds its parameters file from its own location |
| WC190-R010 | The Trial and Hire reply evidence stays pending until a Founder-approved Constitutional Engine confirmation exists (Founder decision) |

## Evidence And Root Cause

| Item | Evidence |
|---|---|
| Visitor shown for a registered customer | Log lines `Customer session decision kind=registration-required` (20) and `no-binding` (2) 2026-12-02 03:50 to 03:57 UTC; `CustomerMembershipMiddleware.LogSessionDecision` |
| Keycloak side | `waooaw_keycloak.user_entity`: the Google user `5d100aa2...` created 2026-11-30 05:49:36 UTC with one Google link; real users by creation date 2026-11-21 (1, no Google link), 2026-11-30 (2, Google), 2026-12-01 (1, Google); none before 2026-11-30 |
| Platform side | `identity.actor_bindings` and `identity.registrations` for that issuer and subject: 0 and none (read as the Business Platform role, with the actor settings, in a read-only transaction) |
| Wipes | `job-demo-keycloak-migration` log: "Realm 'waooaw' already exists. Removing it before import" on about 35 executions 2026-11-19 to 2026-11-29; the user-preserving import first appears 2026-11-30 09:44 ("Users kept: 5") and 2026-12-01 09:28 ("Users kept: 11") |
| Returning customers that survived | Throwaway customers registered on 2026-12-01 before the 09:07 deployment were recognised after it, one with an Active Hire |
| Secrets | `web/app/api/admin/azure-key-vault/route.ts` answered only `SAVED`; the billing engine reads `razorpay-test-key-id`, `razorpay-test-key-secret` and `razorpay-test-webhook-secret` by name without a version |
| Not caused here | The Key Vault secret-sync failures in the system log are only from 2026-11-27 12:29 to 12:35 UTC |

## What Was Built

| Requirement | Change |
|---|---|
| WC190-R001 | `infrastructure/postgres/init/99zzzzzzzz-wc190-01-operator-sign-in-relink.sql` (two narrow functions, no new role or policy), `SignInRelinkService`, `OperationsSignInRelinkController`, `VerifiedIdentityProofAdapter.FindUsersByProviderSubjectAsync`, the proxy allow-list, the "Re-link sign-in" button with step-up and resume |
| WC190-R002 | `keycloak_migration` job verification compares each kept user's id after the import |
| WC190-R003 | `web/lib/key-vault-view.ts`, `key-vault-access.ts`, `GET /api/admin/azure-key-vault`, `/reveal`, `AzureKeyVaultSecrets`, the writer's confirmation text |
| WC190-R004 | `web/lib/razorpay-check.ts`, `/api/admin/azure-key-vault/razorpay-check`, the "Test Razorpay keys" button |
| WC190-R005 | `scripts/demo_synthetic_customer.py` (`create --persistent`, `verify-persistent`, `delete --all` keeps them), `tests/demo-customer-walk/revisit.mjs`, `JOURNEY=revisit` |
| WC190-R006 | `globals.css`: `.op-shell` container query, quiet `.stop-control`; `EmergencyStop` state attribute |
| WC190-R007 | `tests/demo-customer-walk/signin.mjs`, the sign-in start log field `csrfRejected` |
| WC190-R008 | `tests/demo-customer-walk/hire.mjs`, `walk.mjs` |
| WC190-R009 | `scripts/run_demo_synthetic_customer.sh`, `scripts/demo_synthetic_customer.py` |
| WC190-R010 | Not built: needs the Founder decision below |

## Authority And Scope

In scope, Demo and the repository: the requirements above, and one dependency override (`ws` 8.23.0 in `web/package.json` and the lockfile) because the TypeScript dependency scan failed on a new high advisory (GHSA-37g9-w4hg-h9qr, in the test tool `jsdom`) that WC-190 did not cause and that would block every pull request; the Founder asked for it in this pull request (2026-12-02). Out of scope: the full workspace redesign (WC-188 D14), the Constitutional Engine confirmation of professional replies (R010), a guessed fix for the Razorpay 500 (the cause is not proved), a restart button for apps that use a changed secret (needs Azure management permission that the Key Vault sign-in does not carry), and any Production change. Nothing here authorizes a deployment, a Start, provider activation or a pull request merge; the Founder starts every deployment and merges every pull request. The re-link changes identity data, so it is Founder-only with a fresh step-up, writes no secret and logs only the registration id, the outcome and a correlation id.

## Stop Conditions

- The re-link would bind a sign-in that already belongs to another account, or Keycloak does not name exactly one enabled, email-verified user: nothing is changed.
- The deployment guard finds a kept user with a different id: the Keycloak job fails before the platform starts using the realm.
- A reveal without a fresh sign-in, or by anyone but the authorized Founder Azure sign-in: refused.

## Open Questions For The Founder

| Id | Question |
|---|---|
| Q1 (R010) | Open. Option A, the Constitutional Engine confirms each reply: customer messages already pass through the engine once each (`AuthorizeAndRecordAsync` in `ConversationService`), so a reply would add one more engine call and one stored row; no external per-call charge, the engine app already runs, the cost is the design and the build. Option B, the label says honestly what pending means, costs nothing |
| Q2 (R001) | Decided 2026-12-02: repair, not reset. Three real Founder-side accounts are affected or to be checked: Rupali Khandge (registered 2026-11-28), the registered Yogesh Khandge (2026-11-27, a Gmail address ending @gmail.com, number ending 3575), and yogeshk7377@gmail.com (a Keycloak user created 2026-12-01 12:57 UTC with a Google link, no platform account). yogeshkhandge@gmail.com has no Keycloak user, so it has not signed in since the wipe: it signs in once, then is re-linked if it is the registered Yogesh. After this is deployed the Founder presses "Re-link sign-in" on each Registered row; the answer says what was found |
| Q3 (R003) | Decided 2026-12-02: kept aside as technical debt (one Founder only, no plan to add more). The reveal audit line carries the secret name and version; turning on Key Vault diagnostics to record who is a later infrastructure change |

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-02 | Build | R001 to R009 built; R010 waits for Q1 |
| 2026-12-02 | Docker tests, run together once | Business Platform (real PostgreSQL, whole project): 4814 passed, 0 failed, including the 26 directory and re-link tests that apply both migrations twice. Web: `tsc` clean, `eslint --max-warnings 0` clean, jest 1811 passed and 4 skipped in the final full run (an earlier full run found 3 test-selector mistakes in the new component test and a stray brace in the stylesheet, which the pre-checks caught; both were fixed and a stylesheet brace-balance test added). Pipeline: the five files this contract touches pass (103); the whole `tests/pipeline` folder gives 2941 passed and 36 failed, and the same 36 fail on a clean `origin/main` (14 in the udcp, autonomous-runner, magic-LLM and acceptance files, 21 in `test_batch_lifecycle_extended.py` which need `gh`, which the Docker runner does not have, and `test_platform_state_violations_pass_for_the_repository_tree`, which the platform state refresh clears). Ledger validator passes |
| 2026-12-02 | Open | The live proof: after a Founder-started deployment, `create --persistent`, set each customer's state with the walk journeys, then `verify-persistent` and `JOURNEY=revisit` after every later deployment and Start; the Founder re-links the Demo customers with a changed sign-in |
