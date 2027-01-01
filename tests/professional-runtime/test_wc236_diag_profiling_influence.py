# Architecture-Asset: as-implemented-reference-architecture.md#12.1 | finding F4 | story S2 | desired behaviour: WC236-R020, R022
"""WC-236 profiling path, scenario 3 (diagnostic batch 4, now asserting the DESIRED behaviour): do planner decisions and previous outcomes meaningfully
influence the next professional action, and does a failing stage degrade visibly and by stage?

The Founder's question is answered by ablation and capture, never by counting calls. For each model stage (planner, reader, composer) and the deterministic adapter
the tests capture the exact input, vary what that stage saw or said, and compare what the next stage received and what the owner reads. A step is meaningful
only if its output or observation changes a later decision, the reply, or stored understanding. The professional skill still owns the methodology: the
planner's ASK is a preference the adapter takes only when that question is still open.
See test_wc236_diag_profiling_harness.py for what is real and what is substituted (the model answers are scripted; which ANSWERS a real model gives is not
exercised, only what the code lets each answer change).
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import test_wc236_diag_profiling_harness as h
from digital_marketing import adapter as dma_adapter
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
INDUCTION_TURN = ("CUSTOMER_PROFILING", "INDUCTION_TURN")


async def play(rig: h.Rig, messages: list[tuple[str, str]] = MSGS, **kwargs: object) -> list[h.TurnResult]:
    return [await rig.turn(text, language, **kwargs) for text, language in messages]  # type: ignore[arg-type]


def planner_inputs(rig: h.Rig, turn: int) -> list[tuple[str, dict, list[str]]]:
    calls = [call for call in rig.llm.by_turn(turn, "planner")]
    return [(call.kind, json.loads(call.text)["context"], json.loads(call.text)["refused"]) for call in calls]


async def registered_site_turns(outcome: ObservationResult, plan: list[tuple[str, str | None]]) -> tuple[h.Rig, h.TurnResult]:
    """A relationship with a registered site: one first message (so the agent's declared context is stored), then a second message run under `plan`."""
    rig = h.Rig(observation=InMemoryObservationPort({SITE: outcome}))
    rig.seed({"site": SITE})
    rig.llm.planner = h.PlannerScript(plan=[("OBS", None)])
    await rig.turn("hello", advance=False)
    rig.llm.planner = h.PlannerScript(plan=plan)
    return rig, await rig.turn("hello again", advance=False)


# ------------------------------------------------------------ 3a (R022): the outcome of a step reaches the next decision
async def test_wc236_r022_the_outcome_of_a_step_reaches_the_next_decision_as_ids_and_counts() -> None:
    rig, result = await registered_site_turns(REVIEWS, [(f"TARGET:{SITE}", None), ("ASK", None)])
    inputs = [context for kind, context, _ in planner_inputs(rig, result.index) if kind == "propose"]
    assert len(inputs) == 2 and "previous" not in inputs[0] and SITE in inputs[0]["targets"]
    previous = inputs[1]["previous"]
    assert previous["action"] == "OBSERVE" and previous["sawFacts"] == ["fct_review_count"] and previous["seenNothing"] is False
    assert inputs[1]["observed"] == [SITE] and SITE not in inputs[1]["targets"]  # what was read is not offered again
    assert "obs:rc1" not in json.dumps(inputs[1])  # ids and counts only: no evidence text, no owner text


async def test_wc236_r022_a_different_observation_in_step_k_changes_the_model_input_of_step_k_plus_1_and_the_reply() -> None:
    step_one_inputs, replies = set(), {}
    for label, outcome in (("reviews", REVIEWS), ("other", OTHER_REVIEWS), ("blocked", BLOCKED)):
        rig, result = await registered_site_turns(outcome, [(f"TARGET:{SITE}", None), ("ASK", None)])
        inputs = [context for kind, context, _ in planner_inputs(rig, result.index) if kind == "propose"]
        step_one_inputs.add(json.dumps({**inputs[1], "runId": "-"}, sort_keys=True))  # the run id differs per run by construction
        replies[label] = result.reply
    assert len(step_one_inputs) == 3  # the same step reads three different sources and is decided on three different inputs
    blocked_previous = json.loads(next(item for item in step_one_inputs if '"seenNothing": true' in item))["previous"]
    assert blocked_previous["sawFacts"] == []  # a read that saw nothing is told to the model as such
    assert "42 review" in replies["reviews"] and "7 review" in replies["other"]  # and the owner's reply follows what was seen


async def test_wc236_r022_on_the_first_turn_the_planner_is_offered_the_registered_site_and_the_first_reply_can_be_informed_by_it() -> (
    None
):
    rig = h.Rig(observation=InMemoryObservationPort({SITE: REVIEWS}))
    rig.seed({"site": SITE})
    rig.llm.planner = h.PlannerScript(plan=[("OBS", None)])
    first = await rig.turn("hello", advance=False)
    first_context = planner_inputs(rig, first.index)[0][1]
    assert first_context["targets"] == [SITE] and first_context["asks"] == []
    assert rig.adapter_calls[0]["planner"]["refs"] == {"site": SITE}
    assert rig.adapter_calls[0]["planner"]["observedFacts"][0]["key"] == "review_count"
    assert first.reply and first.reply.startswith(
        "I looked at our public Google page before saying hello: we have 42 reviews so far."
    )


# ------------------------------------------------------------ 3b (R022): the planner's ASK, observation and stop drive the reply
async def test_wc236_r022_the_planners_ask_reaches_the_agents_question_when_that_question_is_still_open() -> None:
    """The agent keeps the methodology: the planner's ASK is taken only when no question of the agent's own is pending (the reader's preference and a
    pending question keep priority), and only for a question the agent's picture still asks."""
    rig = h.Rig()
    rig.llm.reader = h.ScriptedLlm.competent_reader
    results = await play(rig, MSGS[:3])
    assert all(result.reply for result in results)
    payload = copy.deepcopy(rig.adapter_calls[2])
    offered = [ask["askId"] for ask in results[2].turn["plannerContext"]["asks"]]

    def asked(chosen: str | None) -> str | None:
        planner = {key: value for key, value in payload["planner"].items() if key != "plannerAskId"}
        if chosen is not None:
            planner["plannerAskId"] = chosen
        turn = dma_adapter.OPERATIONS[INDUCTION_TURN](
            {**{k: v for k, v in payload.items() if k != "preferredPieceId"}, "planner": planner}
        )
        return turn["nextQuestion"]["askId"] if turn.get("nextQuestion") else None

    default = asked(None)
    others = [ask for ask in offered if ask != default]
    assert others and asked(others[0]) == others[0]
    assert asked("ask_that_is_not_offered") == default  # a question the picture does not ask is not taken
    router = (ROOT / "src/professional-runtime/trial_induction_planner.py").read_text(encoding="utf-8")
    assert '"plannerAskId"' in router  # the runtime sends the planner's chosen ask; see _drive_reply


async def test_wc236_r022_a_stop_the_planner_meets_while_it_runs_ends_the_turn_like_one_met_before_it() -> None:
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=h.OBSERVED_PLANS[1])
    rig.bp.held_after_skill_calls = 4  # the kill switch flips after the hook's own check
    stopped = await rig.turn("yes")
    assert stopped.reply == "I have paused here. Nothing more will happen until we start again."
    assert rig.adapter_calls == [] and stopped.handle.kinds() == ["response.delta", "execution.completed"]
    assert stopped.model.get("reader", 0) == 0 and stopped.model.get("composer", 0) == 0
    assert rig.records(stopped)[0]["stop"] == {"reason": "KILL_SWITCH"}


