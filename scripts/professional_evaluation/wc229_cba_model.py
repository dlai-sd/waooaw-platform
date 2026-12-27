# Implements: validation/evidence/wc229/wc229-cba-institutional-response.md (Chief Business Architect decisions CBA-1 to CBA-6)
# Constitutional basis: C-059 (Implementation Traceability), C-089 (Minimum Margin Floor), C-090 (Price Stability), C-091 (Thread Catalog Sovereignty)
"""Deterministic commercial model behind the Chief Business Architect response. No model, network, spend or repository write except --write.

It sizes the creative-unit pool of each package so that full use at per-unit HARD ceilings stays inside 80 percent of the cap
floor(40 percent x GST-exclusive net), checks the top-up price against the 60 percent floor, runs stress and credit-note scenarios, and
classifies the 20 research businesses by break-even outcomes. Every unit cost is an assumption (trial-spend-rates.v1.json upper bounds and the
historical thread catalogue) and is replaced by measurement after the authorised read-back; nothing here is a price or an applied package.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_cba_model --research /tmp/pit69 [--write|--check]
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
SIZING_FRACTION_PCT = 80
CU_PAISE = 500
CAP_PCT = 40

# Per-unit hard ceilings: the maximum attempts the platform allows, so exposure per unit is bounded, not averaged.
CEILINGS = {
    "post_draft": 4 * CALL,
    "image": 3 * (IMAGE + CALL),
    "screenplay": 6 * CALL,
    "experiment": 12 * CALL,
    "reply_draft": 2 * CALL,
    "paid_media_design": 8 * CALL,
    "reel": 2 * CLIP + 6 * CALL,
    "avatar_minute": 2 * AVATAR_MIN + 6 * CALL,
}
WEIGHTS = {k: math.ceil(v / CU_PAISE) for k, v in CEILINGS.items()}

TIERS: dict[str, dict[str, int]] = {
    "STARTER": {"gross": 500000, "conv_calls": 60, "duty_calls": 50, "wa": 30},
    "RUNNER": {"gross": 1000000, "conv_calls": 100, "duty_calls": 65, "wa": 60},
    "WINNER": {"gross": 2000000, "conv_calls": 160, "duty_calls": 80, "wa": 120},
}
# Example mixes a customer could choose (units of each activity per period); phase tags say when the activity may be sold.
MIXES: dict[str, dict[str, dict[str, int]]] = {
    "STARTER": {"phase1": {"post_draft": 6, "image": 6, "experiment": 1, "reply_draft": 2}},
    "RUNNER": {
        "phase1": {"post_draft": 20, "image": 20, "experiment": 2, "reply_draft": 4, "screenplay": 2},
        "phase2": {"post_draft": 16, "image": 16, "reel": 4, "experiment": 2, "screenplay": 4},
    },
    "WINNER": {
        "phase2": {"post_draft": 30, "image": 30, "reel": 8, "experiment": 4, "paid_media_design": 2, "screenplay": 8},
        "phase3": {
            "post_draft": 30,
            "image": 30,
            "reel": 8,
            "experiment": 4,
            "paid_media_design": 2,
            "screenplay": 8,
            "avatar_minute": 2,
        },
    },
}
ARCHETYPES = {
    "AP": ("Appointment services", ["B01", "B02", "B09", "B13", "B14"]),
    "MB": ("Membership and education", ["B07", "B08", "B20"]),
    "RP": ("Retail, products and craft", ["B05", "B11", "B15", "B16", "B18"]),
    "FH": ("Food and hospitality", ["B03", "B10"]),
    "HC": ("High-consideration and B2B", ["B04", "B12", "B17", "B19"]),
    "PL": ("Platform (WAOOAW employing itself)", ["B06"]),
}


def half_up(numerator: int, denominator: int) -> int:
    return (2 * numerator + denominator) // (2 * denominator)


def net_paise(gross: int) -> int:
    return half_up(gross * 100, 100 + GST)


def cap_paise(gross: int) -> int:
    return net_paise(gross) * CAP_PCT // 100


def pool_sizes() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name, t in TIERS.items():
        cap = cap_paise(t["gross"])
        payment = t["gross"] * PAYMENT_PCT // 100
        duties = t["conv_calls"] * CALL + t["duty_calls"] * CALL + 30 * 12 * READ_PAISE + t["wa"] * WA_WINDOW
        sizing = cap * SIZING_FRACTION_PCT // 100
        fixed = INFRA + payment
        pool_p12 = max(0, (sizing - fixed - duties) // CU_PAISE)
        pool_p3 = max(0, (sizing - fixed - duties - (VOICE_PLAN if name == "WINNER" else 0)) // CU_PAISE)
        mixes = {}
        for phase, mix in MIXES.get(name, {}).items():
            units = sum(WEIGHTS[a] * n for a, n in mix.items())
            ceiling_cost = sum(CEILINGS[a] * n for a, n in mix.items())
            pool = pool_p3 if phase == "phase3" else pool_p12
            total_worst = fixed + duties + ceiling_cost + (VOICE_PLAN if phase == "phase3" and name == "WINNER" else 0)
            mixes[phase] = {
                "mix": mix,
                "creativeUnits": units,
                "poolUnits": pool,
                "worstCasePaise": total_worst,
                "capPaise": cap,
                "withinPool": units <= pool,
                "worstCaseWithinCap": total_worst <= cap,
                "worstCaseMarginPct": round((net_paise(t["gross"]) - total_worst) * 100 / net_paise(t["gross"]), 2),
            }
        # Rate-shock factor: how far every variable unit cost can rise before the hard-ceiling mix breaches the cap.
        full_variable = sizing - fixed
        shock = round((cap - fixed) / full_variable, 2) if full_variable > 0 else 0.0
        out[name] = {
            "grossPaise": t["gross"],
            "netPaise": net_paise(t["gross"]),
            "capPaise": cap,
            "sizingBudgetPaise": sizing,
            "fixedPaise": fixed,
            "standingDutiesCeilingPaise": duties,
            "poolUnitsPhase1And2": pool_p12,
            "poolUnitsPhase3": pool_p3,
            "mixes": mixes,
            "rateShockFactorAtFullPool": shock,
        }
    return out


def topup() -> dict[str, Any]:
    pack_units = 50
    price_incl = 75000
    net = net_paise(price_incl)
    cost = pack_units * CU_PAISE
    margin = round((net - cost) * 100 / net, 2)
    return {
        "packUnits": pack_units,
        "priceInclGstPaise": price_incl,
        "netPaise": net,
        "ceilingCostPaise": cost,
        "marginPct": margin,
        "meetsFloor": margin >= 60,
    }


def scenarios(pool: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for name, t in TIERS.items():
        p = pool[name]
        net = p["netPaise"]
        fixed = p["fixedPaise"]
        # S1 credit note after cost: a pause at day 15 credits half the GST-inclusive fee; cost to date is fixed plus 35 percent of the full ceiling-sized variable cost for half a period.
        variable_full = p["sizingBudgetPaise"] - fixed
        cost_to_date = fixed + variable_full * 35 // 100 // 2
        revenue_after = net // 2
        realised = round((revenue_after - cost_to_date) * 100 / revenue_after, 2)
        # S1b the worst timing: the full ceiling-sized cost is incurred first, then half the fee is credited (pause or service failure).
        worst_cost = fixed + variable_full
        realised_worst = round((revenue_after - worst_cost) * 100 / revenue_after, 2)
        # S2 GST rate rise from 18 to 28 on a fixed GST-inclusive price: taxable value falls.
        net28 = half_up(t["gross"] * 100, 128)
        margin_28 = round((net28 - (p["sizingBudgetPaise"])) * 100 / net28, 2)
        # S3 every variable unit at 1.25x ceiling.
        cost_125 = fixed + variable_full * 125 // 100
        rows.append(
            {
                "tier": name,
                "pauseDay15": {"realisedMarginPct": realised, "status": "SHORTFALL_RECORDED" if realised < 60 else "COMPLIANT"},
                "creditAfterFullCost": {
                    "realisedMarginPct": realised_worst,
                    "status": "SHORTFALL_RECORDED" if realised_worst < 60 else "COMPLIANT",
                },
                "gstRiseTo28": {
                    "netPaise": net28,
                    "marginAtSizingBudgetPct": margin_28,
                    "status": "SHORTFALL_RECORDED" if margin_28 < 60 else "COMPLIANT",
                },
                "rates125AtFullPool": {
                    "costPaise": cost_125,
                    "capPaise": p["capPaise"],
                    "status": "WITHIN_CAP" if cost_125 <= p["capPaise"] else "CAP_BREACH_REFUSE_HOLD",
                },
            }
        )
    return rows


def fit(research: Path) -> list[dict[str, Any]]:
    data = json.loads((research / "DMA-final-simulation-results.json").read_text(encoding="utf-8"))
    arch_of = {b: a for a, (_, ids) in ARCHETYPES.items() for b in ids}
    rows = []
    for x in data:
        fee = x["fee_inr"]
        be = math.ceil(fee / x["contribution_assumption"])
        cls = "GREEN" if be <= 10 else ("AMBER" if be <= 30 else "RED")
        package = "STARTER" if fee <= 5000 else ("RUNNER" if fee <= 10000 else "WINNER")
        rows.append(
            {
                "id": x["id"],
                "business": x["business"],
                "archetype": arch_of[x["id"]],
                "researchFeeInr": fee,
                "contributionPerOutcomeInr": x["contribution_assumption"],
                "breakEvenOutcomesPerPeriod": be,
                "fitClass": cls,
                "indicatedPackage": package,
            }
        )
    return rows


def build(research: Path) -> dict[str, Any]:
    pool = pool_sizes()
    return {
        "schema": "waooaw.wc229-cba-commercial-model/v1",
        "basis": "ASSUMED upper-bound unit costs; not prices; no package applied; replaced by measurement after the authorised read-back",
        "creativeUnitPaise": CU_PAISE,
        "ceilingsPaise": CEILINGS,
        "creativeUnitWeights": WEIGHTS,
        "pool": pool,
        "topUp": topup(),
        "scenarios": scenarios(pool),
        "commercialFit": fit(research),
        "archetypes": {k: {"name": v[0], "businesses": v[1]} for k, v in ARCHETYPES.items()},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--research", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    text = json.dumps(build(args.research), indent=2, sort_keys=True) + "\n"
    if args.write:
        RESULT.write_text(text, encoding="utf-8")
        print("wrote model")
        return 0
    if not RESULT.exists() or RESULT.read_text(encoding="utf-8") != text:
        print("STALE")
        return 1
    print("model current")
    return 0


if __name__ == "__main__":
    sys.exit(main())
