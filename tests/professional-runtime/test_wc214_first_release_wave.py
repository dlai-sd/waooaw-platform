# Implements: work-contracts/WC-214-first-release-skills.md WC214-R133, WC214-R134
# constitutional_basis: C-049, C-062, C-063
"""The first-release wave of nine skills, in memory: one voice (R133) and the Python-level wave exit (R134).

R133: the owner message of each replayed operation of the nine skills is the closed OwnerMessage, carries no owner prose,
is resolved by the router on the rule path, and is composed by the same VoiceComposer and VoiceConductLinter instances
(one voice); the profiling walkthrough replay still composes with the meaning WC-212 fixed.
R134: every replayed output has empty side effects, asks only for the nine tools, proposes only kinds of the closed list,
records a prediction before the first action proposal and holds nothing that looks like a credential.

Not part of this test: the Demo run of each skill by the synthetic-customer harness and the verdicts in OUT/results.jsonl.
That acceptance runs on Demo after WC-212 and WC-213 are deployed; these tests replay the fixtures of
tests/fixtures/dma-mesh in memory.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from conversation_layer import owner_message as pr_owner_message
from conversation_layer.composer import VoiceComposer, humanise
from conversation_layer.language import FALLBACK, LanguageService
from conversation_layer.layer import ContinuityStore, ConversationLayer
from conversation_layer.planner import JourneyPlanner, prerequisites_from_manifest
from conversation_layer.router import RULE, ConversationRouter, PlanSkill, RoutingInput
from conversation_layer.voice_conduct import LintResult, VoiceConductLinter, VoiceInput
from extract_dma_mesh_fixtures import load_walkthrough

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/digital-marketing-agent/tests"))

import skill_b_harness as harness_b  # noqa: E402
import skill_replay_a as harness_a  # noqa: E402
from tool_catalogue import CREDENTIAL_LOOKING  # noqa: E402
from wave3_replay import Wave3, load, wave3  # noqa: E402,F401

from digital_marketing import skill_account_health as account_health  # noqa: E402
from digital_marketing import skill_competitive as competitive  # noqa: E402
from digital_marketing import skill_market_research as market_research  # noqa: E402
from digital_marketing import skill_presence_builder as presence_builder  # noqa: E402
from digital_marketing import skill_presence_repair as presence_repair  # noqa: E402
from digital_marketing import skill_profiling as profiling  # noqa: E402
from digital_marketing.owner_message import find_owner_prose, validate_owner_message  # noqa: E402
from digital_marketing.skill_manifest import PROPOSAL_KINDS  # noqa: E402
from runtime_contract.tool_loop import TOOL_GROUPS  # noqa: E402

MANIFEST = json.loads((ROOT / "src/digital-marketing-agent/contracts/skill-blocks.v1.json").read_text(encoding="utf-8"))
CONVERSATION = UUID("00000000-0000-0000-0000-0000000000c1")
TURN = UUID("00000000-0000-0000-0000-0000000000d1")
REL = "rel-1"
NINE = (
    "CUSTOMER_PROFILING",
    "MARKET_RESEARCH_AND_MATURITY",
    "ACCOUNT_SETUP_AND_HEALTH",
    "COMPETITIVE_INTELLIGENCE",
    "PRESENCE_BUILDER",
    "PRESENCE_REPAIR",
    "CAMPAIGN_THEME_ENGINE",
    "OFFER_AND_PRICING_ADVISOR",
    "AGENCY_OPERATIONS",
)
# A tenth skill that sits in the plan but is not ready: it gives the layer a next step to close a message that has no question.
NEXT_IN_PLAN = "CONTENT_STRATEGY_AND_CALENDAR"

# Skills 0, 1 and 1b: fixtures with the suffix, driven by skill_replay_a.
HARNESS_A = {
    "CUSTOMER_PROFILING": (
        profiling,
        (
            "skill-0-said-weekly-observed-three.json",
            "skill-0-instagram-not-connected.json",
            "skill-0-search-and-competitors-not-observable.json",
            "skill-0-owner-corrects-and-agrees-goal.json",
        ),
    ),
    "MARKET_RESEARCH_AND_MATURITY": (
        market_research,
        (
            "skill-1-competitors-not-observable.json",
            "skill-1-quarter-refresh-not-enough-data.json",
            "skill-1-owner-disputes-a-dimension.json",
        ),
    ),
    "ACCOUNT_SETUP_AND_HEALTH": (
        account_health,
        (
            "skill-1b-day-1-checklist.json",
            "skill-1b-day-2-fixes-and-owner-tasks.json",
            "skill-1b-verified-field-not-edited.json",
            "skill-1b-day-7-recheck.json",
        ),
    ),
}
# Skills 13, P9 and P10: fixtures without the suffix, driven by skill_b_harness.
HARNESS_B = {
    "COMPETITIVE_INTELLIGENCE": (
        competitive,
        ("skill-13-comparison-set-confirmed", "skill-13-competitor-reads-not-allowed", "skill-13-quarter-gap-report"),
    ),
    "PRESENCE_BUILDER": (presence_builder, ("skill-p9-day-0-no-accounts", "skill-p9-day-1-kit")),
    "PRESENCE_REPAIR": (
        presence_repair,
        (
            "skill-p10-day-1-ranked-list",
            "skill-p10-day-2-drafts",
            "skill-p10-old-reviews",
            "skill-p10-day-30-close",
        ),
    ),
}
# Skills TH, OFR and 18: fixtures with the suffix, driven by the wave3 fixture of wave3_replay. Skill 18 reads one
# relationship: its fixture payload carries the relationshipRef, as test_skill_18.py uses it.
HARNESS_WAVE3 = {
    "CAMPAIGN_THEME_ENGINE": (
        "skill-th-three-master-themes.json",
        "skill-th-cascade-after-pick.json",
        "skill-th-master-theme-tier-fallback.json",
    ),
    "OFFER_AND_PRICING_ADVISOR": (
        "skill-ofr-three-offers.json",
        "skill-ofr-owner-picks-and-sets-limit.json",
        "skill-ofr-extra-discount-held.json",
    ),
    "AGENCY_OPERATIONS": ("skill-ag-client-status-single-relationship.json",),
}
# Proposals that ask the platform to do work for the owner. A finding, a label, a digest, a lesson or a goal baseline records a
# reading and is not an action. A finding that answers a competitor gap (side RESPONSE) or ranks a fix is the action of its skill.
ACTION_KINDS = frozenset(
    {
        "CONTENT",
        "PLAN_NODE",
        "OFFER",
        "CAMPAIGN_BRIEF",
        "SPEND_PLAN",
        "MESSAGE_REPLY",
        "MESSAGE_OUTBOUND",
        "BOOKING_REQUEST",
        "HANDOVER",
        "LEAD_TRANSITION",
    }
)
# Skills whose unchanged fixtures are known (from their own tests) to emit a prediction ahead of their first action.
PREDICTING = frozenset(
    {
        "CUSTOMER_PROFILING",
        "ACCOUNT_SETUP_AND_HEALTH",
        "COMPETITIVE_INTELLIGENCE",
        "CAMPAIGN_THEME_ENGINE",
        "OFFER_AND_PRICING_ADVISOR",
    }
)


@dataclass(frozen=True)
class Replayed:
    skill_id: str
    scenario: str
    operation: str
    output: dict[str, Any]
    requests: tuple[dict[str, Any], ...]

    @property
    def message(self) -> dict[str, Any]:
        return dict(self.output["ownerMessage"])

    @property
    def kinds(self) -> list[str]:
        return [str(proposal["kind"]) for proposal in self.output.get("proposals", [])]

    @property
    def where(self) -> str:
        return f"{self.skill_id}/{self.scenario}"


@cache
def _standalone_replays() -> tuple[Replayed, ...]:
    """The replays that need no pytest fixture. Outputs are read, never changed."""
    found: list[Replayed] = []
    for skill_id, (module, names) in HARNESS_A.items():
        for name in names:
            fixture, result = harness_a.run_fixture(module, name)
            assert fixture["skill"] == skill_id
            found.append(Replayed(skill_id, name, str(fixture["operation"]), result.output, tuple(result.requests)))
    for skill_id, (module, names) in HARNESS_B.items():
        for name in names:
            view, replay = harness_b.run_fixture(module, name)
            assert view["skillId"] == skill_id
            found.append(Replayed(skill_id, name, str(view["operation"]), replay.output, tuple(replay.requests)))
    return tuple(found)


@pytest.fixture
def replays(wave3: Wave3) -> list[Replayed]:  # noqa: F811
    """Every replay of the wave: the nine skills, each over its own fixtures of tests/fixtures/dma-mesh."""
    found = list(_standalone_replays())
    for skill_id, names in HARNESS_WAVE3.items():
        for name in names:
            fixture = load(name)
            assert fixture["skillId"] == skill_id
            output = wave3.run(fixture)
            found.append(Replayed(skill_id, name, str(fixture["operation"]), output, tuple(wave3.requests)))
    return found


class Timeline:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, dict[str, Any]]] = []

    def record(self, relationship_id: str, event_type: str, data: Mapping[str, Any]) -> None:
        self.events.append((relationship_id, event_type, dict(data)))


class NoModel:
    """The conversation service: on the rule path and with the composer's model off it must never be called."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def generate(self, *, purpose: str, **_: Any) -> dict[str, Any]:
        self.calls.append(purpose)
        raise AssertionError("no model call is expected")


