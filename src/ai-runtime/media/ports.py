# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §8 (ports of the media gateway)
# Constitutional basis: C-023, C-058, C-088
"""The interfaces the media job calls out through. Each has a fake in ``media.fakes``; the platform's real ones are wired by the lead."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol


class ApprovalPort(Protocol):  # pragma: no cover
    """Whether the platform holds an artifact as approved for this relationship (and, for a brief, for that digest). An id typed by a skill is only a claim."""

    async def is_approved(self, tenant: str, relationship: str, artifact_id: str, digest: str | None = None) -> bool: ...


class MeterPort(Protocol):  # pragma: no cover
    """Offering usage (pack M). The price is the Thread Catalog's; this service holds no rupee amount."""

    async def unit_price_paise(self, component: str) -> int | None: ...

    async def settle(self, reservation_id: str, key: str, component: str, units: int, cost_paise: int) -> None: ...

    async def release(self, reservation_id: str, key: str) -> None: ...

    async def absorb(self, key: str, component: str, units: int) -> None:
        """A platform-absorbed line (a discarded render is never charged to the owner)."""


class HaltPort(Protocol):  # pragma: no cover
    async def halt_relationship(self, tenant: str, relationship: str, reason: str) -> None: ...


class EventPort(Protocol):  # pragma: no cover
    """The Constitutional Engine's event path (change CE-3 adds `CSAM_DETECTED`; this is built against a fake until it exists)."""

    async def raise_event(self, name: str, tenant: str, relationship: str, details: dict[str, Any]) -> None: ...


class BytesTextReader(Protocol):  # pragma: no cover
    """Reads the text visible in a rendered image (OCR or a vision review). Returns the lines it found, or None when it could not read the image."""

    def read(self, data: bytes) -> Sequence[str] | None: ...


class ImageTranscoder(Protocol):  # pragma: no cover
    """The crop or upscale step the model's 1K output needs to reach Meta's range. Needs an imaging library, so it is a port."""

    def fit(self, data: bytes, aspect: str) -> bytes: ...
