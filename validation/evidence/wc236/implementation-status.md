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

## Gates that remain open (none is simulated here)
Live Demo journeys through the customer UI (trial, direct hire, trial to hire, stop and release), deployment through `deploy.yaml` with the new init files applied before Constitutional Engine and Business Platform, real WhatsApp behaviour, real-model competency, latency and provider cost, and the Founder decisions listed above.
