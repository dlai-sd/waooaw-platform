# G-31: two bounded decision items (top-up funded reservations)

Neither item reopens an accepted commercial principle, and no conversion factor is invented. Numbers are UNAPPROVED illustrations.

## Item 1. Component units to top-up lot units

**Existing definitions.**
- A top-up lot is capacity bought on top of the plan: `units` of the lot are the internal Professional Work Unit (PWU) (financial-state specification section 4; ADR amendment decision 2, `WORK_CAPACITY`, "internal unit: the Professional Work Unit").
- Allowances are per component and one component never draws on another (decision 2). The conversation, standing-duty and continuity components have their own envelopes.
- `reserve` and `settle` on the `WORK_CAPACITY` component already take a positive integer number of *weighted* units; an activity's `weight` is its PWU (decision 3, 4, 7). The thread units a recipe consumes are priced inside the weight (`weight x pwu_ceiling_paise` is at least the marked-up thread cost of the recipe), so a thread unit is never separately entitled.

**Ambiguity.** `AllowanceService.reserve` takes `maximum_units` for whatever component the request names, and the lot funding call takes a separate `reserved_units`. Nothing in code says they are the same number, and nothing says a lot may fund a component that is not `WORK_CAPACITY`.

**Numerical example.** Lot: 100 PWU for net 10,000 paise. An activity with weight 3 is reserved on `WORK_CAPACITY`: `maximum_units = 3`. Under the existing definitions the lot earmarks 3 PWU (cap share `40% * (10,000 * 3 // 100) = 120` paise) and a completed settlement consumes 3. A partial completion settles the completed part's weighted units (specification section 3, "partial"), say 2, so the lot consumes 2 and the earmark reversal releases the third. Nothing is converted: the number on the reservation is the number on the lot.

**Ratified by the Founder on 2026-12-28.** Identical weighted units with no conversion, and only for `WORK_CAPACITY`: a top-up lot may fund only a `WORK_CAPACITY` reservation, `reserved_units = maximum_units`, and `top_up_consumed_units = actual_units`. A reservation on any other component, or one whose component kind cannot be read, is refused (never guessed). This introduces no factor. The code change is small (derive the two numbers; refuse other kinds) and waits only for the Founder to confirm that top-ups fund `WORK_CAPACITY` alone.

## Item 2. Cross-period incurred-cost coverage

**Existing authority (not reopened).** Cost is attributed to the period containing `reserved_at` (ADR-066 Addendum 1). The cap is 40 percent of net revenue attributed to the period (so the margin floor is 60 percent). A top-up earmark is taken from the funded amount and equals the cap increment when consumed, so nothing is capped twice (specification section 4). Reading B, accepted: the earmark sits in the reservation period; the consumed revenue and its permanent cap increment are recognised in the settlement period. Actual cost is platform-borne, never transferred to the customer (section 6). Refund principal reduces revenue once through the existing REFUND entry.

**Ambiguity.** Reversing the whole earmark in the reservation period can leave that period with less cap than the cost it has already incurred. No approved rule says whether that period keeps the cover.

**Worked example, Option C (all figures paise, UNAPPROVED illustrations).** Period P1: subscription net revenue 2,500, cap 1,000. Lot: gross 11,800, net 10,000, 100 units. P1 reserves 10 units: earmark `40% * (10,000 * 10 / 100) = 400`, so P1 cap is 1,400. P1 already has 900 of other incurred cost. On the first day of P2, 8 units are consumed: recognised revenue `10,000 * 8 / 100 = 800`, permanent cap increment `320`; the work's actual cost is 320, attributed to P1, so P1 incurred is `900 + 320 = 1,220`. P2 has its own subscription net revenue of 2,500 (cap 1,000).

| | P1 cap | P2 cap | Conserved increment |
|---|---|---|---|
| Earmark (P1) | +400 | | |
| Option C reversal in P1: only what keeps P1 covered, `1,400 - 1,220 = 180` | -180 | | |
| Recognition in P2: `320 - 220 retained = 100` | | +100 | |
| Totals for the lot's work | 1,000 + 220 = **1,220** | 1,000 + 100 = **1,100** | 220 + 100 = **320**, the authorised increment, once |

- **Per-period margin protection.** P1's cap (1,220) equals its incurred cost, so P1 is never over its ceiling after the fact and no shortfall is recorded. P2's cap is 220 lower than it would be under a full reversal (1,100, not 1,320), which constrains P2's admission by exactly the timing difference, so the platform does not spend ahead of revenue.
- **Cumulative 60 percent.** Revenue recognised over both periods is `2,500 + 2,500 + 800 = 5,800`. The two caps sum to `1,220 + 1,100 = 2,320 = 40% of 5,800`. The cap is conserved exactly, so the minimum margin holds over the two periods.
- **Conservation of the authorised increment.** The lot's entries are +400, -180 and +100: they sum to 320, the increment for 8 units, and nothing else is added.
- **The two unused units.** Their share (`40% * 200 = 80`) is part of the 180 reversed and so is released; it is never recognised.
- **Refunds.** Under the agreed top-up policy, capacity that was normally consumed is not refundable, so the 8 consumed units are not refunded and their cap stays as recorded (retained 220 in P1, recognised 100 in P2). What is refundable is the unused principal, by the lot's close-out (`10,000 - 800 recognised`), which touches no cap beyond the earmark release already counted. An exceptional remedy for consumed capacity follows the existing authority, not this mechanism, and any REFUND entry it produces is the existing one in the period of the remedy. Processing cost stays a separate cost event.
- **No double counting.** Every entry has its own event id (`topup-earmark`, `topup-earmark-reversal`, `topup-recognition`), so a replay writes nothing, and the recognition is the cumulative difference, so it is written once.

**Options compared.** A (hold, current code): nothing written, safe, the lot's consumption unrecorded. B (reverse in full, record the shortfall): P1 cap 1,000 against 1,220 incurred, a 220 shortfall after the fact and a ceiling crossed. C: above. **Ratified by the Founder on 2026-12-28:** Option C, subject to preserving per-period exposure protection, cumulative cap conservation and separate accounting for retained earmarks and recognised revenue (retained earmarks are recorded per settlement step and listed in `business.v_topup_retained_earmarks`; recognised revenue stays the lot's own record). **Recommended resolution:** C. It is the only option that keeps every accepted principle together. It changes the per-period shape of a settled rule (the P2 increment is 100, not 320), so it is for Founder ratification, not independent authority. Until ratified the code stays on A.

## G-32 restated (LLM independence preserved)
No model-specific minimum tier is introduced. The only tiers are the abstract classes the routing already uses (`local`, `mid`, `frontier`), never a model or provider name. What is missing is a *declared* minimum abstract class per prompt class. The proposal is to take it from the existing qualification (a prompt class's minimum is the lowest abstract class whose qualified models pass its existing gates), not to state it by hand. Until that qualification exists, continuity keeps the tier the prompt class already runs at, which is always compliant. Brevity as a prompt-layer instruction remains behind the existing qualification gate. Nothing is built for either.

## Engineering that followed the ratification
- Item 1: `reserve(..., top_up=TopUpFunding(lot_id))` earmarks the reservation's own maximum units and `settle` consumes the actual units, capped at what was earmarked; only components listed in `TOPUP_CAPACITY_COMPONENT_IDS` (declared as WORK_CAPACITY) may be funded, and none declared means none may. The caller-stated unit parameters are gone.
- Item 2: `plan_cross_period` in `meter/top_up_cap.py` implements Option C; the retained earmark is recorded per step (`retained_paise`, migration `wc230-07`). Funded late settlement and the BP/PR call sites are no longer waiting on a decision.
