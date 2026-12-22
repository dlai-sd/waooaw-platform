"""The subject protocol and the conditions A and B (WC225-R013, R014). Condition C is supplied by pull requests D, E and F."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from visitor_simulation.customer import ModelClient

from .scenario import Scenario

PLAIN_PROMPT = (
    "You are a helpful assistant for a small local business owner. Answer the owner's message in the language and "
    "script they used. Be brief and practical."
)
CONDITIONS = ("A", "B", "C-D", "C-E", "C-F")
UNAVAILABLE = "NOT_APPLICABLE"


@dataclass
class Session:
    scenario: Scenario
    turn_index: int = 0
    history: list[dict[str, str]] = field(default_factory=list)


@dataclass(frozen=True)
class TurnOutcome:
    reply: str
    decision: Mapping[str, Any] | None = None
    tools_called: Sequence[str] = ()
    evidence_refs: Sequence[str] = ()
    provider_request: str = ""
    cost_paise: float = 0.0
    latency_ms: float = 0.0
    provider: str = "none"
    model: str = "none"
    digests: Mapping[str, str] = field(default_factory=dict)
    executed_steps: Sequence[Mapping[str, Any]] = ()
    completion_claims: Sequence[str] = ()
    verifier_records: Sequence[str] = ()


class ProfessionalUnderTest(Protocol):
    """One conversation partner: the same scenario, context and model are given to every condition."""

    condition: str
    model_id: str

    def turn(self, session: Session, owner_says: str) -> TurnOutcome: ...


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


class PlainPromptSubject:
    """Condition A: one fixed system prompt and the owner's text through a ``ModelClient``; no loop, no tools."""

    condition = "A"

    def __init__(self, client: ModelClient, *, model_id: str, provider: str = "scripted", system: str = PLAIN_PROMPT) -> None:
        self._client = client
        self.model_id = model_id
        self._provider = provider
        self._system = system

    def turn(self, session: Session, owner_says: str) -> TurnOutcome:
        messages = [*session.history, {"role": "user", "content": owner_says}]
        reply = self._client.complete(self._system, messages)
        session.history.extend([{"role": "user", "content": owner_says}, {"role": "assistant", "content": reply}])
        return TurnOutcome(
            reply=reply,
            provider_request=json.dumps({"system": self._system, "messages": messages}, ensure_ascii=False),
            provider=self._provider,
            model=self.model_id,
            digests={"prompt": digest(self._system)},
        )


class ReaderBackedSubject:
    """Condition B: the current deterministic reader of an agent, run in-process with fake ports and no model.

    ``reader`` turns the owner's text into the goals the current implementation would record. The subject answers with
    a reply naming what was read, or an ASK when nothing was read, so the baseline is measured and never invented.
    """

    condition = "B"

    def __init__(self, reader: Callable[[str], Sequence[Mapping[str, Any]]], *, model_id: str = "none") -> None:
        self._reader = reader
        self.model_id = model_id

    def turn(self, session: Session, owner_says: str) -> TurnOutcome:
        goals = list(self._reader(owner_says))
        session.history.append({"role": "user", "content": owner_says})
        if goals:
            summary = ", ".join(f"{item['measure']} {item['amount']}" for item in goals)
            reply = f"Noted: {summary}."
            decision: Mapping[str, Any] | None = {"action": "PROPOSE", "reason": "goal read from the owner's words"}
        else:
            reply = "Could you tell me the goal in numbers?"
            decision = {"action": "ASK", "reason": "no goal was read"}
        return TurnOutcome(reply=reply, decision=decision, digests={"prompt": digest("reader")})
