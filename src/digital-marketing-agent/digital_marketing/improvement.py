"""The improvement loop and the calibration log: what a turn or an owner edit teaches the next draft, and every range with its real outcome."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.10, §6.11 (WC220-R030, WC220-R039, WC220-R049)
# Constitutional basis: C-001, C-049, C-059, C-101
#
# The improvement ledger has no writer in this package (the Professional Runtime owns it and this image only reads it through `ledger.read`),
# so every record is returned as `learning` for the caller to write, and the compact lessons travel in the goal state so the next
# planner or draft turn reads them. A writer, where one exists, is passed in and used; none is invented. The calibration log is a plain
# data structure the board can read. It claims no calibration: the report says so until pilots.

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Mapping, Sequence
from typing import Any, Protocol

SIGNALS = ("TURN_OUTCOME", "CORRECTION", "GOAL_REVISED", "PREVIEW_EDIT")
LESSON_KINDS = ("PREFER_SHORTER", "AVOID_HASHTAGS", "AVOID_EMOJI", "USE_OWNER_PHRASE", "AVOID_PHRASE")
MAX_LESSONS = 12
MAX_LESSONS_PER_EDIT = 3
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


def log_prediction(log: Sequence[Mapping[str, Any]], *, goal_id: str, response: Mapping[str, Any], as_of: str | None) -> list[dict[str, Any]]:
    """Every range actually stated to the owner is logged with its method and its evidence mix. A thin-evidence answer states no range
    and is never logged (there is nothing to calibrate)."""
    entries = [dict(entry) for entry in log]
    stated = response.get("range")
    if response.get("status") != "OK" or not isinstance(stated, Mapping):
        return entries
    prediction_id = "pred_" + hashlib.sha256(f"{goal_id}|{response['inputsDigest']}".encode()).hexdigest()[:12]
    if any(entry["predictionId"] == prediction_id for entry in entries):
        return entries
    entries.append(
        {
            "predictionId": prediction_id,
            "goalId": goal_id,
            "metricId": stated["metricId"],
            "range": {"low": stated["low"], "high": stated["high"], "unit": stated["unit"]},
            "horizonDays": stated["horizonDays"],
            "statedAt": as_of,
            "methodVersion": response["methodVersion"],
            "calibration": "STILL_LEARNING",
            "evidenceMix": dict(response["evidenceMix"]),
            "outcome": None,
        }
    )
    return entries[-MAX_LOG:]


def record_outcome(log: Sequence[Mapping[str, Any]], prediction_id: str, value: float, observed_at: str) -> list[dict[str, Any]]:
    """The later real outcome of a stated range: whether it fell inside, and by how much it missed."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value < 0:
        raise ValueError("CALIBRATION_OUTCOME_INVALID")
    entries = [dict(entry) for entry in log]
    for entry in entries:
        if entry["predictionId"] == prediction_id:
            low, high = entry["range"]["low"], entry["range"]["high"]
            inside = low <= value <= high
            entry["outcome"] = {
                "value": value,
                "observedAt": observed_at,
                "inRange": inside,
                "errorSize": 0 if inside else min(abs(value - low), abs(value - high)),
            }
            return entries
    raise ValueError("CALIBRATION_PREDICTION_UNKNOWN")


def calibration_report(log: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """The share of outcomes inside the stated ranges, by method version, with the notice that no calibration is claimed before pilots."""
    by_method: dict[str, dict[str, int]] = {}
    for entry in log:
        row = by_method.setdefault(entry["methodVersion"], {"stated": 0, "withOutcome": 0, "inRange": 0})
        row["stated"] += 1
        if entry.get("outcome"):
            row["withOutcome"] += 1
            row["inRange"] += 1 if entry["outcome"]["inRange"] else 0
    measured = sum(row["withOutcome"] for row in by_method.values())
    inside = sum(row["inRange"] for row in by_method.values())
    return {
        "stated": len(log),
        "withOutcome": measured,
        "inRange": inside,
        "inRangeShare": None if measured == 0 else round(inside / measured, 3),
        "byMethod": by_method,
        "claim": "NONE_BEFORE_PILOTS",
        "notice": CALIBRATION_NOTICE,
    }


__all__ = [
    "CALIBRATION_NOTICE",
    "LedgerWriter",
    "SIGNALS",
    "apply_lessons",
    "calibration_report",
    "learn_from_edit",
    "log_prediction",
    "merge_lessons",
    "record_learning",
    "record_outcome",
]
