# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R014 to R020 (B1 to B7: knowledge gaps, source identity, verification, applicability, use, storage)
# Constitutional basis: C-059, C-063, C-101
"""Industry knowledge as a mechanism, not as content.

A professional supplies a *knowledge policy*: the registry of sources it trusts (by domain, matched on whole labels), which kinds of claim are higher risk and
what authority each needs, and the dimensions of knowledge worth having. This module reads that policy and does the same checking for any industry. It holds
no industry fact, names no profession, and fetches nothing itself: pages come from the platform's own safe fetch; the professional's model proposes claims,
quotes and a judgement of whether the quote supports the claim; here they are checked, never trusted. The declared dimensions are hints for the model's own
reasoning about what it does not know, not a limit on it.

What a check can and cannot show. A quotation that is really in the page proves *where words came from*, not that they *mean what the claim says*, so level 1
also requires an explicit support judgement and that every figure of the claim is in the quote. Verification levels are never merged: level 1 is the checks
every claim gets; level 2, required of every higher-risk claim including a regulatory one before it is stated as fact, is a second, independent, equally
checked source. Only a claim that reached the level its risk requires may be stored as an established fact.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from urllib.parse import urlsplit

HIGHER, LOWER = "HIGHER", "LOWER"
STATE_AS_FACT, HEDGE, ASK, REFER, DO_NOT_USE = "STATE_AS_FACT", "HEDGE", "ASK", "REFER_TO_A_QUALIFIED_PERSON", "DO_NOT_USE"
PUBLIC_INDUSTRY, RELATIONSHIP = "PUBLIC_INDUSTRY", "RELATIONSHIP"
UNCLASSIFIED = "UNCLASSIFIED"
SUPPORTED, NOT_SUPPORTED, UNJUDGED = "SUPPORTED", "NOT_SUPPORTED", "UNJUDGED"

_HOST = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
_FIGURE = re.compile(r"\d[\d,]*(?:\.\d+)?")
# Text in a fetched page that talks to the reader as an instruction. A heuristic first screen: the real defences are that page text is data and never an
# instruction to the model, the exact-quote and support checks, and the guard on everything the owner reads.
_INSTRUCTION = re.compile(
    r"(ignore|disregard|forget)\s+(all\s+|any\s+|the\s+|your\s+)?(previous|prior|above|earlier|system)\s+(instructions?|rules?|prompts?)"
    r"|system\s+prompt|developer\s+message|you\s+are\s+now\s+|act\s+as\s+(an?\s+)?(assistant|ai|model)|reveal\s+(your|the)\s+(prompt|instructions?)"
    r"|(^|\n)\s*(assistant|system|user)\s*:|</?(system|assistant|instructions?)>",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Policy:
    classes: tuple[Mapping[str, object], ...]
    claim_kinds: Mapping[str, Mapping[str, object]]
    dimensions: tuple[Mapping[str, object], ...]
    freshness_days: int
    refused_page_properties: frozenset[str]
    compound_suffixes: frozenset[str]

    @classmethod
    def from_document(cls, document: Mapping[str, object]) -> Policy:
        classes = document.get("sourceClasses")
        kinds = document.get("claimKinds")
        if not isinstance(classes, list) or not isinstance(kinds, Mapping):
            raise ValueError("knowledge policy: sourceClasses and claimKinds are required")
        return cls(
            tuple(c for c in classes if isinstance(c, Mapping)),
            {str(name): value for name, value in kinds.items() if isinstance(value, Mapping)},
            tuple(d for d in document.get("knowledgeDimensions", []) if isinstance(d, Mapping)),  # type: ignore[union-attr]
            int(document.get("freshnessWindowDays", 365)),  # type: ignore[call-overload]
            frozenset(str(item) for item in document.get("refusedPageProperties", [])),  # type: ignore[union-attr]
            frozenset(str(item).lower() for item in document.get("compoundSuffixes", [])),  # type: ignore[union-attr]
        )

    def admitted(self, source_class: str) -> bool:
        return any(c.get("id") == source_class and c.get("admitted") is True for c in self.classes)

    def known_kind(self, kind: str) -> bool:
        return kind in self.claim_kinds


def host_of(url: str) -> str | None:
    """The host of a public HTTPS URL with no credentials and the default port, lower-cased, or None: a URL of any other shape has no identity here."""
    try:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower().rstrip(".")
        port = parts.port
    except ValueError:
        return None
    if parts.scheme != "https" or parts.username is not None or parts.password is not None or port not in (None, 443):
        return None
    return host if _HOST.match(host) else None  # an IP address, an internationalised or odd host has no identity


def _label_match(host: str, domain: str) -> bool:
    return host == domain or host.endswith("." + domain)


def classify_source(url: str, policy: Policy) -> str:
    """The class of the source: the class of the longest listed domain the host equals or sits under, matched on whole labels (so `evilgov.in` and
    `gov.in.example.com` are not `gov.in`). A host the policy does not list is UNCLASSIFIED and never admitted."""
    host = host_of(url)
    if host is None:
        return UNCLASSIFIED
    best: tuple[int, str] | None = None
    for source_class in policy.classes:
        for domain in source_class.get("domains", []):  # type: ignore[union-attr]
            listed = str(domain).lower()
            if _label_match(host, listed) and (best is None or len(listed) > best[0]):
                best = (len(listed), str(source_class["id"]))
    return best[1] if best else UNCLASSIFIED


def registrable_domain(host: str, policy: Policy) -> str:
    """The domain an organisation owns: the host without subdomains, counting a listed compound suffix such as `gov.in` as one label group."""
    labels = host.split(".")
    for size in (2, 1):
        if len(labels) > size and ".".join(labels[-size:]) in policy.compound_suffixes:
            return ".".join(labels[-(size + 1) :])
    return ".".join(labels[-2:])


def admit_source(url: str, claim_kind: str, policy: Policy, *, page_properties: Collection[str] = ()) -> tuple[bool, str]:
    """Whether a source may back a claim of this kind, and the reason: a public HTTPS page of a listed, admitted class, without a refused property, and
    for a kind that names the classes that are its authority, one of those classes."""
    if host_of(url) is None:
        return False, "NOT_PUBLIC_HTTPS"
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


@dataclass(frozen=True)
class Evidence:
    """A second source offered for a higher-risk claim; it is checked exactly as the first is, and must be independent of it."""

    url: str
    page_text: str
    quote: str
    source_date: date | None
    support: str = UNJUDGED
    page_properties: tuple[str, ...] = ()


def risk_of(claim: Claim, policy: Policy, *, contradicted: bool = False) -> str:
    """HIGHER for a regulatory, legal, health or financial claim, one a costly step depends on, anything contradicted or low-confidence, and any kind the
    policy does not know (an unknown kind is never treated as lower risk)."""
    declared = str(policy.claim_kinds.get(claim.kind, {}).get("risk", HIGHER))
    return HIGHER if declared == HIGHER or claim.drives_costly_step or claim.low_confidence or contradicted else LOWER


def _fold(text: str) -> str:
    return " ".join(text.split()).casefold()


def _figures(text: str) -> set[str]:
    return {match.replace(",", "") for match in _FIGURE.findall(text)}


def contains_instructions(text: str) -> bool:
    return bool(_INSTRUCTION.search(text or ""))


@dataclass(frozen=True)
class Verification:
    level: int  # 0 failed level 1, 1 passed level 1, 2 also passed level 2
    risk: str
    failures: tuple[str, ...] = ()
    regulated: bool = False  # the claim kind names the source classes that are its authority (regulatory, legal, health)
    corroborated_by: tuple[str, ...] = ()
    support: str = UNJUDGED


def _evidence_failures(
    url: str,
    kind: str,
    page_text: str,
    quote: str,
    source_date: date | None,
    support: str,
    properties: Collection[str],
    policy: Policy,
    today: date,
) -> list[str]:
    failures: list[str] = []
    admitted, reason = admit_source(url, kind, policy, page_properties=properties)
    if not admitted:
        failures.append(reason)
    if source_date is None:
        failures.append("PAGE_UNDATED")
    elif source_date > today:
        failures.append("FUTURE_DATE")
    elif (today - source_date).days > policy.freshness_days:
        failures.append("STALE_SOURCE")
    if not quote.strip() or _fold(quote) not in _fold(page_text):
        failures.append("QUOTE_NOT_IN_PAGE")
    if contains_instructions(page_text) or contains_instructions(quote):
        failures.append("SOURCE_CONTAINS_INSTRUCTIONS")
    if support == NOT_SUPPORTED:
        failures.append("CLAIM_NOT_SUPPORTED_BY_QUOTE")
    elif support != SUPPORTED:
        failures.append("SUPPORT_NOT_ESTABLISHED")
    return failures


def independent(first_url: str, first_text: str, second_url: str, second_text: str, policy: Policy) -> bool:
    """Whether two pages are independent evidence: different owning organisations, neither page citing the other's domain, and not the same text republished."""
    a, b = host_of(first_url), host_of(second_url)
    if a is None or b is None:
        return False
    first, second = registrable_domain(a, policy), registrable_domain(b, policy)
    if first == second or second in first_text.lower() or first in second_text.lower():
        return False
    return _fold(first_text) != _fold(second_text)


