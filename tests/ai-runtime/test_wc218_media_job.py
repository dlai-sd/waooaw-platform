# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §11 (WC218-R003 to R015, R019 to R022, R024, R025, R027, R029)
# Constitutional basis: C-058, C-061, C-062
"""The media job on fakes: refusals before spend, the ladder, labelling, the scan, the proof, the store and the charge."""

from __future__ import annotations

import hashlib
import json
import logging
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from wc218_media_support import (
    BRIEF,
    CONSENT,
    DIGEST,
    PREVIEW,
    REGISTRY,
    RELATIONSHIP,
    RESERVED,
    SKETCH,
    TENANT,
    build,
    request,
)

from media import jpeg
from media import models as m
from media.job_service import MediaJobService
from media.output import check_output
from media.proof import InMemoryProofStore
from media.rules import OutputRules
from media.safety import BLOCKED, UNAVAILABLE, FakeScanner, ScanVerdict
from media.store import AIR_WRITER, StoreCaller
from media.vendors.fake import FakeVendor


async def test_wc218_r003_a_retired_or_unknown_model_is_vendor_not_enabled_before_any_spend() -> None:
    retired = {
        "version": "t",
        "rows": [{**REGISTRY["rows"][0], "retiresOn": "2026-12-01"}],
    }
    rig = build(registry=retired, approved={BRIEF})
    result = await rig.service.render(request(), RESERVED)
    assert result["state"] == "REFUSED" and result["errorCode"] == m.VENDOR_NOT_ENABLED
    assert rig.vendor.calls == 0 and rig.scanner.calls == [] and rig.meter.settled == []
    unknown = build(registry={"version": "t", "rows": []})
    assert (await unknown.service.render(request(), RESERVED))["errorCode"] == m.VENDOR_NOT_ENABLED
    assert (await build(images_enabled=False).service.estimate(request()))["errorCode"] == m.VENDOR_NOT_ENABLED
    assert (await build(adapters={}).service.estimate(request()))["errorCode"] == m.VENDOR_NOT_ENABLED
    # a model that has not reached its retirement date still resolves
    fresh = build(registry={"version": "t", "rows": [{**REGISTRY["rows"][0], "retiresOn": "2027-03-15"}]})
    assert (await fresh.service.estimate(request()))["state"] == "ESTIMATED"


async def test_wc218_r004_output_is_jpeg_srgb_within_limits_or_refused_in_the_preflight() -> None:
    rules = OutputRules.load()
    good = jpeg.minimal_jpeg(1080, 1350)
    assert check_output(good, rules).ok
    cases = {
        "not_jpeg": b"GIF89a-not-a-jpeg",
        "too_large": b"\xff\xd8" + b"\x00" * (rules.byte_limit + 1),
    }
    for problem, data in cases.items():
        assert check_output(data, rules).problems == (problem,)
    assert "not_srgb" in check_output(jpeg.minimal_jpeg(1080, 1350, components=4), rules).problems
    assert "not_srgb" in check_output(jpeg.minimal_jpeg(1080, 1350, icc_profile=b"Adobe RGB (1998)" * 8), rules).problems
    assert check_output(jpeg.minimal_jpeg(1080, 1350, icc_profile=b"\x00" * 60 + b"sRGB IEC61966-2.1"), rules).ok
    assert check_output(jpeg.minimal_jpeg(300, 375), rules).problems == ("width_out_of_range",)
    assert check_output(jpeg.minimal_jpeg(1500, 1875), rules).problems == ("width_out_of_range",)
    assert check_output(jpeg.minimal_jpeg(1000, 1300), rules).problems == ("aspect_out_of_range",)  # taller than 4:5
    assert check_output(jpeg.minimal_jpeg(1440, 700), rules).problems == ("aspect_out_of_range",)  # wider than 1.91:1
    assert check_output(jpeg.minimal_jpeg(1080, 566), rules).ok  # 1.91:1 edge, inside
    # the job refuses an out-of-range render before the label and the scan, and the retry budget is not touched
    rig = build(vendor=FakeVendor(size=(1000, 1300)))
    result = await rig.service.render(request(), RESERVED)
    assert result["state"] == m.FAILED and result["errorCode"] == m.OUTPUT_REFUSED
    assert rig.scanner.calls == [(rig.scanner.calls[0][0], rig.scanner.calls[0][1], "text")]  # only the prompt was scanned
    assert rig.blobs.blobs == {} and rig.meter.settled == [] and rig.meter.released == [("res-1", "inv-1:tr-1")]


