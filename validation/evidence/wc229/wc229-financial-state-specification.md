# WC-229 financial-state specification (closes IR3-13 to IR3-18, IR3-20, IR3-34)

Preparation only. This specifies behaviour for the implementation to build; it changes no price, package or ledger. The reference model `scripts/professional_evaluation/wc229_financial_state.py --check` proves the rules below on explicit scenarios (integer paise).

## 1. Cost-floor wording (I-2 exact text, proposed; not issued)

"The minimum margin is at least 60 percent of GST-exclusive revenue. **Configuration floor:** the sum of the Thread Catalog rates at the declared hard ceilings, including their cost buffers, must not exceed 40 percent of GST-exclusive revenue at worst case. **Realised economics:** actual costs (inference, media, essential and urgent platform costs, payment-processing fees, absorbed overruns, credits) are recorded as they occur. The buffer is a configuration bound and is never reported as realised cost or as profit." The Starter worst case is 59.39 percent under the combined catalogue and trial-rate sensitivity, so Starter approval is blocked and its 81-unit pool is not activated until compliant economics and adequate value are shown (P6.11).

## 2. Pooled capacity floor (IR3-13)

The pooled floor is a conservative, configuration-time bound computed from hard ceilings. It is never presented as realised cost.

## 3. Exposure states (IR3-14)

Each reservation is in exactly one state and contributes one amount:

| State | Amount |
|---|---|
| open | its ceiling |
| partial | actual of the completed part plus the ceiling of the unsettled remainder |
| uncertain (expired without settlement) | its ceiling, persisting until resolved |
| late (success after write-off) | its actual |
| excess (actual above ceiling) | its actual |

Settled reservations contribute their actual. No reservation is counted in two states.

## 4. Top-up lots (IR3-15, IR3-17)

A carried lot recognises revenue in proportion to consumption (paid times consumed over units). The cap increment is 40 percent of recognised lot revenue. A refund of the unused part reduces revenue once; the processing fee of a refund is a separate cost. The model proves recognised revenue equals net revenue after full use and refund, and a second refund is zero.

## 5. D6 sizing and ceilings (IR3-16)

Statistical sizing (the mean-based weights, 1.5 times the mean) is separate from the hard ceilings (attempts, tokens, media calls, steps), which are enforced at reserve time. A weight never exceeds the hard ceiling.

## 6. Essential and urgent platform costs (IR3-18)

Actual cost is attributed to the hire's period; a worst-case provision is part of the floor test; no customer right is blocked by an enforcement ceiling.

## 7. Late success after write-off (IR3-34)

A late success is a finance event only. The artifact is quarantined and is released only after revalidation against the current authority (approval, consent, capability).

## 8. Counsel and Founder dependencies

GST treatment of refunds, processing-fee treatment, and package approval remain placeholders (I-2, WD-17, WD-15). No default is invented; a dependent operation reports BLOCKED.
