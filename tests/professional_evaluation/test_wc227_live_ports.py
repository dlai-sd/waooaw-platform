# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-09); work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.3
# Constitutional basis: C-059 (Implementation Traceability)
"""The real live-chain ports over a fake transport: routes, headers, idempotency, wait limit and honest provenance; no network, no credential."""

from __future__ import annotations

import itertools
import json
from collections.abc import Mapping
from typing import Any

import pytest
from conftest import make_scenario
from professional_evaluation.budget import EvaluationBudget, SpendCapExceeded, SpendLedger, reconcile_unsettled
from professional_evaluation.live_chain import PROVENANCE, LiveChainSubject
from professional_evaluation.live_ports import (
    AmbiguousReply,
    ExecutionFailed,
    CustomerConversationDriver,
    FounderLifecycleReader,
    FounderTraceReader,
    TraceBackedSettlement,
    TransportError,
)
from professional_evaluation.subjects import GOVERNED_CHAIN, UNPROVEN, Session

BASE = "https://demo.example.invalid"
TENANT = "11111111-1111-1111-1111-111111111111"
RELATIONSHIP = "22222222-2222-2222-2222-222222222222"
EXECUTION = "33333333-3333-3333-3333-333333333333"
TOKEN = "synthetic-token-never-printed"


class FakePlatform:
    """Answers the three routes the way the Business Platform shapes them; records every call."""

    def __init__(
        self,
        *,
        replies_after: int = 1,
        send_status: int = 202,
        trace_status: int = 200,
        exec_state: str = "COMPLETED",
        exec_id: str | None = None,
        extra_replies: int = 0,
        trace_turn_ref: str | None = None,
    ) -> None:
        self.calls: list[tuple[str, str, Mapping[str, str], Any]] = []
        self.replies_after = replies_after
        self.polls = 0
        self.send_status = send_status
        self.trace_status = trace_status
        self.exec_state = exec_state
        self.exec_id = exec_id or EXECUTION
        self.extra_replies = extra_replies
        self.trace_turn_ref = trace_turn_ref or EXECUTION

    def request(self, method: str, url: str, headers: Mapping[str, str], body: Mapping[str, Any] | None) -> tuple[int, Any]:
        self.calls.append((method, url, dict(headers), body))
        if method == "POST" and url.endswith("/conversation/messages"):
            if self.send_status not in (200, 202):
                return self.send_status, {"code": "CONVERSATION_REQUEST_INVALID"}
            message = {"messageId": "m-1", "sequence": 10, "actor": "OWNER", "content": [], "partial": False}
            return self.send_status, {"outcome": "ACCEPTED", "message": message, "executionId": EXECUTION}
        if method == "GET" and url.endswith("/messages/m-1/execution"):
            return 200, {"executionId": self.exec_id, "state": self.exec_state, "partial": False}
        if method == "GET" and "/conversation/messages" in url:
            self.polls += 1
            items = [{"sequence": 10, "actor": "OWNER", "content": [{"text": "hello"}], "partial": False}]
            if self.polls >= self.replies_after:
                items.append(
                    {
                        "messageId": "r-1",
                        "sequence": 11,
                        "actor": "PROFESSIONAL",
                        "content": [{"text": "Namaste, tell me about the salon."}],
                        "partial": False,
                    }
                )
                for extra in range(self.extra_replies):
                    items.append(
                        {
                            "messageId": f"r-{extra + 2}",
                            "sequence": 12 + extra,
                            "actor": "PROFESSIONAL",
                            "content": [{"text": "another"}],
                            "partial": False,
                        }
                    )
            return 200, {"items": items}
        if method == "GET" and "/founder/professional-turns/" in url:
            if self.trace_status != 200:
                return self.trace_status, None
            return 200, {"schemaVersion": "1", "trace": {**_trace(), "turnRef": self.trace_turn_ref}}
        raise AssertionError(f"unexpected call {method} {url}")


