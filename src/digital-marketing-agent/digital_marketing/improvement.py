"""The improvement loop and the judgement log: what a turn, an owner edit or an owner correction teaches the next draft, and every judgement with its real outcome."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.10, §6.11 (WC220-R030, WC220-R039, WC220-R049)
# Constitutional basis: C-001, C-049, C-059, C-101
#
# The improvement ledger has no writer in this package (the Professional Runtime owns it and this image only reads it through `ledger.read`),
# so every record is returned as `learning` for the caller to write, and the compact lessons and corrections travel in the goal state so the
# next planner, judgement or draft turn reads them. A writer, where one exists, is passed in and used; none is invented. The judgement log is
# a plain data structure the board can read: judgement against real outcome, for review only. It claims no calibration and fits nothing.

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any, Protocol

SIGNALS = ("TURN_OUTCOME", "CORRECTION", "GOAL_REVISED", "PREVIEW_EDIT")
LESSON_KINDS = ("PREFER_SHORTER", "AVOID_HASHTAGS", "AVOID_EMOJI", "USE_OWNER_PHRASE", "AVOID_PHRASE")
OUTCOMES = ("REACHED", "PART_WAY", "NOT_REACHED", "UNKNOWN")
MAX_LESSONS = 12
MAX_LESSONS_PER_EDIT = 3
MAX_CORRECTIONS = 12
MAX_PHRASE = 100
MAX_LOG = 100
CALIBRATION_NOTICE = "No claim of calibration before pilots"
_HASHTAG = re.compile(r"#\w+")
_SENTENCE = re.compile(r"[^.!?\n\u0964]+[.!?\u0964]?")
_SPACES = re.compile(r"[ \t]+")


class LedgerWriter(Protocol):
    """The improvement-ledger write interface, where a caller has one. It receives the records of a turn and may raise."""

    def write(self, records: Sequence[Mapping[str, Any]]) -> None: ...


def record_learning(records: Sequence[Mapping[str, Any]], writer: LedgerWriter | None = None) -> dict[str, Any]:
    """Every record is returned; it is also written when a writer is given. With none, `recorded` is False: the ledger is not writable here."""
    returned = [dict(record) for record in records]
    if writer is None:
        return {"records": returned, "recorded": False}
    writer.write(returned)
    return {"records": returned, "recorded": True}


def _is_emoji(character: str) -> bool:
    return unicodedata.category(character) == "So" or 0x1F000 <= ord(character) <= 0x1FAFF


def _sentences(text: str) -> list[str]:
    return [match.group().strip() for match in _SENTENCE.finditer(text) if match.group().strip()]


def _inert(text: str, maximum: int = MAX_PHRASE) -> str:
    cleaned = re.sub(r"[<>]|\]\(", "", text)
    return re.sub(r"\s+", " ", cleaned).strip()[:maximum]


def _lesson(kind: str, detail: Mapping[str, Any], evidence_ref: str, words: str) -> dict[str, Any]:
    key = hashlib.sha256(f"{kind}|{sorted(detail.items())}".encode()).hexdigest()[:10]
    return {"lessonId": f"ls_{key}", "kind": kind, "detail": dict(detail), "evidenceRef": evidence_ref[:64], "count": 1, "text": words}


def learn_from_edit(item_id: str, original: str, edited: str, *, turn_id: str) -> dict[str, Any]:
    """What an owner's edit to a preview teaches (R049): deterministic differences only (length, hashtags, emoji, a sentence added or
    removed). A lesson never touches a fact or a claim check; a single edit adds a lesson of count one, which repeated edits raise."""
    ref = f"{turn_id}:{item_id}"
    lessons: list[dict[str, Any]] = []
    if _HASHTAG.search(original) and not _HASHTAG.search(edited):
        lessons.append(_lesson("AVOID_HASHTAGS", {}, ref, "I learned: no hashtags on our posts."))
    if any(_is_emoji(c) for c in original) and not any(_is_emoji(c) for c in edited):
        lessons.append(_lesson("AVOID_EMOJI", {}, ref, "I learned: no emoji on our posts."))
    if edited.strip() and len(edited) <= 0.8 * len(original):
        lessons.append(_lesson("PREFER_SHORTER", {"maxChars": -(-len(edited.strip()) // 20) * 20}, ref, "I learned: shorter posts suit us."))
    before, after = _sentences(original), _sentences(edited)
    added = [s for s in after if s not in before and len(s) <= MAX_PHRASE and not _HASHTAG.search(s)]
    removed = [s for s in before if s not in after and len(s) <= MAX_PHRASE and not _HASHTAG.search(s)]
    if added:
        lessons.append(_lesson("USE_OWNER_PHRASE", {"phrase": _inert(added[0])}, ref, "I learned: a line in our own words that we like to keep."))
    elif removed and after:
        lessons.append(_lesson("AVOID_PHRASE", {"phrase": _inert(removed[0])}, ref, "I learned: a line we prefer to leave out."))
    lessons = lessons[:MAX_LESSONS_PER_EDIT]
    record = {
        "signal": "PREVIEW_EDIT",
        "itemId": item_id[:64],
        "turnId": turn_id,
        "evidenceRef": ref[:64],
        "lessonKinds": [lesson["kind"] for lesson in lessons],
    }
    return {"learning": [record], "lessons": lessons}


def merge_lessons(existing: Sequence[Mapping[str, Any]], new: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The same lesson again raises its count instead of repeating; the list is bounded and the newest lessons are kept."""
    merged = {lesson["lessonId"]: dict(lesson) for lesson in existing}
    for lesson in new:
        if lesson["lessonId"] in merged:
            merged[lesson["lessonId"]]["count"] = int(merged[lesson["lessonId"]]["count"]) + 1
            merged[lesson["lessonId"]]["evidenceRef"] = lesson["evidenceRef"]
        else:
            merged[lesson["lessonId"]] = dict(lesson)
    return list(merged.values())[-MAX_LESSONS:]


