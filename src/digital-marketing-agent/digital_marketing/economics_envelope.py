# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.4 (WC229-R007: the fee counted inside the marketing budget, contribution reported apart from WAOOAW's margin, no return promised without a verified margin and baseline)
# Constitutional basis: C-049, C-059, C-062
"""The economics envelope of a marketing budget, built only from figures that are known.

The owner's budget is the whole of what they spend on marketing, so the hire fee is inside it: what is left to spend is the budget less the fee, never the budget plus the
fee. The owner's contribution per sale is their price less their cost of a sale, and only when both are figures the owner stated; otherwise it is unknown and the envelope
says so rather than estimating. The customer contribution margin is that contribution as a percent of the price. WAOOAW's internal employment margin is not an input here, never enters the customer's figures and is never shown to the customer. No return is ever promised: with a known positive
contribution and a stated baseline the envelope shows how many sales cover the budget and whether the baseline would, which is arithmetic on the owner's own figures,
not a forecast.
"""

from __future__ import annotations

import math
from typing import Any

UNKNOWNS = (
    "BUDGET_UNKNOWN",
    "FEE_UNKNOWN",
    "PRICE_UNKNOWN",
    "COST_UNKNOWN",
    "BASELINE_UNKNOWN",
    "BUDGET_BELOW_FEE",
    "CONTRIBUTION_NOT_POSITIVE",
)


def _known(value: Any) -> float | None:
    return (
        float(value)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and value >= 0
        else None
    )


def build_envelope(budget: Any, fee: Any, price: Any, cost: Any, baseline_sales: Any, evidence: list[str]) -> dict[str, Any]:
    """`budget` is the owner's total marketing budget for the period, `fee` the hire fee for it, `price` and `cost` the owner's price and cost of one sale and
    `baseline_sales` the sales the period would bring without the work; each is a figure the owner or the platform's pricing record stated, or None."""
    spend, hire, sale_price, sale_cost, baseline = (_known(value) for value in (budget, fee, price, cost, baseline_sales))
    unknown: list[str] = []
    if spend is None:
        unknown.append("BUDGET_UNKNOWN")
    if hire is None:
        unknown.append("FEE_UNKNOWN")
    if sale_price is None:
        unknown.append("PRICE_UNKNOWN")
    if sale_cost is None:
        unknown.append("COST_UNKNOWN")
    if baseline is None:
        unknown.append("BASELINE_UNKNOWN")
    spendable = None if spend is None or hire is None else spend - hire
    if spendable is not None and spendable < 0:
        unknown.append("BUDGET_BELOW_FEE")
    contribution = None if sale_price is None or sale_cost is None else sale_price - sale_cost
    margin = None if contribution is None or sale_price is None or sale_price == 0 else round(100 * contribution / sale_price, 2)
    if contribution is not None and contribution <= 0:
        unknown.append("CONTRIBUTION_NOT_POSITIVE")
    break_even = math.ceil(spend / contribution) if spend is not None and contribution is not None and contribution > 0 else None
    if break_even is None or baseline is None:
        scenario = "UNKNOWN"
    else:
        scenario = "COVERS_BUDGET" if baseline >= break_even else "DOES_NOT_COVER_BUDGET"
    return {
        "type": "ECONOMICS_ENVELOPE",
        "budget": spend,
        "fee": hire,
        "spendable": spendable,
        "contributionPerSale": contribution,
        "contributionMarginPercent": margin,
        "breakEvenSales": break_even,
        "baselineScenario": scenario,
        "returnPromise": "NONE",
        "unknown": unknown,
        "evidence": evidence,
        "limitations": ["no_return_promised"],
    }


__all__ = ["build_envelope"]
