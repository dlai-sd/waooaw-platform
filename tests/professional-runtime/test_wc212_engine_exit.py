# Implements: work-contracts/WC-212-skill-engine.md WC212-R112
# constitutional_basis: C-023, C-041, C-049, C-062, C-063
"""Engine exit: the profiling walkthrough through router, skill (tool loop), composer and planner, with a fake provider and fake sources."""

from __future__ import annotations

import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from conversation_layer.composer import VoiceComposer
from conversation_layer.language import LanguageService
from conversation_layer.planner import JourneyPlanner, prerequisites_from_manifest
from conversation_layer.router import ConversationRouter, PlanSkill, RoutingInput
from kill_switch import BusinessPlatformKillSwitch
from observation.cache import InMemoryObservationCache
from observation.facts import Fact
from observation.registry import SOURCE_UNITS, ObservationSourceRegistry
from tool_catalogue import TOOLS, ArgumentError, ToolCatalogue
from tool_handlers import ToolContext, ToolOutcome
from tool_handlers.observation import OWN_CLASS, ObservationToolHandler
from tool_loop import KillSwitchUnknownError

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("wc212_loop_helpers", ROOT / "tests/professional-runtime/test_wc212_tool_loop.py")
helpers = importlib.util.module_from_spec(_spec)  # type: ignore[arg-type]
_spec.loader.exec_module(helpers)  # type: ignore[union-attr]

MANIFEST = json.loads((ROOT / "src/digital-marketing-agent/contracts/skill-blocks.v1.json").read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 11, 9, 0, tzinfo=timezone.utc)
CONVERSATION = UUID("00000000-0000-0000-0000-0000000000c1")
TURN = UUID("00000000-0000-0000-0000-0000000000d1")


class Timeline:
    def __init__(self) -> None:
        self.events: list[tuple[str, str, dict]] = []

    def record(self, relationship_id: str, event_type: str, data: dict) -> None:
        self.events.append((relationship_id, event_type, dict(data)))


class FakeSources:
    """The fake observation source behind the real gateway-facing handler: Instagram posting rhythm of the replayed scenario."""

    def call(self, tool_name: str, args: dict, context: ToolContext) -> dict:
        scenario = helpers.load_scenario(ROOT, 1, 1)["rs"]
        facts = [Fact(fact["key"], fact["value"], "obs:" + fact["key"]) for fact in scenario["facts"]]
        return {"status": "ok", "facts": facts, "limitations": [], "reads": 1, "costRupees": 0.4}


class Registry:
    def rows(self) -> dict:
        return {
            "instagram.connected_media": {
                "access": "owner_connection",
                "cacheTtlHours": 24,
                "threadUnit": SOURCE_UNITS["instagram.connected_media"],
            }
        }


class Policy:
    def target_class(self, relationship_id: str, source: str, target: dict) -> str | None:
        return OWN_CLASS


class Budget:
    def reserve(self, context: ToolContext, source: str) -> bool:
        return True


def observation_handler() -> ObservationToolHandler:
    registry = ObservationSourceRegistry(Registry(), lambda unit: unit in SOURCE_UNITS.values())
    return ObservationToolHandler(registry, Policy(), Budget(), InMemoryObservationCache(), FakeSources(), lambda: NOW)


def run_skill() -> tuple[dict[str, Any], Any, Any]:
    adapter = helpers.create_adapter()
    handlers = {
        "context.read": helpers.Recorder(
            ToolOutcome(data={"facts": [{"key": "posting_rhythm", "value": "weekly", "provenance": "OWNER_SAID"}]})
        ),
        "observe.read": observation_handler(),
    }
    loop, activation, store = helpers.orchestrator(adapter, handlers=handlers)
    request = helpers.envelope(adapter)
    outcome = loop.execute(activation, request, helpers.payload())
    return outcome, store, request