async def test_wc236_r022_an_unreadable_source_is_said_to_the_owner_and_the_address_check_is_kept() -> None:
    rig, result = await registered_site_turns(BLOCKED, [(f"TARGET:{SITE}", None), ("ASK", None)])
    assert rig.adapter_calls[1]["planner"]["addressChecks"] == [{"pieceId": "site", "address": SITE, "status": "NOT_READABLE"}]
    assert "address_checks" in rig.bp.facts[h.RELATIONSHIP]
    assert rig.adapter_calls[1]["planner"][
        "ownerLines"
    ]  # what the planner found out about the owner's source is handed to the reply
    assert rig.adapter_calls[1]["planner"]["ownerLines"][0] in (result.reply or "")
    packs = "".join(
        path.read_text(encoding="utf-8")
        for path in (ROOT / "src/digital-marketing-agent/contracts/domain-packs").glob("*.induction.v1.json")
    )
    assert (
        packs and "factPieces" not in packs
    )  # an observed fact still lands on no piece unless a pack says which (the agent's methodology)


# ------------------------------------------------------------ R020: a failing stage degrades visibly, by stage and by cause
async def test_wc236_r020_a_planner_model_that_raises_degrades_the_planner_stage_only_and_says_so() -> None:
    rig = h.Rig()
    rig.llm.planner = h.PlannerScript(plan=h.OBSERVED_PLANS[1])
    rig.llm.raise_on = {"planner": RuntimeError("model down")}
    results = await play(rig)
    assert all(result.reply for result in results)
    assert all(
        result.model["reader"] == 1 and result.model["composer"] == 1 and result.model["planner_propose"] == 1
        for result in results
    )
    for result in results:
        notes = [
            note for note in (rig.adapter_record(result) or {}).get("notes", []) if note.startswith("STAGE_DEGRADED:planner:")
        ]
        assert len(notes) == 1 and notes[0].split(":")[2] in (
            "DEPENDENCY_OUTAGE",
            "ENTITLEMENT_EXHAUSTED",
            "AUTHORITY_REFUSED",
            "UNCERTAINTY",
        )


