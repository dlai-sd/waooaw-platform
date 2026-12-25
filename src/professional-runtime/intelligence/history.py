"""Earlier conversation of one relationship, chosen for relevance: what the reasoner may read of what was said, recommended and left open."""

# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); finding H1 to H5
# Constitutional basis: C-059 (Implementation Traceability)
#
# The Business Platform serves the relationship's own recent exchanges in `contextSnapshot.conversation` (tenant- and relationship-scoped, bounded).
# This module only chooses among them. A conversation is never a decision or a verified outcome: it carries one of three conversation classes, and
# approved decisions and ledger outcomes reach the request only through their own members. Relevance is a weighted score of structure (the active
# workstreams, goals and decisions an exchange is linked to, what it references, what it left open), recency and the latest exchange, with the
# shared words as one signal of several; the words are never the only reason an exchange is chosen, and no word list or language is assumed.

from __future__ import annotations

import unicodedata
from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Any

from intelligence.reasoning_contract import (
    HISTORY_CLASSES,
    MAXIMUM_HISTORY_CHARACTERS,
    MAXIMUM_HISTORY_ITEMS,
    MAXIMUM_HISTORY_TEXT_CHARACTERS,
)
from intelligence.wiring import is_fresh

OWNER_ACTORS = frozenset({"CUSTOMER", "OWNER"})
PROFESSIONAL_ACTORS = frozenset({"PROFESSIONAL", "AGENT", "ASSISTANT"})
RECOMMENDING_ACTS = frozenset({"RECOMMEND", "PROPOSE", "ADVISE"})
CLOSED_STATES = frozenset({"DONE", "CLOSED", "CANCELLED", "COMPLETED", "REJECTED"})
HALF_LIFE_MESSAGES = 6.0
LATEST_MESSAGES = 2
WEIGHTS = {
    "LATEST_EXCHANGE": 1.5,
    "ACTIVE_WORKSTREAM": 1.0,
    "ACTIVE_GOAL": 0.8,
    "OPEN_ITEM": 0.6,
    "RECOMMENDATION": 0.5,
    "REFERENCED": 0.7,
    "SAME_WORDS": 0.6,
}


def _words(text: str) -> set[str]:
    """Words of any script: a run of letters, combining marks (Devanagari vowel signs are marks) and digits, three characters or more."""
    words: set[str] = set()
    current: list[str] = []
    for character in text.lower() + " ":
        if unicodedata.category(character)[0] in "LMN":
            current.append(character)
        else:
            if len(current) >= 3:
                words.add("".join(current))
            current = []
    return words


def history_from_snapshot(
    snapshot: Mapping[str, Any] | None, now: datetime, relationship_id: str | None = None
) -> tuple[list[dict[str, Any]], bool]:
    """The conversation entries the dispatch envelope carries and whether they can be trusted. A stale or absent section is not read, and says so."""
    section = snapshot.get("conversation") if isinstance(snapshot, Mapping) else None
    if not isinstance(section, Mapping) or not isinstance(section.get("entries"), list):
        return [], False
    if not is_fresh(
        section.get("generatedAt", snapshot.get("generatedAt") if snapshot else None),
        snapshot.get("maxAgeSeconds") if snapshot else None,
        now,
    ):
        return [], False
    rows = [
        dict(row)
        for row in section["entries"]
        if isinstance(row, Mapping)
        and (relationship_id is None or str(row.get("relationshipId", relationship_id)) == relationship_id)
    ]
    return rows, True


def _class_of(row: Mapping[str, Any]) -> str | None:
    actor = str(row.get("actor", "")).upper()
    if actor in OWNER_ACTORS:
        return "OWNER_SAID"
    if actor in PROFESSIONAL_ACTORS:
        conclusion = row.get("conclusion") if isinstance(row.get("conclusion"), Mapping) else {}
        recommending = str(row.get("dialogueAct", "")).upper() in RECOMMENDING_ACTS or bool(conclusion.get("recommendation"))
        return "RECOMMENDED" if recommending else "PROFESSIONAL_SAID"
    return None


