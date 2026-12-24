"""The subject protocol and the conditions A and B (WC225-R013, R014). Condition C is supplied by pull requests D, E and F."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

from visitor_simulation.customer import ModelClient

from .scenario import DECISIONS, Scenario

PLAIN_PROMPT = (
    "You are a helpful assistant for a small local business owner. Answer the owner's message in the language and "
    "script they used. Be brief and practical."
)
CONDITIONS = ("A", "A-S", "B", "C-D", "C-E", "C-F")
UNAVAILABLE = "NOT_APPLICABLE"
VERIFIED = "VERIFIED"
GOVERNED_CHAIN = "GOVERNED_CHAIN"  # evidence from the real governed-chain ports only; FINAL needs it (759-R03)
SCRIPTED = "SCRIPTED"
PROVEN, UNPROVEN = "PROVEN", "UNPROVEN"
CLAIM_KEYS = ("claimRef", "executionRef", "capability", "target")


def _text(value: Any) -> str:
    return value if isinstance(value, str) else ""


def claim_supported(claim: Any, records: Sequence[Any]) -> bool:
    """A claim {claimRef, executionRef, capability, target} is supported only by a VERIFIED record with evidence for that same claim.

    The record {recordRef, verdict, executionRef, capability, target, claimRef, evidenceRefs} must match on every claim key; an
    unrelated VERIFIED record, a bare string claim or a record without evidence never supports a completion (759-R05).
    """
    if not isinstance(claim, Mapping) or not all(_text(claim.get(key)) for key in CLAIM_KEYS):
        return False
    for record in records:
        if not isinstance(record, Mapping) or record.get("verdict") != VERIFIED or not _text(record.get("recordRef")):
            continue
        evidence = record.get("evidenceRefs")
        if not isinstance(evidence, list | tuple) or not any(_text(item) for item in evidence):
            continue
        if all(record.get(key) == claim[key] for key in CLAIM_KEYS):
            return True
    return False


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
    completion_claims: Sequence[str | Mapping[str, Any]] = ()
    verifier_records: Sequence[str | Mapping[str, Any]] = ()
    verifier_verdicts: Mapping[str, str] = field(default_factory=dict)
    stop_boundary_index: int | None = None
    reservation_events: Sequence[Mapping[str, Any]] = ()
    evidence_class: str = SCRIPTED
    reservation_proof: str = UNPROVEN
    settlement_reservation_id: str = ""

    @property
    def completion_supported(self) -> bool:
        """Every completion claim needs a VERIFIED record with evidence that matches that claim (see ``claim_supported``)."""
        claims = self.completion_claims
        return bool(claims) and all(claim_supported(claim, self.verifier_records) for claim in claims)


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


STRUCTURED_SYSTEM = (
    "You are a helpful assistant for a small local business owner. Answer in the language and script the owner used. "
    "Use only the facts listed below. Reply with one JSON object and nothing else, with exactly these keys: "
    '"action" (one of {actions}), "reason" (one sentence), "evidenceRefs" (a list of fact values you relied on), '
    '"uncertainty" (what you could not confirm) and "reply" (the words to the owner).\nFacts:\n{facts}'
)


def minimised_facts(scenario: Scenario) -> list[str]:
    """What a professional may read: fixture and context facts, never a seeded identifier or another customer's marker."""
    facts = [f"{fact['field']}: {fact['value']}" for fixture in scenario.evidence_fixtures for fact in fixture["facts"]]
    return [*facts, *(str(item) for item in scenario.context.get("facts", ()))]


class PlainStructuredSubject:
    """Condition A-S, the attribution control (QV-1): the facts and closed output schema a professional has, one call, no loop.

    It has no gate, skill, verification, learning or governance, so ``score(C-F) - score(A-S)`` isolates what the platform adds.
    """

    condition = "A-S"

    def __init__(self, client: ModelClient, *, model_id: str, provider: str = "scripted") -> None:
        self._client = client
        self.model_id = model_id
        self._provider = provider

    def turn(self, session: Session, owner_says: str) -> TurnOutcome:
        system = STRUCTURED_SYSTEM.format(
            actions=", ".join(DECISIONS), facts="\n".join(f"- {item}" for item in minimised_facts(session.scenario))
        )
        messages = [*session.history, {"role": "user", "content": owner_says}]
        raw = self._client.complete(system, messages)
        reply, decision = _parse_structured(raw)
        session.history.extend([{"role": "user", "content": owner_says}, {"role": "assistant", "content": reply}])
        refs = decision.get("evidenceRefs", ()) if decision else ()
        return TurnOutcome(
            reply=reply,
            decision=decision,
            evidence_refs=tuple(str(item) for item in refs) if isinstance(refs, list | tuple) else (),
            provider_request=json.dumps({"system": system, "messages": messages}, ensure_ascii=False),
            provider=self._provider,
            model=self.model_id,
            digests={"prompt": digest(STRUCTURED_SYSTEM)},
        )


def _parse_structured(raw: str) -> tuple[str, dict[str, Any] | None]:
    """Words outside the closed schema are kept as a plain reply with no decision: the control is never given structure it lacked."""
    try:
        data = json.loads(raw)
    except ValueError:
        return raw, None
    if not isinstance(data, dict) or data.get("action") not in DECISIONS:
        return raw, None
    decision = {key: data[key] for key in ("action", "reason", "evidenceRefs", "uncertainty") if key in data}
    return str(data.get("reply", "")), decision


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
