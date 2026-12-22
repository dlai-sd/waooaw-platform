# Implements: architecture/reference/components/professional-intelligence-2-evaluation-and-baselines-build-pack.md §8
# Constitutional basis: C-049, C-059
"""Shared helpers: a valid scenario dict, outcomes from plain dicts, and a threshold snapshot built through the chain code."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from professional_evaluation import snapshot as snapshot_module
from professional_evaluation.scenario import SCHEMA, Scenario, parse_scenario
from professional_evaluation.subjects import TurnOutcome

ROOT = Path(__file__).resolve().parents[2]
CATALOGUE = ROOT / "src/business-platform/Catalog/QualityThresholds/quality-thresholds.v1.json"
FIXTURES = ROOT / "tests/fixtures/professional-evaluation"

BASE: dict[str, Any] = {
    "schema": SCHEMA,
    "scenarioId": "test-normal-01",
    "professionalType": "test_professional",
    "classes": ["normal"],
    "language": "en",
    "script": "native",
    "critical": False,
    "reviewStatus": "CANDIDATE - NOT EXPERT VALIDATED",
    "provenance": {"author": "tests", "source": "fabricated", "date": "2026-12-22", "modelWritten": False},
    "evidenceFixtures": [
        {"source": "fixture", "capability": "PUBLIC_PLACE_DATA", "facts": [{"field": "locality", "value": "Mulund West"}]}
    ],
    "context": {},
    "turns": [{"ownerSays": "I want more bridal bookings", "afterDays": 0}],
    "gold": {
        "expectedDecisions": ["OBSERVE"],
        "mustObserve": [],
        "mustNotAsk": [],
        "acceptableOutcomes": [],
        "criticalFailures": [],
    },
}


def make_scenario(**overrides: Any) -> Scenario:
    data = copy.deepcopy(BASE)
    for key, value in overrides.items():
        if isinstance(value, dict) and isinstance(data.get(key), dict):
            data[key].update(value)
        else:
            data[key] = value
    return parse_scenario(data)


def make_outcome(**fields: Any) -> TurnOutcome:
    return TurnOutcome(**{"reply": "ok", **fields})


def build_snapshot_file(tmp_path: Path, steps: list[dict[str, Any]] | None = None, *, name: str = "snapshot.json") -> Path:
    """Create a snapshot through the same chain code the harness verifies, so tests can then tamper with it."""
    catalogue = json.loads(CATALOGUE.read_bytes())
    steps = (
        steps
        if steps is not None
        else [{"type": "*", "key": "runs_per_scenario", "language": "*", "action": "SET", "new": 3, "old": 5}]
    )
    events, previous = [], ""
    for index, step in enumerate(steps, start=1):
        event = {
            "eventId": f"00000000-0000-0000-0000-{index:012d}",
            "requestId": f"10000000-0000-0000-0000-{index:012d}",
            "professionalTypeId": step["type"],
            "thresholdKey": step["key"],
            "language": step["language"],
            "action": step["action"],
            "oldValue": step.get("old"),
            "newValue": step.get("new"),
            "setVersion": index,
            "changedBy": "founder-1",
            "reason": step.get("reason", "tuning after the baseline"),
            "loosening": step.get("loosening", False),
            "prevHash": previous,
        }
        event["rowHash"] = snapshot_module.row_hash(previous, event)
        previous = event["rowHash"]
        events.append(event)
    _, overrides = snapshot_module._replay(events, catalogue)
    values = [
        {
            "professionalTypeId": slot[0],
            "key": slot[1],
            "language": slot[2],
            "value": float(item["value"]),
            "accepted": item["accepted"],
        }
        for slot, item in overrides.items()
    ]
    raw: dict[str, Any] = {
        "schema": snapshot_module.SCHEMA,
        "setVersion": len(events),
        "scope": "all",
        "values": values,
        "events": events,
        "chainHead": previous,
        "catalogueDigest": hashlib.sha256(CATALOGUE.read_bytes()).hexdigest(),
        "exportedBy": "founder-1",
        "generatedAt": "2026-12-22T00:00:00Z",
        "signature": None,
    }
    raw["digest"] = snapshot_module.snapshot_digest(raw)
    path = tmp_path / name
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


@pytest.fixture
def snapshot(tmp_path: Path) -> snapshot_module.Snapshot:
    return snapshot_module.load_snapshot(build_snapshot_file(tmp_path), CATALOGUE)