def select_history(
    entries: Sequence[Mapping[str, Any]],
    *,
    owner_said: str,
    goals: Sequence[Mapping[str, Any]] = (),
    workstreams: Sequence[Mapping[str, Any]] = (),
    decisions: Sequence[Mapping[str, Any]] = (),
    budget: int = MAXIMUM_HISTORY_CHARACTERS,
    limit: int = MAXIMUM_HISTORY_ITEMS,
) -> list[dict[str, Any]]:
    """The entries most relevant to this turn, oldest first, each with the reasons it was chosen, within a character budget and an item limit."""
    rows = sorted(
        (
            row
            for row in entries
            if isinstance(row, Mapping) and isinstance(row.get("text"), str) and _class_of(row) in HISTORY_CLASSES
        ),
        key=lambda row: (int(row.get("sequence", 0) or 0), str(row.get("at", ""))),
    )
    if not rows:
        return []
    active_workstreams = {str(item.get("id")) for item in workstreams if str(item.get("state", "")).upper() not in CLOSED_STATES}
    goal_ids = {str(item.get("id")) for item in goals}
    decision_ids = {str(item.get("id")) for item in decisions}
    wanted = _words(" ".join([owner_said, *(str(item.get("line", "")) for item in (*goals, *workstreams))]))
    count = len(rows)
    scored: list[tuple[float, set[str]]] = []
    for position, row in enumerate(rows):
        why: set[str] = set()
        score = 0.5 ** ((count - 1 - position) / HALF_LIFE_MESSAGES)
        if position >= count - LATEST_MESSAGES:
            why.add("LATEST_EXCHANGE")
        if str(row.get("workstreamRef", "")) in active_workstreams:
            why.add("ACTIVE_WORKSTREAM")
        if str(row.get("goalRef", "")) in goal_ids or str(row.get("decisionRef", "")) in decision_ids:
            why.add("ACTIVE_GOAL")
        conclusion = row.get("conclusion") if isinstance(row.get("conclusion"), Mapping) else {}
        if conclusion.get("openItems"):
            why.add("OPEN_ITEM")
        if _class_of(row) == "RECOMMENDED":
            why.add("RECOMMENDATION")
        words = _words(str(row["text"]))
        if wanted and words:
            overlap = len(words & wanted) / len(words | wanted)
            if overlap >= 0.08:
                why.add("SAME_WORDS")
                score += WEIGHTS["SAME_WORDS"] * min(1.0, overlap * 4)
        score += sum(WEIGHTS[reason] for reason in why if reason != "SAME_WORDS")
        scored.append((score, why))
    by_id = {str(row.get("id")): index for index, row in enumerate(rows) if row.get("id") is not None}
    order = sorted(range(count), key=lambda index: scored[index][0], reverse=True)
    chosen: list[int] = []
    used = 0
    pending: list[int] = list(order)
    while pending and len(chosen) < limit:
        index = pending.pop(0)
        size = min(len(str(rows[index]["text"])), MAXIMUM_HISTORY_TEXT_CHARACTERS)
        if index in chosen or used + size > budget:
            continue
        chosen.append(index)
        used += size
        # A chosen exchange pulls in what it answers, and what answered it, ahead of anything not linked to it.
        linked = [
            by_id[str(target)] for target in (rows[index].get("replyTo"),) if target is not None and str(target) in by_id
        ] + [
            other for other, row in enumerate(rows) if row.get("replyTo") is not None and by_id.get(str(row["replyTo"])) == index
        ]
        for other in linked:
            if other not in chosen and other in pending:
                scored[other][1].add("REFERENCED")
                scored[other] = (scored[other][0] + WEIGHTS["REFERENCED"], scored[other][1])
        pending.sort(key=lambda other: scored[other][0], reverse=True)
    result: list[dict[str, Any]] = []
    for index in sorted(chosen):
        row = rows[index]
        result.append(
            {
                "id": str(row.get("id", f"msg-{index}")),
                "class": _class_of(row),
                "at": str(row.get("at", "")),
                "text": str(row["text"])[:MAXIMUM_HISTORY_TEXT_CHARACTERS],
                "why": sorted(scored[index][1]),
                **({"skill": row["skill"]} if isinstance(row.get("skill"), str) and row["skill"] else {}),
                **({"conclusion": dict(row["conclusion"])} if isinstance(row.get("conclusion"), Mapping) else {}),
            }
        )
    return result


__all__ = ["history_from_snapshot", "select_history"]
