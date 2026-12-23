# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R042 (mechanism): four professionals on one engine give distinct selections and outputs.

The DMA and Trading declarations are real; the tutor and agriculture professionals are SYNTHETIC fixtures (no real tutor or agriculture
professional exists, and their text is not domain reviewed). The same employed loop code runs each one from its own declared capabilities, with
the planner limits and texts shared as data. A scripted model chooses by one rule that names no professional, so any difference in what is
selected and shown comes from the declarations. Selection here is a mechanism proof, not behavioural qualification of any professional.
"""

from __future__ import annotations

import copy
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
for _path in (
    ROOT / "tests/professional-runtime",
    ROOT / "src/professional-runtime",
    ROOT / "src/agent-adapters",
    ROOT / "src/digital-marketing-agent",
):
    if str(_path) not in sys.path:
        sys.path.append(str(_path))

import wc225_support as support  # noqa: E402
from wc225_support import Rig, v2  # noqa: E402

from intelligence import loop  # noqa: E402
from trial_planner import TurnPlanner  # noqa: E402

DMA_DECLARATION = ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json"
TRADING_DIR = ROOT / "src/agent-adapters/trading"
FIXTURES = ROOT / "tests/fixtures/professional-intelligence/professionals"
ORIGINAL_DOCUMENT = support.synthetic_document
LABELS = {"dma": "ALPHA", "trading": "BRAVO", "tutor": "CHARLIE", "agriculture": "DELTA"}
SYNTHETIC = {"tutor", "agriculture"}
AWAITING = "awaiting E-A1: {} has no declaration with capabilities yet"


def _capabilities(document: Any) -> list[dict[str, Any]] | None:
    found = document.get("capabilities") if isinstance(document, Mapping) else None
    if isinstance(found, list) and found and all(isinstance(c, Mapping) and "capabilityId" in c for c in found):
        return [dict(c) for c in found]
    return None


def _declaration_in(directory: Path) -> tuple[Path, dict[str, Any]] | None:
    """The first JSON document of a directory that declares capabilities, with its path."""
    if not directory.is_dir():
        return None
    for path in sorted(directory.rglob("*.json")):
        try:
            document = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if _capabilities(document) is not None:
            return path, document
    return None


def _sources() -> dict[str, tuple[Path, dict[str, Any]] | None]:
    return {
        "dma": (DMA_DECLARATION, json.loads(DMA_DECLARATION.read_text(encoding="utf-8"))),
        "trading": _declaration_in(TRADING_DIR),
        "tutor": _declaration_in(FIXTURES / "tutor"),
        "agriculture": _declaration_in(FIXTURES / "agriculture"),
    }


def _document(label: str, source: Mapping[str, Any], name: str) -> dict[str, Any]:
    """The shared planner limits and texts with this professional's own capabilities; the declaration is the only thing that differs."""
    built = ORIGINAL_DOCUMENT(label)
    capabilities = _capabilities(source) or []
    built["agentType"] = str(source.get("agentType", name)).upper()
    built["capabilities"] = [
        {
            "skillVersion": "1.0.0",
            "skillId": str(item["capabilityId"]),
            "operation": str(item["capabilityId"]),
            "actions": ["PROPOSE"],
            "trialSafe": False,
            "requires": [],
            **copy.deepcopy(item),
        }
        for item in capabilities
    ]
    for item in built["capabilities"]:
        item["actions"] = sorted(set(item["actions"]) & set(built["actions"])) or ["PROPOSE"]
    return built


class RuleModel:
    """One scripted model for every professional: it proposes the last-sorted capability that may propose and needs nothing first."""

    def __init__(self, document: Mapping[str, Any]) -> None:
        usable = [c["capabilityId"] for c in document["capabilities"] if "PROPOSE" in c["actions"] and not c.get("requires")]
        self._choice = sorted(usable)[-1]
        self._agent = document["agentType"]

    def propose(self, context: Mapping[str, Any]) -> Mapping[str, Any] | None:
        assert self._choice in context["capabilities"]
        return v2(
            "PROPOSE",
            capabilityId=self._choice,
            purpose="prepare it",
            evidenceRefs=["e1"],
            reason=f"The next step is {self._choice} for {self._agent}.",
        )

    def repair(self, context: Mapping[str, Any], reasons: Sequence[str]) -> Mapping[str, Any] | None:
        return self.propose(context)


def _run(name: str, source: Mapping[str, Any], monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    label = LABELS[name]
    document = _document(label, source, name)
    tools = {str(c["operation"]): {"context.read": False} for c in document["capabilities"]}
    monkeypatch.setattr(support, "synthetic_document", lambda _label, built=document: copy.deepcopy(built))
    rig = Rig(label, model=RuleModel(document), tools=tools)
    result = rig.run()
    assert type(rig.planner) is TurnPlanner and rig.generation.texts == []
    record = result.records[0]
    return {
        "name": name,
        "engine": loop.build_employed_planner.__module__,
        "actions": result.actions,
        "capability": (record["capability"] or {}).get("capabilityId"),
        "skill": (record["capability"] or {}).get("skillId"),
        "refusals": record["gate"]["refusals"],
        "shown": " ".join(line["text"] for line in result.owner_lines if line.get("text")),
        "declared": sorted(c["capabilityId"] for c in document["capabilities"]),
    }


def test_the_dma_declaration_is_selected_by_the_common_loop(monkeypatch: pytest.MonkeyPatch) -> None:
    out = _run("dma", _sources()["dma"][1], monkeypatch)  # type: ignore[index]
    assert out["actions"] == ["PROPOSE"] and out["refusals"] == []
    assert out["capability"] == "PICTURE_CHECK" and out["skill"] == "MARKET_RESEARCH_AND_MATURITY"


def test_four_professionals_give_distinct_selections_and_outputs_on_one_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    sources = _sources()
    missing = [name for name, found in sources.items() if found is None]
    if missing:
        pytest.skip("; ".join(AWAITING.format(name) for name in missing))
    outputs = {name: _run(name, found[1], monkeypatch) for name, found in sources.items() if found is not None}
    assert {out["engine"] for out in outputs.values()} == {"intelligence.loop"}
    for out in outputs.values():
        assert out["actions"] == ["PROPOSE"] and out["refusals"] == [], out["name"]
    assert len({out["capability"] for out in outputs.values()}) == 4
    assert len({out["shown"] for out in outputs.values()}) == 4
    assert len({tuple(out["declared"]) for out in outputs.values()}) == 4
    # A selection belongs to its own professional: no chosen capability is declared by another.
    for name, out in outputs.items():
        assert all(out["capability"] not in other["declared"] for key, other in outputs.items() if key != name)


def test_the_tutor_and_agriculture_professionals_are_labelled_synthetic() -> None:
    for name in sorted(SYNTHETIC):
        found = _declaration_in(FIXTURES / name)
        if found is None:
            pytest.skip(AWAITING.format(name))
        text = found[0].read_text(encoding="utf-8").lower()
        assert "synthetic" in text, f"{name} fixture is not labelled synthetic"
        assert FIXTURES in found[0].parents
