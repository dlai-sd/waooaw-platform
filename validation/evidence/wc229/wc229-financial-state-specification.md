# WC-229 financial-state specification (closes IR3-13 to IR3-18, IR3-20, IR3-34)

Preparation only. This specifies behaviour for the implementation to build; it changes no price, package or ledger. The reference model `scripts/professional_evaluation/wc229_financial_state.py --check` proves the rules below on explicit scenarios (integer paise).

## 1. Cost-floor wording (I-2 exact text, proposed; not issued)

"The minimum margin is at least 60 percent of GST-exclusive revenue. **Configuration floor:** the sum of the Thread Catalog rates at the declared hard ceilings, including their cost buffers, must not exceed 40 percent of GST-exclusive revenue at worst case. **Realised economics:** actual costs (inference, media, essential and urgent platform costs, payment-processing fees, absorbed overruns, credits) are recorded as they occur. The buffer is a configuration bound and is never reported as realised cost or as profit." The Starter worst case is 59.39 percent under the combined catalogue and trial-rate sensitivity, so Starter approval is blocked and its 81-unit pool is not activated until compliant economics and adequate value are shown (P6.11).

## 2. Pooled capacity floor (IR3-13)

The pooled floor is a conservative, configuration-time bound computed from hard ceilings. It is never presented as realised cost.

## 3. Exposure (IR3-14, RC-06)

Exposure of a reservation is **actual incurred plus the remaining unresolved maximum**. The remaining maximum is set independently by the component that knows the unfinished work (never inferred as ceiling minus actual, because actual can exceed the ceiling), and it is replaced, never added to, when the work resolves.

| Situation | Incurred | Unresolved maximum | Exposure |
|---|---|---|---|
| open | 0 | its ceiling | its ceiling |
| partial | actual of the completed part | the independently bounded remainder | sum |
| uncertain (expired, outcome unknown) | known actual | unchanged; nothing is released | sum, persisting until resolved |
| overrun | actual above the ceiling (reported as excess, inside incurred, so counted once) | remainder | sum |
| settled or late settled | known actual plus the actual of the resolved part | 0 | incurred; a late actual above the maximum raises exposure to the actual |

No reservation is counted twice. The reference model proves the overrun, expiry, late-settlement and late-actual-above-maximum cases.

## 4. Top-up lots (IR3-15, IR3-17, RC-07)

- **Net basis.** Revenue and the cap are computed on the net (GST-exclusive) amount of the invoice, with GST split half up once per invoice; the gross payment is never the revenue.
- **Recognition.** `recognised(c) = net_paid * c // units` cumulatively; each period's increment is the difference of two cumulative values, so increments telescope and the total over all consumption is exact. Cap increment is 40 percent of recognised revenue.
- **Rounding residual.** At close-out the refund is the complement `net_paid - recognised - refunded so far`, so the residual goes to the refund side (the customer) and is allocated once; recognised plus refunded equals net paid exactly (the review case: paid 100, 3 units, 1 consumed gives recognised 33, refund 67). Partial refunds use cumulative flooring over refunded units from the unused end.
- **Reserving before consumption.** A funded lot may earmark capacity for a reservation: the earmark equals the cap share of the funded units (the same cumulative formula), taken from the funded amount and not from recognition, so a reservation cannot raise its own cap. When the units are consumed, the earmark equals the cap increment, so nothing is recognised or capped twice.
- **Replay.** Every consumption, partial refund and close-out carries an event id; replaying an applied id changes nothing.
- The processing fee of a refund is a separate cost; refund principal reduces revenue once. A second refund is zero.

## 5. D6 sizing and ceilings (IR3-16)

Statistical sizing (the mean-based weights, 1.5 times the mean) is separate from the hard ceilings (attempts, tokens, media calls, steps), which are enforced at reserve time. A weight never exceeds the hard ceiling.

## 6. Essential and urgent platform costs (IR3-18)

Actual cost is attributed to the hire's period; a worst-case provision is part of the floor test; no customer right is blocked by an enforcement ceiling.

## 7. Late success after write-off (IR3-34)

A late success is a finance event only. The artifact is quarantined and is released only after revalidation against the current authority (approval, consent, capability).

## 8. Counsel and Founder dependencies

GST treatment of refunds, processing-fee treatment, and package approval remain placeholders (I-2, WD-17, WD-15). No default is invented; a dependent operation reports BLOCKED.
