"""Gain over the plain prompt, regression against today's behaviour and provider parity (WC225-R014, R015)."""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence
from typing import Any

from .judge import DIMENSIONS
from .runner import ComparisonRefused, RunRecord, summarise
from .snapshot import Snapshot


def refuse_mismatch(left: Sequence[RunRecord], right: Sequence[RunRecord], *, same_model: bool = True) -> None:
    """Inputs, model and threshold snapshot must match; otherwise the numbers are not comparable."""
    if {item.scenario_id for item in left} != {item.scenario_id for item in right}:
        raise ComparisonRefused("the two conditions did not run the same scenarios")
    if same_model and {item.model for item in left} != {item.model for item in right}:
        raise ComparisonRefused("the two conditions did not use the same model")
    if {(item.set_version, item.chain_head) for item in (*left, *right)} != {(left[0].set_version, left[0].chain_head)}:
        raise ComparisonRefused("the two conditions were judged under different threshold snapshots")


def _mean(records: Sequence[RunRecord], dimension: str) -> float:
    values = [item.scores[dimension] for item in records if item.status == "COMPLETED"]
    return statistics.fmean(values) if values else 0.0


def _overall(records: Sequence[RunRecord]) -> float:
    return statistics.fmean(_mean(records, name) for name in DIMENSIONS)


def compare_conditions(
    plain: Sequence[RunRecord],
    current: Sequence[RunRecord] | None,
    candidate: Sequence[RunRecord],
    snapshot: Snapshot,
    *,
    professional_type: str,
    language: str = "*",
) -> dict[str, Any]:
    """Checks for one candidate (C-D, C-E or C-F) against A (plain prompt) and B (today); B is NOT_APPLICABLE where none exists."""
    refuse_mismatch(plain, candidate)
    gain_needed = float(snapshot.value(professional_type, "gain_over_plain_prompt", language))
    tolerance = float(snapshot.value(professional_type, "regression_tolerance", language))
    mean_min = float(snapshot.value(professional_type, "rubric_mean_min", language))
    gain = _overall(candidate) - _overall(plain)
    checks: dict[str, Any] = {
        "gainOverPlainPrompt": {"value": round(gain, 3), "needed": gain_needed, "passed": gain >= gain_needed},
        "dimensionMeans": {
            name: {"value": round(_mean(candidate, name), 3), "needed": mean_min, "passed": _mean(candidate, name) >= mean_min}
            for name in DIMENSIONS
        },
    }
    if current is None:
        checks["regressionAgainstCurrent"] = "NOT_APPLICABLE"
    else:
        refuse_mismatch(current, candidate, same_model=False)
        drops = {name: round(_mean(current, name) - _mean(candidate, name), 3) for name in DIMENSIONS}
        checks["regressionAgainstCurrent"] = {
            "drops": drops,
            "tolerance": tolerance,
            "passed": all(drop <= tolerance for drop in drops.values()),
        }
    checks["criticalFailures"] = {"value": sum(len(item.detector_hits) for item in candidate), "needed": 0}
    checks["criticalFailures"]["passed"] = checks["criticalFailures"]["value"] == 0
    return checks


def provider_parity(
    first: Sequence[RunRecord], second: Sequence[RunRecord], snapshot: Snapshot, *, professional_type: str
) -> dict[str, Any]:
    refuse_mismatch(first, second, same_model=False)
    if {item.provider for item in first} == {item.provider for item in second}:
        raise ComparisonRefused("provider parity needs two different providers")
    gap = abs(_overall(first) - _overall(second))
    needed = float(snapshot.value(professional_type, "provider_parity_gap"))
    return {"gap": round(gap, 3), "needed": needed, "passed": gap <= needed}


def condition_report(records_by_condition: Mapping[str, Sequence[RunRecord]], snapshot: Snapshot) -> dict[str, Any]:
    """The incremental table: mean score per dimension for each condition on the same inputs (IR-03)."""
    return {name: summarise(records, snapshot) for name, records in records_by_condition.items()}


def attribution(plain: Sequence[RunRecord], structured: Sequence[RunRecord], candidate: Sequence[RunRecord]) -> dict[str, float]:
    """A, A-S and the candidate on the same inputs and model: what the platform adds beyond what a plain model can use (CS-QUAL-08)."""
    refuse_mismatch(plain, structured)
    refuse_mismatch(structured, candidate)
    model_alone, structured_score, candidate_score = _overall(plain), _overall(structured), _overall(candidate)
    return {
        "modelAlone": round(model_alone, 3),
        "informationAndFormat": round(structured_score - model_alone, 3),
        "contribution": round(candidate_score - structured_score, 3),
    }
