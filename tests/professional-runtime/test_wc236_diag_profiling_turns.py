# Architecture-Asset: as-implemented-reference-architecture.md#12.1 | findings F3, F4, F5, F9 | story S2 | desired behaviour: WC236-R001, R010, R012, R022
"""WC-236 profiling path, scenarios 1, 4 and 5 (diagnostic batch 4, now asserting the DESIRED behaviour): ten consecutive messages through the real profiling
turn pipeline. A hire without a verified goal runs the same journey as the trial (R001) and is welcomed with an agenda (R010); a planner step that can change
nothing is refused without a repair call and holds no reserve (R022); the calls, state traffic, latency, peak exposure and settled consumption of a turn are
measured (R022). See test_wc236_diag_profiling_harness.py for what is real and what is substituted.

The defect numbers the batch recorded (74 calls, 38 no-op OBSERVE steps, 112 reserves of which 38 held a model-call price for a step that made none, 1,545
state calls, 178.95 s of serial latency for ten turns) are the baseline each test here must stay clearly below.
"""

from __future__ import annotations

import itertools
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent))

import test_wc236_diag_profiling_harness as h
from trial_induction import HIRE_WELCOME, INDUCTION_AGENDA, TRIAL_NOTICE, profiling_engagement
from trial_measure import logger as measure_logger
from trial_ports import ObservationResult, ObservedFact
from trial_replay import InMemoryObservationPort

SITE = "https://cafe.example/"
REVIEWS = ObservationResult(facts=(ObservedFact("review_count", 42, "google.public", "2027-01-01", "obs:rc1"),))
BASELINE_PLANNER_CALLS, BASELINE_STATE_CALLS, BASELINE_SECONDS = 56, 1505, 178.95


def totals(results: list[h.TurnResult]) -> Counter[str]:
    total: Counter[str] = Counter()
    for result in results:
        total.update(result.model)
    return total


def planner_calls(result: h.TurnResult) -> int:
    return result.model.get("planner_propose", 0) + result.model.get("planner_repair", 0)


# ---------------------------------------------------------------- R001: one journey, chosen by the skill and the envelope
def test_wc236_r001_the_journey_is_chosen_by_the_signed_envelope_not_by_the_trial_state() -> None:
    """A trial and a hire's advice-only profile run the profiling journey; a stopped relationship, a mandate that carries a conversation operation, a hire with
    no advisory profile (it has a verified goal and runs the governed loop) and a trial that is not active do not."""

    def mandate(
        lifecycle: str, mode: str, ref: str = "budget", operation: object | None = None, stopped: bool = False
    ) -> SimpleNamespace:
        return SimpleNamespace(
            relationship_lifecycle=lifecycle,
            engagement_mode=mode,
            budget_allowance_ref=ref,
            conversation_operation=operation,
            stopped=stopped,
        )

    advisory = "profile:HIRE_ADVISORY:rel-1:setup-grant"
    assert profiling_engagement(mandate("TRIAL_ACTIVE", "TRIAL")) == "TRIAL"
    assert profiling_engagement(mandate("ACTIVE", "LIVE", advisory)) == "HIRE"
    assert profiling_engagement(mandate("ACTIVE", "LIVE")) is None
    assert profiling_engagement(mandate("ACTIVE", "LIVE", advisory, operation=object())) is None
    assert profiling_engagement(mandate("ACTIVE", "LIVE", advisory, stopped=True)) is None
    assert profiling_engagement(mandate("TRIAL_EXPIRED", "TRIAL")) is None
    assert profiling_engagement(mandate("ACTIVE", "TRIAL", advisory)) is None


async def test_wc236_r001_a_hire_without_a_verified_goal_runs_the_same_profiling_journey_advice_only() -> None:
    """The hire runs the same planner, reader, adapter turn and composer as the trial, keyed to the relationship, and nothing it says or does is an action."""
    rig = h.Rig(engagement="HIRE")
    first = await rig.turn("yes")
    bound = rig.scope.turn(h.RELATIONSHIP)
    assert bound.engagement == "HIRE" and bound.engagement_mode == "LIVE" and bound.lifecycle == "ACTIVE"
    assert planner_calls(first) >= 1 and first.model["reader"] == 1 and first.model["composer"] == 1
    assert rig.adapter_calls[0]["planner"]["enabled"] is True and first.turn["sideEffects"] == []
    assert rig.adapter_record(first) is not None  # the one turn record, stored under the relationship
    second = await rig.turn("We are in Pune")
    assert second.model["reader"] == 1 and second.turn["pieceStates"]["where"]["state"] != "WAIT"
    assert h.RELATIONSHIP in rig.bp.facts and "planner_context" in rig.bp.facts[h.RELATIONSHIP]


