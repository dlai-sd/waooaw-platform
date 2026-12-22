# Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md §4 SD-5, §5.5
# Constitutional basis: C-049, C-059
import copy
import json
from decimal import Decimal

import pytest
from conftest import CATALOGUE, build_snapshot_file
from professional_evaluation import snapshot as snap
from professional_evaluation.snapshot import SnapshotInvalid, load_snapshot

STEPS = [
    {"type": "*", "key": "runs_per_scenario", "language": "*", "action": "SET", "new": 4, "old": 5},
    {"type": "beauty", "key": "scenario_pass_share", "language": "*", "action": "SET", "new": 95, "old": 90},
    {"type": "beauty", "key": "turn_cost_paise_mean", "language": "mr", "action": "SET", "new": 55, "old": 40},
    {"type": "beauty", "key": "scenario_pass_share", "language": "*", "action": "ACCEPT", "new": 95, "old": 95},
]


def edit(path, change):
    raw = json.loads(path.read_text(encoding="utf-8"))
    change(raw)
    path.write_text(json.dumps(raw), encoding="utf-8")


def test_values_resolve_language_then_type_then_default_then_the_catalogue(tmp_path):
    loaded = load_snapshot(build_snapshot_file(tmp_path, STEPS), CATALOGUE)
    assert loaded.value("beauty", "turn_cost_paise_mean", "mr") == Decimal(55)
    assert loaded.value("beauty", "turn_cost_paise_mean", "en") == Decimal(40)
    assert loaded.value("beauty", "scenario_pass_share") == Decimal(95)
    assert loaded.value("dental", "scenario_pass_share") == Decimal(90)
    assert loaded.value("dental", "runs_per_scenario") == Decimal(4) and loaded.set_version == 4


def test_a_missing_file_or_catalogue_is_refused(tmp_path):
    with pytest.raises(SnapshotInvalid):
        load_snapshot(tmp_path / "absent.json", CATALOGUE)


def test_an_altered_value_is_refused_even_with_a_recomputed_digest(tmp_path):
    path = build_snapshot_file(tmp_path, STEPS)

    def tamper(raw):
        raw["values"][0]["value"] = 3.0
        raw["digest"] = snap.snapshot_digest(raw)

    edit(path, tamper)
    with pytest.raises(SnapshotInvalid, match="does not follow from the events"):
        load_snapshot(path, CATALOGUE)


def test_a_changed_event_is_refused_even_when_its_row_hash_is_recomputed_alone(tmp_path):
    path = build_snapshot_file(tmp_path, STEPS)

    def tamper(raw):
        raw["events"][1]["newValue"] = 80
        raw["events"][1]["rowHash"] = snap.row_hash(raw["events"][1]["prevHash"], raw["events"][1])

    edit(path, tamper)
    with pytest.raises(SnapshotInvalid, match="prevHash"):
        load_snapshot(path, CATALOGUE)


def test_a_removed_event_is_refused(tmp_path):
    path = build_snapshot_file(tmp_path, STEPS)
    edit(path, lambda raw: raw["events"].pop(1))
    with pytest.raises(SnapshotInvalid, match="prevHash"):
        load_snapshot(path, CATALOGUE)


def test_a_truncated_tail_is_refused_by_the_chain_head(tmp_path):
    path = build_snapshot_file(tmp_path, STEPS)
    edit(path, lambda raw: raw["events"].pop())
    with pytest.raises(SnapshotInvalid, match="chainHead"):
        load_snapshot(path, CATALOGUE)


def test_a_wrong_anchor_or_digest_or_catalogue_is_refused(tmp_path):
    path = build_snapshot_file(tmp_path, STEPS)
    original = path.read_text(encoding="utf-8")
    edit(path, lambda raw: raw.update(digest="0" * 64))
    with pytest.raises(SnapshotInvalid, match="digest"):
        load_snapshot(path, CATALOGUE)
    path.write_text(original, encoding="utf-8")
    edit(path, lambda raw: raw.update(catalogueDigest="1" * 64))
    with pytest.raises(SnapshotInvalid, match="catalogue"):
        load_snapshot(path, CATALOGUE)


def test_the_verification_receipt_must_know_the_snapshot(tmp_path):
    path = build_snapshot_file(tmp_path, STEPS)
    head = json.loads(path.read_text(encoding="utf-8"))["chainHead"]
    good, unknown, wrong = (tmp_path / name for name in ("good.json", "unknown.json", "wrong.json"))
    good.write_text(json.dumps({"known": True, "setVersion": 4, "chainHead": head}), encoding="utf-8")
    unknown.write_text(json.dumps({"known": False, "setVersion": 4, "chainHead": head}), encoding="utf-8")
    wrong.write_text(json.dumps({"known": True, "setVersion": 4, "chainHead": "0" * 64}), encoding="utf-8")
    assert load_snapshot(path, CATALOGUE, good).set_version == 4
    for receipt in (unknown, wrong):
        with pytest.raises(SnapshotInvalid, match="does not know"):
            load_snapshot(path, CATALOGUE, receipt)


def test_a_clear_event_returns_a_value_to_the_catalogue_initial(tmp_path):
    steps = [
        {"type": "beauty", "key": "scenario_pass_share", "language": "*", "action": "SET", "new": 95, "old": 90},
        {"type": "beauty", "key": "scenario_pass_share", "language": "*", "action": "CLEAR", "new": None, "old": 95},
    ]
    assert load_snapshot(build_snapshot_file(tmp_path, steps), CATALOGUE).value("beauty", "scenario_pass_share") == Decimal(90)


def test_the_canonical_vectors_are_fixed_so_the_business_platform_can_pin_the_same_bytes():
    event = {
        "eventId": "00000000-0000-0000-0000-000000000001",
        "requestId": "10000000-0000-0000-0000-000000000001",
        "professionalTypeId": "*",
        "thresholdKey": "runs_per_scenario",
        "language": "*",
        "action": "SET",
        "oldValue": 5.0,
        "newValue": 3,
        "setVersion": 1,
        "changedBy": "founder-1",
        "reason": "tuning",
        "loosening": True,
    }
    assert snap.canonical_number(5.0) == "5" and snap.canonical_number("0.80") == "0.8" and snap.canonical_number(None) == ""
    line = snap.event_line(event)
    assert line == (
        "00000000-0000-0000-0000-000000000001|10000000-0000-0000-0000-000000000001|*|runs_per_scenario|*|SET|5|3|1|founder-1|"
        + snap.sha256_hex("tuning")
        + "|true"
    )
    assert snap.row_hash("", copy.deepcopy(event)) == snap.sha256_hex(line)
