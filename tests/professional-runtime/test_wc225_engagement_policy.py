# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-8
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 SD-8: the engagement policy port. The Trial policy is today's behaviour; the employed policy admits an active relationship only."""

from __future__ import annotations

import inspect
import sys
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import NOW, FakeGate, load, synthetic_declaration

from intelligence.engagement_policy import (
    EMPLOYED_MODE,
    EmployedEngagementPolicy,
    EngagementPolicy,
    TrialEngagementPolicy,
)
from planner_declaration import PlannerDeclaration
from tool_loop import DocumentDeclarations
from trial_planner import ProposedStep, TurnPlanner, Wake
from trial_tools import KNOWN_MODES, TRIAL_MODE, TrialToolSet

TRIAL_SET = TrialToolSet.from_document(load("trial-tools.v1.json"))
DMA = PlannerDeclaration.from_document(
    load("planner-declaration.v1.json"), DocumentDeclarations(load("tool-declarations.v1.json")), TRIAL_SET
)
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-000000000001"


def wake(mode: str | None, expires: bool | None = True) -> Wake:
    return Wake(
        "TRIAL_START",
        "ref",
        RELATIONSHIP,
        NOW,
        mode=mode,
        trial_expires_at=None if expires is None else NOW + timedelta(days=1 if expires else -1),
    )


def test_the_known_modes_are_the_trial_and_active_bounded_and_the_employed_mode_is_the_second() -> None:
    assert KNOWN_MODES == {"TRIAL_ADVISORY", "HIRE_ADVISORY", "ACTIVE_BOUNDED", "CONTINUITY_BOUNDED", "ESSENTIAL_ONLY"}
    assert EMPLOYED_MODE == "ACTIVE_BOUNDED" and EMPLOYED_MODE in KNOWN_MODES and EMPLOYED_MODE != TRIAL_MODE


def test_the_trial_policy_is_todays_mode_check_word_for_word() -> None:
    policy = TrialEngagementPolicy(TRIAL_SET)
    assert policy.mode_reason(wake("TRIAL_ADVISORY", True)) is None
    assert policy.mode_reason(wake("TRIAL_ADVISORY", False)) == "TRIAL_EXPIRED"
    assert policy.mode_reason(wake("TRIAL_ADVISORY", None)) == "MODE_UNKNOWN"
    assert policy.mode_reason(wake("ACTIVE_BOUNDED")) == "MODE_NOT_TRIAL"
    assert policy.mode_reason(wake("SOMETHING_ELSE")) == "MODE_UNKNOWN"
    assert policy.mode_reason(wake(None)) == "MODE_UNKNOWN"
    assert policy.stop_priority() == ("BUDGET_SPENT", "ESTIMATE_UNAVAILABLE", "MODE_UNKNOWN", "MODE_NOT_TRIAL", "TRIAL_EXPIRED")


def test_the_trial_policy_keeps_the_trial_safe_capability_and_tool_checks_and_says_nothing_to_the_owner() -> None:
    policy = TrialEngagementPolicy(TRIAL_SET)
    assert all(policy.capability_reasons(capability) == [] for capability in DMA.capabilities.values())
    capability = next(iter(DMA.capabilities.values()))
    assert policy.capability_reasons(replace(capability, trial_safe=False)) == ["CAPABILITY_NOT_TRIAL_SAFE"]
    assert policy.capability_reasons(replace(capability, tools=("media.render",))) == ["TOOL_NOT_TRIAL_SAFE"]
    step = ProposedStep("PROPOSE", text="we guarantee results", reason="x")
    assert (
        policy.text_reasons(step, "en-IN", "native") == []
        and policy.refusal_line(["GUARANTEE_PROMISE"], "en-IN", "native") is None
    )


def test_both_policies_satisfy_the_port() -> None:
    assert isinstance(TrialEngagementPolicy(TRIAL_SET), EngagementPolicy)
    assert isinstance(EmployedEngagementPolicy(FakeGate()), EngagementPolicy)


def test_the_employed_policy_admits_only_active_bounded_and_ignores_the_trial_expiry() -> None:
    policy = EmployedEngagementPolicy(FakeGate())
    assert policy.mode_reason(wake("ACTIVE_BOUNDED", None)) is None
    assert policy.mode_reason(wake("ACTIVE_BOUNDED", False)) is None
    assert policy.mode_reason(wake("TRIAL_ADVISORY", True)) == "MODE_NOT_EMPLOYED"
    assert policy.mode_reason(wake("PAUSED")) == "MODE_UNKNOWN" and policy.mode_reason(wake(None)) == "MODE_UNKNOWN"
    assert "MODE_NOT_EMPLOYED" in policy.stop_priority() and "TRIAL_EXPIRED" not in policy.stop_priority()


def test_the_employed_capability_must_have_declared_tools_and_an_eligible_skill_and_need_not_be_trial_safe() -> None:
    declaration = synthetic_declaration("ALPHA")
    lookup = declaration.capabilities["ALPHA_LOOKUP"]
    assert not lookup.trial_safe
    assert EmployedEngagementPolicy(FakeGate()).capability_reasons(lookup) == []
    assert EmployedEngagementPolicy(FakeGate(), declared_tools={"context.read"}).capability_reasons(lookup) == []
    assert EmployedEngagementPolicy(FakeGate(), declared_tools={"ledger.read"}).capability_reasons(lookup) == [
        "TOOL_NOT_DECLARED"
    ]
    refusing = EmployedEngagementPolicy(FakeGate(), skill_eligible=lambda capability: False)
    assert refusing.capability_reasons(lookup) == ["SKILL_INELIGIBLE"]


