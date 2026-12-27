# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R042 (P1.9 expertise assets: applicability, conflict precedence, freshness, refusal)
# Constitutional basis: C-059, C-101
"""Which expertise asset applies, and what to do when assets disagree or are stale (specification Part III.3, IR3-22).

Pure functions over asset descriptors; nothing here reads a file, names a trade or a model. An asset is considered only when it is ADMITTED; it applies only when
its jurisdiction, business type and effective dates match the relationship and the date. Precedence is compliance first, then appendix, archetype, shared. Two
applicable assets of the same level that take different positions on one topic are a conflict: the answer is refused or stated with its uncertainty, never
silently chosen. An asset past its review-by date is disclosed as stale for an ordinary claim and refused for a regulated claim."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

ADMITTED = "ADMITTED"
PRECEDENCE: tuple[str, ...] = ("COMPLIANCE", "APPENDIX", "ARCHETYPE", "SHARED")


@dataclass(frozen=True)
class AssetScope:
    asset_id: str
    level: str  # COMPLIANCE | APPENDIX | ARCHETYPE | SHARED
    status: str
    topic_key: str
    position: str  # the stance the asset takes on the topic (compared for conflict)
    jurisdictions: tuple[str, ...] = ()  # empty means any
    business_types: tuple[str, ...] = ()  # empty means any
    effective_from: date | None = None
    effective_until: date | None = None
    review_by: date | None = None


@dataclass(frozen=True)
class RelationshipContext:
    jurisdiction: str
    business_type: str


@dataclass(frozen=True)
class Resolution:
    outcome: str  # APPLIED | CONFLICT_REFUSED | NONE_APPLICABLE | STALE_REFUSED
    asset_id: str | None
    disclosures: tuple[str, ...] = ()
    rejected: tuple[tuple[str, str], ...] = ()


def not_applicable_reason(asset: AssetScope, context: RelationshipContext, on: date) -> str | None:
    """None when the asset applies, otherwise the closed reason it does not."""
    if asset.status != ADMITTED:
        return "NOT_ADMITTED"
    if asset.level not in PRECEDENCE:
        return "UNKNOWN_LEVEL"
    if asset.jurisdictions and context.jurisdiction not in asset.jurisdictions:
        return "JURISDICTION_MISMATCH"
    if asset.business_types and context.business_type not in asset.business_types:
        return "BUSINESS_TYPE_MISMATCH"
    if asset.effective_from is not None and on < asset.effective_from:
        return "NOT_YET_EFFECTIVE"
    if asset.effective_until is not None and on > asset.effective_until:
        return "NO_LONGER_EFFECTIVE"
    return None


def resolve(
    assets: Sequence[AssetScope], context: RelationshipContext, on: date, topic_key: str, *, regulated_claim: bool = False
) -> Resolution:
    """Choose the asset that governs one topic for one relationship on one date."""
    rejected: list[tuple[str, str]] = []
    candidates: list[AssetScope] = []
    for asset in assets:
        if asset.topic_key != topic_key:
            continue
        reason = not_applicable_reason(asset, context, on)
        if reason is None:
            candidates.append(asset)
        else:
            rejected.append((asset.asset_id, reason))
    if not candidates:
        return Resolution("NONE_APPLICABLE", None, rejected=tuple(rejected))
    for level in PRECEDENCE:
        at_level = [a for a in candidates if a.level == level]
        if not at_level:
            continue
        if len({a.position for a in at_level}) > 1:
            return Resolution("CONFLICT_REFUSED", None, ("EQUAL_LEVEL_CONFLICT",), tuple(rejected))
        chosen = sorted(at_level, key=lambda a: a.asset_id)[0]
        if chosen.review_by is not None and on > chosen.review_by:
            if regulated_claim:
                return Resolution("STALE_REFUSED", None, ("STALE_FOR_REGULATED_CLAIM",), tuple(rejected))
            return Resolution("APPLIED", chosen.asset_id, ("STALE_DISCLOSED",), tuple(rejected))
        return Resolution("APPLIED", chosen.asset_id, (), tuple(rejected))
    return Resolution("NONE_APPLICABLE", None, rejected=tuple(rejected))
