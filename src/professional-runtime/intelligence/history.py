"""Earlier conversation of one relationship, chosen for relevance: what the reasoner may read of what was said, recommended and left open."""

# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); findings H1 to H5
# Constitutional basis: C-059 (Implementation Traceability)
#
# The Business Platform serves the relationship's own recent exchanges in `contextSnapshot.conversation` (tenant- and relationship-scoped, bounded).
# This module only chooses among them. A conversation is never a decision or a verified outcome: it carries one of three conversation classes, and
# approved decisions and ledger outcomes reach the request only through their own members.
#
# What is kept, in order of what the owner would be most hurt to lose:
#   - the owner's own words (objectives, preferences, limits, corrections, changed minds): every one that fits, never shortened;
#   - the latest exchange, and what an exchange answers or was answered by;
#   - an earlier owner statement on the same subject as a kept later one, so a changed objective or a correction keeps both ends;
#   - the professional's earlier recommendations, in full while they fit and shortened (never dropped silently) when the budget is tight;
#   - structure: what is linked to an active workstream, goal or approved decision, and what a message left open.
# Recency is a weight, not a rule, and shared words are one signal of several; no word list and no language is assumed.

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
HALF_LIFE_MESSAGES = 8.0
LATEST_MESSAGES = 2
COMPACT_CHARACTERS = 400
OWNER_SHARE = 0.6
COMMON_SHARE = 0.25
SAME_SUBJECT = 0.18
WEIGHTS = {
    "OWNER_STATEMENT": 0.9,
    "REVISITED": 0.8,
    "LATEST_EXCHANGE": 1.5,
    "ACTIVE_WORKSTREAM": 1.0,
    "ACTIVE_GOAL": 0.8,
    "OPEN_ITEM": 0.6,
    "RECOMMENDATION": 0.5,
    "REFERENCED": 0.7,
    "EARLIER_STATEMENT": 0.7,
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


def _overlap(first: set[str], second: set[str]) -> float:
    return len(first & second) / len(first | second) if first and second else 0.0


def history_from_snapshot(
    snapshot: Mapping[str, Any] | None, now: datetime, relationship_id: str | None = None
) -> tuple[list[dict[str, Any]], bool]:
    """The conversation entries the dispatch envelope carries and whether they can be trusted. A stale or absent section is not read, and says so."""
    section = snapshot.get("conversation") if isinstance(snapshot, Mapping) else None
    if not isinstance(section, Mapping) or not isinstance(section.get("entries"), list):
        return [], False
    generated = section.get("generatedAt", snapshot.get("generatedAt") if snapshot else None)
    if not is_fresh(generated, snapshot.get("maxAgeSeconds") if snapshot else None, now):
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
        raw_conclusion = row.get("conclusion")
        conclusion = raw_conclusion if isinstance(raw_conclusion, Mapping) else {}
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
    classes = [_class_of(row) for row in rows]
    words = [_words(str(row["text"])) for row in rows]
    # A word that most messages share (a greeting, a template, "item") says nothing about which messages are about the same subject: it is left out of
    # the comparison once the conversation is long enough to tell. This is a property of the conversation itself, not a word list or a language.
    if count >= 8:
        frequency: dict[str, int] = {}
        for each in words:
            for word in each:
                frequency[word] = frequency.get(word, 0) + 1
        common = {word for word, seen in frequency.items() if seen / count > COMMON_SHARE}
        words = [each - common for each in words]
        wanted -= common
    owner_positions = [position for position in range(count) if classes[position] == "OWNER_SAID"]
    revisited = {
        position
        for position in owner_positions
        if any(other != position and _overlap(words[position], words[other]) >= SAME_SUBJECT for other in owner_positions)
    }  # the owner came back to this subject: a limit restated, an objective changed, a figure corrected
    scored: list[tuple[float, set[str]]] = []
    for position, row in enumerate(rows):
        why: set[str] = set()
        score = 0.5 ** ((count - 1 - position) / HALF_LIFE_MESSAGES)
        if classes[position] == "OWNER_SAID":
            why.add("OWNER_STATEMENT")
        if position in revisited:
            why.add("REVISITED")
        if position >= count - LATEST_MESSAGES:
            why.add("LATEST_EXCHANGE")
        if str(row.get("workstreamRef", "")) in active_workstreams:
            why.add("ACTIVE_WORKSTREAM")
        if str(row.get("goalRef", "")) in goal_ids or str(row.get("decisionRef", "")) in decision_ids:
            why.add("ACTIVE_GOAL")
        raw_conclusion = row.get("conclusion")
        conclusion = raw_conclusion if isinstance(raw_conclusion, Mapping) else {}
        if conclusion.get("openItems"):
            why.add("OPEN_ITEM")
        if classes[position] == "RECOMMENDED":
            why.add("RECOMMENDATION")
        overlap = _overlap(words[position], wanted)
        if overlap >= 0.08:
            why.add("SAME_WORDS")
            score += WEIGHTS["SAME_WORDS"] * min(1.0, overlap * 4)
        score += sum(WEIGHTS[reason] for reason in why if reason != "SAME_WORDS")
        scored.append((score, why))
    by_id = {str(row.get("id")): index for index, row in enumerate(rows) if row.get("id") is not None}
    pending = sorted(range(count), key=lambda index: scored[index][0], reverse=True)
    chosen: dict[int, int] = {}  # index -> characters taken
    used = 0

    def size_of(index: int, *, compact: bool) -> int:
        full = min(len(str(rows[index]["text"])), MAXIMUM_HISTORY_TEXT_CHARACTERS)
        return min(full, COMPACT_CHARACTERS) if compact else full

    def take(index: int) -> bool:
        """The whole text while it fits; a professional's older reply is shortened to fit; the owner's words are never shortened."""
        nonlocal used
        if index in chosen:
            return True
        if len(chosen) >= limit:
            return False
        for compact in (False, True):
            if compact and (classes[index] == "OWNER_SAID" or "LATEST_EXCHANGE" in scored[index][1]):
                break
            size = size_of(index, compact=compact)
            if used + size <= budget:
                chosen[index] = size
                used += size
                return True
        return False

    def link(index: int, *, answers: bool = True) -> None:
        """What a kept message answers or was answered by (unless `answers` is off), and the earlier owner statement on the same subject, ahead of
        anything unlinked."""
        related: list[tuple[int, str]] = []
        if answers:
            target = rows[index].get("replyTo")
            if target is not None and str(target) in by_id:
                related.append((by_id[str(target)], "REFERENCED"))
            related += [
                (other, "REFERENCED")
                for other, row in enumerate(rows)
                if row.get("replyTo") is not None and by_id.get(str(row["replyTo"])) == index
            ]
        if classes[index] == "OWNER_SAID":
            earlier = [
                (other, _overlap(words[index], words[other]))
                for other in range(index)
                if classes[other] == "OWNER_SAID" and other not in chosen
            ]
            if earlier:
                best, similarity = max(earlier, key=lambda pair: pair[1])
                if similarity >= SAME_SUBJECT:
                    related.append((best, "EARLIER_STATEMENT"))
        for other, reason in related:
            if other in chosen:
                continue
            scored[other][1].add(reason)
            if take(other):
                link(other, answers=answers)

    # The latest exchange first, then the owner's words: they are the cheapest and the most costly to lose, so every one that fits in its share of the
    # budget is kept whole, the oldest included. Beyond that share (a very long conversation) the ranking below decides, and what must outlive the
    # conversation is memory, not history.
    for index in range(max(0, count - LATEST_MESSAGES), count):
        take(index)
    owner_share = int(budget * OWNER_SHARE)
    owner_spent = 0
    for index in pending:
        if classes[index] != "OWNER_SAID" or len(chosen) >= limit:
            continue
        size = size_of(index, compact=False)
        if owner_spent + size <= owner_share and take(index):
            owner_spent += size
            # An important owner statement brings the reply it got (what was agreed, what was advised); an ordinary one does not.
            link(index, answers=bool(scored[index][1] & {"OPEN_ITEM", "ACTIVE_GOAL", "ACTIVE_WORKSTREAM", "REVISITED"}))
    for index in pending:
        if len(chosen) >= limit:
            break
        if take(index):
            link(index)
    result: list[dict[str, Any]] = []
    for index in sorted(chosen):
        row = rows[index]
        text = str(row["text"])[:MAXIMUM_HISTORY_TEXT_CHARACTERS]
        if chosen[index] < len(text):
            text = text[: chosen[index]].rstrip() + "…"
        result.append(
            {
                "id": str(row.get("id", f"msg-{index}")),
                "class": classes[index],
                "at": str(row.get("at", "")),
                "text": text,
                "why": sorted(scored[index][1]),
                **({"skill": row["skill"]} if isinstance(row.get("skill"), str) and row["skill"] else {}),
                **({"conclusion": dict(row["conclusion"])} if isinstance(row.get("conclusion"), Mapping) else {}),
            }
        )
    return result


__all__ = ["history_from_snapshot", "select_history"]
