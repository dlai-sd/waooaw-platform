# ADR-060 - Founder Sign-In With Google Alone, Fresh Google Re-Sign-In For Founder Writes, And An Import That Never Deletes Users

**Status:** PROPOSED - awaiting Founder acceptance (the Founder reviews through the pull request)
**Date:** 2026-11-30
**Decision owner:** Enterprise Architecture (INST-004)
**Authorization:** Founder decisions of 2026-11-30, recorded verbatim in WC-186 R009: "yes, i dont see value of forced multistep authentication with password." and "Google re-sign in shall bring google account selection window and not the one that waooaw produced"
**Work Contract:** WC-186 (R009); WC-183 R003
**Constitutional basis:** C-023, C-059, C-063, C-065
**Drivers:** AD-009 (Security by Design)
**Preserved decisions:** ADR-003 (identity claims), ADR-048 (public identity edge), ADR-054 and ADR-055 (the Keycloak realm is shared with acceptance)
**Changes:** the Founder branch of the step-up rule in `PlatformRoles.HasStepUp` (WC-137, WC-167); the Keycloak realm import in the `keycloak_migration` job

## Plain-language summary (for the Founder)

You sign in with Google and nothing else: no password, no separate authenticator. When you authorize something that matters,
the platform asks you to sign in with Google again, and Google shows its own "choose an account" window; you never see the
Keycloak page with a Password box. That fresh Google sign-in counts as the strong sign-in for you, and only for you: the person
must have a verified Google email that is on the platform access list as Founder. Customers and every other staff role keep the
rule they have today.

A deployment can no longer remove your sign-in. Until now every deployment replaced the whole sign-in realm and every user in it,
which is why your password and authenticator vanished on 2026-11-30 and why a Production deployment would have deleted Production
users. From now on the deployment reads the existing users out first, puts them back, and stops with a clear message, before
changing anything, if it cannot. Your Keycloak user is also created from the access list with a fixed identity, so even a
Demo database reset leaves you able to sign in with Google and keeps the same identity the platform already knows.

**What you give up, stated plainly:** Google does not tell the platform whether your Google account used 2-step verification, so
the platform can no longer check that a second factor was used. **Recommended control (a Founder action, not something the
platform can do):** enforce 2-step verification, ideally a passkey or security key, on the company Google accounts in the Google
admin console, and keep the access list to named people.

## Context (verified on 2026-11-30)

1. **Confirmed.** `PlatformRoles.HasStepUp` (`PlatformAccessOptions.cs`) accepts a Founder write only with `auth_time` at most 5
   minutes old, `acr` 2 or 3, and `amr` containing `mfa`, `otp` or `webauthn`. A Google-only sign-in carries `acr` "1" and an empty
   `amr` (proved against a real Keycloak, see Evidence), so it can never meet the rule.
2. **Confirmed.** The step-up start (`StepUpCommand`) asks for `prompt=login`, `max_age=0`, `acr_values=2` with no identity-provider
   hint. For a session that came in through Google, Keycloak therefore shows its own "Please re-authenticate" page with a Password
   box (reproduced in the proof). The Founder never had a password.
3. **Confirmed.** The Terraform `keycloak_migration` job imported the realm with `kc.sh import --file ... --override true` on every
   deployment of every environment. Importing a realm deletes it and every user in it first; only users written in the file come
   back. The proof's control step shows the old command deleting an existing Founder user. The Demo database is dropped and
   recreated only when the deployment is started with `reset_demo_database`, which is off by default. Whether the first Demo
   deployment of 2026-11-30 was started with a reset is not recorded here; the import alone deletes users, so it is sufficient
   cause. Why the second deployment did not delete them is unknown and is not assumed to be explained by anything else.
4. **Confirmed.** The Business Platform binds a Founder's identity-provider subject at the first verified sign-in
   (`ResolveRolesAsync`); a later sign-in with the same email but another subject gets no role. A Keycloak user that is deleted and
   created again gets a new subject and would lock the Founder out.
5. Keycloak already writes the sign-in provider into the token as `idp` from its own session record (the
   `google_identity_provider_session` mapper in the Terraform realm; added to the local realm by this decision).

## Decision (proposed)

### A. Trust rule: a fresh Google sign-in is the strong sign-in for the Founder, and for no one else

`HasStepUp` accepts a write when the sign-in is fresh (`auth_time` within 5 minutes, at most 30 seconds in the future) **and** either:

