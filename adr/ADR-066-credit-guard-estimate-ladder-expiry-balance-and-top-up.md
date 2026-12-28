# ADR-066 — Credit Guard On The Billing Engine Offering-Usage Chain And The Spend Chain (REQ-04)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211)  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (pack M; REQ-04; Founder decisions FD-15, FD-16)  
**Extends / Amends:** ADR-034 (sections 2.1 reservations and 4 Thread Catalog: adds `estimate`, `balance`, `EXPIRED`, the ladder and the unit list); ADR-024 (the unit-priced top-up packs and the DMA unit table are no longer offered prices)  
**Relates to:** ADR-026 (Ad Spend Wallet), ADR-042, ADR-062, ADR-065; WC-170 spend chain; C-043, C-051, C-088 to C-091  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md`

---

## Context

The mesh asked for a credit guard with estimate, reserve, commit, release and a cost ladder. Verified 2026-12-10 (pack M section 2): the Billing
Engine already has it twice, for different jobs.

| Job | Mechanism | Where |
|---|---|---|
| Cost of work **inside an operation** (model calls, reads, media) in package units | **Offering usage**: `reserve`, `settle`, `release`, `reconcile`; states `RESERVED`, `SETTLED`, `RELEASED`; receipt with `catalogueThreadId`, rate version and paise | `src/billing-engine/relationship_workspace.py`, `meter/allowance_service.py`, `meter/component_units.py` |
| **Approved external spend** tied to one exact artifact (boost, paid placement) | **Spend chain** (WC-170, sandbox only): `authorize`, `reserve`, `charge`, `reconcile`; needs the approved and scope-confirmed digest and evidence ids; a `DISCREPANCY` blocks new spend | `src/billing-engine/spend_chain/private_routes.py` |

`ConstitutionalToolGateway.call` already refuses to run without an offering reservation. Missing: estimate without a hold, ladder rules,
reservation expiry, components for reads, mid and frontier calls, images, clips and avatar minutes, an owner-readable balance, and a top-up
rule. ADR-034 and ADR-024 carry rupee top-up packs (₹299, ₹199) and a DMA unit table; `dma-bundle-definitions.md` section 5 holds a unit-priced
table that is stale. The Founder fixed a top-up at 25% of the monthly hire price (D7) and allowances from the reverse-journey estimate plus 50% (D6).
C-089 says candidate prices do not meet the 55% floor today; this ADR prices nothing.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-043** | The customer-approved spend ceiling is a floor; paid spend never exceeds it |
| **C-051** | The owner is told remaining capacity in plain terms, never units |
| **C-088 / C-089 / C-090** | Billing profile; no price (including a top-up or promotion) below the cost floor plus the Founder-set margin, rejected **at configuration**; price protection during a contract |
| **C-091** | Every cost, charged, absorbed or shared, has a Thread Catalog entry **before** it is incurred |
| **C-048** | The platform may not exploit its information advantage over the owner: no charge without a visible estimate or consent |
| **C-079** | CE unavailable: no new costed action |

## Decision

1. **No new service and no second ledger.** Costs inside an operation use the offering-usage chain; approved external spend of the customer's
   money uses the spend chain. A cost is never recorded in both.
2. **Estimate (no hold).** `POST .../offering-usage/estimate` returns `PROCEED`, `NEEDS_OWNER_YES` or `DENY` with a range, the allowance left and a
   reason from a closed set (`ALLOWANCE_REACHED`, `LADDER_NOT_SATISFIED`, `SECOND_RETRY`, `PRICE_UNKNOWN`, `ITEM_CEILING`, `MONTH_CAP`). It is idempotent and
   creates nothing. `reserve` re-checks the ceiling atomically; an estimate is never a promise.
3. **The skill states units and components, never rupees.** The tool request carries a `costClass` hint; PR prices through the catalogue and the binding. A request that names a rupee amount is refused.
4. **Ladder.** Sketch before preview, preview before final; one controlled retry inside the allowance, a second returns `NEEDS_OWNER_YES`. Ordering is enforced in PR (`LadderGuard`) from
   artifact states supplied by BP, **before** any reserve. **WBE is final on money:** item ceiling, month cap and the allowance are enforced atomically
   in `reserve`; the ceilings are read from the Pricing screen's records, never typed into a skill or code.
5. **Reservation expiry.** `RESERVED` becomes `EXPIRED` at `expiresAt` (a per-component setting; 15 minutes is a placeholder), freeing the units with an audit row. `settle` after expiry is
   `ESTIMATE_EXPIRED`; the handler estimates again and never runs on an old hold. **If a provider call nevertheless ran** (a late success), the cost is recorded by `reconcile` as a late settlement, **absorbed by the
   platform**, never charged to the owner beyond what she had, and counts toward the discrepancy rule (a discrepancy halts billing for that relationship).
6. **Balance.** `GET .../offering-usage/balance` returns remaining capacity per component and a plain-language line for the owner (group N). No unit names reach the owner.
   Emergency Stop, approvals, honest-limitation notices and constitutional-floor items are **never metered or blocked** by an allowance.
7. **Thread Catalog before enablement (C-091).** No component runs, reserves or is shown without a registered entry (`price_unknown`: no run, no hold, platform owner told). Registered by the
   Founder: `observation.read.*`, `model.local`, `model.mid`, `model.frontier`, `media.image`, `media.clip_5s`, `media.avatar_minute`, `media.scan_image`, `media.scan_text`, `media.scan_waste` (ADR-061, platform-absorbed),
   `whatsapp.template_utility`, `whatsapp.template_marketing`, and, when its memo is accepted, `boost.included_spend` (platform-absorbed, ADR-026 wallet grant). Enabling is a per-component flag.
8. **Top-up.** **D7 prevails:** a credit top-up pack is priced at **25% of the monthly hire price**. Its **contents are derived from that price**, not the reverse: units whose marked-up cost at the declared ration leaves the
   price above the bundle cost floor plus the Founder-set margin; WBE rejects a configuration that cannot (C-089). The Founder sets the price and the margin; **no price, margin, allowance or rate is in code or in a skill**.
   The unit-priced packs of ADR-024 and the table in `dma-bundle-definitions.md` section 5 are **internal cost references only**, not offered prices. While a concierge pilot runs without a customer price
   (FD-16), no top-up is sold. **A credit top-up never funds ad spend and ad spend never buys units:** ad spend is the Ad Spend Wallet (ADR-026, WBE bucket `ad_spend`, C-056).
9. **Allowances.** Per-component allowances per plan are the reverse-journey estimate plus 50% (D6): proposed by the Business Architect from measured cost, approved by the Founder, stored as package component grants with
   the estimate id as basis. A cut for an existing customer during a contract is a price change under C-090.
10. **Failure.** WBE unreachable: no costed tool runs (`credit_service_unavailable`, fail closed); tools of cost class `none` (`context.read`, `policy.check`, `contact.read`) still run.
11. **Unchanged.** Conversation-path reservations (WC-134), the existing reserve, settle and release semantics, the discrepancy halt, and the WC-170 spend chain's own authorization.
12. **Boost.** Included-boost accounting is **not** decided here; the interpretation memo (session record) and the Founder's acceptance come first. This ADR only requires that, when built, boost cost
    lines have Thread Catalog entries and that customer-funded spend uses the spend chain.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| A new credit service or ledger | Two money ledgers for one cost; WBE already reserves, settles and reconciles |
| Skill-declared prices or allowances | A skill could set its own price; C-089 and C-091 forbid |
| Ladder enforced only in the skill | An untrusted proposer cannot police its own spend |
| Ladder enforced only by WBE | WBE does not know artifact states; it enforces ceilings, PR enforces order |
| Keep ADR-024's rupee top-up packs | Conflicts with D7; priced without the floor test of C-089 |
| Top-up buys ad spend or the reverse | Breaks segregation and invoice lines of C-056 and C-038 |
| Charge the owner for an expired-but-run call | C-048: a cost the owner never saw estimated |
| Fail open to `NEEDS_OWNER_YES` when WBE is down | Costs without a reservation |

## Accepted amendment (2026-12-27)

Addendum 1 (pooled capacity, cost enforcement and commercial mechanisms) was accepted by the Founder on 2026-12-27: `adr/ADR-066-addendum-1-pooled-capacity-cost-enforcement.md`. Where it differs from the text above, the Addendum controls (it supersedes nothing silently: each point is listed there).

## Consequences

- Estimate-before-spend and the ladder protect the owner's allowance and the platform's margin without new infrastructure; the owner is asked before a costly step, not after.
- Reservation expiry adds a sweeper and a state to a money path; late settlements become visible discrepancies.
- Pricing stays the Founder's; the pilot can run without a price, which delays top-up work but not the guard.
- Margin risk remains open (candidate prices miss the 55% floor; the included boost adds a cost line). This ADR makes it visible, not solved.

## Implementation Prerequisites

1. Founder acceptance. 2. Founder: register the units of decision 7. 3. Business Architect: allowances and top-up contents from measured cost. 4. Platform IT Expert: `estimate`, `balance`, `expires_at`/`EXPIRED`, `ReservationSweeper`,
   `CreditToolHandler`, `LadderGuard`, append-only migration (nullable columns). 5. Tests (Docker) GM-R001 to GM-R014: no run without `RESERVED`, estimate holds nothing, ladder, retry, idempotency, concurrent reserves,
   expiry with a fake clock, `price_unknown`, overrun reconcile, plain balance, no skill rupee amount, WC-134/ADR-034/WC-170 tests unchanged. 6. Flags `dma_credit_estimate_enabled`, `dma_credit_ladder_enabled`, `dma_reservation_expiry_enabled`, off by default.
