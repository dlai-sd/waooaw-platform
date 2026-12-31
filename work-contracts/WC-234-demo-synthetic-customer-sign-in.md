# WC-234 - Demo-only synthetic customer sign-in

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010) prepares and implements; the Founder accepts and merges |
| Status | **IMPLEMENTATION AUTHORISED BY THE FOUNDER (30 December 2026)** as a narrowly scoped change; the Founder's WC-233 closure gate was relaxed in writing ("proceed with new work"). Founder merge approval is required. Any productive code beyond this scope needs Founder approval |
| Number | WC-234. `SPRINT-REGISTRY.md` ends at WC-232 and WC-233 is the previous programme; WC-168 to WC-173 stay reserved |
| Roadmap | Not listed in `ROADMAP.md`. Roadmap deviation: stated to the Founder at assignment; the Founder's written implementation authority is recorded here. `ROADMAP.md` is not edited |
| Pull request | One separate, narrowly scoped PR against `main`, titled `feat(auth): enable Demo-only synthetic customer sign-in`. No expansion of WC-233 |
| Non-negotiable constraint | `deploy.yaml` is not modified. Deployment to Demo uses the existing `deploy.yaml` workflow only; UAT and Production stay untouched |

## Authority And Scope

**Purpose.** Let `waooawSyntheticTester` and other independent browser agents sign in to WAOOAW Demo through ordinary
browser interactions, so recurring customer-experience testing needs no console script, cookie transfer or engineer.

**Authorised behaviour.**

1. A visible **Synthetic Customer Sign-in** command on the Demo login page that starts the existing Keycloak
   username/password flow (the existing `keycloak` NextAuth provider, so no Keycloak redirect URI or realm change).
2. The entry is enabled only when the web runtime's `WAOOAW_ENVIRONMENT` is `demo`, enforced server-side at sign-in start
   and again at the callback. An absent or unrecognised environment is not Demo (fail closed).
3. A session is issued through this entry only for a recognised synthetic identity: a reserved `@synthetic.waooaw.test`
   address and an `acc-` username, the identity the existing provisioner (`scripts/demo_synthetic_customer.py`) mints.
   Any other identity is refused before a session exists.
4. After sign-in the customer lands where the existing login journey sends them, by lifecycle state.
5. Password validation, MFA and step-up, rate limiting and brute-force protection, session lifetimes, refresh, expiry,
   logout, and Google/Facebook sign-in are not changed.
6. Fix the timing race in `tests/ai-runtime/test_hosted_providers.py::test_probe_verifier_accepts_the_business_platform_signer_byte_for_byte`
   (Founder: "include this on WC234"). A test change only.

**Exclusions.** No deployment workflow, Terraform, infrastructure, Keycloak realm, session lifetime or MFA change; no new
dependency, service, vault or 1Password integration; no Dot-specific API; no change, deletion or reprovisioning of any
synthetic customer; no unrelated refactoring.

**Owning components.** `web/lib/synthetic-sign-in.ts` (new), `web/app/api/auth/[...nextauth]/route.ts`,
`web/lib/auth.ts` (a `signIn` callback), `web/lib/oidc-transaction.ts`, `web/lib/web-session-store.ts` (intent type),
`web/components/auth/LoginView.tsx`, `web/components/auth/SignInCommand.tsx`.

## Inputs

- Founder implementation authority of 30 December 2026 (acceptance criteria AC01 to AC12, Dot qualification Q01 to Q08).
- PIE read-only authentication assessment (session lifetimes, persistence, expiry behaviour observed on Demo).
- Existing persistent synthetic customers: Customer A `acc-persistent05-a` (registered, no profiling), Customer B
  `acc-persistent01-c` (active hire and workspace). Credentials are held privately by the Founder; none is in the repository.
- `standards/ENGINEERING-DELIVERY-PROCESS.md` for preparation, signed commits, exact-head binding, CI and release.

## Canonical Requirement Index

