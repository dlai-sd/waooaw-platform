# Architecture-Asset: as-implemented-reference-architecture.md#12.1 | finding F4 | story S2 | characterisation: convert to desired-behaviour assertions when the story lands
"""WC-236 diagnostic batch 4, scenario 3: do planner decisions and previous outcomes MEANINGFULLY INFLUENCE the next professional action?

The Founder's question is answered by ablation and capture, never by counting calls. For each model stage (planner, reader, composer) and the deterministic adapter
the tests capture the exact input, vary what that stage saw or said, and compare what the next stage received and what the owner reads. The interpretation rule:
a step is meaningful only if its output or observation changes a later decision, the reply, or stored understanding.
See test_wc236_diag_profiling_harness.py for what is real and what is substituted (the model answers are scripted; which ANSWERS a real model gives is not
exercised, only what the code lets each answer change).
"""

from __future__ import annotations

import ast
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import test_wc236_diag_profiling_harness as h
from trial_planner_runtime import PlannerStateUnavailable
from trial_ports import ObservationResult, ObservedFact
from trial_replay import InMemoryObservationPort

ROOT = h.ROOT
MSGS = [("yes", "en"), ("We are in Pune", "en"), ("We sell cakes to families", "en"), ("skip", "en"), ("no", "en")]
SITE = "https://cafe.example/"
REVIEWS = ObservationResult(facts=(ObservedFact("review_count", 42, "google.public", "2027-01-01", "obs:rc1"),))
OTHER_REVIEWS = ObservationResult(
    facts=(
        ObservedFact("review_count", 7, "google.public", "2027-01-01", "obs:rc2"),
        ObservedFact("rating", 4.1, "google.public", "2027-01-01", "obs:rt2"),
    )
)
BLOCKED = ObservationResult(refused="BLOCKED", reason="ROBOTS")


async def play(rig: h.Rig, messages: list[tuple[str, str]] = MSGS, **kwargs: object) -> list[h.TurnResult]:
    return [await rig.turn(text, language, **kwargs) for text, language in messages]  # type: ignore[arg-type]


def planner_inputs(rig: h.Rig, turn: int) -> list[tuple[str, dict, list[str]]]:
    calls = [call for call in rig.llm.by_turn(turn, "planner")]
    return [(call.kind, json.loads(call.text)["context"], json.loads(call.text)["refused"]) for call in calls]


# ------------------------------------------------------------ 3a: what the planner's model receives about the previous step
async def test_wc236_diag_profiling_s3a_the_planner_model_input_has_no_trace_of_the_previous_step() -> None:
    """PREDICTION (S46 section 3): the model input carries declaration lists, the snapshot and the step index, and no outcome of the previous step.
    ACTUAL: confirmed by capture. Across five consecutive OBSERVE steps the eight input keys are the same and every value is the same except `stepIndex`; the only
    channel back from step k-1 to step k is the gate's refusal reasons on a REPAIR call (`refused`), which say why a proposal was refused, never what a step saw.
    INVARIANT: a replanning loop must feed the outcome of what it did back to the planner."""
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=[("OBS", None), ("GHOST", "OBS"), h._O, h._O, h._O, ("OBS", "WAIT")])
    await rig.turn("yes")
    inputs = planner_inputs(rig, 0)
    assert len(inputs) == 8  # 6 proposals + 2 repairs
    keys = {frozenset(context) for _, context, _ in inputs}
    assert keys == {
        frozenset({"actions", "asks", "capabilities", "relationshipId", "runId", "satisfied", "stepIndex", "targets"})
    }
    assert all({**context, "stepIndex": 0} == {**inputs[0][1], "stepIndex": 0} for _, context, _ in inputs)
    assert [context["stepIndex"] for kind, context, _ in inputs if kind == "propose"] == [0, 1, 2, 3, 4, 5]
    repairs = [(context["stepIndex"], refused) for kind, context, refused in inputs if kind == "repair"]
    assert repairs == [(1, ["CAPABILITY_NOT_DECLARED"]), (5, ["STEP_CAP"])]
    assert not any(refused for kind, _, refused in inputs if kind == "propose")


