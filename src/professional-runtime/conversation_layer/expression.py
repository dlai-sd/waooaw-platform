"""ExpressionStage: the one place customer-facing wording is checked and a professional work product is protected."""

# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md §WC236-R015 (one expression stage, work-product integrity)
# Implements: adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md decisions 1 and 4
# Constitutional basis: C-059 (Implementation Traceability)
from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from conversation_layer.voice_conduct import VoiceConductLinter, VoiceInput
from intelligence.text_gate import TextGate, normalise

# A customer draft is a message the skill wrote for a customer; the other kinds are professional work products (content, screenplay, advertisement copy).
CUSTOMER_DRAFT_KINDS = frozenset({"MESSAGE_REPLY", "MESSAGE_OUTBOUND"})
WORK_PRODUCT_KINDS = CUSTOMER_DRAFT_KINDS | frozenset({"CONTENT_DRAFT", "SCREENPLAY", "AD_COPY"})
COMPOSED_REPLY_MAX_CHARACTERS = 1200
_FORBIDDEN_IN_REPLY = ("http://", "https://", "www.", "password", "otp")


@dataclass(frozen=True)
class ExpressedWorkProduct:
    """The work product exactly as the skill wrote it. `lint_rules` is advisory and only set for a customer message."""

    kind: str
    text: str
    lint_rules: tuple[str, ...] = ()


def is_work_product(kind: object) -> bool:
    return kind in WORK_PRODUCT_KINDS


def checked_model_reply(answer: Mapping[str, Any] | None, draft: str) -> str | None:
    """The model's reply when it passes the closed checks, else None. The reply is text only: it may not carry a link or ask for a credential,
    must not be empty or over-long, and must still end in a question when the agent's draft does (the agent's flow keeps asking)."""
    if not isinstance(answer, Mapping):
        return None
    reply = answer.get("reply")
    if not isinstance(reply, str):
        return None
    reply = reply.strip()
    if not reply or len(reply) > COMPOSED_REPLY_MAX_CHARACTERS:
        return None
    lowered = reply.lower()
    if any(token in lowered for token in _FORBIDDEN_IN_REPLY):
        return None
    if draft.rstrip().endswith("?") and not reply.endswith("?"):
        return None
    return reply


def violates_guards(reply: str, guards: Mapping[str, Any]) -> bool:
    """The layer-1 text gate the employed professional's replies pass: a promise or guarantee phrase from the declaration, or a personal-data
    pattern, refuses the reply with no further model call."""
    folded = normalise(reply)
    phrases: list[str] = []
    for entry in guards.get("guaranteePhrases") or []:
        if isinstance(entry, Mapping):
            phrases.extend(normalise(str(phrase)) for phrase in entry.get("phrases", []) if isinstance(phrase, str))
    if phrases and TextGate._matches(folded, phrases):
        return True
    for entry in guards.get("personalDataPatterns") or []:
        source = entry.get("pattern") if isinstance(entry, Mapping) else entry
        if isinstance(source, str) and re.search(source, reply, re.IGNORECASE):
            return True
    return False


class ExpressionStage:
    """Both the layer's composer and the trial's reply composer end here: model wording is accepted only through these checks, and a work
    product passes through with its meaning and integrity untouched."""

    def __init__(self, linter: VoiceConductLinter | None = None) -> None:
        self._linter = linter or VoiceConductLinter()

    @property
    def linter(self) -> VoiceConductLinter:
        return self._linter

    def accept_model_reply(self, answer: Mapping[str, Any] | None, draft: str, guards: Mapping[str, Any]) -> str | None:
        reply = checked_model_reply(answer, draft)
        if reply is not None and violates_guards(reply, guards):
            return None
        return reply

    def work_product(self, kind: object, text: object) -> ExpressedWorkProduct:
        """A work product is never composed, shortened, re-worded or house-voice linted into another shape. Only a customer message is
        checked, and the result is advisory."""
        if not is_work_product(kind) or not isinstance(text, str):
            raise ValueError("not a work product")
        if kind not in CUSTOMER_DRAFT_KINDS:
            return ExpressedWorkProduct(str(kind), text)
        result = self._linter.lint(VoiceInput(text, "portal", (), (), (), closes=True))
        return ExpressedWorkProduct(str(kind), text, tuple(result.rules))