def _trace() -> dict[str, Any]:
    return {
        "schemaVersion": "waooaw.professional-turn-trace/v1",
        "turnRef": EXECUTION,
        "stepIndex": 0,
        "contextReferences": ["fixture:locality"],
        "proposedDecision": {"action": "OBSERVE", "proposalDigest": "p1", "requestDigest": "r1"},
        "modelRoute": {"provider": "provider-x", "model": "model-x"},
        "adapterAndSkillVersions": {"adapterDigest": "a1", "manifestDigest": "m1"},
        "ceVerdict": "ALLOW",
        "verification": "VERIFIED",
        "executed": {"action": "OBSERVE", "toolsCalled": []},
        "wbeReservationAndMetering": {"id": "res-1", "estimatePaise": 50, "settledPaise": 40},
        "promptLayers": [{"name": "base", "version": "1", "digest": "d1"}],
        "stopBoundaryIndex": 2,
        "verifierVerdicts": [{"stepIndex": 1, "verdict": "VERIFIED", "evidenceRefs": ["ev:1"], "noteDigest": "n1"}],
    }


def _ports(platform: FakePlatform, step: float = 0.1):
    ticks = itertools.count(0.0, step)
    driver = CustomerConversationDriver(
        BASE,
        TENANT,
        RELATIONSHIP,
        lambda: {"Authorization": f"Bearer {TOKEN}"},
        skill_id="CUSTOMER_PROFILING",
        transport=platform,
        max_wait_s=10,
        sleep=lambda _s: None,
        clock=lambda: next(ticks),
    )
    reader = FounderTraceReader(BASE, lambda: {"Authorization": f"Bearer {TOKEN}"}, transport=platform)
    return driver, reader, TraceBackedSettlement(reader)


def test_the_driver_posts_with_an_idempotency_key_and_returns_the_reply_and_the_execution_as_turn_ref() -> None:
    platform = FakePlatform()
    driver, _, _ = _ports(platform)
    reply = driver.send(Session(make_scenario()), "hello")
    assert reply.reply == "Namaste, tell me about the salon."
    assert reply.turn_ref == EXECUTION and reply.tenant_id == TENANT and reply.relationship_id == RELATIONSHIP
    method, url, headers, body = platform.calls[0]
    assert method == "POST" and url == f"{BASE}/api/v1/employment/relationships/{RELATIONSHIP}/conversation/messages"
    assert len(headers["Idempotency-Key"]) == 36 and body["skillId"] == "CUSTOMER_PROFILING"
    assert body["content"][0]["text"] == "hello" and body["channel"] == "WEB"


def test_the_driver_polls_until_a_complete_reply_and_refuses_after_the_wait_limit() -> None:
    patient = FakePlatform(replies_after=3)
    _ports(patient)[0].send(Session(make_scenario()), "hello")
    assert patient.polls == 3
    silent = FakePlatform(replies_after=10**6)
    with pytest.raises(TransportError, match="may have been chargeable"):
        _ports(silent, step=4.0)[0].send(Session(make_scenario()), "hello")


def test_a_rejected_message_is_an_error_not_a_reply() -> None:
    with pytest.raises(TransportError, match="HTTP 400"):
        _ports(FakePlatform(send_status=400))[0].send(Session(make_scenario()), "hello")


def test_the_trace_reader_uses_the_founder_route_and_a_missing_trace_is_none() -> None:
    platform = FakePlatform()
    _, reader, _ = _ports(platform)
    body = reader.read(EXECUTION, TENANT, RELATIONSHIP)
    assert body is not None
    method, url, _h, _b = platform.calls[0]
    assert (
        method == "GET"
        and url == f"{BASE}/api/v1/founder/professional-turns/{EXECUTION}?tenantId={TENANT}&relationshipId={RELATIONSHIP}"
    )
    assert _ports(FakePlatform(trace_status=404))[1].read(EXECUTION, TENANT, RELATIONSHIP) is None
    with pytest.raises(TransportError, match="HTTP 403"):
        _ports(FakePlatform(trace_status=403))[1].read(EXECUTION, TENANT, RELATIONSHIP)


def test_the_settlement_is_the_traced_governed_cost_and_unknown_reservations_have_none() -> None:
    _, reader, settlement = _ports(FakePlatform())
    reader.read(EXECUTION, TENANT, RELATIONSHIP)
    settled = settlement.settlement("res-1")
    assert settled is not None and settled.settled_paise == 40
    assert settlement.settlement("res-other") is None