async def test_wc218_r004_a_transcoder_can_bring_a_vendor_output_into_range_and_the_label_is_last() -> None:
    class Crop:
        def fit(self, data: bytes, aspect: str) -> bytes:
            return jpeg.minimal_jpeg(1080, 1350)

    rig = build(vendor=FakeVendor(size=(1024, 1024 * 2)), transcoder=Crop())
    result = await rig.service.render(request(), RESERVED)
    assert result["state"] == m.READY and result["assets"][0]["width"] == 1080
    broken = build(vendor=FakeVendor(size=(1000, 1300)), transcoder=type("Bad", (), {"fit": lambda self, d, a: 1 / 0})())
    assert (await broken.service.render(request(), RESERVED))["errorCode"] == m.OUTPUT_REFUSED


async def test_wc218_r005_both_processing_regions_are_recorded_with_every_job() -> None:
    rig = build()
    result = await rig.service.render(request(), RESERVED)
    assert result["processingRegions"] == {"vendor": "global", "scanner": "southindia"}
    assert rig.proof.records[0]["processingRegions"] == {"vendor": "global", "scanner": "southindia"}
    estimate = await rig.service.estimate(request(tool_request_id="tr-2"))
    assert estimate["processingRegions"]["scanner"] == "southindia"


async def test_wc218_r007_a_render_with_no_approved_brief_is_refused_before_any_vendor_call() -> None:
    rig = build(approved=set())
    result = await rig.service.render(request(), RESERVED)
    assert result["errorCode"] == m.BRIEF_NOT_APPROVED
    assert rig.vendor.calls == 0 and rig.scanner.calls == []
    assert rig.approvals.asked == [(BRIEF, DIGEST)]  # asked for that digest, not for the id alone
    assert rig.meter.released == [("res-1", "inv-1:tr-1")]


async def test_wc218_r008_a_final_render_with_no_approved_preview_is_ladder_not_satisfied() -> None:
    rig = build()
    result = await rig.service.render(request(rung="final", approved_preview_artifact_id=PREVIEW), RESERVED)
    assert result["errorCode"] == m.LADDER_NOT_SATISFIED and rig.vendor.calls == 0
    none = await build().service.render(request(rung="final", tool_request_id="tr-2"), RESERVED)
    assert none["errorCode"] == m.LADDER_NOT_SATISFIED
    named_sketch = await build().service.render(request(approved_sketch_artifact_id=SKETCH, tool_request_id="tr-3"), RESERVED)
    assert named_sketch["errorCode"] == m.LADDER_NOT_SATISFIED
    ok = build(approved={BRIEF, PREVIEW})
    assert (await ok.service.render(request(rung="final", approved_preview_artifact_id=PREVIEW), RESERVED))["state"] == m.READY


async def test_wc218_r008_a_second_retry_needs_the_owners_yes() -> None:
    rig = build()
    result = await rig.service.render(request(retry_number=2), RESERVED)
    assert result["decision"] == m.NEEDS_OWNER_YES and result["state"] == "REFUSED" and rig.vendor.calls == 0
    allowed = await rig.service.render(request(retry_number=2, owner_yes=True, tool_request_id="tr-2"), RESERVED)
    assert allowed["state"] == m.READY
    assert (await rig.service.render(request(retry_number=1, tool_request_id="tr-3"), RESERVED))["state"] == m.READY


async def test_wc218_r009_a_likeness_without_a_consent_id_is_not_released() -> None:
    rig = build()
    result = await rig.service.render(request(uses_person_likeness=True), RESERVED)
    assert result["errorCode"] == m.LIKENESS_CONSENT_MISSING and rig.vendor.calls == 0 and result["assets"] == []
    with_consent = await rig.service.render(
        request(uses_person_likeness=True, likeness_consent_id=CONSENT, tool_request_id="tr-2"), RESERVED
    )
    assert with_consent["state"] == m.READY
    assert with_consent["assets"][0]["label"] == {
        "visible": True,
        "metadata": "EMBEDDED",
    }  # a person-like image is labelled visibly


