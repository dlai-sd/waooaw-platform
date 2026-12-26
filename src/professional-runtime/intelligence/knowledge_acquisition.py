# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R045 (knowledge acquisition driven by the gaps that obstruct an objective; Amendment 2 scope S4)
# Constitutional basis: C-059, C-101
"""Acquiring the knowledge an objective needs: from the gap, to admitted public pages, to verified claims, to the Business Platform write boundary.

The professional's reasoner decides what it does not know, and may name gaps the policy never declared (the declared dimensions guide, never limit).
A gap that obstructs a goal (a `KNOWLEDGE_GAP` blocker on a reading) is acquired before the goal is advised on. For a gap this module:

1. reads only pages whose source the policy admits, one public page at a time through the safe fetch worker's text mode (a port); a page with a refused
   property (login, paywall) or one the worker refused as hostile is dropped;
2. asks the model (a port) for claims with an exact quote and a semantic judgement that the quote supports the claim, and for any contradiction;
3. verifies every claim by the deterministic mechanism (`domain_knowledge.verify`), with a second independent page for a higher-risk claim;
4. sends a claim to the sink (the Business Platform's signed, switch-gated route) only when it is storable as an established fact, and keeps every rejected
   claim with its reason, so a negative finding is never lost.

It names no profession, source or claim kind: the policy and the page decide. It holds nothing between calls and writes nowhere itself."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol

from intelligence.domain_knowledge import (
    NOT_SUPPORTED,
    SUPPORTED,
    Claim,
    Evidence,
    Policy,
    Verification,
    admit_source,
    applicability,
    as_observed_fact,
    classify_source,
    statement_mode,
    storable,
    verify,
)

MAXIMUM_GAPS = 3
MAXIMUM_PAGES = 4
MAXIMUM_CLAIMS_PER_PAGE = 5
GAP_SCHEMA = "waooaw.knowledge-gaps/v1"
CLAIM_SCHEMA = "waooaw.knowledge-claims/v1"


class PageReader(Protocol):
    def read(self, url: str) -> Mapping[str, Any]:
        """`text`, `properties`, `lastModified`; raises when the worker refuses (robots, hostile, too large, down)."""


class ClaimModel(Protocol):
    def extract(self, gap: str, url: str, text: str) -> Sequence[Mapping[str, Any]]:
        """Claims the page states for the gap: `text`, `quote`, `kind`, `scope`, `sourceDate`, and the model's `supported` judgement of the quote."""

    def contradicts(self, claim: Mapping[str, Any], pages: Sequence[tuple[str, str]]) -> Sequence[str]:
        """The urls of pages (among those read) that state the opposite."""


class KnowledgeSink(Protocol):
    def store(self, fact: Mapping[str, object], idempotency_key: str) -> bool:
        """Whether the Business Platform accepted the fact (it re-checks the evidence itself)."""


@dataclass
class Acquisition:
    gap: str
    stored: list[dict[str, object]] = field(default_factory=list)
    usable: list[dict[str, object]] = field(default_factory=list)
    rejected: list[dict[str, object]] = field(default_factory=list)
    skipped_sources: list[dict[str, str]] = field(default_factory=list)


def objective_gaps(readings: Sequence[Mapping[str, Any]]) -> list[dict[str, str]]:
    """The knowledge gaps that obstruct a goal, from the goal readings, in the order the goals are read; one entry per (goal, subject)."""
    found: list[dict[str, str]] = []
    for reading in readings:
        if reading.get("summary"):
            continue
        for blocker in reading.get("blockers", ()):
            if blocker.get("kind") == "KNOWLEDGE_GAP" and blocker.get("about"):
                entry = {"goalId": str(reading.get("goalId")), "about": str(blocker["about"])}
                if entry not in found:
                    found.append(entry)
    return found[:MAXIMUM_GAPS]


def ask_for_gaps(
    complete_json: Callable[[str], str | None],
    *,
    business: Mapping[str, str],
    goals: Sequence[Mapping[str, Any]],
    known: Sequence[str],
    declared: Sequence[Mapping[str, object]],
) -> list[dict[str, Any]]:
    """The reasoner's own list of what it does not yet know about this business that stands between it and the goals. The policy's dimensions are offered
    as hints only; the answer may name others. A reply outside the closed shape yields no gaps and nothing is invented."""
    request = {
        "schema": GAP_SCHEMA,
        "business": {str(k): str(v)[:80] for k, v in list(business.items())[:12]},
        "goals": [{"id": str(goal.get("id")), "line": str(goal.get("line", ""))[:120]} for goal in goals[:5]],
        "alreadyKnown": [str(item)[:80] for item in known[:20]],
        "hints": [str(item.get("id")) for item in declared[:20]],
        "answer": {"gaps": [{"goalId": "", "about": "", "why": "", "sources": ["https://"]}]},
    }
    try:
        raw = complete_json(json.dumps(request, sort_keys=True, ensure_ascii=False))
        parsed = json.loads(raw) if raw else None
    except (ValueError, TimeoutError):
        return []
    rows = parsed.get("gaps") if isinstance(parsed, dict) and set(parsed) == {"gaps"} else None
    goal_ids = {str(goal.get("id")) for goal in goals}
    gaps: list[dict[str, Any]] = []
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and str(row.get("goalId")) in goal_ids and str(row.get("about", "")).strip():
            sources = [str(url) for url in (row.get("sources") or []) if isinstance(url, str) and url.startswith("https://")]
            gaps.append(
                {
                    "goalId": str(row["goalId"]),
                    "about": str(row["about"]).strip()[:80],
                    "why": str(row.get("why", ""))[:200],
                    "sources": sources[:MAXIMUM_PAGES],
                }
            )
    return gaps[:MAXIMUM_GAPS]


