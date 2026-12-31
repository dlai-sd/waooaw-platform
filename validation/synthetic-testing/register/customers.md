# Synthetic customer register

One row per persistent synthetic customer: its lifecycle state, what testing has changed, and the authority the Founder has recorded.
**No credential, one-time code, authenticator secret or session value is ever recorded here.** Credentials live only with the
Founder and in the approved 1Password item. Update the row whenever a run changes a customer's state.

| Ref | Username | Lifecycle state (observed) | Dossier | Registry coverage | State-changing authority | Last observed |
|---|---|---|---|---|---|---|
| customer-A | `acc-persistent05-a` | Registered, no trial, no hire, not profiled; eligible for a fresh trial | not yet assigned (proposed `salon-new`) | Created by the provisioner, which fails when the synthetic marker is not registered; **re-verification pending** | **None recorded** | 31 Dec 2026, live sign-in through the Synthetic Customer Sign-in (PIE) |
| customer-B | `acc-persistent01-c` | Hire ACTIVE, relationship `a76d084c-5dc1-4982-a9ac-2d3ca6bddd0f`, workspace reachable | the business profiled at hire time (not recorded here; read it in the workspace) | as customer-A; **re-verification pending** | **None recorded** | 31 Dec 2026, live sign-in (PIE) |
| persistent01 A, B, D | `acc-persistent01-a`, `-b`, `-d` | Hire ACTIVE (read-only check, 30 Dec 2026) | not recorded | as above | None recorded | 30 Dec 2026 (PIE) |
| persistent02 to 04 | `acc-persistent02-*` to `acc-persistent04-*` | Not inspected | not recorded | as above | None recorded | never |

Notes:
- Both customer-A and customer-B were created by the existing provisioner (`scripts/demo_synthetic_customer.py`) and verified by `verify-persistent`; neither was created, changed or deleted by the sign-in work. A customer is never deleted by testing.
- **Autonomous state-changing testing is not authorised** until the registry coverage of the customer has been verified (PIE) and the Founder has written the authority and the budgets into the last two columns. Until then every instruction runs read-only for that customer, which means `dma-trial`, `direct-hire` and `trial-to-hire` are blocked for it and only `professional-intelligence` (conversation inside the existing allowance) and `explore-and-retest` apply, and only for customer-B.
- A fresh trial can be started once per customer. Starting it is recorded here as a state change (the row moves to `TRIAL`) and the customer cannot return to "eligible for a fresh trial".
- The label in `/workspaces/.synthetic-customers/*.json` (`A` to `D`) is the provisioner's own order and is not the same as the refs above.

## State change log

| Date (UTC) | Customer | From | To | Run | Authority |
|---|---|---|---|---|---|
| (none yet) | | | | | |
