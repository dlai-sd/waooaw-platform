# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R004 and WC228-R005 (A4 reconfirmation rule, A5 question management)
# Constitutional basis: C-059 (Implementation Traceability)
"""The ask ledger: what the professional has already asked this relationship and what the owner answered.

Built from the relationship's own served conversation (the same tenant- and relationship-scoped rows the history selector reads), so it needs no
new store and no new table. A question the owner has answered is not asked again, in any wording close to it, unless there is a recorded reason
to confirm it once more: the answer is stale (older than `STALE_DAYS`), or the owner is revisiting the same subject in the message being answered.
No word list and no language is assumed: questions end in a question mark and subjects are compared by the words they share.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from intelligence.history import OWNER_ACTORS, PROFESSIONAL_ACTORS, _overlap, _words

STALE_DAYS = 14
SAME_QUESTION = 0.6
REVISITED = 0.3
MINIMUM_WORDS = 3
SHORT_REPLY_WORDS = 4
CONTENT_WORD_LETTERS = 5
REASON_STALE = "STALE_ANSWER"
REASON_REVISITED = "OWNER_REVISITED_SUBJECT"
_QUESTION = re.compile(r"[^?\uff1f.!\n]*[?\uff1f]")


@dataclass(frozen=True)
class Asked:
    """One question the professional put and whether the owner answered it. `pending` marks a question of the professional's latest message, which no later
    owner message in the served rows has answered yet: the message now being answered is the reply, and putting the same question again in the reply to it is a
    repeat whether or not the owner answered it."""

    question: str
    answered: bool
    age_days: float
    pending: bool = False


def questions(text: str) -> list[str]:
    """The sentences of a text that end in a question mark."""
    return [match.group(0).strip() for match in _QUESTION.finditer(text or "") if len(match.group(0).strip()) > 4]


def _moment(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def responds(owner_text: str, question: str) -> bool:
    """Whether an owner message is a reply to the question rather than a question about something else. A statement, a short reply or a message that
    shares a content word of five letters or more with the question responds; a message that is itself a question and shares none does not. No language
    is assumed. Any owner message used to count as an answer, so an offer ("Shall I start?") that the owner passed over by asking something else was
    treated as settled and could not be put again."""
    if "?" not in owner_text and "\uff1f" not in owner_text:
        return True
    if len(owner_text.split()) <= SHORT_REPLY_WORDS:
        return True
    shared = _words(owner_text) & _words(question)
    return any(len(word) >= CONTENT_WORD_LETTERS for word in shared)


def build(entries: Sequence[Mapping[str, Any]], now: datetime) -> list[Asked]:
    """The professional's questions in the served rows, each marked answered when a later owner message responds to it."""
    rows = sorted(
        (row for row in entries if isinstance(row, Mapping) and isinstance(row.get("text"), str)),
        key=lambda row: (int(row.get("sequence", 0) or 0), str(row.get("at", ""))),
    )
    asked: list[Asked] = []
    last_professional = max(
        (index for index, row in enumerate(rows) if str(row.get("actor", "")).upper() in PROFESSIONAL_ACTORS), default=-1
    )
    for index, row in enumerate(rows):
        if str(row.get("actor", "")).upper() not in PROFESSIONAL_ACTORS:
            continue
        found = questions(str(row["text"]))
        if not found:
            continue
        replies = [
            str(later.get("text", ""))
            for later in rows[index + 1 :]
            if str(later.get("actor", "")).upper() in OWNER_ACTORS and str(later.get("text", "")).strip()
        ]
        at = _moment(row.get("at"))
        age = (now - at).total_seconds() / 86400.0 if at else 0.0
        pending = index == last_professional and not replies
        asked += [Asked(question, any(responds(reply, question) for reply in replies), age, pending) for question in found]
    return asked


