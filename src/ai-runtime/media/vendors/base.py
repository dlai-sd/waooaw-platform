# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §8 (MediaVendorAdapter) and §9
# Constitutional basis: C-062, C-063
"""One adapter per vendor behind one interface. The adapter holds a token provider, never a key; DMA never sees an adapter."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class VendorOutput:
    data: bytes
    mime_type: str


class VendorError(Exception):
    """The vendor call failed. The message never carries the prompt or a credential."""


class MediaVendorAdapter(Protocol):  # pragma: no cover
    model: str

    async def generate(self, prompt: str, *, aspect: str) -> VendorOutput: ...
