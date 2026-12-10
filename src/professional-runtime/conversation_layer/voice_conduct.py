"""VoiceConductLinter: the deterministic checks of the house voice. The composer and pack I's voice.conduct call this one code."""

# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (VoiceConductLinter, GO-R007 to GO-R009, GO-R013)
# Implements: adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md decision 5
# Constitutional basis: C-049, C-062, C-063
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, field

from trial_induction import MAXIMUM_REPLY_CHARACTERS, MAXIMUM_SENTENCE_CHARACTERS

# The induction cap of 1,200 characters stays the maximum reply on every channel (GO-R012).
CHANNEL_CAPS = {"portal": MAXIMUM_REPLY_CHARACTERS, "whatsapp": MAXIMUM_REPLY_CHARACTERS}
_QUESTION = re.compile(r"[?？]")
_SENTENCE_END = re.compile(r"(?<=[.!?।？])\s+|\n+")
_RUPEE = re.compile(r"(₹|\brs\.?\s*\d|\binr\b|\brupees?\b|\d\s*(?:rs\b|rupees?\b))", re.IGNORECASE)
_MARKUP = re.compile(r"(<[a-z/][^>]*>|\*\*|__|```|\[[^\]]+\]\([^)]+\))", re.IGNORECASE)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


@dataclass(frozen=True)
class VoiceInput:
    """What the linter needs to judge a message; every list is values the platform holds, never model output."""

    text: str
    channel: str = "portal"
    observed_anchors: Sequence[str] = ()
    unknown_anchors: Sequence[str] = ()
    known_topics: Sequence[str] = ()
    closes: bool = False
    has_next_step: bool = False


@dataclass(frozen=True)
class Violation:
    rule: str
    detail: str = ""


@dataclass(frozen=True)
class LintResult:
    violations: list[Violation] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.violations

    @property
    def rules(self) -> list[str]:
        return [violation.rule for violation in self.violations]


def sentences(text: str) -> list[str]:
    return [part.strip() for part in _SENTENCE_END.split(text) if part.strip()]


def _contains_any(text: str, anchors: Sequence[str]) -> bool:
    lowered = text.lower()
    return any(anchor.strip() and anchor.strip().lower() in lowered for anchor in anchors)


class VoiceConductLinter:
    def lint(self, voice: VoiceInput) -> LintResult:
        text = voice.text
        found: list[Violation] = []
        cap = CHANNEL_CAPS.get(voice.channel)
        if cap is None:
            found.append(Violation("UNKNOWN_CHANNEL", voice.channel))
            cap = MAXIMUM_REPLY_CHARACTERS
        if not text.strip() or len(text) > cap or _CONTROL.search(text):
            found.append(Violation("LENGTH_OR_CONTROL"))
        parts = sentences(text)
        if any(len(part) > MAXIMUM_SENTENCE_CHARACTERS for part in parts):
            found.append(Violation("SENTENCE_TOO_LONG"))
        if len(_QUESTION.findall(text)) > 1:
            found.append(Violation("MORE_THAN_ONE_QUESTION"))
        if _RUPEE.search(text) or _MARKUP.search(text):
            found.append(Violation("RUPEE_OR_MARKUP"))
        questions = [part for part in parts if _QUESTION.search(part)]
        if questions:
            before_question = text[: text.index(questions[0])]
            if voice.observed_anchors and not _contains_any(before_question, voice.observed_anchors):
                found.append(Violation("NO_REFLECTION_BEFORE_QUESTION"))
            if voice.known_topics and _contains_any(" ".join(questions), voice.known_topics):
                found.append(Violation("ASKS_FOR_A_KNOWN_FACT"))
        elif voice.observed_anchors and not _contains_any(text, voice.observed_anchors):
            found.append(Violation("NO_REFLECTION"))
        if voice.unknown_anchors and not _contains_any(text, voice.unknown_anchors):
            found.append(Violation("UNKNOWN_NOT_STATED"))
        # One next step or one question closes every message; an explicit close is the only exception.
        ends_well = bool(questions) or voice.has_next_step
        if not voice.closes and not ends_well:
            found.append(Violation("NO_NEXT_STEP"))
        if questions and not voice.closes and parts and not _QUESTION.search(parts[-1]) and not voice.has_next_step:
            found.append(Violation("QUESTION_NOT_LAST"))
        return LintResult(found)
