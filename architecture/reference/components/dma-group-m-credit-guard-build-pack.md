# Group M Build Pack: Credit Guard On The Existing Offering-Usage Chain

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-m-credit-guard-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (batch 2, pack M) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) section 9; [dma-mesh-decision-record.md](dma-mesh-decision-record.md) FD-15, FD-16; ADR-034; C-088 to C-091, C-043, C-051; `product/ae02-real-work-solution-contract.md` DC-6; [dma-group-a-skill-invocation-build-pack.md](dma-group-a-skill-invocation-build-pack.md) |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 13, section 3.10; [BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) PC-16, section 4, as far as section 4.1 of this pack). Requirements: 20 (GM-R001 to GM-R014, GM-R020 to GM-R025) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | Binding record is **ADR-066** (PROPOSED). A **late settlement** (usage that settles after the allowance is spent) is absorbed by the platform, never charged to the customer | EA batch 2 |
| U2 | **Top-up contents are derived** from the price so the 55% floor holds; the 25% price is the rule, the contents are the output (C-089) | ADR-066 |
| U3 | The unit list includes **`boost.included_spend`**. A credit top-up **never funds ad spend** | ADR-066 |
| U4 | Add requirements GM-R020 to GM-R022 | this update |
| U5 | **One wallet model (EA batch 3 section 3.10), contingent on the Founder's acceptance of the batch 2 reading (FF-2); one confirmation is routed to the Founder (Q2).** The customer's Ad Spend Wallet **record** (`ad_spend_wallets`, `ad_spend_ledger`, bucket `ad_spend`) stays as the C-056 segregation instrument. The included boost is typed WAOOAW-funded **`GRANT_INCLUDED`** entries (no cash value, not refundable, not transferable, lapse at period end), spent first, with no fee and no invoice. The **customer-funded top-up, Invoice 2 and the 10% fee are dormant**: not offered, not opened, not enabled, until the Founder decides after the chartered accountant's and counsel's advice; no customer-funded entry is enabled. The wallet record holds no customer money until then. ADR-026 sections 2 to 4 stay accepted text and are amended then | EA batch 3 item 13, section 3.10 |
| U6 | **Unit notes for the Founder to register under C-091** (section 4.1a): names and bases only; no rate is typed here. Includes `email.message` and the Google connected reads, from the Business Architect's list | EA batch 3 item 13; BA batch 2 PC-16, section 4 |
| U7 | Add requirements GM-R023 to GM-R025 (section 9) | EA batch 3 item 13 |

| ID | Requirement | Test and where |
|---|---|---|
| GM-R020 | A late settlement over the allowance is booked as platform cost, not to the customer | settle test, .NET Docker runner |
| GM-R021 | Top-up contents recompute from the plan price and fail the build if margin would fall under the floor | calculator test, Docker |
| GM-R022 | A credit top-up cannot be used by the boost executor | guard test, Docker |
| GM-R023 | The included boost is booked as WAOOAW-funded `GRANT_INCLUDED` entries in `ad_spend_ledger` (bucket `ad_spend`) of the customer's `ad_spend_wallets` record: no cash value, not refundable, not transferable, lapsing at period end, spent first, with no fee and no invoice; the wallet record holds no customer money | ledger test with PostgreSQL in Docker |
| GM-R024 | A customer-funded top-up entry, an Invoice 2 line and the 10% fee cannot be created while the Founder has not enabled them; the request is refused and nothing is written | guard test with the dormant setting, Docker |
| GM-R025 | Ad spend never buys credit units: a `GRANT_INCLUDED` or any `ad_spend` entry cannot settle a unit component (ADR-066 decision 8), the converse of GM-R022 | guard test, Docker |

## 2. The Finding That Shapes This Pack

The mesh asked for a "credit guard" with estimate, reserve, commit and release. **The Billing Engine (WBE) already has it, twice**,
for two different jobs. This pack uses each for its own job and adds only what is missing.

