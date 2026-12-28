# Implements: architecture/reference/components/dma-group-e-media-build-pack.md §6 and §8 (proof record, ADR-044 split; WC218-R025, R027)
# Constitutional basis: C-023, C-061, C-063
"""The proof record is written before the asset is stored. It holds ids, digests, verdict names and versions only: no image, no prompt, no category payload."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

_ALLOWED = frozenset(
    {
        "jobId",
        "assetId",
        "tenantId",
        "relationshipId",
        "digest",
        "vendorOutputDigest",
        "vendor",
        "rung",
        "kind",
        "scanVerdict",
        "scanEvidenceId",
        "scanRuleSetVersion",
        "labelRuleSetVersion",
        "labelState",
        "textInspection",
        "processingRegions",
        "recordedAt",
    }
)


class ProofRejected(ValueError):  # noqa: N818
    """The record carried a field, or a value, that the proof store never holds."""


@dataclass(frozen=True)
class ProofRecord:
    fields: dict[str, Any]


class ProofStore(Protocol):  # pragma: no cover
    async def write(self, record: ProofRecord) -> str: ...


def _scalar(value: Any) -> bool:
    return value is None or isinstance(value, (str, int, float, bool))


def validate(record: ProofRecord) -> None:
    for key, value in record.fields.items():
        if key not in _ALLOWED:
            raise ProofRejected(f"field {key} is not a proof field")
        if isinstance(value, dict):
            if not all(isinstance(k, str) and _scalar(v) for k, v in value.items()):
                raise ProofRejected(f"field {key} holds a non-scalar value")
        elif not _scalar(value):
            raise ProofRejected(f"field {key} holds a non-scalar value")  # bytes and lists never belong in the proof store


class InMemoryProofStore:
    def __init__(self, *, fail: bool = False) -> None:
        self.records: list[dict[str, Any]] = []
        self.fail = fail

    async def write(self, record: ProofRecord) -> str:
        validate(record)
        if self.fail:
            raise OSError("proof store unavailable")
        self.records.append(dict(record.fields))
        return f"proof_{len(self.records)}"