async def test_wc236_r020_an_unreadable_state_degrades_the_state_stage_and_the_turn_still_answers() -> None:
    failing = h.Rig()
    failing.bp.fail = {"FACT_GET": PlannerStateUnavailable("BP down")}
    results = await play(failing)
    assert all(result.reply for result in results) and len(failing.adapter_calls) == 5
    assert all(call["planner"]["enabled"] is True for call in failing.adapter_calls)  # the hook was not dropped as a whole
    for result in results:
        notes = (failing.adapter_record(result) or {}).get("notes", [])
        assert "STAGE_DEGRADED:state:DEPENDENCY_OUTAGE" in notes


def test_wc236_r020_the_four_causes_are_told_apart() -> None:
    from turn_degradation import classify

    assert classify(TimeoutError("slow")) == "DEPENDENCY_OUTAGE"
    assert classify(PlannerStateUnavailable("BP down")) == "DEPENDENCY_OUTAGE"
    assert classify(RuntimeError("TRIAL_TRANCHE_NOT_RELEASED")) == "ENTITLEMENT_EXHAUSTED"
    assert classify(RuntimeError("TRIAL_PASS_MANDATE_DIFFERS")) == "AUTHORITY_REFUSED"
    assert classify(None) == "UNCERTAINTY"


async def test_wc236_r020_an_unreadable_stop_signal_still_fails_closed_and_the_next_healthy_turn_is_normal() -> None:
    """The stop checks are never weakened: an unreadable kill switch ends the turn with the plain pause line, and the next message is a normal turn."""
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


# ------------------------------------------------------------ 3c: persistence
async def test_wc236_r022_the_planner_writes_no_fact_inside_a_run_without_a_target_and_the_next_turn_reads_what_was_kept() -> (
    None
):
    for planner in (h.PlannerScript(plan=h.OBSERVED_PLANS[1]), h.well_behaved, h.PlannerScript(plan=[("WAIT", None)])):
        rig = h.Rig()
        rig.llm.planner = planner
        await play(rig)
        for start, end in rig.planner_spans:
            assert {op for op, _ in rig.bp.log[start:end]} <= {"TURN_GET", "TURN_APPEND", "SKILL_HELD", "FACT_GET", "STOP_STATE"}
        put = {key for op, key in rig.bp.log if op == "FACT_PUT"}
        assert {key for key in put if not key.startswith(("ask_count:", "ask_declined:"))} <= {
            "trial_events",
            "last_ask",
            "planner_context",
            "piece_states",
            "declined_asks",
            "findings_confirmed",
        }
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
    assert "address_checks" in read_next