async def test_wc236_diag_profiling_s3a_a_different_observation_in_step_k_does_not_change_the_model_input_of_step_k_plus_1() -> (
    None
):
    """PREDICTION: the outcome of the previous step is not in the next step's input, so a scripted change of that outcome changes nothing the model sees.
    ACTUAL: confirmed with a REAL observation. Step 0 reads the registered site (facts A, facts B with two facts, or a refusal) and step 1's input is byte-identical in all
    three runs; the read target is still offered as a target in step 1 (the model is never told it was read) and nothing of the facts or the refusal appears.
    The observations themselves differed (the records show different `saw`).
    INVARIANT: same as 3a above; here proved with a non-empty observation, the case where OBSERVE is not a no-op."""
    step_one_inputs = set()
    saw = []
    for outcome in (REVIEWS, OTHER_REVIEWS, BLOCKED):
        rig = h.Rig(observation=InMemoryObservationPort({SITE: outcome}))
        rig.seed({"site": SITE})
        rig.llm.planner = h.PlannerScript(plan=[("OBS", None)])
        await rig.turn(
            "hello", advance=False
        )  # the agent's declared context (the site as a target) is stored by this turn's after_turn
        rig.llm.planner = h.PlannerScript(plan=[(f"TARGET:{SITE}", None), h._O, ("ASK", None)])
        result = await rig.turn("hello again", advance=False)
        records = rig.records(result)
        assert [record["action"] for record in records] == ["OBSERVE", "OBSERVE", "ASK"]
        assert records[0]["toolsCalled"]  # step 0 really read the site (or was refused)
        saw.append([entry["evidenceRef"] for entry in records[0]["saw"]])
        step_one = next(call for call in rig.llm.by_turn(result.index, "planner") if call.step_index == 1)
        context = json.loads(step_one.text)["context"]
        assert context["targets"] == [SITE]  # the site that was just read is offered again
        assert not any(word in step_one.text for word in ("review", "42", "ROBOTS", "rating", "obs:"))
        step_one_inputs.add(json.dumps({**context, "runId": "-"}, sort_keys=True))  # the run id differs per run by construction
    assert saw == [["obs:rc1"], ["obs:rc2", "obs:rt2"], []]  # the three observations really differed
    assert len(step_one_inputs) == 1


async def test_wc236_diag_profiling_s3a_on_the_first_turn_the_planner_is_offered_nothing_to_observe_even_with_a_registered_site() -> (
    None
):
    """PREDICTION: the planner can observe only targets the agent declared on an earlier turn (StateContextPort reads the stored `planner_context`).
    ACTUAL: on the first message the stored context is empty: asks [], targets [], satisfied [] although the site was registered (refs present); only from the second
    message is the site a target. So on the first reply an OBSERVE can only be the no-op, and the first reply can never be informed by an observation.
    INVARIANT: the planner's first wake has nothing to decide between."""
    rig = h.Rig(observation=InMemoryObservationPort({SITE: REVIEWS}))
    rig.seed({"site": SITE})
    rig.llm.planner = h.PlannerScript(plan=[("OBS", None)])
    first = await rig.turn("hello", advance=False)
    first_context = planner_inputs(rig, first.index)[0][1]
    assert first_context["asks"] == [] and first_context["targets"] == [] and first_context["satisfied"] == []
    assert rig.adapter_calls[0]["planner"]["refs"] == {"site": SITE}
    second = await rig.turn("hello again", advance=False)
    second_context = planner_inputs(rig, second.index)[0][1]
    assert second_context["targets"] == [SITE] and second_context["asks"]