# ---------------------------------------------------------------- R010: welcome, agenda and the first business questions on any engagement
async def test_wc236_r010_on_any_engagement_the_professional_introduces_itself_sets_an_agenda_and_asks_its_first_question() -> (
    None
):
    hire = h.Rig(engagement="HIRE")
    welcomed = await hire.turn("yes")
    assert welcomed.reply.startswith(HIRE_WELCOME) and INDUCTION_AGENDA in welcomed.reply and "Trial" not in welcomed.reply
    assert (
        welcomed.reply.rstrip().endswith(("?", ".")) and welcomed.turn["nextQuestion"] is not None
    )  # it begins to understand the business
    assert HIRE_WELCOME not in (await hire.turn("We are in Pune")).reply  # said once, on the first turn
    trial = h.Rig()
    first = await trial.turn("yes")
    assert first.reply.startswith(TRIAL_NOTICE) and INDUCTION_AGENDA in first.reply
    assert trial.adapter_calls[0]["planner"]["enabled"] is True


# ---------------------------------------------------------------- R022: ten messages
async def test_wc236_r022_ten_messages_replaying_the_observed_planner_stay_far_below_the_baseline_and_hold_nothing_for_empty_steps() -> (
    None
):
    """The observed planner shapes (five empty OBSERVE steps a turn) no longer cost 56 planner calls, 38 model-call-priced holds and 1,545 state calls."""
    rig = h.observed_rig()
    results = await h.run_observed_ten(rig)
    total = totals(results)
    planner = total["planner_propose"] + total["planner_repair"]
    assert planner <= 2 * len(results) < BASELINE_PLANNER_CALLS and all(planner_calls(result) <= 2 for result in results)
    assert total["reader"] == 9 and total["composer"] == 9  # the blank message still skips both (nothing to read or to compose)
    assert sum(rig.noop_observes(result) for result in results) == 0
    assert all(record["action"] != "OBSERVE" for result in results for record in rig.records(result))
    reserves = [entry for entry in rig.billing.log if entry["op"] == "reserve"]
    assert not [
        entry for entry in reserves if h.category(entry["turn"]) == "step"
    ]  # no hold for a step that cannot change the reply
    assert rig.billing.counts.get("release", 0) == 0 and rig.billing.counts["reserve"] == rig.billing.counts["settle"] == sum(
        total.values()
    )
    assert rig.billing.peak_held <= 540 and rig.billing.reserved() == 0
    assert not [check for check in rig.gate_checks if check["costed"]] and rig.billing.counts.get("remaining", 0) == 0
    assert sum(rig.bp.calls.values()) < 0.85 * BASELINE_STATE_CALLS
    assert rig.billing.settled() < 474  # the baseline settled amount for the same ten messages


async def test_wc236_r022_the_planners_decision_still_gives_the_owner_ten_replies_with_one_question_each() -> None:
    rig = h.observed_rig()
    results = await h.run_observed_ten(rig)
    assert all(result.reply for result in results)
    assert all(result.turn is not None and result.handle.kinds()[-1] == "execution.completed" for result in results)


async def test_wc236_r022_a_proposal_that_observes_nothing_is_refused_once_without_a_repair_and_without_a_hold() -> None:
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=[h._O] * 6)
    result = await rig.turn("yes")
    records = rig.records(result)
    assert len(records) == 1 and records[0]["action"] in ("WAIT", "ASK")
    assert "OBSERVATION_NOT_POSSIBLE" in records[0]["gate"]["refusals"] and records[0]["gate"]["repairs"] == 0
    assert result.model["planner_propose"] == 1 and result.model.get("planner_repair", 0) == 0
    assert not [entry for entry in rig.billing.log if entry["op"] == "reserve" and h.category(entry["turn"]) == "step"]


async def test_wc236_r022_an_observation_already_made_in_the_run_is_not_repeated() -> None:
    rig = h.Rig(observation=InMemoryObservationPort({SITE: REVIEWS}))
    rig.seed({"site": SITE})
    rig.llm.planner = h.PlannerScript(plan=[("OBS", None)])
    await rig.turn("hello", advance=False)  # the agent's declared context (the site as a target) is stored by this turn
    rig.llm.planner = h.PlannerScript(plan=[(f"TARGET:{SITE}", None), (f"TARGET:{SITE}", None), ("ASK", None)])
    result = await rig.turn("hello again", advance=False)
    records = rig.records(result)
    assert records[0]["action"] == "OBSERVE" and records[0]["toolsCalled"]
    assert sum(1 for record in records if record["toolsCalled"]) == 1  # the source was read once
    assert "REPEATED_OBSERVATION" in records[1]["gate"]["refusals"] and records[1]["gate"]["repairs"] == 0
    assert result.model.get("planner_repair", 0) == 0


