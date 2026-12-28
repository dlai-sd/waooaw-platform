# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P2.2 (WC229-R011; CS-P22-01, CS-P22-02) -- STRUCTURAL BINDING ONLY
"""Authored with the implementation; executed in the consolidated verification phase.

These tests show structure, not competency: a screenplay is a closed text payload that cannot carry a rendered-video artifact, and it is approved as an item version whose artifact
digest the existing approval binding (P3.1) covers, so an edit after approval invalidates it. Whether a screenplay is a good one is a judged obligation, not shown here."""

from __future__ import annotations

import json
from pathlib import Path

CONTRACTS = Path(__file__).resolve().parents[1] / "contracts" / "proposal-payloads"


def _schema(name: str) -> dict:
    return json.loads((CONTRACTS / f"{name}.schema.json").read_text(encoding="utf-8"))


def test_the_text_screenplay_is_a_closed_text_payload_with_no_rendered_media_field() -> None:
    story = _schema("STORY")
    assert story["additionalProperties"] is False  # nothing outside the declared fields can be added, so no rendered-video artifact rides along
    assert not [name for name in story["properties"] if any(word in name.lower() for word in ("videoUrl".lower(), "assetref", "renderedvideo", "mediaurl"))]
    assert story["properties"]["type"]["const"] == "STORY"


def test_every_shot_names_who_films_it_so_no_shot_claims_a_production_that_does_not_exist() -> None:
    shot = _schema("STORY")["properties"]["shotList"]["items"]
    assert "ownerFilms" in shot["required"]


def test_a_screenplay_without_a_video_vendor_declares_itself_not_checked_by_a_native_speaker_and_carries_its_limitations() -> None:
    story = _schema("STORY")
    assert {"limitations", "languageCheck", "modelUsed"} <= set(story["required"])