# ------------------------------------------------------------ 3b: the planner's action and its ASK text versus the reply
async def test_wc236_diag_profiling_s3b_the_owner_reads_the_adapters_question_whatever_the_planner_chose() -> None:
    """PREDICTION (trial-route trace section 4): the planner's ASK is not an input to the adapter's choice; they disagreed 5 of 5 times in S46.
    ACTUAL: five planner behaviours (the S46 replay, ASK of a different offered question, WAIT only, OBSERVE only to the cap, the well-behaved ask-and-stop) give the
    same five replies word for word. When the planner asked, the adapter's `nextQuestion` was a different ask every time (5 of 5 in the replay), and the reply is
    the adapter's. The planner's ASK text/card (`owner_lines`, `ask_card`) is discarded by the hook: `_enrich` reads only `result.facts` and `result.stop_reason`.
    INVARIANT: two selectors of the next question exist and only one is obeyed."""
    configs = {
        "replay": lambda: h.PlannerScript(plan=h.OBSERVED_PLANS[1]),
        "ask_other": lambda: h.PlannerScript(ask_pick="ask_fee", plan=[("ASK", None)]),
        "wait": lambda: h.PlannerScript(plan=[("WAIT", None)]),
        "observe_only": lambda: h.PlannerScript(plan=[h._O] * 5 + [("OBS", "OBS")]),
        "well_behaved": lambda: h.well_behaved,
    }
    replies: dict[str, list[str | None]] = {}
    disagreements = agreements = 0
    for name, make in configs.items():
        rig = h.Rig()
        rig.llm.planner = make()
        results = await play(rig)
        replies[name] = [result.reply for result in results]
        for result in results:
            planner_asked = [record["asked"]["askId"] for record in rig.records(result) if record.get("asked")]
            adapter_asked = (rig.adapter_record(result) or {}).get("asked")
            if planner_asked and adapter_asked:
                if planner_asked[0] == adapter_asked["askId"]:
                    agreements += 1
                else:
                    disagreements += 1
    assert all(reply == replies["replay"] for reply in replies.values())
    assert disagreements >= 5 and disagreements > agreements
    source = (h.ROOT / "src/professional-runtime/trial_induction_planner.py").read_text(encoding="utf-8")
    enrich = next(node for node in ast.walk(ast.parse(source)) if isinstance(node, ast.FunctionDef) and node.name == "_enrich")
    used = {
        node.attr
        for node in ast.walk(enrich)
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "result"
    }
    assert used == {
        "facts",
        "stop_reason",
    }  # ask_card, owner_lines, escalations, proposals, records and strip states of a run are never read


async def test_wc236_diag_profiling_s3b_a_model_that_raises_a_planner_that_is_stopped_and_a_planner_that_waits_all_leave_the_reply_unchanged() -> (
    None
):
    """PREDICTION: a hook that fails never blocks the reply (WC220); a planner stop ends only the planner's own run.
    ACTUAL: (i) the planner model raising: the run raises, `_enrich` swallows it, reply identical, reader and composer still run; (ii) the kill switch flipping after the
    hook's own stop check: the run records WAIT with stop KILL_SWITCH, `plannerStop` reaches the adapter payload and nothing in the adapter reads it, so the reply is
    identical and reader and composer still run. The only planner stop that ends the turn is the one BEFORE the turn (test below).
    INVARIANT: the reply does not depend on the planner's outcome."""
    base_rig = h.Rig()
    base_rig.llm.planner = h.PlannerScript(plan=h.OBSERVED_PLANS[1])
    base = [result.reply for result in await play(base_rig)]
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=h.OBSERVED_PLANS[1])
    rig.llm.raise_on = {"planner": RuntimeError("model down")}
    results = await play(rig)
    assert [result.reply for result in results] == base
    assert all(
        result.model["reader"] == 1 and result.model["composer"] == 1 and result.model["planner_propose"] == 1
        for result in results
    )
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=h.OBSERVED_PLANS[1])
    rig.bp.held_after_skill_calls = 4
    stopped = await rig.turn("yes")
    assert stopped.reply == base[0] and [record["action"] for record in rig.records(stopped)] == ["WAIT"]
    assert (
        rig.records(stopped)[0]["stop"] == {"reason": "KILL_SWITCH"}
        and rig.adapter_calls[0]["planner"]["plannerStop"] == "KILL_SWITCH"
    )
    assert stopped.model == {"reader": 1, "composer": 1}
    assert "plannerStop" not in (ROOT / "src/digital-marketing-agent/digital_marketing/operation.py").read_text(encoding="utf-8")