def _claim(row: Mapping[str, Any], url: str, today: date) -> Claim | None:
    try:
        source_date = date.fromisoformat(str(row["sourceDate"])) if row.get("sourceDate") else None
        scope = {str(k): str(v) for k, v in dict(row.get("scope") or {}).items()}
        return Claim(str(row["text"]), str(row["quote"]), url, today, str(row["kind"]), source_date, scope=scope)
    except (KeyError, ValueError, TypeError):
        return None


def acquire(
    gap: str,
    urls: Sequence[str],
    *,
    policy: Policy,
    reader: PageReader,
    model: ClaimModel,
    sink: KnowledgeSink | None,
    today: date,
    business: Mapping[str, str],
    relationship_ref: str | None = None,
) -> Acquisition:
    """Acquire one gap from the candidate pages. Nothing is stored that is not storable; nothing is lost that was rejected."""
    result = Acquisition(gap)
    pages: list[tuple[str, str, tuple[str, ...]]] = []
    for url in list(urls)[:MAXIMUM_PAGES]:
        source_class = classify_source(url, policy)
        if not policy.admitted(source_class):
            result.skipped_sources.append({"url": url, "why": f"CLASS_NOT_ADMITTED:{source_class}"})
            continue
        try:
            page = reader.read(url)
        except Exception as error:
            result.skipped_sources.append({"url": url, "why": type(error).__name__})
            continue
        properties = tuple(str(item) for item in page.get("properties", ()))
        ok, why = admit_source(url, next(iter(policy.claim_kinds), ""), policy, page_properties=properties)
        if not ok and why.startswith("PAGE_"):
            result.skipped_sources.append({"url": url, "why": why})
            continue
        pages.append((url, str(page.get("text", "")), properties))
    claims: list[tuple[Claim, str, tuple[str, ...], str]] = []
    for url, text, properties in pages:
        for row in list(model.extract(gap, url, text))[:MAXIMUM_CLAIMS_PER_PAGE]:
            claim = _claim(row, url, today)
            if claim is None:
                result.rejected.append({"url": url, "failures": ["MALFORMED_CLAIM"]})
                continue
            support = SUPPORTED if row.get("supported") is True else NOT_SUPPORTED
            claims.append((claim, text, properties, support))
    for claim, text, properties, support in claims:
        others = [
            Evidence(other.url, other_text, other.quote, other.source_date, other_support, other_properties)
            for other, other_text, other_properties, other_support in claims
            if other.url != claim.url and other.kind == claim.kind and _same_statement(other, claim)
        ]
        opposing = list(
            model.contradicts({"text": claim.text, "kind": claim.kind, "url": claim.url}, [(u, t) for u, t, _ in pages])
        )
        verification = verify(
            claim,
            text,
            policy,
            today=today,
            page_properties=properties,
            contradicting=opposing,
            support=support,
            corroborating=others,
        )
        _settle(result, claim, verification, business, sink, relationship_ref)
    return result


def _same_statement(first: Claim, second: Claim) -> bool:
    """Two claims state the same thing when their figures agree and their wording overlaps enough; the model's judgement is the `supported` flag on each
    page's own quote, so this only pairs candidates for corroboration."""
    from intelligence.domain_knowledge import _figures

    if _figures(first.text) != _figures(second.text):
        return False
    a, b = set(first.text.casefold().split()), set(second.text.casefold().split())
    return len(a & b) / max(1, len(a | b)) >= 0.5


def _settle(
    result: Acquisition,
    claim: Claim,
    verification: Verification,
    business: Mapping[str, str],
    sink: KnowledgeSink | None,
    relationship_ref: str | None,
) -> None:
    fit, why = applicability(claim, business)
    mode = statement_mode(verification, fit)
    summary: dict[str, object] = {
        "claim": claim.text,
        "url": claim.url,
        "level": verification.level,
        "risk": verification.risk,
        "applicability": fit,
        "mode": mode,
        "why": why,
    }
    if not storable(verification):
        result.rejected.append({**summary, "failures": list(verification.failures) or ["BELOW_REQUIRED_LEVEL"]})
        return
    fact = as_observed_fact(claim, verification, relationship_ref=relationship_ref)
    summary["key"] = fact["key"]
    if sink is None or not sink.store(fact, str(fact["key"])):
        result.rejected.append({**summary, "failures": ["NOT_STORED"]})
        return
    result.stored.append(summary)
    if mode != "DO_NOT_USE":
        result.usable.append(summary)


__all__ = ["Acquisition", "acquire", "ask_for_gaps", "objective_gaps"]