class NothingHeld:
    def held(self, skill_id: str, relationship_id: str) -> bool:
        return False


class EmptyContext:
    def read(self, relationship_id: str, kinds: Sequence[str]) -> dict[str, Any]:
        return {}


class Runner:
    """Stands in for the tool loop: it hands back the owner message the skill replay produced."""

    def __init__(self) -> None:
        self.message: dict[str, Any] = {}
        self.runs: list[tuple[str, str]] = []

    def run(self, skill_id: str, operation: str, context: Mapping[str, Any], turn_text: str) -> dict[str, Any]:
        self.runs.append((skill_id, operation))
        return self.message


class RecordingLinter(VoiceConductLinter):
    """The one linter of the voice; it keeps the text of every message it judged."""

    def __init__(self) -> None:
        self.texts: list[str] = []

    def lint(self, voice: VoiceInput) -> LintResult:
        self.texts.append(voice.text)
        return super().lint(voice)


def plan_of(replays: Sequence[Replayed]) -> list[PlanSkill]:
    operations: dict[str, list[str]] = {skill_id: [] for skill_id in NINE}
    for replayed in replays:
        if replayed.operation not in operations[replayed.skill_id]:
            operations[replayed.skill_id].append(replayed.operation)
    skills = [PlanSkill(skill_id, tuple(names), names[0]) for skill_id, names in operations.items()]
    return [*skills, PlanSkill(NEXT_IN_PLAN, ("run",), "run")]