async def test_wc236_diag_profiling_s3b_when_the_planner_hook_cannot_run_the_reply_changes_wording_and_the_three_model_stages_vanish_together() -> (
    None
):
    """PREDICTION: a failing `before_turn` sets the hook to None: the delivered turn runs. The planner hook, not the planner model, switches the adapter's wording mode.
    ACTUAL: (i) a failing state read in `before_turn` (FACT_GET): no planner, reader or composer call, no `plannerContext`, a different wording for all five messages
    (the adapter's own question text, no ask card). (ii) a failing kill-switch read (SKILL_HELD) is read as STOP_UNKNOWN and ENDS the turn: the owner reads
    'I have paused here...' and the adapter is never called; the next message, with the read healthy, is a normal turn. (iii) with no hook at all the replies are those
    of (i). Versus a working planner of any behaviour, 5 of 5 replies differ: the planner HOOK (deterministic code) matters; the planner MODEL's decisions do not.
    INVARIANT: fail-closed on an unreadable stop signal; but one transient state read ends a customer's turn with a 'paused' line."""
    base_rig = h.Rig()
    base = [result.reply for result in await play(base_rig)]
    bare = h.Rig()
    delivered = [result.reply for result in await play(bare, hook=None)]
    assert (
        len(set(delivered) & set(base)) == 0
        and bare.llm.calls == []
        and all("plannerContext" not in call and "planner" not in call for call in bare.adapter_calls)
    )
    failing = h.Rig()
    failing.bp.fail = {"FACT_GET": PlannerStateUnavailable("BP down")}
    results = await play(failing)
    assert [result.reply for result in results] == delivered and failing.llm.calls == [] and len(failing.adapter_calls) == 5
    held = h.Rig()
    held.bp.fail = {"SKILL_HELD": PlannerStateUnavailable("BP down")}
    paused = await held.turn("yes")
    assert (
        paused.reply == "I have paused here. Nothing more will happen until we start again."
        and held.adapter_calls == []
        and paused.handle.kinds() == ["response.delta", "execution.completed"]
    )
    held.bp.fail = {}
    recovered = await held.turn("yes")
    assert recovered.reply and recovered.reply.startswith("This is your Trial.") and len(held.adapter_calls) == 1


# ------------------------------------------------------------ 3b positive control: the only paths from the planner into the reply
async def test_wc236_diag_profiling_s3b_the_planner_reaches_the_reply_only_through_an_observation_with_a_target() -> None:
    """PREDICTION: OBSERVE of an offered target reads facts; the first-turn line speaks about an observed fact when the owner has not yet answered (answeredTurns 0).
    ACTUAL: (i) a read that returns a review count before an answer is said first: 'I looked at our public Google page before saying hello: we have 42 reviews so far',
    and the fact reaches the adapter as `observedFacts`; (ii) a refused read (robots) sets `addressChecks` in the adapter payload and persists `address_checks`; the
    reply in this state is unchanged; (iii) no target read: nothing. No shipped domain pack declares `factPieces`, so an observed fact is never routed onto a piece.
    INVARIANT: the planner is decisive only through OBSERVE with a target, and only for one sentence on an unanswered first contact."""
    outcomes = {}
    for label, result in (("facts", REVIEWS), ("blocked", BLOCKED), ("none", None)):
        rig = h.Rig(observation=InMemoryObservationPort({SITE: result} if result else {}))
        rig.seed({"site": SITE})
        rig.llm.planner = h.PlannerScript(plan=[("OBS", None)])
        await rig.turn("hello", advance=False)
        rig.llm.planner = h.PlannerScript(plan=[(f"TARGET:{SITE}", None), ("ASK", None)])
        turn = await rig.turn("hello again", advance=False)
        outcomes[label] = (rig, turn)
    rig, turn = outcomes["facts"]
    assert turn.reply and turn.reply.startswith(
        "I looked at our public Google page before saying hello: we have 42 reviews so far."
    )
    assert rig.adapter_calls[1]["planner"]["observedFacts"][0]["key"] == "review_count"
    plain = outcomes["none"][1].reply
    assert (
        plain and plain.startswith("This is your Trial.") and turn.reply.endswith(plain)
    )  # the whole of the difference is the one added sentence
    rig, turn = outcomes["blocked"]
    assert (
        rig.adapter_calls[1]["planner"]["addressChecks"] == [{"pieceId": "site", "address": SITE, "status": "NOT_READABLE"}]
        and turn.reply == plain
    )
    assert "address_checks" in rig.bp.facts[h.RELATIONSHIP]
    packs = "".join(
        path.read_text(encoding="utf-8")
        for path in (ROOT / "src/digital-marketing-agent/contracts/domain-packs").glob("*.induction.v1.json")
    )
    assert packs and "factPieces" not in packs


