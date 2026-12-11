# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §13 stage 1 (fakes for the Docker stage; WC218-R010, R021, R026)
# Constitutional basis: C-023, C-058
"""Fakes of the media job's ports. They record calls and never hold bytes."""

from __future__ import annotations

from typing import Any

from media import jpeg


class FakeApprovals:
    def __init__(self, approved: set[str] | None = None) -> None:
        self.approved = approved if approved is not None else set()
        self.asked: list[tuple[str, str | None]] = []

    async def is_approved(self, tenant: str, relationship: str, artifact_id: str, digest: str | None = None) -> bool:
        self.asked.append((artifact_id, digest))
        return artifact_id in self.approved


class FakeMeter:
    """Prices come from the test, as the Thread Catalog's would; ``None`` is `price_unknown`."""

    def __init__(self, prices: dict[str, int | None] | None = None) -> None:
        self.prices = prices if prices is not None else {"media.image": 360}
        self.settled: list[tuple[str, str, str, int, int]] = []
        self.released: list[tuple[str, str]] = []
        self.absorbed: list[tuple[str, str, int]] = []
        self.fail_settle = False

    async def unit_price_paise(self, component: str) -> int | None:
        return self.prices.get(component)

    async def settle(self, reservation_id: str, key: str, component: str, units: int, cost_paise: int) -> None:
        if self.fail_settle:
            raise OSError("billing unavailable")
        self.settled.append((reservation_id, key, component, units, cost_paise))

    async def release(self, reservation_id: str, key: str) -> None:
        self.released.append((reservation_id, key))

    async def absorb(self, key: str, component: str, units: int) -> None:
        self.absorbed.append((key, component, units))


class FakeHalt:
    def __init__(self, *, fail: bool = False) -> None:
        self.halts: list[tuple[str, str, str]] = []
        self.fail = fail

    async def halt_relationship(self, tenant: str, relationship: str, reason: str) -> None:
        if self.fail:
            raise OSError("halt route unavailable")
        self.halts.append((tenant, relationship, reason))


class FakeEvents:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, str, dict[str, Any]]] = []

    async def raise_event(self, name: str, tenant: str, relationship: str, details: dict[str, Any]) -> None:
        self.events.append((name, tenant, relationship, details))


class FakeVisibleLabelRenderer:
    """Stands in for a pixel renderer: it adds a COM marker so the output differs, which is all the tests need to see."""

    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self.calls: list[tuple[str, str]] = []

    def render(self, data: bytes, wording: str, placement: str) -> bytes:
        if self.fail:
            raise RuntimeError("renderer failed")
        self.calls.append((wording, placement))
        return jpeg.SOI + jpeg.make_segment(0xFE, f"visible:{wording}".encode()) + data[2:]
