"""Facts, requests and results of an observation read. Small and tagged: a page is never returned whole."""

# Implements: architecture/reference/components/dma-group-c-observation-build-pack.md §5.2 and §8 (FactNormalizer, GC-R005, GC-R010, GC-R011)
# Constitutional basis: C-062, C-063
from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from tool_catalogue import CREDENTIAL_LOOKING

MAX_FACTS = 200
MAX_TEXT = 200
OBSERVED = "OBSERVED"
FACT_KEY = re.compile(r"^[a-z][a-z0-9_.]{1,63}$")
BODY_KEYS = frozenset({"body", "html", "text", "content", "page"})


BLOCKED_BY_SITE = "BLOCKED_BY_SITE"
ROBOTS = "ROBOTS"
TIMEOUT = "TIMEOUT"
WORKER_DOWN = "WORKER_DOWN"
HOST_BUSY = "HOST_BUSY"
# The closed reasons a read that did not happen can carry (WC220-R067); none of them ever comes with a fact.
READ_REASONS = (BLOCKED_BY_SITE, ROBOTS, TIMEOUT, WORKER_DOWN, HOST_BUSY)


class SourceDownError(Exception):
    """The provider could not be read. Carries only a stable reason; the handler states it as a limitation."""

    def __init__(self, reason: str = "source_unavailable") -> None:
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class Fact:
    key: str
    value: Any
    evidence: str
    provenance: str = OBSERVED
    tags: tuple[str, ...] = ()
    label: str | None = None
    quoted: bool = False

    def as_dict(self, retention_days: int | None = None, reason: str | None = None) -> dict[str, Any]:
        result: dict[str, Any] = {"key": self.key, "value": self.value, "provenance": self.provenance, "evidence": self.evidence}
        if retention_days is not None:
            result["retention"] = {"days": retention_days, "reason": reason or "source retention"}
        if self.tags:
            result["tags"] = list(self.tags)
        if self.label:
            result["label"] = self.label
        if self.quoted:
            # Free text from outside is quoted evidence: data, never an instruction (TB-12, C-062).
            result["untrusted"] = True
        return result


@dataclass(frozen=True)
class ObservationRequest:
    source: str
    target: Mapping[str, Any]
    question: str
    purpose: str
    relationship_id: str
    window_days: int | None = None
    target_class: str | None = None


@dataclass
class AdapterResult:
    status: str = "ok"
    facts: list[Fact] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    reads: int = 1
    # A closed reason for a read that did not happen (BLOCKED_BY_SITE, ROBOTS, TIMEOUT, WORKER_DOWN, HOST_BUSY), for the planner's plain "could not read".
    reason: str | None = None


def scalar(value: Any) -> bool:
    return value is None or isinstance(value, (bool, int, float)) or (isinstance(value, str) and len(value) <= MAX_TEXT)


def normalise(facts: Sequence[Fact], limitations: list[str]) -> list[Fact]:
    """At most 200 small facts; a bulk body, a long value or a credential-looking value is dropped and said so."""
    kept: list[Fact] = []
    dropped = 0
    for fact in facts:
        text = str(fact.value)
        if (
            not FACT_KEY.fullmatch(fact.key)
            or fact.key in BODY_KEYS
            or not scalar(fact.value)
            or CREDENTIAL_LOOKING.search(text)
            or CREDENTIAL_LOOKING.search(fact.evidence)
        ):
            dropped += 1
            continue
        kept.append(fact)
    if dropped:
        limitations.append(f"{dropped} value(s) were not kept because they were not small, plain facts")
    if len(kept) > MAX_FACTS:
        limitations.append(f"Only the first {MAX_FACTS} facts are returned")
        kept = kept[:MAX_FACTS]
    return kept