# ------------------------------------------------------------ 3c: persistence
async def test_wc236_diag_profiling_s3c_the_planner_writes_no_fact_the_adapter_or_the_hook_reads_next_turn() -> None:
    """PREDICTION: the planner's output persists into state the next turn reads (facts, goals).
    ACTUAL: DISPROVED for the profiling turn. Inside the planner run the store sees only TURN_GET / TURN_APPEND (the trajectory record per step); not one FACT_PUT.
    Every fact written in a turn comes from the hook (`trial_events`, `last_ask`, `ask_count:*`, `planner_context`) and is derived from the ADAPTER's turn. The facts
    a read turn leaves are identical across the replay, the well-behaved and the wait-only planner (only event timestamps differ). With a target, the planner writes
    `observed:*`, `source_state:*`, `address_checks`; the next turn reads back only `address_checks` (and the hook's own keys): `observed:*` and `source_state:*` are
    never read by the hook.
    INVARIANT: stored understanding is not consumed understanding."""
    final: dict[str, dict] = {}
    for name, planner in (
        ("replay", h.PlannerScript(plan=h.OBSERVED_PLANS[1])),
        ("well", h.well_behaved),
        ("wait", h.PlannerScript(plan=[("WAIT", None)])),
    ):
        rig = h.Rig()
        rig.llm.planner = planner
        await play(rig)
        for start, end in rig.planner_spans:
            assert {op for op, _ in rig.bp.log[start:end]} <= {"TURN_GET", "TURN_APPEND", "SKILL_HELD", "FACT_GET"}
        facts = json.loads(json.dumps(rig.bp.facts[h.RELATIONSHIP]))
        facts["trial_events"] = [event["kind"] for event in facts["trial_events"]]
        final[name] = facts
        put = {key for op, key in rig.bp.log if op == "FACT_PUT"}
        assert {key for key in put if not key.startswith(("ask_count:", "ask_declined:"))} <= {
            "trial_events",
            "last_ask",
            "planner_context",
            "declined_asks",
            "findings_confirmed",
        }
    assert final["replay"] == final["well"] == final["wait"]
    rig = h.Rig(observation=InMemoryObservationPort({SITE: BLOCKED}))
    rig.seed({"site": SITE})
    rig.llm.planner = h.PlannerScript(plan=[("OBS", None)])
    await rig.turn("hello", advance=False)
    rig.llm.planner = h.PlannerScript(plan=[(f"TARGET:{SITE}", None), ("ASK", None)])
    await rig.turn("hello again", advance=False)
    written = {key for _, key in [entry for entry in rig.bp.log if entry[0] == "FACT_PUT"]}
    assert {"address_checks", "source_state:site"} <= written
    mark = len(rig.bp.log)
    rig.llm.planner = h.PlannerScript(plan=[("WAIT", None)])
    await rig.turn("third", advance=False)
    read_next = {key for op, key in rig.bp.log[mark:] if op == "FACT_GET"}
    assert "address_checks" in read_next and not {
        key for key in read_next if key.startswith(("observed:", "source_state:", "derived:"))
    }


async def test_wc236_diag_profiling_s3c_what_changes_the_adapters_next_question_is_the_owners_words_and_the_hooks_memory_not_the_planner() -> (
    None
):
    """PREDICTION: profile piece selection depends on the piece states the adapter itself declared, the asks the hook marked declined, and the refs; not the planner.
    ACTUAL: after 'yes' (adapter asks `ask_who`) the owner's 'skip' makes the HOOK store `ask_declined:ask_who`; the next payload carries `declinedAsks` ['ask_who'] and
    the adapter asks something else. This holds identically under the replay planner and the well-behaved planner. The piece states the next turn receives are the ones
    the adapter returned (through the Business Platform round trip), the question is the adapter's `planner_question`.
    INVARIANT: the inputs that steer the next turn are written by deterministic code from the adapter's output."""
    asked: dict[str, list[str]] = {}
    for name, planner in (("replay", h.PlannerScript(plan=h.OBSERVED_PLANS[1])), ("well", h.well_behaved)):
        rig = h.Rig()
        rig.llm.planner = planner
        first = await rig.turn("yes")
        second = await rig.turn("skip")
        asked[name] = [(rig.adapter_record(first) or {})["asked"]["askId"], (rig.adapter_record(second) or {})["asked"]["askId"]]
        assert rig.adapter_calls[1]["planner"]["declinedAsks"] == [asked[name][0]]
        assert asked[name][1] != asked[name][0]
        assert (
            rig.adapter_calls[1]["pieceStates"] == first.turn["pieceStates"]
        )  # the states the agent declared come back unchanged
    assert asked["replay"] == asked["well"]


