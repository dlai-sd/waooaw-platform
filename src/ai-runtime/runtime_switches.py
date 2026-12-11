# Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (package W2, Founder runtime switches, WC-219 session addition 1)
# Constitutional basis: C-059, C-063, C-088
"""The Founder's runtime switches as AI Runtime sees them: the environment value, overlaid by a 15 second poll of Business Platform.

A failed poll keeps the last good answer, or the environment value when there has been none: it never invents a value and never turns
anything on. A value that is not exactly one of the closed words is ignored. No secret is part of any value.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable, Iterator, Mapping
from typing import Final

logger = logging.getLogger(__name__)

POLL_SECONDS: Final = 15.0
# The five switches that apply live (feature_settings key -> the environment names this service reads them under).
SWITCH_ENVIRONMENT: Final[dict[str, tuple[str, ...]]] = {
    "dma_scheduler_enabled": ("Scheduler__Enabled", "DMA_SCHEDULER_ENABLED"),
    "dma_policy_checks_enabled": ("DMA_POLICY_CHECKS_ENABLED",),
    "dma_media_images_enabled": ("DMA_MEDIA_IMAGES_ENABLED",),
    "dma_media_uploads_enabled": ("DMA_MEDIA_UPLOADS_ENABLED",),
    "dma_media_image_vendor": ("MEDIA_IMAGE_VENDOR",),
}
CLOSED_WORDS: Final[dict[str, tuple[str, ...]]] = {
    "dma_media_image_vendor": ("NONE", "GEMINI_IMAGE"),
}
BOOLEAN_WORDS: Final = ("true", "false")

Fetch = Callable[[], Awaitable[Mapping[str, str]]]


def acceptable(key: str, value: object) -> bool:
    """Only a known key with exactly one of its closed words is read; everything else is ignored."""
    if key not in SWITCH_ENVIRONMENT or not isinstance(value, str):
        return False
    return value in CLOSED_WORDS.get(key, BOOLEAN_WORDS)


class RuntimeSwitches:
    def __init__(self, fetch: Fetch | None = None) -> None:
        self._fetch = fetch
        self._values: dict[str, str] = {}
        self.failures = 0

    async def refresh(self) -> bool:
        if self._fetch is None:
            return False
        try:
            raw = await self._fetch()
        except Exception as error:  # keep what we have: the environment value, or the last answer
            self.failures += 1
            logger.warning("runtime switches unavailable: %s", type(error).__name__)
            return False
        self._values = {key: value for key, value in raw.items() if acceptable(key, value)}
        self.failures = 0
        return True

    def value(self, key: str) -> str | None:
        return self._values.get(key)

    def overlay(self, base: Mapping[str, str]) -> Mapping[str, str]:
        return EnvironmentOverlay(base, self)

    async def run(self, stop: asyncio.Event, interval: float = POLL_SECONDS) -> None:
        while not stop.is_set():
            await self.refresh()
            try:
                await asyncio.wait_for(stop.wait(), timeout=interval)
            except TimeoutError:
                pass


class EnvironmentOverlay(Mapping[str, str]):
    """The environment, with each live switch read through the latest runtime value; every other name is the environment's own."""

    def __init__(self, base: Mapping[str, str], switches: RuntimeSwitches) -> None:
        self._base = base
        self._switches = switches
        self._names = {name: key for key, names in SWITCH_ENVIRONMENT.items() for name in names}

    def __getitem__(self, name: str) -> str:
        key = self._names.get(name)
        if key is not None and (value := self._switches.value(key)) is not None:
            return value
        return self._base[name]

    def __iter__(self) -> Iterator[str]:
        seen = set(self._base)
        yield from seen
        for name, key in self._names.items():
            if name not in seen and self._switches.value(key) is not None:
                yield name

    def __len__(self) -> int:
        return sum(1 for _ in self)