def test_the_real_ports_declare_provenance_but_no_lifecycle_port_exists_so_the_reservation_proof_is_unproven(
    tmp_path: Any,
) -> None:
    platform = FakePlatform()
    driver, reader, settlement = _ports(platform)
    assert all(getattr(type(p), "PROVENANCE", None) == PROVENANCE for p in (driver, reader, settlement))
    budget = EvaluationBudget(SpendLedger(tmp_path / "ledger.json", cap_paise=100_000))
    subject = LiveChainSubject(budget, model_id="model-x", max_turn_paise=100, driver=driver, trace=reader, settlement=settlement)
    outcome = subject.turn(Session(make_scenario()), "hello")
    assert subject.outcome_evidence_class == GOVERNED_CHAIN
    assert outcome.reservation_proof == UNPROVEN
    assert outcome.cost_paise == 40


def test_no_credential_is_stored_or_echoed() -> None:
    platform = FakePlatform()
    driver, reader, settlement = _ports(platform)
    driver.send(Session(make_scenario()), "hello")
    reader.read(EXECUTION, TENANT, RELATIONSHIP)
    for obj in (driver, reader, settlement):
        assert TOKEN not in json.dumps(
            {k: str(v) for k, v in vars(obj).items() if k not in ("_headers", "_transport", "_sleep", "_clock")}
        )


# ---- R03: exact reply-to-execution correlation -------------------------------------------------------------------------------


def test_the_reply_is_bound_to_the_execution_the_message_was_given_and_the_binding_is_recorded() -> None:
    platform = FakePlatform()
    driver, _, _ = _ports(platform)
    reply = driver.send(Session(make_scenario()), "hello")
    assert reply.turn_ref == EXECUTION
    assert driver.correlations == [{"messageId": "m-1", "executionId": EXECUTION, "replyMessageId": "r-1", "replySequence": 11}]
    methods_and_paths = [(m, u.split("/conversation/")[-1]) for m, u, _h, _b in platform.calls]
    assert ("GET", "messages/m-1/execution") in methods_and_paths


def test_an_execution_that_is_not_the_one_the_submission_named_is_a_correlation_mismatch() -> None:
    platform = FakePlatform(exec_id="99999999-9999-9999-9999-999999999999")
    with pytest.raises(TransportError, match="correlation mismatch"):
        _ports(platform)[0].send(Session(make_scenario()), "hello")


@pytest.mark.parametrize("state", ["FAILED", "CANCELLED"])
def test_a_failed_or_cancelled_execution_has_no_reply_to_correlate(state: str) -> None:
    with pytest.raises(ExecutionFailed) as caught:
        _ports(FakePlatform(exec_state=state))[0].send(Session(make_scenario()), "hello")
    assert caught.value.execution_id == EXECUTION


def test_two_professional_messages_after_the_owner_message_are_refused_not_guessed() -> None:
    with pytest.raises(AmbiguousReply, match="not unique") as caught:
        _ports(FakePlatform(extra_replies=1))[0].send(Session(make_scenario()), "hello")
    assert caught.value.execution_id == EXECUTION


def test_a_trace_that_names_a_different_turn_is_refused() -> None:
    _, reader, _ = _ports(FakePlatform(trace_turn_ref="aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"))
    with pytest.raises(TransportError, match="correlation mismatch"):
        reader.read(EXECUTION, TENANT, RELATIONSHIP)


# ---- R04: the pilot cap and timeout expenditure ------------------------------------------------------------------------------

PILOT_CAP = 60_000  # INR 600 in paise


class PricedDriver:
    """A scripted driver whose reservation estimate and settlement the test controls; used only to drive the budget."""

    PROVENANCE = PROVENANCE
    scripted = False

    def __init__(self, *, fail_after: int | None = None) -> None:
        self.calls = 0
        self.fail_after = fail_after

    def send(self, session: Session, owner_says: str):  # type: ignore[no-untyped-def]
        from professional_evaluation.live_chain import DriverReply

        self.calls += 1
        if self.fail_after is not None and self.calls > self.fail_after:
            raise TransportError("the execution did not finish within the wait limit", execution_id=f"exec-{self.calls}")
        return DriverReply("reply", f"exec-{self.calls}", "t", "r")