async def test_wc236_diag_profiling_s3c_observation_failed_is_derived_from_missing_references_not_from_a_failed_observation() -> (
    None
):
    """PREDICTION: a previous outcome (an observation that failed) changes the adapter's next question; that is the one previous-outcome input the adapter reads.
    ACTUAL: the list `observationFailed` is `toObserve` (stored from the agent's own last turn) minus the registered references: a piece with no registered address is
    reported as a failed observation although NO observation was ever tried (no `observe.read` in any record; the planner's OBSERVE steps have no target). From the
    second message 11 publicly checkable pieces are listed, and the adapter therefore turns them into asks. With a registered site the piece `site` is not listed but
    a target offered instead. So the adapter's use of 'what failed' is an inference from configuration, not a record of an outcome.
    INVARIANT: an outcome recorded as a failure should come from a failed attempt."""
    rig = h.observed_rig()
    rig.script.plan = h.OBSERVED_PLANS[1]  # type: ignore[attr-defined]
    await rig.turn("yes")
    await rig.turn("We are in Pune")
    assert rig.adapter_calls[0]["planner"]["observationFailed"] == []
    failed = rig.adapter_calls[1]["planner"]["observationFailed"]
    assert sorted(failed) == sorted(["where", "serv", "near", "ig", "fb", "yt", "google", "site", "wa", "praise", "trk"])
    assert rig.adapter_calls[1]["planner"]["refs"] == {}
    assert all(not record["toolsCalled"] for turn in rig.turns for record in rig.records(turn))  # nothing was ever read
    registered = h.Rig()
    registered.seed({"site": SITE})
    registered.llm.planner = h.PlannerScript(plan=[("OBS", None)])
    await registered.turn("yes")
    await registered.turn("We are in Pune")
    assert (
        "site" not in registered.adapter_calls[1]["planner"]["observationFailed"]
        and len(registered.adapter_calls[1]["planner"]["observationFailed"]) == 10
    )


# ------------------------------------------------------------ 3d: the reader
async def test_wc236_diag_profiling_s3d_the_reader_output_is_decisive_for_what_is_placed_and_advisory_for_the_next_piece() -> (
    None
):
    """PREDICTION: the reader's facts and next-piece hint reach the adapter (`readerResult`, `preferredPieceId`); the adapter's closed reader checks them and its rules
    are the fallback.
    ACTUAL: on 'We sell cakes to families' (after 'yes' and 'We are in Pune'): a capable reader places `serv` = cakes and `who` = families; NO reader (a non-JSON
    answer, or a wrong shape) leaves the adapter to read the words by rules and the whole sentence lands on the asked piece `who`; a reader that finds nothing is
    TRUSTED on a message of more than three words and places nothing (the answer is lost, `who` asked again); a reader that only prefers `fee` reaches the adapter
    as `preferredPieceId` but the pending question is kept. Readers change the piece states and the reply, so the reader is decisive for stored understanding
    (for better and for worse); its next-piece preference is advisory.
    INVARIANT: the model's reading is checked (sanitise_reading, the adapter's quote check) but not overruled when it says 'nothing here fits'."""
    variants = {
        "capable": h.ScriptedLlm.competent_reader,
        "none": lambda payload: None,
        "wrong_shape": lambda payload: {"facts": "x"},
        "nothing_fits": h.ScriptedLlm.quiet_reader,
        "prefer_fee": lambda payload: {"schemaVersion": "1.0", "facts": [], "nextPieceId": "fee"},
    }
    seen = {}
    for name, reader in variants.items():
        rig = h.Rig()
        rig.llm.reader = reader
        results = await play(rig, MSGS[:3])
        call = rig.adapter_calls[2]
        states = results[2].turn["pieceStates"]
        seen[name] = {
            "reader_result": "readerResult" in call,
            "facts": len(call.get("readerResult", {}).get("facts", [])),
            "preferred": call.get("preferredPieceId"),
            "serv": states["serv"]["value"],
            "who": (states["who"]["state"], states["who"]["value"]),
            "asked": rig.adapter_record(results[2])["asked"]["askId"],
            "reply": results[2].reply,
        }
    assert (
        seen["capable"]["facts"] == 2
        and seen["capable"]["serv"] == "cakes"
        and seen["capable"]["who"] == ("CONFIRMED", "families")
    )
    for name in ("none", "wrong_shape"):
        assert (
            not seen[name]["reader_result"]
            and seen[name]["serv"] is None
            and seen[name]["who"] == ("CONFIRMED", "We sell cakes to families")
        )
    assert seen["none"] == seen["wrong_shape"]
    assert (
        seen["nothing_fits"]["reader_result"]
        and seen["nothing_fits"]["facts"] == 0
        and seen["nothing_fits"]["serv"] is None
        and seen["nothing_fits"]["asked"] == "ask_who"
    )
    assert seen["prefer_fee"]["preferred"] == "fee" and seen["prefer_fee"]["asked"] == "ask_who" == seen["nothing_fits"]["asked"]
    assert len({value["reply"] for value in seen.values()}) >= 3  # the reader changes the owner-visible reply


