"""WC-220 wave 6A: chase inside the platform alert policy, delight moments with evidence, and the improvement read (T3-10, T3-11, T3-12 on the runtime side)."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.10, §6.11, §7 (T3-10, T3-11, T3-14)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import asyncio
import json
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from planner_declaration import PlannerDeclaration
from trial_chase import (
    ALREADY_DECLARED,
    DECLARED,
    MUTED,
    NOTHING_TO_ASK,
    QUIET,
    SNOOZED,
    ChasePolicy,
    ChasePrefs,
    MomentPolicy,
)
from trial_planner import InMemoryTrajectoryStore, ProposedStep, TurnPlanner, Wake
from trial_ports import MomentCandidate, PlannerContext
from trial_replay import (
    InMemoryChase,
    InMemoryFacts,
    InMemoryObservationPort,
    InMemorySpendPort,
    InMemoryStop,
    InMemoryTimeline,
    StaticContexts,
)
from trial_tools import TrialToolSet
from tool_loop import DocumentDeclarations

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-000000000002"
STARTED = datetime(2026, 12, 18, 4, 0, tzinfo=timezone.utc)  # 09:30 in India
IST_MORNING = timedelta(minutes=30)


def load(name: str) -> dict[str, Any]:
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8"))


TRIAL_SET = TrialToolSet.from_document(load("trial-tools.v1.json"))
DECLARATION = PlannerDeclaration.from_document(
    load("planner-declaration.v1.json"), DocumentDeclarations(load("tool-declarations.v1.json")), TRIAL_SET
)
CHASE = ChasePolicy(DECLARATION)
MOMENTS = MomentPolicy(DECLARATION)


def decide(
    now: datetime,
    *,
    asks: tuple[str, ...] = ("ask_a",),
    declined: tuple[str, ...] = (),
    declared: tuple[str, ...] = (),
    prefs: ChasePrefs = ChasePrefs(),
) -> Any:
    return CHASE.decide(trial_started_at=STARTED, now=now, asks=asks, declined=declined, declared_periods=declared, prefs=prefs)


# --- T3-10: chase cadence ---------------------------------------------------------------------------------------------------------
def test_t3_10_the_chase_is_the_delivered_nudge_signal_of_the_alert_policy() -> None:
    assert CHASE.signal == "NUDGE"
    policy = (ROOT / "src/business-platform/Services/Alerts/AlertPolicy.cs").read_text(encoding="utf-8")
    assert 'Nudge = "NUDGE"' in policy and "[AlertSignals.Nudge] = new(AlertClasses.AtRisk" in policy


def test_t3_10_one_ask_a_day_as_one_digest_for_the_first_forty_eight_hours() -> None:
    first = decide(STARTED + IST_MORNING)
    assert first.declare and first.reason == DECLARED and first.period == "TRIAL_ASK:2026-12-18" and first.ask_ids == ("ask_a",)
    again = decide(STARTED + IST_MORNING + timedelta(hours=3), declared=(first.period,))
    assert not again.declare and again.reason == ALREADY_DECLARED
    next_day = decide(STARTED + timedelta(days=1, minutes=30), declared=(first.period,))
    assert next_day.declare and next_day.period == "TRIAL_ASK:2026-12-19"


def test_t3_10_after_forty_eight_hours_the_chase_is_weekly() -> None:
    monday = datetime(2026, 12, 21, 4, 30, tzinfo=timezone.utc)
    week = decide(monday)
    assert week.declare and week.period is not None and week.period.startswith("TRIAL_ASK:") and "-W" in week.period
    assert decide(monday + timedelta(days=3)).period == week.period
    assert decide(monday + timedelta(days=7)).period != week.period
    assert not decide(monday + timedelta(days=3), declared=(week.period,)).declare


@pytest.mark.parametrize(
    ("now", "quiet"),
    [
        (datetime(2026, 12, 18, 18, 0, tzinfo=timezone.utc), True),  # 23:30 in India
        (datetime(2026, 12, 18, 22, 0, tzinfo=timezone.utc), True),  # 03:30
        (datetime(2026, 12, 19, 0, 0, tzinfo=timezone.utc), True),  # 05:30
        (datetime(2026, 12, 19, 1, 0, tzinfo=timezone.utc), False),  # 06:30
        (datetime(2026, 12, 18, 12, 0, tzinfo=timezone.utc), False),  # 17:30
    ],
)
def test_t3_10_quiet_hours_hold_the_chase(now: datetime, quiet: bool) -> None:
    held = decide(now)
    assert (held.declare, held.reason) == ((False, QUIET) if quiet else (True, DECLARED))


def test_t3_10_quiet_hours_are_twenty_three_to_six_in_india() -> None:
    assert CHASE.in_quiet_hours(datetime(2026, 12, 18, 17, 30, tzinfo=timezone.utc))  # 23:00
    assert CHASE.in_quiet_hours(datetime(2026, 12, 18, 23, 59, tzinfo=timezone.utc))  # 05:29 next day
    assert not CHASE.in_quiet_hours(datetime(2026, 12, 18, 0, 30, tzinfo=timezone.utc))  # 06:00
    assert not CHASE.in_quiet_hours(STARTED)


def test_t3_10_mute_and_snooze_are_honoured_and_whatsapp_only_when_the_owner_turned_it_on() -> None:
    now = STARTED + IST_MORNING
    assert decide(now, prefs=ChasePrefs(muted=True)).reason == MUTED
    assert decide(now, prefs=ChasePrefs(snoozed_until=now + timedelta(hours=5))).reason == SNOOZED
    assert decide(now, prefs=ChasePrefs(snoozed_until=now - timedelta(hours=1))).declare
    assert decide(now).whatsapp_allowed is False
    assert decide(now, prefs=ChasePrefs(whatsapp_on=True)).whatsapp_allowed is True


def test_t3_10_a_digest_never_repeats_a_declined_ask_and_holds_at_most_the_declared_number() -> None:
    many = tuple(f"ask_{index}" for index in range(8))
    digest = decide(STARTED + IST_MORNING, asks=many, declined=("ask_0",))
    assert digest.ask_ids == ("ask_1", "ask_2", "ask_3") and "ask_0" not in digest.ask_ids
    none_left = decide(STARTED + IST_MORNING, asks=("ask_a",), declined=("ask_a",))
    assert not none_left.declare and none_left.reason == NOTHING_TO_ASK


def test_t3_10_the_planner_declares_each_period_once_through_the_chase_port_and_a_stopped_relationship_loses_its_queue() -> None:
    facts, chase, stop = InMemoryFacts({"public_observation_notice": True}), InMemoryChase(), InMemoryStop()
    planner = TurnPlanner(
        DECLARATION,
        TRIAL_SET,
        observation=InMemoryObservationPort(),
        spend=InMemorySpendPort(),
        timeline=InMemoryTimeline(),
        facts=facts,
        stop=stop,
        chase=chase,
        contexts=StaticContexts(PlannerContext()),
    )
    at = Wake("SCHEDULER_TICK", "tick:1", RELATIONSHIP, STARTED + IST_MORNING, trial_started_at=STARTED)
    assert planner.chase_if_due(at, ["ask_a"]).declare is True
    assert planner.chase_if_due(replace(at, ref="tick:2"), ["ask_a"]).reason == ALREADY_DECLARED
    assert list(chase.declared) == [(RELATIONSHIP, "TRIAL_ASK:2026-12-18")]
    stop.emergency.add(RELATIONSHIP)
    later = replace(at, now=at.now + timedelta(days=1))
    held = planner.chase_if_due(later, ["ask_a"])
    assert not held.declare and held.reason == "EMERGENCY_STOP" and chase.queued == {}


# --- T3-11: delight moments -------------------------------------------------------------------------------------------------------
def admit(kind: str = "CELEBRATING", refs: tuple[str, ...] = ("obs_1",), **changes: Any) -> Any:
    values: dict[str, Any] = {
        "known_evidence": {"obs_1", "obs_2"},
        "level": "NORMAL",
        "large_today": 0,
        "last_owner_sentiment": None,
        "open_floor_alert": False,
    }
    values.update(changes)
    return MOMENTS.admit(kind, refs, **values)


def test_t3_11_a_moment_without_evidence_or_with_evidence_that_does_not_resolve_is_refused() -> None:
    assert admit(refs=()).reason == "MOMENT_NO_EVIDENCE"
    assert admit(refs=("obs_missing",)).reason == "MOMENT_NO_EVIDENCE"
    assert admit("CHEERING").reason == "MOMENT_KIND_UNKNOWN"
    ok = admit()
    assert ok.accepted and ok.size == "LARGE" and ok.evidence_refs == ("obs_1",)


def test_t3_11_at_most_one_large_moment_a_day_and_small_ones_are_not_limited() -> None:
    assert admit(large_today=1).reason == "MOMENT_LARGE_LIMIT"
    assert admit("NOTICING", large_today=1).accepted and admit("FORESEEING", large_today=1).accepted


def test_t3_11_none_during_a_complaint_or_an_open_floor_alert() -> None:
    assert admit(last_owner_sentiment="COMPLAINT").reason == "MOMENT_DURING_COMPLAINT"
    assert admit(open_floor_alert=True).reason == "MOMENT_DURING_COMPLAINT"
    assert admit(last_owner_sentiment="HAPPY").accepted


def test_t3_11_the_owner_can_dial_moments_down() -> None:
    assert admit(level="LOW").reason == "MOMENT_DIALLED_DOWN" and admit("FORESEEING", level="LOW").reason == "MOMENT_DIALLED_DOWN"
    assert admit("NOTICING", level="LOW").accepted
    assert admit("NOTICING", level="OFF").reason == "MOMENT_DIALLED_DOWN"
    assert MOMENTS.level_for("loud") == MOMENTS.default_level == "NORMAL"


def test_t3_11_the_flavour_comes_from_the_domain_pack_and_falls_back_to_a_neutral_one() -> None:
    assert admit("NOTICING").flavour_key == "moment.general.noticing"
    assert admit("NOTICING", domain_flavours={"NOTICING": "moment.salon.noticing"}).flavour_key == "moment.salon.noticing"


def _planner(context: PlannerContext, facts: dict[str, Any] | None = None) -> tuple[TurnPlanner, InMemoryTimeline]:
    timeline = InMemoryTimeline()
    planner = TurnPlanner(
        DECLARATION,
        TRIAL_SET,
        observation=InMemoryObservationPort(),
        spend=InMemorySpendPort(),
        timeline=timeline,
        facts=InMemoryFacts(facts or {}),
        stop=InMemoryStop(),
        chase=InMemoryChase(),
        contexts=StaticContexts(context),
        store=InMemoryTrajectoryStore(),
    )
    return planner, timeline


def _wake(ref: str, at: datetime = STARTED) -> Wake:
    return Wake("OBSERVATION_REFRESH", ref, RELATIONSHIP, at, mode="TRIAL_ADVISORY", trial_expires_at=at + timedelta(days=14))


def test_t3_11_the_planner_celebrates_only_with_resolving_evidence_and_only_one_large_moment_a_day() -> None:
    win = MomentCandidate("CELEBRATING", ("obs_1",))
    planner, _ = _planner(PlannerContext(moment=win, known_evidence=frozenset({"obs_1"})))
    first = asyncio.run(planner.run(_wake("a")))
    assert first.actions == ["CELEBRATE"] and first.records[0]["delightMoment"] == {
        "kind": "CELEBRATING",
        "size": "LARGE",
        "flavourKey": "moment.general.celebrating",
        "evidenceRefs": ["obs_1"],
    }
    second = asyncio.run(planner.run(_wake("b", STARTED + timedelta(hours=2))))
    assert second.actions == ["WAIT"] and second.records[0]["delightMoment"] is None
    next_day = asyncio.run(planner.run(_wake("c", STARTED + timedelta(days=1))))
    assert next_day.actions == ["CELEBRATE"]


def test_t3_11_the_planner_never_celebrates_without_evidence_or_during_a_complaint() -> None:
    no_evidence, _ = _planner(PlannerContext(moment=MomentCandidate("CELEBRATING", ("obs_unknown",))))
    assert asyncio.run(no_evidence.run(_wake("a"))).actions == ["WAIT"]
    complaint, _ = _planner(
        PlannerContext(
            moment=MomentCandidate("NOTICING", ("obs_1",)), known_evidence=frozenset({"obs_1"}), last_owner_sentiment="COMPLAINT"
        )
    )
    assert asyncio.run(complaint.run(_wake("a"))).actions == ["WAIT"]
    forced = complaint.gate.check(
        ProposedStep("CELEBRATE", moment_kind="NOTICING", moment_evidence=("obs_1",)),
        step_index=0,
        cap=6,
        wake=_wake("a"),
        context=PlannerContext(last_owner_sentiment="COMPLAINT", known_evidence=frozenset({"obs_1"})),
    )
    assert forced.refused and "MOMENT_DURING_COMPLAINT" in forced.reasons


def test_t3_11_the_dial_is_read_from_the_owners_fact() -> None:
    planner, _ = _planner(
        PlannerContext(moment=MomentCandidate("FORESEEING", ("obs_1",)), known_evidence=frozenset({"obs_1"})),
        {"moments_level": "LOW"},
    )
    assert asyncio.run(planner.run(_wake("a"))).actions == ["WAIT"]
    open_planner, _ = _planner(
        PlannerContext(moment=MomentCandidate("FORESEEING", ("obs_1",)), known_evidence=frozenset({"obs_1"})),
        {"moments_level": "NORMAL"},
    )
    assert asyncio.run(open_planner.run(_wake("a"))).actions == ["CELEBRATE"]