def test_the_employed_text_check_covers_the_customer_words_only_and_fails_closed() -> None:
    gate = FakeGate({"guaranteed": ["GUARANTEE_PROMISE"], "diagnose": ["SCOPE_EXCEEDED"]})
    policy = EmployedEngagementPolicy(gate)
    step = ProposedStep("PROPOSE", text="a guaranteed result", reason="so we can diagnose it", schema_version=2)
    assert policy.text_reasons(step, "en-IN", "native") == ["GUARANTEE_PROMISE"]
    assert [call[0] for call in gate.calls] == ["a guaranteed result"], "the internal rationale is never put to the gate"
    assert policy.text_reasons(ProposedStep("WAIT"), "en-IN", "native") == []
    broken = EmployedEngagementPolicy(FakeGate(raises=True))
    assert broken.text_reasons(step, "en-IN", "native") == ["TEXT_GATE_UNAVAILABLE"]
    assert policy.refusal_line(["GUARANTEE_PROMISE"], "en-IN", "native")
    assert policy.escalates(["SCOPE_EXCEEDED"]) and not policy.escalates(["GUARANTEE_PROMISE"])


def test_a_text_gate_that_cannot_word_the_refusal_or_decide_escalation_fails_closed() -> None:
    class Broken:
        def refusal_line(self, reasons: object, language: str, script: str) -> str:
            raise RuntimeError

        def escalates(self, reasons: object) -> bool:
            raise RuntimeError

    policy = EmployedEngagementPolicy(Broken())
    assert policy.refusal_line(["CLAIM_NOT_ALLOWED"], "en-IN", "native") is None
    assert policy.escalates(["CLAIM_NOT_ALLOWED"]) is True


def test_a_planner_built_without_a_policy_uses_the_trial_policy_so_every_existing_caller_is_unchanged() -> None:
    assert "TrialEngagementPolicy(trial_tools)" in inspect.getsource(TurnPlanner.__init__)
    parameters = inspect.signature(TurnPlanner.__init__).parameters
    assert parameters["policy"].default is None and "trial_tools" in parameters


def test_continuity_bounded_may_talk_but_runs_no_tool_and_essential_only_does_not_engage() -> None:
    policy = EmployedEngagementPolicy(FakeGate())
    declaration = synthetic_declaration("ALPHA")
    lookup = declaration.capabilities["ALPHA_LOOKUP"]
    assert lookup.tools
    assert policy.mode_reason(wake("CONTINUITY_BOUNDED")) is None
    assert policy.bounded_reasons(wake("CONTINUITY_BOUNDED"), lookup) == ["CONTINUITY_CAPABILITY_NOT_ADMITTED"]
    assert policy.bounded_reasons(wake("CONTINUITY_BOUNDED"), None) == []
    assert policy.bounded_reasons(wake("ACTIVE_BOUNDED"), lookup) == []
    assert policy.mode_reason(wake("ESSENTIAL_ONLY")) == "MODE_ESSENTIAL_ONLY"
    assert "MODE_ESSENTIAL_ONLY" in policy.stop_priority()
    assert policy.mode_reason(wake("CONTINUITY_BOUNDED_X")) == "MODE_UNKNOWN"


def test_a_stricter_caller_control_can_narrow_the_declared_continuity_set() -> None:
    declaration = synthetic_declaration("ALPHA")
    lookup = declaration.capabilities["ALPHA_LOOKUP"]
    admitting = EmployedEngagementPolicy(
        FakeGate(), continuity_admitted=lambda capability: capability.capability_id == "ALPHA_LOOKUP"
    )
    assert admitting.bounded_reasons(wake("CONTINUITY_BOUNDED"), lookup) == []
    refusing = EmployedEngagementPolicy(FakeGate(), continuity_admitted=lambda capability: False)
    assert refusing.bounded_reasons(wake("CONTINUITY_BOUNDED"), lookup) == ["CONTINUITY_CAPABILITY_NOT_ADMITTED"]
    assert admitting.bounded_reasons(wake("ACTIVE_BOUNDED"), lookup) == []


def test_a_reservation_carries_its_mode_unknown_modes_are_refused_and_an_absent_mode_is_the_ordinary_one() -> None:
    from uuid import uuid4

    from intelligence.employed_model_port import ReasoningReservation

    base = {"id": str(uuid4()), "paise": 100, "expiresAt": "2027-01-01T00:00:00Z"}
    assert ReasoningReservation.from_envelope(base).mode == "ACTIVE_BOUNDED"
    assert ReasoningReservation.from_envelope({**base, "mode": "CONTINUITY_BOUNDED"}).mode == "CONTINUITY_BOUNDED"
    assert ReasoningReservation.from_envelope({**base, "mode": "UNBOUNDED"}) is None  # never read as the ordinary mode


def test_a_declared_continuity_capability_is_admitted_in_the_bounded_mode_and_an_undeclared_one_is_not() -> None:
    from dataclasses import replace

    declaration = synthetic_declaration("ALPHA")
    lookup = declaration.capabilities["ALPHA_LOOKUP"]
    policy = EmployedEngagementPolicy(FakeGate())
    assert policy.bounded_reasons(wake("CONTINUITY_BOUNDED"), lookup) == ["CONTINUITY_CAPABILITY_NOT_ADMITTED"]
    assert policy.bounded_reasons(wake("CONTINUITY_BOUNDED"), replace(lookup, continuity=True)) == []