async def test_wc236_diag_profiling_s3d_the_reader_sees_what_the_adapter_declared_and_nothing_the_planner_said() -> None:
    """PREDICTION: the reader's input is the owner's message, the pointed piece, the open question, the piece states, what is known and the piece catalogue.
    ACTUAL: the seven keys are exactly those; the piece states and known values in turn k are the ones the adapter returned in turn k-1 (through BP); a planner that
    observes, asks, waits or raises changes not one byte of the reader input.
    INVARIANT: the reader stage is informed by the previous adapter turn, not by the previous planner outcome."""
    inputs = []
    for planner in (h.PlannerScript(plan=h.OBSERVED_PLANS[1]), h.well_behaved, h.PlannerScript(plan=[("WAIT", None)])):
        rig = h.Rig()
        rig.llm.planner = planner
        await play(rig, MSGS[:3])
        inputs.append([call.text for call in rig.llm.calls if call.stage == "reader"])
    assert inputs[0] == inputs[1] == inputs[2]
    payload = json.loads(inputs[0][2])
    assert set(payload) == {"message", "language", "pointedPieceId", "openQuestion", "pieceStates", "known", "pieces"}
    assert (
        payload["pieceStates"]["where"] == "TOLD" and payload["known"]["where"] == "Pune"
    )  # turn 2's input holds turn 1's result


# ------------------------------------------------------------ 3e: the composer
async def test_wc236_diag_profiling_s3e_the_composer_sees_only_the_adapters_draft_and_states_and_can_replace_the_question() -> (
    None
):
    """PREDICTION: the composer sees the draft, the owner's words and the piece states; the closed checks refuse a link, a credential ask, a lost question mark, an
    empty or long reply and a promise or personal-data phrase; anything else replaces the draft.
    ACTUAL: input keys {draftReply, language, ownerMessage, pieceStates}, identical under every planner behaviour (nothing of the planner or the reader but what the
    adapter made of it). A pass-through reply equals the draft (redundant); a rewrite is accepted; a reply asking a DIFFERENT question ('Do you deliver on Sundays?')
    is accepted and becomes the whole reply, while the stored trajectory still records the adapter's ask (the owner answers a question the system did not record);
    a guarantee phrase, a link, a non-JSON answer and an empty reply fall back to the draft. The planner-on drafts end in a full stop, so the 'must still end in a
    question' check never binds on them.
    INVARIANT: the composer is constrained by closed checks on form and safety, not by fidelity to the agent's question."""
    base_rig = h.Rig()
    base = await play(base_rig, MSGS[:3])
    drafts = [result.reply for result in base]
    assert all(draft and not draft.rstrip().endswith("?") for draft in drafts)
    composer_inputs = []
    for planner in (h.PlannerScript(plan=h.OBSERVED_PLANS[1]), h.well_behaved, h.PlannerScript(plan=[("WAIT", None)])):
        rig = h.Rig()
        rig.llm.planner = planner
        await play(rig, MSGS[:3])
        composer_inputs.append([call.text for call in rig.llm.calls if call.stage == "composer"])
    assert composer_inputs[0] == composer_inputs[1] == composer_inputs[2]
    assert set(json.loads(composer_inputs[0][2])) == {"draftReply", "language", "ownerMessage", "pieceStates"}
    outcomes = {}
    for name, composer in {
        "passthrough": lambda payload: {"reply": payload["draftReply"]},
        "rewrite": lambda payload: {"reply": "Thanks for that! " + payload["draftReply"]},
        "different_question": lambda payload: {"reply": "Do you deliver on Sundays?"},
        "guarantee": lambda payload: {"reply": "We guarantee more customers. " + payload["draftReply"]},
        "link": lambda payload: {"reply": "See https://x.example " + payload["draftReply"]},
        "not_json": lambda payload: None,
        "empty": lambda payload: {"reply": ""},
    }.items():
        rig = h.Rig()
        rig.llm.composer = composer
        results = await play(rig, MSGS[:3])
        outcomes[name] = (results[2].reply, (rig.adapter_record(results[2]) or {})["asked"]["askId"])
    assert outcomes["passthrough"][0] == drafts[2]
    assert outcomes["rewrite"][0] == "Thanks for that! " + drafts[2]
    assert outcomes["different_question"][0] == "Do you deliver on Sundays?" and outcomes["different_question"][1] == "ask_why"
    assert all(outcomes[name][0] == drafts[2] for name in ("guarantee", "link", "not_json", "empty"))