| Job | Existing mechanism | Where | Shape |
|---|---|---|---|
| Cost of work **inside an operation** (model calls, reads, media previews) counted in package units | **Offering usage** | `src/billing-engine/relationship_workspace.py` routes `/internal/v1/relationships/{relationshipId}/offering-usage/{reserve,settle,release,reconcile}`; service `OfferingAllowanceService` in `meter/allowance_service.py`; units in `meter/component_units.py` | `RESERVED → SETTLED` or `RELEASED`; identity carries skill, version, invocation, work item, component; receipt carries `catalogueThreadId`, rate version, raw and marked-up paise |
| **Approved external spend** tied to one exact artifact (a boost, a paid placement) | **Spend chain** (WC-170, sandbox only) | `src/billing-engine/spend_chain/private_routes.py` routes `/internal/v1/real-work/spend/{authorize,reserve,charge,reconcile}` | Authorization needs the approved and scope-confirmed artifact digest and evidence ids; a `DISCREPANCY` blocks new spend |

`ConstitutionalToolGateway.call` already refuses to run unless an offering authorizer returns a `RESERVED` receipt, so every
tool in pack A is metered before it runs. No second ledger is built.

## 3. What Is Missing

| # | Gap | Why it matters |
|---|---|---|
| M1 | **Estimate without a hold** (`PROCEED`, `NEEDS_OWNER_YES`, `DENY`) | The owner must be asked before a costly step, not charged then asked |
| M2 | **Ladder rules** (sketch before preview, preview before final, one controlled retry) | C-058 and the credit protection promised to owners; today nothing stops a final render without a preview |
| M3 | **Reservation expiry** (`EXPIRED`) | A held but unused amount must free itself; the receipt has only `RESERVED`, `SETTLED`, `RELEASED` |
| M4 | **Components for the new metered things** | Reads, mid and frontier model calls, images, clips, avatar minutes, template messages need Thread Catalog entries (C-091) before they are enabled |
| M5 | **Owner-readable balance** | C-051: tell the owner remaining capacity in plain terms |
| M6 | **Top-up purchase** | Decided as 25% of the monthly hire price (D7, FD-15); the purchase flow is recorded as deferred in WC-136 |
| M7 | **Included boost accounting** | WAOOAW-paid, inside C-056 for segregation and visibility (FD-2); run as `GRANT_INCLUDED` entries per update U5; held until the Founder's acceptance of the boost memo and counsel CB-2 and CB-4 |

## 4. Design

### 4.1 Which mechanism a cost uses

| Cost | Mechanism | Component id (examples; each needs a Thread Catalog entry before enabling) |
|---|---|---|
| Observation read | Offering usage, unit = 1 read | `observation.read.google_place`, `observation.read.site_audit`, `observation.read.youtube_public` |
| Model call | Offering usage, unit = tier-priced call | `model.local`, `model.mid`, `model.frontier` (units from the binding rates, pack D) |
| Image, clip, avatar minute | Offering usage, unit = 1 item, 5 seconds, 1 minute | `media.image`, `media.clip_5s`, `media.avatar_minute` |
| Content safety scan (pack E, ADR-061) | Offering usage, unit = 1 image scan, 1 text scan, 1 wasted render | `media.scan_image`, `media.scan_text`, `media.scan_waste`; registered by the Founder before any enablement; a discarded render is not charged to the owner |
| WhatsApp template message | Offering usage, unit = 1 message | `whatsapp.template_utility`, `whatsapp.template_marketing` |
| Boost | Spend chain (`authorize` then `reserve` then `charge` then `reconcile`) after the artifact is approved and scope-confirmed; the included boost is booked as `GRANT_INCLUDED` entries in `ad_spend_ledger` (U5); no customer-funded entry is enabled | held (FD-2) |

Money and units: the owner never sees units. Rupee figures come from the Founder-set rates in the Thread Catalog and the binding
(pack D). **No rate, allowance or price is typed into a skill or into this pack.**

### 4.1a Units the Founder registers before they are enabled (C-091, FD-15; names and bases only)

A component without a Thread Catalog entry is `price_unknown` and does not run (GM-R008). The Founder registers each unit; the Business Architect's reasons, vendor facts and indicative arithmetic are in [BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) section 4 and are **not copied here**. Every value below reads **"Pricing Console, Founder values"**. At the same Founder action the FX baseline is re-baselined and the superseded image-generation unit is marked superseded for DMA (BA section 4).

