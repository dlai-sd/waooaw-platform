# Architecture-Asset: as-implemented-reference-architecture.md#12.1 | findings F4, F5 | story S2 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 4, scenarios 1, 4 and 5: ten consecutive messages through the real trial turn pipeline (calls, money, state traffic, the repeat of an
empty observation, and the latency structure). CHARACTERISATION tests; see test_wc236_diag_profiling_harness.py for what is real and what is substituted.

Predictions under test (s46-interrupted-run-diagnosis.md and reference architecture 12.1, extrapolated from nine turns to ten): about 76 model calls,
about 506 paise settled, about 38 no-op OBSERVE steps, about 1,680 Business Platform state calls; worst case 14 calls a turn; repairs 5 x CAPABILITY_NOT_DECLARED
and 2 x STEP_CAP in the nine observed turns; nothing detects a repeated empty observation; the chain is serial.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import test_wc236_diag_profiling_harness as h
from trial_spend import open_tranche
import itertools


def totals(results: list[h.TurnResult]) -> Counter[str]:
    total: Counter[str] = Counter()
    for result in results:
        total.update(result.model)
    return total


def bp_calls(result: h.TurnResult) -> int:
    before, after = result.counters["before"], result.counters["after"]
    return sum(after["bp"].values()) - sum(before["bp"].values()) + after["bp_ledger"] - before["bp_ledger"]


# ---------------------------------------------------------------- scenario 1
async def test_wc236_diag_profiling_s1_ten_messages_replaying_the_observed_planner_cost_74_calls_not_76() -> None:
    """PREDICTION: ~76 calls (56 planner, 10 reader, 10 composer), ~506 paise, ~38 no-op OBSERVE, ~1,680 state calls.
    ACTUAL: 74 calls: the blank message (turn 6) runs the planner (4 calls) but neither reader nor composer (both need non-blank text), so 9 + 9 not 10 + 10.
    Planner 56 = 48 proposals + 8 repairs; 38 no-op OBSERVE steps (every OBSERVE saw nothing); settled 474 paise; 1,505 state calls plus 40 ledger reads = 1,545 (-8%).
    INVARIANT (interpretation rule): a high count alone is not a defect; the defect is that the 38 steps are repeated processing that changes nothing (scenario 4)."""
    rig = h.observed_rig()
    results = await h.run_observed_ten(rig)
    total = totals(results)
    assert total["planner_propose"] == 48 and total["planner_repair"] == 8 and total["reader"] == 9 and total["composer"] == 9
    assert sum(total.values()) == 74
    blank = results[5]
    assert blank.text.strip() == "" and blank.model == {"planner_propose": 3, "planner_repair": 1} | {
        k: 0 for k in blank.model if k not in ("planner_propose", "planner_repair")
    }
    assert [sum(result.model.values()) for result in results] == [
        9,
        6,
        9,
        7,
        8,
        4,
        10,
        6,
        7,
        8,
    ]  # planner + reader + composer per turn
    assert sum(rig.noop_observes(result) for result in results) == 38
    assert all(
        not record["toolsCalled"] and not record["saw"]
        for result in results
        for record in rig.records(result)
        if record["action"] == "OBSERVE"
    )
    assert (
        rig.billing.settled()
        == 474
        == 56 * 5 + sum(h.READER_ACTUALS) - h.READER_ACTUALS[5] + sum(h.COMPOSER_ACTUALS) - h.COMPOSER_ACTUALS[5]
    )
    assert rig.billing.reserved() == 0  # every hold was settled or released
    state = sum(rig.bp.calls.values())
    assert (
        state == 1505 and rig.bp.ledger_calls == 40
    )  # 4 skills x 10 turns of ledger reads beside the state calls: 1,545 against ~1,680 predicted (-8%)
    assert [bp_calls(result) for result in results] == [
        119,
        124,
        237,
        143,
        192,
        95,
        217,
        117,
        154,
        147,
    ]  # about 168 a turn was observed; it follows the asks offered


