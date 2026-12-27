# WC-229 — Commercial read-back report (WD-39, read-only)

**Authority.** Founder disposition WD-39 ("Authorise read-only commercial read-back"). Read-only; no write outside the WC-229 evidence folder, no Docker test, no network or paid call, no cost incurred. **Source revision:** `origin/main` `eef75e34d4dc2cea5f1fbbff3dc0cf18824b6bd6` (unchanged since the preparation baseline: `git log eef75e34d..origin/main` is empty). Preparation branch head at the time: `dafe42b4dbb77a502c781d0408fd879c1cbe7a36`.
**Method.** A read-only search of committed sources (an explore subagent plus my direct re-reads of the decisive lines). Each fact carries a class: MEASURED, CONFIGURED_RATE, AUTHORISED_CEILING, ESTIMATED or UNRESOLVED. Nothing was inferred; items not found say where I looked. The full parameter list is `registers/commercial-assumptions-register.csv`.

## 1. Findings
| # | Subject | Finding | Class | Source |
|---|---|---|---|---|
| 1 | DMA packages and prices | **No Starter, Runner or Winner price exists in the repository (seeds, migrations, configuration and tests); deployed prices were not read, so a deployed-environment verification remains required before any transition decision.** The only seeded DMA package is Starter at INR 2,000 named `ILLUSTRATIVE_NOT_FOR_SALE`. FA-025 lists INR 999, 1,999, 3,499 but is a pricing authorisation record, not evidence of an activated sale. The bundle document is a proposal | UNRESOLVED (no live) | `infrastructure/postgres/init/99zzzzzzzz-wc136-11-demo-pricing-baseline.sql:105-106`; `FOUNDER-ACTION.md:135-137`; `architecture/reference/billing/dma-bundle-definitions.md:35-45`; migration `99zzzzzzzz-wc212-01-dma-engine-catalogue-and-registry.sql:6,34-36` says rates are entered through the Pricing Console |
| 2 | Live prices and C-090 transition | No DMA price configuration was found in the repository, so no transition obligation is evidenced there (deployed configuration is unread and must be verified); the mechanism exists: a price change reaches an existing hire only after 30 days' notice and acknowledgment, and renewal refuses a higher price without an acknowledged notice | CONFIGURED_RATE (mechanism) | `src/billing-engine/payment/lifecycle_policy.py:7-27`; `src/billing-engine/wallet/service.py:590-612` |
| 3 | GST | 18 percent; default SAC 9984; supplier identity (GSTIN, address, state, SAC) is configuration, issuance blocks if missing; place of supply from the billing profile; CGST and SGST same state, IGST otherwise; credit notes link to the original invoice and cannot exceed it | CONFIGURED_RATE | `src/billing-engine/invoicing/identity.py:20-21,62-71`; `invoicing/service.py:350-405`; `invoicing/tax.py:32-34`; `invoicing/hooks.py:30-45,135-168` |
| 4 | Thread Catalog markup | Markup is **cost buffer and overhead, not profit**: FX buffer 5 percent where USD-billed, operations overhead, risk premium; marked-up cost is what the cost floor sums (`raw x (1 + total markup)`) | CONFIGURED_RATE | `architecture/reference/billing/thread-catalog.md:13-19`; `src/billing-engine/markup/package_engine.py:134-141,250-268` |
| 5 | Margin formula | Margin = (GST-exclusive base price minus cost floor) divided by GST-exclusive base price: **margin on revenue, GST-exclusive**. A package below the minimum compliant price is rejected at configuration time | CONFIGURED_RATE | `package_engine.py:127-163,272-288,475-504` |
| 6 | Configured minimum margin | **55 percent, marked `SEED_UNCONFIRMED`** in the demo policy seed; C-089 leaves the value to a Founder Action; the Founder's 60 percent is unrecorded | CONFIGURED_RATE | `99zzzzzzzz-wc136-11-demo-pricing-baseline.sql:78`; `knowledge/claims/C-089.md` |
| 7 | Thread rates used by the model | Image INR 2.30, clip INR 17.25, avatar minute INR 14.38, WhatsApp window INR 0.70 equal the catalogue's marked-up figures | CONFIGURED_RATE | `thread-catalog.md` (DMA-specific and platform threads) |
| 8 | Infrastructure share | Catalogue marked-up share is **INR 180** per customer per month at a 10-customer baseline (raw INR 150); the model used the raw INR 150 | CONFIGURED_RATE (differs from model) | `thread-catalog.md` infra_share |
| 9 | Model-call cost | The model's INR 5.40 per call comes from the trial spend rates, flagged `ASSUMED_PENDING_MEASUREMENT`; catalogue-derived values are lower (for example `llm_frontier_gemini` 21 paise per 1K tokens, 6K tokens per call gives 126 paise). **No measured cost exists** | ESTIMATED | `src/digital-marketing-agent/contracts/trial-spend-rates.v1.json:5-47`; `thread-catalog.md` LLM threads |
| 10 | Observation read | Trial rate INR 1.00 per public-page read (assumed); the model used INR 0.20 | ESTIMATED (differs from model) | `trial-spend-rates.v1.json:24-47` |
| 11 | Payment fee, refund cost, storage, communications, vision inspection | **No configured or measured rate found** | UNRESOLVED | searched thread catalogue, trial rates, billing-engine config |
| 12 | Minimum model tier per prompt class | ADR-024 routing exists (LOCAL for classification and phrasing, MID for actionable advice, FRONTIER for strategy and first creation); `minimum_model_tier` exists on prompt records; **no per-tier cost schedule** is configured | CONFIGURED_RATE (policy) / UNRESOLVED (cost) | `adr/ADR-024-token-economy-model-tier-routing.md:48-74`; `07-agent-prompts.sql:102` |
| 13 | Enforcement mechanisms | Floor enforced at configuration time by the package engine; price protection at renewal; payment grace 7 days (seed); pause at most 30 days | CONFIGURED_RATE | `package_engine.py:475-504`; `wallet/service.py:590-612`; `lifecycle_policy.py:7-12,36-38` |
| 14 | Platform thread cost buffer in C-089 | The existing implementation already counts marked-up cost, so the **WD-07 cost-floor treatment** is: include the FX buffer, operations overhead and risk premium (they are costs, not profit); no profit markup exists in the catalogue to exclude | CONFIGURED_RATE | as rows 4 and 5 |