async def test_wc218_r010_estimate_creates_no_vendor_call_no_hold_and_no_job() -> None:
    rig = build()
    estimate = await rig.service.estimate(request(count=3))
    assert estimate == {
        "state": "ESTIMATED", "kind": "image", "count": 3, "component": "media.image", "vendor": "fake-image-1",
        "costRupees": 10.8, "processingRegions": {"vendor": "global", "scanner": "southindia"},
    }  # fmt: skip
    assert rig.vendor.calls == 0 and rig.scanner.calls == []
    assert rig.meter.settled == [] and rig.meter.released == [] and rig.meter.absorbed == []
    assert await rig.repository.job_by_request(TENANT, RELATIONSHIP, "inv-1", "tr-1") is None


async def test_wc218_r010_render_runs_only_with_a_reserved_receipt() -> None:
    rig = build()
    for receipt in (None, m.Receipt("EXPIRED", "res-1"), m.Receipt("RELEASED", "res-1")):
        result = await rig.service.render(request(tool_request_id=f"tr-{id(receipt)}"), receipt)
        assert result["errorCode"] == m.RESERVATION_MISSING
    assert rig.vendor.calls == 0 and rig.meter.released == []  # nothing reserved, nothing to give back


async def test_wc218_r010_a_price_the_catalogue_does_not_know_is_price_unknown() -> None:
    from media.fakes import FakeMeter

    rig = build(meter=FakeMeter({"media.image": None}))
    assert (await rig.service.estimate(request()))["errorCode"] == m.PRICE_UNKNOWN
    assert (await rig.service.render(request(), RESERVED))["errorCode"] == m.PRICE_UNKNOWN and rig.vendor.calls == 0


async def test_wc218_r011_every_output_passes_the_scanner_and_a_non_clear_verdict_quarantines() -> None:
    clear = build()
    await clear.service.render(request(), RESERVED)
    assert [direction.value for direction, _, _ in clear.scanner.calls] == ["INPUT_PROMPT", "OUTPUT_ASSET"]
    for outcome in (BLOCKED, UNAVAILABLE):
        scanner = FakeScanner(
            [ScanVerdict("CLEAR"), ScanVerdict(outcome, verdict_class="Violence" if outcome == BLOCKED else "")]
        )
        rig = build(scanner=scanner)
        result = await rig.service.render(request(), RESERVED)
        assert result["state"] == m.QUARANTINED_STATE and result["errorCode"] == m.QUARANTINED and result["assets"] == []
        assert rig.blobs.blobs == {} and rig.proof.records == []
        assert rig.meter.settled == [] and rig.meter.absorbed == [
            ("inv-1:tr-1", "media.scan_waste", 1)
        ]  # the owner is not charged
        (record,) = await rig.repository.quarantine(TENANT, RELATIONSHIP)
        assert record.direction == "OUTPUT_ASSET" and record.verdict_class in ("Violence", "scanner_unavailable")


async def test_wc218_r011_a_blocked_prompt_is_scan_blocked_and_an_unavailable_one_is_safety_unavailable() -> None:
    blocked = build(scanner=FakeScanner([ScanVerdict(BLOCKED, verdict_class="Hate")]))
    result = await blocked.service.render(request(), RESERVED)
    assert result["errorCode"] == m.SCAN_BLOCKED and blocked.vendor.calls == 0
    (record,) = await blocked.repository.quarantine(TENANT, RELATIONSHIP)
    assert record.direction == "INPUT_PROMPT"
    down = build(scanner=FakeScanner([ScanVerdict(UNAVAILABLE)]))
    assert (await down.service.render(request(), RESERVED))["errorCode"] == m.SAFETY_UNAVAILABLE


async def test_wc218_r022_with_the_scanner_unavailable_the_preflight_refuses_before_any_vendor_spend() -> None:
    rig = build(scanner=FakeScanner(healthy=False))
    result = await rig.service.render(request(), RESERVED)
    assert result["errorCode"] == m.SAFETY_UNAVAILABLE and rig.vendor.calls == 0 and rig.scanner.calls == []
    assert rig.meter.settled == [] and rig.meter.released == [("res-1", "inv-1:tr-1")]
    assert (await rig.service.estimate(request()))["errorCode"] == m.SAFETY_UNAVAILABLE


