"""The observation source registry: which sources can be read, and under what policy. A closed list in code, rows from Business Platform."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §4, §6 and §8 (ObservationSourceRegistry, GC-R002, GC-R012, GC-R018)
# Implements: adr/ADR-063-skill-tool-surface-and-fetch-worker.md section 2 (provider rows with a source policy)
# Constitutional basis: C-041, C-062, C-091
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any, Protocol

SOURCE_NOT_ENABLED = "source_not_enabled"
GOOGLE_DERIVED = "google_derived"
GOOGLE_RETENTION_DAYS = 30

# The only sources the first build can ever select. Everything else in pack C section 4 is NO, AFTER an unmet step or unverified,
# and is refused in every environment whatever a registry row says (GC-R012): `instagram.public_profile`, `facebook.page_public`,
# `google.business_profile`, `meta.page_insights`, `search_console`, `analytics`, `search.local_results`, directories and
# `meta.ad_library` are deliberately absent.
SELECTABLE_SOURCES = frozenset(
    {
        "youtube.public",
        "instagram.connected_media",
        "google.place_public",
        "site.audit",
        "google.place_search",
        "google.connected",
    }
)
# Selectable only once a terms check is recorded on the row (GC-R018).
TERMS_CHECK_REQUIRED = frozenset({"google.place_search"})
# Sources whose results are Google-derived: kept 30 days, never returned to another relationship.
GOOGLE_DERIVED_SOURCES = frozenset({"google.place_public", "google.place_search", "google.connected"})
# The Thread Catalog unit of each source (WC-212 catalogue SQL). `google.place_search` has no unit yet, so it stays off until the Founder adds one.
SOURCE_UNITS = {
    "youtube.public": "observation.read.youtube_public",
    "instagram.connected_media": "observation.read.instagram_media",
    "google.place_public": "observation.read.google_place",
    "site.audit": "observation.read.site_audit",
    "google.place_search": "observation.read.google_place_search",
    "google.connected": "observation.read.google_connected",
}
PLACE_SEARCH_LABEL = "place search order, not the local pack"


class SourceNotEnabledError(Exception):
    """No registry row, no active Thread Catalog unit, or a source the build never selects. No call is made."""


@dataclass(frozen=True)
class SourceRow:
    source: str
    access: str
    cache_ttl_hours: int
    retention_days: int | None
    thread_unit: str
    terms_checked: bool = False
    target_classes: frozenset[str] = frozenset()

    @property
    def google_derived(self) -> bool:
        return self.source in GOOGLE_DERIVED_SOURCES


class RegistryRows(Protocol):  # pragma: no cover
    """Business Platform's provider rows with `provider_kind: observation` and their source policy, over a signed internal route."""

    def rows(self) -> Mapping[str, Mapping[str, Any]]: ...


class ObservationSourceRegistry:
    def __init__(self, rows: RegistryRows, unit_active: Callable[[str], bool], *, fetch_worker_qualified: bool = False) -> None:
        self._rows = rows
        self._unit_active = unit_active
        self._fetch_worker_qualified = fetch_worker_qualified

    def resolve(self, source: str, *, competitor: bool = False) -> SourceRow:
        if source not in SELECTABLE_SOURCES:
            raise SourceNotEnabledError(source)
        raw = self._rows.rows().get(source)
        if raw is None:
            raise SourceNotEnabledError(source)
        unit = SOURCE_UNITS[source]
        # The unit must exist, be authorised by the Founder and be active before the source is enabled (C-091, FD-15).
        if raw.get("threadUnit") != unit or not self._unit_active(unit):
            raise SourceNotEnabledError(source)
        row = SourceRow(
            source=source,
            access=str(raw["access"]),
            cache_ttl_hours=int(raw["cacheTtlHours"]),
            retention_days=GOOGLE_RETENTION_DAYS if source in GOOGLE_DERIVED_SOURCES else raw.get("retentionDays"),
            thread_unit=unit,
            terms_checked=bool(raw.get("termsChecked", False)),
            target_classes=frozenset(raw.get("targetClasses", [])),
        )
        if source in TERMS_CHECK_REQUIRED and not row.terms_checked:
            raise SourceNotEnabledError(source)
        # A competitor site is read only after the fetch worker and its qualification exist (GC-R019).
        if source == "site.audit" and competitor and not self._fetch_worker_qualified:
            raise SourceNotEnabledError(source)
        return row
