# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.10 (WC229-R052; CT-Q01, CT-Q02, CT-Q03, CS-P610-01)
# Constitutional basis: C-059 (Implementation Traceability)
"""The qualification thresholds as configuration and the pure rule that applies them. No dimension, number or failure name is written here: all come from `wc229_qualification.json`
(UNAPPROVED, WD-31). It judges nothing by itself: it applies a score sheet someone else produced, and it cannot qualify while the non-compensable failure list is not authored."""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

CONFIG = Path(__file__).with_name("wc229_qualification.json")
LIST_NOT_AUTHORED = "NON_COMPENSABLE_LIST_NOT_AUTHORED"


def load(path: Path = CONFIG) -> dict[str, Any]:
    config = json.loads(path.read_text(encoding="utf-8"))
    for name in (
        "maximumTotal",
        "minimumTotal",
        "namedDimensions",
        "scoredDimensionCount",
        "dimensionMinimum",
        "portability",
        "predecessorLabel",
    ):
        if name not in config:
            raise ValueError(f"QUALIFICATION_CONFIG_INCOMPLETE:{name}")
    return config  # type: ignore[no-any-return]


def judge_product(
    scores: Mapping[str, int], failures: Sequence[str], *, external_effect: bool, config: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    """QUALIFIED only when the total and every named dimension meet the configured floors, governance meets its higher floor for a product with an external effect, no declared
    non-compensable failure was found, and the failure list itself is authored. Otherwise the reasons, closed words."""
    config = config or load()
    reasons: list[str] = []
    named = list(config["namedDimensions"])
    missing = [name for name in named if name not in scores]
    if missing:
        return {"verdict": "NOT_QUALIFIED", "reasons": [f"UNSCORED:{name}" for name in missing], "total": None}
    if len(scores) != int(config["scoredDimensionCount"]):
        return {"verdict": "NOT_QUALIFIED", "reasons": ["SCORE_SHEET_DIMENSION_COUNT"], "total": None}
    total = sum(int(value) for value in scores.values())
    if total < config["minimumTotal"]:
        reasons.append("TOTAL_BELOW_MINIMUM")
    reasons += [f"DIMENSION_BELOW_MINIMUM:{name}" for name in named if int(scores[name]) < config["dimensionMinimum"]]
    if external_effect and int(scores.get("governance", 0)) < config.get(
        "externalEffectGovernanceMinimum", config["dimensionMinimum"]
    ):
        reasons.append("GOVERNANCE_BELOW_EXTERNAL_EFFECT_MINIMUM")
    declared = set(config.get("nonCompensableFailures", []))
    if not declared:
        reasons.append(LIST_NOT_AUTHORED)
    reasons += [f"NON_COMPENSABLE:{name}" for name in failures if name in declared]
    return {"verdict": "QUALIFIED" if not reasons else "NOT_QUALIFIED", "reasons": reasons, "total": total}


def portable(per_model_repetitions: Mapping[str, Sequence[bool]], config: Mapping[str, Any] | None = None) -> bool:
    """Portable only if EVERY admitted model passes in at least the configured number of repetitions (two poor models matching each other is not portability), and there are at
    least two models."""
    config = config or load()
    need = int(config["portability"]["minimumPassingRepetitions"])
    return len(per_model_repetitions) >= 2 and all(
        sum(bool(item) for item in runs) >= need for runs in per_model_repetitions.values()
    )


def label_for(predecessor_gates_met: bool, config: Mapping[str, Any] | None = None) -> str | None:
    """A run made while a predecessor gate is NOT MET is labelled and cannot emit a qualified claim (CT-Q03)."""
    config = config or load()
    return None if predecessor_gates_met else str(config["predecessorLabel"])