async def test_wc236_r022_what_changes_the_adapters_next_question_is_the_owners_words_and_the_hooks_memory() -> None:
    for planner in (h.PlannerScript(plan=h.OBSERVED_PLANS[1]), h.well_behaved):
        rig = h.Rig()
        rig.llm.planner = planner
        first = await rig.turn("yes")
        second = await rig.turn("skip")
        asked = [(rig.adapter_record(first) or {})["asked"]["askId"], (rig.adapter_record(second) or {})["asked"]["askId"]]
        assert rig.adapter_calls[1]["planner"]["declinedAsks"] == [asked[0]]
        assert asked[1] != asked[0]  # a skipped question is not asked again, whatever the planner preferred
        assert (
            rig.adapter_calls[1]["pieceStates"] == first.turn["pieceStates"]
        )  # the states the agent declared come back unchanged


async def test_wc236_r022_observation_failed_is_derived_from_missing_references_and_nothing_was_ever_read_without_a_target() -> (
    None
):
    """Unchanged contract: `observationFailed` is the agent's own configuration-derived list (a piece with no registered address cannot be observed, so it
    becomes a question). It is not a record of an attempt; no step ever claims to have read what it did not."""
    rig = h.observed_rig()
    rig.script.plan = h.OBSERVED_PLANS[1]  # type: ignore[attr-defined]
    await rig.turn("yes")
    await rig.turn("We are in Pune")
    assert rig.adapter_calls[0]["planner"]["observationFailed"] == []
    failed = rig.adapter_calls[1]["planner"]["observationFailed"]
    assert sorted(failed) == sorted(["where", "serv", "near", "ig", "fb", "yt", "google", "site", "wa", "praise", "trk"])
    assert rig.adapter_calls[1]["planner"]["refs"] == {}
    assert all(not record["toolsCalled"] for turn in rig.turns for record in rig.records(turn))


# ------------------------------------------------------------ 3d: the reader
async def test_wc236_r022_the_reader_output_is_decisive_for_what_is_placed_and_advisory_for_the_next_piece() -> None:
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


async def test_wc236_r022_the_reader_sees_what_the_adapter_declared_and_nothing_the_planner_said() -> None:
    inputs = []
    for planner in (h.PlannerScript(plan=h.OBSERVED_PLANS[1]), h.well_behaved, h.PlannerScript(plan=[("WAIT", None)])):
        rig = h.Rig()
        rig.llm.planner = planner
        await play(rig, MSGS[:3])
        inputs.append([call.text for call in rig.llm.calls if call.stage == "reader"])
    assert inputs[0][0] == inputs[1][0] == inputs[2][0]  # the first message is read identically whatever the planner does
    for texts in inputs:
        assert set(json.loads(texts[2])) == {
            "message",
            "language",
            "pointedPieceId",
            "openQuestion",
            "pieceStates",
            "known",
            "pieces",
        }
        assert "plannerAskId" not in texts[2] and "previous" not in json.loads(texts[2])
    payload = json.loads(inputs[0][2])
    assert (
        payload["pieceStates"]["where"] == "TOLD" and payload["known"]["where"] == "Pune"
    )  # turn 2's input holds turn 1's result


