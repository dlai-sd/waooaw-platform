# Implements: validation/evidence/wc229/wc229-cba-institutional-response.md (Chief Business Architect decisions, revision 2)
# Constitutional basis: C-059 (Implementation Traceability), C-089 (Minimum Margin Floor), C-090 (Price Stability), C-091 (Thread Catalog Sovereignty)
"""Deterministic commercial model behind the Chief Business Architect response, revision 2. No model call, network, spend or repository write except --write.

Professional Work Units (PWU) are the one counted pool. 1 PWU is INR 5.00 of HARD ceiling cost, so any mix of activities stays inside the cost envelope by
construction. All 23 competencies map to standing duties (uncounted), pooled work (PWU), specialist engagements or separately authorised execution. DMA, not
the customer, allocates the pool across the competencies by marginal value per PWU against the business objective (the allocation policy below).

Every unit cost is an ASSUMED upper bound (trial-spend-rates.v1.json and the historical thread catalogue); nothing here is a price, a package or an applied
configuration. Package quantities, top-up prices and credit calibrations are provisional until the authorised read-back and Founder approval.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_cba_model --research /tmp/pit69 [--write|--check|--check-doc]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

from professional_evaluation.wc229_research import verified_research_dir

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "validation/evidence/wc229/registers/cba-commercial-model.json"
DOC = ROOT / "validation/evidence/wc229/wc229-cba-institutional-response.md"

GST = 18
CALL = 540
AUTO_ATTEMPTS = (
    2  # ADR-066 section 4: the initial attempt plus one controlled retry; a third needs the owner's yes and is a new PWU (EA M4)
)
IMAGE = 230
CLIP = 1725
AVATAR_MIN = 1438
VOICE_PLAN = 27500
INFRA = 15000
PAYMENT_PCT = 2
WA_WINDOW = 70
READ_PAISE = 20
PWU_PAISE = 500
SIZING_PCT = 80
CAP_PCT = 40
ON_DEMAND_RESERVE_PCT = 20
EXPECTED_USE_PCT = 45
TOPUP_CONTINGENCY_PCT = 10

# (id, competency, class, hard-ceiling cost in paise, phase). Class PWU is pooled work; weights are derived from the ceiling.
PWU_ACTIVITIES: list[tuple[str, str, int, int]] = [
    ("DIAGNOSTIC_REPORT", "S01", 8 * CALL, 1),
    ("AUDIENCE_SEGMENTS", "S02", 4 * CALL, 1),
    ("COMPETITOR_COMPARISON", "S03", 10 * CALL, 1),
    ("PRESENCE_AUDIT", "S05", 6 * CALL, 1),
    ("PRESENCE_REPAIR_PACK", "S05", 4 * CALL, 1),
    ("BRAND_OPTIONS", "S06", 8 * CALL, 1),
    ("CALENDAR_REVISION", "S07", 4 * CALL, 1),
    ("POST_DRAFT", "S08", 4 * CALL, 1),
    ("IMAGE", "S08", AUTO_ATTEMPTS * (IMAGE + CALL), 1),
    ("SCREENPLAY", "S08", 6 * CALL, 1),
    ("PRINT_PIECE", "S08", 6 * CALL, 2),
    ("REEL", "S08", AUTO_ATTEMPTS * CLIP + 6 * CALL, 2),
    ("VOICE_NARRATION", "S08", 4 * CALL, 3),
    ("AVATAR_MINUTE", "S08", AUTO_ATTEMPTS * AVATAR_MIN + 6 * CALL, 3),
    ("CAMPAIGN_PLAN", "S10", 10 * CALL, 1),
    ("CAMPAIGN_CLOSING_DIGEST", "S10", 5 * CALL, 1),
    ("PAID_MEDIA_TEST_DESIGN", "S11", 8 * CALL, 1),
    ("LOCAL_SEARCH_CONTENT", "S12", 6 * CALL, 1),
    ("AI_ANSWER_CONTENT", "S12", 4 * CALL, 1),
    ("SITE_AUDIT_AND_CHANGE_PACKAGE", "S13", 10 * CALL, 1),
    ("PAGE_COPY", "S13", 6 * CALL, 1),
    ("LEAD_REPLY_DRAFT", "S14", 2 * CALL, 1),
    ("ENQUIRY_TRIAGE_BATCH", "S14", 4 * CALL, 1),
    ("CONVERSION_DIAGNOSIS", "S15", 8 * CALL, 1),
    ("CONVERSION_CHANGE_PROPOSAL", "S15", 4 * CALL, 1),
    ("LIFECYCLE_SEQUENCE", "S16", 6 * CALL, 1),
    ("EMAIL_DRAFT", "S16", 4 * CALL, 1),
    ("WHATSAPP_TEMPLATE_SET", "S16", 4 * CALL, 1),
    ("REVIEW_REPLY_DRAFT", "S17", 2 * CALL, 1),
    ("CRISIS_HOLDING_STATEMENT", "S17", 4 * CALL, 1),
    ("REVIEW_REQUEST_DRAFT", "S17", 2 * CALL, 1),
    ("REFERRAL_PLAN", "S18", 6 * CALL, 1),
    ("REFERRAL_ASK_DRAFT", "S18", 2 * CALL, 1),
    ("MEASUREMENT_REPORT", "S19", 6 * CALL, 1),
    ("EXPERIMENT", "S20", 12 * CALL, 1),
    ("DEEP_PERFORMANCE_REVIEW", "S21", 8 * CALL, 1),
    ("OFFER_STRUCTURE", "S22", 6 * CALL, 1),
    ("BOOKING_FLOW", "S23", 6 * CALL, 1),
]
PWU: dict[str, dict[str, Any]] = {
    a: {"competency": c, "ceilingPaise": cost, "weight": math.ceil(cost / PWU_PAISE), "phase": ph}
    for a, c, cost, ph in PWU_ACTIVITIES
}

# Uncounted standing duties: hard ceilings in planner-call equivalents per period (S19 daily watch also reads sources).
DUTIES: list[tuple[str, str, int]] = [
    ("DIAGNOSIS_REFRESH", "S01", 3),
    ("GOAL_AND_FIT_CHECK_UPKEEP", "S04", 1),
    ("MONTHLY_PLAN_FOR_ACTUAL_WINDOW", "S07", 8),
    ("ECONOMICS_ENVELOPE", "S04", 3),
    ("WEEKLY_CHECK_INS", "S21", 12),
    ("MONTHLY_REVIEW", "S21", 6),
    ("QUARTERLY_REVIEW_SHARE", "S21", 2),
    ("LESSONS_AND_LEARNING", "S21", 4),
    ("DAILY_WATCH_ANOMALY_HANDLING", "S19", 2),
    ("RECEIPT_RECONCILIATION", "S09", 2),
]
CAMPAIGN_MONITOR_CALLS = 4
# Separately authorised execution: a capability state, never a PWU; cost-bearing provider charges are thread-catalogue items outside the pool.
EXECUTION = {
    "S09": "publish approved items (sandbox allow-list until the Founder lifts it)",
    "S11": "boost or ad execution (owner's own wallet; dormant; a management fee is a separate revenue item under ADR-026)",
    "S14": "send an approved lead reply (executor flag)",
    "S16": "send an approved outbound message or email (executor flag, live consent)",
    "S17": "post an approved public reply (executor flag)",
    "S23": "slot hold and payment request (executor flag, merchant account decision)",
}
COMPETENCIES = [f"S{n:02d}" for n in range(1, 24)]

TIERS: dict[str, dict[str, int]] = {
    "STARTER": {"gross": 500000, "conv_calls": 50, "continuity_calls": 15, "campaigns": 1, "wa": 30},
    "RUNNER": {"gross": 1000000, "conv_calls": 90, "continuity_calls": 25, "campaigns": 2, "wa": 60},
    "WINNER": {"gross": 2000000, "conv_calls": 150, "continuity_calls": 40, "campaigns": 3, "wa": 120},
}
# Assumed priority vectors (percent) over competencies by archetype: DMA's starting belief before it observes the business.
PRIORITIES: dict[str, dict[str, int]] = {
    "AP": {"S01": 8, "S02": 4, "S05": 10, "S06": 3, "S08": 20, "S12": 8, "S14": 12, "S17": 15, "S20": 5, "S22": 5, "S23": 10},
    "MB": {"S01": 5, "S02": 12, "S08": 18, "S10": 12, "S14": 10, "S16": 18, "S17": 5, "S18": 5, "S20": 5, "S22": 5, "S23": 5},
    "RP": {"S01": 5, "S03": 5, "S08": 25, "S10": 8, "S12": 8, "S13": 8, "S15": 10, "S16": 8, "S17": 5, "S20": 8, "S22": 10},
    "FH": {"S01": 5, "S02": 5, "S08": 30, "S10": 10, "S12": 5, "S16": 10, "S17": 10, "S20": 10, "S22": 15},
    "HC": {"S01": 8, "S03": 15, "S05": 5, "S06": 5, "S08": 12, "S12": 10, "S13": 15, "S14": 15, "S15": 5, "S18": 5, "S20": 5},
    "PL": {"S01": 8, "S03": 10, "S08": 20, "S10": 10, "S13": 12, "S15": 15, "S16": 10, "S20": 10, "S22": 5},
}
# The activity DMA buys first for a competency; S08 is a post with an image (two activities per unit of work).
PRIMARY: dict[str, list[str]] = {
    "S01": ["DIAGNOSTIC_REPORT"],
    "S02": ["AUDIENCE_SEGMENTS"],
    "S03": ["COMPETITOR_COMPARISON"],
    "S05": ["PRESENCE_AUDIT"],
    "S06": ["BRAND_OPTIONS"],
    "S08": ["POST_DRAFT", "IMAGE"],
    "S10": ["CAMPAIGN_PLAN"],
    "S12": ["LOCAL_SEARCH_CONTENT"],
    "S13": ["PAGE_COPY"],
    "S14": ["ENQUIRY_TRIAGE_BATCH"],
    "S15": ["CONVERSION_DIAGNOSIS"],
    "S16": ["LIFECYCLE_SEQUENCE"],
    "S17": ["REVIEW_REPLY_DRAFT"],
    "S18": ["REFERRAL_PLAN"],
    "S20": ["EXPERIMENT"],
    "S22": ["OFFER_STRUCTURE"],
    "S23": ["BOOKING_FLOW"],
}
ARCHETYPES = {
    "AP": ("Appointment services", ["B01", "B02", "B09", "B13", "B14"]),
    "MB": ("Membership and education", ["B07", "B08", "B20"]),
    "RP": ("Retail, products and craft", ["B05", "B11", "B15", "B16", "B18"]),
    "FH": ("Food and hospitality", ["B03", "B10"]),
    "HC": ("High-consideration and B2B", ["B04", "B12", "B17", "B19"]),
    "PL": ("Platform (WAOOAW employing itself)", ["B06"]),
}
ARCH_DEMAND_PWU = {"AP": 70, "MB": 110, "RP": 160, "FH": 100, "HC": 190, "PL": 140}  # assumed typical monthly work demand


def half_up(n: int, d: int) -> int:
    return (2 * n + d) // (2 * d)


def net_paise(gross: int) -> int:
    return half_up(gross * 100, 100 + GST)


def cap_paise(gross: int) -> int:
    return net_paise(gross) * CAP_PCT // 100


def duties_ceiling(tier: str) -> dict[str, int]:
    t = TIERS[tier]
    calls = sum(c for _, _, c in DUTIES) + CAMPAIGN_MONITOR_CALLS * t["campaigns"]
    parts = {
        "standingDutyCalls": calls * CALL,
        "conversationEnvelope": t["conv_calls"] * CALL,
        "continuityReserve": t["continuity_calls"] * CALL,
        "dailyWatchReads": 30 * 12 * READ_PAISE,
        "whatsappWindows": t["wa"] * WA_WINDOW,
    }
    parts["total"] = sum(parts.values())
    return parts


def pool_sizes() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, t in TIERS.items():
        cap = cap_paise(t["gross"])
        payment = t["gross"] * PAYMENT_PCT // 100
        fixed = INFRA + payment
        duties = duties_ceiling(name)
        sizing = cap * SIZING_PCT // 100
        pool12 = max(0, (sizing - fixed - duties["total"]) // PWU_PAISE)
        pool3 = max(0, (sizing - fixed - duties["total"] - (VOICE_PLAN if name == "WINNER" else 0)) // PWU_PAISE)
        pool_cost = pool12 * PWU_PAISE
        share = pool_cost / (pool_cost + duties["total"])
        credit_incl = math.ceil(t["gross"] * share / pool12 / 100) * 100 if pool12 else 0
        net_credit = net_paise(credit_incl)
        slack = cap - (fixed + duties["total"] + pool_cost)
        coeff = 4 * net_credit // 10 - PWU_PAISE  # margin slack consumed by each unattempted-unit credit
        kmax = pool12 if coeff <= 0 else min(pool12, slack // coeff)
        out[name] = {
            "grossPaise": t["gross"],
            "netPaise": net_paise(t["gross"]),
            "capPaise": cap,
            "sizingBudgetPaise": sizing,
            "fixedPaise": fixed,
            "duties": duties,
            "poolPwuPhase1And2": pool12,
            "poolPwuPhase3": pool3,
            "concurrentCampaigns": t["campaigns"],
            "onDemandReservePwu": pool12 * ON_DEMAND_RESERVE_PCT // 100,
            "poolCostShare": round(share, 4),
            "creditPerOwedPwuInclGstPaise": credit_incl,
            "creditsAbsorbableWithinFloor": kmax,
            "rateShockFactorAtFullPool": round((cap - fixed) / (sizing - fixed), 2),
        }
    return out


def allocate(archetype: str, pool: int, phase: int = 1) -> dict[str, Any]:
    """DMA's allocation policy: reserve on-demand work, then buy the activity with the highest marginal value per PWU until nothing affordable remains."""
    reserve = pool * ON_DEMAND_RESERVE_PCT // 100
    budget = pool - reserve
    weights = PRIORITIES[archetype]
    units = dict.fromkeys(weights, 0)

    def cost(comp: str) -> int:
        return sum(PWU[a]["weight"] for a in PRIMARY[comp] if PWU[a]["phase"] <= phase)

    remaining = budget
    while True:
        options = [(weights[c] / (units[c] + 1) / cost(c), c) for c in weights if cost(c) and cost(c) <= remaining]
        if not options:
            break
        _, pick = max(options, key=lambda o: (o[0], o[1]))
        units[pick] += 1
        remaining -= cost(pick)
    used = budget - remaining
    spend = {c: n * cost(c) for c, n in units.items() if n}
    social = spend.get("S08", 0)
    worst = sum(n * sum(PWU[a]["ceilingPaise"] for a in PRIMARY[c] if PWU[a]["phase"] <= phase) for c, n in units.items())
    return {
        "onDemandReservePwu": reserve,
        "plannedPwu": used,
        "unallocatedPwu": remaining,
        "unitsByCompetency": {c: n for c, n in units.items() if n},
        "pwuByCompetency": spend,
        "socialProductionShareOfPlanned": round(social / used, 3) if used else 0.0,
        "plannedWorstCasePaise": worst,
    }