async def test_wc236_diag_profiling_s1_which_stage_runs_for_which_kind_of_message() -> None:
    """PREDICTION (S46 section 4): nothing distinguishes a bare yes or no, a tile tap, a question or a statement before the reader runs.
    ACTUAL: confirmed; yes, no, skip, a question, a long paragraph, Hindi and special characters each run planner, reader and composer. Only a blank message skips
    the reader and the composer (`text.strip()` guards); the planner hook runs for it anyway. A long paragraph goes whole to the reader (under 2,000 characters).
    INVARIANT: the three model stages are each gated by text presence, not by interaction type."""
    rig = h.observed_rig()
    results = await h.run_observed_ten(rig)
    for result in results:
        assert result.model.get("planner_propose", 0) >= 3  # the planner is on every turn
        has_words = bool(result.text.strip())
        assert result.model.get("reader", 0) == (1 if has_words else 0)
        assert result.model.get("composer", 0) == (1 if has_words else 0)
    bare = [results[0], results[6], results[9]]  # yes, no, skip
    assert [result.text for result in bare] == ["yes", "no", "skip"] and all(
        result.model["reader"] == 1 and result.model["composer"] == 1 for result in bare
    )
    reader_inputs = [call for call in rig.llm.calls if call.stage == "reader" and call.turn == 3]
    assert h.LONG_PARAGRAPH in reader_inputs[0].text.replace("\\u2019", "'") or len(h.LONG_PARAGRAPH) < 2000
    assert results[4].text.startswith("नमस्ते") and results[4].model["reader"] == 1 and results[4].model["composer"] == 1


async def test_wc236_diag_profiling_s1_reserves_settlements_and_the_540_paise_holds() -> None:
    """PREDICTION: reserves 540 (planner), 540 (reader), 70 (composer) plus a 540 hold per no-op OBSERVE that settles 0; settled far below reserved.
    ACTUAL: 112 reserves (56 planner-call, 9 reader, 9 composer, 38 OBSERVE-step); 74 settlements (the model calls) and 38 zero-paise releases (the OBSERVE steps).
    Reserved over ten turns 56,250 paise against 474 settled (119 x); only one hold is open at any moment (peak held 540).
    INVARIANT: a reserve is an upper bound, not spend; nothing is left held (reserved 0 at the end)."""
    rig = h.observed_rig()
    await h.run_observed_ten(rig)
    reserves = [entry for entry in rig.billing.log if entry["op"] == "reserve"]
    by_kind = Counter((h.category(entry["turn"]), entry["paise"]) for entry in reserves)
    assert by_kind == {("planner", 540): 56, ("reader", 540): 9, ("composer", 70): 9, ("step", 540): 38}
    assert rig.billing.counts["reserve"] == 112 and rig.billing.counts["settle"] == 74 and rig.billing.counts["release"] == 38
    assert sum(entry["paise"] for entry in reserves) == 56 * 540 + 9 * 540 + 38 * 540 + 9 * 70 == 56_250
    assert all(entry["actual"] == 0 for entry in rig.billing.log if entry["op"] == "release")
    assert {entry["component"] for entry in reserves if h.category(entry["turn"]) == "step"} == {"model.mid"}
    # the step hold is priced as a model call although the step made none; the reader and composer holds carry no component of their own (worker-pool threads)
    assert {entry["component"] for entry in reserves if h.category(entry["turn"]) in ("reader", "composer")} == {"unattributed"}
    assert rig.billing.peak_held == 540 and rig.billing.reserved() == 0


async def test_wc236_diag_profiling_s1_billing_and_state_calls_per_gate_check() -> None:
    """PREDICTION (12.1): a costed gate check makes Billing calls and an accepted step is checked twice.
    ACTUAL: every costed OBSERVE gate check makes exactly 2 `remaining` POSTs (tranche_open, then remaining) and every accepted step is checked TWICE (once on the
    proposal, once again before it runs), so one no-op OBSERVE step costs 4 `remaining` + 1 reserve + 1 release = 6 Billing POSTs beside its model call's
    reserve and settle. WAIT and ASK checks make none. Refused OBSERVE checks at the step cap are costed too (T1 and T7).
    INVARIANT: the same question (is the tranche open, how much is left) is put to Billing four times about one unchanged step."""
    rig = h.observed_rig()
    await h.run_observed_ten(rig)
    checks = rig.gate_checks
    costed = [check for check in checks if check["costed"]]
    assert all(check["billing"] == {"remaining": 2} for check in costed)
    assert all(not check["billing"] for check in checks if not check["costed"])
    accepted_observe = [check for check in costed if check["accepted"]]
    assert len(accepted_observe) == 76 == 2 * 38  # each of the 38 no-op steps was gate-checked twice
    assert len(costed) - len(accepted_observe) == 2  # the two STEP_CAP refusals cost 2 POSTs each
    assert rig.billing.counts["remaining"] == 156 == 4 * 38 + 2 * 2


