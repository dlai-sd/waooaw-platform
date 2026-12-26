# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R014 to R019 (B1 to B6: knowledge gaps, source policy, verification, applicability, use)
# Constitutional basis: C-059, C-063, C-101
"""Industry knowledge as a mechanism, not as content.

A professional supplies a *knowledge policy* (source classes and the host rules that recognise them, which kinds of claim are higher risk and what source
each needs, the dimensions of knowledge worth having and their weights). This module reads that policy and does the same work for any industry: ranks what is
still unknown, admits or refuses a source, checks a claim a model extracted against the page it came from, decides how a checked claim may be used, and
shapes it for storage. It holds no industry fact, names no profession and fetches nothing itself: the pages come from the platform's own safe fetch, and the
model proposes claims and quotes; here they are checked, never trusted.

Verification levels are never merged: level 1 is the deterministic checks every claim gets; level 2 is a second independent admitted source (or the
regulator's own page for a regulatory claim) and is required only for higher-risk claims.
"""

from __future__ import annotations

import hashlib
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from urllib.parse import urlsplit

HIGHER, LOWER = "HIGHER", "LOWER"
STATE_AS_FACT, HEDGE, ASK, REFER, DO_NOT_USE = "STATE_AS_FACT", "HEDGE", "ASK", "REFER_TO_A_QUALIFIED_PERSON", "DO_NOT_USE"
PUBLIC_INDUSTRY, RELATIONSHIP = "PUBLIC_INDUSTRY", "RELATIONSHIP"
UNCLASSIFIED = "UNCLASSIFIED"


@dataclass(frozen=True)
class Policy:
    classes: tuple[Mapping[str, object], ...]
    claim_kinds: Mapping[str, Mapping[str, object]]
    dimensions: tuple[Mapping[str, object], ...]
    freshness_days: int
    refused_page_properties: frozenset[str]

    @classmethod
    def from_document(cls, document: Mapping[str, object]) -> Policy:
        classes = document.get("sourceClasses")
        kinds = document.get("claimKinds")
        if not isinstance(classes, list) or not isinstance(kinds, Mapping):
            raise ValueError("knowledge policy: sourceClasses and claimKinds are required")
        return cls(
            tuple(sorted((c for c in classes if isinstance(c, Mapping)), key=lambda item: int(item.get("rank", 99)))),  # type: ignore[call-overload]
            {str(name): value for name, value in kinds.items() if isinstance(value, Mapping)},
            tuple(d for d in document.get("knowledgeDimensions", []) if isinstance(d, Mapping)),  # type: ignore[union-attr]
            int(document.get("freshnessWindowDays", 365)),  # type: ignore[call-overload]
            frozenset(str(item) for item in document.get("refusedPageProperties", [])),  # type: ignore[union-attr]
        )

    def admitted(self, source_class: str) -> bool:
        return any(c.get("id") == source_class and c.get("admitted") is True for c in self.classes)


def classify_source(url: str, policy: Policy) -> str:
    """The class of a source from its host and the policy's rules; `UNCLASSIFIED` when no rule matches (never admitted)."""
    host = (urlsplit(url).hostname or "").lower()
    for source_class in policy.classes:
        suffixes = [str(s).lower() for s in source_class.get("hostSuffixes", [])]  # type: ignore[union-attr]
        if any(host.endswith(suffix) for suffix in suffixes):
            return str(source_class["id"])
    for source_class in policy.classes:
        words = [str(w).lower() for w in source_class.get("hostContains", [])]  # type: ignore[union-attr]
        if any(word in host for word in words):
            return str(source_class["id"])
    return UNCLASSIFIED


