# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §8 and §13 stage 1 (fake vendor; WC218-R021)
# Constitutional basis: C-062
"""A fake vendor: deterministic structural JPEGs and programmable failures. It makes no network call and holds no credential."""

from __future__ import annotations

from media import jpeg
from media.vendors.base import VendorError, VendorOutput

_SIZES = {"1:1": (1080, 1080), "4:5": (1080, 1350), "9:16": (810, 1440), "16:9": (1440, 810)}


class FakeVendor:
    def __init__(self, model: str = "fake-image-1", *, fail_times: int = 0, size: tuple[int, int] | None = None) -> None:
        self.model = model
        self.calls = 0
        self.prompts: list[str] = []
        self._fail_times = fail_times
        self._size = size
        self.vendor_signature = jpeg.make_segment(0xEB, b"JP\x00\x00\x00\x00\x00\x01\x00\x00\x00\x20jumbc2pa-vendor-manifest")

    async def generate(self, prompt: str, *, aspect: str) -> VendorOutput:
        self.calls += 1
        self.prompts.append(prompt)
        if self.calls <= self._fail_times:
            raise VendorError("fake vendor failure")
        width, height = self._size or _SIZES[aspect]
        # Each call differs by the call count in the scan data so digests differ; the vendor's own manifest segment rides along.
        data = jpeg.minimal_jpeg(width, height, extra=self.vendor_signature)
        return VendorOutput(data[:-2] + self.calls.to_bytes(2, "big") + jpeg.EOI, "image/jpeg")
