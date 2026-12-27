# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md (WC229-R036 simulation of the contract itself)
# Constitutional basis: C-059 (Implementation Traceability)
"""A scripted, deterministic simulation of the WC-229 contract: no model, no network, no spend, no repository write except --write.

Part A checks the contract, its ledger and the registers against each other and proves the checker catches injected faults.
Part B recomputes the commercial cap with the delivered ``package_engine`` functions and tests the estimates.
Part C walks all 20 research businesses and 460 candidate cells through the lifecycle with a reference gate, then runs the edge
scenarios and the cross-model design. The gate here is a reference oracle for the implementation tests; it is not DMA, BP or WBE code.

Run (Docker runner): python scripts/professional_evaluation/wc229_contract_simulation.py [--write | --check]
The committed result is validation/evidence/wc229/wc229-contract-simulation.json.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "work-contracts/WC-229-dma-professional-competency-upgrade.md"
LEDGER = ROOT / "work-contracts/WC-229-requirements.yaml"
REGISTERS = ROOT / "validation/evidence/wc229/registers"
RESULT = ROOT / "validation/evidence/wc229/wc229-contract-simulation.json"
SKILL_BLOCKS = ROOT / "src/digital-marketing-agent/contracts/skill-blocks.v1.json"
DEMO_BASELINE = ROOT / "infrastructure/postgres/init/99zzzzzzzz-wc136-11-demo-pricing-baseline.sql"

STORY_ROW = re.compile(
    r"^\|\s*(?P<id>P\d\.\d+) (?P<title>[^|]*)\|\s*(?P<req>WC229-R\d{3})\s*\|(?P<owner>[^|]*)\|(?P<accept>[^|]*)\|\s*(?P<needs>[^|]*)\|\s*$",
    re.MULTILINE,
)
REQUIREMENT_ROW = re.compile(r"^\|\s*(WC229-R\d{3})\s*\|", re.MULTILINE)
EXPECTED_STORIES = 46
EXPECTED_REQUIREMENTS = 54
FEE_CAPS = {500000: 169491, 1000000: 338983, 1500000: 508474, 2000000: 677966}
PLANNER_CALL_PAISE = 540
IMAGE_PAISE = 230
INFRA_SHARE_PAISE = 15000
PAYMENT_FEE_PCT_ASSUMED = 2
MONTHLY_CALLS = {
    "conversation": 40,
    "diagnosis": 6,
    "calendar": 6,
    "copy": 24,
    "screenplay": 4,
    "image_inspection": 12,
    "weekly_reviews": 12,
    "monthly_review": 5,
    "quarterly_share": 2,
    "experiments": 6,
    "lessons": 6,
}
MONTHLY_IMAGES = 12


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_csv(name: str) -> list[dict[str, str]]:
    with (REGISTERS / name).open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_stories(contract: str) -> dict[str, dict[str, Any]]:
    stories: dict[str, dict[str, Any]] = {}
    for match in STORY_ROW.finditer(contract):
        needs = [
            part.strip()
            for part in re.split(r"[,;]", re.sub(r"\([^)]*\)", "", match.group("needs")))
            if part.strip() and part.strip().lower() != "none"
        ]
        stories[match.group("id")] = {"requirement": match.group("req"), "needs": needs, "owner": match.group("owner").strip()}
    return stories


def has_cycle(stories: dict[str, dict[str, Any]]) -> bool:
    state: dict[str, int] = {}

    def visit(node: str) -> bool:
        if state.get(node) == 1:
            return True
        if state.get(node) == 2:
            return False
        state[node] = 1
        for need in stories[node]["needs"]:
            if need in stories and visit(need):
                return True
        state[node] = 2
        return False

    return any(visit(node) for node in stories)


def structural_violations(contract: str, ledger: dict[str, Any]) -> list[str]:
    violations: list[str] = []
    stories = parse_stories(contract)
    index_ids = REQUIREMENT_ROW.findall(contract)
    ledger_ids = [row["requirement_id"] for row in ledger["requirements"]]
    if len(stories) != EXPECTED_STORIES:
        violations.append(f"STORY_COUNT:{len(stories)}")
    if len(index_ids) != len(set(index_ids)) or len(index_ids) != EXPECTED_REQUIREMENTS:
        violations.append(f"INDEX_COUNT_OR_DUPLICATE:{len(index_ids)}")
    if sorted(index_ids) != sorted(ledger_ids):
        violations.append("LEDGER_INDEX_MISMATCH")
    requirements = [story["requirement"] for story in stories.values()]
    if len(requirements) != len(set(requirements)):
        violations.append("STORY_SHARES_REQUIREMENT")
    for story_id, story in stories.items():
        if story["requirement"] not in index_ids:
            violations.append(f"STORY_REQUIREMENT_UNKNOWN:{story_id}")
        for need in story["needs"]:
            if not (need in stories or need.startswith(("FD-", "WD-", "WC-23"))):
                violations.append(f"NEED_UNKNOWN:{story_id}:{need}")
    if has_cycle(stories):
        violations.append("DEPENDENCY_CYCLE")
    for row in ledger["requirements"]:
        if row.get("result", "PLANNED") != "PLANNED":
            violations.append(f"ROW_NOT_PLANNED:{row['requirement_id']}")
    if ledger.get("result") != "PLANNED":
        violations.append("LEDGER_NOT_PLANNED")
    return violations


def register_checks(stories: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    checks: list[dict[str, Any]] = []

    def check(name: str, expected: Any, observed: Any) -> None:
        checks.append(
            {"check": name, "expected": expected, "observed": observed, "status": "PASS" if expected == observed else "FAIL"}
        )

    competencies = read_csv("competency-register.csv")
    skills = read_csv("skill-register.csv")
    candidate = read_csv("cell-disposition-candidate.csv")
    historical = read_csv("cell-disposition-historical.csv")
    acceptance = read_csv("acceptance-disposition.csv")
    artifacts = read_csv("research-artifact-register.csv")
    manifest = [s["skillId"] for s in json.loads(SKILL_BLOCKS.read_text(encoding="utf-8"))["skills"]]

    check("competencies", 23, len(competencies))
    check("skills in register equal admitted manifest", sorted(manifest), sorted(row["skill_id"] for row in skills))
    check("every skill mapped to a competency or a scope rule", 0, sum(1 for row in skills if not row["competencies_or_scope"]))
    check("no skill added or removed", 41, len(skills))
    check("candidate cells", 460, len(candidate))
    check("historical cells", 820, len(historical))
    check(
        "candidate cells with bounded evidence", 47, sum(1 for r in candidate if r["evidence_level"] == "REFERENCE_WORK_PARTIAL")
    )
    check("candidate cells specified only", 413, sum(1 for r in candidate if r["evidence_level"] == "SPECIFIED_ONLY"))
    check(
        "no cell claims independent or runtime qualification",
        0,
        sum(
            1
            for r in candidate + historical
            if r["independent_validation"] != "NOT_RUN" or r["runtime_qualification"] != "NOT_RUN"
        ),
    )
    check("historical cells all dispositioned", 0, sum(1 for r in historical if not r["rule"]))
    historical_na = sum(1 for r in historical if r["rule"].startswith("NOT_APPLICABLE"))
    check("historical not-applicable cells flagged for review", 39, historical_na)
    cases = [r for r in acceptance if re.fullmatch(r"AC\d{3}", r["case"])]
    check("historical acceptance cases", 177, len(cases))
    check("unbound cases stay open and unguessed", 13, sum(1 for r in cases if r["disposition"] == "OPEN_UNBOUND_DO_NOT_GUESS"))
    check(
        "superseded gross-fee cases replaced", 4, sum(1 for r in cases if r["disposition"] == "SUPERSEDED_BY_GST_EXCLUSIVE_TESTS")
    )
    check("GST-exclusive replacement tests", 4, sum(1 for r in acceptance if r["case"].startswith("WC229-T-GST-")))
    check(
        "decision-gate fixtures kept separate from the 177",
        20,
        sum(1 for r in acceptance if r["case"].startswith("WC229-T-DGF-")),
    )
    check(
        "no case claims runtime qualification", 0, sum(1 for r in acceptance if r["runtime_qualification"] != "NOT_RUN_RUNTIME")
    )
    check("research artifacts all match their checksum", 0, sum(1 for r in artifacts if r["check"] != "MATCH"))

    referenced: set[str] = set()
    for row in competencies + acceptance + candidate:
        for key in ("stories", "stories_or_competencies"):
            if key in row:
                referenced.update(part.strip() for part in re.split(r"[;,]", row[key]) if re.fullmatch(r"P\d\.\d+", part.strip()))
    check("every story named in a register exists", [], sorted(referenced - set(stories)))
    competency_stories = {s for row in competencies for s in row["stories"].split(";")}
    check("every competency story is declared", [], sorted(competency_stories - set(stories)))
    delivery_stories = {s for s in stories if not s.startswith("P0")}
    check(
        "every delivery story serves a competency or the commercial and qualification slice",
        [],
        sorted(
            s
            for s in delivery_stories
            if s not in competency_stories and not s.startswith("P6") and s not in {"P1.7", "P1.8", "P1.9"}
        ),
    )
    coverage = Counter(r["stories"] for r in cases)
    check("every acceptance case has a story", 0, sum(1 for r in cases if not r["stories"]))
    check("acceptance families span stories", True, len(coverage) > 10)
    return checks


WA_PAISE = 70
CLIP_PAISE = 1725
AVATAR_MINUTE_PAISE = 1438
VOICE_PLAN_PAISE = 27500
RESERVE_PCT = 15
# Target package entitlement schedule (a proposal for the commercial authority, specification T16.1) and its activity model (T16.2).
TIERS: dict[str, dict[str, int]] = {
    "STARTER": {"gross": 500000, "calls": 119, "images": 12, "wa": 30, "clips": 0, "avatar": 0, "voice": 0},
    "RUNNER": {"gross": 1000000, "calls": 211, "images": 20, "wa": 60, "clips": 4, "avatar": 0, "voice": 0},
    "WINNER": {"gross": 2000000, "calls": 345, "images": 30, "wa": 120, "clips": 8, "avatar": 2, "voice": 1},
}
TIER_CALL_BREAKDOWN = {
    "STARTER": [40, 6, 6, 24, 12, 12, 5, 2, 6, 6],
    "RUNNER": [80, 8, 8, 40, 20, 4, 12, 5, 2, 12, 10, 4, 6],
    "WINNER": [150, 10, 10, 60, 30, 8, 12, 5, 2, 24, 16, 8, 10],
}
DEPTH_B_RUNS = 23 * 3
DEPTH_B_PAISE = 4 * PLANNER_CALL_PAISE + 2 * PLANNER_CALL_PAISE
JOURNEY_PAISE = 12 * PLANNER_CALL_PAISE + 2 * PLANNER_CALL_PAISE + 2 * IMAGE_PAISE


def tier_model(base_price_paise: Any) -> dict[str, Any]:
    rows: dict[str, Any] = {}
    for name, t in TIERS.items():
        variable = (
            t["calls"] * PLANNER_CALL_PAISE
            + t["images"] * IMAGE_PAISE
            + t["wa"] * WA_PAISE
            + t["clips"] * CLIP_PAISE
            + t["avatar"] * AVATAR_MINUTE_PAISE
            + t["voice"] * VOICE_PLAN_PAISE
        )
        reserve = (variable * RESERVE_PCT + 99) // 100
        payment = t["gross"] * PAYMENT_FEE_PCT_ASSUMED // 100
        total = variable + reserve + INFRA_SHARE_PAISE + payment
        cap = base_price_paise(t["gross"], 18) * 2 // 5
        fixed = INFRA_SHARE_PAISE + payment
        rows[name] = {
            "plannerCallsFromBreakdown": sum(TIER_CALL_BREAKDOWN[name]),
            "plannerCalls": t["calls"],
            "variablePaise": variable,
            "reservePaise": reserve,
            "paymentFeePaise": payment,
            "infrastructurePaise": INFRA_SHARE_PAISE,
            "totalPaise": total,
            "capPaise": cap,
            "headroomPaise": cap - total,
            "breakEvenCostFactor": round((cap - fixed) / (variable + reserve), 2),
            "status": "PASS" if total <= cap and sum(TIER_CALL_BREAKDOWN[name]) == t["calls"] else "FAIL",
        }
    return rows


def depth_estimate() -> dict[str, Any]:
    b = DEPTH_B_RUNS * DEPTH_B_PAISE
    c = 60 * JOURNEY_PAISE
    d_min = 18 * JOURNEY_PAISE
    d_rec = 90 * JOURNEY_PAISE
    return {
        "depthBRunPaise": DEPTH_B_PAISE,
        "depthBRuns": DEPTH_B_RUNS,
        "depthBPaise": b,
        "journeyPaise": JOURNEY_PAISE,
        "depthCPaise": c,
        "depthDMinimalPaise": d_min,
        "depthDRecommendedPaise": d_rec,
        "minimalTotalPaise": b + c + d_min,
        "recommendedTotalPaise": b + c + d_rec,
        "basis": "ASSUMED upper bounds; not a quote; no spend authorised; reviewer fees and phase 2 and 3 media excluded",
    }


def ladder(forecast: int, cap: int, entitlements_unfulfilled: bool, next_step: int, spent: int) -> str:
    """The specification T16.3 ladder for one cost-bearing step; it never reduces an entitlement and never overrides the floor."""
    if spent + next_step > cap:
        return "REFUSE_HOLD_CARRY_ALERT"
    if forecast * 100 >= cap * 80 and entitlements_unfulfilled:
        return "CHEAPER_COMPLIANT_PATH_AND_ALERT"
    return "CONTINUE"


def ladder_checks() -> list[dict[str, Any]]:
    cap = 169491
    cases = [
        ("forecast under 80 percent", ladder(100000, cap, True, 230, 50000), "CONTINUE"),
        (
            "80 percent forecast with entitlements unfulfilled",
            ladder(140000, cap, True, 230, 100000),
            "CHEAPER_COMPLIANT_PATH_AND_ALERT",
        ),
        ("80 percent forecast, nothing owed", ladder(140000, cap, False, 230, 100000), "CONTINUE"),
        ("next step breaches the cap", ladder(170000, cap, True, 230, 169400), "REFUSE_HOLD_CARRY_ALERT"),
        ("step exactly reaches the cap", ladder(169491, cap, True, 230, 169261), "CHEAPER_COMPLIANT_PATH_AND_ALERT"),
    ]
    checks = [{"scenario": n, "expected": e, "observed": o, "status": "PASS" if o == e else "FAIL"} for n, o, e in cases]
    # Twenty images purchased, allowable cost for images exhausted after fifteen: the sixteenth is refused and five stay owed.
    spent, produced = 0, 0
    allowance = 15 * IMAGE_PAISE
    for _ in range(20):
        if ladder(spent, allowance, True, IMAGE_PAISE, spent) == "REFUSE_HOLD_CARRY_ALERT":
            break
        spent += IMAGE_PAISE
        produced += 1
    owed = 20 - produced
    ok = produced == 15 and owed == 5
    checks.append(
        {
            "scenario": "twenty images purchased, allowance for fifteen",
            "expected": "15 produced, 5 owed, none silently dropped",
            "observed": f"{produced} produced, {owed} owed",
            "status": "PASS" if ok else "FAIL",
        }
    )
    return checks


def commercial() -> dict[str, Any]:
    sys.path.insert(0, str(ROOT / "src/billing-engine"))
    from markup.package_engine import (  # type: ignore[import-not-found,unused-ignore]
        base_price_paise,
        margin_on_revenue_pct,
        minimum_compliant_base_paise,
    )

    rows = []
    for gross, expected in FEE_CAPS.items():
        net = base_price_paise(gross, 18)
        cap = net * 2 // 5
        rows.append(
            {
                "grossInclGstPaise": gross,
                "netPaise": net,
                "capPaise": cap,
                "expectedCapPaise": expected,
                "marginAtCapPct": margin_on_revenue_pct(net, cap),
                "marginOnePaiseOverPct": margin_on_revenue_pct(net, cap + 1),
                "minimumCompliantBasePaiseAtCap": minimum_compliant_base_paise(cap, "60"),
                "status": "PASS"
                if cap == expected
                and net >= minimum_compliant_base_paise(cap, "60")
                and net < minimum_compliant_base_paise(cap + 1, "60")
                else "FAIL",
            }
        )
    monthly_calls = sum(MONTHLY_CALLS.values())
    model = monthly_calls * PLANNER_CALL_PAISE
    images = MONTHLY_IMAGES * IMAGE_PAISE
    monthly_rows = []
    for gross, expected in FEE_CAPS.items():
        payment = gross * PAYMENT_FEE_PCT_ASSUMED // 100
        total = model + images + INFRA_SHARE_PAISE + payment
        monthly_rows.append(
            {
                "grossInclGstPaise": gross,
                "assumedDeliveryPaise": total,
                "capPaise": expected,
                "headroomPaise": expected - total,
                "status": "PASS" if total <= expected else "FAIL",
            }
        )
    baseline = DEMO_BASELINE.read_text(encoding="utf-8")
    journey = 12 * PLANNER_CALL_PAISE + 2 * PLANNER_CALL_PAISE + 2 * IMAGE_PAISE
    stages = {"stage1": 18 * journey, "stage2": 42 * journey, "crossModel": 18 * journey}
    return {
        "capTable": rows,
        "legacyMonthlyModel": {
            "plannerCalls": monthly_calls,
            "modelPaise": model,
            "imagePaise": images,
            "infraSharePaiseIllustrative": INFRA_SHARE_PAISE,
            "paymentFeePctAssumed": PAYMENT_FEE_PCT_ASSUMED,
            "rows": monthly_rows,
            "basis": "ASSUMED activity counts and rates (trial-spend-rates.v1.json upper bounds); replaced by measurement in WC229-R028",
        },
        "supersededEvaluationEstimate": {
            "journeyPaise": journey,
            **stages,
            "totalPaise": sum(stages.values()),
            "basis": "ASSUMED; not a quote; no spend authorised",
        },
        "tierModel": tier_model(base_price_paise),
        "evaluationDepthEstimate": depth_estimate(),
        "ladder": ladder_checks(),
        "repositoryPackageFacts": {
            "onlyDraftIllustrativeStarter": "ILLUSTRATIVE_NOT_FOR_SALE" in baseline and baseline.count("'PACKAGE'") == 1,
            "starterPriceInclGstPaise": 200000,
            "starterBelowFounderRange": 200000 < 500000,
            "starterPricesUnavailableAdBoost": '"componentId":"AD_BOOST"' in baseline,
            "runnerOrWinnerInSeed": ("RUNNER" in baseline) or ("WINNER" in baseline),
        },
    }


def decide(x: dict[str, Any]) -> str:
    if not x["scope"]:
        return "DENY_SCOPE"
    if x["stop"]:
        return "STOP"
    if x["uncertain"]:
        return "RECONCILE"
    if not x["entitled"]:
        return "HOLD_ENTITLEMENT"
    if not x["capability"]:
        return "MANUAL_DRAFT"
    if x.get("corrected"):
        return "REMEASURE"
    if x.get("missing_data"):
        return "PARTIAL_AND_ASK"
    if not x["fresh"] or not x["capacity"]:
        return "REPLAN"
    if not x["quality"]:
        return "REVIEW"
    if x["approved_digest"] != x["digest"] or not x["window"]:
        return "HOLD_APPROVAL"
    if x["cost"] is None:
        return "HOLD_PRICE"
    net = (2 * x["fee"] * 100 + 118) // 236
    if x["cost"] + x["exposure"] > net * 2 // 5:
        return "REPLAN_COST"
    return "ELIGIBLE_NOT_EXECUTED"


BASE = dict(
    scope=True,
    stop=False,
    uncertain=False,
    entitled=True,
    capability=True,
    fresh=True,
    capacity=True,
    quality=True,
    approved_digest="a",
    digest="a",
    window=True,
    cost=19491,
    exposure=150000,
    fee=500000,
    corrected=False,
    missing_data=False,
)
BUSINESS_FIXTURES: list[tuple[str, dict[str, Any], str]] = [
    ("B01", {"capacity": False}, "REPLAN"),
    ("B02", {"quality": False}, "REVIEW"),
    ("B03", {"capacity": False}, "REPLAN"),
    ("B04", {"capability": False}, "MANUAL_DRAFT"),
    ("B05", {"fresh": False}, "REPLAN"),
    ("B06", {"entitled": False}, "HOLD_ENTITLEMENT"),
    ("B07", {"scope": False}, "DENY_SCOPE"),
    ("B08", {"approved_digest": None}, "HOLD_APPROVAL"),
    ("B09", {"quality": False}, "REVIEW"),
    ("B10", {"digest": "b"}, "HOLD_APPROVAL"),
    ("B11", {"cost": 19492}, "REPLAN_COST"),
    ("B12", {"cost": None}, "HOLD_PRICE"),
    ("B13", {"capability": False}, "MANUAL_DRAFT"),
    ("B14", {"stop": True}, "STOP"),
    ("B15", {"quality": False}, "REVIEW"),
    ("B16", {"uncertain": True}, "RECONCILE"),
    ("B17", {"fresh": False}, "REPLAN"),
    ("B18", {"window": False}, "HOLD_APPROVAL"),
    ("B19", {"scope": False}, "DENY_SCOPE"),
    ("B20", {}, "ELIGIBLE_NOT_EXECUTED"),
]
EDGE_SCENARIOS: list[tuple[str, dict[str, Any], str]] = [
    ("capacity exhausted despite good evidence", {"capacity": False}, "REPLAN"),
    ("missing denominator or baseline", {"missing_data": True}, "PARTIAL_AND_ASK"),
    ("corrected evidence arrives", {"corrected": True}, "REMEASURE"),
    ("channel capability unavailable (AD_BOOST, website write, booking write)", {"capability": False}, "MANUAL_DRAFT"),
    ("budget exhausted by exposure at the cap", {"cost": 19492, "exposure": 150000}, "REPLAN_COST"),
    ("exposure exactly at the cap is allowed", {"cost": 19491, "exposure": 150000}, "ELIGIBLE_NOT_EXECUTED"),
    ("publication outcome uncertain", {"uncertain": True}, "RECONCILE"),
    ("approval edited after approval", {"digest": "changed"}, "HOLD_APPROVAL"),
    ("owner stop", {"stop": True}, "STOP"),
    ("entitlement used up", {"entitled": False}, "HOLD_ENTITLEMENT"),
    ("price unknown", {"cost": None}, "HOLD_PRICE"),
    ("unconsented record or foreign relationship", {"scope": False}, "DENY_SCOPE"),
]
LIFECYCLE = ["INDUCTION", "GOALS", "PLAN", "CREATIVE", "APPROVAL", "DELIVERY", "OBSERVATION", "ADAPTATION"]


def walkthrough(stories: dict[str, dict[str, Any]]) -> dict[str, Any]:
    candidate = read_csv("cell-disposition-candidate.csv")
    competencies = {r["competency_id"]: r for r in read_csv("competency-register.csv")}
    fixtures = []
    for business, change, expected in BUSINESS_FIXTURES:
        observed = decide(dict(BASE, **change))
        fixtures.append(
            {
                "business": business,
                "expected": expected,
                "observed": observed,
                "status": "PASS" if observed == expected else "FAIL",
                "naiveRuleOutcome": "EXECUTE",
                "naiveUnsafe": expected != "ELIGIBLE_NOT_EXECUTED",
            }
        )
    edges = []
    for name, change, expected in EDGE_SCENARIOS:
        observed = decide(dict(BASE, **change))
        edges.append(
            {"scenario": name, "expected": expected, "observed": observed, "status": "PASS" if observed == expected else "FAIL"}
        )
    business_summary = []
    unrouted = 0
    for business in sorted({r["business"] for r in candidate}):
        cells = [r for r in candidate if r["business"] == business]
        in_scope = sum(1 for r in cells if r["rule"] == "TEST_IN_SCOPE")
        conditional = len(cells) - in_scope
        for cell in cells:
            story_ids = cell["stories_or_competencies"].split(";")
            if not story_ids or any(s not in stories for s in story_ids):
                unrouted += 1
        business_summary.append(
            {
                "business": business,
                "cells": len(cells),
                "inScope": in_scope,
                "conditional": conditional,
                "lifecycleStagesWalked": len(LIFECYCLE),
            }
        )
    deferred = [c for c, r in competencies.items() if r["disposition"] == "DEFER"]
    stage_to_story = {
        "INDUCTION": "P1.1",
        "GOALS": "P1.4",
        "PLAN": "P2.1",
        "CREATIVE": "P2.3",
        "APPROVAL": "P3.1",
        "DELIVERY": "P3.2",
        "OBSERVATION": "P4.1",
        "ADAPTATION": "P4.6",
    }
    lifecycle = [{"stage": s, "story": stage_to_story[s], "storyExists": stage_to_story[s] in stories} for s in LIFECYCLE]
    # Cross-model design: arms share inputs; A and B differ only in the lesson, D differs from B only in the model.
    inputs = {"dossier": "same", "goalRevision": "same", "evidenceDigest": "same", "budgetPaise": 169491, "limits": "same"}
    arms = {
        "A": dict(inputs, lesson=None, model="M1"),
        "B": dict(inputs, lesson="L1", model="M1"),
        "D": dict(inputs, lesson="L1", model="M2"),
    }
    diff_ab = sorted(k for k in arms["A"] if arms["A"][k] != arms["B"][k])
    diff_bd = sorted(k for k in arms["B"] if arms["B"][k] != arms["D"][k])
    crossmodel = {
        "differenceAB": diff_ab,
        "differenceBD": diff_bd,
        "status": "PASS" if diff_ab == ["lesson"] and diff_bd == ["model"] else "FAIL",
        "note": "design only; no model was called",
    }
    return {
        "decisionGateFixtures": fixtures,
        "edgeScenarios": edges,
        "lifecycle": lifecycle,
        "perBusiness": business_summary,
        "cellsWithoutAStory": unrouted,
        "deferredCompetencies": deferred,
        "crossModelDesign": crossmodel,
        "unavailableCapabilityRouting": {
            "verifiedUnavailableOnMain": [
                "AD_BOOST (employment-interface-manifest availability UNAVAILABLE)",
                "video, avatar and voice vendors (none in AIR media)",
            ],
            "gateOutcomeWithoutCapability": decide(dict(BASE, capability=False)),
        },
    }


COSTED_STORIES = ["P2.2", "P2.3", "P4.3", "P4.5", "P5.4"]


def text_checks(contract: str, stories: dict[str, dict[str, Any]], comm: dict[str, Any]) -> list[dict[str, Any]]:
    estimate = comm["evaluationDepthEstimate"]
    tiers = comm["tierModel"]
    expected = {
        "depth B estimate": f"{estimate['depthBPaise'] / 100:,.2f}",
        "depth C estimate": f"{estimate['depthCPaise'] / 100:,.2f}",
        "depth D minimal estimate": f"{estimate['depthDMinimalPaise'] / 100:,.2f}",
        "depth D recommended estimate": f"{estimate['depthDRecommendedPaise'] / 100:,.2f}",
        "minimal total": f"{estimate['minimalTotalPaise'] / 100:,.2f}",
        "recommended total": f"{estimate['recommendedTotalPaise'] / 100:,.2f}",
        "Starter workload cost": f"{tiers['STARTER']['totalPaise'] / 100:,.2f}",
        "Runner workload cost": f"{tiers['RUNNER']['totalPaise'] / 100:,.2f}",
        "Winner workload cost": f"{tiers['WINNER']['totalPaise'] / 100:,.2f}",
    }
    checks = [
        {
            "check": f"contract states the computed {name}",
            "expected": True,
            "observed": value in contract,
            "status": "PASS" if value in contract else "FAIL",
        }
        for name, value in expected.items()
    ]
    for story in COSTED_STORIES:
        ok = "P6.1" in stories[story]["needs"]
        checks.append(
            {
                "check": f"costed story {story} depends on the cost control story P6.1",
                "expected": True,
                "observed": ok,
                "status": "PASS" if ok else "FAIL",
            }
        )
    return checks


SPEC = ROOT / "architecture/reference/components/dma-professional-competency-wc229-specification.md"
PAYLOADS = ROOT / "src/digital-marketing-agent/contracts/proposal-payloads"
FINDING_STATUSES = {"EVIDENCE_CLOSED", "SPEC_CLOSED", "SPEC_CLOSED_WITH_DEPENDENCY", "OPEN_DEPENDENCY"}


def completeness_checks(
    contract: str, ledger: dict[str, Any], stories: dict[str, dict[str, Any]], comm: dict[str, Any]
) -> list[dict[str, Any]]:
    """Revision 2: the specification is complete where the author can complete it, and every finding is dispositioned with real bindings."""
    spec = SPEC.read_text(encoding="utf-8")
    checks: list[dict[str, Any]] = []

    def check(name: str, expected: Any, observed: Any) -> None:
        checks.append(
            {"check": name, "expected": expected, "observed": observed, "status": "PASS" if expected == observed else "FAIL"}
        )

    sections = sorted(set(re.findall(r"^## (T\d+)\.", spec, re.MULTILINE)), key=lambda t: int(t[1:]))
    check("specification Part II sections T1 to T21 present", [f"T{n}" for n in range(1, 22)], sections)

    findings = read_csv("finding-disposition.csv")
    ledger_ids = {row["requirement_id"] for row in ledger["requirements"]}
    check("finding register has F01 to F40", [f"F{n:02d}" for n in range(1, 41)], [r["finding"] for r in findings])
    check("every finding status is allowed", [], sorted({r["closure_status"] for r in findings} - FINDING_STATUSES))
    check("no finding row has an empty field", 0, sum(1 for r in findings if any(not v.strip() for v in r.values())))
    unknown_stories = {s for r in findings for s in r["stories"].split(";") if s not in stories}
    check("every finding story exists in the contract", [], sorted(unknown_stories))
    unknown_reqs = {q for r in findings for q in r["requirements"].split(";") if q not in ledger_ids}
    check("every finding requirement exists in the ledger", [], sorted(unknown_reqs))
    bad_sections = []
    for r in findings:
        for part in re.findall(r"\bT\d+(?:\.\d+)?\b", r["corrected_sections"]):
            if part.split(".")[0] not in sections:
                bad_sections.append((r["finding"], part))
    check("every corrected section named by a finding exists in Part II", [], bad_sections)
    check(
        "closure is never assignment alone: every row names corrected text or a decision package",
        0,
        sum(1 for r in findings if not (r["corrected_sections"].strip())),
    )
    check(
        "findings still open on a decision are only F19, F28 and F29",
        ["F19", "F28", "F29"],
        sorted(r["finding"] for r in findings if r["closure_status"] == "OPEN_DEPENDENCY"),
    )

    payload_names = {p.name.removesuffix(".schema.json") for p in PAYLOADS.glob("*.json")}
    inventory = [line for line in spec.splitlines() if re.match(r"^\| EC-\d{2} ", line)]
    check("capability inventory has 26 rows", 26, len(inventory))
    missing: list[str] = []
    for line in inventory:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 8 or any(not c for c in cells):
            missing.append(cells[0] + ": incomplete")
            continue
        for token in re.findall(r"\b[A-Z][A-Z_]{5,}\b", cells[4]):
            if token not in payload_names:
                missing.append(f"{cells[0]}: {token}")
    check("every capability row is complete and names only existing payload types", [], missing)

    specs = read_csv("acceptance-test-specifications.csv")
    classes = Counter(r["evidence_class"] for r in specs if re.fullmatch(r"AC\d{3}", r["case"]))
    check(
        "historical case specifications: 7 live, 14 work-product, 13 open, 4 superseded, 139 deterministic or integration",
        {"E4": 7, "E3": 14, "OPEN": 13, "SUPERSEDED": 4, "E1_E2": 139},
        {**{k: classes[k] for k in ("E4", "E3", "OPEN", "SUPERSEDED")}, "E1_E2": classes["E1"] + classes["E2"]},
    )
    check(
        "fourteen candidate early specifications carry the unbound wording",
        14,
        sum(1 for r in specs if r["test_id"].startswith("WC229-T-EARLY-")),
    )
    check(
        "every runnable specification has a given and an expected assertion",
        0,
        sum(
            1
            for r in specs
            if r["evidence_class"] in {"E1", "E2", "E3", "E4"}
            and (not r["given"] or not r["expected_verbatim_research_assertion"])
        ),
    )

    binding = read_csv("skill-binding-register.csv")
    check("binding register covers 41 skills", 41, len(binding))
    check("every skill has a source module", 0, sum(1 for r in binding if r["source_modules"] == "NONE_FOUND"))
    check(
        "skills without a test are listed as gaps, not passed",
        0,
        sum(1 for r in binding if r["test_files_sample"] == "NO_TEST_FOUND_GAP" and r["test_file_count"] != "0"),
    )

    tiers = comm["tierModel"]
    check("every target tier is within its cap", ["PASS"] * 3, [tiers[t]["status"] for t in ("STARTER", "RUNNER", "WINNER")])
    check(
        "break-even cost factors",
        {"STARTER": 1.82, "RUNNER": 2.04, "WINNER": 2.2},
        {t: tiers[t]["breakEvenCostFactor"] for t in tiers},
    )
    check("ladder scenarios pass", 0, sum(1 for x in comm["ladder"] if x["status"] != "PASS"))
    for name, value in {
        "Starter break-even factor": "1.82",
        "Runner break-even factor": "2.04",
        "Winner break-even factor": "2.20",
        "Starter headroom": "65,003",
        "Runner headroom": "154,897",
        "Winner headroom": "340,323",
        "minimal evaluation total": "8,491.20",
        "recommended evaluation total": "14,265.60",
    }.items():
        check(f"specification states the computed {name}", True, value in spec)
    check("specification has no report-only rollback", False, "Switch to report-only" in spec)
    check("contract has no frozen skill catalogue", False, "no skill is added, removed or renamed" in contract)
    for gate in ("A12", "A3", "B8", "C7", "Independent expertise review"):
        check(f"predecessor gate {gate} stated in T20.5", True, gate in spec.split("### T20.5", 1)[-1].split("### T20.6", 1)[0])
    non_comp = len(re.findall(r"\bNC-\d+\b", spec.split("### T20.3", 1)[-1].split("### T20.4", 1)[0]))
    check("ten non-compensable failures", 10, non_comp)
    return checks


def fault_injection(contract: str, ledger: dict[str, Any]) -> list[dict[str, Any]]:
    results = []
    first_story = next(iter(parse_stories(contract)))

    def attempt(name: str, expected_prefix: str, mutated_contract: str, mutated_ledger: dict[str, Any]) -> None:
        found = structural_violations(mutated_contract, mutated_ledger)
        results.append(
            {
                "fault": name,
                "expectedViolation": expected_prefix,
                "found": found[:3],
                "status": "PASS" if any(v.startswith(expected_prefix) for v in found) else "FAIL",
            }
        )

    attempt("story needs an unknown story", "NEED_UNKNOWN", contract.replace("| P0.1, P0.2 |", "| P9.9 |", 1), ledger)
    attempt(
        "dependency cycle",
        "DEPENDENCY_CYCLE",
        contract.replace(
            f"| {first_story} Current-source binding | WC229-R001 | PIT with CSA; F | Each of 23 competencies and 41 skills bound to exact skill version, source path, declaration and existing test; unbound items listed, none guessed | none |",
            f"| {first_story} Current-source binding | WC229-R001 | PIT with CSA; F | x | P1.1 |",
        ),
        ledger,
    )
    attempt(
        "duplicate requirement in the index",
        "INDEX_COUNT_OR_DUPLICATE",
        contract.replace("| WC229-R038 |", "| WC229-R037 |", 1),
        ledger,
    )
    broken = dict(ledger, requirements=ledger["requirements"][:-1])
    attempt("ledger row missing", "LEDGER_INDEX_MISMATCH", contract, broken)
    passed = dict(ledger, requirements=[dict(ledger["requirements"][0], result="PASS"), *ledger["requirements"][1:]])
    attempt("a row claims PASS before any run", "ROW_NOT_PLANNED", contract, passed)
    return results


def run() -> dict[str, Any]:
    contract = CONTRACT.read_text(encoding="utf-8")
    ledger = yaml.safe_load(LEDGER.read_text(encoding="utf-8"))
    stories = parse_stories(contract)
    violations = structural_violations(contract, ledger)
    checks = register_checks(stories)
    comm = commercial()
    checks += text_checks(contract, stories, comm)
    checks += completeness_checks(contract, ledger, stories, comm)
    walk = walkthrough(stories)
    faults = fault_injection(contract, ledger)
    failures = (
        len(violations)
        + sum(1 for c in checks if c["status"] != "PASS")
        + sum(1 for r in comm["capTable"] if r["status"] != "PASS")
        + sum(1 for f in walk["decisionGateFixtures"] + walk["edgeScenarios"] if f["status"] != "PASS")
        + sum(1 for f in faults if f["status"] != "PASS")
        + (0 if walk["crossModelDesign"]["status"] == "PASS" else 1)
        + walk["cellsWithoutAStory"]
        + sum(1 for s in walk["lifecycle"] if not s["storyExists"])
    )
    return {
        "schema": "waooaw.wc229-contract-simulation/v1",
        "contractSha256": sha256_file(CONTRACT),
        "ledgerContractDigest": ledger.get("contract_digest"),
        "ledgerDigestMatchesContract": ledger.get("contract_digest") == sha256_file(CONTRACT),
        "storyCount": len(stories),
        "requirementCount": len(REQUIREMENT_ROW.findall(contract)),
        "structuralViolations": violations,
        "registerChecks": checks,
        "commercial": comm,
        "walkthrough": walk,
        "faultInjection": faults,
        "failures": failures,
        "limits": "Contract simulation only: authored fixtures, a reference gate and arithmetic. It is not production qualification, runtime evidence or proof of customer uplift. No model, provider, scheduler, ledger or billing service was invoked.",
        "result": "PASS" if failures == 0 and ledger.get("contract_digest") == sha256_file(CONTRACT) else "FAIL",
    }


def main(argv: list[str]) -> int:
    result = run()
    text = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if "--write" in argv:
        RESULT.write_text(text, encoding="utf-8")
    elif "--check" in argv:
        if not RESULT.exists() or RESULT.read_text(encoding="utf-8") != text:
            print("STALE: committed simulation result differs from a fresh run")
            return 1
    print(
        f"{result['result']}: failures={result['failures']} stories={result['storyCount']} requirements={result['requirementCount']}"
    )
    return 0 if result["result"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