def allocations(pool: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for arch in ARCHETYPES:
        for tier, phase in (("STARTER", 1), ("RUNNER", 1), ("WINNER", 2)):
            out[f"{arch}_{tier}"] = allocate(arch, pool[tier]["poolPwuPhase1And2"], phase)
    return out


def workload_costing(pool: dict[str, Any], alloc: dict[str, Any]) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for key, a in alloc.items():
        tier = key.split("_")[1]
        p = pool[tier]
        reserve_cost = a["onDemandReservePwu"] * PWU_PAISE
        worst = p["fixedPaise"] + p["duties"]["total"] + a["plannedWorstCasePaise"] + reserve_cost
        variable = a["plannedWorstCasePaise"] + reserve_cost + p["duties"]["total"]
        expected = p["fixedPaise"] + variable * EXPECTED_USE_PCT // 100
        net = p["netPaise"]
        rows[key] = {
            "worstCasePaise": worst,
            "capPaise": p["capPaise"],
            "withinCap": worst <= p["capPaise"],
            "worstCaseMarginPct": round((net - worst) * 100 / net, 2),
            "expectedUsePct": EXPECTED_USE_PCT,
            "expectedCostPaise": expected,
            "expectedMarginPct": round((net - expected) * 100 / net, 2),
        }
    return rows


def competency_map() -> list[dict[str, Any]]:
    rows = []
    for comp in COMPETENCIES:
        duties = [d for d, c, _ in DUTIES if c == comp]
        pwu = [a for a, v in PWU.items() if v["competency"] == comp]
        rows.append(
            {
                "competency": comp,
                "standingDuties": duties,
                "pooledWork": {a: PWU[a]["weight"] for a in pwu},
                "execution": EXECUTION.get(comp, ""),
                "covered": bool(duties or pwu or comp in EXECUTION),
            }
        )
    return rows


def topup_fixed_pack_withdrawn() -> dict[str, Any]:
    """The revision-2 fixed 50-PWU pack (INR 865). Retained only as the withdrawn proposal: EA M2 and ADR-066 section 8 (D7) require a price-led pack."""
    units = 50
    base_cost = units * PWU_PAISE
    out: dict[str, Any] = {"packUnits": units, "ceilingCostPaise": base_cost}
    for label, contingency in (("noContingency", 0), ("withContingency", TOPUP_CONTINGENCY_PCT)):
        cost_ex_payment = base_cost * (100 + contingency) // 100
        price = 100
        while True:
            incl = price * 100
            net = net_paise(incl)
            cost = cost_ex_payment + incl * PAYMENT_PCT // 100
            if net - cost >= net * 60 // 100 and (net - cost) * 100 >= 60 * net:
                break
            price += 1
        out[label] = {
            "minimumPriceInr": price,
            "netPaise": net_paise(price * 100),
            "costPaise": cost_ex_payment + price * 100 * PAYMENT_PCT // 100,
            "marginPct": round(
                (net_paise(price * 100) - (cost_ex_payment + price * 100 * PAYMENT_PCT // 100)) * 100 / net_paise(price * 100), 2
            ),
        }
    rec = ((out["withContingency"]["minimumPriceInr"] + 4) // 5) * 5
    net = net_paise(rec * 100)
    cost = base_cost * (100 + TOPUP_CONTINGENCY_PCT) // 100 + rec * 100 * PAYMENT_PCT // 100
    out["recommendedPriceInr"] = rec
    out["recommended"] = {
        "netPaise": net,
        "costPaise": cost,
        "marginPct": round((net - cost) * 100 / net, 2),
        "meetsFloor": (net - cost) * 100 >= 60 * net,
    }
    out["previousProposalInr750"] = {
        "netPaise": net_paise(75000),
        "costWithPaymentFeePaise": base_cost + 75000 * PAYMENT_PCT // 100,
        "marginPct": round((net_paise(75000) - base_cost - 75000 * PAYMENT_PCT // 100) * 100 / net_paise(75000), 2),
    }
    return out


TOPUP_PRICE_PCT = (
    25  # ADR-066 section 8 (Founder decision D7): a top-up costs 25 percent of the monthly hire; contents are derived
)
D6_UPLIFT_PCT = 150  # ADR-066 section 9 (D6): allowance is the reverse-journey estimate plus 50 percent
D6_MIN_SAMPLE = 30  # settled activities per activity and package version before a measured estimate replaces the assumed ceiling


def topup_derived() -> dict[str, Any]:
    """D7: price is 25 percent of the monthly hire; contents are the largest PWU count that keeps 60 percent after the payment fee and a contingency."""
    per_unit = PWU_PAISE * (100 + TOPUP_CONTINGENCY_PCT) // 100
    tiers: dict[str, Any] = {}
    for name, t in TIERS.items():
        tiers[name] = _pack(t["gross"] * TOPUP_PRICE_PCT // 100, per_unit)
        tiers[name]["monthlyHireInr"] = t["gross"] // 100
    sweep = {fee: _pack(fee * 100 * TOPUP_PRICE_PCT // 100, per_unit) for fee in (5000, 7500, 10000, 12500, 15000, 17500, 20000)}
    return {
        "rule": "price = 25 percent of the monthly hire (GST-inclusive); contents = largest whole PWU count with margin at least 60 percent on GST-exclusive revenue after the 2 percent payment fee and a 10 percent contingency on ceiling cost; derived at purchase, recorded on the purchase, never a stored table",
        "perUnitCostWithContingencyPaise": per_unit,
        "tiers": tiers,
        "feeSweep": {str(k): v for k, v in sweep.items()},
        "withdrawn": {
            "fixedPackInr": 865,
            "units": 50,
            "reason": "price-led rule D7 prevails (EA M2); the fixed pack also had a different price from 25 percent of any package fee",
        },
    }


def _pack(price_paise: int, per_unit: int) -> dict[str, Any]:
    net = net_paise(price_paise)
    payment = price_paise * PAYMENT_PCT // 100
    units = max(0, (net * 40 // 100 - payment) // per_unit)
    cost = units * per_unit + payment
    return {
        "priceInr": price_paise // 100,
        "netPaise": net,
        "pwu": units,
        "costPaise": cost,
        "marginPct": round((net - cost) * 100 / net, 2),
        "meetsFloor": (net - cost) * 100 >= 60 * net,
        "pricePerPwuInr": round(price_paise / 100 / units, 2) if units else 0.0,
        "periodCostCapIncreasePaise": net * CAP_PCT // 100,
    }


def d6_basis(pool: dict[str, Any]) -> dict[str, Any]:
    """M3: how ADR-066 D6 (estimate plus 50 percent) and the margin-capacity bound (WBE-3) combine. Illustrative until the read-back."""
    illustration = {}
    for a, v in PWU.items():
        estimate = v["ceilingPaise"] * EXPECTED_USE_PCT // 100
        d6_ceiling = min(v["ceilingPaise"], estimate * D6_UPLIFT_PCT // 100)
        illustration[a] = {
            "assumedCeilingPaise": v["ceilingPaise"],
            "assumedWeight": v["weight"],
            "illustrativeEstimatePaise": estimate,
            "illustrativeD6CeilingPaise": d6_ceiling,
            "illustrativeWeightIfMeasured": max(1, math.ceil(d6_ceiling / PWU_PAISE)),
        }
    coverage = {tier: {a: round(pool[tier]["poolPwuPhase1And2"] / d, 2) for a, d in ARCH_DEMAND_PWU.items()} for tier in TIERS}
    return {
        "rule": "Activity level: ceiling = the lesser of the assumed hard ceiling and 1.5 times the measured reverse-journey estimate; weight = ceiling divided by INR 5.00, rounded up. Pool level: the pool is the margin-capacity bound (WBE-3). Component call-equivalent allowances: the lesser of the D6 allowance and the margin bound. A measured value can only lower a weight, which gives an existing customer more work for the same PWU and lowers cost per PWU; a reduction of any customer-facing allowance applies to new package versions only, because a cut for an existing customer is a price change (C-090).",
        "measurementBasis": {
            "source": "append-only per-reservation cost events (reservation id, thread id, units, paise) at settle, including failed and uncertain attempts of the same journey",
            "estimate": "mean actual journey cost per activity per package version",
            "minimumSample": D6_MIN_SAMPLE,
            "fallbackBelowSample": "the assumed hard ceiling stays; the pool stays provisional",
            "estimateIdRecordedOnComponent": "ASSUMED-CBA-REV3 until a measured estimate id replaces it",
        },
        "illustrativeNotAdopted": illustration,
        "poolCoverageOfAssumedDemand": coverage,
    }


def cost_accounting() -> dict[str, Any]:
    """Customer consumption (PWU, clamped at the hold) and actual delivery cost (thread cost events) are separate ledgers; the proxy is a hold, never a cost."""
    hold_pwu = PWU["IMAGE"]["weight"]
    proxy_ceiling = hold_pwu * PWU_PAISE
    cases = {
        "delivered_one_attempt": {
            "customerPwuConsumed": hold_pwu,
            "actualCostPaise": IMAGE + CALL,
            "overrunPaise": 0,
            "cause": "NONE",
        },
        "delivered_second_attempt": {
            "customerPwuConsumed": hold_pwu,
            "actualCostPaise": 2 * (IMAGE + CALL),
            "overrunPaise": 0,
            "cause": "NONE",
        },
        "failed_platform_fault": {
            "customerPwuConsumed": 0,
            "pwuRestored": hold_pwu,
            "actualCostPaise": IMAGE + CALL,
            "overrunPaise": 0,
            "cause": "FAILED_ATTEMPT_COST",
        },
        "provider_charge_above_ceiling": {
            "customerPwuConsumed": hold_pwu,
            "actualCostPaise": 2 * (IMAGE + CALL) + 760,
            "overrunPaise": 760,
            "cause": "OVERRUN_ABSORBED",
            "note": "customer consumption is clamped at the hold; the actual cost is recorded in full, the allocation is fenced and the overrun is alerted, never hidden",
        },
        "uncertain_outcome": {
            "customerPwuConsumed": hold_pwu,
            "actualCostPaise": 0,
            "exposureAtCeilingPaise": proxy_ceiling,
            "cause": "UNCERTAIN_PENDING",
        },
        "late_success_after_expiry": {
            "customerPwuConsumed": 0,
            "actualCostPaise": IMAGE + CALL,
            "overrunPaise": 0,
            "cause": "LATE_SETTLEMENT",
        },
    }
    period = {
        "openReservedCeilingPaise": proxy_ceiling,
        "settledActualPaise": IMAGE + CALL,
        "periodExposurePaise": proxy_ceiling + IMAGE + CALL,
        "rule": "period exposure = settled actual of closed reservations + reserved ceiling of open reservations; settle releases the ceiling and adds the actual; the proxy is never added to the actual of the same reservation",
    }
    return {
        "proxyPerPwuPaise": PWU_PAISE,
        "holdExample": {"activity": "IMAGE", "weight": hold_pwu, "reservedCeilingPaise": proxy_ceiling},
        "cases": cases,
        "periodExposureExample": period,
        "doubleCountRule": "the Thread Catalog price proxy prices the estimate and the hold only; the margin ledger and the period cost record sum thread cost events, so no reservation is costed twice",
    }


def continuity_costs(pool: dict[str, Any]) -> dict[str, Any]:
    """M7: continuity runs at the tier AD-022 permits for its prompt class. Sensitivity if that tier costs more than the assumed planner call."""
    out: dict[str, Any] = {}
    for name, t in TIERS.items():
        net = net_paise(t["gross"])
        cont = t["continuity_calls"] * CALL
        conv = t["conv_calls"] * CALL
        row: dict[str, Any] = {
            "continuityCeilingPaise": cont,
            "conversationEnvelopePaise": conv,
            "essentialCommunicationCostPaise": 0,
        }
        for pct in (100, 150, 200):
            extra = (cont + conv) * (pct - 100) // 100
            row[f"tierCostFactor{pct}ExtraPaise"] = extra
            row[f"tierCostFactor{pct}ExtraMarginPointsOnNet"] = round(extra * 100 / net, 2)
        p = pool[name]
        slack = p["capPaise"] - (p["fixedPaise"] + p["duties"]["total"] + p["poolPwuPhase1And2"] * PWU_PAISE)
        row["slackToFloorPaise"] = slack
        row["maxTierCostFactorPctKeepingFloor"] = 100 + slack * 100 // (cont + conv)
        out[name] = row
    return out


def expertise_register() -> list[dict[str, str]]:
    """Content-authoring requirement for each of the 41 skills; derived from the committed CSA skill-binding register."""
    import csv

    path = ROOT / "validation/evidence/wc229/registers/csa-skill-binding-register.csv"
    with path.open(encoding="utf-8", newline="") as handle:
        skills = list(csv.DictReader(handle))
    specific = {
        "PAID_MEDIA_MANAGEMENT": "platform policy, budget safety, no assumed spend",
        "WHATSAPP_BUSINESS_ENGAGEMENT": "template, 24-hour window, opt-in and STOP rules",
        "EMAIL_MARKETING": "consent, deliverability, unsubscribe",
        "CRISIS_COMMUNICATIONS": "holding statements, escalation, no admission of liability",
        "REPUTATION_AND_RESPONSE": "review reply doctrine, defamation and platform rules",
        "LEAD_MANAGEMENT": "enquiry handling, escalation classes, consent",
        "BOOKING_PAYMENT_AND_CATALOGUE": "slot and payment request rules, refunds wording",
        "WEBSITE_DEVELOPMENT": "page copy, structure, accessibility, change package",
        "CUSTOMER_PROFILING": "profiling questions and evidence discipline",
        "LISTINGS_AND_CITATIONS": "listing consistency and citation sources",
        "ACCOUNT_SETUP_AND_HEALTH": "account verification and health checks",
        "LOCAL_LEAD_SOURCES": "local source discovery and ranking",
        "VISUAL_AND_VIDEO_CONTENT": "visual craft, text-in-image, rights",
        "SCREENPLAY_AND_NARRATION": "script and narration craft, claims",
        "GENERATIVE_ENGINE_OPTIMISATION": "answer-engine content patterns",
        "REVENUE_ATTRIBUTION": "attribution limits and honest claims",
        "ADVANCED_CREATIVE_OPTIMIZATION": "experiment validity",
        "AGENCY_OPERATIONS": "multi-client isolation rules",
        "MULTI_LOCATION_OPERATIONS": "per-location facts and isolation",
    }
    shared_of = {
        "S01": "SH-STRATEGY",
        "S02": "SH-STRATEGY",
        "S03": "SH-STRATEGY",
        "S04": "SH-STRATEGY",
        "S10": "SH-STRATEGY",
        "S22": "SH-STRATEGY",
        "S06": "SH-CREATIVE",
        "S07": "SH-CREATIVE",
        "S08": "SH-CREATIVE",
        "S09": "SH-CREATIVE",
        "S05": "SH-PRESENCE",
        "S12": "SH-PRESENCE",
        "S13": "SH-PRESENCE",
        "S11": "SH-MEASURE",
        "S15": "SH-MEASURE",
        "S19": "SH-MEASURE",
        "S20": "SH-MEASURE",
        "S21": "SH-MEASURE",
        "S14": "SH-CONVERSATION",
        "S23": "SH-CONVERSATION",
        "S16": "SH-RETENTION",
        "S17": "SH-RETENTION",
        "S18": "SH-RETENTION",
    }
    external = {"S09", "S11", "S14", "S16", "S17", "S23", "S13"}
    rows: list[dict[str, str]] = []
    for s in skills:
        comps = [c for c in s["competencies"].split(";") if c.startswith("S")]
        packs = sorted({shared_of[c] for c in comps if c in shared_of})
        if any(c in external for c in comps) or s["skill_id"] in specific:
            packs.append("SH-COMPLIANCE-IN")
        sid = s["skill_id"]
        if s["expertise_entry"] == "YES":
            cls = "SKILL_ENTRY_EXISTS_REVIEW_REQUIRED"
        elif sid in specific:
            cls = "SKILL_SPECIFIC_REQUIRED"
        else:
            cls = "SHARED_ONLY_UNTIL_GOLD_CASES_FAIL"
        industry = (
            "DOMAIN_NEUTRAL_DEFAULT_REQUIRED"
            if "DEFAULT_L3_IS_BEAUTY_ARTIST_DOMAIN" in s["gaps"]
            else "ARCHETYPE_PACK_PER_BUSINESS_TYPE"
        )
        rows.append(
            {
                "skill_id": sid,
                "competencies": s["competencies"],
                "l4_layer_present": "YES" if s["l4_layer_names"] else "NO",
                "expertise_entry_today": s["expertise_entry"],
                "expertise_class": cls,
                "skill_specific_focus": specific.get(sid, ""),
                "shared_packs": ";".join(packs) or "NONE",
                "industry_requirement": industry,
                "competence_proof": "NOT_ESTABLISHED_BY_L4_PRESENCE",
            }
        )
    return rows


def credits_by_work_state(pool: dict[str, Any]) -> dict[str, Any]:
    return {
        "states": {
            "UNATTEMPTED": {
                "remedy": "owed PWU: deferral if next-period forecast headroom allows, otherwise credit; owner chooses within five days, default credit",
                "customerCharge": "none",
            },
            "FAILED_PLATFORM_OR_PROVIDER": {
                "remedy": "PWU restored to the pool and re-attempt allowed inside the hard ceiling; no customer credit needed",
                "customerCharge": "none; attempt cost absorbed and recorded as FAILED_ATTEMPT_COST",
            },
            "PARTIAL": {
                "remedy": "completed part delivered; PWU restored in proportion to the unattempted share (rounded in the owner's favour)",
                "customerCharge": "none",
            },
            "REJECTED_FOR_DEFECT": {
                "remedy": "PWU restored and corrected; defects are wrong facts, unsupported claims, wrong text, wrong format",
                "customerCharge": "none",
            },
            "REJECTED_FOR_PREFERENCE": {
                "remedy": "one revision included inside the ceiling; a further revision consumes the PWU again",
                "customerCharge": "PWU consumption",
            },
            "DELIVERED": {"remedy": "none", "customerCharge": "PWU consumed"},
        },
        "creditPerOwedPwuInclGstPaise": {t: pool[t]["creditPerOwedPwuInclGstPaise"] for t in pool},
        "principle": "The customer remedy is fixed by the work state and never depends on whether WAOOAW can preserve its margin; any margin effect is recorded in the margin ledger, never hidden.",
    }


def stress(pool: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for name, t in TIERS.items():
        p = pool[name]

        cap = p["capPaise"]
        fixed = p["fixedPaise"]
        variable_full = (
            p["sizingBudgetPaise"] - fixed
        )  # duties plus pool at hard ceilings (continuity and conversation envelopes fully used)
        pool_cost = p["poolPwuPhase1And2"] * PWU_PAISE

        def margin(revenue: int, cost: int) -> float:
            return round((revenue - cost) * 100 / revenue, 2)

        def scenario(
            rate_pct: int = 100,
            gst: int = GST,
            carried_pct: int = 0,
            credit_pct: int = 0,
            extra_payment_pct: int = 0,
            enforce: bool = True,
            overrun_pct: int = 0,
            *,
            t: dict[str, int] = t,
            cap: int = cap,
            fixed: int = fixed,
            variable_full: int = variable_full,
            pool_cost: int = pool_cost,
        ) -> dict[str, Any]:
            net = half_up(t["gross"] * 100, 100 + gst)
            revenue = net - net * credit_pct // 100
            variable = variable_full * rate_pct // 100 + pool_cost * carried_pct // 100 * rate_pct // 100
            # Settled provider charges above the reserved ceiling cannot be refused after the fact: the platform absorbs them (50 percent above ceiling on this share of the pool).
            overrun = pool_cost * overrun_pct // 100 * 50 // 100
            cap_variable = cap - fixed
            unenforced = fixed + t["gross"] * extra_payment_pct // 100 + variable
            capped_variable = min(variable, cap_variable) if enforce else variable
            cost = fixed + t["gross"] * extra_payment_pct // 100 + capped_variable + overrun
            m = margin(revenue, cost) if revenue else -100.0
            return {
                "costPaise": cost,
                "unenforcedCostPaise": unenforced,
                "revenuePaise": revenue,
                "realisedMarginPct": m,
                "status": "COMPLIANT" if m >= 60 else "SHORTFALL_RECORDED",
            }

        rows.append(
            {
                "tier": name,
                "base": scenario(),
                "rates125": scenario(rate_pct=125),
                "rates125AndGst28": scenario(rate_pct=125, gst=28),
                "rates125AndCarried10": scenario(rate_pct=125, carried_pct=10),
                "credit50AfterFullCost": scenario(credit_pct=50),
                "paymentExtra1pct": scenario(extra_payment_pct=1),
                "combinedAdverse": scenario(rate_pct=125, gst=28, carried_pct=10, credit_pct=50, extra_payment_pct=1),
                "combinedAdverseRates150WithEnforcement": scenario(
                    rate_pct=150, gst=28, carried_pct=10, credit_pct=50, extra_payment_pct=1
                ),
                "combinedAdverseNoEnforcement": scenario(
                    rate_pct=150, gst=28, carried_pct=10, credit_pct=50, extra_payment_pct=1, enforce=False
                ),
                "fullCredit": scenario(credit_pct=100),
                "overrun10pctAbsorbed": scenario(overrun_pct=10),
                "overrun30pctAbsorbed": scenario(overrun_pct=30),
                "combinedAdversePlusOverrun10": scenario(
                    rate_pct=125, gst=28, carried_pct=10, credit_pct=50, extra_payment_pct=1, overrun_pct=10
                ),
            }
        )
    return rows


def survival_sizing(pool: dict[str, Any]) -> dict[str, Any]:
    """Largest pool that still keeps 60 percent under rates x1.25, GST 28 percent and 10 percent carried owed units together (no credit)."""
    out: dict[str, Any] = {}
    for name, t in TIERS.items():
        p = pool[name]
        net28 = half_up(t["gross"] * 100, 128)
        limit = net28 * 40 // 100
        best = 0
        for n in range(p["poolPwuPhase1And2"] + 1):
            variable = (p["duties"]["total"] + n * PWU_PAISE) * 125 // 100 + n * PWU_PAISE * 10 // 100 * 125 // 100
            if p["fixedPaise"] + variable <= limit:
                best = n
        out[name] = {
            "proposedPoolPwu": p["poolPwuPhase1And2"],
            "survivingPoolPwu": best,
            "reductionPct": round((p["poolPwuPhase1And2"] - best) * 100 / p["poolPwuPhase1And2"], 1),
        }
    return out


def fit_band(facts: dict[str, Any]) -> dict[str, Any]:
    """Multi-factor fit assessment DMA computes at induction from the owner's facts. It advises; it never refuses a hire (C-048)."""
    flags: list[str] = []
    fee_inr = facts["feeInr"]
    be = math.ceil(fee_inr / facts["contributionInr"])
    if facts["capacityHeadroomPct"] <= 0:
        flags.append("CAPACITY_FIRST")
    if be > 30:
        flags.append("VOLUME_NEEDED")
    if facts["baselineOutcomes"] and be / facts["baselineOutcomes"] > 0.5:
        flags.append("UPLIFT_REQUIRED_HIGH")
    if facts["salesCycleDays"] > 60:
        flags.append("LONG_CYCLE_REPORTING")
    if facts["seasonality"] == "OFF_PEAK":
        flags.append("OFF_PEAK_WINDOW")
    if facts["feeSharePctOfMonthlyMarketingBudget"] > 30:
        flags.append("AFFORDABILITY_RISK")
    if facts["channelsConnected"] == 0:
        flags.append("CONNECT_CHANNELS")
    if not facts["addressableDemandKnown"]:
        flags.append("DEMAND_UNKNOWN")
    band = (
        "STRONG"
        if not flags
        else ("WEAK" if len(flags) >= 3 or ("AFFORDABILITY_RISK" in flags and "VOLUME_NEEDED" in flags) else "CONDITIONAL")
    )
    return {"breakEvenOutcomes": be, "flags": flags, "band": band}


def fit_examples() -> dict[str, Any]:
    base = {
        "seasonality": "NORMAL",
        "feeSharePctOfMonthlyMarketingBudget": 10,
        "channelsConnected": 2,
        "addressableDemandKnown": True,
    }
    return {
        "restaurantSpareCapacityAt5000": fit_band(
            {
                **base,
                "feeInr": 5000,
                "contributionInr": 140,
                "capacityHeadroomPct": 40,
                "baselineOutcomes": 144,
                "salesCycleDays": 1,
            }
        ),
        "photographerNoAvailableDatesAt5000": fit_band(
            {
                **base,
                "feeInr": 5000,
                "contributionInr": 5000,
                "capacityHeadroomPct": 0,
                "baselineOutcomes": 2,
                "salesCycleDays": 14,
            }
        ),
        "sweetsAt5000": fit_band(
            {
                **base,
                "feeInr": 5000,
                "contributionInr": 100,
                "capacityHeadroomPct": 20,
                "baselineOutcomes": 100,
                "salesCycleDays": 1,
            }
        ),
    }


def launch_table(research: Path, pool: dict[str, Any]) -> list[dict[str, Any]]:
    data = json.loads((research / "DMA-final-simulation-results.json").read_text(encoding="utf-8"))
    arch_of = {b: a for a, (_, ids) in ARCHETYPES.items() for b in ids}
    rows = []
    for x in data:
        contribution = x["contribution_assumption"]
        be = {fee: math.ceil(fee / contribution) for fee in (5000, 10000, 20000)}
        demand = ARCH_DEMAND_PWU[arch_of[x["id"]]]
        if demand <= pool["STARTER"]["poolPwuPhase1And2"]:
            package = "STARTER"
        elif be[10000] <= 30:
            package = "RUNNER"
        else:
            package = "STARTER"
        fee = {"STARTER": 5000, "RUNNER": 10000}[package]
        cls = "GREEN" if be[fee] <= 10 else ("AMBER" if be[fee] <= 30 else "RED")
        rows.append(
            {
                "id": x["id"],
                "business": x["business"],
                "archetype": arch_of[x["id"]],
                "contributionPerOutcomeInr": contribution,
                "breakEven5000": be[5000],
                "breakEven10000": be[10000],
                "breakEven20000": be[20000],
                "assumedMonthlyWorkDemandPwu": demand,
                "launchPackage": package,
                "breakEvenAtLaunchPackage": be[fee],
                "economicsClass": cls,
                "note": "narrow scope and state the volume needed plainly" if cls == "RED" else "",
            }
        )
    return rows


def wbe_requirements() -> list[dict[str, str]]:
    return [
        {
            "id": "WBE-1",
            "requirement": "A package component of kind POOLED carries a unit count of PWU, an activity catalogue with weights, and a hard ceiling per activity; weights are derived from ceilings so that cost per PWU never exceeds INR 5.00.",
            "acceptance": "Package validation rejects a weight below ceiling divided by INR 5.00 and a pool whose full use at ceilings exceeds the sizing budget.",
        },
        {
            "id": "WBE-2",
            "requirement": "Consumption is by reservation and settlement per activity through the existing hold and settle path, decrementing the pool in PWU; the pool never goes negative; an uncertain charge stays committed.",
            "acceptance": "Concurrent reservations cannot overdraw the pool or the cap; replay is idempotent.",
        },
        {
            "id": "WBE-3",
            "requirement": "The 60 percent floor test at configuration time uses the worst case: pool units times INR 5.00 plus standing-duty ceilings plus fixed items, within 80 percent of floor(40 percent of GST-exclusive net).",
            "acceptance": "A package that fails the worst-case test cannot be authorised (C-089).",
        },
        {
            "id": "WBE-4",
            "requirement": "Top-up of PWU is a priced pack that passes the same floor with payment fee and contingency; unused units expire at period end; restored units return to the pool.",
            "acceptance": "Top-up below the computed minimum is rejected.",
        },
        {
            "id": "WBE-5",
            "requirement": "A per-hire per-period ledger records PWU consumed by activity and competency, cost events counted once, and the margin ledger statuses COMPLIANT or SHORTFALL_RECORDED with cause codes.",
            "acceptance": "A shortfall is never reported as compliance; every cost event appears once.",
        },
        {
            "id": "WBE-6",
            "requirement": "Standing-duty and continuity allowances are separate, ring-fenced allowances that production cannot borrow, enforced at turn level.",
            "acceptance": "Production cannot consume the continuity reserve; exhausting production does not stop essential communication.",
        },
        {
            "id": "WBE-7",
            "requirement": "If the existing package model cannot express POOLED components, the compatible extension is in implementation scope; a fixed-quantity fallback is not an accepted resolution.",
            "acceptance": "EA and CSA record the extension design or escalate to the Founder; no silent fallback.",
        },
    ]


def readback_sensitivity(pool: dict[str, Any]) -> dict[str, Any]:
    """Read-back reconciliation: the repository sources differ from some model parameters. Each scenario shows the worst-case margin and cap slack at the unchanged provisional pool."""
    out: dict[str, Any] = {}
    infra_marked_up = 18000  # thread-catalog.md infra_share marked-up (INR 180 at a 10-customer baseline)
    reads_catalog = 100  # trial-spend-rates.v1.json public-page observation read, assumed pending measurement
    for name, t in TIERS.items():
        p = pool[name]
        net = p["netPaise"]
        cap = p["capPaise"]
        pool_cost = p["poolPwuPhase1And2"] * PWU_PAISE
        base = p["fixedPaise"] + p["duties"]["total"] + pool_cost
        reads_model = p["duties"]["dailyWatchReads"]
        reads_alt = 30 * 12 * reads_catalog
        scen = {
            "modelAssumption": base,
            "infraShareMarkedUp18000": base + (infra_marked_up - INFRA),
            "infraMarkedUpAndWatchReads100": base + (infra_marked_up - INFRA) + (reads_alt - reads_model),
            "infraMarkedUpWatchReads100AndPaymentFee3pct": base
            + (infra_marked_up - INFRA)
            + (reads_alt - reads_model)
            + t["gross"] * 1 // 100,
        }
        out[name] = {
            k: {
                "worstCaseCostPaise": v,
                "worstCaseMarginPct": round((net - v) * 100 / net, 2),
                "slackToCapPaise": cap - v,
                "withinCap": v <= cap,
            }
            for k, v in scen.items()
        }
    return out


def assumptions_rows() -> list[list[str]]:
    """Commercial assumptions register: every parameter, its value, class and source. Classes: MEASURED, CONFIGURED_RATE, AUTHORISED_CEILING, ESTIMATED, UNRESOLVED."""
    return [
        [
            "minimum_margin_pct",
            "60",
            "FOUNDER_DECISION_UNRECORDED",
            "Founder decision 2026-12-26; code seed 55 percent SEED_UNCONFIRMED (infrastructure/postgres/init/99zzzzzzzz-wc136-11-demo-pricing-baseline.sql:78); FA-025 records 55",
            "Recording pending (WD-07)",
        ],
        [
            "margin_basis",
            "GST-exclusive revenue",
            "CONFIGURED_RATE",
            "src/billing-engine/markup/package_engine.py:127-148,272-288",
            "Matches the Founder decision",
        ],
        [
            "gst_rate_pct",
            str(GST),
            "CONFIGURED_RATE",
            "src/billing-engine/invoicing/identity.py:20-21",
            "Tax adviser confirms (WD-17)",
        ],
        ["sac", "9984", "CONFIGURED_RATE", "src/billing-engine/invoicing/identity.py:20-21", "Tax adviser confirms (WD-17)"],
        [
            "call_cost_paise",
            str(CALL),
            "ESTIMATED",
            "src/digital-marketing-agent/contracts/trial-spend-rates.v1.json:5-18 (ASSUMED_PENDING_MEASUREMENT); catalogue-derived values are lower (llm_frontier_gemini 21 paise per 1K tokens, 6K tokens per call gives 126)",
            "Conservative; replaced by measurement",
        ],
        [
            "image_generation_paise",
            str(IMAGE),
            "CONFIGURED_RATE",
            "architecture/reference/billing/thread-catalog.md image_gen_per_image marked-up 230",
            "Thread Catalog activation needs Founder Action (WD-24)",
        ],
        [
            "clip_paise",
            str(CLIP),
            "CONFIGURED_RATE",
            "thread-catalog.md video_kling_clip marked-up 1725",
            "Vendor not chosen (WD-26)",
        ],
        [
            "avatar_minute_paise",
            str(AVATAR_MIN),
            "CONFIGURED_RATE",
            "thread-catalog.md video_heygen_minute marked-up 1438",
            "Vendor not chosen (WD-26)",
        ],
        ["whatsapp_window_paise", str(WA_WINDOW), "CONFIGURED_RATE", "thread-catalog.md whatsapp_window marked-up 70", ""],
        [
            "infra_share_paise",
            str(INFRA),
            "ESTIMATED",
            "Model uses the raw INR 150; thread-catalog.md infra_share marked-up is 18000 (10-customer baseline)",
            "Sensitivity in the model (readBack); cost floor under C-089 uses marked-up cost",
        ],
        [
            "voice_plan_share_paise",
            str(VOICE_PLAN),
            "ESTIMATED",
            "thread-catalog.md voice_elevenlabs_monthly marked-up 55000; FA-025 amortisation base 10 Winner customers gives 5500",
            "Model is conservative (half the plan)",
        ],
        [
            "observation_read_paise",
            str(READ_PAISE),
            "ESTIMATED",
            "Model 20; trial-spend-rates.v1.json public-page read 100 (ASSUMED_PENDING_MEASUREMENT)",
            "Sensitivity in the model; material for Starter",
        ],
        [
            "payment_fee_pct",
            str(PAYMENT_PCT),
            "UNRESOLVED",
            "No configured payment-processing rate found in the sources searched",
            "Read-back from the payment provider agreement is needed",
        ],
        [
            "refund_processing_cost",
            "unknown",
            "UNRESOLVED",
            "No refund-cost rate found",
            "Borne by the platform until counsel rules (WD-02)",
        ],
        [
            "pwu_hold_price_paise",
            str(PWU_PAISE),
            "PROVISIONAL_ASSUMPTION",
            "CBA weight rule; typed hold-only estimate parameter (WD-23)",
            "Validate against measured cost",
        ],
        ["sizing_pct_of_cap", str(SIZING_PCT), "FOUNDER_APPROVED_METHOD_PROVISIONAL_VALUE", "WD-10", "Final quantities deferred"],
        ["cost_cap_pct_of_net", str(CAP_PCT), "DERIVED", "100 minus the 60 percent floor", ""],
        ["on_demand_reserve_pct", str(ON_DEMAND_RESERVE_PCT), "FOUNDER_APPROVED_DEFAULT", "WD-20", "Configurable"],
        ["expected_use_pct", str(EXPECTED_USE_PCT), "ESTIMATED", "CBA model assumption", "Replaced by measurement"],
        ["topup_contingency_pct", str(TOPUP_CONTINGENCY_PCT), "ESTIMATED", "CBA model assumption", "Replaced by measurement"],
        [
            "topup_price_pct_of_monthly_hire",
            str(TOPUP_PRICE_PCT),
            "FOUNDER_DECISION",
            "ADR-066 section 8 (D7); WD-11",
            "Configurable limit of two per period",
        ],
        ["d6_uplift_pct", str(D6_UPLIFT_PCT), "FOUNDER_DECISION", "ADR-066 section 9 (D6)", ""],
        [
            "payment_grace_days",
            "7",
            "CONFIGURED_RATE",
            "infrastructure/postgres/init/99zzzzzzzz-wc136-11-demo-pricing-baseline.sql:78",
            "Billing policy",
        ],
        [
            "pause_window_days",
            "30",
            "CONFIGURED_RATE",
            "src/billing-engine/payment/lifecycle_policy.py:7-12",
            "Refund policy says 3 months: counsel",
        ],
        [
            "dma_package_prices",
            "none live",
            "UNRESOLVED",
            "Only the illustrative INR 2,000 Starter (ILLUSTRATIVE_NOT_FOR_SALE) is seeded; FA-025 lists INR 999, 1,999, 3,499 (not evidence of a live sale)",
            "Package approval deferred (WD-15)",
        ],
        [
            "measured_costs",
            "none",
            "UNRESOLVED",
            "No measured actual cost found for inference, media, vision, storage, communications, payment or refunds",
            "Measurement is a later gate; no cost incurred to obtain it",
        ],
        [
            "minimum_model_tier_costs",
            "not configured",
            "UNRESOLVED",
            "ADR-024 routing exists; no per-tier cost schedule found",
            "Continuity floor test needs it (WD-18)",
        ],
    ]


def assumptions_csv() -> str:
    import csv
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["parameter", "value", "class", "source", "status_or_consequence"])
    writer.writerows(assumptions_rows())
    return buffer.getvalue()


ASSUMPTIONS_CSV = ROOT / "validation/evidence/wc229/registers/commercial-assumptions-register.csv"


def skill_disposition_csv() -> str:
    """Governed disposition of every historical skill. Dispositions are reuse-and-qualify by default; consolidation, split or retirement need evidence through the governed mechanism (WD-30)."""
    import csv
    import io

    with (ROOT / "validation/evidence/wc229/registers/csa-skill-binding-register.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        binding = {r["skill_id"]: r for r in csv.DictReader(handle)}
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "skill_id",
            "competencies",
            "governed_disposition",
            "expertise_class",
            "shared_packs",
            "industry_requirement",
            "catalogue_codes",
            "legacy_aliases",
            "governing_decisions",
            "qualification_gate",
            "evolution_note",
        ]
    )
    for e in expertise_register():
        b = binding[e["skill_id"]]
        if "SCOPE_ISOLATION" in e["competencies"]:
            disp = "RETAIN_OUTSIDE_23_COMPETENCY_LENS"
        elif e["industry_requirement"] == "DOMAIN_NEUTRAL_DEFAULT_REQUIRED":
            disp = "RETAIN_WITH_DOMAIN_NEUTRAL_DEFAULT"
        elif e["expertise_class"] == "SKILL_ENTRY_EXISTS_REVIEW_REQUIRED":
            disp = "RETAIN_REVIEW_EXISTING_EXPERTISE"
        elif e["expertise_class"] == "SKILL_SPECIFIC_REQUIRED":
            disp = "RETAIN_AND_EXTEND_EXPERTISE_ENTRY"
        else:
            disp = "RETAIN_SHARED_EXPERTISE_QUALIFY"
        writer.writerow(
            [
                e["skill_id"],
                e["competencies"],
                disp,
                e["expertise_class"],
                e["shared_packs"],
                e["industry_requirement"],
                b["catalogue_codes"],
                b["legacy_aliases"],
                "WD-28;WD-30",
                "Deterministic gates then WC-229 qualification (P6.3, P6.10); an L4 binding is not proof of competence",
                "Consolidate, split, replace or retire only on qualification evidence through the admission mechanism; entitlement mapping and aliases preserved",
            ]
        )
    return buffer.getvalue()


SKILL_DISPOSITION_CSV = ROOT / "validation/evidence/wc229/registers/skill-disposition-register.csv"


def build(research: Path) -> dict[str, Any]:
    pool = pool_sizes()
    alloc = allocations(pool)
    return {
        "schema": "waooaw.wc229-cba-commercial-model/v3",
        "basis": "ASSUMED upper-bound unit costs; not prices; no package applied; provisional until the authorised read-back and Founder approval",
        "pwuPaise": PWU_PAISE,
        "activities": PWU,
        "standingDuties": {d: {"competency": c, "ceilingCalls": n} for d, c, n in DUTIES},
        "campaignMonitoringCallsEach": CAMPAIGN_MONITOR_CALLS,
        "competencyMap": competency_map(),
        "pool": pool,
        "allocations": alloc,
        "workloadCosting": workload_costing(pool, alloc),
        "topUp": topup_derived(),
        "topUpWithdrawnFixedPack": topup_fixed_pack_withdrawn(),
        "d6Basis": d6_basis(pool),
        "costAccounting": cost_accounting(),
        "continuityCosts": continuity_costs(pool),
        "readBack": readback_sensitivity(pool),
        "automaticAttempts": AUTO_ATTEMPTS,
        "remedies": credits_by_work_state(pool),
        "stress": stress(pool),
        "survivalSizing": survival_sizing(pool),
        "fitExamples": fit_examples(),
        "launch": launch_table(research, pool),
        "wbeRequirements": wbe_requirements(),
        "archetypes": {k: {"name": v[0], "businesses": v[1]} for k, v in ARCHETYPES.items()},
    }


def check_doc(model: dict[str, Any]) -> list[str]:
    text = DOC.read_text(encoding="utf-8")
    problems = []
    pool = model["pool"]
    for tier in ("STARTER", "RUNNER", "WINNER"):
        for key in ("poolPwuPhase1And2",):
            if f"**{pool[tier][key]} PWU**" not in text and f"| {pool[tier][key]} " not in text:
                problems.append(f"{tier} pool {pool[tier][key]} missing from the response")
    top = model["topUp"]
    for name, tier in top["tiers"].items():
        for needle in (f"INR {tier['priceInr']:,}", f"{tier['pwu']} PWU"):
            if needle not in text:
                problems.append(f"top-up figure {needle} ({name}) missing")
    for row in model["launch"]:
        if f"| {row['id']} " not in text or row["launchPackage"].title() not in text:
            problems.append(f"launch row {row['id']} missing")
    for row in model["launch"]:
        line = next((ln for ln in text.splitlines() if ln.startswith(f"| {row['id']} ")), "")
        if row["launchPackage"] not in line.upper():
            problems.append(f"launch package for {row['id']} disagrees with the model")
    return problems


def expertise_csv() -> str:
    import csv
    import io

    rows = expertise_register()
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


EXPERTISE_CSV = ROOT / "validation/evidence/wc229/registers/cba-expertise-authoring-register.csv"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--research",
        type=Path,
        default=None,
        help="optional extracted bundle; default is the committed, checksum-verified archive",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--check-doc", action="store_true")
    args = parser.parse_args(argv)
    model = build(verified_research_dir(args.research))
    text = json.dumps(model, indent=2, sort_keys=True) + "\n"
    if args.write:
        RESULT.write_text(text, encoding="utf-8")
        EXPERTISE_CSV.write_text(expertise_csv(), encoding="utf-8")
        ASSUMPTIONS_CSV.write_text(assumptions_csv(), encoding="utf-8")
        SKILL_DISPOSITION_CSV.write_text(skill_disposition_csv(), encoding="utf-8")
        print("wrote model, expertise register and assumptions register")
        return 0
    if args.check_doc:
        problems = check_doc(model)
        print("\n".join(problems) if problems else "response agrees with the model")
        return 1 if problems else 0
    if not RESULT.exists() or RESULT.read_text(encoding="utf-8") != text:
        print("STALE")
        return 1
    if not EXPERTISE_CSV.exists() or EXPERTISE_CSV.read_text(encoding="utf-8") != expertise_csv():
        print("STALE expertise register")
        return 1
    if not ASSUMPTIONS_CSV.exists() or ASSUMPTIONS_CSV.read_text(encoding="utf-8") != assumptions_csv():
        print("STALE assumptions register")
        return 1
    if not SKILL_DISPOSITION_CSV.exists() or SKILL_DISPOSITION_CSV.read_text(encoding="utf-8") != skill_disposition_csv():
        print("STALE skill disposition register")
        return 1
    print("model current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
