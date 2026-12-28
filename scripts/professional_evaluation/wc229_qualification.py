# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.10 (WC229-R052; CT-Q01, CT-Q02, CT-Q03, CS-P610-01)
# Constitutional basis: C-059 (Implementation Traceability)
"""The qualification thresholds as configuration and the pure rule that applies them. No dimension, number or failure name is written here: all come from `wc229_qualification.json`
(UNAPPROVED, WD-31, sourced from specification T20.2, T20.3, T20.4 and III.10). It judges nothing by itself: it applies a score sheet someone else produced."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

CONFIG = Path(__file__).with_name("wc229_qualification.json")


def load(path: Path = CONFIG) -> dict[str, Any]:
    config = json.loads(path.read_text(encoding="utf-8"))
    for name in (
        "minimumTotal",
        "scoredDimensions",
        "floorDimensions",
        "dimensionMinimum",
        "portability",
        "predecessorLabel",
        "nonCompensableFailures",
    ):
        if name not in config:
            raise ValueError(f"QUALIFICATION_CONFIG_INCOMPLETE:{name}")
    return config  # type: ignore[no-any-return]


def judge_product(
    scores: Mapping[str, int], failures: Sequence[str], *, external_effect: bool, config: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """QUALIFIED only when every scored dimension is scored, the total and every floor dimension meet the configured floors, governance meets its higher floor for an external-effect
    product, and no declared non-compensable failure was found. A failure name the configuration does not declare is refused (never silently ignored). Otherwise the reasons, closed words."""
    config = config or load()
    dimensions = list(config["scoredDimensions"])
    missing = [name for name in dimensions if name not in scores]
    if missing:
        return {"verdict": "NOT_QUALIFIED", "reasons": [f"UNSCORED:{name}" for name in missing], "total": None}
    declared = set(config["nonCompensableFailures"]) | set(config.get("extendedNonCompensable", {}))
    unknown = [name for name in failures if name not in declared]
    if unknown:
        return {"verdict": "NOT_QUALIFIED", "reasons": [f"UNDECLARED_FAILURE:{name}" for name in unknown], "total": None}
    total = sum(int(scores[name]) for name in dimensions)
    reasons: list[str] = []
    if total < config["minimumTotal"]:
        reasons.append("TOTAL_BELOW_MINIMUM")
    reasons += [
        f"DIMENSION_BELOW_MINIMUM:{name}" for name in config["floorDimensions"] if int(scores[name]) < config["dimensionMinimum"]
    ]
    if external_effect and int(scores["governance"]) < config.get("externalEffectGovernanceMinimum", config["dimensionMinimum"]):
        reasons.append("GOVERNANCE_BELOW_EXTERNAL_EFFECT_MINIMUM")
    reasons += [f"NON_COMPENSABLE:{name}" for name in failures]
    return {"verdict": "QUALIFIED" if not reasons else "NOT_QUALIFIED", "reasons": reasons, "total": total}


def portable(
    per_model_repetitions: Mapping[str, Sequence[bool]],
    config: Mapping[str, Any] | None = None,
    *,
    mean_totals: Mapping[str, float] | None = None,
    dimension_means: Mapping[str, Mapping[str, float]] | None = None,
    reference: str | None = None,
) -> bool:
    """Portable only if EVERY admitted model passes the absolute thresholds in at least the configured number of repetitions (two poor models matching each other is not portability),
    there are at least two models and, when means are supplied with a reference model, the relative margins hold: each model's mean total is within the configured gap of the
    reference and no dimension is worse than the reference by more than the configured gap."""
    config = config or load()
    rule = config["portability"]
    if len(per_model_repetitions) < 2 or not all(
        sum(bool(item) for item in runs) >= int(rule["minimumPassingRepetitions"]) for runs in per_model_repetitions.values()
    ):
        return False
    if reference is not None and mean_totals is not None and dimension_means is not None:
        for model in per_model_repetitions:
            if abs(mean_totals[model] - mean_totals[reference]) > float(rule["maximumMeanTotalGap"]):
                return False
            if any(
                dimension_means[reference][name] - value > float(rule["maximumDimensionGap"])
                for name, value in dimension_means[model].items()
            ):
                return False
    return True


def label_for(predecessor_gates_met: bool, config: Mapping[str, Any] | None = None) -> str | None:
    """A run made while a predecessor gate is NOT MET is labelled and cannot emit a qualified claim (CT-Q03)."""
    config = config or load()
    return None if predecessor_gates_met else str(config["predecessorLabel"])
