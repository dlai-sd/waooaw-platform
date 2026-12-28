# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.7, P1.8 (an employed turn can be started by an observation, result, event or evidence: the same loop, no second engine)
# Constitutional basis: C-049, C-059
"""The employed loop started by a trigger instead of an owner turn: the same run, governance and reservation; the planner records that an agent, not the owner, started it and what
triggered it; and no conversational line reaches the owner (what the professional concludes goes through proposals for approval or the platform's governed notices)."""

from __future__ import annotations

import sys
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_wc225_dispatch_loop import NOW, reservation, runtime, runtime_body, v2

from intelligence.employed_runtime import EmployedOutcome


def test_an_observation_triggered_turn_runs_the_same_loop_records_who_started_it_and_says_nothing_to_the_owner() -> None:
    proposal = v2("PROPOSE", capabilityId="ALPHA_DRAFT", purpose="prepare it", text="We offer check-ups. Open 10 to 7.")
    built, _generation, _mint, _policy = runtime(proposals=[proposal])

    outcome = built.run(runtime_body(), reservation(), uuid.uuid4(), NOW, trigger=("OBSERVATION_RESULT", "obs-7784f8bb"))

    assert isinstance(outcome, EmployedOutcome) and outcome.lines == ()
    assert outcome.result.started_by == "AGENT"
    assert outcome.turn_records and all(
        r["trigger"] == {"kind": "OBSERVATION_RESULT", "ref": "obs-7784f8bb"} for r in outcome.turn_records if "trigger" in r
    )
    assert 0 < outcome.spent_paise <= 500


def test_an_unknown_trigger_kind_is_refused_before_anything_is_asked() -> None:
    built, _generation, mint, _policy = runtime(proposals=[v2("WAIT")])
    with pytest.raises(ValueError, match="EMPLOYED_WAKE_KIND_INVALID"):
        built.run(runtime_body(), reservation(), uuid.uuid4(), NOW, trigger=("OWNER_TURN", "x1234567"))
    assert mint.bodies == []