## 2. Reconciliation of the commercial model
Model `scripts/professional_evaluation/wc229_cba_model.py` (provisional package quantities **unchanged**: 81, 270, 678 PWU; top-ups 72, 144, 289 PWU). New `readBack` sensitivity at the unchanged pools (GST-exclusive worst case at declared ceilings; cap is 40 percent of net):

| Scenario | Starter margin, cap slack | Runner | Winner |
|---|---|---|---|
| Model assumption (revision 3) | 68.07 percent, INR 342.11 | 68.02 percent, INR 679.43 | 68.03 percent, INR 1,360.66 |
| Infra share at the catalogue's marked-up INR 180 | 67.37, INR 312.11 | 67.66, INR 649.43 | 67.85, INR 1,330.66 |
| Plus observation reads at INR 1.00 | **60.57, INR 24.11** | 64.26, INR 361.43 | 66.15, INR 1,042.66 |
| Plus payment fee 3 percent | **59.39, below the cap by INR 25.89** | 63.08 | 64.97 |
**Findings.** (1) Runner and Winner keep the 60 percent floor in every scenario. (2) **Starter is thin:** with catalogue-marked-up infrastructure and the trial observation-read rate it sits 0.57 points above the floor, and a 3 percent payment fee breaks it. The Starter pool (81 PWU) is therefore **not confirmed**; it stays provisional and is the first quantity to re-size after measurement. (3) The model's INR 5.40 call rate is conservative against the catalogue and is not replaced because no measurement exists. (4) Winner's voice-plan share in the model (INR 275) is conservative against the FA-025 amortisation base of 10 customers (INR 55). (5) Package quantities, prices and credit values are **not changed**; no price is registered.

## 3. Unresolved, with consequence
| Unresolved | Consequence | Who closes it |
|---|---|---|
| Live prices and entitlements | WD-08, WD-15 stay open; no transition obligation can be stated for DMA | Founder at package approval |
| Payment-processing fee and refund cost | Top-up and refund margins use 2 percent and a platform-borne refund cost | Payment provider agreement (Founder) |
| Measured inference, media, vision, storage and communication cost | Every ceiling stays an assumed upper bound | Measurement at a later gate (no cost incurred here) |
| Per-tier model cost | The AD-022 continuity floor test cannot be completed | Thread Catalog entries by tier (WD-24) |
| Confirmation of the 60 percent record and the cost-floor treatment | WD-07 instrument I-2 has placeholders | Founder, using findings 4 to 6 and 14 |

## 4. Limits
Read-only search of committed files; deployed environments and the Pricing Console were not read (no access in this session). A statement that nothing is live means nothing was found in the repository, not that nothing exists in a running environment.