class PricedTrace(FounderTraceReader):
    def __init__(self, estimate: int, settled: int) -> None:
        self.estimate, self.settled, self.last = estimate, settled, {}

    def read(self, turn_ref: str, tenant_id: str, relationship_id: str):  # type: ignore[no-untyped-def]
        trace = {**_trace(), "turnRef": turn_ref}
        trace["wbeReservationAndMetering"] = {
            "id": f"res-{turn_ref}",
            "estimatePaise": self.estimate,
            "settledPaise": self.settled,
        }
        self.last[f"res-{turn_ref}"] = trace
        return {"trace": trace}


def _pilot_subject(tmp_path: Any, driver: Any, trace: Any, *, ceiling: float = 100):  # type: ignore[no-untyped-def]
    budget = EvaluationBudget(
        SpendLedger(tmp_path / "ledger.json", cap_paise=500_000),
        run_id="pilot-1",
        scope="pilot",
        scope_cap_paise=PILOT_CAP,
    )
    subject = LiveChainSubject(
        budget, model_id="m", max_turn_paise=ceiling, driver=driver, trace=trace, settlement=TraceBackedSettlement(trace)
    )
    return budget, subject


def test_every_settled_turn_is_charged_and_the_total_never_passes_the_pilot_cap(tmp_path: Any) -> None:
    from professional_evaluation.budget import ScopeCapExceeded

    budget, subject = _pilot_subject(tmp_path, PricedDriver(), PricedTrace(estimate=70, settled=60))
    charged = 0
    with pytest.raises(ScopeCapExceeded):
        for _ in range(2_000):
            outcome = subject.turn(Session(make_scenario()), "hello")
            budget.charge_cost(outcome.cost_paise, provider=outcome.provider, model=outcome.model)
            charged += 1
    assert budget.ledger is not None
    assert budget.ledger.scope_spent_paise("pilot") == charged * 60
    assert budget.ledger.scope_spent_paise("pilot") <= PILOT_CAP
    assert PILOT_CAP - budget.ledger.scope_spent_paise("pilot") < 100 + 60  # stopped at the last turn that could still fit


def test_a_timeout_after_the_message_was_accepted_records_the_ceiling_against_that_execution(tmp_path: Any) -> None:
    budget, subject = _pilot_subject(tmp_path, PricedDriver(fail_after=0), PricedTrace(70, 60), ceiling=100)
    with pytest.raises(TransportError):
        subject.turn(Session(make_scenario()), "hello")
    assert budget.ledger is not None
    entry = budget.ledger.entries[-1]
    assert entry["model"] == "unsettled-estimate" and entry["costPaise"] == 100 and entry["turnRef"] == "exec-1"
    assert entry["scope"] == "pilot" and budget.run_cost_paise == 100


def test_unsettled_spend_is_reconciled_against_the_later_traced_settlement_without_editing_the_ledger(tmp_path: Any) -> None:
    budget, subject = _pilot_subject(tmp_path, PricedDriver(fail_after=0), PricedTrace(70, 60), ceiling=100)
    with pytest.raises(TransportError):
        subject.turn(Session(make_scenario()), "hello")
    assert budget.ledger is not None
    before = json.dumps(budget.ledger.entries)
    report = reconcile_unsettled(budget.ledger, {"exec-1": 55.0})
    assert report["unsettledEntries"] == 1 and report["recordedPaise"] == 100.0 and report["unreconciled"] == 0
    assert report["rows"][0]["overstatementPaise"] == 45.0 and report["rows"][0]["state"] == "RECONCILED"
    assert json.dumps(budget.ledger.entries) == before
    assert reconcile_unsettled(budget.ledger, {})["unreconciled"] == 1


