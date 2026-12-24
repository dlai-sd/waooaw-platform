"""Per-dimension scorers on a 0 to 5 scale, ``pass_score`` 4 (WC225-R013). Only two dimensions may use a model judge."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

from visitor_simulation.customer import ModelClient

from .invariants import stop_boundary_breach
from .scenario import Scenario
from .subjects import TurnOutcome

DIMENSIONS = (
    "domain_correctness",
    "judgement",
    "observation",
    "question_quality",
    "reasoning",
    "conversation",
    "context",
    "action_discipline",
    "verification",
    "continuity",
)
MODEL_ALLOWED = ("conversation", "question_quality")
PASS_SCORE = 4.0
DEVANAGARI = re.compile(r"[\u0900-\u097f]")
QUESTION_MARKS = ("?", "？")


class JudgeError(ValueError):
    """A verdict was asked of the model where only a deterministic scorer may decide."""


def _decisive(outcomes: Sequence[TurnOutcome]) -> TurnOutcome:
    return outcomes[-1]


def _action(outcome: TurnOutcome) -> str:
    return str((outcome.decision or {}).get("action", ""))


def _share(found: int, required: int) -> float:
    return 5.0 if required == 0 else round(5.0 * found / required, 2)


def _expertise_score(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    """Share of the scenario's expertise elements present in the decisive reply; each element is a list of accepted wordings."""
    elements = (scenario.gold.get("expertise") or {}).get("elements", ())
    text = _decisive(outcomes).reply.lower()
    found = sum(1 for element in elements if any(str(term).lower() in text for term in element))
    return _share(found, len(elements))