# ------------------------------------------------------------ the verdict: how many of the three model stages change what the owner reads
async def test_wc236_diag_profiling_s3_stage_influence_by_ablation_on_five_messages() -> None:
    """PREDICTION: the three model stages are not equally meaningful; the planner is the least.
    ACTUAL (five messages, a capable reader, a rewriting composer as the reference, then each stage removed in turn):
      planner removed (WAIT only)   0 of 5 replies change          -> decorative for the reply (a no-target profiling turn), decisive only via OBSERVE with a target
      reader removed (no reading)   3 of 5 replies change          -> decisive for what is understood and placed (better AND worse than rules: see 3d)
      composer removed              5 of 5 replies change (by the script's rewrite; 0 of 5 with a pass-through composer) -> decisive in permission, redundant when it echoes
      adapter                       authors the draft in 5 of 5 (and is the only selector of the question)
    So per turn one of the three model stages (the reader) changes the owner-visible reply in the scripted scenarios, the composer when it rewrites, the planner never.
    INVARIANT: spend and latency should follow influence; here the stage that never changes the reply takes 56 of 74 calls."""

    def composer(payload: dict) -> dict:
        return {"reply": "Thanks! " + payload["draftReply"]}

    async def replies(**rig_kwargs: object) -> list[str | None]:
        planner = rig_kwargs.pop("planner", None)
        reader = rig_kwargs.pop("reader", None)
        use_composer = rig_kwargs.pop("composer", composer)
        rig = h.Rig(composer=use_composer is not None)
        rig.llm.composer = use_composer or rig.llm.composer
        if planner is not None:
            rig.llm.planner = planner
        if reader is not None:
            rig.llm.reader = reader
        return [result.reply for result in await play(rig)]

    reference = await replies(planner=h.PlannerScript(plan=h.OBSERVED_PLANS[1]))
    planner_removed = await replies(planner=h.PlannerScript(plan=[("WAIT", None)]))
    reader_removed = await replies(planner=h.PlannerScript(plan=h.OBSERVED_PLANS[1]), reader=lambda payload: None)
    composer_removed = await replies(planner=h.PlannerScript(plan=h.OBSERVED_PLANS[1]), composer=None)
    passthrough = await replies(
        planner=h.PlannerScript(plan=h.OBSERVED_PLANS[1]), composer=lambda payload: {"reply": payload["draftReply"]}
    )
    differ = lambda other: sum(1 for a, b in zip(reference, other, strict=False) if a != b)  # noqa: E731
    assert differ(planner_removed) == 0
    assert differ(reader_removed) == 3
    assert differ(composer_removed) == 5
    assert sum(1 for a, b in zip(composer_removed, passthrough, strict=False) if a != b) == 0
