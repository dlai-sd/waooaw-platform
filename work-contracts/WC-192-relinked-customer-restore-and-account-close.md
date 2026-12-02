# WC-192 - Relinked Customer Restore And Account Close

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-192 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-194 (Demo rollout recovery), follows WC-190 (R001 re-link) and WC-191 |
| Status | BUILT and tested in Docker together (restore); account close NOT built, see Open Questions; the live proof is a Founder-started deployment followed by the Rupali repair |
| Founder assignment | Current conversation, 2026-12-02: "option C. Ensure fix is surgeon precision. we dont want to disturb registration/login/logout which we streamlined after lot of efforts." and, after the options were explained, "Safe repair now, Close customer in the same PR" |
| Baseline | `origin/main` at `5a849a43` (merge of PR #683) |
| Constitutional basis | C-005, C-023, C-026, C-059, C-063 |

## Problem

After the WC-190 re-link, Rupali Khandge is recognised (the session is "ready") but Profile, Settings and the workspace layout answer 404 `IDENTITY_RESOURCE_NOT_ACCESSIBLE`. Evidence, Demo logs 2026-12-02 09:26 to 09:35 UTC: 10 session decisions `ready`, then `/api/v1/identity/profile`, `/identity/settings` and `/identity/settings/workspace-layout` each answered 404. Cause: the re-link moved the sign-in binding to the new Keycloak id, but the customer's completed registration (name, profile, verified number) and portal settings are stored under the original id, and completed registrations are immutable and visible only to their own id by row security. The profile pages look the registration up by the sign-in id and find none.

## Design

| Decision | Choice and reason |
|---|---|
| Repair | Put the customer's ORIGINAL Keycloak id back (a Keycloak user with the original id and the same Google link), then turn the original sign-in binding back on. The profile, settings, registration and number claim stay exactly as they were |
| What changes in the platform | One database function (`identity.operator_relink_sign_in`) gains one case: called with the same old and new subject, a RETIRED binding is turned back on and the binding of the same login method that is ACTIVE is retired. No table, policy or grant changes: the ACTIVE binding is found through the existing `runtime_account_read` policy (WC-188), which already lets `identity_resolver_owner` read the ACTIVE bindings of one account when an account is set and no subject is, and it is retired through the existing `actor_scope` policy by naming its subject, as WC-190 does for the old binding. The deployment's identity-policy check therefore sees nothing new |
| What does not change | Registration, login, logout, the registration completion rules, the duplicate-number rules, the unique indexes, the completed-registration guard, the customer-facing session resolution and every other function and policy |
| Founder action | The existing "Re-link sign-in" button: when Keycloak holds the customer's original id again, it answers "Done. The customer's original sign-in is back on" (outcome `RESTORED`). A different id can be re-linked only from an ACTIVE binding, as before |
| Why not re-registration | Letting a returning customer register again and get the old account back means changing account creation, the duplicate-number refusal and the login-method uniqueness, the most hardened part of the platform. Production never wipes users (WC-190 R002 stops a deployment that changes a kept user's id), so this is a recovery path for a rare event and belongs to the Founder |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC192-R001 | When Keycloak holds a customer's original sign-in id again, the Founder's Re-link turns the original binding back on and retires the replacement binding of the same login method in one transaction, changes no other binding or account, restores the caller's transaction settings, and answers `RESTORED`; an already ACTIVE original answers `ALREADY_CURRENT`; a re-link to a different id from a retired binding answers `NOT_ELIGIBLE` and changes nothing |
| WC192-R002 | The restore adds no table, policy or grant (the deployment's identity-policy check is unchanged), leaves the application role with no visible binding, restores `app.identity_issuer`, `app.identity_subject` and `app.identity_account` on every path including failure, and the migration applies twice without error |
| WC192-R003 | Account close (Founder-reserved): see Open Questions Q1 |

## Authority And Scope

In scope: the database function and policy, the service outcome, the controller answer, the screen message, the runbook line, and (after the Founder starts a deployment) the Demo repair of Rupali Khandge: her Keycloak user is created again under its original id with its Google link, then the Founder presses Re-link. Out of scope: any change to registration, login, logout, session resolution, duplicate-number rules or completed-registration immutability; any Production change. Nothing here authorizes a deployment, a Start, or a pull request merge; the Founder starts every deployment and merges every pull request. The Demo Keycloak change reuses the method used for yogeshk7377@gmail.com on 2026-12-02 (a temporary job with the Founder's Azure sign-in, deleted afterwards).

## Stop Conditions

- The restore would retire or activate a binding of another account: not possible, the policy shows only one login method and the function checks it.
- Keycloak does not name exactly one enabled, email-verified user: nothing is changed (WC-190).
- The migration cannot apply twice: the pull request does not go forward.

## Open Questions For The Founder

| Id | Question |
|---|---|
| Q1 (R003) | Close customer is not built. Reading the schema shows it cannot be a small step: a completed registration is immutable, its number and email claims are unique indexes over completed rows, and the account, sign-in link, login method and registration refer to each other with restricting links, so releasing a number or erasing personal data needs a redesign of completed registrations (for example, turning the personal fields of a closed registration into a one-way fingerprint) with its own contract and tests. A reversible "deactivate" (account and membership inactive, sign-in retired, Keycloak user disabled) is smaller but does not release the number. Decision needed: deactivate only, full erasure redesign, or neither for now |

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-02 | Build | R001 and R002 built; R003 waits for Q1 |
| 2026-12-02 | Docker tests, run together once | Business Platform (real PostgreSQL, whole project): 4828 passed, 0 failed (4 new restore cases in `SignInRelinkPostgresTests`, migration applied twice). Web: `tsc` clean, `eslint --max-warnings 0` clean, jest 1812 passed and 4 skipped. Pipeline (whole `tests/pipeline`): 2961 passed, 16 failed: 15 in `test_batch_lifecycle_extended.py` (need `gh`, missing in the runner, the same on a clean `origin/main`) and the platform-state test, which the state refresh clears. An earlier run of the pipeline policy test failed on a draft that added a row-security policy; the deployment's identity-policy check accepts only the known policies, so the migration was rewritten to reuse `runtime_account_read` and add none |
| 2026-12-02 | Open | The live proof: after a Founder-started deployment, Rupali Khandge's Keycloak user is created again under its original id (the method used for yogeshk7377@gmail.com), the Founder presses "Re-link sign-in" on her row and sees "original sign-in is back on", she signs in and Profile, Settings and Billing open; Q1 decision |
