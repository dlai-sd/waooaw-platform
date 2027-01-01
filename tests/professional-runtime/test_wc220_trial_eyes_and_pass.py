"""WC-220 8B: the agent's eyes (the owner's own Google page, a public place, a public channel), polite public reading, measured costs and the trial model pass."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.6 (WC220-R019, R058, R067)
# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5 (WC220-R018, R068)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from observation.facts import BLOCKED_BY_SITE, HOST_BUSY, ROBOTS, TIMEOUT, WORKER_DOWN, SourceDownError
from observation.fetch_client import FetchWorkerClient
from owner_notifications import BusinessPlatformCallError
from runtime_switches import RuntimeSwitches
from tool_handlers import ToolContext
from trial_measure import KIND_MODEL, MeasureLog, paise_from_rupees
from trial_model_pass import (
    PassGrant,
    ReservedEstimate,
    TrialPassGeneration,
    TrialPassSource,
    active_grant,
    skill_completion_key,
    use_grant,
)
from trial_observation import FactsCompetitorBook, FactsNotices, SourceRules, TrialObservation
from trial_observation_chain import StateReadBudget, build_observation_handler
from trial_observation_routes import BpObservationRoutes
from trial_planner import UNREAD_REASONS, TurnPlanner
from trial_planner_runtime import BoundTurn, TenantScope, ToolHandlerModel
from trial_read_safety import HostGuard, PacedFetchPort, ReadLimits
from trial_replay import InMemorySpendPort

ROOT = Path(__file__).resolve().parents[2]
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000a1"
OTHER = "b1f0c9a2-0000-4000-8000-0000000000b2"
TENANT = "7d0c1b6e-0000-4000-8000-000000000001"
NOW = datetime(2026, 12, 18, 4, 0, tzinfo=timezone.utc)
NOTICE = {
    "factKey": "public_observation_notice",
    "noticeVersion": "v1",
    "givenAt": "2026-12-18T09:00:00Z",
    "scope": ["OWNER_PUBLIC_PAGES", "NEARBY_BUSINESS_PUBLIC_PAGES"],
}


class Facts:
    def __init__(self) -> None:
        self.values: dict[tuple[str, str], Any] = {}

    def get(self, relationship_id: str, key: str) -> Any | None:
        return self.values.get((relationship_id, key))

    def put(self, relationship_id: str, key: str, value: Any) -> None:
        self.values[(relationship_id, key)] = json.loads(json.dumps(value))


def context(relationship_id: str = RELATIONSHIP) -> ToolContext:
    return ToolContext(
        "demo",
        TENANT,
        relationship_id,
        "agent-1",
        "CUSTOMER_PROFILING",
        "1.0.0",
        "INDUCTION_TURN",
        "exec-1",
        0,
        "ce:1",
        "ev:1",
        "exec-1",
        "TRIAL",
    )


class Clock:
    def __init__(self) -> None:
        self.now, self.slept = 1000.0, []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds


class Eyes:
    """The chain with a fake Business Platform observation route and a fake fetch worker, behind the real port."""

    def __init__(
        self,
        answers: dict[str, Any] | None = None,
        *,
        worker: Any | None = None,
        own: list[dict[str, Any]] | None = None,
        guard: HostGuard | None = None,
    ) -> None:
        self.facts = Facts()
        self.facts.put(RELATIONSHIP, "public_observation_notice", NOTICE)
        self.answers = answers or {}
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.routes = BpObservationRoutes(self._call)
        self.switches = RuntimeSwitches()
        self.switches._values["trial_observation_enabled"] = "true"
        self.own = own if own is not None else [{"placeId": "own-place"}, {"channel": "UCown"}]
        self.handler = build_observation_handler(
            facts=self.facts,
            environ={},
            environment="demo",
            switches=self.switches,
            book=FactsCompetitorBook(self.facts),
            rules=SourceRules.load(),
            own_targets=lambda relationship: self.own,
            client=worker,
            routes=self.routes,
            host_guard=guard,
        )
        assert self.handler is not None
        self.port = TrialObservation(
            self.handler,
            FactsNotices(self.facts),
            FactsCompetitorBook(self.facts),
            SourceRules.load(),
            context,
            enabled=True,
            clock=lambda: NOW,
        )

    def _call(self, relationship_id: str, payload: dict[str, Any]) -> Any:
        self.calls.append((relationship_id, payload))
        answer = self.answers[payload["source"]]
        if isinstance(answer, Exception):
            raise answer
        return answer

    def observe(self, reference: str, relationship: str = RELATIONSHIP) -> Any:
        return self.port.observe(reference, "customer_profiling", relationship_id=relationship, turn_id="t1")


CONNECTED = {"status": "OK", "facts": {"location_count": 1, "hours_present": True}, "notReadable": ["rating", "reply_rate"]}


# --- the owner's own Google page: live only, scoped, offered and never required -----------------------------------------------------------


def test_the_connected_google_page_is_read_live_only_and_only_a_retrieved_time_and_an_evidence_reference_are_kept() -> None:
    eyes = Eyes({"google.connected": CONNECTED})
    first = eyes.observe("google:connected")
    assert first.refused is None and {fact.key for fact in first.facts} == {"location_count", "hours_present"}
    assert {fact.source_rule for fact in first.facts} == {"LIVE_ONLY"} and all(
        fact.evidence_ref.startswith("google:connected:") for fact in first.facts
    )
    stored = json.dumps({key[1]: value for key, value in eyes.facts.values.items() if key[1].startswith("obscache:")})
    assert "hours_present" not in stored and "location_count" not in stored and "retrieved_at" in stored
    again = eyes.observe("google:connected")
    assert again.refused is None and len(eyes.calls) == 2


def test_the_google_read_names_only_its_own_relationship_and_a_bound_port_refuses_another() -> None:
    eyes = Eyes({"google.connected": CONNECTED})
    eyes.observe("google:connected")
    assert eyes.calls[0][0] == RELATIONSHIP and eyes.calls[0][1]["source"] == "google.connected"
    bound = eyes.routes.bound(RELATIONSHIP)
    with pytest.raises(SourceDownError):
        bound.facts(OTHER)


def test_no_google_connection_is_a_state_and_never_a_failure_and_the_public_path_carries_on() -> None:
    eyes = Eyes(
        {
            "google.connected": {"status": "CONNECTION_ABSENT"},
            "youtube.public": {"status": "OK", "facts": {"latest_video_count": 3}},
        }
    )
    absent = eyes.observe("google:connected")
    assert (
        absent.refused == "CONNECTION_ABSENT"
        and absent.reason == "CONNECTION_ABSENT"
        and absent.facts == ()
        and absent.reads == 0
    )
    assert "CONNECTION_ABSENT" not in UNREAD_REASONS
    assert eyes.observe("youtube:UCown").refused is None


def test_the_google_read_needs_the_notice_and_the_switch() -> None:
    eyes = Eyes({"google.connected": CONNECTED})
    eyes.facts.values.pop((RELATIONSHIP, "public_observation_notice"))
    assert eyes.observe("google:connected").refused == "NO_NOTICE" and eyes.calls == []
    off = Eyes({"google.connected": CONNECTED})
    off.switches._values["trial_observation_enabled"] = "false"
    assert off.observe("google:connected").refused == "BLOCKED" and off.calls == []


# --- a public place and a public channel are routed and ruled ---------------------------------------------------------------------------


def test_a_public_place_is_read_live_with_its_reviews_quoted_as_untrusted_and_never_kept() -> None:
    eyes = Eyes(
        {"google.place_public": {"status": "OK", "facts": {"rating": 4.6, "review_count": 62}, "reviews": ["painless and kind"]}}
    )
    result = eyes.observe("place:own-place")
    assert result.refused is None and {fact.key for fact in result.facts} >= {"rating", "review_count", "review_1"}
    assert {fact.source_rule for fact in result.facts} == {"LIVE_ONLY"} and result.facts[0].source == "google.place_public"
    assert "painless" not in json.dumps([value for key, value in eyes.facts.values.items() if key[1].startswith("obscache:")])
    assert eyes.calls[0][1]["target"] == {"placeId": "own-place", "targetClass": "OWN_PRESENCE"}


def test_a_place_the_owner_never_named_or_confirmed_is_not_read() -> None:
    eyes = Eyes({"google.place_public": {"status": "OK", "facts": {"rating": 1}}})
    assert eyes.observe("place:somebody-else").refused == "BLOCKED" and eyes.calls == []


def test_a_public_channel_is_routed_and_kept_only_as_derived_counts() -> None:
    eyes = Eyes(
        {
            "youtube.public": {
                "status": "OK",
                "facts": {"latest_video_count": 4, "latest_views_total": 900, "latest_video_at": "2026-12-10"},
            }
        }
    )
    result = eyes.observe("youtube:UCown")
    assert result.refused is None and {fact.source_rule for fact in result.facts} == {"DERIVE_ONLY"}
    assert {fact.key for fact in result.facts} == {"latest_video_count", "latest_views_total", "latest_video_at"}


def test_instagram_stays_connected_only_and_says_it_is_not_built() -> None:
    eyes = Eyes({})
    result = eyes.observe("instagram:connected")
    assert result.refused == "BLOCKED" and result.reason == "NOT_BUILT" and result.reads == 0 and eyes.calls == []


def test_an_unreachable_route_is_a_plain_could_not_read_and_no_fact() -> None:
    eyes = Eyes(
        {
            "google.place_public": BusinessPlatformCallError("business_platform_unreachable"),
            "youtube.public": {"status": "SOURCE_UNAVAILABLE"},
        }
    )
    for reference in ("place:own-place", "youtube:UCown"):
        result = eyes.observe(reference)
        assert result.refused == "BLOCKED" and result.reason == WORKER_DOWN and result.facts == ()


def test_the_rule_table_names_the_google_connected_source_as_live_only_with_attribution() -> None:
    rules = SourceRules.load()
    assert rules.rule_for("google.connected") == "live_only" and rules.attribution_for("google.connected") == "Google"
    assert rules.rule_for("youtube.public") == "derive_only"


# --- polite public reading -------------------------------------------------------------------------------------------------------------


def test_a_host_is_read_politely_one_slot_at_a_time_and_a_long_queue_is_refused() -> None:
    clock = Clock()
    guard = HostGuard(ReadLimits(min_delay_seconds=1.0, max_pace_wait_seconds=2.0, bucket_capacity=50), clock, clock.sleep)
    assert guard.admit("a.example") is None and clock.slept == []
    assert guard.admit("a.example") is None and clock.slept == [1.0]
    assert guard.admit("b.example") is None and clock.slept == [1.0]
    assert guard.admit("") == HOST_BUSY


def test_one_bucket_per_host_is_shared_by_every_relationship_and_refills_over_time() -> None:
    clock = Clock()
    guard = HostGuard(ReadLimits(min_delay_seconds=0.0, bucket_capacity=3, bucket_refill_per_minute=60.0), clock, clock.sleep)
    seen: list[str] = []

    class Inner:
        def audit(self, url: str) -> dict[str, Any]:
            seen.append(url)
            return {"facts": []}

    first, second = PacedFetchPort(Inner(), guard), PacedFetchPort(Inner(), guard)
    for port in (first, second, first):
        port.audit("https://shared.example/")
    with pytest.raises(SourceDownError) as busy:
        second.audit("https://shared.example/about")
    assert busy.value.reason == HOST_BUSY and len(seen) == 3
    first.audit("https://other.example/")
    clock.now += 2.0
    second.audit("https://shared.example/again")
    assert len(seen) == 5


def test_reads_are_limited_per_relationship_per_day_in_total_and_by_source() -> None:
    facts = Facts()
    budget = StateReadBudget(facts, 3, lambda: NOW, per_source={"google.place_public": 1})
    assert [budget.reserve(context(), "google.place_public") for _ in range(2)] == [True, False]
    assert [budget.reserve(context(), "site.audit") for _ in range(3)] == [True, True, False]
    assert budget.reserve(context(OTHER), "google.place_public") is True


def test_a_site_that_blocks_robots_or_times_out_is_a_plain_reason_and_no_fact_is_invented() -> None:
    class Worker:
        def __init__(self, answer: Any) -> None:
            self.answer = answer

        def audit(self, url: str, tenant: str, relationship: str) -> dict[str, Any]:
            if isinstance(self.answer, Exception):
                raise self.answer
            return self.answer

    cases = (
        (SourceDownError(ROBOTS), ROBOTS),
        (SourceDownError(TIMEOUT), TIMEOUT),
        (SourceDownError(WORKER_DOWN), WORKER_DOWN),
        (
            {"facts": [{"key": "http_status", "value": 403}, {"key": "has_title", "value": True}], "robots_blocked": False},
            BLOCKED_BY_SITE,
        ),
        ({"facts": [{"key": "http_status", "value": 429}], "robots_blocked": False}, BLOCKED_BY_SITE),
    )
    for answer, reason in cases:
        eyes = Eyes(
            worker=Worker(answer), own=[{"url": "https://own.example"}], guard=HostGuard(ReadLimits(min_delay_seconds=0.0))
        )
        result = eyes.observe("https://own.example")
        assert result.refused == "BLOCKED" and result.reason == reason and result.facts == ()


def test_the_fetch_client_turns_every_worker_trouble_into_one_closed_reason() -> None:
    class Transport:
        def __init__(self, outcome: Any) -> None:
            self.outcome = outcome

        def post(self, url: str, json: dict[str, Any], headers: dict[str, str], timeout: float) -> Any:
            if isinstance(self.outcome, Exception):
                raise self.outcome
            return self.outcome

    def reason(outcome: Any) -> str:
        client = FetchWorkerClient("https://worker.internal", Ed25519PrivateKey.generate(), "demo", Transport(outcome))
        with pytest.raises(SourceDownError) as error:
            client.audit("https://own.example", TENANT, RELATIONSHIP)
        return error.value.reason

    def answer(status: int, body: dict[str, Any] | None = None) -> httpx.Response:
        return httpx.Response(status, json=body or {})

    assert reason(httpx.ReadTimeout("slow")) == TIMEOUT and reason(httpx.ConnectError("down")) == WORKER_DOWN
    assert reason(answer(429)) == HOST_BUSY and reason(answer(503)) == WORKER_DOWN
    for worker_reason, expected in (
        ("robots_disallowed", ROBOTS),
        ("too_slow", TIMEOUT),
        ("host_rate_limited", HOST_BUSY),
        ("target_forbidden", BLOCKED_BY_SITE),
        ("hostile_page", "hostile_page"),
    ):
        assert reason(answer(200, {"status": "refused", "reason": worker_reason})) == expected
    assert FetchWorkerClient(None, Ed25519PrivateKey.generate(), "demo").audit  # not configured is WORKER_DOWN below
    with pytest.raises(SourceDownError) as unconfigured:
        FetchWorkerClient(None, Ed25519PrivateKey.generate(), "demo").audit("https://own.example", TENANT, RELATIONSHIP)
    assert unconfigured.value.reason == WORKER_DOWN


def test_the_planner_turns_an_unread_source_into_one_plain_line_and_a_missing_connection_into_nothing() -> None:
    class Declaration:
        def text(self, key: str, language: str) -> str:
            raise KeyError(key)

    planner = SimpleNamespace(_declaration=Declaration())
    wake = SimpleNamespace(language="en-IN")
    result = SimpleNamespace(owner_lines=[])
    for reason in ("ROBOTS", "BLOCKED_BY_SITE", "CONNECTION_ABSENT", None, "NOT_BUILT"):
        TurnPlanner._say_unread(planner, reason, wake, result)
    kinds = [(line["key"], line["text"]) for line in result.owner_lines]
    assert [key for key, _ in kinds] == ["read.could_not.line", "read.not_built.line"]
    assert kinds[0][1] == "I could not read that one, so I have not guessed anything about it."


def test_the_unread_lines_come_from_the_declaration_in_the_owners_language_with_the_built_in_english_as_the_fallback() -> None:
    from planner_declaration import PlannerDeclaration

    contracts = Path(__file__).resolve().parents[2] / "src/digital-marketing-agent/contracts"
    declaration = PlannerDeclaration.from_document(
        json.loads((contracts / "planner-declaration.v1.json").read_text(encoding="utf-8"))
    )
    planner = SimpleNamespace(_declaration=declaration)
    for language in ("en-IN", "hi-IN", "mr-IN"):
        result = SimpleNamespace(owner_lines=[])
        TurnPlanner._say_unread(planner, "ROBOTS", SimpleNamespace(language=language), result)
        TurnPlanner._say_unread(planner, "NOT_BUILT", SimpleNamespace(language=language), result)
        assert [line["key"] for line in result.owner_lines] == ["read.could_not.line", "read.not_built.line"]
        assert result.owner_lines[0]["text"] == declaration.text("read.could_not.line", language)
    assert re.search(r"[\u0900-\u097F]", declaration.text("read.could_not.line", "hi-IN")) and re.search(
        r"[\u0900-\u097F]", declaration.text("read.not_built.line", "mr-IN")
    )
    assert declaration.text("read.not_built.line", "en-IN").startswith("I can only look at our Instagram")


# --- measured cost ---------------------------------------------------------------------------------------------------------------------


def test_measured_calls_are_one_bounded_record_each_and_the_billing_side_reads_their_totals() -> None:
    log = MeasureLog(maximum=3)
    for index in range(5):
        log.record(
            KIND_MODEL if index % 2 else "observe",
            RELATIONSHIP,
            "x" * 200,
            paise=10,
            input_tokens=100,
            output_tokens=20,
            latency_ms=50,
            reads=index % 2,
        )
    assert len(log.recent()) == 3 and len(log.recent()[0].source) == 64
    totals = log.totals(RELATIONSHIP)
    assert (
        totals["calls"] == 3
        and totals["paise"] == 30
        and totals["inputTokens"] == 300
        and set(totals["byKind"]) <= {"model", "observe"}
    )
    assert log.totals(OTHER)["calls"] == 0
    assert paise_from_rupees(0.121) == 13 and paise_from_rupees(0.12) == 12 and paise_from_rupees(0) == 0


def scope_with_turn() -> TenantScope:
    scope = TenantScope()
    scope.bind(
        SimpleNamespace(
            tenant_id=TENANT,
            relationship_id=RELATIONSHIP,
            agent_instance_id="agent-1",
            skill_id="CUSTOMER_PROFILING",
            skill_version="1.0.0",
            stopped=False,
            relationship_lifecycle="TRIAL_ACTIVE",
            engagement_mode="TRIAL",
            constitutional_decision_ref="d",
            constitutional_evidence_ref="e",
            actor_id="actor-1",
            actor_role="OWNER",
            mandate_id="11111111-1111-4111-8111-111111111111",
            mandate_digest="sha256:" + "a" * 64,
        ),
        "exec-1",
    )
    return scope


class Handler:
    def __init__(self, outcome: SimpleNamespace) -> None:
        self.outcome, self.grants, self.requests = outcome, [], []

    def handle(self, context_: Any, request: dict[str, Any]) -> SimpleNamespace:
        self.grants.append(active_grant())
        self.requests.append(request)
        return self.outcome


MODEL_CONTEXT = {"relationshipId": RELATIONSHIP, "runId": "r1", "stepIndex": 0}


def test_the_model_call_settles_on_the_measured_paise_and_logs_tokens_without_text() -> None:
    spend = InMemorySpendPort()
    outcome = SimpleNamespace(
        status="OK",
        data={"text": json.dumps({"action": "WAIT"}), "tokens": {"input": 120, "output": 30}},
        error_code=None,
        cost_rupees=0.12,
    )
    model = ToolHandlerModel(
        Handler(outcome), spend, scope_with_turn(), "demo", layer="skill_trial_planner@1", tier="mid", reserve_paise=540
    )
    from trial_measure import MEASURES

    before = len(MEASURES.recent(RELATIONSHIP))
    assert model.propose(MODEL_CONTEXT) == {"action": "WAIT"}
    assert list(spend.settled.values()) == [12]
    last = MEASURES.recent(RELATIONSHIP)[-1]
    assert (
        len(MEASURES.recent(RELATIONSHIP)) == before + 1
        and last.paise == 12
        and last.input_tokens == 120
        and last.output_tokens == 30
        and last.measured
    )
    assert "action" not in json.dumps(last.__dict__)


def test_a_call_that_reports_no_cost_keeps_the_hold_and_a_refusal_that_dispatched_nothing_returns_it_all() -> None:
    unmeasured = InMemorySpendPort()
    ok = SimpleNamespace(status="OK", data={"text": json.dumps({"action": "WAIT"})}, error_code=None, cost_rupees=0.0)
    ToolHandlerModel(Handler(ok), unmeasured, scope_with_turn(), "demo", layer="l@1", tier="mid", reserve_paise=540).propose(
        MODEL_CONTEXT
    )
    assert (
        list(unmeasured.settled.values()) == []
    )  # R007: a call that reports no cost keeps its hold; it is exposure with a reconciliation obligation, not consumption
    assert len(unmeasured.reservations) == 1
    refused = InMemorySpendPort()
    no = SimpleNamespace(status="REFUSED", data={}, error_code="allowance_reached", cost_rupees=0.0)
    assert (
        ToolHandlerModel(Handler(no), refused, scope_with_turn(), "demo", layer="l@1", tier="mid", reserve_paise=540).propose(
            MODEL_CONTEXT
        )
        is None
    )
    assert list(refused.settled.values()) == [0]


# --- the pass on the Professional Runtime side ----------------------------------------------------------------------------------------


def source(answer: Any, *, switch: str = "true") -> tuple[TrialPassSource, list[dict[str, Any]]]:
    sent: list[dict[str, Any]] = []

    def call(relationship_id: str, body: dict[str, Any]) -> Any:
        sent.append(body)
        if isinstance(answer, Exception):
            raise answer
        return answer

    switches = RuntimeSwitches()
    switches._values["trial_model_pass_enabled"] = switch
    scope = scope_with_turn()
    return TrialPassSource(call, scope.turn, switches, {}, layer="skill_trial_planner@1"), sent


ISSUED = {"status": "MINTED", "ceilingPaise": 540, "mandate": {"mandateId": "p1", "trialPass": {"ceilingPaise": 540}}}


def test_a_pass_is_asked_for_only_with_the_switch_a_reservation_and_a_bound_turn_and_names_the_reserved_paise() -> None:
    passes, sent = source(ISSUED)
    grant = passes.grant_for(RELATIONSHIP, "model:r1:0:0", 0, 0, "res_1", 540)
    assert grant is not None and grant.ceiling_paise == 540 and grant.step_number == 1 and grant.tool_request_id == "tr_planner0"
    body = sent[0]
    assert (
        body["reservedPaise"] == 540
        and body["reservationId"] == "res_1"
        and body["layer"] == "skill_trial_planner@1"
        and body["turnId"] == "model:r1:0:0"
    )
    assert (
        body["parentMandateDigest"].startswith("sha256:")
        and body["tenantId"] == TENANT
        and re.fullmatch(r"tr_[a-z0-9]{1,32}", body["toolRequestId"])
    )
    off, off_sent = source(ISSUED, switch="false")
    assert off.grant_for(RELATIONSHIP, "model:r1:0:0", 0, 0, "res_1", 540) is None and off_sent == []
    assert (
        passes.grant_for(RELATIONSHIP, "model:r1:0:0", 0, 0, "", 540) is None
        and passes.grant_for(RELATIONSHIP, "model:r1:0:0", 0, 0, "res_1", 0) is None
    )


@pytest.mark.parametrize(
    "answer",
    [
        BusinessPlatformCallError("TRIAL_PASS_RESERVATION_UNPROVEN"),
        {"status": "REFUSED", "code": "TRIAL_PASS_OFF"},
        {"status": "MINTED", "ceilingPaise": 541, "mandate": {}},
        {"status": "MINTED", "ceilingPaise": 0, "mandate": {}},
        {"status": "MINTED", "ceilingPaise": 540},
    ],
)
def test_a_missing_or_wrong_pass_means_no_model_call_the_whole_hold_goes_back_and_the_code_scorer_chooses(answer: Any) -> None:
    passes, _ = source(answer)
    assert passes.grant_for(RELATIONSHIP, "model:r1:0:0", 0, 0, "res_1", 540) is None
    spend, handler = (
        InMemorySpendPort(),
        Handler(SimpleNamespace(status="OK", data={"text": "{}"}, error_code=None, cost_rupees=0.0)),
    )
    model = ToolHandlerModel(
        handler, spend, scope_with_turn(), "demo", layer="skill_trial_planner@1", tier="mid", reserve_paise=540, passes=passes
    )
    assert model.propose(MODEL_CONTEXT) is None and handler.requests == [] and list(spend.settled.values()) == [0]


def test_with_the_pass_switch_off_the_model_is_not_reserved_or_called() -> None:
    passes, _ = source(ISSUED, switch="false")
    spend, handler = (
        InMemorySpendPort(),
        Handler(SimpleNamespace(status="OK", data={"text": "{}"}, error_code=None, cost_rupees=0.0)),
    )
    assert (
        ToolHandlerModel(
            handler, spend, scope_with_turn(), "demo", layer="l@1", tier="mid", reserve_paise=540, passes=passes
        ).propose(MODEL_CONTEXT)
        is None
    )
    assert spend.reserve_calls == 0 and handler.requests == []


def test_the_model_runs_under_the_grant_and_the_grant_is_gone_afterwards() -> None:
    passes, _ = source(ISSUED)
    handler = Handler(
        SimpleNamespace(
            status="OK", data={"text": json.dumps({"action": "WAIT"}), "tokens": {}}, error_code=None, cost_rupees=0.05
        )
    )
    spend = InMemorySpendPort()
    model = ToolHandlerModel(
        handler, spend, scope_with_turn(), "demo", layer="skill_trial_planner@1", tier="mid", reserve_paise=540, passes=passes
    )
    assert model.propose(MODEL_CONTEXT) == {"action": "WAIT"}
    assert isinstance(handler.grants[0], PassGrant) and handler.grants[0].mandate["mandateId"] == "p1" and active_grant() is None
    assert handler.requests[0]["id"] == "tr_planner0" and list(spend.settled.values()) == [5]


def test_the_generation_port_sends_the_input_under_the_pass_and_never_a_layer_or_tier_of_its_own() -> None:
    class Gateway:
        def __init__(self) -> None:
            self.sent: list[tuple[Any, Any, dict[str, Any]]] = []

        async def generate(self, trusted: Any, key: Any, payload: dict[str, Any]) -> httpx.Response:
            self.sent.append((trusted, key, payload))
            return httpx.Response(200, json={"state": "COMPLETED", "text": "{}", "inputTokens": 5, "outputTokens": 2})

    class Bridge:
        def call(self, coroutine: Any) -> Any:
            import asyncio

            return asyncio.run(coroutine)

    gateway = Gateway()
    scope = scope_with_turn()
    generation = TrialPassGeneration(gateway, Bridge(), scope.turn)
    grant = PassGrant(
        RELATIONSHIP,
        "model:r1:0:0",
        "res_1",
        540,
        1,
        "tr_planner0",
        "22222222-2222-4222-8222-222222222222",
        {"mandateId": "p1"},
        540,
    )
    body = {"promptLayers": {"L4": "x"}, "tier": "MID", "input": {"text": "facts only", "language": "en"}}
    with pytest.raises(RuntimeError):
        generation.generate(context(), body)
    with use_grant(grant):
        answer = generation.generate(context(), body)
        with pytest.raises(RuntimeError):
            generation.generate(context(OTHER), body)
    trusted, key, payload = gateway.sent[0]
    assert answer["state"] == "COMPLETED" and "promptLayers" not in payload and "tier" not in payload
    assert payload["operationalMandate"] == {"mandateId": "p1"} and payload["skillCompletion"]["toolRequestId"] == "tr_planner0"
    # AI Runtime hashes its own dump of the request, so the optional members must be present as nulls or the signed digest never matches.
    assert {name: payload[name] for name in ("conversationId", "batch", "conversationService")} == {
        "conversationId": None,
        "batch": None,
        "conversationService": None,
    }
    assert str(key) == str(skill_completion_key(grant.invocation_id, 1, "tr_planner0")) != payload["contributionRef"]
    assert (
        trusted.actor_subject == "actor-1"
        and trusted.effective_role == "OWNER"
        and trusted.subject_reference == payload["contributionRef"]
        and trusted.command_id == payload["executionId"]
    )
    assert re.fullmatch(r"[0-9a-f]{64}", payload["requestDigest"])


def test_the_estimate_proceeds_only_while_a_grant_is_in_force() -> None:
    estimate = ReservedEstimate()
    assert estimate.estimate(context(), [], None)["decision"] == "DENY"
    grant = PassGrant(RELATIONSHIP, "t", "res_1", 540, 1, "tr_planner0", "i", {}, 540)
    with use_grant(grant):
        assert estimate.estimate(context(), [], None) == {"decision": "PROCEED"}
        assert estimate.estimate(context(OTHER), [], None)["decision"] == "DENY"


def test_the_bound_turn_keeps_the_parent_mandate_the_pass_is_issued_from() -> None:
    turn = scope_with_turn().turn(RELATIONSHIP)
    assert isinstance(turn, BoundTurn) and turn.mandate_id.startswith("11111111") and turn.actor_id == "actor-1"


# --- domain-neutral shared modules ---------------------------------------------------------------------------------------------------


def test_the_new_shared_modules_name_no_domain_or_business() -> None:
    banned = re.compile(r"(?i)\b(dental|dentist|clinic|patient|teeth|tooth|orthodont)\w*")
    for name in ("trial_read_safety.py", "trial_measure.py", "trial_model_pass.py", "trial_observation_routes.py"):
        text = (ROOT / "src/professional-runtime" / name).read_text(encoding="utf-8")
        assert banned.search(text) is None, name
        assert text.startswith("# Implements:") and "# Constitutional basis: C-001, C-059, C-101" in text
    for name in ("observation-source-rules.v1.json", "trial-observation-sources.v1.json"):
        assert banned.search((ROOT / "src/professional-runtime/observation" / name).read_text(encoding="utf-8")) is None
