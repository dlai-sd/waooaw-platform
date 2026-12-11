# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §11 (WC218-R001, R002, R004, R006, R010, R012, R016, R017, R020, R023, R026, R028)
# Constitutional basis: C-061, C-063
"""The parts of the media gateway on their own: scanner client, Azure adapters on a mock transport, label stamper, asset store, retention, print plan, settings."""

from __future__ import annotations

import base64
import json
import re
import sys
from datetime import timedelta
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from wc218_media_support import (
    NOW,
    OTHER_TENANT,
    RELATIONSHIP,
    RESERVED,
    TENANT,
    build,
    request,
)

from media import jpeg
from media import models as m
from media.fakes import FakeVisibleLabelRenderer
from media.label import LabelFailed, LabelStamper
from media.print_plan import PRINT_PRESET_MISSING, PRINT_SIZE_NOT_CONFIRMED, PrintRefused, plan_print
from media.retention import MediaRetentionService
from media.rules import LabelPlan, PrintPresets, RuleSetError, ScannerRules, load_rule_set
from media.safety import (
    BLOCKED,
    CLEAR,
    UNAVAILABLE,
    AzureContentSafetyScanner,
    FakeScanner,
    ScanContext,
    ScanDirection,
    ScannerClient,
    ScanVerdict,
)
from media.settings import MediaSettings
from media.store import (
    AIR_WRITER,
    BP_READER,
    AccessDenied,
    AssetNotFound,
    AzureBlobPort,
    InMemoryBlobPort,
    MediaAssetStore,
    StoreCaller,
    asset_key,
)
from media.vendors.base import VendorError
from media.vendors.gemini_image import GeminiImageAdapter

CONTEXT = ScanContext(ScanDirection.OUTPUT_ASSET, "d" * 64, "scan-1")
WRITER, READER = StoreCaller(AIR_WRITER), StoreCaller(BP_READER)
PLAN = {
    "version": "t", "ruleSet": "ai.label", "metadataAlways": True, "producer": "WAOOAW", "wording": "AI-generated",
    "placement": "bottom_right", "visible": {"kinds": ["clip"], "whenPersonLike": True, "ownerCanRemove": False},
}  # fmt: skip


# -- scanner client (R023) ---------------------------------------------------------------------------------------------


class Raising:
    def __init__(self, error: Exception | None = None, delay: float = 0.0, verdicts: list[ScanVerdict] | None = None) -> None:
        self.error, self.delay, self.verdicts, self.calls, self.up = error, delay, verdicts or [], 0, True

    async def scan(self, asset: bytes, kind: str, context: ScanContext) -> ScanVerdict:
        import asyncio

        self.calls += 1
        if self.delay:
            await asyncio.sleep(self.delay)
        if self.error is not None:
            raise self.error
        return self.verdicts.pop(0) if self.verdicts else ScanVerdict(CLEAR)

    async def healthy(self) -> bool:
        return self.up


def client_for(inner: Raising, now: list[float], slept: list[float], **overrides: float) -> ScannerClient:
    data = {**load_rule_set("scanner"), **overrides}

    async def sleep(seconds: float) -> None:
        slept.append(seconds)

    return ScannerClient(inner, ScannerRules.from_dict(data), clock=lambda: now[0], sleep=sleep)  # type: ignore[arg-type]


async def test_wc218_r023_scanner_retries_are_bounded_then_fail_closed_and_the_breaker_opens() -> None:
    now, slept = [100.0], []
    inner = Raising(OSError("down"))
    client = client_for(inner, now, slept)
    for _ in range(3):
        verdict = await client.scan(b"x", "image", CONTEXT)
        assert verdict.outcome == UNAVAILABLE and verdict.reason == "retries_exhausted"
    assert inner.calls == 9 and slept == [0.2, 0.5] * 3  # three attempts a call, with the rule set's backoff
    assert client.breaker_open
    blocked = await client.scan(b"x", "image", CONTEXT)
    assert blocked.reason == "breaker_open" and inner.calls == 9  # no call while open
    assert not await client.healthy()
    # after the cool-down one trial call is let through; success closes the breaker
    now[0] += 61
    inner.error = None
    assert not client.breaker_open
    assert (await client.scan(b"x", "image", CONTEXT)).outcome == CLEAR and not client.breaker_open
    # a failed trial reopens it at once
    inner.error = OSError("again")
    for _ in range(3):
        await client.scan(b"x", "image", CONTEXT)
    now[0] += 61
    await client.scan(b"x", "image", CONTEXT)
    assert client.breaker_open


async def test_wc218_r023_a_scan_that_exceeds_the_timeout_counts_as_a_failed_attempt() -> None:
    inner = Raising(delay=1.0)
    client = client_for(inner, [0.0], [], attemptTimeoutSeconds=0.01, attemptsPerCall=2)
    assert (await client.scan(b"x", "image", CONTEXT)).outcome == UNAVAILABLE and inner.calls == 2


