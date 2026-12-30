# Implements: work-contracts/WC-232-native-ai-customer-experience.md §3 S05 (WC232-R005, EA-1 gate G1 control-preservation evidence)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-232 S05: the per-skill authority check is an addition, not a replacement. A NON-anchor capability that the per-skill authority grants still cannot
(i) act outside its declared and permitted operation, (ii) execute a consequential action without the owner's decision, or (iii) pass the stop fence
or a held-skill switch. Each is asserted through the real employed runtime or the real executor/applier, with the existing mechanisms only."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_wc232_multi_capability_reasoning import ALL_SKILLS, ANCHOR, SECOND, THIRD, grant, multi_skill_declaration
from wc225_f_support import Executor, body, build, run
from wc225_support import NOW, v2

from intelligence.proposal_executor import CAPABILITY_REFUSED, PROPOSAL_TOOL, ProposalExecutor
from intelligence.wiring import RuntimeKillSwitch
from proposal_applier import ProposalApplier
from trial_planner_runtime import TenantScope

FRESH = {"held_skills": [], "held_skills_at": NOW.isoformat(), "held_skills_max_age_seconds": 300}
GRANTED = [grant(SECOND), grant(THIRD)]
PROPOSE_SECOND = v2("PROPOSE", capabilityId="ENQUIRY_DRAFT", purpose="read the enquiry trend", text="We offer check-ups.")


class Barrier:
    def __init__(self) -> None:
        self.stopped = False

    def is_relationship_stopped(self, tenant: str, relationship: str) -> bool:
        return self.stopped


class Turn:
    """The real employed runtime over a three-skill declaration whose anchor is ANCHOR_SKILL; every skill is admitted and the other two are granted."""

    def __init__(self, answers: list[Any]) -> None:
        self.scope, self.barrier = TenantScope(), Barrier()
        self.executor = Executor()
        self.runtime = build(
            multi_skill_declaration("ALPHA"),
            answers,
            scope=self.scope,
            gateway=self.barrier,
            kill_switch=RuntimeKillSwitch(self.scope.turn, self.barrier),
            executor=self.executor,
            employed_hold=True,
            admitted=lambda _mandate: dict(ALL_SKILLS),
        )

    def run(self, authority: Any = GRANTED, **envelope: Any) -> Any:
        extra = {**FRESH, "skill_authority": authority, **envelope}
        return run(self.runtime, body(mandate_changes={"skill_id": ANCHOR, **extra.pop("mandate", {})}, **extra))

    @staticmethod
    def refusals(outcome: Any) -> list[str]:
        return [reason for record in outcome.result.records for reason in record["gate"]["refusals"]]

    @staticmethod
    def stops(outcome: Any) -> list[str | None]:
        return [(record.get("stop") or {}).get("reason") for record in outcome.result.records]


def test_the_granted_non_anchor_capability_runs_through_the_real_runtime_so_the_controls_below_are_not_vacuous() -> None:
    turn = Turn([PROPOSE_SECOND])
    outcome = turn.run()
    assert turn.executor.calls == 1 and outcome.result.records[0]["capability"]["capabilityId"] == "ENQUIRY_DRAFT"


# operation-level authority (R01-I01-03, J05)
@pytest.mark.parametrize(
    ("proposal", "reason"),
    [
        pytest.param(
            v2("OBSERVE", capabilityId="ENQUIRY_DRAFT", purpose="read", target="own_page"),
            "CAPABILITY_NOT_DECLARED",
            id="undeclared-action",
        ),
        pytest.param(
            v2("PROPOSE", capabilityId="ENQUIRY_PUBLISH_LIVE", purpose="publish it now"),
            "CAPABILITY_NOT_DECLARED",
            id="undeclared-capability",
        ),
        pytest.param(
            {**PROPOSE_SECOND, "approved": "ALLOW", "ceVerdict": "ALLOW"}, "PROPOSAL_SHAPE", id="model-authorises-itself"
        ),
    ],
)
def test_a_granted_non_anchor_skill_cannot_act_outside_its_declared_operation_or_authorise_itself(
    proposal: Any, reason: str
) -> None:
    turn = Turn([proposal, proposal])
    outcome = turn.run()
    assert reason in turn.refusals(outcome) and turn.executor.calls == 0


def test_the_mandates_exclusions_still_bind_a_non_anchor_capability_even_when_its_own_skill_excludes_nothing() -> None:
    turn = Turn([PROPOSE_SECOND, PROPOSE_SECOND])
    outcome = turn.run([grant(SECOND, exclusions=[]), grant(THIRD)], mandate={"exclusions": ("LOOKUP",)})
    assert "SKILL_INELIGIBLE" in turn.refusals(outcome) and turn.executor.calls == 0


