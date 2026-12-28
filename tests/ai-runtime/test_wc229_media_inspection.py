# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P2.3 (CT-M02, WC229-T-EARLY-08)
# Constitutional basis: C-023, C-058, C-063
"""A rendered creative is checked exactly against the approved copy; no reader means unverified, never passed."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src" / "ai-runtime"))
from media import inspection as ins

COPY = ["Diwali offer", "Flat 20% off on cleaning", "Book: 98765 43210"]
ASSET = "sha256:" + "a" * 64


class Reader:
    def __init__(self, lines):
        self.lines = lines

    def read(self, asset_digest):
        assert asset_digest == ASSET
        return self.lines


class Broken:
    def read(self, asset_digest):
        raise RuntimeError("reader down")


def test_every_approved_line_and_nothing_else_passes_and_releases():
    verdict = ins.inspect_text(
        COPY, ASSET, Reader(["Book: 98765 43210", "Diwali offer", "Flat 20% off on cleaning"]), reader_name="ocr-1"
    )
    assert (verdict.verdict, verdict.artifact_decision, verdict.invalidates_approval) == (ins.PASSED, ins.RELEASE, False)


def test_only_unicode_form_and_white_space_are_ignored():
    assert (
        ins.inspect_text(COPY, ASSET, Reader(["Diwali   offer", "Flat 20% off on  cleaning", "Book:\t98765 43210"])).verdict
        == ins.PASSED
    )


def test_a_changed_price_or_digit_fails_exactly_withholds_and_invalidates_the_approval():
    verdict = ins.inspect_text(COPY, ASSET, Reader(["Diwali offer", "Flat 50% off on cleaning", "Book: 98765 43210"]))
    assert verdict.verdict == ins.FAILED and verdict.artifact_decision == ins.WITHHOLD and verdict.invalidates_approval is True
    assert ins.TEXT_DIFFERS in verdict.reasons and (verdict.missing_lines, verdict.unapproved_lines) == (1, 1)


def test_missing_text_and_added_text_each_fail():
    missing = ins.inspect_text(COPY, ASSET, Reader(["Diwali offer"]))
    assert missing.reasons == (ins.TEXT_MISSING,) and missing.missing_lines == 2
    added = ins.inspect_text(COPY, ASSET, Reader([*COPY, "Free gift worth Rs 5000"]))
    assert added.verdict == ins.FAILED and added.reasons == (ins.TEXT_ADDED,)


def test_no_reader_or_a_failed_reader_is_unverified_and_asks_for_a_human_not_a_pass():
    for reader, code in ((None, ins.NO_READER), (Broken(), ins.READER_FAILED), (Reader(None), ins.READER_FAILED)):
        verdict = ins.inspect_text(COPY, ASSET, reader)
        assert (verdict.verdict, verdict.artifact_decision, verdict.reasons) == (ins.UNVERIFIED, ins.HUMAN_REVIEW, (code,))
        assert verdict.invalidates_approval is False


def test_a_render_with_no_approved_copy_is_withheld():
    verdict = ins.inspect_text(["  "], ASSET, Reader(["anything"]))
    assert verdict.verdict == ins.FAILED and verdict.invalidates_approval is True


def test_the_kept_record_holds_digests_and_counts_never_text():
    record = ins.inspect_text(COPY, ASSET, Reader(["Diwali offer", "SECRET RECOVERED TEXT"])).record()
    assert "SECRET" not in str(record) and "Diwali" not in str(record)
    assert record["approvedCopyDigest"] == ins.copy_digest(COPY) and record["approvedLines"] == 3


def test_the_consequence_for_the_approval_follows_the_verdict():
    digest = ins.copy_digest(COPY)
    passed = ins.applies_to_approval(ins.inspect_text(COPY, ASSET, Reader(list(COPY))), "ap-1", {"ap-1": digest})
    assert passed == {"approvedDigest": "ap-1", "approvalState": "STANDS", "release": True}
    failed = ins.applies_to_approval(ins.inspect_text(COPY, ASSET, Reader(["x"])), "ap-1", {"ap-1": digest})
    assert failed["approvalState"] == "INVALIDATED" and failed["release"] is False
    held = ins.applies_to_approval(ins.inspect_text(COPY, ASSET, None), "ap-1", {"ap-1": digest})
    assert held["approvalState"] == "HELD" and held["release"] is False
    assert ins.applies_to_approval(ins.inspect_text(COPY, ASSET, Reader(list(COPY))), "ap-1", {})["release"] is False


# The same inspection inside the media job (ports on fakes).
sys.path.insert(0, str(Path(__file__).parent))
from wc218_media_support import BRIEF, RESERVED, build, request  # noqa: E402

from media import models as m  # noqa: E402


class BytesReader:
    def __init__(self, lines):
        self.lines = lines
        self.seen = []

    def read(self, data):
        self.seen.append(len(data))
        return self.lines


async def test_a_picture_whose_text_differs_is_withheld_not_charged_and_stores_nothing():
    rig = build(approved={BRIEF}, text_reader=BytesReader(["Flat 50% off on cleaning"]))

    result = await rig.service.render(request(approved_text=tuple(COPY)), RESERVED)

    assert result["state"] == "FAILED" and result["errorCode"] == m.TEXT_MISMATCH
    assert result["assets"] == [] and rig.blobs.blobs == {} and rig.meter.settled == []


async def test_a_picture_whose_text_matches_is_released_with_the_verdict_on_the_job_and_the_proof():
    rig = build(approved={BRIEF}, text_reader=BytesReader(list(COPY)))

    result = await rig.service.render(request(approved_text=tuple(COPY)), RESERVED)

    assert result["state"] == "READY" and result["textInspection"] == "PASSED" and "humanReviewRequired" not in result
    assert rig.proof.records[0]["textInspection"] == "PASSED"


async def test_without_a_text_reader_approved_text_is_unverified_and_a_human_review_is_requested():
    rig = build(approved={BRIEF})

    result = await rig.service.render(request(approved_text=tuple(COPY)), RESERVED)

    assert result["state"] == "READY" and result["textInspection"] == "UNVERIFIED" and result["humanReviewRequired"] is True
    assert rig.proof.records[0]["textInspection"] == "UNVERIFIED"


async def test_a_brief_with_no_approved_text_is_not_inspected_and_says_nothing_about_text():
    rig = build(approved={BRIEF}, text_reader=BytesReader(["anything"]))

    result = await rig.service.render(request(), RESERVED)

    assert result["state"] == "READY" and "textInspection" not in result and rig.proof.records[0].get("textInspection") is None


def test_the_approved_text_of_a_tool_call_is_bounded_lines_of_short_text():
    parsed = m._approved_text(["ok", "", 5, "x" * 301, *["l"] * 30])
    assert parsed[0] == "ok" and len(parsed) == 17  # first 20 entries only; empty, non-text and over-long ones dropped
    assert m._approved_text("not a list") == ()
