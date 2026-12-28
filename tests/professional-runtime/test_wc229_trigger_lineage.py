import pytest

from intelligence.trigger_lineage import follow_on_decision, trigger_identity

A = {"kind": "OBSERVATION_RESULT", "ref": "obs-0001"}
B = {"kind": "BUSINESS_EVENT", "ref": "evt-0002"}


def test_identity_ignores_order_and_repeats_and_changes_with_content() -> None:
    assert trigger_identity("rel-1", [A, B]) == trigger_identity("rel-1", [B, A, A])
    assert trigger_identity("rel-1", [A]) != trigger_identity("rel-1", [A, B])
    assert trigger_identity("rel-1", [A]) != trigger_identity("rel-2", [A])
    with pytest.raises(ValueError, match="TRIGGER_IDENTITY_INVALID"):
        trigger_identity("rel-1", [{"kind": "OWNER_MESSAGE", "ref": "m-0001"}])


def test_follow_on_needs_new_evidence_and_respects_the_safety_ceiling() -> None:
    assert follow_on_decision(["obs-0001"], 1, ["obs-0001"], 5)["code"] == "LINEAGE_NO_NEW_EVIDENCE"
    stage = follow_on_decision(["obs-0001"], 1, ["obs-0001", "res-0003"], 5)
    assert stage == {"accepted": True, "code": "LINEAGE_ACCEPTED", "stage": 2, "freshRefs": ["res-0003"]}
    ceiling = follow_on_decision(["obs-0001"], 5, ["res-0004"], 5)
    assert ceiling["accepted"] is False and ceiling["escalate"] is True


def test_identity_equals_the_shared_cross_core_fixture() -> None:
    import json
    from pathlib import Path

    fixture = json.loads((Path(__file__).resolve().parents[1] / "fixtures/wc229/trigger-identity.json").read_text())
    assert trigger_identity(fixture["relationshipId"], fixture["records"]) == fixture["identity"]