def test_the_profiling_walkthrough_replays_through_router_skill_composer_and_planner_with_every_result_costed() -> None:
    timeline = Timeline()
    ready = {"CUSTOMER_PROFILING"}
    planner = JourneyPlanner(prerequisites_from_manifest(MANIFEST), lambda skill_id: skill_id in ready)
    switch = BusinessPlatformKillSwitch(lambda skill_id, relationship_id: False)
    router = ConversationRouter(None, planner, switch, timeline, layer_enabled=True, model_enabled=False)
    plan = [
        PlanSkill("MARKET_RESEARCH_AND_MATURITY", ("PUBLIC_ENRICHMENT",), "PUBLIC_ENRICHMENT"),
        PlanSkill("CUSTOMER_PROFILING", ("INDUCTION_TURN",), "INDUCTION_TURN"),
    ]

    # Router: the owner's open question belongs to the skill that asked it, decided with no model call.
    decision = router.route(
        RoutingInput(CONVERSATION, TURN, "rel-1", "yes weekly", plan, pending_question_skill="MARKET_RESEARCH_AND_MATURITY")
    )
    assert (decision.mode, decision.skill_id, decision.operation) == ("RULE", "MARKET_RESEARCH_AND_MATURITY", "PUBLIC_ENRICHMENT")

    # Skill: the tool loop runs context.read and observe.read through the real handler over fake sources, then the closed OwnerMessage.
    outcome, store, request = run_skill()
    assert outcome.state == "SUCCEEDED" and outcome.cost_rupees == pytest.approx(0.4)
    results = store.steps[(request.invocation_id, 1)]
    assert results and all(isinstance(result["costRupees"], (int, float)) for result in results)
    assert {result["id"]: result["untrusted"] for result in results}["tr_s1o1"] is True
    message = outcome.result.output["ownerMessage"]
    gap = [p for p in outcome.result.output["proposals"] if p["payload"]["type"] == "SAID_VS_OBSERVED"]
    assert len(gap) == 1 and gap[0]["payload"]["said"]["value"] == "weekly"

    # Composer: one voice, one question or next step, no rupee amount; planner: the next step from the manifest and the reported facts.
    composer = VoiceComposer(None, LanguageService(["en-IN"]), model_enabled=False)
    composed = composer.compose(message, conversation_id=CONVERSATION, turn_id=TURN, relationship_id="rel-1")
    assert composed.lint_rules == ()
    assert "₹" not in composed.text and composed.text.count("?") <= 1 and len(composed.text) <= 1200
    step = planner.next_step(["CUSTOMER_PROFILING", "MARKET_RESEARCH_AND_MATURITY"])
    assert (step.skill_id, step.reason_code) == ("MARKET_RESEARCH_AND_MATURITY", "next_skill_ready")
    assert [event for _, event, _ in timeline.events] == ["conversation.routing_decision"]


def test_a_tenth_tool_is_refused_and_the_catalogue_is_exactly_the_nine() -> None:
    assert len(TOOLS) == 9
    with pytest.raises(ArgumentError):
        ToolCatalogue().validate({"tool": "web.search", "args": {}})
    # A skill asking for a tenth tool at run time ends the invocation with no handler run.
    asked = helpers.waiting(1, ("observe.read",))
    asked["toolRequests"][0].update({"tool": "web.search", "group": "C", "args": {"query": "bridal makeup"}})
    scripted = helpers.ScriptedClient([asked])
    handlers = helpers.replay_handlers()
    loop, activation, _ = helpers.orchestrator(scripted, handlers=handlers)
    outcome = loop.execute(activation, helpers.envelope(scripted), helpers.payload())
    assert outcome.state == "FAILED" and all(handler.calls == 0 for handler in handlers.values())


def test_the_kill_switch_adapter_fails_closed() -> None:
    assert BusinessPlatformKillSwitch(lambda *_: True).held("S", "r") is True
    for bad in (lambda *_: (_ for _ in ()).throw(OSError()), lambda *_: "no", lambda *_: None):
        with pytest.raises(KillSwitchUnknownError):
            BusinessPlatformKillSwitch(bad).held("S", "r")
