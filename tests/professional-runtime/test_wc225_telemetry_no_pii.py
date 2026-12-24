# Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md §4 SD-26 (R059 PR side)
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R059 (PR side): seeded personal data and secrets never reach a log line, a metric or the trace, and the ten operator answers are
built from ids and digests only. Every seeded value is synthetic."""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc225_support import RELATIONSHIP, TENANT, Rig, v2

from intelligence.telemetry import (
    OperatorAnswers,
    ProfessionalMetrics,
    label,
    log_turn,
    operator_answers,
    outcome_kind,
    safe_id,
)
from intelligence.turn_record import FULL, build_binding, build_turn_record
from trial_planner import StepResult

EMAIL = "asha.rao@example.invalid"
PHONE = "+91 90000 00000"
SECRET = "sk-" + "test-SECRET-0123456789"
NAME = "Asha Rao"
SEEDS = (EMAIL, PHONE, SECRET, NAME, "asha.rao", "90000 00000")
DIGEST = "sha256:" + "ab" * 32


class SeededExecutor:
    """A tool that returns personal data and a secret in its output; the planner must never record the output."""

    async def execute(self, step: Any, wake: Any, context: Any, facts: Any) -> StepResult:
        return StepResult(
            tools_called=[{"tool": "ledger.read", "status": "OK"}],
            saw=[{"evidenceRef": "ledger:l-1"}],
            output={"text": f"{NAME} {PHONE} {SECRET}"},
        )


def binding() -> dict[str, Any]:
    return build_binding(
        professionalTypeId="SYNTHETIC_ALPHA",
        professionalVersion="1.0.0",
        admissionContentDigest=DIGEST,
        artifactDigest=DIGEST,
        policyVersion="1",
        promptLayerPins=[{"name": "base", "version": "1", "digest": DIGEST}],
        domainBlockPins=[{"blockId": "b", "version": "1", "digest": DIGEST}],
        contextSchemaVersion="1",
        toolRegistryDigest=DIGEST,
        modelProfile={"id": "p", "digest": DIGEST},
        costPolicyVersion="1",
        bindingCompleteness=FULL,
    )


def seeded_turn() -> tuple[Rig, Any, dict[str, Any]]:
    rig = Rig(
        owner_said=f"Hello, I am {NAME}, mail {EMAIL} or call {PHONE}; my key is {SECRET}.",
        contacts=(NAME,),
        answers=[v2("PROPOSE", capabilityId="ALPHA_DRAFT")],
        executor=SeededExecutor(),  # type: ignore[arg-type]
    )
    result = rig.run()
    record = build_turn_record(
        result.records[0],
        binding=binding(),
        model_route={"provider": "synthetic-provider", "model": "synthetic-model"},
        skill_versions=["ALPHA_SKILL@1.0.0"],
        request_digest=DIGEST,
        proposal_digest=DIGEST,
        reservation_id="d3b2e1c4-0000-4000-8000-000000000003",
        ce_verdict="ALLOW",
        verification="VERIFIED",
    )
    return rig, result, record


def absent(text: str) -> None:
    for seed in SEEDS:
        assert seed not in text, seed


def test_seeded_personal_data_and_secrets_reach_no_log_line(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.DEBUG)
    _, _, record = seeded_turn()
    log_turn(record, ProfessionalMetrics())
    assert any("professional turn" in message for message in caplog.messages)
    absent(caplog.text)


def test_seeded_personal_data_and_secrets_reach_no_metric_and_no_trace() -> None:
    rig, result, record = seeded_turn()
    metrics = ProfessionalMetrics()
    log_turn(record, metrics)
    answers = operator_answers(record, tenant_id=str(TENANT), relationship_id=RELATIONSHIP, turn_ref="turn-1")
    for surface in (
        json.dumps(metrics.snapshot()),
        json.dumps(answers.as_dict()),
        json.dumps(record),
        json.dumps(list(result.records), default=str),
        json.dumps([event[2] for event in rig.timeline.events], default=str),
        json.dumps(rig.store.get(result.run_id, 0), default=str),
    ):
        absent(surface)


def test_a_label_that_is_personal_text_is_dropped_from_the_log_the_metrics_and_the_trace(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    _, _, record = seeded_turn()
    hostile = {
        **record,
        "typeId": EMAIL,
        "version": f"{NAME} {SECRET}",
        "action": PHONE,
        "ceVerdict": SECRET,
        "verification": NAME,
    }
    metrics = ProfessionalMetrics()
    log_turn(hostile, metrics)
    answers = operator_answers(hostile, tenant_id=EMAIL, relationship_id=NAME, turn_ref=SECRET)
    absent(caplog.text + json.dumps(metrics.snapshot()) + json.dumps(answers.as_dict()))
    assert metrics.snapshot()["turns"][0]["typeId"] == "UNKNOWN" and label(EMAIL) == "UNKNOWN" and safe_id(NAME) is None


def test_the_ten_operator_answers_come_from_the_record_as_ids_and_digests() -> None:
    _, _, record = seeded_turn()
    answers = operator_answers(record, tenant_id=str(TENANT), relationship_id=RELATIONSHIP, turn_ref="turn-1")
    assert isinstance(answers, OperatorAnswers)
    assert answers.professional_version == {
        "typeId": "SYNTHETIC_ALPHA",
        "version": "1.0.0",
        "admissionContentDigest": DIGEST,
        "bindingCompleteness": FULL,
    }
    assert answers.adapter_and_skill_versions == {"adapterDigest": DIGEST, "skillVersions": ["ALPHA_SKILL@1.0.0"]}
    assert answers.model_route == {"provider": "synthetic-provider", "model": "synthetic-model"}
    assert answers.context_references == ["ledger:l-1"]
    assert answers.proposed_decision == {"action": "PROPOSE", "requestDigest": DIGEST, "proposalDigest": DIGEST}
    assert answers.ce_verdict == "ALLOW" and answers.verification == "VERIFIED"
    assert answers.reservation_and_metering["reservationId"] == "d3b2e1c4-0000-4000-8000-000000000003"
    assert answers.executed == [{"tool": "ledger.read", "status": "OK"}]
    assert answers.reason == {"outcome": "EXECUTED", "kind": "EXECUTED"}
    assert answers.tenant_id == str(TENANT) and answers.relationship_id == RELATIONSHIP and answers.turn_ref == "turn-1"


def test_layer_digests_step_index_stop_boundary_and_verdict_slot_are_ids_and_digests_only() -> None:
    _, _, record = seeded_turn()
    slot = {"schema": "s", "verdict": "VERIFIED", "evidenceRefs": ["ev:1", f"{NAME} wrote this"], "noteDigest": DIGEST}
    stopped = {**record, "stepIndex": 2, "outcome": "EMERGENCY_STOP", "verdict": slot}
    answers = operator_answers(stopped)
    assert answers.prompt_layers == [{"name": "base", "version": "1", "digest": DIGEST}]
    assert answers.step_index == 2 and answers.stop_boundary_index == 2
    assert answers.verifier_verdict == {"verdict": "VERIFIED", "evidenceRefs": ["ev:1"], "noteDigest": DIGEST}
    plain = operator_answers(record)
    assert plain.stop_boundary_index is None and plain.verifier_verdict is None
    hostile = {**stopped, "binding": {"promptLayerPins": [{"name": NAME, "version": "1", "digest": SECRET}]}}
    absent(json.dumps(operator_answers(hostile).as_dict()))
    assert operator_answers(hostile).prompt_layers == []


@pytest.mark.parametrize(
    ("outcome", "kind"),
    [
        ("EXECUTED", "EXECUTED"),
        ("GATE_MET", "EXECUTED"),
        ("EMERGENCY_STOP", "STOPPED"),
        ("PLANNER_SWITCH_OFF", "STOPPED"),
        ("TIMEOUT", "FAILED"),
        ("TOOL_FAILED", "FAILED"),
        ("BUDGET_SPENT", "WAITED"),
        ("TEXT_REFUSED", "WAITED"),
        (None, "WAITED"),
    ],
)
def test_the_reason_it_failed_waited_or_stopped_is_one_of_four_kinds(outcome: str | None, kind: str) -> None:
    assert outcome_kind(outcome) == kind


def test_metrics_count_per_professional_and_version_and_settled_paise_only() -> None:
    _, _, record = seeded_turn()
    metrics = ProfessionalMetrics()
    metrics.observe(record)
    metrics.observe({**record, "version": "1.1.0", "outcome": "TIMEOUT", "reservation": {"settledPaise": 7}})
    snapshot = metrics.snapshot()
    assert {(row["typeId"], row["version"], row["outcome"], row["count"]) for row in snapshot["turns"]} == {
        ("SYNTHETIC_ALPHA", "1.0.0", "EXECUTED", 1),
        ("SYNTHETIC_ALPHA", "1.1.0", "FAILED", 1),
    }
    assert {(row["version"], row["paise"]) for row in snapshot["settledPaise"]} == {
        ("1.0.0", record["reservation"]["settledPaise"]),
        ("1.1.0", 7),
    }