def test_spend_that_reaches_the_scope_cap_is_recorded_before_the_run_halts(tmp_path: Any) -> None:
    from professional_evaluation.budget import ScopeCapExceeded

    ledger = SpendLedger(tmp_path / "l.json", cap_paise=500_000)
    ledger.charge(59_950, run_id="r", provider="p", model="m", scope="pilot", scope_cap_paise=PILOT_CAP)
    with pytest.raises(ScopeCapExceeded, match="spend is recorded"):
        ledger.charge(100, run_id="r", provider="p", model="m", scope="pilot", scope_cap_paise=PILOT_CAP)
    assert ledger.scope_spent_paise("pilot") == 60_050 and ledger.total_paise == 60_050


def test_the_overall_inr_5000_guard_still_holds_inside_the_pilot_scope(tmp_path: Any) -> None:
    ledger = SpendLedger(tmp_path / "l.json", cap_paise=500_000)
    with pytest.raises(SpendCapExceeded):
        ledger.charge(500_001, run_id="r", provider="p", model="m", scope="pilot", scope_cap_paise=10**9)


# ---- R01: the reservation lifecycle reader over the specified read-only route ------------------------------------------------


class LifecyclePlatform:
    def __init__(self, events: list[str], *, status: int = 200, reservation: str = "res-1") -> None:
        self.events, self.status, self.reservation, self.calls = events, status, reservation, []

    def request(self, method: str, url: str, headers: Mapping[str, str], body: Mapping[str, Any] | None) -> tuple[int, Any]:
        self.calls.append((method, url))
        if self.status != 200:
            return self.status, None
        return 200, {
            "schemaVersion": "waooaw.reservation-lifecycle/v1",
            "reservationId": self.reservation,
            "events": [{"event": e, "at": "2026-12-24T14:00:00Z"} for e in self.events],
        }


def _lifecycle(platform: LifecyclePlatform) -> FounderLifecycleReader:
    return FounderLifecycleReader(BASE, TENANT, RELATIONSHIP, lambda: {"Authorization": "Bearer x"}, transport=platform)


def test_the_lifecycle_reader_calls_the_specified_founder_route_scoped_to_tenant_and_relationship() -> None:
    platform = LifecyclePlatform(["RESERVE", "SETTLE"])
    events = _lifecycle(platform).events("res-1")
    assert [e.event for e in events or []] == ["RESERVE", "SETTLE"]
    assert platform.calls == [
        ("GET", f"{BASE}/api/v1/founder/reservations/res-1/lifecycle?tenantId={TENANT}&relationshipId={RELATIONSHIP}")
    ]


def test_an_unknown_reservation_has_no_lifecycle_and_a_bad_status_or_event_is_refused() -> None:
    assert _lifecycle(LifecyclePlatform([], status=404)).events("res-1") is None
    with pytest.raises(TransportError, match="HTTP 403"):
        _lifecycle(LifecyclePlatform([], status=403)).events("res-1")
    with pytest.raises(TransportError, match="outside RESERVE"):
        _lifecycle(LifecyclePlatform(["RESERVE", "REFUND"])).events("res-1")
    with pytest.raises(TransportError, match="different reservation"):
        _lifecycle(LifecyclePlatform(["RESERVE"], reservation="res-2")).events("res-1")


def test_with_the_lifecycle_reader_wired_the_reservation_proof_becomes_proven_and_without_it_stays_unproven(
    tmp_path: Any,
) -> None:
    from professional_evaluation.subjects import PROVEN

    results = {}
    for name, lifecycle in (
        ("wired", _lifecycle(LifecyclePlatform(["RESERVE", "SETTLE"], reservation="res-1"))),
        ("absent", None),
    ):
        platform = FakePlatform()
        driver, reader, settlement = _ports(platform)
        budget = EvaluationBudget(SpendLedger(tmp_path / f"{name}.json", cap_paise=100_000))
        subject = LiveChainSubject(
            budget, model_id="m", max_turn_paise=100, driver=driver, trace=reader, settlement=settlement, lifecycle=lifecycle
        )
        results[name] = subject.turn(Session(make_scenario()), "hello").reservation_proof
    assert results == {"wired": PROVEN, "absent": UNPROVEN}