| Unit (proposed name) | Measures | Used by | Note |
|---|---|---|---|
| `observation.read.instagram_media` | One connected-media read | Skills 0, 1, 2, 4, 9 | New; the read-cost placeholder applies until measured |
| `observation.read.google_business_profile` | One read of reviews or insights after Google access approval | Skills 6, P5, 20, 9, 19 | New; no per-call Google fee is recorded; a connected read run in BP (pack C GC-R019) |
| `observation.read.<source>` for every other source (`search_console`, `analytics`, `meta_page_insights`, `meta_ads_insights`, directory intake) | One read of that source | Skills 9, 10, 12, 11, 11c, P4 | **Rule:** each source registers its own unit before it is enabled; the value starts at the placeholder until measured |
| `email.message` | One email accepted by the provider for one recipient | E2: skills 15, 16, B, TH | New; the value follows the Founder's provider choice (recommended Azure Communication Services Email, fallback Amazon SES Mumbai; not a purchase) |
| `whatsapp.service_reply` | One free-form reply inside the 24-hour window | E5 `whatsapp.session.reply`; skill 7b | New; the Founder decides whether to register or absorb (Meta bills service messages after a free allowance) |
| `whatsapp.template_marketing`, `whatsapp.template_utility` | One template message | E5 `whatsapp.template.send`; skills 7, 16, B | Existing; the hard monthly cap per business is enforced in WAOOAW's own sender and is not a unit |
| `boost.included_spend` | Rupees of platform-funded boost granted | E3; skills 11, CMP | Existing; held until the boost memo and counsel CB-2 and CB-4 are answered |
| `ads.topup_fee` | The fee on an owner-chosen ad top-up | E3 wallet | **Dormant** (U5): not a free-standing price; the declared fee of C-056 and ADR-026 applies only when the Founder enables a top-up |
| `ads.audience_upload` | One customer-list upload to an ad platform | Skill 11b | Blocked by counsel (CQ-BA-1) |
| `media.voice_1k_chars` (**missing in this pack**) | 1,000 characters of generated speech | Skill 8 (Winner narration), later SP | New; Marathi support is not shown on the pages read, so the value waits for a Marathi test |
| `media.image` | One 1K image | Skills 4, 5, 8, SB, BR, PR, P7, P9, P10, 11c | Existing name, **new value** after the Founder's vendor decision |
| `media.clip_5s`, `media.avatar_minute` | 5 seconds; one minute | Skill 8 | Existing; the clip unit and the cost-model values are to be confirmed on a real invoice (BA flag) |
| `print.export` | One print-ready file (PDF with bleed) | PR (print collateral) | New; compute only, no vendor in the first build |
| E1 (Google profile post, hours, reply) and E4 (booking and payment) | none | E1, E4 | No unit: no per-call fee recorded; the gateway fee is on the owner's own merchant account |

### 4.2 Estimate (M1), new route (this is what the mesh tool `credit.estimate` of pack A calls)

`POST /internal/v1/relationships/{relationshipId}/offering-usage/estimate` (signed workload call; idempotent; no hold)

```json
{ "schemaVersion": "1.0", "invocationId": "…", "workItemId": "…", "skillId": "…", "skillVersion": "…",
  "items": [ { "componentId": "media.image", "units": 3 } ],
  "ladder": { "rung": "preview", "approvedSketchArtifactId": "…" } }
```

Response: `{ "decision": "PROCEED", "estimate": { "lowUnits": 3, "highUnits": 3, "lowPaise": 420, "highPaise": 600, "basis": "rate_version 2026-12-09" }, "allowance": { "remainingUnits": 47 }, "ladder": { "required": "preview", "satisfied": true }, "reason": null }`.

`decision` is `PROCEED`, `NEEDS_OWNER_YES` or `DENY`. `reason` is one of `NONE`, `ALLOWANCE_REACHED`, `LADDER_NOT_SATISFIED`, `SECOND_RETRY`, `PRICE_UNKNOWN`, `ITEM_CEILING`, `MONTH_CAP`.

### 4.3 Ladder (M2)

