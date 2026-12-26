# Implements: work-contracts/WC-228-dma-intelligence-engineering.md Amendment 3, activity E1c (Founder direction 2026-12-26: single expertise id)
"""A single expertise id written as a bare string is the same request as a one-item list. Admission, validation, retrieval and expenditure stay as they
were: an id that is not on the catalogue, is already loaded, or is not text names nothing, and a second reasoning call is made only when something was
retrieved. The five requests the reasoner made in E1b (all bare strings, all ignored then) are replayed offline."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from intelligence.employed_model_port import MAXIMUM_EXPERTISE_REQUESTS, requested_expertise
from intelligence.skill_expertise import ExpertiseIndex
from professional_evaluation.sealed_runner import parse_decision
from test_wc228_expertise import PARAPHRASE, WAIT, ids, run_turn

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
E1B = ROOT / "validation/evidence/wave1/results/logs/wc228-e1b-expertise.jsonl"
DRAFT = ["DRAFT_NOT_REVIEWED"]


@pytest.mark.parametrize(
    "raw,expected",
    [
        (["LISTINGS_AND_CITATIONS"], ["LISTINGS_AND_CITATIONS"]),
        ("LISTINGS_AND_CITATIONS", ["LISTINGS_AND_CITATIONS"]),  # the slip: one id as a bare string
        ("  LISTINGS_AND_CITATIONS ", ["LISTINGS_AND_CITATIONS"]),
        (
            ["WEBSITE_DEVELOPMENT", "PAID_MEDIA_MANAGEMENT"],
            ["WEBSITE_DEVELOPMENT", "PAID_MEDIA_MANAGEMENT"],
        ),  # several ids still work, in order
        (["A_SKILL", "A_SKILL"], ["A_SKILL"]),  # naming one twice asks once
        (
            ["TELEPORTATION"],
            ["TELEPORTATION"],
        ),  # unknown ids pass through: the loader, not the parser, decides what is consultable
        ([1, None, "OK", {"x": 1}, ""], ["OK"]),
        ("", []),
        ("   ", []),
        (None, []),
        (5, []),
        ({"skillId": "LISTINGS_AND_CITATIONS"}, []),  # an object is not a list of ids and is not guessed at
        ([["NESTED"]], []),
    ],
)
def test_the_request_for_expertise_is_read_as_a_list_of_ids(raw: Any, expected: list[str]) -> None:
    assert requested_expertise(raw) == expected


def test_the_number_of_ids_in_one_request_stays_bounded() -> None:
    assert len(requested_expertise([f"S{n}" for n in range(50)])) == MAXIMUM_EXPERTISE_REQUESTS


def _asks(value: Any):  # type: ignore[no-untyped-def]
    def respond(request: dict[str, Any], number: int) -> dict[str, Any]:
        return {**WAIT, "needsExpertise": value} if number == 1 else {**WAIT}

    return respond


def test_a_single_id_is_retrieved_and_reaches_the_second_request_of_the_same_turn(tmp_path: Path) -> None:
    seen, gate, reply, _subject = run_turn(tmp_path, _asks("WEBSITE_DEVELOPMENT"), owner_says=PARAPHRASE)

    assert len(seen) == 2 and "WEBSITE_DEVELOPMENT" not in ids(seen[0]) and "WEBSITE_DEVELOPMENT" in ids(seen[1])
    assert "WEBSITE_DEVELOPMENT" not in ids(seen[1], "expertiseAvailable")  # it is no longer on offer once loaded
    assert reply["fallback"] is None and gate["gate"]["verdict"] == "ACCEPTED"


def test_a_list_of_several_ids_still_loads_all_of_them(tmp_path: Path) -> None:
    seen, _gate, _reply, _subject = run_turn(
        tmp_path, _asks(["WEBSITE_DEVELOPMENT", "LOCAL_LEAD_SOURCES"]), owner_says=PARAPHRASE
    )

    assert len(seen) == 2 and {"WEBSITE_DEVELOPMENT", "LOCAL_LEAD_SOURCES"} <= set(ids(seen[1]))


@pytest.mark.parametrize(
    "value", ["TELEPORTATION", ["TELEPORTATION", "NOT_A_SKILL"], 7, {"id": "WEBSITE_DEVELOPMENT"}, "", [None]]
)
def test_an_unknown_or_malformed_request_retrieves_nothing_and_costs_no_second_call(tmp_path: Path, value: Any) -> None:
    seen, gate, reply, _subject = run_turn(tmp_path, _asks(value), owner_says=PARAPHRASE)

    assert len(seen) == 1 and "expertise" not in seen[0]
    assert reply["fallback"] is None and gate["gate"]["verdict"] == "ACCEPTED"


def test_a_single_id_for_a_skill_already_loaded_is_not_asked_for_again(tmp_path: Path) -> None:
    seen, _gate, _reply, _subject = run_turn(tmp_path, _asks("WEBSITE_DEVELOPMENT"), owner_says="My website is slow.")

    assert len(seen) == 1 and ids(seen[0]) == ["WEBSITE_DEVELOPMENT"]


def test_the_switch_off_still_ignores_a_single_id(tmp_path: Path) -> None:
    seen, _gate, _reply, _subject = run_turn(tmp_path, _asks("WEBSITE_DEVELOPMENT"), owner_says=PARAPHRASE, expertise=False)

    assert len(seen) == 1 and "expertise" not in seen[0]


# ---- the five requests the reasoner made in E1b, replayed ------------------------------------------------------------------------------------------
def _recorded_requests() -> list[tuple[str, int, int, Any]]:
    found = []
    for line in E1B.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row.get("rowType") != "conversation":
            continue
        for number, turn in enumerate(row["turns"], 1):
            for call in turn["modelCalls"]:
                if call.get("kind") == "reasoning":
                    value = (parse_decision(call.get("rawFull", call.get("answer", ""))) or {}).get("needsExpertise")
                    if value:
                        found.append((row["scenarioId"], row["seed"], number, value))
    return found


def test_the_recorded_e1b_requests_were_bare_strings_and_are_now_honoured_by_the_platform() -> None:
    recorded = _recorded_requests()
    conversations = {(scenario, seed) for scenario, seed, _turn, _value in recorded}
    index = ExpertiseIndex.from_directory(CONTRACTS / "skill-expertise.v1.json", CONTRACTS / "prompt-layers")
    skills = [{"skillId": skill, "line": "x", "execution": "RECOMMEND_ONLY", "needs": []} for skill in sorted(index.assets)]

    assert len(conversations) == 5 and all(
        isinstance(value, str) for *_head, value in recorded
    )  # E1b: ignored, since only a list was read
    for scenario, seed, turn, value in recorded:
        asked = requested_expertise(value)
        supplied = [item.skill_id for item in index.fetch(asked, skills, DRAFT, [])]
        assert asked and supplied == asked, (scenario, seed, turn, value)