async def test_wc218_r012_label_failed_never_releases_an_asset() -> None:
    from media.fakes import FakeVisibleLabelRenderer

    plan = {
        "version": "t", "ruleSet": "ai.label", "metadataAlways": True, "producer": "WAOOAW", "wording": "AI",
        "placement": "bottom_right", "visible": {"kinds": ["image"], "whenPersonLike": False, "ownerCanRemove": False},
    }  # fmt: skip
    failing = build(label_plan=plan, renderer=FakeVisibleLabelRenderer(fail=True))
    result = await failing.service.render(request(), RESERVED)
    assert result["errorCode"] == m.LABEL_FAILED and result["assets"] == [] and failing.blobs.blobs == {}
    assert failing.scanner.calls[-1][0].value == "INPUT_PROMPT"  # no output was scanned, stored or charged
    visible = build(label_plan=plan)
    ready = await visible.service.render(request(), RESERVED)
    assert ready["assets"][0]["label"] == {"visible": True, "metadata": "EMBEDDED"}
    assert visible.renderer.calls == [("AI", "bottom_right")]


async def test_wc218_r013_a_vendor_failure_retries_once_and_a_second_retry_needs_the_owners_yes() -> None:
    once = build(vendor=FakeVendor(fail_times=1))
    result = await once.service.render(request(), RESERVED)
    assert result["state"] == m.READY and result["retriesUsed"] == 1 and once.vendor.calls == 2
    assert len(once.meter.settled) == 1  # charged once, for the asset, not for the failed attempt
    twice = build(vendor=FakeVendor(fail_times=2))
    failed = await twice.service.render(request(), RESERVED)
    assert failed["state"] == m.FAILED and failed["errorCode"] == m.VENDOR_FAILED and failed["decision"] == m.NEEDS_OWNER_YES
    assert twice.vendor.calls == 2 and twice.meter.settled == [] and twice.meter.released == [("res-1", "inv-1:tr-1")]


async def test_wc218_r014_the_same_invocation_and_tool_request_return_the_same_job_and_charge_once() -> None:
    import asyncio

    rig = build()
    first, second = await asyncio.gather(rig.service.render(request(), RESERVED), rig.service.render(request(), RESERVED))
    assert first == second and first["state"] == m.READY
    assert rig.vendor.calls == 1 and len(rig.meter.settled) == 1 and len(rig.proof.records) == 1
    later = await rig.service.render(request(), RESERVED)
    assert later == first and rig.vendor.calls == 1
    other = await rig.service.render(request(tool_request_id="tr-2"), RESERVED)
    assert other["jobId"] != first["jobId"]


async def test_wc218_r015_the_job_result_has_no_url_or_path_only_ids_and_digests() -> None:
    rig = build()
    result = await rig.service.render(request(count=2), RESERVED)
    assert set(result) == {"jobId", "state", "assets", "vendor", "costRupees", "retriesUsed", "processingRegions"}
    for asset in result["assets"]:
        assert set(asset) == {"assetId", "digest", "kind", "width", "height", "label"}
        assert asset["digest"].startswith("sha256:") and asset["assetId"].startswith("ast_")
    text = json.dumps(result)
    for marker in ("http", "://", "blob.core", "/" + TENANT, TENANT, RELATIONSHIP, "sas", "sig="):
        assert marker not in text
    assert result["costRupees"] == 7.2


async def test_wc218_r019_the_prompt_layer_refuses_photoreal_people_medical_and_before_and_after() -> None:
    rig = build()
    for index, theme in enumerate(
        (
            "photorealistic portrait of a woman smiling",
            "a realistic face of my customer",
            "before and after of the hair treatment",
            "this oil cures back pain",
            "clinically proven weight loss",
        )
    ):
        result = await rig.service.render(request(theme=theme, tool_request_id=f"tr-{index}"), RESERVED)
        assert result["errorCode"] == m.PROMPT_REFUSED, theme
    assert rig.vendor.calls == 0
    assert (await rig.service.render(request(theme="marigold garland on a brass lamp", tool_request_id="ok"), RESERVED))[
        "state"
    ] == m.READY
    layer_text = rig.vendor.prompts[0]
    assert "photorealistic people" in layer_text and "before-and-after" in layer_text and "medical" in layer_text
    assert (
        "festive" not in layer_text and "marigold garland" in layer_text
    )  # the brief's own text is carried as data, after the layer