def admit_source(url: str, claim_kind: str, policy: Policy, *, page_properties: Collection[str] = ()) -> tuple[bool, str]:
    """Whether a source may back a claim of this kind, and the reason. Only public HTTPS, an admitted class, a page without a refused property, and for a
    claim kind that names the classes it needs, one of those classes."""
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname:
        return False, "NOT_HTTPS"
    refused = sorted(set(page_properties) & policy.refused_page_properties)
    if refused:
        return False, f"PAGE_{refused[0].upper()}"
    source_class = classify_source(url, policy)
    if not policy.admitted(source_class):
        return False, f"CLASS_NOT_ADMITTED:{source_class}"
    required = [str(c) for c in policy.claim_kinds.get(claim_kind, {}).get("requiredClass", [])]  # type: ignore[union-attr]
    if required and source_class not in required:
        return False, f"CLASS_NOT_AUTHORITY_FOR:{claim_kind}"
    return True, source_class


@dataclass(frozen=True)
class Claim:
    text: str
    quote: str
    url: str
    retrieved_on: date
    kind: str
    source_date: date | None = None
    drives_costly_step: bool = False
    low_confidence: bool = False
    scope: Mapping[str, str] = field(
        default_factory=dict
    )  # where, who and what this claim holds for: place, size, channel, regulated scope


def risk_of(claim: Claim, policy: Policy, *, contradicted: bool = False) -> str:
    """HIGHER for a regulatory, legal, health or financial claim, one a costly step depends on, and anything contradicted or low-confidence."""
    declared = str(
        policy.claim_kinds.get(claim.kind, {}).get("risk", HIGHER)
    )  # an unknown kind is treated as higher risk, never lower
    return HIGHER if declared == HIGHER or claim.drives_costly_step or claim.low_confidence or contradicted else LOWER


def _fold(text: str) -> str:
    return " ".join(text.split()).casefold()


@dataclass(frozen=True)
class Verification:
    level: int  # 0 failed level 1, 1 passed level 1, 2 also passed level 2
    risk: str
    failures: tuple[str, ...] = ()
    regulated: bool = False  # the claim kind names the source classes that are its authority (regulatory, legal, health)


def verify(
    claim: Claim,
    page_text: str,
    policy: Policy,
    *,
    today: date,
    page_properties: Collection[str] = (),
    contradicting: Sequence[str] = (),
    corroborating: Sequence[tuple[str, str]] = (),
) -> Verification:
    """Level 1 for every claim: an admitted source of the right class, the exact quote in the retrieved page, a source date inside the freshness window,
    and no admitted source against it. Level 2 only for a higher-risk claim: a second independent admitted source (another host) whose page holds the
    same quote text, given as (url, page text) in `corroborating`; for a regulatory claim the source of level 1 must already be the regulator's own page."""
    failures: list[str] = []
    admitted, reason = admit_source(claim.url, claim.kind, policy, page_properties=page_properties)
    if not admitted:
        failures.append(reason)
    if not claim.quote.strip() or _fold(claim.quote) not in _fold(page_text):
        failures.append("QUOTE_NOT_IN_PAGE")
    if claim.source_date is None:
        failures.append("PAGE_UNDATED")
    elif (today - claim.source_date).days > policy.freshness_days:
        failures.append("STALE_SOURCE")
    if contradicting:
        failures.append("CONTRADICTED")
    risk = risk_of(claim, policy, contradicted=bool(contradicting))
    regulated = bool(policy.claim_kinds.get(claim.kind, {}).get("requiredClass"))
    if failures:
        return Verification(0, risk, tuple(failures), regulated)
    if risk == LOWER:
        return Verification(1, risk, (), regulated)
    host = (urlsplit(claim.url).hostname or "").lower()
    for url, text in corroborating:
        other = (urlsplit(url).hostname or "").lower()
        if other and other != host and admit_source(url, claim.kind, policy)[0] and _fold(claim.quote) in _fold(text):
            return Verification(2, risk, (), regulated)
    return Verification(1, risk, (), regulated)


def tally(verifications: Sequence[Verification]) -> dict[str, int]:
    """Counts per level, reported side by side and never merged into one number."""
    return {
        "failed": sum(v.level == 0 for v in verifications),
        "level1": sum(v.level == 1 for v in verifications),
        "level2": sum(v.level == 2 for v in verifications),
    }


