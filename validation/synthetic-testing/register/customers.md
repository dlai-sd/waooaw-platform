# Synthetic customer register

One row per persistent synthetic customer: its lifecycle state, what testing has changed, and the authority the Founder has recorded.
**No credential, one-time code, authenticator secret or session value is ever recorded here.** Credentials live only with the
Founder and in the approved 1Password item. Update the row whenever a run changes a customer's state.

| Ref | Username | Lifecycle state (observed) | Dossier | Registry coverage | State-changing authority | Last observed |
|---|---|---|---|---|---|---|
| customer-A | `acc-persistent05-a` | Registered, no trial, no hire, not profiled; eligible for a fresh trial | not yet assigned (proposed `salon-new`) | Keycloak: verified 31 Dec 2026 (see below). Business Platform registry and tenant label: **NOT VERIFIED** (see below) | **None recorded** | 31 Dec 2026, live sign-in (PIE). The Dot has since authenticated it through 1Password (reported by the Founder, not PIE-verified) |
| customer-B | `acc-persistent01-c` | Hire ACTIVE, relationship `a76d084c-5dc1-4982-a9ac-2d3ca6bddd0f`, workspace reachable | the business profiled at hire time (not recorded here; read it in the workspace) | as customer-A: Keycloak verified, registry and tenant label **NOT VERIFIED** | **None recorded** | 31 Dec 2026, live sign-in (PIE) |
| persistent01 A, B, D | `acc-persistent01-a`, `-b`, `-d` | Hire ACTIVE (read-only check, 30 Dec 2026) | not recorded | Keycloak verified; registry **NOT VERIFIED** | None recorded | 30 Dec 2026 (PIE) |
| persistent02 to 04 | `acc-persistent02-*` to `acc-persistent04-*` | Not inspected | not recorded | Keycloak verified (persistent02 A to D, 03 A to D, 04 A); registry **NOT VERIFIED** | None recorded | never |

## Authentication status (kept apart on purpose)

| Capability | Status | Evidence |
|---|---|---|
| Synthetic sign-in works through ordinary browser steps (Q01) | **Verified by PIE** on customer-A and customer-B, 31 Dec 2026; reported by the Founder for the Dot on customer-A | `validation/evidence/wc234/qualification-report.md`; the Dot's run is the Founder's report, not PIE-verified |
| Credential entry through the approved 1Password item (Q02) | Reported by the Founder as working for customer-A, not independently qualified | Founder report |
| Session continuity across separate Dot activities (Q03) | **Not yet qualified** | none |
| **Unattended authentication**: re-authentication after expiry (Q04) and scheduled runs with the Founder away (Q05) | **Not independently qualified.** The Dot's credential-reuse experiment on customer-A is in progress | none yet |

A successful sign-in is therefore not unattended authentication. Recurring autonomous testing is not operational until Q04 and Q05 pass.

## Identity and safeguard verification (PIE, 31 December 2026)

**Verified (read-only, `scripts/run_demo_synthetic_customer.sh verify-persistent`, which lists the members of the Keycloak group `synthetic` and compares user ids; no customer was signed in):** `acc-persistent05-a` and `acc-persistent01-c` exist in the Demo Keycloak realm as members of the `synthetic` group with unchanged user ids (14 of 14 persistent users reported OK, including both). Group membership is admin-managed; customers cannot join or edit it.

**Not verified, and why:** whether the Business Platform registry covers these customers. The authoritative data are `business.synthetic_subjects` (the registered Keycloak subject) and `business.synthetic_tenants` (the tenant label). Existing tooling offers no read path: the Demo database is private, Log Analytics holds only console logs (no registry events, no `waooaw.synthetic` span tag), and the only registry route (`POST .../synthetic-subjects`) writes when the subject is missing. PIE did not call it, because a missing identity would have been registered and then misreported as existing coverage. Coverage therefore remains **unverified**, not assumed.

**What the safeguards depend on** (so the verification can be completed later):

| Safeguard | Authority | Condition that matters |
|---|---|---|
| Delivery suppression to any recipient that is not a registered sandbox recipient (`SyntheticDeliveryGate`) | `business.synthetic_tenants` label of the customer's tenant | Feature setting `acceptance_synthetic_tenants_enabled` on (Demo only; absent means off) |
| Tenant labelled synthetic | Applied once, when the tenant is first created, from an active registration of the subject | The registration lasts 24 hours (`expires_at`); a customer whose tenant was created after that window, or while the setting was off, has **no label and is unprotected**, and nothing relabels it |
| WhatsApp per-minute limit for synthetic tenants, test verification code | Registry and the same setting | Same setting |
| Telemetry tag `waooaw.synthetic` and exclusion from business metrics | `IsSyntheticActorAsync` (subject row exists; expiry and deactivation are not checked) | Subject row present |

**Correction in progress (PR #778, WC-234 R012):** persistent customers keep label eligibility beyond the 24 hours, and the identity session labels an existing unlabelled tenant at the customer's next sign-in. Once deployed, the Business Platform logs one line per sign-in of a synthetic customer: `Synthetic tenant label at sign-in: AlreadyLabelled` (covered), `Written` (the gap existed and is repaired now) or, when neither line appears, the customer is not eligible (not registered, deactivated, or an expired throwaway). PIE reads that line from Log Analytics after signing in as customer-B (never as customer-A while the Dot's experiment runs) and records the outcome here. Customer-A is verified the same way after the Dot's experiment ends.

Notes:
- Both customer-A and customer-B were created by the existing provisioner (`scripts/demo_synthetic_customer.py`) and verified by `verify-persistent`; neither was created, changed or deleted by the sign-in work. A customer is never deleted by testing.
- **Autonomous state-changing testing is not authorised** until the registry coverage of the customer has been verified (PIE) and the Founder has written the authority and the budgets into the last two columns. Until then the only thing that may run is navigation and reading with zero model turns (the exploration mode of `explore-and-retest`). `dma-trial`, `direct-hire`, `trial-to-hire` and `professional-intelligence` are all blocked: a conversation with the professional is not read-only, because it spends the model allowance and can change the professional's memory.
- A fresh trial can be started once per customer. Starting it is recorded here as a state change (the row moves to `TRIAL`) and the customer cannot return to "eligible for a fresh trial".
- The label in `/workspaces/.synthetic-customers/*.json` (`A` to `D`) is the provisioner's own order and is not the same as the refs above.

## Reporting route

GitHub issues with the **Synthetic finding** form (`../README.md`). The Dot's GitHub access (open issues and comment only) is **not yet confirmed by the Founder**; until it is, the Dot gives the same fields to the Founder and PIE opens the issue and says so in its first comment.

## Concurrent activity

The Dot has scheduled its own unattended authentication experiment for customer-A (31 December 2026). **PIE makes no sign-in attempt with customer-A until the Founder says the experiment has ended.** Do not start a second testing activity on a customer another activity is using.

## State change log

| Date (UTC) | Customer | From | To | Run | Authority |
|---|---|---|---|---|---|
| (none yet) | | | | | |
