"""Learning that changes a later decision: lessons from independent outcomes, corrections from superseding owner facts, and the citation check."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-31 (R071 mechanism)
# Constitutional basis: C-059 (Implementation Traceability)
#
# Retrieval is not learning: these are decision inputs. A lesson comes from `ledger.read` only when its derivation is INDEPENDENT (platform-written);
# an AGENT_STATED derivation is never a lesson. A correction is an owner fact that superseded an earlier, different value. Both stay inside one
# relationship: a row that names another relationship is dropped, and nothing is pooled. A proposal may cite only ids that were in its request.
# This module deletes nothing and calls no removal operation.

from __future__ import annotations

from collections.abc import Callable, Collection, Mapping, Sequence
from typing import Any

from intelligence.fact_classes import AUTHORITY, authority_of, key_of, moment, time_of

INDEPENDENT = "INDEPENDENT"
AGENT_STATED = "AGENT_STATED"
LEARNED_FROM_UNKNOWN = "LEARNED_FROM_UNKNOWN"
CORRECTION_PREFIX = "correction:"
MAXIMUM_LESSONS = 5
MAXIMUM_CORRECTIONS = 5


def _independent(row: Mapping[str, Any]) -> bool:
    """INDEPENDENT is the platform's own derivation. A row that carries none is trusted only when it came from a reconciliation, which the ledger
    makes only from INDEPENDENT results."""
    derivation = row.get("derivation")
    if derivation is not None:
        return bool(derivation == INDEPENDENT)
    return bool(row.get("createdFromReconciliationId"))


def _own(row: Mapping[str, Any], relationship_id: str) -> bool:
    named = row.get("relationshipId")
    return named is None or str(named) == relationship_id


def lessons_from_ledger(answer: Mapping[str, Any], relationship_id: str, skill: str | None = None) -> list[dict[str, Any]]:
    """`lessons[]` of the request from one `ledger.read` answer: id, one plain line, the skill it applies to, its evidence."""
    rows = answer.get("lessons")
    if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)):
        return []
    lessons: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping) or not _own(row, relationship_id) or not _independent(row):
            continue
        lesson_id, text = row.get("lessonId"), row.get("text")
        applies = str(row.get("skillId") or answer.get("skill") or skill or "")
        if not isinstance(lesson_id, str) or not isinstance(text, str) or (skill is not None and applies != skill):
            continue
        reconciliation = row.get("createdFromReconciliationId")
        lessons.append(
            {
                "lessonId": lesson_id,
                "line": text,
                "skill": applies,
                "evidenceRef": f"ledger:{reconciliation}" if reconciliation else f"ledger:{lesson_id}",
            }
        )
    return lessons[:MAXIMUM_LESSONS]


def corrections_from_facts(entries: Sequence[Mapping[str, Any]], relationship_id: str | None = None) -> list[dict[str, Any]]:
    """`corrections[]`: for each key, the latest Owner value that replaced an earlier, different value of lower or equal authority. An entry that
    names another relationship is not read."""
    entries = [entry for entry in entries if relationship_id is None or _own(entry, relationship_id)]
    owner = AUTHORITY["OWNER"]
    out: list[dict[str, Any]] = []
    for key in dict.fromkeys(key_of(entry) for entry in entries):
        records = sorted((entry for entry in entries if key_of(entry) == key), key=time_of)
        latest = max(records, key=lambda item: (authority_of(item), time_of(item)), default=None)
        if latest is None or authority_of(latest) != owner:
            continue
        earlier = [entry for entry in records if time_of(entry) < time_of(latest) and entry.get("value") != latest.get("value")]
        if earlier:
            when = moment(latest.get("observedAt"))
            out.append(
                {
                    "key": key,
                    "was": earlier[-1].get("value"),
                    "now": latest.get("value"),
                    "at": when.isoformat() if when else None,
                }
            )
    out.sort(key=lambda item: str(item["at"]), reverse=True)
    return out[:MAXIMUM_CORRECTIONS]


def citable_ids(lessons: Sequence[Mapping[str, Any]], corrections: Sequence[Mapping[str, Any]]) -> frozenset[str]:
    """The ids a proposal may cite in `learnedFrom`: only those that were in its request."""
    return frozenset(
        [str(item["lessonId"]) for item in lessons if item.get("lessonId")]
        + [CORRECTION_PREFIX + str(item["key"]) for item in corrections if item.get("key")]
    )


def learned_from_check(citable: Callable[[], Collection[str]]) -> Callable[[Any], list[str]]:
    """A step check for the employed policy: a citation of an id that is not in the request is refused."""

    def check(step: Any) -> list[str]:
        cited = tuple(getattr(step, "learned_from", ()) or ())
        known = set(citable())
        return [LEARNED_FROM_UNKNOWN] if any(item not in known for item in cited) else []

    return check


def verified_citations(cited: Sequence[str], citable: Collection[str]) -> list[str]:
    """What the turn record keeps of a citation: only ids that were in the request."""
    return [item for item in cited if item in citable]


__all__ = [
    "AGENT_STATED",
    "CORRECTION_PREFIX",
    "INDEPENDENT",
    "LEARNED_FROM_UNKNOWN",
    "citable_ids",
    "corrections_from_facts",
    "learned_from_check",
    "lessons_from_ledger",
    "verified_citations",
]
