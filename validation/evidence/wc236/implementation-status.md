# WC-236 implementation status (1 January 2027)

Authority: Founder implementation direction of 1 January 2027 (contract "Founder implementation corrections"). The ledger keeps every requirement PLANNED: a requirement becomes PASS only at the exact final candidate commit with the consolidated Docker log and, where the contract says so, a live Demo journey through the customer UI. Nothing here is deployed, published, activated or paid for.

## Consolidated Docker campaign (local, runner images of this repository)

| Group | Result on this candidate |
|---|---|
| Business Platform .NET (affected classes, real Postgres) and build with warnings as errors | 1010 tests, all pass after the repairs below |
| Constitutional Engine .NET | 415 of 415 pass |
| Professional Runtime pytest | 3013 passed, 33 skipped (Postgres-only), 1 expected failure |
| DMA pytest | 1751 passed |
| Billing Engine pytest | 1320 passed, 155 skipped (Postgres-only) |
| AI Runtime and trust layer pytest | 625 passed |
| Postgres-backed WC-236 tests (billing, professional runtime, AI Runtime) on throwaway databases built from the init chain | all pass |
| Repository pipeline, constitutional and platform groups | the same 24 failures as clean `origin/main`; no new failure except the derived files refreshed in the same change (engineering map, platform state, protected boundary record) |

Defects the campaign found and this change repaired: goal status predicate and version binding (R021); a dropped class line in the planner module; missing `USAGE` on schema `business` for the AI Runtime login on the new effective stop state (R019); stale tests that encoded the defective behaviour (R007 unreported cost, R003 refusal order, fixed dates); a manifest digest drift (the DMA Review Expert role now lives in the contract, not the digest-bound agent specification).

## Requirement coverage (implementation state; evidence state stays PLANNED)

| Requirement | State |
|---|---|
| R001, R003, R010, R012, R020, R022 | Implemented and locally tested: one profiling path for trial and hire, advice-only hire profile, welcome and agenda, outcome-aware planner with repeat suppression, per-stage degradation with cause, durable per-relationship turn lease. The lease is mutual exclusion, not arrival-order FIFO across workers |
| R002, R007, R008, R016 (recovery half) | Implemented and locally tested: hire pass and setup-grant reservation, exposure versus consumption, flag-gated hold reconciliation, result recovery without redispatch, missing rate fails visibly. Reconciliation is off by default; the grace period is Founder-reserved |
| R004, R011, R012, R013, R015, R017 | Implemented and locally tested: package fit only after diagnosis, independent competency cases (synthetic output only), one expression stage, binding read-back, the DMA Review Expert role in the contract. Real-model assessment, the WhatsApp wording comparison and reviewer qualification stay FOUNDER_RESERVED or deferred |
| R005, R021 | Implemented and locally tested: exact-trial conversion, one conversion per trial, carry-over healing, carried facts consumed with provenance, purchase readiness before payment, goal status ACCEPTED with VERIFIED decision. Purchase readiness, purging of a converted trial and the carried-fact reconfirm age are switches that default off (Founder decision) |
| R009, R018 | Implemented and locally tested: effective value, source and precedence in the Founder switch view, one consistency register with a deterministic check. D1, D4, D5, D6 and moving the admission out of the test fixtures are Founder-reserved or pending |
| R019 | Implemented and locally tested: versioned effective stop state, truthful pending, release without reviving halted work, repeated stop. The WhatsApp gap between the adapter's last fence check and the provider response is not fenced |
| R006 | Trial suites unchanged except tests that encoded defective behaviour; regression proof is the campaign above; the live trial journey is a separate gate |
| R014 | Not retired. Four superseded paths are registered as PENDING_QUALIFICATION in `tests/fixtures/wc236-retirement-register.json`; they are removed only after the live qualification of their replacement |

## Independent review corrections (1 January 2027, same single PR)

Readiness kinds are kept apart: implementation readiness (code and targeted local tests, below), merge readiness (CI and Founder confirmation), release readiness (Demo qualification through the customer UI) and WC-236 completion (all 22 requirements evidenced). All 22 stay PLANNED.

| Review item | Disposition |
|---|---|
| 1 R020 ordering | Durable per-relationship order key (message acceptance sequence and the previous message's sequence) held with the lease in the existing planner state row; a message starts only after the earlier one is DONE or ABANDONED; restart, retry and replay resume their own place; no migration. Grace `TURN_ORDER_GRACE_SECONDS` default 120 is Founder-tunable |
| 2 WhatsApp stop boundary | Dispatch begin takes the relationship dispatch lock with the stop read; a stop before the send is NOT_SENT and the row is suppressed; already-dispatched rows are reported DISPATCHED_BEFORE_STOP and are never resent because of the stop; uncertain sends are reconciled from provider status under the original outbox id. The external-provider boundary is documented in `diag-batch1-stop-release.md` |
| 3 Migrations | Conversion uniqueness is always enforced for new rows and historical duplicates go to queryable quarantine ledgers; no historical carry-over is marked complete; stop-state mutation is verified against the exact current stop evidence and tenant with real application roles; wallet migration ownership fixed for the update job. Prerequisites, order, compatibility and rollback are in the status notes of `diag-batch1`, `diag-batch2` and `diag-batch3` |
| 4 Protected boundary | Record refreshed for the five migrations only; Founder confirmation pending |
| 5 Converted trials | Trial authority and entitlement close at conversion; customer-owned understanding is retained; no purge (`PurgeConvertedTrial` stays off) |
| 6 Purchase readiness | Mandatory safeguard; off only until qualified on Demo; the Demo procedure is in `diag-batch3-trial-to-hire.md`; Founder decision below |
| 7 Reconciliation grace | Computed from the system timings at about 10 minutes (default set, reconciliation still off); expiry only moves a hold to UNKNOWN with an obligation, and settle or release now require outcome evidence keyed by the original reservation |
| 8 D1, D4, D5, D6 | D1 decided by governed admission (only admitted skills are offered); D5 decided (primary-subtag vocabulary, a language is claimed only with a qualified reviewer, none yet); D6 provider-neutral capability class recorded and checked, enforcement stays observe until a binding is verified; D4 check added, publication stays a Founder decision |
| 9 PR #803 | Already MERGED at `3c1e5dae`; nothing to close. #804 contains its head |

Targeted local evidence for these corrections: Business Platform 1868 of 1868 and Constitutional Engine 415 of 415 (.NET, real Postgres); Professional Runtime 3019, AI Runtime 626 and DMA 1751 passed; the Postgres-backed billing (5), professional-runtime (29) and AI Runtime (20) tests passed against throwaway databases built from the init chain; mypy strict clean for changed code; the init-chain lint reports the same pre-existing findings as `main` and none in the WC-236 files after the trigger fix.

Genuine Founder decisions that remain: publishing L3 v2 and v3 or the L4 drafts; enforcing the model policy per environment; admitting the two declared skills or claiming `mr`; whether purchase readiness defaults to enforced the moment the feature ships (recommended) or stays off until Demo qualification; the reconciliation grace value and enabling reconciliation; the turn-order grace; the protected-boundary confirmation; deployment order (migrations, then Billing, then Business Platform, Constitutional Engine, AI Runtime and Professional Runtime).

## Gates that remain open (none is simulated here)
Live Demo journeys through the customer UI (trial, direct hire, trial to hire, stop and release), deployment through `deploy.yaml` with the new init files applied before Constitutional Engine and Business Platform, real WhatsApp behaviour, real-model competency, latency and provider cost, and the Founder decisions listed above.
