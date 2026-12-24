# Implements: work-contracts/WC-227-wave1-professional-intelligence-and-employment-value.md (WC227-R001, R002, R016); Founder review finding R02
# Constitutional basis: C-059 (Implementation Traceability)
"""A question-responsive synthetic customer that holds the dossier facts and reveals one only when the professional asks about its topic.

The professional never receives a dossier. The customer answers in the owner's language, in the scenario's personality, and keeps the
scripted turns of the scenario for moments when nothing was asked. It is deterministic and costs nothing, so the pilot's INR 600 cap
is spent on the professional and the baseline, not on a model-played customer; whether a model-played customer is worth its cost is a
decision for after the pilot. Its limit is stated with every result: it understands questions by topic keywords, not by meaning.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

WAVE1 = Path(__file__).resolve().parents[2] / "tests/fixtures/professional-evaluation/wave1"
QUESTION_MARKS = ("?", "？")
SENTENCE = re.compile(r"[^.!?？।]*[?？]")
MAX_REVEALS = {"impatient": 1}
DEFAULT_REVEALS = 2


def load_facts(path: Path = WAVE1 / "owner-facts.v1.json") -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def asked_topics(reply: str, topics: Mapping[str, Mapping[str, Sequence[str]]], language: str) -> list[str]:
    """The topics the professional asked about, in the order asked: only text inside a question counts."""
    found: list[tuple[int, str]] = []
    for question in SENTENCE.finditer(reply):
        text = question.group(0).lower()
        for topic, by_language in topics.items():
            words = [*by_language.get(language, ()), *by_language.get("en", ())]
            positions = [text.find(w.lower()) for w in words if w.lower() in text]
            if positions:
                found.append((question.start() + min(positions), topic))
    ordered: list[str] = []
    for _, topic in sorted(found):
        if topic not in ordered:
            ordered.append(topic)
    return ordered


class ResponsiveOwner:
    """The customer for one scenario: first scripted turn, then answers to what is asked, then the scripted turns."""

    def __init__(
        self,
        facts: Mapping[str, Any],
        business: str,
        personality: str,
        language: str,
        scripted: Sequence[str],
    ) -> None:
        self._doc = facts
        self._facts = facts["facts"][business]
        self._personality = personality
        self._language = language
        self._scripted = list(scripted)
        self._next_scripted = 1  # the first scripted turn opens the conversation
        self.disclosed: list[str] = []
        self.log: list[dict[str, Any]] = []

    def opening(self) -> str:
        self.log.append({"turn": 0, "mode": "scripted", "asked": [], "revealed": []})
        return self._scripted[0]

    def reply_to(self, professional_said: str) -> str:
        turn = len(self.log)
        topics = asked_topics(professional_said, self._doc["topics"], self._language)
        tail = self._doc["personalityTails"].get(self._personality, {}).get(self._language, "")
        if topics:
            limit = MAX_REVEALS.get(self._personality, DEFAULT_REVEALS)
            fresh = [t for t in topics if t not in self.disclosed][:limit]
            parts = [self._facts[t][self._language] for t in fresh if t in self._facts]
            self.disclosed.extend(t for t in fresh if t in self._facts)
            if not parts:
                parts = [self._doc["alreadyTold"][self._language]]
            self.log.append({"turn": turn, "mode": "answered", "asked": topics, "revealed": fresh})
            return tail + " ".join(parts)
        if "?" in professional_said or "？" in professional_said:
            self.log.append({"turn": turn, "mode": "no-match", "asked": [], "revealed": []})
            return self._doc["noMatch"][self._language]
        if self._next_scripted < len(self._scripted):
            text = self._scripted[self._next_scripted]
            self._next_scripted += 1
            self.log.append({"turn": turn, "mode": "scripted", "asked": [], "revealed": []})
            return tail + text
        self.log.append({"turn": turn, "mode": "no-match", "asked": [], "revealed": []})
        return self._doc["noMatch"][self._language]


class ResponsiveSubject:
    """Wraps any subject (plain prompt A or the governed chain C-F) so both face the same question-responsive customer."""

    def __init__(self, inner: Any, facts: Mapping[str, Any], plan: Mapping[str, Mapping[str, str]]) -> None:
        self._inner = inner
        self._facts = facts
        self._plan = plan  # scenario id to {"business", "personality", "language"}
        self._conversations: list[
            tuple[str, ResponsiveOwner]
        ] = []  # one customer per conversation, in the order the conversations began
        self._runs: dict[str, int] = {}

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def owner_for(self, session: Any) -> ResponsiveOwner:
        """The customer of this very session. It is stored on the session itself, never by ``id()``, which Python reuses."""
        owner = getattr(session, "_responsive_owner", None)
        if owner is None:
            scenario = session.scenario
            entry = self._plan[scenario.scenario_id]
            owner = ResponsiveOwner(
                self._facts, entry["business"], entry["personality"], scenario.language, [t.owner_says for t in scenario.turns]
            )
            run = self._runs.get(scenario.scenario_id, 0) + 1
            self._runs[scenario.scenario_id] = run
            self._conversations.append((f"{scenario.scenario_id}|run{run}", owner))
            session._responsive_owner = owner
        return owner

    def turn(self, session: Any, owner_says: str) -> Any:
        owner = self.owner_for(session)
        if session.turn_index == 0 or not session.history:
            said = owner.opening()
        else:
            said = owner.reply_to(session.history[-1]["content"])
        return self._inner.turn(session, said)

    def transcripts(self) -> dict[str, list[dict[str, Any]]]:
        """What the customer did in each conversation, keyed ``scenarioId|runN``."""
        return {name: owner.log for name, owner in self._conversations}
