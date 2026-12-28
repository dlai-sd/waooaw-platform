# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P2.4, P2.6 (WC229-R013, R044; CS-P26-01, EM1-P2.6-1, EM1-P2.6-2)
"""Authored with the implementation; executed in the consolidated verification phase."""

from __future__ import annotations

import json

import pytest

from media import targets


def test_every_declared_target_has_lifecycle_formats_admission_requirement_phase_and_costing() -> None:
    kinds = {row["kind"] for row in targets.load()}
    assert {"carousel", "short_video", "voice", "avatar", "print"} <= kinds


def test_a_target_missing_a_required_field_fails_the_check(tmp_path) -> None:
    broken = tmp_path / "t.json"
    broken.write_text(
        json.dumps(
            {
                "targets": [
                    {
                        "kind": "x",
                        "phase": 1,
                        "lifecycle": [],
                        "formats": ["a"],
                        "admissionRequirement": "r",
                        "executor": None,
                        "costing": "UNKNOWN",
                    }
                ]
            }
        )
    )
    with pytest.raises(targets.MediaTargetError, match="lifecycle"):
        targets.load(broken)


def test_a_target_is_dormant_until_its_executor_is_registered_and_a_false_claim_is_refused() -> None:
    rows = {row["kind"]: row for row in targets.load()}
    assert targets.state_of(rows["short_video"], {"image"}) == targets.DORMANT
    assert targets.state_of(rows["image"], {"image"}) == targets.IMPLEMENTED
    assert targets.state_of(rows["image"], set()) == targets.DORMANT
    with pytest.raises(targets.MediaTargetError):
        targets.refuse_unfounded_claim(rows["avatar"], targets.IMPLEMENTED, {"image"})


def test_a_video_request_with_an_image_only_provider_is_disclosed_as_dormant_with_what_exists() -> None:
    said = targets.disclosure("short_video", {"image"})
    assert said["state"] == targets.DORMANT and "image" in said["available"] and said["costing"] == "UNKNOWN"
    assert "vendor" in said["needs"]
    assert targets.disclosure("hologram", {"image"})["state"] == "UNKNOWN"


def test_the_catalogue_disclosure_is_generated_from_the_media_targets_so_the_two_cannot_disagree() -> None:
    """The media targets are the one authoritative source; the Business Platform catalogue projection block is derived from it (wc229_capability_availability.py --check)."""
    import json
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
    from professional_evaluation import wc229_capability_availability as generated

    projection = json.loads(generated.PROJECTION.read_text(encoding="utf-8"))
    assert projection["capabilityAvailability"] == generated.derived()