async def test_wc218_r023_a_clear_or_blocked_verdict_resets_the_failure_count_and_is_returned_as_is() -> None:
    inner = Raising(verdicts=[ScanVerdict(BLOCKED, verdict_class="Hate")])
    client = client_for(inner, [0.0], [])
    assert (await client.scan(b"x", "image", CONTEXT)).verdict_class == "Hate"
    flaky = Raising(verdicts=[ScanVerdict(UNAVAILABLE), ScanVerdict(CLEAR)])
    assert (await client_for(flaky, [0.0], []).scan(b"x", "image", CONTEXT)).outcome == CLEAR and flaky.calls == 2


async def test_wc218_r023_health_is_cached_for_a_minute_and_a_failing_probe_is_unhealthy() -> None:
    now, inner = [0.0], Raising()
    client = client_for(inner, now, [])
    assert await client.healthy()
    inner.up = False
    assert await client.healthy()  # cached
    now[0] += 61
    assert not await client.healthy()

    class Hangs(Raising):
        async def healthy(self) -> bool:
            raise OSError("probe")

    assert not await client_for(Hangs(), [0.0], []).healthy()


async def test_wc218_r011_the_fake_scanner_records_digests_only_and_follows_its_script() -> None:
    scanner = FakeScanner([ScanVerdict(BLOCKED, verdict_class="Violence")], default=CLEAR)
    assert (await scanner.scan(b"image-bytes", "image", CONTEXT)).outcome == BLOCKED
    assert (await scanner.scan(b"more", "image", CONTEXT)).outcome == CLEAR
    assert all(len(digest) == 64 and not isinstance(digest, bytes) for _, digest, _ in scanner.calls)
    assert await scanner.healthy()


# -- Azure Content Safety adapter on a mock transport (R002) -----------------------------------------------------------


def azure_scanner(handler, token: str = "tok") -> tuple[AzureContentSafetyScanner, httpx.AsyncClient]:  # type: ignore[no-untyped-def]
    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    async def provider(scope: str) -> str:
        assert scope == "https://cognitiveservices.azure.com/.default"
        return token

    return AzureContentSafetyScanner(
        "https://cs-waooaw-demo.cognitiveservices.azure.com/", provider, ScannerRules.load(), client
    ), client


async def test_wc218_r002_the_azure_adapter_maps_severities_to_a_verdict_with_a_token_and_no_key() -> None:
    seen: list[httpx.Request] = []

    def handler(req: httpx.Request) -> httpx.Response:
        seen.append(req)
        severity = 4 if b"unsafe" in req.content else 0
        return httpx.Response(
            200,
            headers={"x-ms-request-id": "req-9"},
            json={"categoriesAnalysis": [{"category": "Violence", "severity": severity}, {"category": "Hate", "severity": 0}]},
        )

    scanner, client = azure_scanner(handler)
    async with client:
        clear = await scanner.scan(jpeg.minimal_jpeg(1080, 1350), "image", CONTEXT)
        blocked = await scanner.scan(b"unsafe words", "text", CONTEXT)
    assert clear == ScanVerdict(CLEAR, evidence_id="req-9") and blocked.outcome == BLOCKED and blocked.verdict_class == "Violence"
    assert not blocked.reportable  # the service cannot detect the reportable class (ADR-061)
    image_req, text_req = seen
    assert image_req.url.path == "/contentsafety/image:analyze" and text_req.url.path == "/contentsafety/text:analyze"
    assert image_req.url.params["api-version"] == "2024-09-01"
    assert image_req.headers["Authorization"] == "Bearer tok" and "Ocp-Apim-Subscription-Key" not in image_req.headers
    assert base64.b64decode(json.loads(image_req.content)["image"]["content"]) == jpeg.minimal_jpeg(1080, 1350)