| ID | Requirement | Acceptance |
|---|---|---|
| WC234-R001 | The Demo login page shows a visible Synthetic Customer Sign-in command using standard username and password fields (password-manager compatible); other environments render nothing | AC01, AC04, AC12 |
| WC234-R002 | Sign-in start through this entry is refused server-side (400 `IDENTITY_ACTION_DENIED`) outside Demo, when the environment is unknown, and for any provider other than the existing Keycloak one | AC07 |
| WC234-R003 | At the callback, a session is issued through this entry only in Demo and only for a recognised synthetic identity; non-synthetic, malformed or absent claims fail closed | AC06 |
| WC234-R004 | MFA and step-up, rate limiting, session lifetimes, refresh, expiry, logout, and Google and Facebook behaviour are unchanged, proved by the existing authentication tests passing unmodified | AC05, AC08, AC09 |
| WC234-R005 | Existing Customer A keeps its registered fresh-trial-eligible state and Customer B keeps its active hire and workspace after signing in through the entry (live Demo browser proof after deployment) | AC02, AC03 |
| WC234-R006 | Existing synthetic safeguards (trial, hire, billing, professional interaction, external delivery) and diagnostic evidence (logs, audit records, correlation identifiers) are verified unchanged by read-only inspection; no real payment or external message is initiated | AC10, AC11 |
| WC234-R007 | The ai-runtime signer test uses one timestamp and no longer races a second boundary | Founder instruction |
| WC234-R008 | Technical debt is recorded, not resolved: the repository realm file states a 24-hour SSO maximum while the live cookie expires after 8 hours; the Business Platform autonomous-event concurrency test is flaky; the synthetic identity check uses the email and username shape rather than the Business Platform registry | Founder instruction |
| WC234-R009 | The change touches no deployment workflow, infrastructure, realm or synthetic customer data, and the protected-boundary check passes | Founder constraints |
| WC234-R010 | Engineering productivity is measured and reported against the WC-233 baseline without new benchmarking infrastructure | Founder section 9 |
| WC234-R011 | Dot qualification Q01 to Q08 is supported and recorded separately from PIE-verified acceptance; recurring autonomous testing is not declared operational until Q04 and Q05 pass; Dot limitations are recorded without speculative WAOOAW changes | Founder section 8 |
| WC234-R012 | Synthetic safeguards cannot be lost to the 24-hour registration window: a persistent synthetic customer (run `persistentNN`, still active) stays eligible for the synthetic tenant label after the window, both when its tenant is created and, for an existing unlabelled tenant, at its next sign-in; a throwaway, deactivated or unregistered subject is never labelled; the sign-in step does nothing when the registry is off and never fails a session (Founder authority of 31 December 2026, "implement the minimum permanent correction if confirmed") | Founder instruction of 31 December 2026 |

## Design Notes

- **Existing provider reused.** A new NextAuth provider id would need a new Keycloak redirect URI (infrastructure). The new
  `SYNTHETIC_LOGIN` intent rides the existing `keycloak` provider and the existing `/login` callback path; the OIDC
  transaction envelope is encrypted and opaque, so no database change is needed.
- **Callback enforcement.** The callback handler runs inside an `AsyncLocalStorage` scope when the consumed transaction
  carries `SYNTHETIC_LOGIN`; the NextAuth `signIn` callback returns false inside that scope unless Demo and synthetic.
  Outside the scope the callback returns true, as before.
- **Label gap (R012).** A tenant is labelled synthetic only when it is created, and only from an unexpired registration (24 hours). A persistent customer whose tenant was created after the window, or before the setting was on, stayed unlabelled and unprotected by the delivery gate, and nothing relabelled it. The correction is the narrowest that closes it: the label rule accepts a persistent run's registration beyond the window (one shared pattern, `PostgresSyntheticAcceptanceRegistry.PersistentRunPattern`), and `GET /api/v1/identity/session` calls the idempotent `EnsureTenantLabelAsync` for the signed-in customer's tenant. No database, grant, workflow or infrastructure change; the application role keeps INSERT only on the label table. ADR-055 decision 4 is not edited here; its 24-hour bound still applies to every throwaway run.
- **Known limitation (R008).** The authoritative synthetic registry lives in the Business Platform and is not queryable from
  the web runtime without new productive code. The shape check is the narrower substitute; the stronger lookup needs Founder
  approval.

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** NO

This adds a Demo-only sign-in entry for test agents. It adds no customer-facing agent skill, prompt, conversation or channel.

## Definition Of Done

1. All eleven requirements PASS at the exact candidate commit with named evidence, or are truthfully BLOCKED or
   FOUNDER_RESERVED. R005 and R011 evidence follows Demo deployment and is recorded after it.
2. Docker evidence: web type check, lint, authentication jest suites, the ai-runtime test file, ledger validation.
3. Hosted PR CI and main CI green; deployed to Demo only through `deploy.yaml`.
4. Exact-head author review; Founder merge approval.

## Stop Conditions

Stop and ask the Founder if the change needs: any workflow, Terraform, realm, redirect-URI or session-lifetime change; a new
dependency or service; a Business Platform change; reprovisioning a synthetic customer; an MFA or rate-limit change; or
any behaviour affecting UAT or Production.
