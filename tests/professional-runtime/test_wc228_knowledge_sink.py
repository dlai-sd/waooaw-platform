# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R045 (the runtime's side of the knowledge write route)
# Constitutional basis: C-059, C-063
"""The sink sends exactly the closed body the Business Platform route accepts, names no tenant or relationship in it, and treats any refusal as not stored."""

from __future__ import annotations

from datetime import date
from typing import Any

from intelligence import domain_knowledge as dk
from trial_planner_runtime import KNOWLEDGE_ROUTE, BpKnowledgeSink, BpPlannerClient, PlannerStateUnavailable

CLOSED_KEYS = {
    "key",
    "text",
    "quote",
    "sourceUrl",
    "retrievedOn",
    "claimKind",
    "risk",
    "verificationLevel",
    "support",
    "knowledgeClass",
    "corroboratedBy",
}


class Client(BpPlannerClient):
    def __init__(self, answer: dict[str, Any] | Exception, knowledge: Any = object()) -> None:
        # the planner client's own constructor needs a bridge and a scope; this stand-in replaces every call, so it holds only what its own methods read
        super().__init__(None, None, state=None, cancel=None, ledger=None, knowledge=None)  # type: ignore[arg-type]
        self._knowledge, self.answer, self.sent = knowledge, answer, []

    def _call(self, post: Any, kind: str, relationship_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        self.sent.append((kind, relationship_id, payload))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def fact() -> dict[str, object]:
    claim = dk.Claim(
        text="An aligner is removable.",
        quote="a removable appliance",
        url="https://nrai.org/glossary",
        retrieved_on=date(2026, 12, 26),
        kind="TERMINOLOGY",
        source_date=date(2026, 1, 1),
    )
    return dk.as_observed_fact(claim, dk.Verification(1, dk.LOWER, (), False, (), dk.SUPPORTED))


def test_the_body_is_the_closed_shape_with_no_tenant_or_relationship_and_the_claim_key_as_idempotency_key() -> None:
    client = Client({"status": "RECORDED", "key": "k"})
    item = fact()

    stored = BpKnowledgeSink(client, "rel-1").store(item, str(item["key"]))

    assert stored is True
    kind, relationship, body = client.sent[0]
    assert kind == "industry-knowledge" and relationship == "rel-1"
    assert set(body) <= CLOSED_KEYS and "tenantId" not in body and "relationshipId" not in body
    assert body["key"] == item["key"] and body["knowledgeClass"] == "PUBLIC_INDUSTRY" and body["verificationLevel"] == 1


def test_a_replay_is_stored_and_any_refusal_conflict_or_missing_route_is_not() -> None:
    item = fact()
    assert BpKnowledgeSink(Client({"status": "ALREADY_RECORDED"}), "r").store(item, "k") is True
    assert BpKnowledgeSink(Client(PlannerStateUnavailable("idempotency_conflict")), "r").store(item, "k") is False
    assert BpKnowledgeSink(Client(PlannerStateUnavailable("knowledge_not_storable")), "r").store(item, "k") is False
    assert BpKnowledgeSink(Client({"status": "REFUSED"}), "r").store(item, "k") is False
    assert BpKnowledgeSink(Client({"status": "RECORDED"}, knowledge=None), "r").store(item, "k") is False


def test_the_route_matches_the_platform_grant() -> None:
    assert KNOWLEDGE_ROUTE == ("/internal/v1/knowledge/industry", "writeIndustryKnowledge", "KNOWLEDGE_WRITE")