async def test_wc218_r019_brief_text_is_cleaned_and_bounded_before_it_reaches_the_vendor() -> None:
    rig = build()
    theme = "lamp\x00\x07 on a table " + "x" * 400
    await rig.service.render(request(theme=theme), RESERVED)
    prompt = rig.vendor.prompts[0]
    assert "\x00" not in prompt and "\x07" not in prompt and prompt.count("x") <= 200


async def test_wc218_r020_clip_avatar_and_voice_are_vendor_not_enabled() -> None:
    rig = build()
    for index, kind in enumerate(("clip", "avatar", "voice")):
        result = await rig.service.render(request(kind=kind, tool_request_id=f"tr-{index}"), RESERVED)
        assert result["errorCode"] == m.VENDOR_NOT_ENABLED
    assert rig.vendor.calls == 0 and rig.meter.settled == []
    from media.rules import VendorRegistry

    shipped = VendorRegistry.load()
    for kind in ("image", "clip", "avatar", "voice"):
        assert shipped.resolve(kind, rig.clock[0].date()) is None  # every shipped row is disabled until the Founder starts


async def test_wc218_r021_content_walkthrough_three_previews_one_chosen_a_final_and_a_skipped_rung_refused() -> None:
    rig = build(approved={BRIEF})
    skipped = await rig.service.render(request(rung="final", tool_request_id="skip"), RESERVED)
    assert skipped["errorCode"] == m.LADDER_NOT_SATISFIED
    previews = await rig.service.render(request(count=3, tool_request_id="previews"), RESERVED)
    assert previews["state"] == m.READY and len(previews["assets"]) == 3
    assert len({asset["digest"] for asset in previews["assets"]}) == 3
    chosen = previews["assets"][1]["assetId"]
    assert await rig.service.release_asset(TENANT, RELATIONSHIP, chosen)
    assert await rig.service.discard_asset(TENANT, RELATIONSHIP, previews["assets"][0]["assetId"])
    assert not await rig.service.release_asset(TENANT, RELATIONSHIP, chosen)  # already released
    rig.approvals.approved.add(PREVIEW)  # the owner approved the chosen preview
    final = await rig.service.render(
        request(rung="final", approved_preview_artifact_id=PREVIEW, tool_request_id="final"), RESERVED
    )
    assert final["state"] == m.READY
    assert [(units, cost) for _, _, _, units, cost in rig.meter.settled] == [(3, 1080), (1, 360)]  # metered per job
    assert len(rig.blobs.blobs) == 4
    for asset in previews["assets"] + final["assets"]:
        assert asset["label"]["metadata"] == "EMBEDDED"


async def test_wc218_r025_the_proof_record_is_written_before_the_store_and_a_failed_proof_quarantines() -> None:
    order: list[str] = []

    class Ordered(InMemoryProofStore):
        async def write(self, record):  # type: ignore[no-untyped-def]
            order.append("proof")
            return await super().write(record)

    rig = build(proof=Ordered())
    original = rig.blobs.put

    async def put(key: str, data: bytes) -> None:
        order.append("store")
        await original(key, data)

    rig.blobs.put = put  # type: ignore[method-assign]
    await rig.service.render(request(count=2), RESERVED)
    assert order == ["proof", "proof", "store", "store"]
    broken = build(proof=InMemoryProofStore(fail=True))
    result = await broken.service.render(request(), RESERVED)
    assert result["state"] == m.QUARANTINED_STATE and result["assets"] == [] and broken.blobs.blobs == {}
    assert broken.meter.settled == [] and broken.meter.released == [("res-1", "inv-1:tr-1")]
    (record,) = await broken.repository.quarantine(TENANT, RELATIONSHIP)
    assert record.verdict_class == "proof_failed"


async def test_wc218_r027_the_proof_holds_no_image_prompt_text_or_category_payload() -> None:
    from media.proof import ProofRecord, ProofRejected

    rig = build(scanner=FakeScanner())
    await rig.service.render(request(theme="festive sweets display"), RESERVED)
    (record,) = rig.proof.records
    text = json.dumps(record)
    assert "festive" not in text and "Theme" not in text and "layer" not in text.lower()
    assert all(not isinstance(value, (bytes, bytearray, list)) for value in record.values())
    for bad in ({"digest": b"image"}, {"prompt": "text"}, {"categories": ["Hate"]}, {"scanVerdict": ["Hate"]}):
        with pytest.raises(ProofRejected):
            await InMemoryProofStore().write(ProofRecord(bad))