# ------------------------------------------------------------ 3e: the composer (its fidelity check belongs to the expression stage, WP5)
async def test_wc236_r022_the_composer_sees_only_the_adapters_draft_and_states_and_is_checked_for_form_and_safety() -> None:
    base_rig = h.Rig()
    base = await play(base_rig, MSGS[:3])
    drafts = [result.reply for result in base]
    assert all(draft and not draft.rstrip().endswith("?") for draft in drafts)
    for planner in (h.PlannerScript(plan=h.OBSERVED_PLANS[1]), h.well_behaved, h.PlannerScript(plan=[("WAIT", None)])):
        rig = h.Rig()
        rig.llm.planner = planner
        await play(rig, MSGS[:3])
        inputs = [call.text for call in rig.llm.calls if call.stage == "composer"]
        assert set(json.loads(inputs[2])) == {"draftReply", "language", "ownerMessage", "pieceStates"}
    outcomes = {}
    for name, composer in {
        "passthrough": lambda payload: {"reply": payload["draftReply"]},
        "rewrite": lambda payload: {"reply": "Thanks for that! " + payload["draftReply"]},
        "guarantee": lambda payload: {"reply": "We guarantee more customers. " + payload["draftReply"]},
        "link": lambda payload: {"reply": "See https://x.example " + payload["draftReply"]},
        "not_json": lambda payload: None,
        "empty": lambda payload: {"reply": ""},
    }.items():
        rig = h.Rig()
        rig.llm.composer = composer
        results = await play(rig, MSGS[:3])
        outcomes[name] = results[2].reply
        notes = (rig.adapter_record(results[2]) or {}).get("notes", [])
        if name in ("guarantee", "link", "not_json", "empty"):
            assert (
                "STAGE_DEGRADED:composer:UNCERTAINTY" in notes
            )  # the draft goes out and the record says the composer gave nothing usable
    assert outcomes["passthrough"] == drafts[2]
    assert outcomes["rewrite"] == "Thanks for that! " + drafts[2]
    assert all(outcomes[name] == drafts[2] for name in ("guarantee", "link", "not_json", "empty"))


# ------------------------------------------------------------ the verdict: which stages change what the owner reads
async def test_wc236_r022_stage_influence_by_ablation_on_five_messages() -> None:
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
    reader_removed = await replies(planner=h.PlannerScript(plan=h.OBSERVED_PLANS[1]), reader=lambda payload: None)
    composer_removed = await replies(planner=h.PlannerScript(plan=h.OBSERVED_PLANS[1]), composer=None)
    passthrough = await replies(
        planner=h.PlannerScript(plan=h.OBSERVED_PLANS[1]), composer=lambda payload: {"reply": payload["draftReply"]}
    )
    differ = lambda other: sum(1 for a, b in zip(reference, other, strict=False) if a != b)  # noqa: E731
    assert differ(reader_removed) >= 1  # the reader changes what the owner reads
    assert differ(composer_removed) == 5  # the composer (when it rewrites) changes every reply
    assert (
        sum(1 for a, b in zip(composer_removed, passthrough, strict=False) if a != b) == 0
    )  # and echoes the draft when it does not


# ------------------------------------------------------------ R020: a reader or composer that gave nothing says why
def degradations(rig: h.Rig, result: h.TurnResult) -> set[str]:
    return {note for note in (rig.adapter_record(result) or {}).get("notes", []) if note.startswith("STAGE_DEGRADED:")}


async def test_wc236_r020_an_exhausted_allowance_is_told_as_entitlement_for_the_reader_and_the_composer() -> None:
    rig = h.Rig(lot=1)  # the lot cannot cover any hold
    result = await rig.turn("We sell cakes to families")
    assert result.reply  # the owner still gets the agent's own reply
    assert {"STAGE_DEGRADED:reader:ENTITLEMENT_EXHAUSTED", "STAGE_DEGRADED:composer:ENTITLEMENT_EXHAUSTED"} <= degradations(
        rig, result
    )


async def test_wc236_r020_a_refused_pass_is_told_as_authority_and_a_raising_model_as_dependency_outage() -> None:
    rig = h.Rig()

    def refused(relationship_id: str, body: dict) -> dict:
        raise RuntimeError("TRIAL_PASS_STOPPED")

    rig.reader_model._passes._inner._call = refused  # type: ignore[attr-defined]
    result = await rig.turn("We sell cakes to families")
    assert "STAGE_DEGRADED:reader:AUTHORITY_REFUSED" in degradations(rig, result)
    down = h.Rig()
    down.llm.raise_on = {"composer": RuntimeError("model down")}
    answered = await down.turn("We sell cakes to families")
    assert answered.reply and "STAGE_DEGRADED:composer:DEPENDENCY_OUTAGE" in degradations(down, answered)


async def test_wc236_r020_an_answer_the_stage_could_not_use_is_uncertainty() -> None:
    rig = h.Rig()
    rig.llm.reader = lambda payload: None  # a reply that is not a JSON object
    result = await rig.turn("We sell cakes to families")
    assert "STAGE_DEGRADED:reader:UNCERTAINTY" in degradations(rig, result)
