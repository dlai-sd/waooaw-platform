# Implements: work-contracts/WC-212-skill-engine.md WC212-R068 to WC212-R083, WC212-R086 to WC212-R089
# constitutional_basis: C-049, C-062, C-063, C-078
"""The conversation layer over fakes: router, planner, composer, linter, language, continuity and the profiling replay."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

import pytest
from conversation_layer import owner_message as pr_owner_message
from conversation_layer.composer import ApprovalItem, CustomerDraftNotComposedError, VoiceComposer
from conversation_layer.language import LanguageService
from conversation_layer.layer import ConversationLayer, ContinuityStore
from conversation_layer.planner import JourneyPlanner, prerequisites_from_manifest
from conversation_layer.router import (
    CLARIFY,
    MODEL,
    REFUSED,
    RULE,
    ConversationRouter,
    ConversationServiceUnavailableError,
    PlanSkill,
    RoutingInput,
)
from conversation_layer.service import GovernedConversationService, conversation_service_key
from conversation_layer.voice_conduct import VoiceConductLinter, VoiceInput
from extract_dma_mesh_fixtures import load_walkthrough

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = json.loads((ROOT / "src/digital-marketing-agent/contracts/skill-blocks.v1.json").read_text(encoding="utf-8"))
CONVERSATION = UUID("00000000-0000-0000-0000-0000000000c1")
TURN = UUID("00000000-0000-0000-0000-0000000000d1")
REL = "rel-1"


class Timeline:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, dict]] = []

    def record(self, relationship_id: str, event_type: str, data: dict) -> None:
        self.events.append((relationship_id, event_type, dict(data)))


class FakeService:
    def __init__(self, answers: list[dict] | None = None, fail: str | None = None) -> None:
        self.answers, self.fail, self.calls = answers or [], fail, []

    def generate(self, *, purpose: str, conversation_id: UUID, turn_id: UUID, relationship_id: str, payload: dict) -> dict:
        self.calls.append((purpose, conversation_id, turn_id, payload))
        if self.fail:
            raise ConversationServiceUnavailableError(self.fail)
        return self.answers.pop(0)


def plan(*skill_ids: str) -> list[PlanSkill]:
    return [PlanSkill(skill_id, ("run",), "run") for skill_id in skill_ids]


def planner(ready: set[str]) -> JourneyPlanner:
    return JourneyPlanner(prerequisites_from_manifest(MANIFEST), lambda skill_id: skill_id in ready)


def router(service=None, ready=frozenset(), held=None, *, layer=True, model=True, timeline=None, unknown=False):
    switch = type("S", (), {})()
    state = set(held or [])

    def held_fn(skill_id: str, relationship_id: str) -> bool:
        if unknown:
            raise RuntimeError("unreadable")
        return skill_id in state

    switch.held = held_fn
    return ConversationRouter(
        service, planner(set(ready)), switch, timeline or Timeline(), layer_enabled=layer, model_enabled=model
    )


def turn(skills, text="help me", **kwargs) -> RoutingInput:
    return RoutingInput(CONVERSATION, TURN, REL, text, skills, **kwargs)


# R068
def test_rules_decide_before_any_model_call() -> None:
    service = FakeService()
    r = router(service, ready={"CUSTOMER_PROFILING"})
    skills = plan("CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY")
    assert r.route(turn(skills, pending_question_skill="CUSTOMER_PROFILING")).mode == RULE
    assert r.route(turn(skills, open_approval_skill="MARKET_RESEARCH_AND_MATURITY")).reason_code == "open_approval_item"
    explicit = r.route(turn(skills, explicit_command={"skillId": "CUSTOMER_PROFILING", "operation": "run"}))
    assert (explicit.mode, explicit.reason_code) == (RULE, "explicit_command")
    assert service.calls == []


# R069
def test_model_classifies_when_rules_do_not_decide_and_low_confidence_asks_one_question() -> None:
    service = FakeService(
        [
            {
                "skillId": "CUSTOMER_PROFILING",
                "operation": "run",
                "mode": "RUN",
                "reasonCode": "owner_wants_profile",
                "confidence": "HIGH",
            },
            {"skillId": "CUSTOMER_PROFILING", "operation": "run", "mode": "RUN", "reasonCode": "unsure", "confidence": "LOW"},
        ]
    )
    r = router(service)
    skills = plan("CUSTOMER_PROFILING")
    first = r.route(turn(skills))
    assert (first.mode, first.skill_id, first.reason_code, first.confidence) == (
        MODEL,
        "CUSTOMER_PROFILING",
        "owner_wants_profile",
        "HIGH",
    )
    assert service.calls[0][0] == "ROUTE"
    second = r.route(turn(skills))
    assert second.mode == CLARIFY and second.owner_message["ask"]["code"] == "which_part_to_work_on"
    # The owner is never asked to name a skill.
    assert "skill" not in json.dumps(second.owner_message["ask"])


def test_an_invalid_or_unavailable_model_answer_asks_instead_of_guessing() -> None:
    skills = plan("CUSTOMER_PROFILING")
    assert router(FakeService([{"skillId": 7, "confidence": "HIGH"}])).route(turn(skills)).reason_code == "decision_invalid"
    assert (
        router(FakeService([{"skillId": "CUSTOMER_PROFILING", "reasonCode": "x", "confidence": "HIGH", "text": "hi"}]))
        .route(turn(skills))
        .reason_code
        == "decision_invalid"
    )
    assert router(FakeService(fail="outcome_unknown")).route(turn(skills)).reason_code == "model_unavailable"


# R070
def test_router_never_selects_a_skill_outside_the_plan_not_ready_or_held() -> None:
    skills = plan("MARKET_RESEARCH_AND_MATURITY", "CUSTOMER_PROFILING")

    def answer(skill: str) -> dict:
        return {"skillId": skill, "operation": "run", "reasonCode": "r", "confidence": "HIGH"}

    outside = router(FakeService([answer("CAMPAIGN_THEME_ENGINE")])).route(turn(skills))
    assert (outside.mode, outside.reason_code) == (REFUSED, "not_in_plan")
    not_ready = router(FakeService([answer("MARKET_RESEARCH_AND_MATURITY")])).route(turn(skills))
    assert not_ready.reason_code == "prerequisite_not_ready"
    assert not_ready.owner_message["nextStep"]["params"]["skillId"] == "CUSTOMER_PROFILING"
    held = router(FakeService([answer("CUSTOMER_PROFILING")]), held={"CUSTOMER_PROFILING"}).route(turn(skills))
    assert held.reason_code == "skill_held"
    unreadable = router(FakeService([answer("CUSTOMER_PROFILING")]), unknown=True).route(turn(skills))
    assert unreadable.reason_code == "kill_switch_unknown"
    # A refusal never carries a rupee amount.
    assert "₹" not in json.dumps([outside.owner_message, not_ready.owner_message])


# R085, R020 of pack O: kind off means no model call
def test_with_the_kind_off_routing_makes_no_model_call() -> None:
    service = FakeService([{"skillId": "CUSTOMER_PROFILING"}])
    decision = router(service, model=False).route(turn(plan("CUSTOMER_PROFILING")))
    assert decision.reason_code == "model_not_enabled" and service.calls == []


# R088
def test_a_routing_decision_is_a_timeline_event_without_model_text_and_none_when_the_layer_is_off() -> None:
    timeline = Timeline()
    router(FakeService(), ready={"CUSTOMER_PROFILING"}, timeline=timeline).route(
        turn(plan("CUSTOMER_PROFILING"), pending_question_skill="CUSTOMER_PROFILING", text="private words")
    )
    _, event, data = timeline.events[0]
    assert event == "conversation.routing_decision"
    assert set(data) == {"skillId", "operation", "mode", "reasonCode"} and "private words" not in json.dumps(data)
    off = Timeline()
    router(FakeService(), layer=False, timeline=off).route(
        turn(plan("CUSTOMER_PROFILING"), pending_question_skill="CUSTOMER_PROFILING")
    )
    assert off.events == []


# R076, R086, R087
def test_planner_reads_only_the_manifest_and_a_prerequisite_is_met_only_by_the_reported_fact() -> None:
    divergent = json.loads(json.dumps(MANIFEST))
    for skill in divergent["skills"]:
        if skill["skillId"] == "MARKET_RESEARCH_AND_MATURITY":
            skill["prerequisites"] = {"needs": [], "anyOf": []}
    from_manifest = prerequisites_from_manifest(MANIFEST)
    assert from_manifest["MARKET_RESEARCH_AND_MATURITY"].needs == ("CUSTOMER_PROFILING",)
    # A prerequisite that exists only in a different source is ignored: the planner is built from the manifest argument alone.
    assert prerequisites_from_manifest(divergent)["MARKET_RESEARCH_AND_MATURITY"].needs == ()

    order = ["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"]
    none_ready = planner(set())
    assert not none_ready.can_start("MARKET_RESEARCH_AND_MATURITY")
    step = none_ready.next_step(order)
    assert (step.skill_id, step.reason_code) == ("CUSTOMER_PROFILING", "next_skill_ready")
    assert none_ready.next_step(order, ["MARKET_RESEARCH_AND_MATURITY"]).skill_id == "CUSTOMER_PROFILING"
    with_fact = planner({"CUSTOMER_PROFILING"})
    assert with_fact.can_start("MARKET_RESEARCH_AND_MATURITY")
    assert with_fact.next_step(order).skill_id == "MARKET_RESEARCH_AND_MATURITY"
    assert with_fact.next_step(order, plan_depth=1).reason_code == "plan_complete"
    assert with_fact.next_step(order) == with_fact.next_step(order)


def test_planner_handles_any_of_groups_and_prerequisites_outside_the_plan() -> None:
    p = planner({"CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE"})
    assert p.missing("CONTENT_STRATEGY_AND_CALENDAR") == ("ACCOUNT_SETUP_AND_HEALTH",)
    assert planner({"CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY", "CAMPAIGN_THEME_ENGINE", "PRESENCE_BUILDER"}).can_start(
        "CONTENT_STRATEGY_AND_CALENDAR"
    )
    assert planner(set()).next_step(["CONTENT_STRATEGY_AND_CALENDAR"]).reason_code == "prerequisite_not_in_plan"
    assert planner(set()).missing("NOT_A_SKILL") == ("NOT_A_SKILL",)


# R071 plus the equality of the two copies of the closed schema
def test_the_owner_message_copy_equals_the_dma_copy() -> None:
    from digital_marketing import owner_message as dma

    for name in (
        "MAX_OBSERVED",
        "MAX_UNKNOWN",
        "MAX_OPTIONS",
        "MAX_EVIDENCE_REFS",
        "MAX_PARAMS",
        "MAX_PARAM_TEXT",
        "OWNER_MESSAGE_KEYS",
        "ITEM_KEYS",
    ):
        assert getattr(pr_owner_message, name) == getattr(dma, name), name
    assert pr_owner_message.CODE.pattern == dma.CODE.pattern


EMPTY = {"observed": [], "unknown": [], "ask": None, "nextStep": None, "options": [], "evidenceRefs": []}


def message(**parts) -> dict:
    return {**EMPTY, **parts}


def composer(service=None, enabled=("en-IN",), model=False, **kwargs) -> VoiceComposer:
    return VoiceComposer(service, LanguageService(enabled), model_enabled=model, **kwargs)


def compose(c: VoiceComposer, msg: dict, **kwargs):
    return c.compose(msg, conversation_id=CONVERSATION, turn_id=TURN, relationship_id=REL, **kwargs)


# R072, R073
def test_the_template_composer_is_deterministic_reflects_first_and_states_unknowns() -> None:
    msg = message(
        observed=[{"code": "posting_rhythm", "params": {"posts": 3}}],
        unknown=[{"code": "service_area"}],
        ask={"code": "which_part_to_work_on"},
    )
    first = compose(composer(), msg)
    assert first == compose(composer(), msg)
    assert first.source == "template" and first.lint_rules == ()
    assert first.text.index("3") < first.text.index("?") and "service area" in first.text
    assert first.text.count("?") == 1


def test_model_composition_is_used_when_it_passes_the_linter_and_the_template_is_the_fallback() -> None:
    msg = message(observed=[{"code": "posting_rhythm", "params": {"posts": 3}}], ask={"code": "which_part_to_work_on"})
    good = FakeService([{"text": "I can see 3 posts in 90 days. Which part would you like to work on first?"}])
    assert compose(composer(good, model=True), msg).source == "model"
    assert good.calls[0][0] == "COMPOSE"
    bad = FakeService([{"text": "Two questions? Really? Yes?"}])
    assert compose(composer(bad, model=True), msg).source == "template"
    down = FakeService(fail="outcome_unknown")
    assert compose(composer(down, model=True), msg).source == "template"


def test_with_the_kind_off_composing_calls_no_model() -> None:
    service = FakeService([{"text": "x"}])
    compose(composer(service, model=False), message(ask={"code": "which_part_to_work_on"}))
    assert service.calls == []


# R073, R074, R075, R078
@pytest.mark.parametrize(
    ("voice", "rule"),
    [
        (VoiceInput("Which area? And which price?"), "MORE_THAN_ONE_QUESTION"),
        (VoiceInput("Which area do you serve?", observed_anchors=["412 followers"]), "NO_REFLECTION_BEFORE_QUESTION"),
        (
            VoiceInput("I see 412 followers. Do you work in Kothrud?", observed_anchors=["412"], known_topics=["Kothrud"]),
            "ASKS_FOR_A_KNOWN_FACT",
        ),
        (VoiceInput("I see 412 followers.", observed_anchors=["412"]), "NO_NEXT_STEP"),
        (
            VoiceInput("I see 412 followers. Which area do you serve?", observed_anchors=["412"], unknown_anchors=["price"]),
            "UNKNOWN_NOT_STATED",
        ),
        (VoiceInput("It costs ₹500. Which area do you serve?"), "RUPEE_OR_MARKUP"),
        (VoiceInput("a" * 1201 + "?"), "LENGTH_OR_CONTROL"),
        (VoiceInput("x" * 401 + ". Which area?"), "SENTENCE_TOO_LONG"),
        (VoiceInput("Which area?", channel="telegram"), "UNKNOWN_CHANNEL"),
    ],
)
def test_the_linter_flags_each_house_voice_rule(voice: VoiceInput, rule: str) -> None:
    assert rule in VoiceConductLinter().lint(voice).rules


def test_the_linter_accepts_a_clean_message_and_an_explicit_close() -> None:
    linter = VoiceConductLinter()
    assert linter.lint(VoiceInput("I see 412 followers. Which area do you serve?", observed_anchors=["412"])).ok
    assert linter.lint(VoiceInput("Thank you. That is all for now.", closes=True)).ok
    assert linter.lint(VoiceInput("I see 412 followers.", observed_anchors=["412"], has_next_step=True)).ok


def test_a_long_template_message_is_shed_to_the_channel_cap() -> None:
    many = [{"code": "observed_fact", "params": {"text": "w" * 190}} for _ in range(8)]
    composed = compose(composer(), message(observed=many, ask={"code": "which_part_to_work_on"}), channel="whatsapp")
    assert len(composed.text) <= 1200 and composed.text.endswith("?")


# R079
def test_the_composer_and_voice_conduct_share_one_linter_class() -> None:
    import conversation_layer.composer as composer_module
    import conversation_layer.voice_conduct as voice_module

    assert composer_module.VoiceConductLinter is voice_module.VoiceConductLinter
    assert composer().__dict__["_linter"].__class__ is voice_module.VoiceConductLinter


# R077
def test_language_preference_is_an_owner_said_fact_and_a_language_not_enabled_falls_back_with_one_line() -> None:
    fact = LanguageService.preference_fact("hi-IN")
    assert fact["source"] == "OWNER_SAID" and LanguageService.preference_from([fact]) == "hi-IN"
    assert LanguageService.preference_from([{**fact, "source": "INFERRED"}]) is None
    with pytest.raises(ValueError):
        LanguageService.preference_fact("fr-FR")
    service = LanguageService(["hi-IN"])
    assert service.choose("hi-IN").honest_line is None and service.choose("mr-IN").language == "en-IN"
    assert "Marathi" in service.choose("mr-IN").honest_line
    composed = compose(composer(enabled=()), message(ask={"code": "which_part_to_work_on"}), language="mr-IN")
    assert composed.text.startswith("I will write in English for now") and composed.language == "en-IN"


# R089
def test_a_customer_draft_is_never_composed_and_reaches_the_owner_exactly_as_written() -> None:
    c = composer()
    draft = {"kind": "MESSAGE_REPLY", "draftText": "Hello, thank you for asking. Which date suits you?"}
    with pytest.raises(CustomerDraftNotComposedError):
        c.compose_proposal(draft)
    with pytest.raises(CustomerDraftNotComposedError):
        c.compose_proposal({"kind": "MESSAGE_OUTBOUND"})
    item = c.customer_draft(draft)
    assert item == ApprovalItem("MESSAGE_REPLY", draft["draftText"], ())
    assert c.customer_draft({"kind": "MESSAGE_OUTBOUND", "draftText": "What? Why?"}).lint_rules == ("MORE_THAN_ONE_QUESTION",)
    with pytest.raises(ValueError):
        c.customer_draft({"kind": "FINDING", "draftText": "x"})
    with pytest.raises(ValueError):
        c.compose_proposal({"kind": "FINDING"})


# R080
def test_a_skill_hand_over_reads_context_records_one_event_and_the_owner_is_not_asked_again() -> None:
    class Context:
        def read(self, relationship_id: str, kinds):
            assert list(kinds) == ["facts", "profile", "goals"]
            return {"facts": [{"key": "service_area", "value": "Kothrud", "source": "OWNER_SAID"}]}

    timeline = Timeline()
    continuity = ContinuityStore(Context(), timeline, layer_enabled=True)
    handed = continuity.hand_over(REL, "CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY")
    assert handed.known_topics == ("service area",)
    assert timeline.events == [
        (REL, "conversation.skill_handover", {"fromSkillId": "CUSTOMER_PROFILING", "toSkillId": "MARKET_RESEARCH_AND_MATURITY"})
    ]
    continuity.hand_over(REL, "MARKET_RESEARCH_AND_MATURITY", "MARKET_RESEARCH_AND_MATURITY")
    assert len(timeline.events) == 1

    class Skill:
        def run(self, skill_id, operation, context, turn_text):
            return message(ask={"code": "service_area_question"})

    layer = ConversationLayer(
        router(FakeService(), ready={"CUSTOMER_PROFILING"}),
        composer(phrases={"service_area_question": "What is your service area?"}),
        planner({"CUSTOMER_PROFILING"}),
        continuity,
        Skill(),
        timeline,
        layer_enabled=True,
    )
    reply = layer.handle_turn(
        turn(plan("MARKET_RESEARCH_AND_MATURITY", "CUSTOMER_PROFILING"), pending_question_skill="MARKET_RESEARCH_AND_MATURITY"),
        current_skill="CUSTOMER_PROFILING",
    )
    assert "ASKS_FOR_A_KNOWN_FACT" in reply.lint_rules


# R081
def test_the_induction_turn_runs_through_the_layer_with_the_same_words() -> None:
    from trial_induction import render_reply

    induction = {
        "kind": "INDUCTION_TURN",
        "sideEffects": [],
        "summaryState": "PARTIAL",
        "opening": "Thank you.",
        "nextQuestion": {"text": "Where do your clients live?"},
    }
    timeline = Timeline()
    layer = ConversationLayer(
        router(FakeService()),
        composer(),
        planner(set()),
        ContinuityStore(type("C", (), {"read": lambda *_: {}})(), timeline, layer_enabled=True),
        type("S", (), {})(),
        timeline,
        layer_enabled=True,
    )
    assert layer.induction_reply(induction, REL) == render_reply(induction)
    assert timeline.events[0][1] == "conversation.induction_turn" and timeline.events[0][2] == {"lintRules": []}
    closing = {**induction, "nextQuestion": None, "summaryState": "READY", "confirmedRequirementRefs": ["DMA-IND-007"]}
    assert layer.induction_reply(closing, REL, include_notice=False).endswith("review the profile in your workspace.")


# R082, R090 of pack O: metering and idempotency
class Generation:
    def __init__(self, text: str = '{"skillId": "CUSTOMER_PROFILING"}', state: str = "COMPLETED", boom: bool = False) -> None:
        self.bodies, self.text, self.state, self.boom = [], text, state, boom

    def generate(self, body: dict) -> dict:
        self.bodies.append(body)
        if self.boom:
            raise OSError("down")
        return {"state": self.state, "text": self.text, "reason": "BUDGET_EXCEEDED"}


class Estimate:
    def __init__(self, decision: str = "PROCEED") -> None:
        self.decision, self.items = decision, []

    def estimate(self, items: list) -> dict:
        self.items.append(items)
        return {"decision": self.decision, "units": 1}


def test_routing_and_composing_are_estimated_first_and_keyed_by_conversation_turn_and_purpose() -> None:
    generation, estimate = Generation(), Estimate()
    service = GovernedConversationService(generation, estimate, {"ROUTE": "model.mid", "COMPOSE": "model.mid"}, enabled=True)
    answer = service.generate(
        purpose="ROUTE", conversation_id=CONVERSATION, turn_id=TURN, relationship_id=REL, payload={"turnText": "hi"}
    )
    assert answer == {"skillId": "CUSTOMER_PROFILING"} and estimate.items == [[{"componentId": "model.mid", "units": 1}]]
    body = generation.bodies[0]
    assert body["conversationService"] == {"purpose": "ROUTE", "turnId": str(TURN)} and "skillCompletion" not in body
    assert body["idempotencyKey"] == str(conversation_service_key(CONVERSATION, TURN, "ROUTE"))
    assert conversation_service_key(CONVERSATION, TURN, "ROUTE") != conversation_service_key(CONVERSATION, TURN, "COMPOSE")
    assert str(conversation_service_key(CONVERSATION, TURN, "ROUTE")) == str(
        __import__("uuid").uuid5(__import__("uuid").NAMESPACE_URL, f"waooaw:conversation-service:{CONVERSATION}:{TURN}:ROUTE")
    )


def test_the_service_refuses_when_off_over_the_allowance_or_when_the_chain_fails() -> None:
    def call(service: GovernedConversationService, purpose: str = "ROUTE") -> dict:
        return service.generate(purpose=purpose, conversation_id=CONVERSATION, turn_id=TURN, relationship_id=REL, payload={})

    components = {"ROUTE": "model.mid", "COMPOSE": "model.mid"}
    generation = Generation()
    with pytest.raises(ConversationServiceUnavailableError, match="disabled"):
        call(GovernedConversationService(generation, Estimate(), components, enabled=False))
    assert generation.bodies == []
    with pytest.raises(ConversationServiceUnavailableError, match="allowance_reached"):
        call(GovernedConversationService(generation, Estimate("NEEDS_OWNER_YES"), components, enabled=True))
    with pytest.raises(ConversationServiceUnavailableError, match="outcome_unknown"):
        call(GovernedConversationService(Generation(boom=True), Estimate(), components, enabled=True))
    with pytest.raises(ConversationServiceUnavailableError, match="BUDGET_EXCEEDED"):
        call(GovernedConversationService(Generation(state="REFUSED"), Estimate(), components, enabled=True))
    with pytest.raises(ConversationServiceUnavailableError, match="answer_invalid"):
        call(GovernedConversationService(Generation(text="not json"), Estimate(), components, enabled=True))
    with pytest.raises(ConversationServiceUnavailableError, match="purpose_unknown"):
        call(GovernedConversationService(generation, Estimate(), {}, enabled=True))
    composed = call(GovernedConversationService(Generation(text="Plain words."), Estimate(), components, enabled=True), "COMPOSE")
    assert composed == {"text": "Plain words."}


# R083, R081: the profiling walkthrough end to end with fakes
def test_the_profiling_walkthrough_replays_through_router_skill_composer_and_planner() -> None:
    walkthrough = load_walkthrough(ROOT, "profiling-walkthrough")
    steps = [step for step in walkthrough["STEPS"] if "a" in step]
    labels = {key: label for key, label in walkthrough["KEYS"]}
    known: list[str] = []
    flagged: list[str] = []
    timeline = Timeline()

    class Context:
        def read(self, relationship_id: str, kinds):
            return {"facts": [{"key": key, "label": labels[key], "source": "OWNER_SAID"} for key in known]}

    class Skill:
        def run(self, skill_id, operation, context, turn_text):
            return message(ask={"code": "walkthrough_line"})

    for step in steps:
        # The skill returns structure; the agent's own line is the phrase the owner reads for that code (owner params are capped at 200 characters).
        layer = ConversationLayer(
            router(FakeService(), ready=set(), timeline=timeline),
            composer(phrases={"walkthrough_line": step["a"].replace("{", "{{").replace("}", "}}")}),
            planner(set()),
            ContinuityStore(Context(), timeline, layer_enabled=True),
            Skill(),
            timeline,
            layer_enabled=True,
        )
        reply = layer.handle_turn(
            turn(plan("CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"), pending_question_skill="CUSTOMER_PROFILING"),
            current_skill="CUSTOMER_PROFILING",
        )
        assert (
            reply.text == step["a"]
            and reply.skill_id == "CUSTOMER_PROFILING"
            and len(reply.text) <= 1200
            and "₹" not in reply.text
        )
        # The brainstorm page's own example lines are not all within the house voice: some ask two or three things at once. The linter
        # must flag exactly those (GO-R007) and pass every other line on all three rules.
        if step["a"].count("?") > 1:
            flagged.append(step["a"])
            assert "MORE_THAN_ONE_QUESTION" in reply.lint_rules
        else:
            assert all(
                rule not in reply.lint_rules for rule in ("MORE_THAN_ONE_QUESTION", "ASKS_FOR_A_KNOWN_FACT", "RUPEE_OR_MARKUP")
            )
        known.extend(step.get("set", {}))
    assert {event for _, event, _ in timeline.events} == {"conversation.routing_decision"}
    assert len(steps) >= 5 and all(label for label in labels.values()) and flagged


# R084 of pack O and clarifying turn through the layer
def test_a_refused_route_is_worded_by_the_composer_without_a_rupee_amount() -> None:
    timeline = Timeline()
    layer = ConversationLayer(
        router(FakeService([{"skillId": "CAMPAIGN_THEME_ENGINE", "reasonCode": "r", "confidence": "HIGH"}]), timeline=timeline),
        composer(),
        planner(set()),
        ContinuityStore(type("C", (), {"read": lambda *_: {}})(), timeline, layer_enabled=True),
        type("S", (), {})(),
        timeline,
        layer_enabled=True,
    )
    reply = layer.handle_turn(turn(plan("CUSTOMER_PROFILING")))
    assert reply.decision.mode == REFUSED and reply.text == "That part is not in your plan."
    assert reply.skill_id is None


@pytest.mark.parametrize(
    "bad",
    [
        {"observed": []},
        message(observed=[{"code": "BAD CODE"}]),
        message(observed=[{"code": "ok_code", "params": {"k": ["list"]}}]),
        message(observed=[{"code": "ok_code", "extra": 1}]),
        message(observed=[{"code": "ok_code"}] * 9),
        message(ask={"code": "ok_code", "evidenceRefs": [""]}),
        message(evidenceRefs=["a", "a"]),
        message(evidenceRefs=[""]),
        message(observed=[{"code": "ok_code", "params": {str(n): n for n in range(11)}}]),
        "not a mapping",
    ],
)
def test_the_owner_message_copy_refuses_every_malformed_structure(bad: object) -> None:
    with pytest.raises(pr_owner_message.OwnerMessageInvalidError):
        pr_owner_message.validate_owner_message(bad)
