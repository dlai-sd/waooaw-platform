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
from datetime import datetime
from typing import Any

from intelligence.fact_classes import AUTHORITY, authority_of, key_of, moment, time_of
from intelligence.lesson_assessment import lesson_standing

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


def _standing_input(row: Mapping[str, Any], applies: str) -> dict[str, Any]:
    """What the standing check reads of a served lesson. A platform-derived (INDEPENDENT) lesson counts as reconciled and a lesson with a skill is attributed to it; its kind and its count of
    independent outcomes are what the platform states, and nothing is assumed when it states none, so a served row with none of the newer fields is judged as before; a row that states a kind, an expiry, an erasure, a successor or a
    contradiction is judged by what it states."""
    reconciliation = row.get("createdFromReconciliationId") or (
        row.get("lessonId") if row.get("derivation") == INDEPENDENT else None
    )
    return {
        "lessonId": row.get("lessonId"),
        "kind": row.get("kind"),
        "reconciliationId": reconciliation,
        "independentEvidenceCount": row.get("independentEvidenceCount"),
        "claimsCause": bool(row.get("claimsCause")),
        "attribution": row.get("attribution") or applies or None,
        "validUntil": row.get("validUntil"),
        "causalBasis": row.get("causalBasis"),
        "erased": bool(row.get("erased")),
        "supersededBy": row.get("supersededBy"),
        "contradictedBy": row.get("contradictedBy"),
    }


def lessons_with_standing(
    answer: Mapping[str, Any], relationship_id: str, skill: str | None = None, now: datetime | None = None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """`lessons[]` of one `ledger.read` answer and, when `now` is given, the lessons withheld by their standing with the reasons. Without `now` nothing is
    withheld here (the earlier behaviour)."""
    rows = answer.get("lessons")
    if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)):
        return [], []
    lessons: list[dict[str, Any]] = []
    withheld: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping) or not _own(row, relationship_id) or not _independent(row):
            continue
        lesson_id, text = row.get("lessonId"), row.get("text")
        applies = str(row.get("skillId") or answer.get("skill") or skill or "")
        if not isinstance(lesson_id, str) or not isinstance(text, str) or (skill is not None and applies != skill):
            continue
        if now is not None:
            verdict = lesson_standing(_standing_input(row, applies), now)
            if verdict["state"] != "USABLE":
                withheld.append(verdict)
                continue
        reconciliation = row.get("createdFromReconciliationId")
        lessons.append(
            {
                "lessonId": lesson_id,
                "line": text,
                "skill": applies,
                "evidenceRef": f"ledger:{reconciliation}" if reconciliation else f"ledger:{lesson_id}",
                **({"identity": dict(row["identity"])} if isinstance(row.get("identity"), Mapping) else {}),
                **(
                    {"applications": [dict(item) for item in row["applications"] if isinstance(item, Mapping)]}
                    if isinstance(row.get("applications"), list)
                    else {}
                ),
            }
        )
    return lessons[:MAXIMUM_LESSONS], withheld


def lessons_from_ledger(answer: Mapping[str, Any], relationship_id: str, skill: str | None = None) -> list[dict[str, Any]]:
    """`lessons[]` of the request from one `ledger.read` answer: id, one plain line, the skill it applies to, its evidence."""
    return lessons_with_standing(answer, relationship_id, skill)[0]


def _same(a: Any, b: Any) -> bool:
    return str(a).strip().casefold() == str(b).strip().casefold()


def lesson_applies(lesson: Mapping[str, Any], goal: Mapping[str, Any]) -> bool:
    """Whether a lesson was learned under this goal: the goal, its revision, the metric, and the unit and population where the lesson states them. Nothing is assumed
    for a field the goal does not state: a lesson that states a unit or population the goal does not carry does not apply, and a lesson with no identity cannot be shown
    to apply to any goal (WC229-R022)."""
    identity = lesson.get("identity")
    if not isinstance(identity, Mapping):
        return False
    if not identity.get("goalRef") or not _same(identity["goalRef"], goal.get("id")):
        return False
    if identity.get("goalRevision") is not None and (
        goal.get("revision") is None or not _same(identity["goalRevision"], goal["revision"])
    ):
        return False
    if not identity.get("metric") or not goal.get("measure") or not _same(identity["metric"], goal["measure"]):
        return False
    for name, goal_field in (("unit", "unit"), ("population", "population")):
        if identity.get(name) and (not goal.get(goal_field) or not _same(identity[name], goal[goal_field])):
            return False
    return True


def applicable_to_goals(
    lessons: Sequence[Mapping[str, Any]], goals: Sequence[Mapping[str, Any]]
) -> tuple[list[dict[str, Any]], int]:
    """The lessons that apply to at least one active goal, and how many were withheld. With no active goal nothing is filtered: the lessons are then the relationship's
    general ones and the existing behaviour stands; once a goal is active, only a lesson learned under it may change the next work."""
    active = [goal for goal in goals if isinstance(goal, Mapping)]
    if not active:
        return [dict(lesson) for lesson in lessons], 0
    kept = [dict(lesson) for lesson in lessons if any(lesson_applies(lesson, goal) for goal in active)]
    return kept, len(lessons) - len(kept)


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
    "applicable_to_goals",
    "citable_ids",
    "corrections_from_facts",
    "learned_from_check",
    "lesson_applies",
    "lessons_from_ledger",
    "lessons_with_standing",
    "verified_citations",
]
