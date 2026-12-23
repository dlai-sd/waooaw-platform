# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-31
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-31: the gate refuses a `learnedFrom` citation of an id that is not in the request; the record keeps only verified citations."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, str(Path(__file__).parent))

from wc225_e_support import ERig, cited_by, propose
from wc225_support import NOW

from intelligence.continuity import read_continuity
from intelligence.learning import (
    CORRECTION_PREFIX,
    LEARNED_FROM_UNKNOWN,
    citable_ids,
    learned_from_check,
    verified_citations,
)
from intelligence.reasoning_contract import TurnInputs
from intelligence.turn_record import build_binding, build_turn_record

LESSONS = ({"lessonId": "lesson-1", "line": "Short posts worked.", "skill": "ALPHA_SKILL", "evidenceRef": "ledger:rec-1"},)
OWNER_SAID = "Please help me with this week."


def citing(*ids: str) -> Any:
    def decide(request: dict[str, Any]) -> dict[str, Any]:
        # A repair is asked with the refusal in the request; the model then drops the citation it could not support.
        if LEARNED_FROM_UNKNOWN in request["policyContext"]["notes"]:
            return propose("ALPHA_DRAFT")
        return propose("ALPHA_DRAFT", learnedFrom=list(ids))

    return decide


def test_a_citation_of_an_id_that_is_not_in_the_request_is_refused_and_repaired() -> None:
    rig = ERig(citing("lesson-404"), inputs=TurnInputs(owner_said=OWNER_SAID, lessons=LESSONS))
    result = rig.run()
    record = result.records[0]
    assert LEARNED_FROM_UNKNOWN in record["gate"]["refusals"] and record["gate"]["repairs"] == 1
    assert cited_by(result) == [] and result.actions == ["PROPOSE"]


def test_a_citation_of_an_id_in_the_request_is_accepted_and_recorded() -> None:
    rig = ERig(citing("lesson-1"), inputs=TurnInputs(owner_said=OWNER_SAID, lessons=LESSONS))
    result = rig.run()
    assert result.records[0]["gate"]["refusals"] == [] and cited_by(result) == ["lesson-1"]
    built = build_turn_record(result.records[0], binding=build_binding(), learned_from=cited_by(result))
    assert built["learnedFrom"] == ["lesson-1"]


def test_with_no_lessons_in_the_request_every_citation_is_refused() -> None:
    result = ERig(citing("lesson-1")).run()
    assert LEARNED_FROM_UNKNOWN in result.refused_reasons and cited_by(result) == []


def test_a_correction_is_cited_by_its_key_and_only_when_it_was_sent() -> None:
    memory = read_continuity(
        {
            "facts": [
                {"title": "preferred_channel", "provenance": "SAID", "value": "email", "observedAt": "2026-12-01T09:00:00Z"},
                {"title": "preferred_channel", "provenance": "OWNER", "value": "whatsapp", "observedAt": "2026-12-10T09:00:00Z"},
            ]
        },
        now=NOW,
    )
    inputs = memory.apply(TurnInputs(owner_said=OWNER_SAID))
    assert citable_ids(inputs.lessons, inputs.corrections) == frozenset({CORRECTION_PREFIX + "preferred_channel"})
    assert cited_by(ERig(citing("correction:preferred_channel"), inputs=inputs).run()) == ["correction:preferred_channel"]
    assert cited_by(ERig(citing("correction:weekly_budget"), inputs=inputs).run()) == []


def test_the_check_and_the_record_agree_on_what_counts() -> None:
    known = citable_ids(LESSONS, [])
    check = learned_from_check(lambda: known)
    assert check(SimpleNamespace(learned_from=("lesson-1",))) == [] and check(SimpleNamespace(learned_from=())) == []
    assert check(SimpleNamespace(learned_from=("lesson-1", "x"))) == [LEARNED_FROM_UNKNOWN]
    assert verified_citations(["lesson-1", "x"], known) == ["lesson-1"]