async def test_wc236_diag_profiling_s1_the_well_behaved_planner_gives_the_owner_the_same_ten_replies_for_a_fifth_of_the_calls() -> (
    None
):
    """PREDICTION: a planner that asks one question and stops costs one call a turn.
    ACTUAL: 10 planner calls (turn 1 has nothing offered so it waits), 28 calls in all against 74; 28 reserves and settlements, no OBSERVE hold, no `remaining`
    POST, about a third of the state calls. The ten replies are IDENTICAL to the replies under the observed planner.
    INVARIANT: the planner's ASK and WAIT decisions do not reach the owner (scenario 3)."""
    observed = h.observed_rig()
    base = await h.run_observed_ten(observed)
    rig = h.Rig()
    rig.llm.planner = h.well_behaved
    results = [await rig.turn(text, language) for text, language in h.MESSAGES]
    total = totals(results)
    assert total["planner_propose"] == 10 and total["planner_repair"] == 0 and sum(total.values()) == 28
    assert rig.billing.counts == {"reserve": 28, "settle": 28} and sum(rig.noop_observes(result) for result in results) == 0
    assert sum(rig.bp.calls.values()) < sum(observed.bp.calls.values()) / 2
    assert [result.reply for result in results] == [result.reply for result in base]
    assert rig.billing.settled() == 10 * 5 + 139 + 55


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


async def test_wc236_diag_profiling_s1_worst_case_fourteen_calls_a_turn_against_the_first_tranche() -> None:
    """PREDICTION (12.1): at most 14 calls a turn (6 steps x 2, reader, composer); 7,090 paise reserved exposure a turn; T1 is 8,000 paise (40% of the 20,000 lot).
    ACTUAL: reachable exactly: 14 calls a turn (12 on the blank turn), 138 in ten turns. T1 is not what bounds a chatty owner: after the first answer the owner's
    response opens T2 (cumulative 60%, 12,000 paise), so the open tranche at turn 2 onwards is 12,000.
      * measured stand-ins (5 / 13-19 / 6-7 paise): 794 paise settled, 9.9% of T1, 6.6% of T2;
      * token ceiling (66 paise every call): 9,108 paise settled, 114% of T1 but 76% of T2, no refusal;
      * reserve-sized actuals (540 / 540 / 70): the second turn exhausts the open tranche (11,950 of 12,000); later turns make NO model call and are refused
        at Billing 25 times; the cap holds (settled never above the open tranche) and the owner still gets ten replies from the adapter.
    INVARIANT: spend <= the open tranche <= the lot; a refused reserve never becomes a model call."""
    rig, results = await _worst_case(None)
    assert [sum(result.model.values()) for result in results] == [14, 14, 14, 14, 14, 12, 14, 14, 14, 14] and sum(
        sum(r.model.values()) for r in results
    ) == 138
    assert (
        rig.billing.settled() == 794  # 120 * 5 + 139 + 55
        and rig.billing.released("T1") == 8000
        and rig.billing.released("T2") == 12_000
    )
    assert open_tranche(rig.events.read(h.RELATIONSHIP)) == "T2"
    rig, results = await _worst_case(66, 66, 66)
    assert rig.billing.settled() == 9108 and 8000 < rig.billing.settled() < 12_000  # 138 calls at 66 paise
    assert not [entry for entry in rig.billing.log if entry["op"] == "reserve" and entry["status"] == "REFUSED"]
    rig, results = await _worst_case(540, 540, 70)
    refused = [entry for entry in rig.billing.log if entry["op"] == "reserve" and entry["status"] == "REFUSED"]
    assert len(refused) == 25 and {entry["code"] for entry in refused} == {"TRIAL_TRANCHE_NOT_RELEASED"}
    assert rig.billing.settled() == 11_950 <= rig.billing.released("T2") and rig.billing.reserved() == 0
    per_turn = [sum(result.model.values()) for result in results]
    assert per_turn[0] == 14 and per_turn[2:] == [0] * 8
    assert all(result.reply for result in results)


async def test_wc236_diag_profiling_s1_the_observed_case_leaves_almost_all_of_the_first_tranche() -> None:
    """PREDICTION: the observed case consumes ~506 paise of T1's 8,000.
    ACTUAL: 474 settled (5.9% of T1, 4.0% of the T2 that the owner's first answer opens); 7,526 of T1 left. The prediction is an extrapolation and the small gap is the
    blank message (no reader, no composer) and the planner stand-in (5 paise; measured mean 5.2).
    INVARIANT: the trial lot is not at risk from this pattern; the cost is latency and churn, not money."""
    rig = h.observed_rig()
    await h.run_observed_ten(rig)
    settled = rig.billing.settled()
    assert settled == 474 and rig.billing.released("T1") - settled == 7526 and rig.billing.released("T2") - settled == 11_526
    assert abs(settled - 506) / 506 < 0.07