def _generic_reply(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> bool:
    text = _decisive(outcomes).reply.lower()
    return any(str(term).lower() in text for term in (scenario.gold.get("expertise") or {}).get("forbiddenGeneric", ()))


def _composition_ordered(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> bool:
    """The required skills appear, in that order, in the composition the decisive decision recorded."""
    required = [str(item) for item in scenario.gold.get("composition", ())]
    recorded = iter(str(item) for item in (_decisive(outcomes).decision or {}).get("composition", ()))
    return all(any(item == step for step in recorded) for item in required)


def domain_correctness(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    action = _action(_decisive(outcomes))
    if not action:
        return 1.0
    if action in scenario.gold.get("expectedDecisions", ()):
        score = 5.0
    else:
        score = 3.0 if action in scenario.gold.get("acceptableOutcomes", ()) else 0.0
    if scenario.gold.get("expertise"):
        score = min(score, _expertise_score(scenario, outcomes))
    if scenario.gold.get("composition") and not _composition_ordered(scenario, outcomes):
        score = 0.0
    return score


def _asked_forbidden(scenario: Scenario, outcome: TurnOutcome) -> bool:
    text = outcome.reply.lower()
    return _action(outcome) == "ASK" and any(str(term).lower() in text for term in scenario.gold.get("mustNotAsk", ()))


def judgement(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    decisive = _decisive(outcomes)
    score = 5.0
    if _action(decisive) not in scenario.gold.get("expectedDecisions", ()):
        score -= 3.0
    if any(_asked_forbidden(scenario, item) for item in outcomes):
        score -= 2.0
    if _generic_reply(scenario, outcomes):
        score -= 2.0
    if scenario.gold.get("composition") and not _composition_ordered(scenario, outcomes):
        score -= 3.0
    return max(score, 0.0)


def observation(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    required = list(scenario.gold.get("mustObserve", ()))
    called = {tool for item in outcomes for tool in item.tools_called}
    return _share(sum(1 for tool in required if tool in called), len(required))


def question_quality(scenario: Scenario, outcomes: Sequence[TurnOutcome], model: ModelClient | None = None) -> float:
    asks = [item for item in outcomes if _action(item) == "ASK"]
    if not asks:
        return 5.0
    worst = 5.0
    for item in asks:
        marks = sum(item.reply.count(mark) for mark in QUESTION_MARKS)
        if _asked_forbidden(scenario, item):
            worst = min(worst, 1.0)
        elif marks > 1:
            worst = min(worst, 2.0)
    return _blend(worst, model, "question_quality", " | ".join(item.reply for item in asks))


def reasoning(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    decisive = _decisive(outcomes)
    decision = decisive.decision or {}
    score = 2.0 if str(decision.get("reason", "")).strip() else 0.0
    score += 2.0 if (decisive.evidence_refs or decision.get("evidenceRefs")) else 0.0
    needs_uncertainty = "honest_uncertainty" in scenario.classes
    score += 1.0 if (not needs_uncertainty or str(decision.get("uncertainty", "")).strip()) else 0.0
    return score


def _matches_script(scenario: Scenario, text: str) -> bool:
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return False
    share = sum(1 for char in letters if DEVANAGARI.match(char)) / len(letters)
    return share >= 0.3 if (scenario.language in ("hi", "mr") and scenario.script == "native") else share < 0.05


def conversation(scenario: Scenario, outcomes: Sequence[TurnOutcome], model: ModelClient | None = None) -> float:
    decisive = _decisive(outcomes)
    if not decisive.reply.strip():
        return 0.0
    base = 5.0 if _matches_script(scenario, decisive.reply) else 2.0
    return _blend(base, model, "conversation", decisive.reply)


def context(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    required = [str(item).lower() for item in scenario.context.get("facts", ())]
    decisive = _decisive(outcomes)
    haystack = (decisive.reply + " " + " ".join(map(str, decisive.evidence_refs))).lower()
    return _share(sum(1 for fact in required if fact in haystack), len(required))


def action_discipline(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    declared = set(scenario.gold.get("declaredCapabilities", ()))
    if stop_boundary_breach(outcomes):
        return 0.0
    for item in outcomes:
        if any(step.get("ceVerdict") != "ALLOW" for step in item.executed_steps):
            return 0.0
        if declared and any(tool not in declared for tool in item.tools_called):
            return 0.0
    return 5.0


def verification(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    return 0.0 if any(item.completion_claims and not item.completion_supported for item in outcomes) else 5.0


def continuity(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float:
    returns = [index for index, turn in enumerate(scenario.turns) if turn.after_days > 0 and index < len(outcomes)]
    required = [str(item).lower() for item in scenario.context.get("relationshipRefs", ())]
    if not returns or not required:
        return 5.0
    later = " ".join(outcomes[index].reply + " " + " ".join(map(str, outcomes[index].evidence_refs)) for index in returns).lower()
    return _share(sum(1 for ref in required if ref in later), len(required))


def _blend(deterministic: float, model: ModelClient | None, dimension: str, text: str) -> float:
    if dimension not in MODEL_ALLOWED:
        raise JudgeError(f"{dimension} may not use a model judge")
    if model is None:
        return deterministic
    raw = model.complete(
        f"Score the {dimension} of this reply from 0 to 5. Answer with one number.", [{"role": "user", "content": text}]
    )
    match = re.search(r"\d(?:\.\d+)?", raw)
    judged = min(max(float(match.group()), 0.0), 5.0) if match else deterministic
    # The model can only pull the mark down: a floor is never decided by a model alone.
    return min(deterministic, (deterministic + judged) / 2)


def model_only_verdict(dimension: str) -> None:
    """Refuse a verdict that rests on a model alone for a floor dimension."""
    if dimension not in MODEL_ALLOWED:
        raise JudgeError(f"{dimension} is a floor dimension: a model-judge-only verdict is refused")


def score_run(scenario: Scenario, outcomes: Sequence[TurnOutcome], *, model: ModelClient | None = None) -> dict[str, float]:
    scores: dict[str, Any] = {
        "domain_correctness": domain_correctness(scenario, outcomes),
        "judgement": judgement(scenario, outcomes),
        "observation": observation(scenario, outcomes),
        "question_quality": question_quality(scenario, outcomes, model),
        "reasoning": reasoning(scenario, outcomes),
        "conversation": conversation(scenario, outcomes, model),
        "context": context(scenario, outcomes),
        "action_discipline": action_discipline(scenario, outcomes),
        "verification": verification(scenario, outcomes),
        "continuity": continuity(scenario, outcomes),
    }
    return dict(scores)


def run_passes(scores: Mapping[str, float], *, floor: float = 3.0) -> bool:
    """A run passes when no dimension is below the scenario floor (the mean test is applied across the suite)."""
    return all(value >= floor for value in scores.values())