1. the existing strong-method rule holds (acr 2 or 3 with `mfa`, `otp` or `webauthn`), unchanged, for everyone; **or**
2. all of these hold: the token's `idp` claim is exactly `google`; the email is present and `email_verified` is true with a valid
   subject; and the person holds the Founder role from the platform access list, that is, the identity that
   `PlatformRoleClaimsTransformation` adds from configuration matched on verified email and subject. A role named in the token
   is not the access list and is ignored.

No Keycloak flow change is needed, so no other role, client or flow gains a weaker path; the change is one claim check restricted to
the Founder. The `AgentAdmissionsController` keeps its own, older check, which this decision does not touch.

### B. The step-up goes straight to Google's account chooser

For a session whose ID or access token says `idp=google`, the sign-in start route rewrites the step-up request before NextAuth
builds the authorize URL: it adds `kc_idp_hint=google`, sets `prompt=select_account login` and `max_age=0`, and removes
`acr_values`. Keycloak then skips its own sign-in form, forwards the Google account-chooser prompt that the Google identity provider
is configured with (`prompt=select_account`), and returns a new `auth_time`. A session that did not come through Google keeps
the existing password-and-authenticator step-up. The choice only selects which sign-in page opens; the Business Platform alone
decides who may write.

### C. The realm import keeps users

The `keycloak_migration` job (every environment) now: reads the existing users out of Keycloak one file per user; stops if that
fails for any reason other than "the realm does not exist yet"; copies them into the import except service-account users, which the
realm's own clients and seed users recreate; adds each **seed user** only when no user with that username or email exists; imports
the whole set first into a throwaway in-memory database and stops, changing nothing, if that fails; imports it into the real
database (this still replaces realm settings, clients, flows and mappers, which is the point of the import); then reads the users
back and fails the job if any is missing. Seed users are the Demo service-account and Demo founder users already in the realm, plus
one **Founder user per `platform_access.founders` entry in every environment**: username and email equal to the Founder email,
email verified, no credentials, no required action, a fixed `id` derived from the email (`uuidv5`), so the user is linked to Google
at the first Google sign-in by the existing "verified email" first-login flow and keeps the same subject after any reset.

### Assumptions and limits

1. Google does not report whether 2-step verification was used. The platform therefore treats "this Google account, signed in again
   at Google's chooser within 5 minutes" as the strong sign-in; the strength of that second factor is a Google account setting the
   company controls (see the recommended control above).
2. A fresh Google sign-in proves a fresh Keycloak authentication through Google. Whether Google itself re-asked for a password or
   showed only the account chooser is Google's behaviour, which only a live read-back can show.
3. A stored Demo password user (`founder@waooaw.local`) keeps its stored password; the `DEMO_FOUNDER_PASSWORD` secret is applied
   only when that user is first created. Existing users are never overwritten from configuration.
4. A user that holds a role of a client or a group that the new realm file no longer contains makes the offline check fail, so the
   deployment stops before changing anything and names the problem; it is cleared by removing that mapping. This is deliberate.
5. The job reads every user through Keycloak's own export, one file per user; an environment with many thousands of users needs a
   fresh look at the job's 20-minute limit.
6. Keycloak sessions are not preserved by an import (unchanged); everyone signs in again after a deployment.

## Alternatives Considered

| Alternative | Decision |
|---|---|
| A1. Keep password and authenticator for the Founder | Rejected by the Founder: no value to him, and the import removes them anyway |
| A2. Set `acr` 2 and `amr` in Keycloak for a Google sign-in | Rejected: Keycloak would have to know the access list, and the mapper would raise assurance for every Google user, including customers |
| A3. Claim check in `HasStepUp` restricted to the Founder (chosen) | Accepted: one explicit rule, tested with refusals, no other role changes |
| A4. `kc.sh import --override false` (ignore existing) | Rejected: skips the whole realm once it exists, so client, flow and mapper changes would never be applied |
| A5. Keycloak partial import through the admin API | Rejected: needs an admin credential in the job, and cannot apply flows or realm settings |
| A6. Export users, import realm, import the exported users (chosen) | Accepted: uses Keycloak's own export and import, needs no extra tools in the image, and is guarded by an offline check and a read-back |
| A7. Seed users inside the realm file | Rejected: a seed with the same username as an existing user would fail the import or replace the user; seeds are separate files added only when absent |
| A8. Decide the step-up page from the Business Platform (is this person a Founder) | Rejected: the access token is often expired when a step-up is needed, and a failed lookup would send the Founder to the password page; the ID token of the session says how the person signed in |

## Consequences

**Positive:** the Founder signs in and authorizes with Google alone; a deployment cannot remove a user or a credential in any
environment; a database reset leaves the Founder able to sign in with the same identity.
**Negative:** the platform can no longer verify that a second factor was used for the Founder; the migration job is longer (four
Keycloak runs instead of one); a stale client or group mapping stops a deployment until it is cleared.

