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

ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "validation/evidence/wc229/registers/cba-commercial-model.json"
DOC = ROOT / "validation/evidence/wc229/wc229-cba-institutional-response.md"

GST = 18
CALL = 540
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
    ("IMAGE", "S08", 3 * (IMAGE + CALL), 1),
    ("SCREENPLAY", "S08", 6 * CALL, 1),
    ("PRINT_PIECE", "S08", 6 * CALL, 2),
    ("REEL", "S08", 2 * CLIP + 6 * CALL, 2),
    ("VOICE_NARRATION", "S08", 4 * CALL, 3),
    ("AVATAR_MINUTE", "S08", 2 * AVATAR_MIN + 6 * CALL, 3),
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


def topup() -> dict[str, Any]:
    """Smallest whole-rupee price for a 50-PWU pack that keeps 60 percent margin after the payment fee and a contingency for non-model costs."""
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
            cap_variable = cap - fixed
            unenforced = fixed + t["gross"] * extra_payment_pct // 100 + variable
            capped_variable = min(variable, cap_variable) if enforce else variable
            cost = fixed + t["gross"] * extra_payment_pct // 100 + capped_variable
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


def build(research: Path) -> dict[str, Any]:
    pool = pool_sizes()
    alloc = allocations(pool)
    return {
        "schema": "waooaw.wc229-cba-commercial-model/v2",
        "basis": "ASSUMED upper-bound unit costs; not prices; no package applied; provisional until the authorised read-back and Founder approval",
        "pwuPaise": PWU_PAISE,
        "activities": PWU,
        "standingDuties": {d: {"competency": c, "ceilingCalls": n} for d, c, n in DUTIES},
        "campaignMonitoringCallsEach": CAMPAIGN_MONITOR_CALLS,
        "competencyMap": competency_map(),
        "pool": pool,
        "allocations": alloc,
        "workloadCosting": workload_costing(pool, alloc),
        "topUp": topup(),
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
    for needle in (f"INR {top['recommendedPriceInr']}", f"INR {top['noContingency']['minimumPriceInr']}"):
        if needle not in text:
            problems.append(f"top-up figure {needle} missing")
    for row in model["launch"]:
        if f"| {row['id']} " not in text or row["launchPackage"].title() not in text:
            problems.append(f"launch row {row['id']} missing")
    for row in model["launch"]:
        line = next((ln for ln in text.splitlines() if ln.startswith(f"| {row['id']} ")), "")
        if row["launchPackage"] not in line.upper():
            problems.append(f"launch package for {row['id']} disagrees with the model")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--check-doc", action="store_true")
    args = parser.parse_args(argv)
    model = build(args.research)
    text = json.dumps(model, indent=2, sort_keys=True) + "\n"
    if args.write:
        RESULT.write_text(text, encoding="utf-8")
        print("wrote model")
        return 0
    if args.check_doc:
        problems = check_doc(model)
        print("\n".join(problems) if problems else "response agrees with the model")
        return 1 if problems else 0
    if not RESULT.exists() or RESULT.read_text(encoding="utf-8") != text:
        print("STALE")
        return 1
    print("model current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