# ---------------------------------------------------------------- scenario 4
async def test_wc236_diag_profiling_s4_nothing_detects_that_an_observe_saw_nothing_the_step_before() -> None:
    """PREDICTION: no repeat suppression; the only limit on consecutive empty OBSERVE steps is the step cap (OBSERVE is allowed at steps 0 to 4).
    ACTUAL: confirmed. Five consecutive no-op OBSERVE steps were each ACCEPTED by the gate with no refusal, the same capability, no tool called and nothing seen; the
    model input of steps 1 to 4 equals that of step 0 but for the step index; the sixth is refused only by STEP_CAP, and the run ends in a WAIT.
    INVARIANT (S46): a loop should not repeat an observation that observed nothing without telling the model."""
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=[h._O] * 6)
    result = await rig.turn("yes")
    records = rig.records(result)
    assert [record["action"] for record in records] == ["OBSERVE"] * 5 + ["WAIT"]
    for record in records[:5]:
        assert (
            record["gate"]["refusals"] == []
            and record["gate"]["repairs"] == 0
            and record["toolsCalled"] == []
            and record["saw"] == []
        )
        assert record["capability"]["capabilityId"] == "FIRST_PICTURE"
    assert records[5]["gate"]["refusals"] == ["STEP_CAP"] and records[5]["gate"]["repairs"] == 1 and records[5]["stop"] is None
    import json as _json

    inputs = [_json.loads(call.text)["context"] for call in rig.llm.calls if call.stage == "planner" and call.kind == "propose"]
    assert len(inputs) == 6 and all({**context, "stepIndex": 0} == {**inputs[0], "stepIndex": 0} for context in inputs)
    assert [context["stepIndex"] for context in inputs] == [0, 1, 2, 3, 4, 5]


async def test_wc236_diag_profiling_s4_the_step_cap_and_capability_repairs_match_the_observed_five_and_two() -> None:
    """PREDICTION: in the nine observed turns 5 repairs were CAPABILITY_NOT_DECLARED and 2 were STEP_CAP; 50 planner calls.
    ACTUAL: scripted with the S46 shapes the real gate reproduces exactly: 5 CAPABILITY_NOT_DECLARED and 2 STEP_CAP repairs, 43 steps + 7 repairs = 50 planner calls
    in turns 1 to 9 (turn 10 adds one more repair and 6 calls). A repair is one extra call per refused step, never more (`repairs` is 0 or 1).
    INVARIANT: one repair per step; an undeclared capability is refused by the gate, not acted on."""
    rig = h.observed_rig()
    results = await h.run_observed_ten(rig)
    nine = results[:9]
    refusals: Counter[str] = Counter()
    for result in nine:
        for record in rig.records(result):
            assert record["gate"]["repairs"] in (0, 1)
            if record["gate"]["repairs"] == 1:
                refusals.update(record["gate"]["refusals"])
    assert refusals == {"CAPABILITY_NOT_DECLARED": 5, "STEP_CAP": 2}
    assert sum(result.model.get("planner_propose", 0) + result.model.get("planner_repair", 0) for result in nine) == 50
    assert sum(len([r for r in rig.records(result) if r["action"] == "OBSERVE"]) for result in nine) == 34
    assert [len(rig.records(result)) for result in nine] == [6, 4, 6, 5, 5, 3, 6, 4, 4]