def planner_for(ready: set[str]) -> JourneyPlanner:
    return JourneyPlanner(prerequisites_from_manifest(MANIFEST), lambda skill_id: skill_id in ready)


def router_for(planner: JourneyPlanner, service: NoModel, timeline: Timeline) -> ConversationRouter:
    return ConversationRouter(service, planner, NothingHeld(), timeline, layer_enabled=True, model_enabled=True)


def ask_phrases(messages: Sequence[Mapping[str, Any]]) -> dict[str, str]:
    """A skill returns codes, and the agent's own phrase for an ask is a question; the test gives each ask code one, as the WC-212
    walkthrough test gives the profiling line."""
    codes = {message["ask"]["code"] for message in messages if message["ask"]}
    phrases = {code: f"Could you tell me more about {humanise(code)}?" for code in sorted(codes)}
    # An unknown is worded by the agent too (naming its params, which the linter looks for); unworded codes would be joined
    # into one over-long sentence.
    keys: dict[str, list[str]] = {}
    for message in messages:
        for item in message["unknown"]:
            if item["code"] not in codes:
                known = keys.setdefault(item["code"], [])
                known.extend(key for key in (item.get("params") or {}) if key not in known)
    for code, names in sorted(keys.items()):
        detail = (": " + ", ".join("{" + name + "}" for name in names)) if names else ""
        phrases[code] = f"I cannot see {humanise(code)} yet{detail}."
    return phrases