def rank_gaps(policy: Policy, covered: Collection[str], signals: Collection[str] = ()) -> list[dict[str, object]]:
    """The dimensions of knowledge still missing, ranked by weight; a dimension the business's own signals raise (a regulated trade, say) is lifted. Each
    entry carries the question to acquire it with and the reason it ranks where it does."""
    gaps = []
    for dimension in policy.dimensions:
        name = str(dimension["id"])
        if name in covered:
            continue
        weight = int(dimension.get("weight", 1))  # type: ignore[call-overload]
        lifted = name in signals
        gaps.append(
            {
                "dimension": name,
                "weight": weight + (3 if lifted else 0),
                "question": dimension.get("question", ""),
                "reason": "the business signals raise it" if lifted else "not yet covered by anything verified",
            }
        )
    return sorted(gaps, key=lambda gap: (-int(gap["weight"]), str(gap["dimension"])))  # type: ignore[call-overload]


def applicability(claim: Claim, business: Mapping[str, str]) -> tuple[str, str]:
    """Whether a verified claim applies to this business: APPLIES when every scope attribute it states matches the business, NOT_APPLICABLE when one
    differs, UNKNOWN when the business has not said (so the professional asks). The reason names the attribute."""
    unknown = []
    for key, wanted in claim.scope.items():
        have = business.get(key)
        if have is None:
            unknown.append(key)
        elif _fold(have) != _fold(wanted):
            return "NOT_APPLICABLE", f"{key}: the claim holds for {wanted}, this business is {have}"
    if unknown:
        return "UNKNOWN", f"not yet known: {', '.join(unknown)}"
    return "APPLIES", "every stated scope attribute matches"


def statement_mode(verification: Verification, fit: str) -> str:
    """How a claim may be used: stated as fact only at the level its risk requires; otherwise hedged, asked about, or sent to a qualified person."""
    if fit == "NOT_APPLICABLE" or (verification.level == 0 and verification.risk == LOWER):
        return DO_NOT_USE
    if fit == "UNKNOWN":
        return ASK
    if verification.level == 0:
        return REFER
    if verification.regulated:
        return STATE_AS_FACT  # level 1 already required the regulator's own page (or the kind's other authority)
    if verification.risk == HIGHER and verification.level < 2:
        return HEDGE
    return STATE_AS_FACT


def as_observed_fact(claim: Claim, verification: Verification, *, relationship_ref: str | None = None) -> dict[str, object]:
    """A claim shaped for the platform's existing fact store: an `Observed` fact written by the platform with its source, quote, date, knowledge class and
    verification level in its evidence. Public industry knowledge and what one relationship has said stay in two classes; a claim is never stored as
    something the owner said. No new table is implied."""
    digest = hashlib.sha256(f"{claim.url}|{_fold(claim.quote)}".encode()).hexdigest()[:10]
    return {
        "key": f"industry.{claim.kind.lower()}.{digest}",
        "provenance": "OBSERVED",
        "value": claim.text,
        "evidence": {
            "sourceUrl": claim.url,
            "quote": claim.quote,
            "retrievedOn": claim.retrieved_on.isoformat(),
            "knowledgeClass": PUBLIC_INDUSTRY,
            "claimKind": claim.kind,
            "verificationLevel": verification.level,
            "risk": verification.risk,
        },
        "relationshipRef": relationship_ref,
    }


__all__ = [
    "ASK",
    "DO_NOT_USE",
    "HEDGE",
    "HIGHER",
    "LOWER",
    "PUBLIC_INDUSTRY",
    "REFER",
    "RELATIONSHIP",
    "STATE_AS_FACT",
    "Claim",
    "Policy",
    "Verification",
    "admit_source",
    "applicability",
    "as_observed_fact",
    "classify_source",
    "rank_gaps",
    "risk_of",
    "statement_mode",
    "tally",
    "verify",
]