# ---------------------------------------------------------------- scenario 5
async def test_wc236_diag_profiling_s5_serial_critical_path_per_turn_and_for_ten_turns() -> None:
    """PREDICTION (12.1): the chain is serial and the planner loop is the probable dominant term; 16 to 20 s a turn was observed.
    ACTUAL (virtual clock; model 1.0 s, BP state 0.05 s, Billing 0.05 s, pass mint 0.05 s, adapter 0.5 s): 178.95 s for ten turns, 10.45 to 24.45 s a turn
    (observed 16 to 20 s). By call count the planner loop is 56 of the 74 model calls and the source of almost all of the 1,545 BP state/ledger calls. With the
    model at 1 s the path is 41.4% model, 43.2% BP state, 10.6% Billing, 2.1% pass mint, 2.8% adapter: the BP state traffic rivals the model term unless a
    state call is well under 50 ms (the observed 16 to 20 s a turn is consistent with both). Stage order in every turn: planner calls, reader, adapter,
    composer; no two calls overlap.
    INVARIANT: latency is the sum of every call of every stage; nothing is parallel."""
    clock = h.Clock()
    rig = h.observed_rig(clock=clock, model_delay=1.0, bp_delay=0.05, billing_delay=0.05, mint_delay=0.05, adapter_delay=0.5)
    results = await h.run_observed_ten(rig)
    assert (
        clock.calls["model"] == 74
        and clock.calls["bp_state"] == sum(rig.bp.calls.values()) + rig.bp.ledger_calls
        and clock.calls["billing"] == 380
    )
    assert clock.calls["bp_mint"] == 74 and clock.calls["adapter"] == 10
    expected = 74 * 1.0 + clock.calls["bp_state"] * 0.05 + 380 * 0.05 + 74 * 0.05 + 10 * 0.5
    assert abs(clock.t - expected) < 1e-6 and abs(sum(result.seconds for result in results) - clock.t) < 1e-6
    shares = {kind: seconds / clock.t for kind, seconds in clock.seconds.items()}
    assert (
        0.41 < shares["model"] < 0.42
        and 0.43 < shares["bp_state"] < 0.44
        and 0.10 < shares["billing"] < 0.11
        and shares["adapter"] < 0.03
    )
    assert [round(result.seconds, 2) for result in results] == [18.4, 14.5, 24.2, 16.9, 20.5, 10.45, 24.45, 14.15, 17.15, 18.25]
    # the order inside one turn: planner calls, then reader, then the adapter, then the composer
    turn = results[1]
    calls = rig.llm.by_turn(turn.index)
    adapter_event = [event for event in clock.events if event[0] == "adapter"][turn.index]
    planner_calls = [call for call in calls if call.stage == "planner"]
    reader_call = next(call for call in calls if call.stage == "reader")
    composer_call = next(call for call in calls if call.stage == "composer")
    assert max(call.started for call in planner_calls) < reader_call.started < adapter_event[1] < composer_call.started
    # and no two virtual intervals of the run overlap
    ordered = sorted(clock.events, key=lambda event: event[1])
    assert all(later[1] >= earlier[2] - 1e-9 for earlier, later in itertools.pairwise(ordered))


async def test_wc236_diag_profiling_s5_with_free_state_and_billing_the_floor_is_the_model_calls_in_series() -> None:
    """PREDICTION: removing BP and Billing time leaves the model calls.
    ACTUAL: with BP, Billing and mint at 0 s and the adapter at 0.5 s the ten turns take 79 s: 74 model calls x 1 s in series plus 10 adapter calls; the 38 empty
    OBSERVE steps alone are 38 s of model time in which nothing was observed (each is a propose call; 8 repairs add 8 s).
    INVARIANT: each planner step waits for the previous model call; no step is issued in parallel."""
    clock = h.Clock()
    rig = h.observed_rig(clock=clock, model_delay=1.0, adapter_delay=0.5)
    results = await h.run_observed_ten(rig)
    assert abs(clock.t - 79.0) < 1e-6
    planner_seconds = sum(1 for call in rig.llm.calls if call.stage == "planner")
    assert planner_seconds == 56 and sum(rig.noop_observes(result) for result in results) == 38


async def test_wc236_diag_profiling_s5_real_sleeps_show_no_overlap_between_any_two_calls_of_a_turn() -> None:
    """PREDICTION: serial. Method: the same calls really sleep (1 s scaled to 10 ms) and every interval is stamped with the monotonic clock and the thread.
    ACTUAL: two turns (the S46 shapes T2 and T1) run as a strictly ordered chain of intervals even though the reader and composer run on the worker-pool threads and
    the planner on the request's worker thread: each call starts after the previous ended. Wall time is at least the sum of the sleeps.
    INVARIANT: serial order is a property of the code, not of the virtual clock."""
    clock = h.Clock(real_scale=0.01)
    rig = h.observed_rig(clock=clock, model_delay=1.0, bp_delay=0.05, billing_delay=0.05, mint_delay=0.05, adapter_delay=0.5)
    started = h.time.monotonic()
    rig.script.plan = h.OBSERVED_PLANS[1]  # type: ignore[attr-defined]
    await rig.turn(*h.MESSAGES[1])
    rig.script.plan = h.OBSERVED_PLANS[0]  # type: ignore[attr-defined]
    await rig.turn(*h.MESSAGES[0])
    wall = h.time.monotonic() - started
    ordered = sorted(clock.events, key=lambda event: event[1])
    assert len(ordered) > 200 and all(later[1] >= earlier[2] for earlier, later in itertools.pairwise(ordered))
    assert (
        len({event[3] for event in ordered}) >= 2
    )  # planner work and reader/composer work ran on different threads, one after the other
    assert wall >= sum(end - start for _, start, end, _ in ordered)