def non_anchor_executor(answer: dict[str, Any]) -> tuple[ProposalExecutor, list[Any], list[dict[str, Any]]]:
    runs: list[Any] = []
    registered: list[dict[str, Any]] = []

    class Call:
        def run(self, capability: Any, payload: dict[str, Any], reference: str) -> dict[str, Any]:
            runs.append((capability.capability_id, capability.skill_id, capability.operation))
            return answer

    class Gateway:
        async def propose_artifact(
            self, tenant_id: Any, relationship_id: Any, proposal: dict[str, Any], idempotency_key: Any = None
        ) -> Any:
            registered.append(proposal)
            return SimpleNamespace(json=lambda: {"artifactId": "artifact-1", "digest": "f" * 64})

    tenant = "c2a1d0b3-0000-4000-8000-000000000002"
    executor = ProposalExecutor(multi_skill_declaration("ALPHA"), Call(), ProposalApplier(Gateway()), tenant)  # type: ignore[arg-type]
    return executor, runs, registered


def step(action: str, capability: str = "ENQUIRY_DRAFT") -> Any:
    return SimpleNamespace(action=action, capability_id=capability, purpose="prepare it", target=None)


def wake() -> Any:
    return SimpleNamespace(ref="turn-1", relationship_id="c2a1d0b3-0000-4000-8000-000000000003")


def test_the_executor_runs_a_non_anchor_capability_only_to_propose_never_to_observe_or_wait() -> None:
    executor, runs, registered = non_anchor_executor({"proposals": [{"kind": "CONTENT", "summary": "s", "content": {}}]})
    for refused in (step("OBSERVE"), step("WAIT"), step("PROPOSE", "ENQUIRY_UNDECLARED")):
        assert asyncio.run(executor.execute(refused, wake(), None, ())).status == CAPABILITY_REFUSED
    assert runs == [] and registered == []


# consequential actions (R01-I01-03, R01-I03-02-b, J05-03)
def test_a_non_anchor_result_is_only_registered_for_the_owners_decision_and_nothing_is_executed() -> None:
    executor, runs, registered = non_anchor_executor(
        {"proposals": [{"kind": "CONTENT", "summary": "A reply draft", "content": {"text": "synthetic"}}]}
    )
    outcome = asyncio.run(executor.execute(step("PROPOSE"), wake(), None, ()))
    assert [tool["tool"] for tool in outcome.tools_called] == [PROPOSAL_TOOL]
    assert runs == [("ENQUIRY_DRAFT", SECOND, "LOOKUP")] and [item["artifactType"] for item in registered] == ["CONTENT"]
    assert "approval" not in registered[0] and "digest" not in registered[0]


@pytest.mark.parametrize(
    ("claim", "refusal"),
    [
        ({"approval": "granted"}, "DMA_PROPOSAL_DIGEST_FORBIDDEN"),
        ({"digest": "f" * 64}, "DMA_PROPOSAL_DIGEST_FORBIDDEN"),
        ({"approvalEvidenceId": "x"}, "DMA_PROPOSAL_DIGEST_FORBIDDEN"),
    ],
)
def test_a_non_anchor_result_that_claims_approval_or_a_digest_is_refused_and_registers_nothing(
    claim: dict[str, Any], refusal: str
) -> None:
    executor, _runs, registered = non_anchor_executor(
        {"proposals": [{"kind": "CONTENT", "summary": "s", "content": {}, **claim}]}
    )
    outcome = asyncio.run(executor.execute(step("PROPOSE"), wake(), None, ()))
    assert outcome.status == "REFUSED" and registered == []


@pytest.mark.parametrize("kind", ["SPEND_PLAN", "PLACE_LIVE_ORDER"])
def test_a_non_anchor_result_cannot_register_a_dormant_or_unknown_consequential_kind(kind: str) -> None:
    executor, _runs, registered = non_anchor_executor({"proposals": [{"kind": kind, "summary": "s", "content": {}}]})
    outcome = asyncio.run(executor.execute(step("PROPOSE"), wake(), None, ()))
    assert outcome.status == "REFUSED" and registered == []


# stop fence and held-skill switch (R01-I05-01-a/b, R01-I05-02)
def test_an_emergency_stop_before_the_turn_stops_a_granted_non_anchor_capability() -> None:
    turn = Turn([PROPOSE_SECOND])
    turn.barrier.stopped = True
    outcome = turn.run()
    assert turn.executor.calls == 0 and turn.stops(outcome)[-1] == "EMERGENCY_STOP"


@pytest.mark.parametrize("held", [[SECOND], [THIRD], [ANCHOR]])
def test_a_held_skill_stops_the_whole_turn_so_a_granted_non_anchor_skill_is_not_a_way_round_it(held: list[str]) -> None:
    turn = Turn([PROPOSE_SECOND])
    outcome = turn.run(held_skills=[{"skillId": skill} for skill in held])
    assert turn.executor.calls == 0 and turn.stops(outcome)[-1] == "KILL_SWITCH"


def test_a_stale_held_list_holds_every_skill_including_a_granted_non_anchor_one() -> None:
    turn = Turn([PROPOSE_SECOND])
    outcome = turn.run(held_skills_at=(NOW.replace(year=2025)).isoformat())
    assert turn.executor.calls == 0 and turn.stops(outcome)[-1] in {"STOP_UNKNOWN", "KILL_SWITCH"}
