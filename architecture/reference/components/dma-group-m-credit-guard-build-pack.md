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

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | Binding record is **ADR-066** (PROPOSED). A **late settlement** (usage that settles after the allowance is spent) is absorbed by the platform, never charged to the customer | EA batch 2 |
| U2 | **Top-up contents are derived** from the price so the 55% floor holds; the 25% price is the rule, the contents are the output (C-089) | ADR-066 |
| U3 | The unit list includes **`boost.included_spend`**. A credit top-up **never funds ad spend** | ADR-066 |
| U4 | Add requirements GM-R020 to GM-R022 | this update |

| ID | Requirement | Test and where |
|---|---|---|
| GM-R020 | A late settlement over the allowance is booked as platform cost, not to the customer | settle test, .NET Docker runner |
| GM-R021 | Top-up contents recompute from the plan price and fail the build if margin would fall under the floor | calculator test, Docker |
| GM-R022 | A credit top-up cannot be used by the boost executor | guard test, Docker |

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
| M7 | **Included boost accounting** | WAOOAW-paid, inside C-056 for visibility (FD-2); held until its constitutional confirmation |

## 4. Design

### 4.1 Which mechanism a cost uses

| Cost | Mechanism | Component id (examples; each needs a Thread Catalog entry before enabling) |
|---|---|---|
| Observation read | Offering usage, unit = 1 read | `observation.read.google_place`, `observation.read.site_audit`, `observation.read.youtube_public` |
| Model call | Offering usage, unit = tier-priced call | `model.local`, `model.mid`, `model.frontier` (units from the binding rates, pack D) |
| Image, clip, avatar minute | Offering usage, unit = 1 item, 5 seconds, 1 minute | `media.image`, `media.clip_5s`, `media.avatar_minute` |
| Content safety scan (pack E, ADR-061) | Offering usage, unit = 1 image scan, 1 text scan, 1 wasted render | `media.scan_image`, `media.scan_text`, `media.scan_waste`; registered by the Founder before any enablement; a discarded render is not charged to the owner |
| WhatsApp template message | Offering usage, unit = 1 message | `whatsapp.template_utility`, `whatsapp.template_marketing` |
| Boost | Spend chain (`authorize` then `reserve` then `charge` then `reconcile`) after the artifact is approved and scope-confirmed | held (FD-2) |

Money and units: the owner never sees units. Rupee figures come from the Founder-set rates in the Thread Catalog and the binding
(pack D). **No rate, allowance or price is typed into a skill or into this pack.**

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
| 12.3 | Included boost accounting after the constitutional confirmation of FD-2 | Enterprise Architect, Founder |
| 12.4 | Default hold of 15 minutes | Platform IT Expert after replay |

Stop and raise a blocker if any design lets a skill name a price, runs an unpriced component, or bypasses the reservation.

## 13. Done Oracle

Pack M is built when GM-R001 to GM-R014 pass in Docker at the recorded head, the existing ADR-034, WC-134 and WC-170 billing
tests are unchanged, every enabled component has a Thread Catalog entry, and a replay shows previews metered and a skipped
ladder rung refused. Nothing is deployed without a separate Founder start.
