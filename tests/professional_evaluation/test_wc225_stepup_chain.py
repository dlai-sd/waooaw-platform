# Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §5.3, §5.5
# Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R018
# Constitutional basis: C-049, C-059
"""The snapshot replay accepts old (version 1) and new (step-up, version 2) chains and a mix of both."""

import json
from decimal import Decimal

import pytest
from conftest import CATALOGUE, build_snapshot_file
from professional_evaluation import snapshot as snap
from professional_evaluation.snapshot import SnapshotInvalid, load_snapshot

STEPS = [
    {"type": "*", "key": "runs_per_scenario", "language": "*", "action": "SET", "new": 4, "old": 5},
    {"type": "beauty", "key": "scenario_pass_share", "language": "*", "action": "SET", "new": 95, "old": 90},
    {"type": "beauty", "key": "scenario_pass_share", "language": "*", "action": "ACCEPT", "new": 95, "old": 95},
]
STEP_UP_REF = "stepup-0123456789abcdef0123456789abcdef"
STEP_UP_AT = "2026-12-22T08:59:00+00:00"


def rechain(path, step_up_from: int):
    """Give every event from the index on step-up evidence and rebuild the chain, the head and the digest."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    previous = ""
    for index, event in enumerate(raw["events"]):
        if index >= step_up_from:
            event["stepUpRef"], event["stepUpAt"] = STEP_UP_REF, STEP_UP_AT
        event["prevHash"] = previous
        event["rowHash"] = snap.row_hash(previous, event)
        previous = event["rowHash"]
    raw["chainHead"] = previous
    raw["digest"] = snap.snapshot_digest(raw)
    path.write_text(json.dumps(raw), encoding="utf-8")
    return raw


def test_the_version_two_line_appends_the_step_up_and_version_one_is_unchanged():
    event = {
        "eventId": "00000000-0000-0000-0000-000000000001",
        "requestId": "10000000-0000-0000-0000-000000000001",
        "professionalTypeId": "*",
        "thresholdKey": "runs_per_scenario",
        "language": "*",
        "action": "SET",
        "oldValue": 5,
        "newValue": 3,
        "setVersion": 1,
        "changedBy": "founder-1",
        "reason": "tuning",
        "loosening": True,
    }
    legacy = snap.event_line(event)
    assert legacy.endswith("|true") and "stepup" not in legacy
    stepped = snap.event_line({**event, "stepUpRef": "stepup-abc12345", "stepUpAt": STEP_UP_AT})
    epoch = 1797929940
    assert stepped == f"{legacy}|stepup|stepup-abc12345|{epoch}"
    assert snap.event_line({**event, "stepUpRef": "stepup-abc12345", "stepUpAt": "2026-12-22T08:59:00Z"}) == stepped


def test_a_chain_of_old_events_still_replays(tmp_path):
    path = build_snapshot_file(tmp_path, STEPS)
    assert load_snapshot(path, CATALOGUE).value("beauty", "scenario_pass_share") == Decimal(95)


@pytest.mark.parametrize("first_with_step_up", [0, 1])
def test_new_and_mixed_chains_replay(tmp_path, first_with_step_up):
    path = build_snapshot_file(tmp_path, STEPS)
    rechain(path, first_with_step_up)
    loaded = load_snapshot(path, CATALOGUE)
    assert loaded.set_version == 3 and loaded.value("beauty", "scenario_pass_share") == Decimal(95)


def test_an_altered_or_removed_step_up_reference_is_refused(tmp_path):
    path = build_snapshot_file(tmp_path, STEPS)
    rechain(path, 0)
    raw = json.loads(path.read_text(encoding="utf-8"))

    raw["events"][1]["stepUpRef"] = "stepup-altered0001"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(SnapshotInvalid, match="rowHash"):
        load_snapshot(path, CATALOGUE)

    del raw["events"][1]["stepUpRef"], raw["events"][1]["stepUpAt"]
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(SnapshotInvalid, match="rowHash"):
        load_snapshot(path, CATALOGUE)

    raw["events"][1]["stepUpRef"], raw["events"][1]["stepUpAt"] = STEP_UP_REF, "2026-12-22T09:30:00+00:00"
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(SnapshotInvalid, match="rowHash"):
        load_snapshot(path, CATALOGUE)