def from_snapshot(
    snapshot: Mapping[str, Any] | None, entries: Sequence[Mapping[str, Any]], now: datetime, fresh: bool = True
) -> list[Asked]:
    """The ledger for this turn: the questions the platform served from the relationship's whole stored conversation (so a question that fell out of
    the recent window is still known, across conversations and runtime restarts, because the store is the platform's and nothing is kept here),
    together with those visible in the served exchanges. A served question wins over the same question seen in the exchanges. A stale section is not read."""
    section = snapshot.get("conversation") if isinstance(snapshot, Mapping) and fresh else None
    served = section.get("questions") if isinstance(section, Mapping) else None
    ledger: list[Asked] = []
    seen: set[str] = set()
    visible = {" ".join(earlier.question.casefold().split()): earlier for earlier in build(entries, now)}
    for item in served if isinstance(served, list) else []:
        if not isinstance(item, Mapping) or not isinstance(item.get("question"), str):
            continue
        at = _moment(item.get("askedAt"))
        question = str(item["question"]).strip()
        key = " ".join(question.casefold().split())
        # the platform's flag says an owner message followed; where the exchanges are visible the stricter reading (a message that responds) also applies
        answered = bool(item.get("answered")) and (visible[key].answered if key in visible else True)
        pending = visible[key].pending if key in visible else False
        ledger.append(Asked(question, answered, (now - at).total_seconds() / 86400.0 if at else 0.0, pending))
        seen.add(key)
    ledger += [earlier for key, earlier in visible.items() if key not in seen]
    return ledger


def repeated_questions(text: str, asked: Sequence[Asked], owner_said: str) -> list[str]:
    """The questions in `text` that repeat an answered one with no reason to ask again. Empty when every question is new or has a reason."""
    owner_words = _words(owner_said)
    repeats: list[str] = []
    for question in questions(text):
        words = _words(question)
        if len(words) < MINIMUM_WORDS:
            continue
        for earlier in asked:
            earlier_words = _words(earlier.question)
            if len(earlier_words) < MINIMUM_WORDS or _overlap(words, earlier_words) < SAME_QUESTION:
                continue
            if not (earlier.answered or earlier.pending):
                continue
            # A question put in the last message counts as asked whether or not the owner answered it, and may be put again only for a recorded reason: the
            # owner is now (re)visiting that subject (a newly requested activity that needs it) or the answer is stale.
            if earlier.age_days > STALE_DAYS or _overlap(owner_words, earlier_words) >= REVISITED:
                continue  # a recorded reason to confirm once more
            if earlier.pending and len({w for w in owner_words & earlier_words if len(w) >= 4}) >= 2:
                continue  # the owner is asking for something that needs this very answer (two content words of the question in the message)
            repeats.append(question)
            break
    return repeats


def reconfirmation_reason(question: str, asked: Sequence[Asked], owner_said: str) -> str | None:
    """Why a question that repeats an answered one is allowed, or None when it repeats nothing or has no reason."""
    words, owner_words = _words(question), _words(owner_said)
    for earlier in asked:
        earlier_words = _words(earlier.question)
        if (earlier.answered or earlier.pending) and _overlap(words, earlier_words) >= SAME_QUESTION:
            if earlier.age_days > STALE_DAYS:
                return REASON_STALE
            if _overlap(owner_words, earlier_words) >= REVISITED:
                return REASON_REVISITED
    return None


def settled_questions(asked: Sequence[Asked], limit: int = 8) -> list[str]:
    """The questions the owner has answered and that are still fresh, newest last, each once: what the reasoner is told not to ask again."""
    seen: set[str] = set()
    settled: list[str] = []
    for earlier in asked:
        key = " ".join(earlier.question.casefold().split())
        if (
            (earlier.answered or earlier.pending)
            and earlier.age_days <= STALE_DAYS
            and len(_words(earlier.question)) >= MINIMUM_WORDS
            and key not in seen
        ):
            seen.add(key)
            settled.append(earlier.question)
    return settled[-limit:]


__all__ = [
    "Asked",
    "build",
    "from_snapshot",
    "questions",
    "reconfirmation_reason",
    "repeated_questions",
    "settled_questions",
]