Enforced in Professional Runtime's `CreditToolHandler` **before** any reserve, using artifact states from Business Platform (pack F):

1. A preview needs an approved sketch artifact, unless the plan marks the item simple.
2. A final render needs an approved preview artifact for the same item.
3. One controlled retry of a failed or rejected generation is inside the allowance; a second retry returns `NEEDS_OWNER_YES`.
4. A single item has a ceiling and a month a cap, **read from the Pricing screen's records**, never typed into a skill.

### 4.4 Expiry (M3)

`reserve` gains `expiresAt` (default 15 minutes, a placeholder set per component). A scheduled sweep moves an unused `RESERVED`
row to `EXPIRED` (new state) and frees the units, with an audit row. `settle` after expiry is refused (`ESTIMATE_EXPIRED`); the
handler estimates again and never runs on an old hold.

### 4.5 Balance (M5)

`GET /internal/v1/relationships/{relationshipId}/offering-usage/balance` returns per component `{remainingUnits, periodEnd}` and a
plain-language summary the owner message uses (pack N). Words follow the house voice; no unit names reach the owner.

### 4.6 Allowance reached and top-up (M6)

`allowance_reached` returns `NEEDS_OWNER_YES` with two choices for the owner message: wait for the next period, or buy a top-up
pack. The top-up pack price is **25% of the monthly hire price** (FD-15); its contents are set on the Pricing screen as a package
component grant. The purchase flow is a **separate Work Contract** (it is deferred in WC-136) and is a dependency, not part of this pack.

## 5. States

`ESTIMATED` (no row) → `RESERVED` → `SETTLED` | `RELEASED` | `EXPIRED`.

| From | Event | To | Rule |
|---|---|---|---|
| none | estimate | none | answer only |
| none | reserve with a valid receipt of `PROCEED` | RESERVED | atomic ceiling check and hold; idempotent by key |
| RESERVED | settle with actual units | SETTLED | actual may be below or above the hold up to the existing tolerance rule; overrun recorded |
| RESERVED | work failed or cancelled | RELEASED | immediate |
| RESERVED | not settled by `expiresAt` | EXPIRED | sweep job |
| any | reconcile | unchanged | daily self-audit per ADR-034; a discrepancy halts billing for that relationship |

## 6. Classes And Files

| Class | File | Change |
|---|---|---|
| `OfferingAllowanceService` | `src/billing-engine/meter/allowance_service.py` | `estimate(...)`; `expires_at` on reserve; `EXPIRED` handling; no change to existing reserve, settle, release semantics |
| Offering-usage router | `src/billing-engine/relationship_workspace.py` | Routes `estimate` and `balance` |
| `ReservationSweeper` | `src/billing-engine/meter/reservation_sweeper.py` (new) | M3 |
| Migration | `src/billing-engine/` (new, append-only) | `expires_at`, `EXPIRED` state; no destructive change |
| `CreditToolHandler` | `src/professional-runtime/tool_handlers/credit.py` (new, pack A handler) | Estimate, ladder, reserve through the gateway's offering authorizer, settle and release |
| `LadderGuard` | `src/professional-runtime/credit/ladder.py` (new) | Section 4.3; pure function over artifact states |
| Thread Catalog entries | `architecture/reference/billing/thread-catalog.md` and the catalogue data | One entry per component of section 4.1 before it is enabled (C-091) |
| `OfferingAuthorizer` implementation | PR (existing wiring for `ConstitutionalToolGateway`) | Unchanged contract; new component ids |

## 7. Identity And Security

Signed workload identity (ADR-046). The owner evidence id on the command ties each hold to the authorizing decision. A request
whose `requestDigest` differs from the original returns the original receipt only if identical, else a conflict. Row security by
tenant and relationship (existing). A skill cannot name a rupee amount: the handler sends units and components only.

## 8. Errors

`allowance_reached`, `ladder_not_satisfied`, `price_unknown` (no Thread Catalog rate: the call does not run and the platform owner
is told), `estimate_expired`, `second_retry`, `item_ceiling`, `month_cap`, `WBE_COMPONENT_OWNER_REQUIRED` (existing), `ALLOWANCE_CONFLICT`
409 and `ALLOWANCE_DENIED` 422 (existing).

