# Synthetic customer register

One row per persistent synthetic customer: its lifecycle state, what testing has changed, and the authority the Founder has recorded.
**No credential, one-time code, authenticator secret or session value is ever recorded here.** Credentials live only with the
Founder and in the approved 1Password item. Update the row whenever a run changes a customer's state.

| Ref | Username | Lifecycle state (observed) | Dossier | Registry coverage | State-changing authority | Last observed |
|---|---|---|---|---|---|---|
| customer-A | `acc-persistent05-a` | Registered, no trial, no hire, not profiled; eligible for a fresh trial (**reserved for the Dot's CQ-1 J1 trial and its J3 conversion; PIE makes no sign-in or change**) | **salon-new** (CQ-1) | Keycloak verified; tenant labelled, in registry run `persistent05` (verified 31 Dec 2026 after deployment, read-only registry route) | **Recorded for CQ-1 J1 then J3** (Founder, 1 Jan 2027, issue #806) | 31 Dec 2026; the Dot has signed in through 1Password (Founder report, not PIE-verified) |
| customer-B | `acc-persistent01-c` | Hire ACTIVE (plan Digital Marketing Agent Starter, locked price ₹1,800 incl. GST), relationship `a76d084c-5dc1-4982-a9ac-2d3ca6bddd0f`; allowance 0 of 47 units used (1 plan, 4 drafts, 4 assets, 4 observations, 4 publications, 30 proactive messages) | `dental-established` (CQ-1; originally proposed as Smile Craft Dental Clinic); hire setup for the persistent customers used a Pune dental clinic. **The Dot confirms in the workspace's "Our Business" that it is a dental business before the first assessment** | Keycloak verified; tenant `051befb7…` labelled, in registry run `persistent01`; the deployed sign-in check logged `AlreadyLabelled` (31 Dec 2026 08:22 UTC) | **Recorded for CQ-1 J4 (Founder, 1 Jan 2027); J4 blocked until employed inference has an enforceable currency limit** | 31 Dec 2026, read-only sign-ins (PIE) |
| customer-C | `acc-persistent04-a` | **Registered by PIE on 31 Dec 2026 08:29 UTC**; no trial, no hire (Marketplace offers the trial and an enabled Review Hire) | `restaurant-local` (CQ-1) | Keycloak verified; tenant `6efea580…` labelled **at creation** in registry run `persistent04` (the persistent-run rule of #778, with the 24-hour registration long expired) | **Recorded for CQ-1 J2 (Founder, 1 Jan 2027); J2 blocked until purchase readiness is on and the pinned layers are published** | 31 Dec 2026 (PIE) |
| persistent01 A, B, D | `acc-persistent01-a`, `-b`, `-d` | Hire ACTIVE (read-only check, 30 Dec 2026) | not recorded | Keycloak verified; registry not individually checked | None recorded | 30 Dec 2026 (PIE) |
| persistent02 A to D, persistent03 A to D | `acc-persistent02-*`, `acc-persistent03-*` | `-a` of each: Keycloak user exists but **not registered** (answered as a visitor, 31 Dec 2026); others not inspected | not recorded | Keycloak verified; not checked | None recorded | 31 Dec 2026 (PIE, read-only, `-a` only) |

## Eligible customers by journey (31 December 2026)

| Journey | Customer | Why eligible | Notes |
|---|---|---|---|
| Read-only exploration (zero model turns) | customer-A, B or C | all signed in, labelled | customer-A only when the Dot is not using it |
| DMA trial and profiling | **customer-A** | registered, fresh trial, labelled | the single fresh trial is preserved for the Dot |
| Trial-to-hire conversion | **customer-A**, after its trial | same customer and dossier | not available until the trial exists |
| Direct hiring and induction | **customer-C** | registered, no trial, no hire, labelled at creation | the hire consumes its eligibility; payment in test mode only |
| Professional intelligence and active employment | **customer-B** | hire ACTIVE, 47 allowance units unused, labelled | a conversation spends model allowance and can change the professional's memory |
| Targeted defect retest | the customer named in the issue | | model turns only where the finding needs them |
| Paid qualification exercise QX-1 | a **throwaway** customer | **Closed** (31 Dec 2026 to 1 Jan 2027); none of A, B or C was touched; closure figures in `register/spend.md`. The CQ-1 assignments below apply now | see `register/spend.md` |

## Authentication status (kept apart on purpose)

| Capability | Status | Evidence |
|---|---|---|
| Synthetic sign-in works through ordinary browser steps (Q01) | **Verified by PIE** on customer-A and customer-B, 31 Dec 2026; reported by the Founder for the Dot on customer-A | `validation/evidence/wc234/qualification-report.md`; the Dot's run is the Founder's report, not PIE-verified |
| Credential entry through the approved 1Password item (Q02) | Reported by the Founder as working for customer-A, not independently qualified | Founder report |
| Session continuity across separate Dot activities (Q03) | Reported by the Dot (1 Jan 2027, issue #806): same-day continuity and supervised fill succeeded; not PIE-verified | the Dot's report |
| **Unattended authentication**: re-authentication after expiry (Q04) and scheduled runs with the Founder away (Q05) | **Blocked, not qualified** (the Dot, 1 Jan 2027): one approved-credential reuse request published an approval card and returned cancelled, and no login happened. CQ-1 therefore uses **secure attended sign-in** (the Founder supports it); no alternative credential store and no automation is introduced | the Dot's report, issue #806 |

A successful sign-in is therefore not unattended authentication. Recurring autonomous testing is not operational until Q04 and Q05 pass; CQ-1 runs attended.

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

GitHub issues with the **Synthetic finding** form (`../README.md`). The Dot now comments in the CQ-1 coordination issue #806 (1 January 2027), which is the authoritative record for CQ-1 findings, engineering responses and retests.

## Concurrent activity

The Dot's 31 December unattended authentication experiment on customer-A has ended without submitting credentials (the Dot, 1 January 2027). For CQ-1 the Dot uses customer-A for J1 and J3; **PIE makes no sign-in attempt with customer-A.** Do not start a second testing activity on a customer another activity is using.

## State change log

| Date (UTC) | Customer | From | To | Run | Authority |
|---|---|---|---|---|---|
| 31 Dec 2026 08:29 UTC | customer-C (`persistent04-a`) | visitor (Keycloak user, never registered) | registered | PIE, existing `registerfull` journey, zero model turns, no payment, no external message | Founder instruction of 31 December 2026 ("identify a dedicated eligible synthetic Customer C"); registration only |

## CQ-1 assignments and authority (1 January 2027; issue #806)

| Ref | Journey | Dossier | State-changing authority |
|---|---|---|---|
| customer-A | J1 DMA trial, then J3 conversion | salon-new | Recorded by the Founder (A4): start the trial once, then hire in test mode |
| customer-B | J4 continuing relationship | dental-established | Recorded (A4); **J4 blocked** until the employed turns are bounded |
| customer-C | J2 direct hire | restaurant-local | Recorded (A4): hire in test mode once; **J2 blocked** until purchase readiness is on and the pinned layers are published |
| customer-D | J5 irreversible stop | a distinct dossier chosen at creation | Recorded (A4). **Does not exist yet**; it is created with the existing tooling when J5 is otherwise ready, and its credential is stored by the Founder in a new 1Password item. It is used for the irreversible stop and for nothing else |

No credential is recorded here. Sign-in is attended; the approved 1Password item names for A, B and C are stated by the Founder in issue #806. WhatsApp is out of scope for every CQ-1 journey.
