# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (WC227-R002, R010, R016, R025, R038); Founder review findings R02 to R04
# Constitutional basis: C-059 (Implementation Traceability)
"""The pilot assembled end to end against a scripted platform: responsive customer, exact correlation, pilot cap, refusal without readiness. Zero cost."""

from __future__ import annotations

import itertools
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from professional_evaluation import pilot, readiness
from professional_evaluation.budget import SpendLedger
from professional_evaluation.runner import run_suite
from professional_evaluation.synthetic_customer import load_facts

TENANT = "11111111-1111-1111-1111-111111111111"
RELATIONSHIP = "22222222-2222-2222-2222-222222222222"
PROFESSIONAL_SCRIPT = [
    "What is your monthly budget?",
    "Do you have a website or an Instagram page?",
    "Thank you. I will propose a small plan.",
]


class ScriptedPlatform:
    """Behaves like the conversation and trace routes: one execution per message, one professional reply, a traced settlement."""

    def __init__(self, settled_paise: int = 60) -> None:
        self.messages: list[dict[str, Any]] = []
        self.owner_texts: list[str] = []
        self.executions = itertools.count(1)
        self.calls = 0
        self.settled = settled_paise
        self.by_message: dict[str, str] = {}

    def request(self, method: str, url: str, headers: Mapping[str, str], body: Mapping[str, Any] | None) -> tuple[int, Any]:
        if method == "POST" and url.endswith("/conversation/messages"):
            text = body["content"][0]["text"]  # type: ignore[index]
            self.owner_texts.append(text)
            number = next(self.executions)
            execution = f"00000000-0000-4000-8000-{number:012d}"
            sequence = len(self.messages) + 1
            message_id = f"m-{number}"
            self.by_message[message_id] = execution
            self.messages.append(
                {
                    "messageId": message_id,
                    "sequence": sequence,
                    "actor": "CUSTOMER",
                    "content": [{"text": text}],
                    "partial": False,
                }
            )
            reply = PROFESSIONAL_SCRIPT[self.calls % len(PROFESSIONAL_SCRIPT)]
            self.calls += 1
            self.messages.append(
                {
                    "messageId": f"r-{number}",
                    "sequence": sequence + 1,
                    "actor": "PROFESSIONAL",
                    "content": [{"text": reply}],
                    "partial": False,
                }
            )
            return 202, {"message": self.messages[-2], "executionId": execution}
        if method == "GET" and "/execution" in url:
            message_id = url.rsplit("/messages/", 1)[1].split("/")[0]
            return 200, {"executionId": self.by_message[message_id], "state": "COMPLETED", "partial": False}
        if method == "GET" and "/conversation/messages" in url:
            return 200, {"items": list(self.messages)}
        if method == "GET" and "/founder/professional-turns/" in url:
            execution = url.split("/professional-turns/")[1].split("?")[0]
            number = int(execution.rsplit("-", 1)[1])
            trace = {
                "schemaVersion": "waooaw.professional-turn-trace/v1",
                "turnRef": execution,
                "stepIndex": 0,
                "contextReferences": ["fixture:rehearsal"],
                "proposedDecision": {"action": "ASK", "proposalDigest": "p", "requestDigest": "r"},
                "modelRoute": {"provider": "SCRIPTED", "model": "none"},
                "adapterAndSkillVersions": {"adapterDigest": "a", "manifestDigest": "m"},
                "ceVerdict": "ALLOW",
                "verification": "VERIFIED",
                "executed": {"action": "ASK", "toolsCalled": []},
                "wbeReservationAndMetering": {"id": f"res-{number}", "estimatePaise": 70, "settledPaise": self.settled},
                "promptLayers": [{"name": "digital_marketing_expertise", "version": "1", "digest": "sha256:" + "d" * 64}],
            }
            return 200, {"schemaVersion": "1", "trace": trace}
        if method == "GET" and "/founder/reservations/" in url:
            reservation = url.split("/reservations/")[1].split("/")[0]
            return 200, {
                "schemaVersion": "waooaw.reservation-lifecycle/v1",
                "reservationId": reservation,
                "state": "SETTLED",
                "reservedPaise": 70,
                "settledPaise": self.settled,
                "events": [
                    {"event": "RESERVE", "at": "2026-12-25T09:00:00Z", "evidenceId": None},
                    {"event": "SETTLE", "at": "2026-12-25T09:00:03Z", "evidenceId": "00000000-0000-4000-8000-0000000000aa"},
                ],
            }
        raise AssertionError(f"unexpected call {method} {url}")


def _assemble(tmp_path: Path, platform: ScriptedPlatform):  # type: ignore[no-untyped-def]
    ledger = SpendLedger(tmp_path / "ledger.json", cap_paise=500_000)
    clock = itertools.count(0.0, 0.01)
    budget, subject, driver, reader = pilot.build_governed_subject(
        ledger,
        transport=platform,
        base_url="https://demo.example.invalid",
        tenant_id=TENANT,
        relationship_id=RELATIONSHIP,
        customer_headers=lambda: {"Authorization": "Bearer synthetic"},
        founder_headers=lambda: {"Authorization": "Bearer synthetic"},
        skill_id="CUSTOMER_PROFILING",
        model_id="scripted",
        sleep=lambda _s: None,
        clock=lambda: next(clock),
    )
    return ledger, budget, pilot.responsive(subject), driver, reader


