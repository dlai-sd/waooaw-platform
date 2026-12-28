# G-31: two bounded decision items (top-up funded reservations)

Neither item reopens an accepted commercial principle, and no conversion factor is invented. Numbers are UNAPPROVED illustrations.

## Item 1. Component units to top-up lot units

**Existing definitions.**
- A top-up lot is capacity bought on top of the plan: `units` of the lot are the internal Professional Work Unit (PWU) (financial-state specification section 4; ADR amendment decision 2, `WORK_CAPACITY`, "internal unit: the Professional Work Unit").
- Allowances are per component and one component never draws on another (decision 2). The conversation, standing-duty and continuity components have their own envelopes.
- `reserve` and `settle` on the `WORK_CAPACITY` component already take a positive integer number of *weighted* units; an activity's `weight` is its PWU (decision 3, 4, 7). The thread units a recipe consumes are priced inside the weight (`weight x pwu_ceiling_paise` is at least the marked-up thread cost of the recipe), so a thread unit is never separately entitled.

**Ambiguity.** `AllowanceService.reserve` takes `maximum_units` for whatever component the request names, and the lot funding call takes a separate `reserved_units`. Nothing in code says they are the same number, and nothing says a lot may fund a component that is not `WORK_CAPACITY`.

**Numerical example.** Lot: 100 PWU for net 10,000 paise. An activity with weight 3 is reserved on `WORK_CAPACITY`: `maximum_units = 3`. Under the existing definitions the lot earmarks 3 PWU (cap share `40% * (10,000 * 3 // 100) = 120` paise) and a completed settlement consumes 3. A partial completion settles the completed part's weighted units (specification section 3, "partial"), say 2, so the lot consumes 2 and the earmark reversal releases the third. Nothing is converted: the number on the reservation is the number on the lot.

**Recommended resolution.** Identity, and only for `WORK_CAPACITY`: a top-up lot may fund only a `WORK_CAPACITY` reservation, `reserved_units = maximum_units`, and `top_up_consumed_units = actual_units`. A reservation on any other component, or one whose component kind cannot be read, is refused (never guessed). This introduces no factor. The code change is small (derive the two numbers; refuse other kinds) and waits only for the Founder to confirm that top-ups fund `WORK_CAPACITY` alone.

## Item 2. Cross-period incurred-cost coverage

**Existing authority.**
- Cost is attributed to the period containing `reserved_at` (ADR-066 Addendum 1; the exposure query); the cap is a per-period admission control checked at reserve time.
- The top-up earmark is taken from the funded amount and equals the cap increment when consumed, so nothing is capped twice (specification section 4); Reading B (accepted) holds the earmark in the reservation period and recognises in the settlement period.
- Actual cost is platform-borne and attributed to the hire's period; no customer right is blocked by an enforcement ceiling (section 6); a shortfall is never transferred to the customer.

**Ambiguity.** Reading B reverses the whole earmark in P1 at settlement. If P1 already carries incurred cost that the earmark was covering, reversing it in full leaves P1 below its own incurred cost. No approved rule says whether P1 keeps the cover or the shortfall is recorded.

**Numerical example.** P1 cap from the subscription is 1,000. The earmark adds 400, so P1 cap is 1,400. P1 already has 900 of other incurred cost and this work's actual cost is 320, so P1 exposure is 1,220. At settlement in P2 (8 units consumed, recognised cap increment 320):
- Option A (current, held): nothing is written; P1 stays 1,400, P2 stays unchanged, until the Founder resolves. Safe, but the lot's consumption is not recorded.
- Option B (reverse in full, record the shortfall): P1 cap falls to 1,000 against 1,220 incurred, a platform-borne shortfall of 220 recorded in P1; P2 gets 320. Total cap for the work is 320, but a ceiling is crossed after the fact.
- Option C (partial reversal with retained cover): reverse only what keeps P1 covered, 1,400 - 1,220 = 180; retain 220 in P1; P2 recognises 320 - 220 = 100. Total for the work is exactly 320, P1 stays covered, no shortfall, no double counting, no ceiling overridden, nothing charged to the customer. Departure: the P2 cap increment is 100, not the 320 the specification states for that period, so the recognition-equals-increment statement holds in total but not per period.

**Recommended resolution.** Option C, because it is the only option that keeps every accepted principle at once (no shortfall, no override of a ceiling, no double count, the 60 percent margin share unchanged in total). It still changes the per-period shape of a settled rule, so it needs the Founder's explicit acceptance. Until then the code stays on Option A (`GATED_CROSS_PERIOD`): nothing is forced.

## G-32 restated (LLM independence preserved)
No model-specific minimum tier is introduced. The only tiers are the abstract classes the routing already uses (`local`, `mid`, `frontier`), never a model or provider name. What is missing is a *declared* minimum abstract class per prompt class. The proposal is to take it from the existing qualification (a prompt class's minimum is the lowest abstract class whose qualified models pass its existing gates), not to state it by hand. Until that qualification exists, continuity keeps the tier the prompt class already runs at, which is always compliant. Brevity as a prompt-layer instruction remains behind the existing qualification gate. Nothing is built for either.