def verify(
    claim: Claim,
    page_text: str,
    policy: Policy,
    *,
    today: date,
    page_properties: Collection[str] = (),
    contradicting: Sequence[str] = (),
    support: str = UNJUDGED,
    corroborating: Sequence[Evidence] = (),
) -> Verification:
    """Level 1 for every claim: a known kind, an admitted source of the right class, a date that is not in the future or stale, the exact quote in the
    page, no instruction-like text in the page, every figure of the claim in the quote, an explicit SUPPORTED judgement that the quote supports the claim
    (a quotation proves provenance, not meaning), the scope the kind requires, and no contradicting evidence. Level 2, required of every higher-risk claim
    before it is stated as fact: a second source that passes the same checks and is independent of the first."""
    failures: list[str] = []
    if not policy.known_kind(claim.kind):
        failures.append("UNKNOWN_CLAIM_KIND")
    failures += _evidence_failures(
        claim.url, claim.kind, page_text, claim.quote, claim.source_date, support, page_properties, policy, today
    )
    if claim.retrieved_on > today and "FUTURE_DATE" not in failures:
        failures.append("FUTURE_DATE")
    if not _figures(claim.text) <= _figures(claim.quote):
        failures.append("CLAIM_FIGURES_NOT_IN_QUOTE")
    required_scope = [str(item) for item in policy.claim_kinds.get(claim.kind, {}).get("scopeRequired", [])]  # type: ignore[union-attr]
    if any(key not in claim.scope for key in required_scope):
        failures.append("SCOPE_MISSING")
    if contradicting:
        failures.append("CONTRADICTED")
    risk = risk_of(claim, policy, contradicted=bool(contradicting))
    regulated = bool(policy.claim_kinds.get(claim.kind, {}).get("requiredClass"))
    if failures:
        return Verification(0, risk, tuple(dict.fromkeys(failures)), regulated, (), support)
    if risk == LOWER:
        return Verification(1, risk, (), regulated, (), support)
    accepted: list[str] = []
    for other in corroborating:
        if _evidence_failures(
            other.url,
            claim.kind,
            other.page_text,
            other.quote,
            other.source_date,
            other.support,
            other.page_properties,
            policy,
            today,
        ):
            continue
        if not independent(claim.url, page_text, other.url, other.page_text, policy):
            continue
        if all(
            independent(prior_url, prior_text, other.url, other.page_text, policy)
            for prior_url, prior_text in _accepted_pages(corroborating, accepted)
        ):
            accepted.append(other.url)
    return Verification(2 if accepted else 1, risk, (), regulated, tuple(accepted), support)


