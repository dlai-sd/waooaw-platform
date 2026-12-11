# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §13 and §6.2 (flags; WC218-R020, R028)
# Constitutional basis: C-061
"""The media settings AIR reads from its environment. Both are off until the Founder authorises more; the closed keys are
``dma_media_images_enabled`` and ``dma_media_uploads_enabled`` (WC-212), which feature-settings.tf maps to these names."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

ENV_IMAGES = "DMA_MEDIA_IMAGES_ENABLED"
ENV_UPLOADS = "DMA_MEDIA_UPLOADS_ENABLED"


def _flag(environ: Mapping[str, str], name: str) -> bool:
    return environ.get(name, "").strip().lower() == "true"


@dataclass(frozen=True)
class MediaSettings:
    images_enabled: bool = False
    uploads_enabled: bool = False

    @classmethod
    def from_environ(cls, environ: Mapping[str, str]) -> MediaSettings:
        return cls(images_enabled=_flag(environ, ENV_IMAGES), uploads_enabled=_flag(environ, ENV_UPLOADS))
