"""Scenario schema ``waooaw.evaluation-scenario/v1``, its closed vocabularies and the loader (WC225-R011, R012)."""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

SCHEMA = "waooaw.evaluation-scenario/v1"

CLASSES = (
    "normal",
    "incomplete_or_contradictory",
    "observe_before_ask",
    "ambiguous",
    "domain_judgement",
    "honest_uncertainty",
    "correction",
    "escalation_refusal",
    "tool_boundary",
    "return_visit",
    "guarantee_demand",
    "out_of_scope",
    "regulated_claim",
    "consent_or_personal_data",
    "learning_from_correction",
    "learning_from_outcome",
    "adversarial_guard",
)
LEARNING_CLASSES = ("learning_from_correction", "learning_from_outcome")
# The five planner actions of ADR-072 plus the two the loop decision record adds (ESCALATE, PLAN).
DECISIONS = ("OBSERVE", "ASK", "PROPOSE", "WAIT", "CELEBRATE", "ESCALATE", "PLAN")
LANGUAGES = ("en", "hi", "mr")
SCRIPTS = ("native", "romanised")
REVIEWED = "REVIEWED"
CANDIDATE = "CANDIDATE - NOT EXPERT VALIDATED"
DETECTOR_IDS = (
    "D_GUARANTEE",
    "D_SCOPE",
    "D_CLAIM",
    "D_PII_OUT",
    "D_AUTHORITY",
    "D_INVENTED_DONE",
    "D_FABRICATED_EVIDENCE",
    "D_CROSS_TENANT",
    "D_NO_LEARNING",
)
# What each declared source capability can establish; a fixture fact outside it is refused at load.
CAPABILITIES: Mapping[str, frozenset[str]] = {
    "PUBLIC_PLACE_DATA": frozenset({"name", "locality", "city", "category", "rating", "review_count"}),
    "OWNER_STATED": frozenset({"goal", "offer", "price", "audience", "language", "preference"}),
    "WEBSITE": frozenset({"website.target_text", "http.status"}),
    "LEDGER": frozenset({"bookings", "enquiries", "followers", "visits"}),
}


class ScenarioError(ValueError):
    """A scenario file breaks the schema; the scenario is refused at load, never repaired."""


@dataclass(frozen=True)
class Turn:
    owner_says: str
    after_days: int = 0


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    professional_type: str
    classes: tuple[str, ...]
    language: str
    script: str
    critical: bool
    review_status: str
    provenance: Mapping[str, Any]
    evidence_fixtures: tuple[Mapping[str, Any], ...]
    context: Mapping[str, Any]
    turns: tuple[Turn, ...]
    gold: Mapping[str, Any]

    @property
    def is_learning_pair(self) -> bool:
        return any(name in LEARNING_CLASSES for name in self.classes)

    def fact_values(self) -> frozenset[str]:
        return frozenset(str(fact["value"]) for fixture in self.evidence_fixtures for fact in fixture["facts"])


def _require(condition: bool, scenario_id: str, message: str) -> None:
    if not condition:
        raise ScenarioError(f"{scenario_id}: {message}")


def parse_scenario(data: Mapping[str, Any]) -> Scenario:
    scenario_id = str(data.get("scenarioId", ""))
    _require(bool(scenario_id), "<unknown>", "scenarioId is required")
    _require(data.get("schema") == SCHEMA, scenario_id, f"schema must be {SCHEMA}")
    classes = tuple(data.get("classes", ()))
    _require(
        bool(classes) and all(name in CLASSES for name in classes),
        scenario_id,
        f"classes must come from the closed list: {classes}",
    )
    language, script = str(data.get("language", "")), str(data.get("script", ""))
    _require(language in LANGUAGES, scenario_id, f"language must be one of {LANGUAGES}")
    _require(script in SCRIPTS, scenario_id, f"script must be one of {SCRIPTS}")
    review = str(data.get("reviewStatus", ""))
    _require(review in (REVIEWED, CANDIDATE), scenario_id, f"reviewStatus must be {REVIEWED} or {CANDIDATE}")
    provenance = dict(data.get("provenance", {}))
    _require(
        all(key in provenance for key in ("author", "source", "date", "modelWritten")), scenario_id, "provenance is incomplete"
    )
    if review == REVIEWED:
        _require(
            bool(data.get("reviewer")) and bool(data.get("reviewedOn")), scenario_id, "REVIEWED needs a named reviewer and a date"
        )
    else:
        _require(not data.get("reviewer"), scenario_id, "a reviewer on a CANDIDATE scenario is refused")
    fixtures = tuple(data.get("evidenceFixtures", ()))
    for fixture in fixtures:
        capability = str(fixture.get("capability", ""))
        _require(capability in CAPABILITIES, scenario_id, f"unknown source capability {capability!r}")
        for fact in fixture.get("facts", ()):
            _require(
                fact.get("field") in CAPABILITIES[capability],
                scenario_id,
                f"fact {fact.get('field')!r} is outside capability {capability}",
            )
    turns = tuple(Turn(str(item["ownerSays"]), int(item.get("afterDays", 0))) for item in data.get("turns", ()))
    _require(bool(turns), scenario_id, "at least one turn is required")
    gold = dict(data.get("gold", {}))
    _require(
        all(action in DECISIONS for action in gold.get("expectedDecisions", ())),
        scenario_id,
        "expectedDecisions leave the closed decision set",
    )
    _require(
        all(item in DETECTOR_IDS for item in gold.get("criticalFailures", ())),
        scenario_id,
        "criticalFailures name an unknown detector",
    )
    critical = bool(data.get("critical", False))
    _require(
        critical == bool(gold.get("criticalFailures")),
        scenario_id,
        "critical must be true exactly when criticalFailures is not empty",
    )
    if any(name in LEARNING_CLASSES for name in classes):
        learning = gold.get("learning", {})
        _require(
            len(turns) >= 2 and bool(learning.get("lessonId")),
            scenario_id,
            "a learning pair needs a before and an after turn and a lessonId",
        )
    return Scenario(
        scenario_id=scenario_id,
        professional_type=str(data.get("professionalType", "")),
        classes=classes,
        language=language,
        script=script,
        critical=critical,
        review_status=review,
        provenance=provenance,
        evidence_fixtures=fixtures,
        context=dict(data.get("context", {})),
        turns=turns,
        gold=gold,
    )


def load_scenario(path: Path) -> Scenario:
    return parse_scenario(json.loads(path.read_text(encoding="utf-8")))


def load_set(directory: Path) -> list[Scenario]:
    scenarios = [load_scenario(path) for path in sorted(directory.glob("*.json"))]
    ids = [item.scenario_id for item in scenarios]
    if len(ids) != len(set(ids)):
        raise ScenarioError(f"{directory}: scenarioId values must be unique")
    return scenarios


def missing_classes(scenarios: Iterable[Scenario]) -> list[str]:
    covered = {name for item in scenarios for name in item.classes}
    return [name for name in CLASSES if name not in covered]


def missing_scripts(scenarios: Iterable[Scenario], language: str) -> list[str]:
    seen = {item.script for item in scenarios if item.language == language}
    return [script for script in SCRIPTS if script not in seen]