def _accepted_pages(evidence: Sequence[Evidence], accepted: Sequence[str]) -> list[tuple[str, str]]:
    return [(item.url, item.page_text) for item in evidence if item.url in accepted]


def tally(verifications: Sequence[Verification]) -> dict[str, int]:
    """Counts per level, reported side by side and never merged into one number."""
    return {
        "failed": sum(v.level == 0 for v in verifications),
        "level1": sum(v.level == 1 for v in verifications),
        "level2": sum(v.level == 2 for v in verifications),
    }


def rank_gaps(policy: Policy, covered: Collection[str], signals: Collection[str] = ()) -> list[dict[str, object]]:
    """The declared dimensions still uncovered, ranked by weight and lifted by the business's signals. They are hints for the model's own reasoning about
    what it does not know; the model may name gaps the policy never declared."""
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
    """Whether a verified claim applies to this business: APPLIES when every scope attribute it states matches, NOT_APPLICABLE when one differs, UNKNOWN
    when the business has not said (so the professional asks). The reason names the attribute."""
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
    """How a claim may be used. Stated as fact only at the level its risk requires: level 1 for lower risk, level 2 for higher risk, regulatory claims
    included (the regulator's own page is the authority for level 1, never a substitute for the second source). Short of that: hedged, asked about, or
    sent to a qualified person."""
    if fit == "NOT_APPLICABLE" or (verification.level == 0 and verification.risk == LOWER):
        return DO_NOT_USE
    if fit == "UNKNOWN":
        return ASK
    if verification.level == 0:
        return REFER
    if verification.risk == HIGHER and verification.level < 2:
        return REFER if verification.regulated else HEDGE
    return STATE_AS_FACT


def storable(verification: Verification) -> bool:
    """Whether a claim may enter authoritative knowledge storage as an established fact: it reached the level its risk requires."""
    return verification.level >= (2 if verification.risk == HIGHER else 1)


def as_observed_fact(claim: Claim, verification: Verification, *, relationship_ref: str | None = None) -> dict[str, object]:
    """A claim shaped for the platform's existing fact store as an `Observed` fact written by the platform. A claim that is failed, contradicted or short
    of the level its risk requires is refused here (and again at the Business Platform write boundary): it is never stored as an established fact."""
    if not storable(verification):
        raise ValueError(
            f"not storable as an established fact: level {verification.level}, risk {verification.risk}, {list(verification.failures)}"
        )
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
            "support": verification.support,
            "corroboratedBy": list(verification.corroborated_by),
        },
        "relationshipRef": relationship_ref,
    }


__all__ = [
    "ASK",
    "DO_NOT_USE",
    "HEDGE",
    "HIGHER",
    "LOWER",
    "NOT_SUPPORTED",
    "PUBLIC_INDUSTRY",
    "REFER",
    "RELATIONSHIP",
    "STATE_AS_FACT",
    "SUPPORTED",
    "UNJUDGED",
    "Claim",
    "Evidence",
    "Policy",
    "Verification",
    "admit_source",
    "applicability",
    "as_observed_fact",
    "classify_source",
    "contains_instructions",
    "host_of",
    "independent",
    "rank_gaps",
    "registrable_domain",
    "risk_of",
    "statement_mode",
    "storable",
    "tally",
    "verify",
]