| Risk | Control |
|---|---|
| Founder's Google account is taken over | The Founder enforces 2-step verification, ideally a passkey or security key, on company Google accounts; the access list names people; every Founder write needs a Google sign-in at most 5 minutes old |
| A non-Founder Google user meets the Founder rule | The Founder role must come from the access list on verified email and subject; a role in the token, another provider, an unverified email or a stale sign-in is refused (unit tests) |
| The import deletes users | Users are read out first; the import is checked offline; the users are read back; an unexpected state stops the job before the import |
| A failure after the real import started | The job fails loudly after the read-back and Azure PostgreSQL point-in-time restore applies; the exported files exist only inside the job replica |
| Founder email on the access list does not match the Google email | The first Google sign-in creates a separate user that gets no Founder role; the access list is the single source |

## Evidence

`scripts/keycloak_google_signin_proof.sh` runs, in Docker, the pinned Keycloak image and PostgreSQL 16 with the real migration
script rendered from the Terraform module. A second realm plays Google under the alias `google` (same trust, prompt and first-login
flow as the real provider). It proves: the Founder user is created from the access list with the fixed id and no credentials; Google
alone signs the Founder in with `idp=google`, `acr` 1, no password and the same subject; the old step-up parameters reach the
Keycloak password page (the defect); the authorize request the real web route and NextAuth build for a Google session carries the
Google hint, `prompt=select_account login`, `max_age=0` and no `acr_values`, and Keycloak answers it with a redirect to the Google
broker and then to Google with `prompt=select_account`; a live Keycloak session cannot satisfy it (a new `auth_time`); the token meets
the `HasStepUp` rule for the Founder and not for another Google user or a token older than 5 minutes; a second import keeps the users,
the Google link and a password credential and re-applies realm settings; an import that cannot be applied stops before changing
anything; a database reset provisions the Founder again with the same subject; and the old `--override true` command deletes the
Founder user (control). **Not proved by the offline stand-in:** Google's own chooser and its handling of `prompt=select_account`,
and whether a Google account used 2-step verification; a live Demo read-back is required for the first, a Google admin setting
for the second.

## Architecture Fitness Checks

| ID | Check |
|---|---|
| F1 | `HasStepUp` is true for a fresh Google sign-in of a person holding the access-list Founder role, and false for a stale one, a person without the role, a role named only in the token, another provider, a different spelling of `google`, an unverified or missing email, and a non-Founder role |
| F2 | The step-up start for a Google session carries `kc_idp_hint`, `prompt=select_account login`, `max_age=0` and no `acr_values`; for any other session it is unchanged |
| F3 | The migration job never runs `kc.sh import --file ... --override true`, reads users out before it imports, checks the import on a throwaway database, and reads users back |
| F4 | After two imports and after a database reset the Founder user keeps the same subject and sign-in |

## Amendment 1 — Customer channel approval (2026-12-05, WC-196, Enterprise Architect ruling)

§A is extended by one case. A signed-in customer holding the OWNER role on their own membership may approve WhatsApp channel
access (ADR-023 Tier 4, portal) with a fresh Google sign-in: `auth_time` at most 5 minutes old, `idp` exactly `google`, and a
verified email. The explicit `AAL3_FRESH` claim and a strong sign-in (assurance level 2 or 3 with a one-time-code, multi-factor
or WebAuthn method) stay accepted. The rule applies only to that approval (`CustomerChannelApprovalStepUp`), never to lifecycle
or payment actions, to any other customer action, or to any other role; `HasLifecycleStepUp` and the workspace actions that
use `HasFreshAal3` are unchanged. The Keycloak flow is unchanged. The existing confirmed-phone-link check on the token subject
stays.

Residual risk: Google does not report whether 2-step verification was used, and `select_account` on a shared unlocked device
is one click. The 5-minute window and the OWNER-only scope are the mitigations.

Open gap (separate Work Contract): the workspace actions that use `HasFreshAal3` still need a claim no customer token carries.

| ID | Added fitness check |
|---|---|
| F5 | `CustomerChannelApprovalStepUp` is true for a fresh Google sign-in of the OWNER with a verified email, a strong sign-in, or the explicit assurance; false for a stale sign-in, a fresh sign-in that is not Google, a non-OWNER, an unverified or missing email, another provider, or an assurance-2 claim without a strong method |
| F6 | The Keycloak attribute `synthetic_idp` is admin-only and its mapper exists only where `acceptance_provisioner_enabled` is set, which only the Demo environment sets (`tests/pipeline/test_acceptance_infrastructure.py`) |