async def test_wc236_r022_each_turn_reports_its_steps_model_calls_state_traffic_latency_peak_and_settled_paise(caplog) -> None:
    measure_logger.addHandler(caplog.handler)
    try:
        rig = h.observed_rig()
        rig.script.plan = h.OBSERVED_PLANS[1]  # type: ignore[attr-defined]
        await rig.turn("yes")
    finally:
        measure_logger.removeHandler(caplog.handler)
    lines = [record.getMessage() for record in caplog.records if "trial.turn.planner" in record.getMessage()]
    assert len(lines) == 1
    for field in ("steps=", "model_calls=", "state_calls=", "latency_ms=", "peak_reserved_paise=", "settled_paise="):
        assert field in lines[0]
    assert "state_calls=None" not in lines[0] and "state_calls=0 " not in lines[0]


# ---------------------------------------------------------------- exposure: the cap holds and the peak exposure is one call's reserve
async def _worst_case(
    planner_actual: int | None, reader_actual: int | None = None, composer_actual: int | None = None
) -> tuple[h.Rig, list[h.TurnResult]]:
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=h.WORST_PLAN)
    if planner_actual is not None:
        rig.llm.planner_actual = lambda turn: planner_actual
        rig.llm.reader_actual = lambda turn: reader_actual  # type: ignore[assignment,return-value]
        rig.llm.composer_actual = lambda turn: composer_actual  # type: ignore[assignment,return-value]
    return rig, [await rig.turn(text, language) for text, language in h.MESSAGES]


async def test_wc236_r022_the_worst_case_turn_is_bounded_by_two_planner_calls_and_the_cap_holds() -> None:
    """The worst proposal shapes (an undeclared capability repaired into an empty observation) are now at most one proposal and one repair a turn, where the
    batch measured 14 calls a turn; at reserve-sized actuals the open tranche still bounds spend, and a refused reserve never becomes a model call."""
    rig, results = await _worst_case(None)
    per_turn = [sum(result.model.values()) for result in results]
    assert max(per_turn) <= 4 and sum(per_turn) <= 40 and rig.billing.settled() < 794
    rig, results = await _worst_case(540, 540, 70)
    assert rig.billing.settled() <= rig.billing.released("T2") and rig.billing.reserved() == 0 and rig.billing.peak_held <= 540
    assert all(result.reply for result in results)
    refused = [entry for entry in rig.billing.log if entry["op"] == "reserve" and entry["status"] == "REFUSED"]
    assert all(entry["code"] == "TRIAL_TRANCHE_NOT_RELEASED" for entry in refused)


# ---------------------------------------------------------------- latency: one serial chain, much shorter
async def test_wc236_r022_the_serial_chain_of_ten_turns_is_much_shorter_and_each_stage_still_follows_the_previous() -> None:
    clock = h.Clock()
    rig = h.observed_rig(clock=clock, model_delay=1.0, bp_delay=0.05, billing_delay=0.05, mint_delay=0.05, adapter_delay=0.5)
    results = await h.run_observed_ten(rig)
    assert clock.t < 0.75 * BASELINE_SECONDS and abs(sum(result.seconds for result in results) - clock.t) < 1e-6
    assert clock.calls["model"] < 0.6 * 74 and clock.calls["billing"] < 0.5 * 380
    turn = results[1]
    calls = rig.llm.by_turn(turn.index)
    adapter_event = [event for event in clock.events if event[0] == "adapter"][turn.index]
    planner = [call for call in calls if call.stage == "planner"]
    reader_call = next(call for call in calls if call.stage == "reader")
    composer_call = next(call for call in calls if call.stage == "composer")
    assert max(call.started for call in planner) < reader_call.started < adapter_event[1] < composer_call.started
    ordered = sorted(clock.events, key=lambda event: event[1])
    assert all(later[1] >= earlier[2] - 1e-9 for earlier, later in itertools.pairwise(ordered))


async def test_wc236_r022_real_sleeps_show_no_overlap_between_any_two_calls_of_a_turn() -> None:
    clock = h.Clock(real_scale=0.01)
    rig = h.observed_rig(clock=clock, model_delay=1.0, bp_delay=0.05, billing_delay=0.05, mint_delay=0.05, adapter_delay=0.5)
    started = h.time.monotonic()
    rig.script.plan = h.OBSERVED_PLANS[1]  # type: ignore[attr-defined]
    await rig.turn(*h.MESSAGES[1])
    rig.script.plan = h.OBSERVED_PLANS[0]  # type: ignore[attr-defined]
    await rig.turn(*h.MESSAGES[0])
    wall = h.time.monotonic() - started
    ordered = sorted(clock.events, key=lambda event: event[1])
    assert len(ordered) > 50 and all(later[1] >= earlier[2] for earlier, later in itertools.pairwise(ordered))
    assert (
        len({event[3] for event in ordered}) >= 2
    )  # planner work and reader/composer work ran on different threads, one after the other
    assert wall >= sum(end - start for _, start, end, _ in ordered)