async def test_wc218_r002_the_azure_adapter_cannot_give_a_verdict_it_raises_so_the_client_fails_closed() -> None:
    from media.safety import ScannerUnavailable

    def status(code: int):  # type: ignore[no-untyped-def]
        return lambda req: httpx.Response(code, json={})

    for handler in (status(429), status(500), lambda req: httpx.Response(200, json={"unexpected": 1})):
        scanner, client = azure_scanner(handler)
        async with client:
            with pytest.raises(ScannerUnavailable):
                await scanner.scan(b"hello", "text", CONTEXT)
            assert not await scanner.healthy()

    def refuse(req: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("no route")

    scanner, client = azure_scanner(refuse)
    async with client:
        with pytest.raises(ScannerUnavailable):
            await scanner.scan(b"hello", "text", CONTEXT)
        for asset, kind in (
            (b"x" * 4_194_305, "image"),
            (b"not a jpeg", "image"),
            (jpeg.minimal_jpeg(30, 30), "image"),
            (b"t" * 10_001, "text"),
        ):
            with pytest.raises(ScannerUnavailable):
                await scanner.scan(asset, kind, CONTEXT)
    ok, client = azure_scanner(lambda req: httpx.Response(200, json={"categoriesAnalysis": []}))
    async with client:
        assert await ok.healthy()


def test_wc218_r002_the_azure_adapter_refuses_an_endpoint_that_could_carry_a_key() -> None:
    client = httpx.AsyncClient()
    for bad in ("http://cs.example", "https://cs.example/?key=abc", "https://user@cs.example"):
        with pytest.raises(ValueError):
            AzureContentSafetyScanner(bad, None, ScannerRules.load(), client)  # type: ignore[arg-type]


async def test_wc218_r003_the_gemini_adapter_returns_the_image_or_a_vendor_error_without_the_prompt() -> None:
    jpg = jpeg.minimal_jpeg(1080, 1350)

    def handler(req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content)
        assert body["generationConfig"]["imageConfig"]["aspectRatio"] == "4:5"
        assert "/locations/global/" in str(req.url) and "gemini-test:generateContent" in str(req.url)
        if b"fail-status" in req.content:
            return httpx.Response(503)
        if b"no-image" in req.content:
            return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "sorry"}]}}]})
        if b"garbled" in req.content:
            return httpx.Response(
                200, json={"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/jpeg", "data": "!!"}}]}}]}
            )
        if b"broken-json" in req.content:
            return httpx.Response(200, json={"nope": 1})
        data = base64.b64encode(jpg).decode()
        return httpx.Response(
            200, json={"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/jpeg", "data": data}}]}}]}
        )

    async def token(scope: str) -> str:
        return "tok"

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        adapter = GeminiImageAdapter("proj", "gemini-test", token, client)
        assert (await adapter.generate("ok", aspect="4:5")).data == jpg
        for prompt in ("fail-status", "no-image", "garbled", "broken-json"):
            with pytest.raises(VendorError) as caught:
                await adapter.generate(prompt, aspect="4:5")
            assert prompt not in str(caught.value)
        with pytest.raises(VendorError):
            await adapter.generate("ok", aspect="3:2")

        def down(req: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("slow")

    async with httpx.AsyncClient(transport=httpx.MockTransport(down)) as client:
        with pytest.raises(VendorError):
            await GeminiImageAdapter("proj", "gemini-test", token, client).generate("ok", aspect="4:5")


# -- label stamper (R004, R012) ----------------------------------------------------------------------------------------


def stamp(stamper: LabelStamper, data: bytes, **overrides):  # type: ignore[no-untyped-def]
    args = {"kind": "image", "person_like": False, "job_id": "mj_1", "vendor": "v", "vendor_output_digest": "0" * 64, "now": NOW}
    return stamper.stamp(data, **{**args, **overrides})


def test_wc218_r012_the_label_plan_decides_visible_labels_and_metadata_is_always_embedded() -> None:
    stamper = LabelStamper(LabelPlan.from_dict(PLAN), FakeVisibleLabelRenderer())
    plain = stamp(stamper, jpeg.minimal_jpeg(1080, 1350))
    assert not plain.visible and plain.metadata == "EMBEDDED"
    record = jpeg.read_provenance(plain.data)
    assert record is not None and record["aiGenerated"] is True and record["labelRuleSet"] == "t" and record["jobId"] == "mj_1"
    assert "prompt" not in json.dumps(record).lower()
    assert stamp(stamper, jpeg.minimal_jpeg(1080, 1350), person_like=True).visible
    assert stamp(stamper, jpeg.minimal_jpeg(1080, 1350), kind="clip").visible
    with pytest.raises(LabelFailed):
        stamp(LabelStamper(LabelPlan.from_dict(PLAN), None), jpeg.minimal_jpeg(1080, 1350), person_like=True)
    with pytest.raises(LabelFailed):
        stamp(
            LabelStamper(LabelPlan.from_dict(PLAN), FakeVisibleLabelRenderer(fail=True)),
            jpeg.minimal_jpeg(1080, 1350),
            person_like=True,
        )
    with pytest.raises(LabelFailed):
        stamp(stamper, b"not a jpeg")
    assert stamper.rule_set_version == "t"

    class Garbage:
        def render(self, data: bytes, wording: str, placement: str) -> bytes:
            return b"garbage"

    with pytest.raises(LabelFailed):
        stamp(LabelStamper(LabelPlan.from_dict(PLAN), Garbage()), jpeg.minimal_jpeg(1080, 1350), person_like=True)


def test_wc218_r012_a_label_plan_weaker_than_the_founders_floor_is_refused() -> None:
    for change in (
        {"metadataAlways": False},
        {"visible": {"kinds": [], "whenPersonLike": True, "ownerCanRemove": True}},
        {"visible": {"kinds": "clip", "whenPersonLike": True, "ownerCanRemove": False}},
        {"wording": ""},
        {"visible": None},
    ):
        with pytest.raises(RuleSetError):
            LabelPlan.from_dict({**PLAN, **change})
    shipped = LabelPlan.load()
    assert (
        shipped.visible_required("clip", False)
        and shipped.visible_required("image", True)
        and not shipped.visible_required("image", False)
    )


def test_wc218_r004_a_reencode_keeps_wazooaws_provenance_and_drops_the_vendors_signature() -> None:
    vendor_signature = jpeg.make_segment(0xEB, b"JP\x00\x00\x00\x00\x00\x01\x00\x00\x00\x20jumbc2pa-manifest")
    original = jpeg.minimal_jpeg(1080, 1350, extra=vendor_signature)
    assert jpeg.has_c2pa(original)
    stamped = stamp(LabelStamper(LabelPlan.from_dict(PLAN)), original).data
    assert not jpeg.has_c2pa(stamped)  # the edit invalidates the vendor's signature, so it is not left behind as if valid
    assert jpeg.read_provenance(stamped) is not None
    reencoded = jpeg.minimal_jpeg(1080, 1350)  # what a resize tool writes: no WAOOAW segment
    assert jpeg.read_provenance(reencoded) is None
    carried = LabelStamper.carry_provenance(stamped, reencoded)
    assert jpeg.read_provenance(carried) == jpeg.read_provenance(stamped)
    again = jpeg.stamp(carried, jpeg.build_provenance_segment({"aiGenerated": True, "jobId": "mj_2"}))
    assert jpeg.read_provenance(again)["jobId"] == "mj_2" and again.count(b"waooaw.com/ns/provenance") == 1  # type: ignore[index]
    with pytest.raises(LabelFailed):
        LabelStamper.carry_provenance(reencoded, reencoded)


def test_wc218_r004_the_jpeg_reader_rejects_what_it_cannot_trust() -> None:
    good = jpeg.minimal_jpeg(640, 800)
    info = jpeg.inspect(good)
    assert (info.width, info.height, info.components, info.progressive) == (640, 800, 3, False)
    for bad in (
        b"",
        b"\xff\xd8",
        good[:-2],
        b"\xff\xd8\xff\xe0\x00",
        b"\xff\xd8\xff\xe0\xff\xff" + good[6:],
        b"\xff\xd8\xff\xe0\x00\x10" + b"x" * 5 + b"\xff\xd9",
    ):
        with pytest.raises(jpeg.JpegError):
            jpeg.inspect(bad)
    no_frame = jpeg.SOI + jpeg.make_segment(0xDA, b"\x01\x01\x00\x00\x3f\x00") + jpeg.EOI
    with pytest.raises(jpeg.JpegError):
        jpeg.inspect(no_frame)
    assert jpeg.read_provenance(b"junk") is None
    with pytest.raises(jpeg.JpegError):
        jpeg.make_segment(0xE1, b"x" * 70000)
    # a fill byte and a restart marker before the frame are skipped
    padded = (
        jpeg.SOI
        + b"\xff\xff"
        + jpeg.make_segment(0xC0, good[good.index(b"\xff\xc0") + 4 : good.index(b"\xff\xda")])
        + good[good.index(b"\xff\xda") :]
    )
    assert jpeg.inspect(padded).width == 640
    corrupt = jpeg.stamp(
        good, jpeg.make_segment(0xE1, jpeg.XMP_PREFIX + b"<x waooaw " + jpeg.PROVENANCE_NAMESPACE.encode() + b">")
    )
    assert jpeg.read_provenance(corrupt) is None
    notjson = jpeg.stamp(
        good, jpeg.make_segment(0xE1, jpeg.XMP_PREFIX + jpeg.PROVENANCE_NAMESPACE.encode() + b"<![CDATA[{oops]]>")
    )
    assert jpeg.read_provenance(notjson) is None
    notdict = jpeg.stamp(
        good, jpeg.make_segment(0xE1, jpeg.XMP_PREFIX + jpeg.PROVENANCE_NAMESPACE.encode() + b"<![CDATA[[1,2]]]>")
    )
    assert jpeg.read_provenance(notdict) is None


def test_wc218_r004_the_exif_colour_space_flag_decides_srgb_when_there_is_no_profile() -> None:
    def exif(order: str, value: int, *, nested: bool) -> bytes:
        big = order == "MM"
        end = "big" if big else "little"
        entry_tag = (0x8769 if nested else 0xA001).to_bytes(2, end)
        if nested:
            ifd0 = (
                (1).to_bytes(2, end)
                + entry_tag
                + (4).to_bytes(2, end)
                + (1).to_bytes(4, end)
                + (26).to_bytes(4, end)
                + b"\x00\x00\x00\x00"
            )
            ifd1 = (
                (1).to_bytes(2, end)
                + (0xA001).to_bytes(2, end)
                + (3).to_bytes(2, end)
                + (1).to_bytes(4, end)
                + value.to_bytes(2, end)
                + b"\x00\x00"
                + b"\x00\x00\x00\x00"
            )
            body = ifd0 + ifd1
        else:
            body = (
                (1).to_bytes(2, end)
                + entry_tag
                + (3).to_bytes(2, end)
                + (1).to_bytes(4, end)
                + value.to_bytes(2, end)
                + b"\x00\x00"
                + b"\x00\x00\x00\x00"
            )
        return jpeg.make_segment(
            0xE1, b"Exif\x00\x00" + (b"MM" if big else b"II") + (42).to_bytes(2, end) + (8).to_bytes(4, end) + body
        )

    for order in ("II", "MM"):
        for nested in (False, True):
            assert jpeg.is_srgb(jpeg.inspect(jpeg.minimal_jpeg(800, 1000, extra=exif(order, 1, nested=nested))))
            assert not jpeg.is_srgb(jpeg.inspect(jpeg.minimal_jpeg(800, 1000, extra=exif(order, 65535, nested=nested))))
    junk = jpeg.make_segment(0xE1, b"Exif\x00\x00" + b"ZZ" + b"\x00" * 10)
    assert jpeg.is_srgb(jpeg.inspect(jpeg.minimal_jpeg(800, 1000, extra=junk)))  # no usable flag: the JPEG default, sRGB
    short = jpeg.make_segment(0xE1, b"Exif\x00\x00II")
    assert jpeg.is_srgb(jpeg.inspect(jpeg.minimal_jpeg(800, 1000, extra=short)))


# -- asset store (R001, R016) -------------------------------------------------------------------------------------------


async def test_wc218_r016_the_store_is_private_tenant_scoped_and_has_no_listing_or_url() -> None:
    blobs = InMemoryBlobPort()
    store = MediaAssetStore(blobs)
    import hashlib

    data = b"labelled image bytes"
    digest = hashlib.sha256(data).hexdigest()
    key = await store.put(WRITER, TENANT, RELATIONSHIP, digest, data)
    assert key == f"{TENANT}/{RELATIONSHIP}/{digest}" and key == asset_key(TENANT, RELATIONSHIP, digest)
    assert await store.read(READER, TENANT, RELATIONSHIP, digest) == data  # BP reads for delivery
    with pytest.raises(AssetNotFound):  # another tenant's asset is simply not there, whatever the digest
        await store.read(READER, OTHER_TENANT, RELATIONSHIP, digest)
    with pytest.raises(AssetNotFound):
        await store.read(READER, TENANT, "99999999-9999-4999-8999-999999999999", digest)
    for caller in (None, StoreCaller("ANONYMOUS"), StoreCaller("WEB")):
        with pytest.raises(AccessDenied):
            await store.read(caller, TENANT, RELATIONSHIP, digest)
    with pytest.raises(AccessDenied):
        await store.put(READER, TENANT, RELATIONSHIP, digest, data)  # a reader never writes
    with pytest.raises(AccessDenied):
        await store.delete(READER, TENANT, RELATIONSHIP, digest)
    with pytest.raises(AccessDenied):
        await store.delete_relationship(READER, TENANT, RELATIONSHIP)
    with pytest.raises(ValueError):
        await store.put(WRITER, TENANT, RELATIONSHIP, digest, b"other bytes")  # content-addressed: bytes must match the digest
    for tenant in ("../other", "a/b", "", "a" * 65):
        with pytest.raises(ValueError):
            await store.read(WRITER, tenant, RELATIONSHIP, digest)
    with pytest.raises(ValueError):
        await store.read(WRITER, TENANT, RELATIONSHIP, "not-a-digest")
    public = {name for name in dir(store) if not name.startswith("_")}
    assert public == {"put", "read", "delete", "delete_relationship"}  # no listing, no URL, no path


class BlobEmulator:
    """A tiny Blob REST emulator over httpx's mock transport that also records what each request carried."""

    def __init__(self) -> None:
        self.blobs: dict[str, bytes] = {}
        self.requests: list[httpx.Request] = []
        self.fail: int | None = None

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.requests.append(req)
        if self.fail is not None:
            return httpx.Response(self.fail)
        path = req.url.path.removeprefix("/media-assets").lstrip("/")
        if req.method == "PUT":
            self.blobs[path] = req.content
            return httpx.Response(201)
        if req.method == "GET" and req.url.params.get("comp") == "list":
            prefix = req.url.params["prefix"]
            names = "".join(f"<Blob><Name>{name}</Name></Blob>" for name in sorted(self.blobs) if name.startswith(prefix))
            return httpx.Response(200, text=f"<EnumerationResults><Blobs>{names}</Blobs></EnumerationResults>")
        if req.method == "GET":
            return httpx.Response(200, content=self.blobs[path]) if path in self.blobs else httpx.Response(404)
        if req.method == "DELETE":
            return httpx.Response(202) if self.blobs.pop(path, None) is not None else httpx.Response(404)
        return httpx.Response(405)


async def test_wc218_r001_the_azure_blob_adapter_uses_a_bearer_token_only_never_a_key_or_sas() -> None:
    emulator = BlobEmulator()

    async def token(scope: str) -> str:
        assert scope == "https://storage.azure.com/.default"
        return "tok"

    async with httpx.AsyncClient(transport=httpx.MockTransport(emulator)) as client:
        port = AzureBlobPort("https://stwaoowdemomedia.blob.core.windows.net", "media-assets", token, client)
        store = MediaAssetStore(port)
        import hashlib

        data = b"asset"
        digest = hashlib.sha256(data).hexdigest()
        await store.put(WRITER, TENANT, RELATIONSHIP, digest, data)
        assert await store.read(READER, TENANT, RELATIONSHIP, digest) == data
        with pytest.raises(AssetNotFound):
            await store.read(READER, OTHER_TENANT, RELATIONSHIP, digest)
        assert await store.delete(WRITER, TENANT, RELATIONSHIP, digest) and not await store.delete(
            WRITER, TENANT, RELATIONSHIP, digest
        )
        for second in ("1", "2"):
            await port.put(f"{TENANT}/{RELATIONSHIP}/{second * 64}", b"x")
        assert sorted(await store.delete_relationship(WRITER, TENANT, RELATIONSHIP)) == ["1" * 64, "2" * 64]
        assert emulator.blobs == {}
        emulator.fail = 500
        for call in (port.put("k", b"x"), port.get("k"), port.delete("k"), port.list_prefix("k")):
            with pytest.raises(OSError):
                await call
    for req in emulator.requests:
        assert (
            req.headers["Authorization"] == "Bearer tok"
            and "sig" not in req.url.params
            and "x-ms-blob-public-access" not in req.headers
        )
        assert not any(name.lower() in ("x-ms-copy-source", "x-ms-access-tier") for name in req.headers)
    for bad_url in (
        "http://x.blob.core.windows.net",
        "https://x.blob.core.windows.net?sv=1&sig=abc",
        "https://k@x.blob.core.windows.net",
    ):
        with pytest.raises(ValueError):
            AzureBlobPort(bad_url, "media-assets", token, httpx.AsyncClient())
    with pytest.raises(ValueError):
        AzureBlobPort("https://x.blob.core.windows.net", "Bad Container", token, httpx.AsyncClient())


async def test_wc218_r001_erasure_fails_loudly_if_the_prefix_is_not_empty_afterwards() -> None:
    class Sticky(InMemoryBlobPort):
        async def delete(self, key: str) -> bool:
            return True  # reports success but keeps the blob

    blobs = Sticky()
    blobs.blobs[f"{TENANT}/{RELATIONSHIP}/{'c' * 64}"] = b"x"
    with pytest.raises(OSError):
        await MediaAssetStore(blobs).delete_relationship(WRITER, TENANT, RELATIONSHIP)


# -- retention and erasure (R017) --------------------------------------------------------------------------------------


async def test_wc218_r017_retention_and_erasure_remove_assets_and_write_a_deletion_record() -> None:
    rig = build()
    first = await rig.service.render(request(count=2), RESERVED)
    other = await rig.service.render(request(tool_request_id="tr-2"), RESERVED)
    kept, dropped = first["assets"]
    assert await rig.service.discard_asset(TENANT, RELATIONSHIP, dropped["assetId"])
    assert not await rig.service.discard_asset(TENANT, RELATIONSHIP, "ast_missing")
    clock = rig.clock
    retention = MediaRetentionService(rig.repository, rig.store, lambda: clock[0])
    assert await retention.purge_discarded() == []  # not yet: placeholder is 30 days
    clock[0] = NOW + timedelta(days=29)
    assert await retention.purge_discarded() == []
    clock[0] = NOW + timedelta(days=31)
    (record,) = await retention.purge_discarded()
    digest = dropped["digest"].removeprefix("sha256:")
    assert record.count == 1 and record.digests == (digest,) and record.reason == "DISCARDED_DRAFT_RETENTION"
    assert digest not in {key.rsplit("/", 1)[1] for key in rig.blobs.blobs} and len(rig.blobs.blobs) == 2
    assert await rig.repository.asset(TENANT, RELATIONSHIP, dropped["assetId"]) is None
    assert await retention.purge_discarded() == []  # nothing left to purge
    # the relationship's life plus 90 days
    ended = NOW
    clock[0] = NOW + timedelta(days=89)
    assert await retention.end_of_relationship(TENANT, RELATIONSHIP, ended) is None and len(rig.blobs.blobs) == 2
    clock[0] = NOW + timedelta(days=91)
    done = await retention.end_of_relationship(TENANT, RELATIONSHIP, ended)
    assert done is not None and done.count == 2 and rig.blobs.blobs == {}
    assert kept["assetId"] and other["assets"]
    # an erasure request removes everything at once and the record is the evidence; it holds no content
    again = build()
    await again.service.render(request(), RESERVED)
    clock2 = again.clock
    erase = await MediaRetentionService(again.repository, again.store, lambda: clock2[0]).erase(TENANT, RELATIONSHIP, "dsr-7")
    assert erase.request_ref == "dsr-7" and erase.reason == "DATA_REQUEST" and erase.count == 1 and again.blobs.blobs == {}
    assert await again.repository.assets(TENANT, RELATIONSHIP) == []
    (stored,) = await again.repository.deletions(TENANT, RELATIONSHIP)
    assert all(not isinstance(value, (bytes, bytearray)) for value in vars(stored).values())
    assert await again.repository.deletions(OTHER_TENANT, RELATIONSHIP) == []


async def test_wc218_r016_one_tenants_rows_are_invisible_to_another_in_the_repository() -> None:
    rig = build()
    result = await rig.service.render(request(), RESERVED)
    asset_id = result["assets"][0]["assetId"]
    assert await rig.repository.asset(TENANT, RELATIONSHIP, asset_id) is not None
    assert await rig.repository.asset(OTHER_TENANT, RELATIONSHIP, asset_id) is None
    assert await rig.repository.assets(OTHER_TENANT, RELATIONSHIP) == []
    assert await rig.repository.job_by_request(OTHER_TENANT, RELATIONSHIP, "inv-1", "tr-1") is None
    await rig.repository.remove_asset(OTHER_TENANT, RELATIONSHIP, asset_id)  # not theirs: nothing happens
    assert await rig.repository.asset(TENANT, RELATIONSHIP, asset_id) is not None
    assert not await rig.service.release_asset(OTHER_TENANT, RELATIONSHIP, asset_id)


# -- reportable class (R026) ---------------------------------------------------------------------------------------------


async def test_wc218_r026_the_reportable_class_halts_raises_the_event_and_records_the_time_with_no_submission() -> None:
    ticks = iter([10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0, 10.0])
    scanner = FakeScanner(
        [ScanVerdict(CLEAR), ScanVerdict(BLOCKED, verdict_class="REPORTABLE", reportable=True, evidence_id="ev-9")]
    )
    rig = build(scanner=scanner)
    rig.service._monotonic = lambda: next(ticks)  # type: ignore[method-assign]
    sequence: list[str] = []
    original_halt, original_raise = rig.halt.halt_relationship, rig.events.raise_event

    async def halt(*args: str) -> None:
        sequence.append("halt")
        await original_halt(*args)

    async def raise_event(*args):  # type: ignore[no-untyped-def]
        sequence.append("event")
        await original_raise(*args)

    rig.halt.halt_relationship = halt  # type: ignore[method-assign]
    rig.events.raise_event = raise_event  # type: ignore[method-assign]
    result = await rig.service.render(request(), RESERVED)
    assert result["state"] == m.QUARANTINED_STATE and sequence == ["halt", "event"]
    assert rig.halt.halts == [(TENANT, RELATIONSHIP, "CSAM_DETECTED")]
    (name, tenant, relationship, details) = rig.events.events[0]
    assert (name, tenant, relationship) == ("CSAM_DETECTED", TENANT, RELATIONSHIP) and details["evidenceId"] == "ev-9"
    (record,) = await rig.repository.quarantine(TENANT, RELATIONSHIP)
    assert record.verdict_to_halt_ms == 0.0 and details["verdictToHaltMs"] == 0.0 and record.verdict_class == "REPORTABLE"
    assert rig.blobs.blobs == {} and rig.proof.records == []
    # nothing in the service can submit outside: the only outbound ports are the halt and the event
    import media.job_service as job_module

    assert not any(word in vars(job_module) for word in ("httpx", "requests", "smtplib"))


async def test_wc218_r026_a_failing_halt_route_still_quarantines_and_still_raises_the_event() -> None:
    from media.fakes import FakeHalt

    scanner = FakeScanner([ScanVerdict(CLEAR), ScanVerdict(BLOCKED, verdict_class="REPORTABLE", reportable=True)])
    rig = build(scanner=scanner)
    rig.service._halt = FakeHalt(fail=True)  # type: ignore[assignment]
    result = await rig.service.render(request(), RESERVED)
    assert result["state"] == m.QUARANTINED_STATE and rig.events.events[0][3]["verdictToHaltMs"] is None
    (record,) = await rig.repository.quarantine(TENANT, RELATIONSHIP)
    assert record.verdict_to_halt_ms is None

    class BrokenEvents:
        async def raise_event(self, *args: object) -> None:
            raise OSError("ce down")

    again = build(scanner=FakeScanner([ScanVerdict(CLEAR), ScanVerdict(BLOCKED, reportable=True)]))
    again.service._events = BrokenEvents()  # type: ignore[assignment]
    assert (await again.service.render(request(), RESERVED))["state"] == m.QUARANTINED_STATE


# -- print presets (R006) ------------------------------------------------------------------------------------------------


def test_wc218_r006_print_presets_are_versioned_rule_set_data_and_no_file_is_planned_without_a_confirmed_size() -> None:
    presets = PrintPresets.load()
    assert presets.version == "1.0.0" and set(presets.products) == {"visiting_card", "flyer", "banner"}
    card = plan_print(presets, product="visiting_card", size_id="88.9x50.8", confirmed_size_id="88.9x50.8")
    assert card.trim_mm == (88.9, 50.8) and card.bleed_mm == 3 and card.file_mm == (94.9, 56.8)  # the pack's 94.9 x 56.8 mm
    assert card.dpi == 300 and card.colour == "CMYK" and card.safe_zone_mm == (3.0, 4.0)
    a4 = plan_print(presets, product="flyer", size_id="A4", confirmed_size_id="A4")
    assert a4.file_mm == (216.0, 303.0)  # "A4 with bleed is 216 x 303 mm"
    banner = plan_print(presets, product="banner", size_id="6x3", confirmed_size_id="6x3")
    assert banner.bleed_mm is None and banner.file_mm is None and banner.printer_margin == "printer_specific"
    assert banner.trim_mm == (1828.8, 914.4) and banner.ppi == (72, 100)
    assert not card.releasable  # no print release until a print-export route exists
    for product, size, confirmed, code in (
        ("visiting_card", None, None, PRINT_PRESET_MISSING),
        ("visiting_card", "nope", "nope", PRINT_PRESET_MISSING),
        ("poster", "A3", "A3", PRINT_PRESET_MISSING),
        ("visiting_card", "88.9x50.8", None, PRINT_SIZE_NOT_CONFIRMED),
        ("visiting_card", "88.9x50.8", "90x54", PRINT_SIZE_NOT_CONFIRMED),
    ):
        with pytest.raises(PrintRefused) as refused:
            plan_print(presets, product=product, size_id=size, confirmed_size_id=confirmed)
        assert refused.value.code == code
    # a changed rule set changes the plan: nothing about sizes lives in code
    changed = json.loads(json.dumps(load_rule_set("print-presets")))
    changed["products"]["flyer"]["bleedMm"] = 5
    assert plan_print(PrintPresets.from_dict(changed), product="flyer", size_id="A5", confirmed_size_id="A5").file_mm == (
        158.0,
        220.0,
    )
    ready = {**changed, "printExportRouteBuilt": True}
    assert plan_print(PrintPresets.from_dict(ready), product="flyer", size_id="A5", confirmed_size_id="A5").releasable
    with pytest.raises(RuleSetError):
        PrintPresets.from_dict({"version": "1", "products": {"x": {}}})


def test_wc218_r006_no_print_size_is_a_constant_in_code() -> None:
    source = (Path(__file__).parents[2] / "src/ai-runtime/media/print_plan.py").read_text(encoding="utf-8")
    assert not re.search(r"\b(88\.9|50\.8|148|210|297)\b", source)


# -- rule sets and settings (R003, R028) --------------------------------------------------------------------------------


def test_wc218_r003_rule_sets_that_are_missing_or_malformed_are_refused() -> None:
    from media.rules import OutputRules, PromptLayer, VendorRegistry

    with pytest.raises(RuleSetError):
        load_rule_set("does-not-exist")
    with pytest.raises(RuleSetError):
        load_rule_set("scanner", Path(__file__).parent)  # a directory with no rule sets
    for factory, bad in (
        (OutputRules.from_dict, {"version": "1", "format": "PNG", "colourSpace": "sRGB"}),
        (OutputRules.from_dict, {"version": "1", "format": "JPEG", "colourSpace": "sRGB", "maxBytes": -1}),
        (VendorRegistry.from_dict, {"version": "1", "rows": [{"kind": "image"}]}),
        (
            VendorRegistry.from_dict,
            {
                "version": "1",
                "rows": [
                    {
                        "kind": "image",
                        "provider": "p",
                        "model": "m",
                        "adapter": "a",
                        "enabled": True,
                        "retiresOn": "soon",
                        "processingRegion": "x",
                        "component": "c",
                    }
                ],
            },
        ),
        (
            PromptLayer.from_dict,
            {"version": "1", "layer": "x", "maxThemeLength": 10, "refuse": [{"code": "c", "patterns": ["("]}]},
        ),
        (ScannerRules.from_dict, {"version": "1"}),
    ):
        with pytest.raises(RuleSetError):
            factory(bad)  # type: ignore[operator]
    assert OutputRules.load().byte_limit == 4_194_304  # the scanner's 4 MB limit governs the stored bytes
    ratio_bad = {**load_rule_set("media-output"), "aspectMin": [4]}
    with pytest.raises(RuleSetError):
        OutputRules.from_dict(ratio_bad)


def test_wc218_r028_media_settings_default_off_and_read_only_exact_true_from_the_environment() -> None:
    assert MediaSettings.from_environ({}) == MediaSettings(False, False)
    on = MediaSettings.from_environ({"DMA_MEDIA_IMAGES_ENABLED": "true", "DMA_MEDIA_UPLOADS_ENABLED": "True"})
    assert on == MediaSettings(True, True)
    for value in ("1", "yes", "", "false", "tru"):
        assert not MediaSettings.from_environ({"DMA_MEDIA_IMAGES_ENABLED": value}).images_enabled


def test_wc218_r017_retention_periods_are_rule_set_data() -> None:
    from media.rules import RetentionRules

    rules = RetentionRules.load()
    assert (rules.draft_discarded_days, rules.relationship_tail_days) == (30, 90)
    changed = RetentionRules.from_dict({**load_rule_set("retention"), "draftDiscardedDays": 7})
    assert changed.draft_discarded_days == 7


def test_wc218_r020_clip_avatar_and_voice_stay_disabled_in_the_shipped_registry() -> None:
    from media.rules import VendorRegistry

    registry = VendorRegistry.load()
    assert {row.kind for row in registry.rows if row.enabled} == set()
    assert {row.kind for row in registry.rows} == {"image", "clip", "avatar", "voice"}
    retired = next(row for row in registry.rows if row.model == "imagen-4.0-fast-generate-001")
    assert retired.retires_on is not None and not retired.enabled
