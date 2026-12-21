"""Target field identity: the exact field a baseline and a later observation are about."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §4 (target field identity)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R031
# Constitutional basis: C-049, C-059

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlsplit

from .evidence import EvidenceError, require_text


@dataclass(frozen=True)
class TargetIdentity:
    """Page URL, stable locator, field meaning and extraction method (with its version). All are required."""

    page_url: str
    locator: str
    field_meaning: str
    extraction_method: str
    extraction_method_version: str

    def __post_init__(self) -> None:
        for name in ("page_url", "locator", "field_meaning", "extraction_method", "extraction_method_version"):
            require_text(getattr(self, name), name)
        parts = urlsplit(self.page_url)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise EvidenceError("page_url must be an ordinary public http or https URL")
        if parts.username or parts.password:
            raise EvidenceError("page_url must not carry credentials")


def identity_mismatches(baseline: TargetIdentity, later: TargetIdentity) -> tuple[str, ...]:
    """Which parts of the identity differ. Any difference makes the comparison INDETERMINATE, never an approximate match."""
    return tuple(
        name
        for name in ("page_url", "locator", "field_meaning", "extraction_method", "extraction_method_version")
        if getattr(baseline, name) != getattr(later, name)
    )
