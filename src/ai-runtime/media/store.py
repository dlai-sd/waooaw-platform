# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §7 (MediaAssetStore; WC218-R001, R016, R017, R024)
# Implements: architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md §5 (private container, Azure AD only, no SAS)
# Constitutional basis: C-061, C-063
"""The asset store: content-addressed, private, written only by AIR and read by BP for delivery. No URL is ever made here."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import quote

import httpx

_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]{0,63}")
_DIGEST = re.compile(r"[0-9a-f]{64}")
AIR_WRITER = "AIR_WRITER"
BP_READER = "BP_READER"
_BLOB_API_VERSION = "2023-11-03"
_STORAGE_SCOPE = "https://storage.azure.com/.default"


class AccessDenied(Exception):  # noqa: N818
    """No anonymous read, no write by a reader, no listing by a customer."""


class AssetNotFound(Exception):  # noqa: N818
    """The asset does not exist for that tenant and relationship (another tenant's asset is simply not found)."""


@dataclass(frozen=True)
class StoreCaller:
    """The workload identity of the caller as the signed call established it. ``role`` is `AIR_WRITER` or `BP_READER`."""

    role: str


class BlobPort(Protocol):  # pragma: no cover
    async def put(self, key: str, data: bytes) -> None: ...

    async def get(self, key: str) -> bytes | None: ...

    async def delete(self, key: str) -> bool: ...

    async def list_prefix(self, prefix: str) -> list[str]: ...


class InMemoryBlobPort:
    """The blob emulator of the Docker stage."""

    def __init__(self) -> None:
        self.blobs: dict[str, bytes] = {}

    async def put(self, key: str, data: bytes) -> None:
        self.blobs[key] = bytes(data)

    async def get(self, key: str) -> bytes | None:
        return self.blobs.get(key)

    async def delete(self, key: str) -> bool:
        return self.blobs.pop(key, None) is not None

    async def list_prefix(self, prefix: str) -> list[str]:
        return sorted(key for key in self.blobs if key.startswith(prefix))


class AzureBlobPort:
    """Blob REST with a managed-identity bearer token. The account URL carries no SAS and no key; requests never do either."""

    def __init__(
        self, account_url: str, container: str, token_provider: Callable[[str], Awaitable[str]], client: httpx.AsyncClient
    ) -> None:
        if not account_url.startswith("https://") or any(mark in account_url for mark in ("?", "sig=", "@")):
            raise ValueError("the store URL must be a plain https account URL with no SAS or key")
        if not re.fullmatch(r"[a-z0-9-]{3,63}", container):
            raise ValueError("container name is not valid")
        self._base = f"{account_url.rstrip('/')}/{container}"
        self._token = token_provider
        self._client = client

    async def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {await self._token(_STORAGE_SCOPE)}",
            "x-ms-version": _BLOB_API_VERSION,
            **(extra or {}),
        }

    async def put(self, key: str, data: bytes) -> None:
        headers = await self._headers({"x-ms-blob-type": "BlockBlob", "Content-Type": "application/octet-stream"})
        response = await self._client.put(f"{self._base}/{quote(key)}", content=data, headers=headers)
        if response.status_code not in (200, 201):
            raise OSError(f"blob put failed with status {response.status_code}")

    async def get(self, key: str) -> bytes | None:
        response = await self._client.get(f"{self._base}/{quote(key)}", headers=await self._headers())
        if response.status_code == 404:
            return None
        if response.status_code != 200:
            raise OSError(f"blob get failed with status {response.status_code}")
        return response.content

    async def delete(self, key: str) -> bool:
        response = await self._client.delete(f"{self._base}/{quote(key)}", headers=await self._headers())
        if response.status_code == 404:
            return False
        if response.status_code not in (200, 202):
            raise OSError(f"blob delete failed with status {response.status_code}")
        return True

    async def list_prefix(self, prefix: str) -> list[str]:
        response = await self._client.get(
            f"{self._base}?restype=container&comp=list&prefix={quote(prefix)}", headers=await self._headers()
        )
        if response.status_code != 200:
            raise OSError(f"blob list failed with status {response.status_code}")
        return re.findall(r"<Name>([^<]+)</Name>", response.text)


def valid_id(value: str) -> bool:
    return _ID.fullmatch(value) is not None


def _valid(tenant: str, relationship: str, digest: str | None = None) -> None:
    if not (valid_id(tenant) and valid_id(relationship)):
        raise ValueError("tenant and relationship must be plain ids")
    if digest is not None and not _DIGEST.fullmatch(digest):
        raise ValueError("digest must be 64 hex characters")


def asset_key(tenant: str, relationship: str, digest: str) -> str:
    """`/{tenant}/{relationship}/{digest}` without the leading slash: content-addressed, so no cross-tenant deduplication."""
    _valid(tenant, relationship, digest)
    return f"{tenant}/{relationship}/{digest}"


class MediaAssetStore:
    def __init__(self, blobs: BlobPort) -> None:
        self._blobs = blobs

    @staticmethod
    def _require(caller: StoreCaller | None, *roles: str) -> None:
        if caller is None or caller.role not in roles:
            raise AccessDenied("caller may not use the asset store this way")

    async def put(self, caller: StoreCaller | None, tenant: str, relationship: str, digest: str, data: bytes) -> str:
        self._require(caller, AIR_WRITER)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("the bytes do not match the digest they are stored under")
        key = asset_key(tenant, relationship, digest)
        await self._blobs.put(key, data)
        return key

    async def read(self, caller: StoreCaller | None, tenant: str, relationship: str, digest: str) -> bytes:
        self._require(caller, AIR_WRITER, BP_READER)
        data = await self._blobs.get(asset_key(tenant, relationship, digest))
        if data is None:
            raise AssetNotFound("no such asset")
        return data

    async def delete(self, caller: StoreCaller | None, tenant: str, relationship: str, digest: str) -> bool:
        self._require(caller, AIR_WRITER)
        return await self._blobs.delete(asset_key(tenant, relationship, digest))

    async def delete_relationship(self, caller: StoreCaller | None, tenant: str, relationship: str) -> list[str]:
        """Erasure: remove everything under the relationship's prefix and list it again to confirm it is empty. Returns the digests removed."""
        self._require(caller, AIR_WRITER)
        _valid(tenant, relationship)
        prefix = f"{tenant}/{relationship}/"
        removed = []
        for key in await self._blobs.list_prefix(prefix):
            if await self._blobs.delete(key):
                removed.append(key.removeprefix(prefix))
        if await self._blobs.list_prefix(prefix):
            raise OSError("the prefix is not empty after erasure")
        return removed
