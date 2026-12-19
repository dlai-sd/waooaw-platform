"""The improvement read: the next turn reads what the owner's edits taught, applies it as a preference to try, and states it only once it repeats."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.12 (WC220-R049)
# Constitutional basis: C-001, C-059, C-101
#
# Reused: `improvement.LESSON_KINDS`, `improvement.MAX_LESSONS` and `improvement.apply_lessons`. The ledger has no writer in this image; the lessons
# arrive through `ledger.read` and this module only reads them.

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from .improvement import LESSON_KINDS, MAX_LESSONS, apply_lessons

RULE_AT = 2


def clean_lessons(raw: Any) -> list[dict[str, Any]]:
    """Only well-formed lessons of a known kind are read; anything else from the ledger is dropped, never repaired."""
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        return []
    clean: list[dict[str, Any]] = []
    for lesson in raw:
        if (
            isinstance(lesson, Mapping)
            and isinstance(lesson.get("lessonId"), str)
            and lesson.get("kind") in LESSON_KINDS
            and type(lesson.get("count")) is int
            and lesson["count"] >= 1
        ):
            clean.append(dict(lesson))
    return clean[-MAX_LESSONS:]


def learned_view(lessons: Sequence[Mapping[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """A lesson from one edit is a preference to try and is not stated; a second consistent edit makes it a rule, shown as "what I learned"."""
    valid = clean_lessons(lessons)
    return {
        "rules": [lesson for lesson in valid if lesson["count"] >= RULE_AT],
        "trying": [lesson for lesson in valid if lesson["count"] < RULE_AT],
    }


def next_draft(text: str, lessons: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The next draft shaped by every lesson read, and the words of the rules only (the owner is never told about a guess)."""
    view = learned_view(lessons)
    shaped = apply_lessons(text, [*view["rules"], *view["trying"]])
    return {"text": shaped["text"], "applied": shaped["applied"], "learned": [str(rule.get("text", "")) for rule in view["rules"] if rule.get("text")]}


def fold_ledger_lessons(existing: Sequence[Mapping[str, Any]], ledger: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The ledger is read, not replayed: a lesson already held keeps the larger count and is never counted again for being read twice."""
    merged = {lesson["lessonId"]: dict(lesson) for lesson in clean_lessons(list(existing))}
    for lesson in clean_lessons(list(ledger)):
        held = merged.get(lesson["lessonId"])
        if held is None:
            merged[lesson["lessonId"]] = dict(lesson)
        elif lesson["count"] > int(held.get("count", 1)):
            held["count"] = lesson["count"]
    return list(merged.values())[-MAX_LESSONS:]


__all__ = ["RULE_AT", "clean_lessons", "fold_ledger_lessons", "learned_view", "next_draft"]