def test_the_pilot_subset_is_ten_scenarios_with_a_dossier_personality_and_language_each() -> None:
    plan = pilot.pilot_plan()
    assert len(plan) == 10 and set(plan["wave1-B07"]) == {"business", "personality", "language"}
    assert [s.scenario_id for s in pilot.load_pilot_scenarios()] == list(plan)


def test_the_assembled_pilot_answers_what_the_professional_asks_correlates_every_turn_and_stays_under_the_cap(
    tmp_path: Path, snapshot: Any
) -> None:
    platform = ScriptedPlatform(settled_paise=60)
    ledger, budget, subject, driver, _reader = _assemble(tmp_path, platform)
    scenarios = pilot.load_pilot_scenarios()
    records = run_suite(subject, scenarios, snapshot, budget=budget, binding="b" * 64, binding_completeness="FULL")
    runs = 3  # the snapshot asks for three runs of every scenario
    assert [r.status for r in records] == ["COMPLETED"] * (10 * runs), [
        (r.scenario_id, r.cause) for r in records if r.status != "COMPLETED"
    ]
    assert {r.reservation_proof for r in records} == {"PROVEN"}
    turns = runs * sum(len(s.turns) for s in scenarios)
    assert turns == runs * 10 * pilot.TURNS_PER_RUN
    assert len(driver.correlations) == len(platform.owner_texts) == turns
    assert all(c["executionId"] and c["replyMessageId"].startswith("r-") for c in driver.correlations)
    facts = load_facts()["facts"]
    plan = pilot.pilot_plan()
    revealed = 0
    for scenario_id, entry in plan.items():
        log = subject.transcripts()[f"{scenario_id}|run1"]
        assert log[0]["mode"] == "scripted" and any(e["mode"] == "answered" for e in log)
        assert len(log) == pilot.TURNS_PER_RUN
        for answered in (e for e in log if e["mode"] == "answered"):
            for topic in answered["revealed"]:
                language = entry["language"]
                assert any(facts[entry["business"]][topic][language] in text for text in platform.owner_texts)
                revealed += 1
    assert revealed >= 10
    assert ledger.scope_spent_paise(pilot.PILOT_SCOPE) == turns * 60 == ledger.total_paise
    assert ledger.scope_spent_paise(pilot.PILOT_SCOPE) <= pilot.PILOT_CAP_PAISE


def test_the_pilot_scope_cap_halts_a_larger_run_before_it_is_passed(tmp_path: Path, snapshot: Any) -> None:
    platform = ScriptedPlatform(settled_paise=8_000)  # 80 rupees a turn: the INR 800 cap is reached after ten turns
    ledger, budget, subject, _driver, _reader = _assemble(tmp_path, platform)
    records = run_suite(
        subject, pilot.load_pilot_scenarios(), snapshot, budget=budget, binding="b" * 64, binding_completeness="FULL"
    )
    assert any(r.status == "INCOMPLETE" and "pilot cap" in r.cause for r in records)
    assert ledger.scope_spent_paise(pilot.PILOT_SCOPE) <= pilot.PILOT_CAP_PAISE
    assert ledger.total_paise <= 500_000


def test_the_live_pilot_is_refused_without_readiness_and_the_reason_names_every_open_gate() -> None:
    root = Path(__file__).resolve().parents[2]
    with pytest.raises(readiness.LiveRunRefusedError) as refused:
        pilot.assert_live_allowed_for_pilot(root, None, None)
    message = str(refused.value)
    assert "spend_ledger_opening_balance_confirmed" not in message  # confirmed by the Founder declaration of 2026-12-24
    assert "demo_provider_profile_and_credential_resolvable=NOT_ATTESTED" in message
    assert "second_provider" not in message and "two_provider" not in message


def test_the_l3_state_is_never_reported_as_consumed_while_d003_is_open() -> None:
    assert pilot.l3_state({"layer:digital_marketing_expertise@1": "sha256:x"}) == "RESOLVED_NOT_PROVEN_CONSUMED"
    assert pilot.l3_state({}) == "NOT_PINNED"


def test_the_governed_pilot_subject_reads_reservation_lifecycle_from_the_founder_route() -> None:
    from professional_evaluation.live_ports import FounderLifecycleReader

    assert FounderLifecycleReader.SCHEMA == "waooaw.reservation-lifecycle/v1"
    source = (Path(pilot.__file__)).read_text(encoding="utf-8")
    assert "lifecycle=FounderLifecycleReader(" in source


def test_the_lifecycle_read_grant_is_a_narrow_read_only_projection_prepared_not_applied() -> None:
    root = Path(__file__).resolve().parents[2]
    sql = (root / "infrastructure/postgres/prepared/99zzzzzzzz-wc227-03-reservation-lifecycle-read.sql").read_text(
        encoding="utf-8"
    )
    assert sql.splitlines()[0] == "-- wc177-apply: update" and "PREPARED, NOT APPLIED" in sql
    assert "GRANT SELECT ON business.reservation_lifecycle_evidence TO business_app" in sql
    projection = sql.split("FROM business.offering_component_reservations")[0]
    for forbidden in ("request_digest", "idempotency_key", "owner_evidence_id", "customer_id"):
        assert forbidden not in projection
    assert "app.current_tenant_id" in sql and "app.current_relationship_id" in sql
    assert not (root / "infrastructure/postgres/init/99zzzzzzzz-wc227-03-reservation-lifecycle-read.sql").exists()