async def test_wc218_r029_the_scanned_digest_equals_the_stored_digest() -> None:
    rig = build()
    result = await rig.service.render(request(), RESERVED)
    (asset,) = result["assets"]
    digest = asset["digest"].removeprefix("sha256:")
    scanned = [d for direction, d, _ in rig.scanner.calls if direction.value == "OUTPUT_ASSET"]
    assert scanned == [digest]
    stored = await rig.store.read(StoreCaller(AIR_WRITER), TENANT, RELATIONSHIP, digest)
    assert hashlib.sha256(stored).hexdigest() == digest
    assert rig.proof.records[0]["digest"] == digest
    # the label was applied before the scan: the scanned (and stored) bytes carry WAOOAW's provenance
    assert jpeg.read_provenance(stored)["aiGenerated"] is True  # type: ignore[index]


async def test_wc218_r029_bytes_changed_after_the_scan_are_not_stored() -> None:
    class Tamper(MediaJobService):
        async def _persist(self, job, request, staged, row, prompt_digest):  # type: ignore[no-untyped-def]
            staged[0].data = staged[0].data + b"x"
            await super()._persist(job, request, staged, row, prompt_digest)

    rig = build(service_cls=Tamper)
    result = await rig.service.render(request(), RESERVED)
    assert result["state"] == m.QUARANTINED_STATE and rig.blobs.blobs == {}