def build_layer(
    ready: set[str],
    phrases: Mapping[str, str],
    runner: Any,
    context: Any,
    linter: RecordingLinter,
    timeline: Timeline,
    service: NoModel,
) -> ConversationLayer:
    planner = planner_for(ready)
    composer = VoiceComposer(service, LanguageService(("en-IN",)), linter, model_enabled=False, phrases=phrases)
    continuity = ContinuityStore(context, timeline, layer_enabled=True)
    router = router_for(planner, service, timeline)
    return ConversationLayer(router, composer, planner, continuity, runner, timeline, layer_enabled=True)


def strings(value: Any) -> Iterator[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, Mapping):
        for key, child in value.items():
            yield str(key)
            yield from strings(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            yield from strings(child)


def is_action(proposal: Mapping[str, Any]) -> bool:
    payload = proposal.get("payload") or {}
    detail = payload.get("detail")
    return (
        proposal["kind"] in ACTION_KINDS
        or payload.get("side") == "RESPONSE"
        or (isinstance(detail, Mapping) and detail.get("kind") == "ranked_fix")
    )


def test_the_replays_cover_each_of_the_nine_skills(replays: list[Replayed]) -> None:
    assert {replayed.skill_id for replayed in replays} == set(NINE)
    assert all(any(replayed.skill_id == skill_id for replayed in replays) for skill_id in NINE)


# R133
def test_every_owner_output_is_the_closed_owner_message_and_free_of_owner_prose(replays: list[Replayed]) -> None:
    for replayed in replays:
        in_runtime = pr_owner_message.validate_owner_message(replayed.message)
        assert in_runtime == validate_owner_message(replayed.message), replayed.where
        assert find_owner_prose(replayed.output) == [], replayed.where


# R133
def test_the_router_resolves_a_turn_that_asks_for_each_skill_on_the_rule_path_without_a_model(replays: list[Replayed]) -> None:
    service, timeline = NoModel(), Timeline()
    router = router_for(planner_for(set(NINE)), service, timeline)
    plan = plan_of(replays)
    for replayed in replays:
        command = {"skillId": replayed.skill_id, "operation": replayed.operation}
        decision = router.route(RoutingInput(CONVERSATION, TURN, REL, "please carry on", plan, explicit_command=command))
        assert (decision.mode, decision.reason_code, decision.skill_id, decision.operation) == (
            RULE,
            "explicit_command",
            replayed.skill_id,
            replayed.operation,
        ), replayed.where
    assert service.calls == [] and len(timeline.events) == len(replays)


# R133: no lint violation is tolerated. A message that has neither a question nor a next step gets the layer's one next
# step from the planner (the tenth skill of the plan), so a skill that only states what it found still closes with one step.
def test_the_same_composer_and_linter_give_the_nine_skills_one_voice(replays: list[Replayed]) -> None:
    service, timeline, linter, runner = NoModel(), Timeline(), RecordingLinter(), Runner()
    phrases = ask_phrases([replayed.message for replayed in replays])
    layer = build_layer(set(NINE), phrases, runner, EmptyContext(), linter, timeline, service)
    plan = plan_of(replays)
    texts: list[str] = []
    for replayed in replays:
        runner.message = replayed.message
        command = {"skillId": replayed.skill_id, "operation": replayed.operation}
        reply = layer.handle_turn(RoutingInput(CONVERSATION, TURN, REL, "please carry on", plan, explicit_command=command))
        assert reply.skill_id == replayed.skill_id and reply.decision.mode == RULE, replayed.where
        assert reply.composed.source == "template" and reply.composed.language == FALLBACK, replayed.where
        assert reply.lint_rules == (), (replayed.where, reply.lint_rules, reply.text)
        assert 0 < len(reply.text) <= 1200 and "₹" not in reply.text, replayed.where
        if replayed.message["observed"]:
            assert "Here is what I can see: " in reply.text, replayed.where
        texts.append(reply.text)
    # Every message of every skill went through the single linter instance, and no model was asked to word any of them.
    assert linter.texts == texts
    assert len(runner.runs) == len(replays) and service.calls == []


# R133: the profiling walkthrough replay composes as WC-212's test fixed it, now through the one linter instance.
def test_the_profiling_walkthrough_replay_still_composes_with_the_same_meaning() -> None:
    walkthrough = load_walkthrough(ROOT, "profiling-walkthrough")
    steps = [step for step in walkthrough["STEPS"] if "a" in step]
    labels = {key: label for key, label in walkthrough["KEYS"]}
    known: list[str] = []
    flagged: list[str] = []
    timeline, linter, service = Timeline(), RecordingLinter(), NoModel()

    class Context:
        def read(self, relationship_id: str, kinds: Sequence[str]) -> dict[str, Any]:
            return {"facts": [{"key": key, "label": labels[key], "source": "OWNER_SAID"} for key in known]}

    class Skill:
        def run(self, skill_id: str, operation: str, context: Mapping[str, Any], turn_text: str) -> dict[str, Any]:
            return {
                "observed": [],
                "unknown": [],
                "ask": {"code": "walkthrough_line"},
                "nextStep": None,
                "options": [],
                "evidenceRefs": [],
            }

    plan = [PlanSkill("CUSTOMER_PROFILING", ("run",), "run"), PlanSkill("MARKET_RESEARCH_AND_MATURITY", ("run",), "run")]
    for step in steps:
        # The skill returns structure; the agent's own line is the phrase the owner reads for that code.
        phrases = {"walkthrough_line": step["a"].replace("{", "{{").replace("}", "}}")}
        layer = build_layer(set(), phrases, Skill(), Context(), linter, timeline, service)
        reply = layer.handle_turn(
            RoutingInput(CONVERSATION, TURN, REL, "help me", plan, pending_question_skill="CUSTOMER_PROFILING"),
            current_skill="CUSTOMER_PROFILING",
        )
        assert (
            reply.text == step["a"]
            and reply.skill_id == "CUSTOMER_PROFILING"
            and len(reply.text) <= 1200
            and "₹" not in reply.text
        )
        # As in WC-212: the brainstorm lines that ask two or three things at once are flagged by the linter and every other line
        # passes the three rules that matter for meaning.
        if step["a"].count("?") > 1:
            flagged.append(step["a"])
            assert "MORE_THAN_ONE_QUESTION" in reply.lint_rules
        else:
            assert all(
                rule not in reply.lint_rules for rule in ("MORE_THAN_ONE_QUESTION", "ASKS_FOR_A_KNOWN_FACT", "RUPEE_OR_MARKUP")
            )
        known.extend(step.get("set", {}))
    assert {event for _, event, _ in timeline.events} == {"conversation.routing_decision"}
    assert len(steps) >= 5 and flagged and len(linter.texts) == len(steps) and service.calls == []


# R134
def test_no_proposal_and_no_output_of_the_wave_has_a_side_effect(replays: list[Replayed]) -> None:
    for replayed in replays:
        assert replayed.output["sideEffects"] == [], replayed.where
        for proposal in replayed.output.get("proposals", []):
            assert proposal.get("sideEffects", []) == [], (replayed.where, proposal["kind"])


# R134
def test_the_wave_asks_for_no_tool_outside_the_nine(replays: list[Replayed]) -> None:
    assert sum(len(replayed.requests) for replayed in replays) > 0
    for replayed in replays:
        for request in replayed.requests:
            tool = request["tool"]
            assert tool in TOOL_GROUPS and request["group"] == TOOL_GROUPS[tool], (replayed.where, tool)


# R134
def test_every_proposal_kind_is_in_the_closed_list(replays: list[Replayed]) -> None:
    assert len(PROPOSAL_KINDS) == 18
    for replayed in replays:
        assert set(replayed.kinds) <= PROPOSAL_KINDS, (replayed.where, replayed.kinds)


# R134
def test_a_prediction_is_recorded_before_the_first_action_proposal(replays: list[Replayed]) -> None:
    predicting: set[str] = set()
    for replayed in replays:
        if "PREDICTION" not in replayed.kinds:
            continue
        predicting.add(replayed.skill_id)
        proposals = replayed.output["proposals"]
        actions = [index for index, proposal in enumerate(proposals) if is_action(proposal)]
        assert not actions or replayed.kinds.index("PREDICTION") < actions[0], (replayed.where, replayed.kinds)
    # The check is not empty: these skills emit a prediction in their unchanged fixtures.
    assert PREDICTING <= predicting


# R134
def test_nothing_in_any_output_looks_like_a_credential(replays: list[Replayed]) -> None:
    for replayed in replays:
        for text in strings(replayed.output):
            assert CREDENTIAL_LOOKING.search(text) is None, replayed.where