## 9. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GM-R001 | A tool call without a `RESERVED` receipt does not run (existing behaviour stays) | `tests/billing-engine` and gateway test, Python Docker |
| GM-R002 | `estimate` returns `PROCEED`, `NEEDS_OWNER_YES` or `DENY` and creates no hold | allowance service test with PostgreSQL in Docker |
| GM-R003 | A final render without an approved preview is `DENY / LADDER_NOT_SATISFIED`; a preview without a sketch likewise unless marked simple (level 1 case 8) | `LadderGuard` test, Docker |
| GM-R004 | A second retry on one item is `NEEDS_OWNER_YES` (level 1 case 9) | ladder test |
| GM-R005 | The same estimate or reserve with the same key returns the same answer and holds once (level 1 case 10) | idempotency test |
| GM-R006 | Two concurrent reserves cannot exceed the allowance | concurrency test with PostgreSQL in Docker |
| GM-R007 | An unused reservation becomes `EXPIRED` at `expiresAt` and frees the units; settle after expiry is `ESTIMATE_EXPIRED` | sweeper test with a fake clock, Docker |
| GM-R008 | A component with no Thread Catalog entry is `price_unknown`: no run, no hold | catalogue test |
| GM-R009 | Actual above the hold is recorded as an overrun and reconciled; a discrepancy blocks new spend for that relationship | existing reconcile tests extended |
| GM-R010 | `balance` returns plain summaries with no unit names and no other tenant's data | route and row-security tests |
| GM-R011 | Allowance reached returns the two owner choices (wait, or a top-up) and never charges | handler test |
| GM-R012 | Rates and ceilings are read from catalogue and Pricing records; a skill supplying a rupee amount is rejected | handler test |
| GM-R013 | The conversation path's reservations are unchanged | existing WC-134 and ADR-034 tests stay green |
| GM-R014 | Content walkthrough replay: three previews estimated, reserved, settled inside the allowance; a final without preview refused | acceptance replay, Docker |

## 10. Conformance Cases Carried Unchanged

Level 1 cases 8 (final render with no approved preview: `DENY`, `ladder_not_satisfied`), 9 (second retry: `NEEDS_OWNER_YES`)
and 10 (same estimate request repeated with the same key: same reservation, charged once) are GM-R003, GM-R004 and GM-R005.

## 11. Rollout And Rollback

Flags `dma_credit_estimate_enabled`, `dma_credit_ladder_enabled` and `dma_reservation_expiry_enabled`, off by default; the existing reserve, settle and release behave as
today. Stage 1 on Demo with fake providers. Rollback: flags off; the added columns are nullable and ignorable; no migration needs
undoing.

## 12. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 12.1 | Per-component allowances, item ceilings and month caps per plan from the reverse estimate plus 50% | Business Architect, Founder after the pilot (FD-16) |
| 12.2 | Top-up purchase flow and contents (deferred in WC-136) | Separate Work Contract |
| 12.3 | Included boost accounting. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.10):** one wallet model (U5), contingent on the Founder's acceptance of the batch 2 reading (FF-2). **ROUTED to the Founder (Q2):** confirm that the customer-funded top-up, Invoice 2 and the 10% fee stay dormant until the accountant's and counsel's advice, with the included boost as grant entries; if he prefers to retire the top-up, ADR-026 sections 2 to 4 are superseded by an amendment and the grant model still stands | Enterprise Architect (decided); Founder (confirmation) |
| 12.5 | **ROUTED to the Founder (C-091):** register the units of section 4.1a and set their values in the Pricing Console; no unit runs before its entry exists | Founder |
| 12.4 | Default hold of 15 minutes | Platform IT Expert after replay |

Stop and raise a blocker if any design lets a skill name a price, runs an unpriced component, or bypasses the reservation.

## 13. Done Oracle

Pack M is built when GM-R001 to GM-R014 and GM-R020 to GM-R025 pass in Docker at the recorded head, the existing ADR-034, WC-134 and WC-170 billing
tests are unchanged, every enabled component has a Thread Catalog entry, and a replay shows previews metered and a skipped
ladder rung refused. Nothing is deployed without a separate Founder start.