async def test_wc218_r024_no_bytes_exist_in_logs_blobs_or_quarantine_on_a_non_clear_verdict(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    scanner = FakeScanner([ScanVerdict("CLEAR"), ScanVerdict(BLOCKED, verdict_class="Sexual", evidence_id="ev-1")])
    rig = build(scanner=scanner)
    await rig.service.render(request(), RESERVED)
    output_digest = next(d for direction, d, _ in scanner.calls if direction.value == "OUTPUT_ASSET")
    assert rig.blobs.blobs == {} and rig.proof.records == []
    (record,) = await rig.repository.quarantine(TENANT, RELATIONSHIP)
    fields = {name: value for name, value in vars(record).items()}
    assert all(not isinstance(value, (bytes, bytearray)) for value in fields.values())
    assert set(fields) == {
        "job_id", "tenant_id", "relationship_id", "direction", "verdict_class", "prompt_digest", "rule_set_version",
        "occurred_at", "verdict_to_halt_ms",
    }  # fmt: skip
    logged = "\n".join(entry.getMessage() for entry in caplog.records)
    assert output_digest not in logged and "JFIF" not in logged and "\\xff" not in logged
    assert "festive" not in logged and "Theme" not in logged


async def test_wc218_r018_no_vendor_token_reaches_the_asset_the_logs_or_the_result(caplog: pytest.LogCaptureFixture) -> None:
    import re

    import httpx

    from media.vendors.gemini_image import GeminiImageAdapter

    secret = "ya29.FAKE-NOT-A-REAL-TOKEN-0123456789abcdef"
    png_jpeg = jpeg.minimal_jpeg(1080, 1350)

    def handler(http_request: httpx.Request) -> httpx.Response:
        assert http_request.headers["Authorization"] == f"Bearer {secret}"
        import base64

        body = {
            "candidates": [
                {"content": {"parts": [{"inlineData": {"mimeType": "image/jpeg", "data": base64.b64encode(png_jpeg).decode()}}]}}
            ]
        }
        return httpx.Response(200, json=body)

    async def token(_scope: str) -> str:
        return secret

    caplog.set_level(logging.DEBUG)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GeminiImageAdapter("proj", "fake-image-1", token, client)
        rig = build(adapters={"fake": adapter})
        result = await rig.service.render(request(), RESERVED)
    assert result["state"] == m.READY
    haystack = [json.dumps(result), json.dumps(rig.proof.records), "\n".join(e.getMessage() for e in caplog.records)]
    haystack += [blob.decode("latin-1") for blob in rig.blobs.blobs.values()]
    pattern = re.compile(r"ya29\.[A-Za-z0-9_-]+|Bearer\s+\S+|AIza[0-9A-Za-z_-]{20,}|sk-[A-Za-z0-9]{20,}")
    for text in haystack:
        assert secret not in text and pattern.search(text) is None


async def test_wc218_r028_the_upload_kind_is_refused_while_media_uploads_is_off() -> None:
    off = build(uploads_enabled=False)
    assert (await off.service.render(request(kind="upload"), RESERVED))["errorCode"] == m.UPLOAD_NOT_ENABLED
    on = build(uploads_enabled=True)  # even switched on there is no hash matcher (ADR-061)
    assert (await on.service.render(request(kind="upload"), RESERVED))["errorCode"] == m.HASH_MATCHING_MISSING
    assert off.vendor.calls == 0 and off.scanner.calls == []


async def test_wc218_r003_malformed_requests_are_refused_and_never_crash() -> None:
    rig = build()
    for index, bad in enumerate(
        (
            {"count": 0},
            {"count": 11},
            {"rung": "master"},
            {"kind": "poster"},
            {"aspect": "3:2"},
            {"brief_digest": "short"},
            {"brief_artifact_id": ""},
            {"tenant_id": "../other"},
            {"invocation_id": "bad id"},
        )
    ):
        result = await rig.service.render(request(tool_request_id=f"tr-{index}", **{"tenant_id": TENANT, **bad}), RESERVED)
        assert result["errorCode"] == m.INVALID_REQUEST, bad
    assert rig.vendor.calls == 0


async def test_wc218_r003_an_unexpected_error_is_a_failed_job_that_gives_the_reservation_back() -> None:
    class Boom:
        model = "fake-image-1"

        async def generate(self, prompt: str, *, aspect: str):  # type: ignore[no-untyped-def]
            raise RuntimeError("boom")

    rig = build(adapters={"fake": Boom()})
    result = await rig.service.render(request(), RESERVED)
    assert result["state"] == m.FAILED and result["errorCode"] == "internal_error"
    assert rig.meter.released == [("res-1", "inv-1:tr-1")]


async def test_wc218_r014_a_settlement_failure_leaves_the_asset_ready_and_flags_the_charge() -> None:
    from media.fakes import FakeMeter

    meter = FakeMeter()
    meter.fail_settle = True
    rig = build(meter=meter)
    result = await rig.service.render(request(), RESERVED)
    job = await rig.repository.job_by_request(TENANT, RELATIONSHIP, "inv-1", "tr-1")
    assert result["state"] == m.READY and job is not None and job.charged is False


def test_wc218_r010_a_tool_call_becomes_a_request_from_its_args_and_the_platform_identity() -> None:
    args = {
        "rung": "final", "kind": "image", "count": 2, "retryNumber": 2, "ownerYes": True,
        "brief": {"artifactId": BRIEF, "digest": DIGEST, "theme": "lamp", "style": "style_anchor_v2", "aspect": "1:1"},
        "approvedPreviewArtifactId": PREVIEW, "rights": {"usesPersonLikeness": True, "likenessConsentId": CONSENT},
    }  # fmt: skip
    identity = {"tenantId": TENANT, "relationshipId": RELATIONSHIP, "invocationId": "inv-9", "toolRequestId": "tr-9"}
    parsed = m.MediaRequest.from_tool_call(identity, args)
    assert (parsed.tenant_id, parsed.invocation_id, parsed.rung, parsed.count, parsed.aspect) == (
        TENANT,
        "inv-9",
        "final",
        2,
        "1:1",
    )
    assert parsed.approved_preview_artifact_id == PREVIEW and parsed.likeness_consent_id == CONSENT and parsed.owner_yes
    bare = m.MediaRequest.from_tool_call(identity, {"rung": "preview", "kind": "image", "count": 1})
    assert bare.brief_artifact_id == "" and not bare.uses_person_likeness and bare.retry_number == 0


async def test_wc218_r025_a_store_failure_removes_what_was_stored_and_fails_the_job() -> None:
    rig = build()
    original = rig.blobs.put
    calls = {"n": 0}

    async def put(key: str, data: bytes) -> None:
        calls["n"] += 1
        if calls["n"] == 2:
            raise OSError("blob down")
        await original(key, data)

    rig.blobs.put = put  # type: ignore[method-assign]
    result = await rig.service.render(request(count=2), RESERVED)
    assert result["state"] == m.FAILED and result["errorCode"] == m.STORE_FAILED and rig.blobs.blobs == {}
    assert rig.meter.settled == []