def apply_lessons(text: str, lessons: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The next draft shaped by what the owner changed before. Returns the new text and the lessons that changed it."""
    result, applied = text, []
    for lesson in lessons:
        kind, detail = lesson["kind"], lesson.get("detail", {})
        before = result
        if kind == "AVOID_HASHTAGS":
            result = _SPACES.sub(" ", _HASHTAG.sub("", result)).strip()
        elif kind == "AVOID_EMOJI":
            result = "".join(c for c in result if not _is_emoji(c)).strip()
        elif kind == "PREFER_SHORTER":
            kept: list[str] = []
            for sentence in _sentences(result):
                if kept and len(" ".join([*kept, sentence])) > int(detail.get("maxChars", len(result))):
                    break
                kept.append(sentence)
            result = " ".join(kept) or result
        elif kind == "USE_OWNER_PHRASE" and detail.get("phrase") and detail["phrase"] not in result:
            result = f"{result} {detail['phrase']}".strip()
        elif kind == "AVOID_PHRASE" and detail.get("phrase"):
            rest = " ".join(s for s in _sentences(result) if detail["phrase"].lower() not in s.lower())
            result = rest or result
        if result != before:
            applied.append(lesson["lessonId"])
    return {"text": result, "applied": applied}


def log_judgement(
    log: Sequence[Mapping[str, Any]],
    *,
    goal_id: str,
    judgement: Mapping[str, Any],
    package_code: str | None,
    units: Mapping[str, Any],
    as_of: str | None,
) -> list[dict[str, Any]]:
    """Every judgement actually shown to the owner is logged with its fit word, who reasoned it (the model or the rule), the package and its
    counted units, and a digest of the evidence it read. The log is for later review only: nothing reads it to fit, tune or predict."""
    entries = [dict(entry) for entry in log]
    judgement_id = "jd_" + hashlib.sha256(f"{goal_id}|{judgement['evidenceDigest']}|{package_code}".encode()).hexdigest()[:12]
    if any(entry["judgementId"] == judgement_id for entry in entries):
        return entries
    entries.append(
        {
            "judgementId": judgement_id,
            "goalId": goal_id,
            "fit": judgement["fit"],
            "reasonedBy": judgement["reasonedBy"],
            "packageCode": package_code,
            "units": {str(key): value for key, value in sorted(units.items())},
            "evidenceDigest": judgement["evidenceDigest"],
            "statedAt": as_of,
            "outcome": None,
        }
    )
    return entries[-MAX_LOG:]


def record_outcome(log: Sequence[Mapping[str, Any]], judgement_id: str, outcome: str, observed_at: str) -> list[dict[str, Any]]:
    """After the trial, what really happened to a goal that was judged: one closed word, kept beside the judgement for review. No fitting."""
    if outcome not in OUTCOMES or not isinstance(observed_at, str) or not observed_at.strip():
        raise ValueError("JUDGEMENT_OUTCOME_INVALID")
    entries = [dict(entry) for entry in log]
    for entry in entries:
        if entry["judgementId"] == judgement_id:
            entry["outcome"] = {"word": outcome, "observedAt": observed_at[:32]}
            return entries
    raise ValueError("JUDGEMENT_UNKNOWN")


def judgement_report(log: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Counts only: how many judgements were shown per fit word and how the real outcomes were recorded beside them, for review. The report
    claims no calibration and computes no rate, share or score."""
    by_fit: dict[str, dict[str, Any]] = {}
    for entry in log:
        row = by_fit.setdefault(entry["fit"], {"stated": 0, "outcomes": {}})
        row["stated"] += 1
        if entry.get("outcome"):
            word = entry["outcome"]["word"]
            row["outcomes"][word] = row["outcomes"].get(word, 0) + 1
    return {
        "stated": len(log),
        "withOutcome": sum(1 for entry in log if entry.get("outcome")),
        "byFit": by_fit,
        "claim": "NONE_BEFORE_PILOTS",
        "notice": CALIBRATION_NOTICE,
    }


def learn_from_correction(
    goal_id: str,
    assumption_id: str,
    text: str,
    *,
    turn_id: str,
    piece_id: str | None = None,
) -> dict[str, Any]:
    """What an owner's correction of an assumption teaches (R049): the correction is kept as the owner's own words with its evidence reference,
    so the next judgement reads it as told by the owner instead of as an assumption. Nothing is inferred from it here."""
    ref = f"{turn_id}:{assumption_id}"[:64]
    correction = {
        "correctionId": "co_" + hashlib.sha256(f"{goal_id}|{assumption_id}".encode()).hexdigest()[:10],
        "goalId": goal_id[:32],
        "assumptionId": assumption_id[:32],
        "pieceId": piece_id[:32] if piece_id else None,
        "text": _inert(text, 200),
        "evidenceRef": ref,
    }
    record = {
        "signal": "CORRECTION",
        "targetKind": "ASSUMPTION",
        "goalId": correction["goalId"],
        "assumptionId": correction["assumptionId"],
        "turnId": turn_id,
        "evidenceRef": ref,
    }
    return {"learning": [record], "correction": correction}


def merge_corrections(existing: Sequence[Mapping[str, Any]], new: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """A newer correction of the same assumption replaces the older one; the list is bounded and the newest are kept."""
    merged = {correction["correctionId"]: dict(correction) for correction in existing}
    for correction in new:
        merged.pop(correction["correctionId"], None)
        merged[correction["correctionId"]] = dict(correction)
    return list(merged.values())[-MAX_CORRECTIONS:]


__all__ = [
    "CALIBRATION_NOTICE",
    "LedgerWriter",
    "OUTCOMES",
    "SIGNALS",
    "apply_lessons",
    "judgement_report",
    "learn_from_correction",
    "learn_from_edit",
    "log_judgement",
    "merge_corrections",
    "merge_lessons",
    "record_learning",
    "record_outcome",
]
