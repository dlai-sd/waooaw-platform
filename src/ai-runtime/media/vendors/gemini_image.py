# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §1a U1 (GeminiImageAdapter; WC218-R003, R018)
# Implements: architecture/reference/components/dma-mesh-ba-image-vendor-2026-12-10.md §2 (Vertex AI, global endpoint)
# Constitutional basis: C-062, C-063
"""The Vertex AI `generateContent` image adapter. Registry row `enabled` is false until the Founder starts; nothing here is called by default."""

from __future__ import annotations

import base64
from collections.abc import Awaitable, Callable

import httpx

from media.vendors.base import VendorError, VendorOutput

_CLOUD_SCOPE = "https://www.googleapis.com/auth/cloud-platform"
_ASPECTS = frozenset({"1:1", "4:5", "9:16", "16:9"})


class GeminiImageAdapter:
    """Credentials come from ``token_provider`` (resolved inside AIR from the provider registry, ADR-014); this class never stores one."""

    def __init__(
        self,
        project: str,
        model: str,
        token_provider: Callable[[str], Awaitable[str]],
        client: httpx.AsyncClient,
        *,
        timeout: float = 60.0,
    ) -> None:
        self.model = model
        self._project = project
        self._token = token_provider
        self._client = client
        self._timeout = timeout

    @property
    def _url(self) -> str:
        # The model is global-endpoint only: processing is not in India (recorded with every job).
        return (
            f"https://aiplatform.googleapis.com/v1/projects/{self._project}/locations/global/publishers/google/models/"
            f"{self.model}:generateContent"
        )

    async def generate(self, prompt: str, *, aspect: str) -> VendorOutput:
        if aspect not in _ASPECTS:
            raise VendorError("aspect not supported")
        body = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect}},
        }
        try:
            token = await self._token(_CLOUD_SCOPE)
            response = await self._client.post(
                self._url, json=body, headers={"Authorization": f"Bearer {token}"}, timeout=self._timeout
            )
        except httpx.HTTPError as error:
            raise VendorError("vendor transport error") from error
        if response.status_code != 200:
            raise VendorError(f"vendor status {response.status_code}")
        try:
            for candidate in response.json()["candidates"]:
                for part in candidate["content"]["parts"]:
                    inline = part.get("inlineData")
                    if inline and str(inline.get("mimeType", "")).startswith("image/"):
                        return VendorOutput(base64.b64decode(inline["data"], validate=True), str(inline["mimeType"]))
        except (ValueError, KeyError, TypeError) as error:
            raise VendorError("vendor response unreadable") from error
        raise VendorError("vendor returned no image")
