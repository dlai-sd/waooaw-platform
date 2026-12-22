# WC-226 - Commercial And Operational Readiness For Paying Customers

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Enterprise Architect (Office 04, INST-004), 2026-12-22 (revision 1) |
| Status | **ARCHITECTURAL DIRECTION ACCEPTED BY THE FOUNDER (2026-12-22); IMPLEMENTATION NOT AUTHORIZED.** This contract grants no implementation, deployment, spend, provider, credential or activation authority. The Chief Solution Architect (Office 05) grooms it; the Platform IT Expert (Office 10) implements only after the Founder separately authorises implementation in the current conversation |
| Founder approvals recorded (2026-12-22) | The G-1 and G-2 architectural direction including every safeguard (R041 to R051); F-6 (Production-only environment protection, no change to Demo and UAT); F-10 (mandatory safety prerequisites block turning real money on; Founder confirmations stay the Founder's); the deferral of S9 (R038 to R040 preserved, not a delivery obligation); Razorpay TEST-mode verification (R052) mandatory before commercial qualification, with separate execution authority; the verdict name `ENGINEERING_INCOMPLETE_BLOCKED`; all 53 requirements preserved; no further architectural investigation and no expansion of WC-226 |
| Baseline | `origin/main` = `a1a50a10` (PR #751 merged), 2026-12-22 |
| Founder assignments | Enterprise product maturity assignment and its corrections; the commercial and operational readiness assignment (ten areas, five buckets, WC-226 only for verified remaining engineering gaps); the cumulative instruction of 2026-12-22 adding seven investigation dimensions, and the accepted five-step plan (all recorded and dispositioned in `WC-226-investigation-and-instruction-traceability.md`, section 4) |
| Companion records | `work-contracts/WC-226-requirements.yaml` (ledger); `work-contracts/WC-226-investigation-and-instruction-traceability.md` (evidence, the seven dimensions, instruction reconciliation); `work-contracts/WC-226-handover-to-chief-solution-architect.md`; `strategy/WAOOAW-ENTERPRISE-PRODUCT-MATURITY-ASSESSMENT-2026-12-22.md` |
| Roadmap | `ROADMAP.md` is **not** edited; this contract serves the proposed roadmap milestones R2, R3, R4 and R5 of the assessment (section 11) and changes nothing until the Founder approves a revised roadmap |
| Existing initiatives | WC-224 (first DMA skill outcome proof) and WC-225 (common professional intelligence engine) continue unchanged. WC-172 (safe to charge real customers) and WC-192 are historical records and are **not recreated** |
| Hard boundaries | No live payment, provider activation, Production deployment, customer traffic, external action or spend is authorised. No commercial or constitutional decision is changed (including Founder decisions D2 and D6 and the Article XI position on the WC-213 removal operations) |

## 1. Business Problem And Outcome

**Problem.** WAOOAW has a broad, well-tested commercial stack, yet the repository holds no evidence that the platform can take real money, serve a paying customer and protect that customer when something fails. The institution cannot tell which launch blockers are engineering and which are Founder, provider or policy matters, and its own records disagree about it.

**Outcome.** The Founder can answer, from machine-checked evidence bound to an exact commit, whether WAOOAW is **commercially and operationally ready to serve real paying customers safely**, and every open item is correctly classed as engineering, verification, architectural opportunity, Founder decision or external dependency. The confirmed engineering gaps are closed, and the remaining items are owned.

**Measures of success (outcome level).** (1) No silent money-affecting failure: a billing halt, a provider runway breach or a realised-margin breach reaches a human. (2) No deployment can proceed while the Founder's emergency halt is set. (3) The trust-bundle headroom rule passes without exception. (4) The money path, lifecycle and emergency stop are verified end to end without live providers. (5) The commercial path runs for a synthetic second professional with no profession-specific code. (6) One qualification run gives the Founder a PASS, FAIL or NOT_EVIDENCED answer per item, reported against four distinct gates (engineering completion, operational qualification, commercial readiness, Founder go-live authorisation). Realised-margin work (S9) is deferred and is not part of these measures.

## 2. Evidence Summary (full evidence in the investigation file)

"No evidence found" means absence of evidence in the repository, never confirmed absence; live Azure, provider, merchant, DNS, mailbox and customer state cannot be inspected from the repository.

| Area | Verified (V) | Needs verification (N) | Founder or configuration (F) | External (X) | Confirmed engineering gap (G) |
|---|---|---|---|---|---|
| 1 Registration, trial, hire, activation | hire price from configured packages; quote lock; hire chain test | Keycloak proof, consent capture, trial settings as deployed | trial switches, package authorisation, **Production trial allowance entry** | identity providers | none |
| 2 Payment, invoicing, GST, refunds, renewals | signature, idempotency, numbering, credit notes, reconciliation, money gate | no test-merchant or real transaction found; wallet and ad-spend invoices untested | GST identity (set in Demo and UAT, deliberately unset in Production), Razorpay live | Razorpay, email provider | **G-3** (billing halt and runway notification) |
| 3 Pricing, entitlements, allowances, spend | Founder-configured pricing is the runtime source; no hard-coded price; credit guard | per-environment allocations, reservation expiry setting | packages and ceilings | none | **G-4** (profession coupling) |
| 4 Pause, resume, termination, data rights | lifecycle APIs, billing consequences, **web lifecycle controls** | no lifecycle journey spec; data-rights SLAs | refund policy versus D2; deletion timelines | none | account close is blocked (Article XI), not a ready gap |
| 5 Providers | adapters and switches exist | live use not evidenced | credentials, KYC, App Review | Meta, Google, Razorpay, email, models | none |
| 6 Emergency Stop and Production gates | CE latency test with stand-ins, stop barrier, Founder stop control, Production apply rejected | real-component end-to-end stop | Production GitHub environment and reviewers | none | **G-1** (deployment halt) |
| 7 Workload identity, security, recovery | issuer tests, CI scans, SBOM | dynamic scan job absent; restore drill never evidenced | RPO and RTO acceptance (INST-009) | none | **G-2** (trust-bundle headroom) |
| 8 Monitoring, incident, support | telemetry, alert rules by action-group reference, Founder alert feed | whether an action group reaches a person | recipients, on-call, mailboxes, policies | none | **G-3** (notification gap) |
| 9 Demo, UAT, Production | Demo deployed 2026-12-21 | UAT refresh not evidenced | UAT and Production authority | none | none |
| 10 Legal and commercial prerequisites | policies exist and render | consent capture end to end | counsel review, GST confirmation, domain | Razorpay KYC | none |

## 3. Classification Of Every Finding

| Class | Identifiers | Meaning |
|---|---|---|
| **Confirmed engineering gaps** | G-1 to G-4 | Confirmed by inspecting the code, workflow, configuration or test that would contain the capability |
| **Verification obligations** | V-1 to V-9 | Implemented, needing evidence; V-1 to V-8 can be produced offline in Docker and V-9 needs the Founder's TEST credential |
| **Architectural opportunities** | O-1 to O-7 | Assessed for business value; each is promoted, deferred or declined with a reason (section 6) |
| **Founder decisions** | F-1 to F-15 | Outside delegated architectural authority; each has a recommended resolution (section 12) |
| **External dependencies** | X-1 to X-7 | Providers and third parties (section 12) |

## 4. Confirmed Engineering Gaps: Recommended Solutions

### G-1 Deployment emergency halt is not integrated (C-001)

**Evidence.** Neither `.github/workflows/deploy.yaml` nor `environment-deployment.yaml` references a halt; `constitution/AGENT-ENTRY.md` lists "Emergency deployment halt: Pending integration in deploy.yaml (C-001)"; `constitution/PROJECT_STATE.md` records it as a Production blocker.

| Element | Content |
|---|---|
| **Recommended solution** | A first job `halt-gate` in both deploying workflows, and a re-check immediately before each mutating step, that every mutating job `needs`. The gate **reads the current halt state at run time through the repository-variables API** (never a snapshot taken when the run was triggered), and fails with a named reason, the recorded actor and the time. The flag is a **repository variable** `WAOOAW_EMERGENCY_HALT` (empty, or a JSON object `{haltId, reason, actor, at}`). A separate Founder-only dispatch workflow `emergency-halt.yaml` sets or clears it, requires a written reason, checks the actor against the Founder allow-list already used by `deploy.yaml`, and writes an audit record (a comment on a designated halt-log issue plus the run record). **If the halt state cannot be read, the gate fails closed** with `HALT_STATE_UNREADABLE`. Setting a halt also requests cancellation of queued and in-progress deployment runs on a best-effort basis and records which runs were targeted. Clearing requires the `haltId`, a reason and a cause reference, and after a clear the next deployment must start from a fresh plan (no plan approved before the halt is reused). The gate can only block, never enable |
| **What this protects, and what it does not** | **It protects only deployments that run through the enumerated mutating workflows,** and only at the points where it checks. **Staleness** is bounded by the interval between the last read and the mutation it guards, which the design keeps to one step. **A step already executing is not interrupted:** a running `apply` completes, and cancellation is best effort and can leave partial state, so after a halt the recovery path reads the actual state before any new plan. **It does not stop out-of-band changes** made outside these workflows (a person with cloud access, a CLI session) and **it does not stop runtime activity**, which the constitutional engine emergency stop covers. A GitHub API outage blocks deployment by design (fail closed). None of these limits is hidden |
| **Alternatives considered** | (a) Read the CE emergency-stop state from the deploy job: couples a CI workflow to a runtime service that may be down during an incident, and the 250 ms runtime stop is a different obligation from a deployment halt. (b) A GitHub environment protection rule: not scriptable as a flag, no reason capture, and Production does not yet have an environment. (c) A file in the repository: needs a commit to set, defeating the purpose. (d) Rely on workflow cancellation: not a gate, and leaves partial applies. **Chosen: (repository variable plus Founder-only workflow)** because it is immediate, auditable, independent of the runtime, and reuses the actor allow-list pattern |
| **Reuse** | Actor allow-list checks already in `deploy.yaml`; the `tests/pipeline/` static workflow test pattern; `actionlint` already run by the static workflow preflight |
| **Boundaries** | Workflow files plus the audit record. No runtime service, no CE change, no secret. Manual dispatch inputs cannot skip the gate. The mutating workflows are enumerated by a static test (every workflow with a cloud login, an apply or a release publish step), so a new one cannot be added without the gate. The mechanism's limits are stated in the row above |
| **Acceptance** | WC226-R001 to R005 |

### G-2 The workload-identity trust bundle is over its 4 KiB spare-room rule (regression of WC172-R009)

**Evidence.** `tests/constitutional/test_wid_issuer.py::test_grouped_route_grants_publish_every_grant_exactly_and_leave_headroom_in_the_secret` is XFAIL ("Accepted technical debt FR-16 of WC-220"), reproduced in the Docker runner on this baseline. `constitution/PROJECT_STATE.md` records the five inbox routes and the Professional Runtime contact gateway as waiting on it. The review `architecture/reference/components/workload-identity-trust-bundle-review.md` sets out options A to D.

| Element | Content |
|---|---|
| **Recommended solution** | **Option B of the review (retained): move route-grant rules out of the shared secret into one small policy secret per target service** (`wid-policy-<service>`), leaving only authority keys, certificates and a **policy manifest** in the shared bundle. The manifest records, per target, the expected policy `version` and a `digest` of its rules, so a service accepts calls only when its loaded policy matches the manifest (**policy-version consistency**). Rule growth then scales per service, not globally. Required properties: **rotation** follows the existing renewal cadence and publishes the new policy version before the manifest points to it, keeping the previous version until readers have confirmed; **fail closed**: a missing, unreadable, stale, malformed or mismatched policy denies every governed route for that target with a named reason, and never falls back to a permissive rule or to the old shared list once migrated; **migration** is phased with shadow comparison (publish alongside the shared list, switch readers per service, then remove rules from the shared bundle), each phase independently deployable; **rollback** returns a service to the shared list by a reader flag without reissuing anything, and the shared list is kept until the final phase is signed off; **authority preservation**: the set of `(caller, target, method, route, operation, contract_major)` grants is identical before and after, and no policy secret can grant more than the registry. Compaction (option A) may be a stopgap if the Founder prefers. An ADR-046 amendment records the choice and these properties |
| **Alternatives considered** | A compact grant format (five readers change, room gained is bounded and decays); C the review's third option as stated there; D relax the test (rejected: removes a safeguard and leaves the cap on the deploy path) |
| **Reuse** | `scripts/wid_issuer.py` and `scripts/workload_identity_issuance.py`, the grouped-grant expansion tests, the existing five readers, the exact-expansion assertion |
| **Boundaries** | Grant format and issuance only. **No new route is added by WC-226 except the five inbox grants and the contact gateway grant that the headroom enables, and only in fixtures until separately authorised.** WC-225's standing rule of no new workload route or grant is unchanged |
| **Acceptance** | WC226-R006 to R009 |

### G-3 Billing halt, provider runway and self-audit events reach no human

**Evidence (all confirmed in code).** (1) The billing self-audit sets `wbe:billing_halted` in Redis with no expiry when a bucket balance differs from the ledger by more than one paisa, and every wallet operation then returns 503 (`src/billing-engine/reconciliation/service.py`, `wallet/service.py`). (2) The self-audit then calls `FounderActionGenerator.maybe_create`, and the production adapter `_WBEFounderActionAdapter` in `src/billing-engine/main.py` **only logs a warning and returns False**. (3) The procurement runway generator writes to `security/FOUNDER-ACTIONS.md` at a repository-relative path (`procurement/founder_action.py`), but the billing image copies neither that file nor the `security/` directory (`src/billing-engine/Dockerfile`). (4) The Founder money alert feed carries payment, renewal, refund and reconciliation-discrepancy kinds only (`founder_sales_routes.py`); no halt and no runway kind. (5) No Terraform alert references the halt. Result: a self-audit discrepancy can stop customer payments and top-ups while only a warning line is written.

| Element | Content |
|---|---|
| **Recommended solution** | **Reuse the existing money-event feed and the Business Platform's `FounderAlertService`**, which already turns a billing feed event into one Founder alert with an action path. Add event kinds `BILLING_HALTED`, `PROVIDER_RUNWAY_LOW` and (with S9) `MARGIN_BELOW_FLOOR_REALISED` to the feed, with idempotent keys. Make the production adapter record the event durably and return True only when it did (so `founder_action_created` is truthful). Remove the runtime write to the repository file path. For push delivery add a structured log and metric plus an Azure scheduled-query alert rule that uses the **existing action-group-by-reference pattern** (`scheduler-monitoring.tf`, `whatsapp-monitoring.tf`). Halting semantics (C-004) are unchanged |
| **Alternatives considered** | (a) A new billing-to-BP internal route to push alerts: needs a new workload grant while G-2 is open, and duplicates the feed. (b) Persist a Founder action row in a new table: a second alert store. (c) Email or WhatsApp directly from billing: the email provider is unselected and the WhatsApp alert sender is closed. (d) Do nothing and rely on the Founder money screen: a pull surface that cannot show a flag held only in Redis. **Chosen: feed events plus an alert rule** because it adds no route, no table and no provider |
| **Reuse** | `FounderAlertService.cs`, `founder_sales_routes.py` event builder, `FounderAlerts.tsx`, Azure alert-rule Terraform pattern, `waooaw_live_margin_floor_breach` metric style in `wallet/spend_events.py` |
| **Boundaries** | No change to what halts billing or how it clears; no customer communication; no money movement; no new provider. The Founder-only clear path is exercised by test and, if absent, added inside this story with reason and audit |
| **Acceptance** | WC226-R010 to R015 |

### G-4 Profession-specific code in the commercial core, outside the generic-platform fence

**Evidence.** `FIT-GENERIC-PLATFORM` (`architecture/reference/ai-native/fitness-manifest.v1.yaml`) is enforced by `tests/contract/test_wc174_modes_and_boundaries.py`, whose scan covers `src/business-platform`, `src/professional-runtime` and `web` only. **`src/billing-engine` is outside it**, and it contains: a hard-coded `BILLING_PROFILE_REGISTRY_IDS = {"DIGITAL_MARKETING_LOCAL_SERVICE": "dma_v3"}` (`pricing/declarations.py:25`) although each manifest already declares `billingProfile`; a literal rule `thread_type == "DMA"` requiring usage attribution (`meter/service.py:132`), so a second professional's usage would silently skip that control; and the Terraform setting `TRIAL_FREE_UNITS = { DIGITAL_MARKETING_LOCAL_SERVICE = ... }` for Demo and UAT only, without which every trial start is refused (`TRIAL_CONFIG_MISSING`). **That setting is Founder-controlled commercial configuration and is correct as a control point**; the observation is that it is unvalidated against the admitted professional types and that **Production has no entry at all**.

| Element | Content |
|---|---|
| **Recommended solution** | (1) Extend the fence to `src/billing-engine` with an explicit baseline listing today's couplings so it can only shrink. (2) Resolve the billing-profile registry id from the admitted manifest's declared `billingProfile` (the manifest already carries it) instead of a literal map. (3) Require usage attribution for every thread type the thread catalogue marks professional-attributed, not the string "DMA". (4) **Keep spending authority Founder-controlled.** A professional declaration may name only which allowance unit kinds the professional can consume; it **never** grants quantities, funding ceilings or activation. Quantities, ceilings and per-environment activation stay Founder-set configuration (today the per-environment `TRIAL_FREE_UNITS` setting and the platform trial budget of ADR-072). The change is to make that configuration generic and validated against the admitted professional types, and to report any admitted type without a Founder-set allowance in a trial-enabled environment; with no Founder-set value the existing refusal `TRIAL_CONFIG_MISSING` stands |
| **Alternatives considered** | Leave as is until the second professional (rejected: couplings are cheapest to remove before a billing refactor and each is a silent control gap); rename "DMA" to a constant (rejected: still profession-named); a Founder screen for allowances (deferred: the existing per-environment configuration is the Founder's control point and is audited by pull request; no declaration may grant spending authority) |
| **Reuse** | The fence test and its baseline pattern; `employment-interface-manifest.v1.json` `billingProfile`; `load_declarations`; the thread catalogue; WC-225's synthetic Tutor and Agriculture fixtures where they exist (referenced, not duplicated) |
| **Boundaries** | DMA behaviour must be byte-for-byte unchanged on the existing suites; no pricing change; no new table |
| **Acceptance** | WC226-R016 to R020 |

## 5. Verification Obligations

| Id | Obligation | Offline evidence | Requirement |
|---|---|---|---|
| V-1 | Renewal, failed payment, grace, suspension, service-failure refund, credit note and reconciliation behave as one chain | One Postgres-backed chain test | WC226-R021 |
| V-2 | Razorpay event shapes are pinned for both webhook receivers (the Business Platform parser says the provider shape is unverified) | Event-contract fixtures from published documentation, labelled stand-ins | WC226-R022 |
| V-3 | Production composition injects concrete implementations where interfaces raise `NotImplementedError` | Composition-root test | WC226-R023 |
| V-4 | A payment without a GST identity still succeeds and is reported (decision D6 preserved) | Regression test | WC226-R024 |
| V-5 | Wallet top-up and third-party ad-spend invoice treatment | Tests encoding the tax professional's recorded treatment; blocked until F-3 | WC226-R025 |
| V-6 | Emergency stop across real constitutional engine, scheduler and billing meter | Docker-composed harness, rehearsal gate | WC226-R026 to R028 |
| V-7 | Lifecycle journey (pause, resume, terminate, change plan) and data-rights lifecycle with clocks; copy-of-data package | Journey spec, lifecycle tests, package test | WC226-R029 to R032 |
| V-8 | Automated qualification evidence replaces manual re-verification | Qualification gate and report | WC226-R033 to R037 |
| V-9 | Razorpay TEST-mode round trip (order, capture, webhook signature, refund, credit note) | Provider-in-the-loop, **needs the Founder's TEST credential and separate authorisation; moves no real money; required before commercial readiness, not before engineering completion** | WC226-R052 |

## 6. Architectural Opportunities And Their Disposition

Each opportunity was investigated against code and records (see the investigation file, section 3). Engineering is proposed only where it earns its place by measurable business value; everything else is stated as deferred or declined so it is not re-litigated.

| Id | Dimension | Finding | Disposition | Business value that justifies it (or the trigger to revisit) |
|---|---|---|---|---|
| O-1 | Sustainable architecture for platform and professional growth | The grant bundle grows globally per route; the generic-platform fence excludes billing; a single Postgres instance has a 40-slot connection budget with 15 reserved in Demo | **Promoted:** G-2 (per-service policy secrets) and G-4 (fence extension). **Observation only:** connection budget is a capacity and INST-009 decision, not engineering | Growth in routes and professionals stops requiring global security-format changes; second professional needs no billing edit |
| O-2 | Automated commercial and operational qualification | The validation catalogue, change-scope selection and per-contract qualification scripts exist; no commercial gate and no readiness evidence exists | **Promoted:** S8, built on the existing catalogue and the `qualify` script pattern, not a new framework | Converts the launch checklist from manual investigation (this assignment took five parallel reviews) into a repeatable PASS, FAIL or NOT_EVIDENCED run; the go-live evidence is current at every candidate |
| O-3 | Founder self-service configuration and operational control | Founder screens cover switches, pricing, providers, thresholds, trials, view-as, money gate. The switch catalogue holds only boolean and enumerated keys; GST identity and payment display settings are infrastructure code | **Promoted:** the Founder-only halt control (R002) and validation of the Founder-set trial allowance against the admitted professional types (R019, which adds no spending authority to any declaration). **Declined for now:** a typed settings screen for tax identity (config-as-code gives a pull-request audit trail, changes rarely, and the tax professional's confirmation is recorded). **Trigger to revisit:** more than three identity or payment-display changes in a quarter, or a second environment set | Self-service only where speed in an incident or in adding a professional matters |
| O-4 | Commercial unit economics and operational cost efficiency | Margin simulation and a live **modelled** floor-breach check exist (`pricing_admin.py`); trial economics and cost reports exist with measured trial cost; `platform_cost_ledger` records measured provider cost; **no realised paid-customer margin read model was found** | **Deferred until the first paying cohort (S9, R038 to R040).** The design and requirements are preserved but are **not a current delivery obligation of WC-226**. Measuring Azure infrastructure cost remains deferred (cloud authority, external) | Validates the price floor from the first customer; build only when a paying cohort exists and the Founder schedules it (F-14) |
| O-5 | AI-native operational intelligence within constitutional boundaries | The Platform Operations Agent v1.0 specification (skills for health monitoring, incident resolution, compliance audit, reasoning-trace intelligence; L1, L2, L3 Decision Space) is DRAFT, awaiting Enterprise Architect review and Founder approval; the money-event feed and structured events (R010 to R012) are the data substrate | **Deferred to roadmap milestone R3** with the trigger of at least one paying customer and 30 days of events. **Enterprise Architect action:** review the specification against the AI-native standard first. First slice, recommend-only: explain a reconciliation discrepancy, triage alerts, summarise a margin breach. No money movement, no customer message, no authority expansion | Reduces Founder triage time once there is event volume; building it earlier has no data to reason over |
| O-6 | Profession-independent commercial capabilities | The package, pricing and entitlement model is declaration-driven and mostly generic; the three couplings are G-4 | **Promoted:** G-4 | A second professional is commercially live by declaration alone |
| O-7 | Traceability to subsequent roadmap milestones | WC-226 contributes to R2, R3, R4 and R5 | **Done in section 11** | Each requirement names the milestone it advances |

## 7. Requirements

The ledger `work-contracts/WC-226-requirements.yaml` carries the evidence class, test plan, dependencies and residual risk of each row. Stories S1 to S9 map to the gaps and obligations above. **R041 to R053 were added after the Founder's final-review corrections**; they extend S1, S2, S5 and S8 and keep the original numbering of R001 to R040 stable for traceability. **R038 to R040 (S9) are deferred and are not delivery obligations.**

| Id | Requirement | Measurable acceptance |
|---|---|---|
| WC226-R001 | Every deployment dispatch, plan and apply, in every environment, checks the Founder halt flag before any mutating job (S1, G-1) | A static pipeline test asserts every mutating job in `deploy.yaml` and `environment-deployment.yaml` depends on a first halt-gate job; with the flag set the gate fails naming the reason, actor and time; with it clear, behaviour is unchanged; `actionlint` passes |
| WC226-R002 | A Founder-only halt and clear dispatch records actor, time and a mandatory written reason (S1) | A test proves only the allow-listed Founder actor can run it, a reason is required, and each change writes an append-only audit entry |
| WC226-R003 | The halt gate adds no authority: it can only block (S1) | A test proves no path from the halt workflow turns deployment, Production or money switches on |
| WC226-R004 | The design is recorded and reviewed before build (S1) | An ADR or amendment names the flag location, authority list and relationship to the CE emergency stop; Platform Architect and Enterprise Architect offices have reviewed it |
| WC226-R005 | The gate cannot be bypassed by a manual input or condition (S1) | A test fails if any dispatch input or `if` condition skips the gate |
| WC226-R006 | The trust bundle regains at least 4 KiB of spare room (S2, G-2) | The headroom test passes without xfail on the Demo fixture after six renewals, and the exact-expansion assertion shows every existing grant preserved |
| WC226-R007 | The five inbox grants and the contact gateway grant publish within the headroom, in fixtures only (S2) | A fixture adds them and the headroom test still passes; no live route is added |
| WC226-R008 | No regression in the five readers of the grant format (S2) | The billing-engine, ai-runtime, agent-adapters and professional-runtime suites and the `InferenceWorkload` .NET suite pass unchanged |
| WC226-R009 | ADR-046 is amended for the chosen option before build (S2) | The amendment is recorded by the Enterprise Architect office after the Founder chooses the direction (F-5) |
| WC226-R010 | A billing self-audit halt raises exactly one Founder alert through the existing feed (S3, G-3) | A test sets the halt through the self-audit and asserts one `BILLING_HALTED` feed event, one Founder alert with an action path to the money screen, and idempotency on repeat |
| WC226-R011 | A provider runway breach raises a Founder alert and no deployed code writes to a repository path (S3) | A test asserts a `PROVIDER_RUNWAY_LOW` event with the existing P0 and P1 mapping; a static test fails on any runtime write to `security/FOUNDER-ACTIONS.md` |
| WC226-R012 | The same events produce a metric and a scheduled-query alert rule that references an action group (S3) | `terraform validate` passes; a test pins the query digest and the action-group reference like the existing monitoring rules; the action group itself stays Founder configuration |
| WC226-R013 | The production Founder-action adapter returns True only when an event was durably recorded (S3) | Unit tests cover recorded, duplicate and failed cases |
| WC226-R014 | The Founder-only path to clear a billing halt is exercised with a reason and audit (S3) | A test clears a halt through that path; if none exists the Chief Solution Architect reports it in task 0 and the path is added within this story |
| WC226-R015 | Halting semantics are unchanged (C-004) (S3) | The existing halt and wallet suites pass unchanged; a regression test shows a mismatch still halts and a cleared halt resumes |
| WC226-R016 | The generic-platform fence covers `src/billing-engine` with an explicit baseline that can only shrink (S4, G-4) | The fence test scans the billing engine; the baseline lists today's couplings; adding a new profession name fails the test |
| WC226-R017 | The billing-profile registry id comes from the admitted manifest declaration, not a literal map (S4) | Existing DMA suites pass unchanged; a synthetic second manifest resolves its own id |
| WC226-R018 | Usage attribution is required for every professional-attributed thread type, not the string "DMA" (S4) | Tests with a synthetic type require attribution; the DMA behaviour is unchanged |
| WC226-R019 | Founder-controlled commercial allowances, funding ceilings and environment-specific activation are preserved, and the Founder-set trial allowance is validated against the admitted professional types (S4) | A professional declaration names only allowance unit kinds and grants no quantity, ceiling or activation; with no Founder-set value for an admitted type the existing `TRIAL_CONFIG_MISSING` refusal stands; Demo and UAT behave as today; a test proves a declaration carrying a quantity or ceiling is ignored or refused; the qualification reports any admitted type without a Founder-set allowance in a trial-enabled environment |
| WC226-R020 | A synthetic second professional passes the commercial path with no profession-specific code (S4) | Package, trial, hire quote and metered attribution tests run for the synthetic fixture in the billing and Business Platform suites; WC-225's synthetic fixtures are referenced if merged, otherwise a minimal fixture is added and later converged, never duplicated |
| WC226-R021 | One Postgres-backed chain proves renewal, failed payment, grace, suspension, service-failure refund, credit note and reconciliation (S5, V-1) | The chain passes; a seeded reconciliation discrepancy blocks a new charge until resolved with a reason; credit-note numbering stays gapless |
| WC226-R022 | Razorpay event shapes are pinned for the billing and booking webhooks (S5, V-2) | Fixtures from published event documentation, labelled stand-ins; unknown shapes are refused and logged; the "unverified" parser comment is replaced by a test reference |
| WC226-R023 | The production composition injects concrete implementations on the money path (S5, V-3) | A test builds the composition and asserts no interface stub is reachable |
| WC226-R024 | Payment without a GST identity succeeds and is reported (decision D6 preserved) (S5, V-4) | A regression test asserts the behaviour and the reconciliation report entry |
| WC226-R025 | Wallet top-up and ad-spend invoice treatment is tested after the tax professional records it (S5, V-5) | Conditional on F-3; until then the requirement is `BLOCKED` with that reason |
| WC226-R026 | The emergency stop works across the real constitutional engine, scheduler and billing meter (S6, V-6) | A Docker-composed harness shows dispatch blocked, reservations refused, evidence recorded, with p99 at or under 250 ms over at least 200 trials for the in-environment path, reported with the environment's limits; the Chief Solution Architect confirms in task 0 that the runner can host a real Temporal test server, otherwise the limit is stated and the requirement is `BLOCKED`, not weakened |
| WC226-R027 | The rehearsal gate `e2e:emergency-stop` passes locally (S6) | A new rehearsal record shows `passed: true` for that gate |
| WC226-R028 | A stop during an in-flight billing reservation leaves no orphaned reservation (S6) | A test seeds a reservation, issues a stop and asserts release or expiry within a stated bound |
| WC226-R029 | A journey-acceptance spec covers pause, resume, terminate and change plan (S7, V-7) | A new spec with synthetic-customer fixtures shows the consequence text before confirmation, the resulting billing state and evidence, and passes the harness's static and contract checks; running it needs a Demo deployment, the Founder's separate act |
| WC226-R030 | A data-rights request lifecycle is verified with clocks (S7) | Create, assign and resolve access, correction and erasure requests; assert SLA timers against the reconciled policy values; conditional on F-4 |
| WC226-R031 | A copy-of-data package can be assembled for a synthetic customer from existing exports (S7) | A test assembles it from the evidence export and payload store without any WC-213 removal operation |
| WC226-R032 | The WC-225 static guard applies here (S7) | A test fails if any WC-226 code or test calls `EraseRelationshipAsync` or `PurgeGoogleDerivedAsync` |
| WC226-R033 | The validation catalogue selects a `commercial-qualification` gate by change scope (S8, O-2) | `tests/validation_control/` suites pass; a change to billing, payment, deployment workflows, identity issuance or the billing web components selects the gate |
| WC226-R034 | The qualification run writes machine-readable evidence bound to the exact commit (S8) | `validation/evidence/commercial-qualification/<commit>/summary.json` and `rows.json` list PASS, FAIL or NOT_EVIDENCED per WC-226 requirement and per readiness check; NOT_EVIDENCED is never counted as PASS and never as FAIL |
| WC226-R035 | Static configuration checks read Infrastructure as Code per environment (S8) | Rows for GST identity completeness, `RAZORPAY_READINESS_STATE`, per-professional trial allowance, alert-rule action-group references; Demo and UAT must PASS; Production rows report deliberate gaps as `NOT_CONFIGURED_BY_DESIGN` |
| WC226-R036 | Repository-settings checks run only when a token is available and never mutate (S8) | Protected Production environment and reviewer rows are produced from a read-only API call, else `NOT_EVIDENCED` |
| WC226-R037 | The qualification never presents itself as go-live approval and keeps the four completion gates distinct (S8) | A text check refuses wording that claims readiness for live payments; the report states the four gates separately (engineering completion, operational qualification, commercial readiness, Founder go-live authorisation), each with its own verdict and open conditions, and the Founder go-live gate always reads `NOT_AUTHORISED_BY_THIS_REPORT` |
| WC226-R038 | **DEFERRED until the first paying cohort; not a current delivery obligation.** A read-only realised margin model per package and relationship-month (S9, O-4, design preserved) | When scheduled: a test computes revenue from invoices and measured cost from `platform_cost_ledger` and compares it with the cost floor, with sample size and freshness |
| WC226-R039 | **DEFERRED** with R038. The realised margin is shown beside the modelled margin on the existing Founder margin dashboard (S9) | When scheduled: a web test shows both, Founder-only, ids only, with an empty-data state |
| WC226-R040 | **DEFERRED** with R038. A realised-margin floor breach raises a Founder alert through the R010 event path (S9) | When scheduled: a test asserts one `MARGIN_BELOW_FLOOR_REALISED` event and one alert, idempotent |
| WC226-R041 | The gate reads the **current** halt state at run time, at the start of every mutating job and immediately before each mutating step, never a snapshot taken at trigger time (S1, G-1 freshness) | A static test proves the read is a live API call in each position; the design states the maximum staleness (the interval between the last read and the mutation it guards) and the test model measures it against one step |
| WC226-R042 | If the halt state cannot be read the gate fails closed with `HALT_STATE_UNREADABLE` and no step proceeds (S1) | A test simulates an unreadable, malformed and timed-out read and asserts a failed gate in each case; there is no override input |
| WC226-R043 | In-flight and job-boundary behaviour is defined and not overstated (S1) | Mutating work is split so each mutation is preceded by a check; setting a halt requests cancellation of queued and in-progress deployment runs best effort and records which; documentation and a test of the wording state that a step already executing completes, that cancellation can leave partial state, and that recovery reads the actual state first |
| WC226-R044 | Recovery is auditable (S1) | Clearing requires the `haltId`, a reason and a cause reference and is refused without them; each set and clear is recorded in the halt-log issue and the run record; the first deployment after a clear must start from a fresh plan, and a plan approved before the halt is refused |
| WC226-R045 | The protected scope is enumerated and its limits are stated (S1) | A static test lists every workflow with a cloud login, apply or release publish step and fails if one lacks the gate; the design states that out-of-band cloud changes and runtime activity are not covered (the CE emergency stop covers runtime) |
| WC226-R046 | Policy-version consistency under Option B (S2, G-2) | The shared bundle carries a policy manifest with the expected version and rule digest per target; a service accepts calls only when its loaded policy matches; a test proves a mismatched version or digest is refused |
| WC226-R047 | Policy-secret rotation is atomic per target (S2) | A test over rotation mid-flight shows the new version is published before the manifest points to it, the previous version is retained until readers confirm, and no call is refused during a correct rotation |
| WC226-R048 | Policy loading fails closed (S2) | Tests for a missing, unreadable, stale, malformed and mismatched policy secret show every governed route for that target denied with a named reason, with no fallback to a permissive rule or to the old shared list once migrated |
| WC226-R049 | Migration is phased with shadow comparison (S2) | Phase one publishes policy secrets beside the shared list and compares decisions; phase two switches readers per service; phase three removes rules from the shared bundle; the exact-expansion equivalence test passes at each phase and each phase is independently deployable (no deployment is authorised by this contract) |
| WC226-R050 | Rollback is available at every phase before the last (S2) | A test returns a service to the shared list by a reader flag without reissuing anything; the shared list is retained until the final phase is signed off |
| WC226-R051 | Authority is preserved exactly (S2) | The set of `(caller, target, method, route, operation, contract_major)` grants is identical before and after; negative tests show an unlisted caller is refused, a tampered policy is rejected, and one service's policy cannot be used by another |
| WC226-R052 | Razorpay TEST-mode verification is required before commercial readiness and does not block offline engineering completion (S5) | When the Founder supplies a TEST credential (F-12) and separately authorises the run, a TEST-mode round trip covers order, capture, webhook signature, refund and credit note and is recorded as commercial-readiness evidence; until then it is `BLOCKED` with that reason and the commercial readiness gate stays open; it is not a live payment and uses no real money |
| WC226-R053 | Mandatory safety prerequisites block turning real money on (S8; F-10 approved by the Founder, 2026-12-22) | The go-live checklist separates mandatory safety prerequisites (deployment halt present and clear, GST identity configured, reconciliation clean, emergency stop verified, qualification evidence for the exact release without a blocked mandatory requirement, trust-bundle headroom passing) from Founder confirmations (tax professional, counsel, price, the written go decision); a not-met mandatory row refuses the switch; tests cover each row; payment behaviour once live (decision D6) is unchanged |

## 8. Prioritisation

Scoring: value to launch safety and revenue (H, M, L), risk if left, dependency, engineering effort (S, M, L).

| Priority | Item | Value | Risk if left | Dependency | Effort |
|---|---|---|---|---|---|
| **P0** | G-3 billing halt and runway notification (S3) | H: silent payment failure | H | none (reuses the feed; no new route) | S to M |
| **P0** | G-1 deployment emergency halt (S1) | H: constitutional and Production safety | H | F-2 | S to M |
| **P0** | V-1 to V-4 money-path verification (S5) | H: the revenue path | H | none | M |
| **P0** | V-6 emergency-stop end to end (S6) | H | H | Temporal in the runner (task 0) | M to L |
| **P1** | O-2 automated qualification (S8) | H: repeatable launch evidence | M | rows from S1 to S7 | M |
| **P1** | V-7 lifecycle journey and data rights (S7) | M to H | M | F-4 for clocks | M |
| **P1** | G-2 trust-bundle headroom (S2) | M now, H with growth | M | F-5, ADR-046 | M to L |
| **P2** | G-4 profession independence (S4) | M now, H at R5 | L | none | S to M |
| **Deferred** | O-4 realised unit economics (S9, R038 to R040) | M, H after customers | L | First paying cohort; S3 event path | M. **Not a current delivery obligation; design and requirements preserved** |

## 9. Independently Executable Components And Sequence

| Component | Stories | Independent of | Waits for |
|---|---|---|---|
| C-1 Money-event notification | S3 | everything | nothing |
| C-2 Deployment halt | S1 | everything | F-2 |
| C-3 Money-path verification | S5 | everything | F-3 for R025 only |
| C-4 Emergency-stop verification | S6 | everything | task 0 on Temporal |
| C-5 Trust-bundle headroom | S2 | everything | F-5 and the ADR-046 amendment |
| C-6 Lifecycle and data-rights | S7 | everything | F-4 for R030 only |
| C-7 Profession independence | S4 | everything | nothing |
| C-8 Qualification | S8 | framework (R033, R034) independent | rows from C-1 to C-7 |
| C-9 Realised unit economics (**deferred until the first paying cohort**) | S9 | everything | The first paying cohort, a Founder scheduling decision, and C-1 for R040 |

Suggested waves: **1:** C-1, C-2, C-3, C-4 in parallel; **2:** C-5, C-6, C-8 framework; **3:** C-7, then the C-8 rows. C-9 is deferred and is in no wave. The Chief Solution Architect may re-sequence inside the dependency table.

## 10. Coordination And Non-Overlap

| Initiative | Shared surface | Rule |
|---|---|---|
| **WC-225** (D, E, F) | `.github/workflows/`; `validation/engineering-validation.yaml`; `src/billing-engine` via the planned `professional-evaluation` reverse dependency; emergency-stop fault #10; the synthetic Tutor and Agriculture fixtures | WC-226 owns the halt gate in `deploy.yaml` and `environment-deployment.yaml`; WC-225 F8 adds only feature controls and runbook items there and rebases rather than editing the gate. WC-226 adds its catalogue component under its own key; whichever merges second rebases the file, with no semantic conflict. A billing-engine change selects WC-225's cross-professional gate once it exists (cost and time only). WC-225 F #10 verifies the loop's stop with fake ports; WC-226 R026 to R028 verify the platform stop path with real components and neither consumes the other's code. WC-225 keeps its rule of no new workload route or grant; WC-226 is the only contract that changes the grant format. WC-226 references, never duplicates, WC-225's synthetic fixtures. WC-225 PR A's record reconciliation is untouched |
| **WC-224** | none | outcome proof and DMA observation are separate files |
| **WC-172** (historical) | R009 headroom (regressed), R010 money guard, R011 reconciliation, R012 to R017 UAT and go-live | WC-226 closes only the verified remainder of R009. R012 to R017 stay with their owners and are not recreated; the existing go-live checklist and real-money gate are reused as they are |
| **WC-192** | account close | left blocked on Article XI and the open design question |

## 11. How WC-226 Advances The Enterprise Roadmap

| Roadmap milestone (assessment section 5) | WC-226 contribution | What completion unlocks |
|---|---|---|
| **R2 Safe to charge real customers** | G-1 halt, G-3 notification, V-1 to V-4 money chain, V-6 stop, S8 evidence, lifecycle journey, headroom | The Founder can take the R2 go-live decision from current, machine-checked evidence; UAT acceptance (WC172-R014), counsel, KYC and the Production environment remain Founder items |
| **R3 First real customers** | G-3 alert path, O-5 trigger and data substrate; deferred S9 realised margin is activated at R3 | Safe operation of the first paying cohort; price-floor validation from customer one once S9 is scheduled |
| **R4 Governed autonomy growth** | Verified stop and deployment halt as preconditions for raising autonomy tiers | A credible basis to raise an autonomy tier on one channel |
| **R5 Additional professional identities** | G-4 profession independence; G-2 per-service policy scaling | A second professional can be commercially live by declaration, with no billing or infrastructure edit |
| **R8 Ecosystem and platform evolution** | Generic fence and per-service identity policy | Growth in routes and professionals without global security-format changes |

## 12. Founder Decisions And External Dependencies

### Founder decisions (each with a recommended resolution)

| # | Decision | Recommended resolution |
|---|---|---|
| F-1 | Reconcile historical price references with the Founder-configured packages | Point `FOUNDER-ACTION.md` and `dma-bundle-definitions.md` at the configured packages; no new pricing decision needed |
| F-2 | Halt authority list and flag location (G-1) | Founder-only actor list; repository variable plus Founder-only workflow; or delegate to the Platform Architect office |
| F-3 | Tax professional confirmation of GST identity, wallet top-up and ad-spend treatment, IRN and HSN applicability | Obtain before Production values are set and before R025 |
| F-4 | Reconcile the refund policy (24 hours and pro rata) with decision D2 (no mid-period refund), and the 30-day versus 7-working-day deletion statements | One authoritative statement, then engineering follows only if behaviour changes |
| F-5 | Trust-bundle direction (G-2) | Option B per the review, compaction first if a stopgap is wanted |
| F-6 | **APPROVED by the Founder, 2026-12-22.** A protected **Production** GitHub environment (none exists) with a required Founder reviewer and a deployment-branch restriction to `main`; **no change to `demo` and `uat`** | The existing Demo and UAT flow already has automated verification and acceptance environments (`demo-verification`, `demo-acceptance`, `uat-verification`, `uat-acceptance`, the acceptance ones with a required reviewer) and a recorded rollback; adding reviewers to `demo` and `uat` would add manual friction without reducing risk. Production apply is currently prohibited by the workflow, so a Production environment with a reviewer is proportionate when Production is first authorised, together with the halt gate (G-1) |
| F-7 | Accept RPO and RTO and authorise a restore drill (INST-009) | Accept the review's recommendations or amend; drill when authorised |
| F-8 | Authorise UAT refresh to main and the WC172-R014 acceptance journey | Authorise when the wave-1 items are merged |
| F-9 | Article XI treatment of the WC-213 removal operations and the account-close design | Constitutional track; WC-226 does not touch them |
| F-10 | **APPROVED by the Founder, 2026-12-22.** Which go-live checklist rows are mandatory safety prerequisites and which are Founder confirmations | **Mandatory safety prerequisites block turning real money on:** deployment halt present and clear (G-1), GST identity configured, reconciliation clean, emergency stop verified, qualification evidence for the exact release with no blocked mandatory requirement, trust-bundle headroom passing. **Founder confirmations stay the Founder's:** tax professional, counsel, price, and the written go decision. This preserves the WC-186 principle (a machine proves facts, never decisions) while making constitutional, security and financial safety facts non-advisory; decision D6 (payment behaviour once live) is unchanged. R053 is a mandatory engineering requirement |
| F-11 | Owners for support and grievance mailboxes, on-call, status page; action-group recipients | Name owners before R2 |
| F-12 | Razorpay TEST-mode credential if provider-in-the-loop verification is wanted | Optional; not live money |
| F-13 | **Production trial allowance** (Production has no `TRIAL_FREE_UNITS`; trials would be refused) | The Founder sets the Production allowance, funding ceiling and activation per environment when Production is authorised; R019 adds validation and reporting only and **no declaration grants spending authority** |
| F-14 | **Deferral of S9 APPROVED by the Founder, 2026-12-22.** Activate deferred S9 realised margin | Not now; revisit at the first paying cohort |
| F-15 | Schedule the Enterprise Architect review of the Platform Operations Agent v1.0 specification | After wave 1 |

### External dependencies

X-1 Razorpay KYC, live keys, merchant account, webhook registration. X-2 Meta Business verification, WABA, App Review (long lead). X-3 Google Business Profile and OAuth verification. X-4 An email provider (invoice, credit-note and dunning delivery). X-5 Model-provider credentials (FA-021, FA-022). X-6 Image vendor and asset spend. X-7 Counsel review of the legal set and regulated claims.

## 13. Authority Boundary, Stop Conditions And Definition Of Done

**Authority.** This draft authorises nothing. On approval it authorises only repository changes, Docker validation and pull requests for the requirements above. It never turns a switch on, calls a live provider, applies to any environment, or touches the WC-213 removal operations.

**Stop conditions.** A design needing a new workload grant or route before G-2 is closed; any change to the halting semantics of C-004 or to decisions D2 or D6; any declaration or professional manifest that would grant spending authority, a quantity, a funding ceiling or activation; any live payment, provider call, deployment, Production action or customer traffic (a Razorpay TEST-mode run needs the Founder's credential and separate authorisation and moves no real money); a task 0 check that is false; the runner unable to host a real Temporal server for R026 (stated as `BLOCKED`, never weakened); evidence presented as go-live approval, or any engineering delivery claimed while a mandatory engineering requirement is blocked (the verdict is `ENGINEERING_INCOMPLETE_BLOCKED`).

**Four completion gates, kept distinct.** Each has its own verdict and open conditions; passing one never implies another.

| Gate | Meaning | Verdict rule |
|---|---|---|
| **1 Engineering completion** | Every **mandatory engineering requirement** is implemented and its offline acceptance passes at the exact head | `ENGINEERING_COMPLETE` only when every mandatory engineering requirement is PASS. If any mandatory engineering requirement is `BLOCKED` or `FOUNDER_RESERVED`, the verdict is **`ENGINEERING_INCOMPLETE_BLOCKED`**, which lists each such requirement with its owner and blocking condition. It is never reported as a delivery, conditional or otherwise |
| **2 Operational qualification** | The qualification run (S8) exists for the exact candidate, the Demo and UAT configuration checks pass, and the emergency stop, halt gate and money chain evidence is recorded | `QUALIFIED` or `QUALIFIED_WITH_NOT_EVIDENCED` listing the items; `FAIL` if any required row fails |
| **3 Commercial readiness** | **External commercial prerequisites, reported separately and never counted against Gate 1:** Razorpay TEST-mode verification (R052, mandatory before commercial qualification, with separate execution authority), the tax professional's determinations (F-3) and the dependent wallet and ad-spend invoice tests (R025), the refund and deletion policy reconciliation (F-4) and the dependent data-rights clock tests (R030), counsel review, price reconciliation, and the provider approvals the launch needs | `OPEN` until each prerequisite is recorded, each listed with its owner; **none of them changes the Gate 1 verdict** |
| **4 Founder go-live authorisation** | The Founder's written decision and the real-money switch under the existing gate | Always the Founder's; no report grants it |

**Mandatory and deferred requirements.** **Mandatory engineering (Gate 1):** R001 to R024, R026 to R029, R031 to R037, R041 to R051 and R053. R026 is mandatory engineering: if the runner cannot host a real Temporal server it is `BLOCKED` and the verdict is `ENGINEERING_INCOMPLETE_BLOCKED`. **Commercial-prerequisite requirements (Gate 3, reported separately):** R025, R030 and R052, each blocked only by an external commercial prerequisite. **Deferred and not a delivery obligation:** R038 to R040 (S9), preserved with their design.

**Definition of done.** Gate 1 is reported with the verdict rule above for the exact merge candidate, no deferred defect is carried, and Gates 2 to 4 are reported separately and never merged into Gate 1.

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** NO

This contract changes platform operations, deployment control, identity issuance, billing events and verification suites. It adds no customer-facing surface and no agent skill; the journey spec is a test, and the Founder alert kinds are staff-facing. The operational-intelligence opportunity (O-5) is deliberately deferred and, when built, must conform as an agent capability.

## Author Review

Reviewed against every Founder instruction recorded in the traceability table, the ten areas and five buckets, the seven added dimensions, the constraint not to recreate historical contracts, the preservation of settled decisions, and the non-overlap rules. Each confirmed gap was verified in code, configuration, a workflow or a test run before inclusion; G-3 and G-4 were found by that verification and were absent from the earlier two-gap proposal. Four candidate gaps were rejected after inspection and are listed in the investigation. The earlier limit of two gaps and 21 requirements was not treated as a ceiling. Residual limits are in the investigation file, section 5. No independent review was requested.
