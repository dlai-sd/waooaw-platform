"""The goal flow of the trial turn: goals from the owner's words, the goal judgement, the composer, the profile, the plan and the preview, as outputs."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.1 to §6.11 (WC220-R024, R026 to R030, R039, R049)
# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (GOALS, PROFILE, PLAN, PREVIEW)
# Constitutional basis: C-001, C-049, C-059, C-101
#
# Reused: `goal_reader` (the goal reader and the confirmation turn), `goal_judgement` (the evidence packet, the reasoner port and the rule
# reasoner) with `goal_guard` (the deterministic guards), `goal_composer` (tracks and the package comparison), `goal_profile`, `goal_preview`
# (which reuses `operation.create_platform_drafts`), `goal_outputs` (the closed declarations), `improvement` (lessons, corrections and the
# judgement log). Nothing here is stateful: the caller passes `goalState` back each turn and stores what is returned. Nothing here writes,
# sends, publishes or spends; every output is a proposal or a preview, and in a trial nothing locks (R029). A goal is judged by reasoning over
# what can be seen today (D14, Amendment A3): there is no statistical model of past data here.

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping
from datetime import date
from typing import Any

from .goal_benchmarks import benchmark_note, load_benchmarks
from .goal_composer import compare_packages, compose_tracks, ladder_step, package_units, source_rule, track_for_rung, valid_packages
from .goal_data import RUNG_IDS, fill, load_goal_pack, load_goal_words, load_ladder, text
from .goal_judgement import RuleReasoner, build_packet, clean_observations, evidence_fit, judge_goal, owner_text_ok, reasoner_from_payload
from .goal_outputs import (
    build_goals_declaration,
    build_plan_declaration,
    build_preview_declaration,
    build_profile_declaration,
    build_recommendation,
    goal_target_text,
)
from .goal_preview import build_preview, business_facts
from .goal_profile import clean_readings, compute_profile
from .goal_reader import (
    confirmation_intent,
    goal_id_for,
    goal_reader_from_payload,
    goals_confirmed,
    goals_turn,
    normalised_goal_state,
    profile_gate,
)
from .improvement import judgement_report, learn_from_correction, learn_from_edit, log_judgement, merge_corrections, merge_lessons
from .puzzle import load_induction_pack, plain_text, resolve_domain

LANGUAGES = ("en", "hi", "mr")
TABS = ("INDUCT", "GOALS", "OPERATIONS")
_ASSUMPTION_ID = re.compile(r"^as_([a-z0-9]+)_[a-z0-9]+$")


def _as_of(value: Any) -> date | None:
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def _baseline(measure: Mapping[str, Any], state: Mapping[str, Any]) -> dict[str, Any]:
    """Where we are now, only in the owner's own words: a count the owner stated, or unknown (never read from a model)."""
    entry = state["baselines"].get(measure["baselineInput"])
    if isinstance(entry, Mapping) and entry.get("high") is not None:
        return {"class": "OWNER_CONFIRMED", "amount": int(entry["high"])}
    return {"class": None, "amount": None}


def _reframe(step: Mapping[str, Any], language: str) -> dict[str, Any] | None:
    """The one reframe of a goal that sits more than one step above what the business shows today: the stages on the way, said once (the caller
    keeps `reframed`)."""
    ladder = load_ladder()
    rungs = {rung["rungId"]: rung for rung in ladder["rungs"]}
    stages = step["reframe"]["stages"] if step["reframe"] else None
    if not stages:
        return None
    labels = [text(rungs[rung]["label"], language, 60) for rung in stages]
    join = ladder["reframe"]["stageJoin"].get(language) or ladder["reframe"]["stageJoin"]["en"]
    sentence = f"{text(ladder['reframe']['intro'], language)} {join.join(labels)}"
    return {"text": plain_text(sentence), "stages": [{"rungId": rung, "label": label} for rung, label in zip(stages, labels)]}


def _needs(measure: Mapping[str, Any], where: Mapping[str, Any], judgement: Mapping[str, Any], language: str) -> list[str]:
    """What we need to give: the track's own needs, our monthly count when the owner has not stated it, and the facts or connections the judgement
    says would change its fit."""
    track = track_for_rung(measure["rung"])
    needs = [text(need, language) for need in (track["needs"] if track else [])]
    if where["class"] is None:
        needs.append(fill(text(load_goal_words()["texts"]["need.baseline"], language), {"short": text(measure["short"], language, 60)}))
    needs += [change["text"] for change in judgement["whatWouldChange"] if change["lever"] in ("FACT", "CONNECTION")]
    return list(dict.fromkeys(need for need in needs if need))[:6]


def _correct(state: dict[str, Any], pointed: str | None, message: str, turn_id: str, learning: list[dict[str, Any]]) -> str | None:
    """An owner pointing at an assumption and saying what is true: the correction is kept as the owner's words and read by the next judgement
    (R049). Returns the statement to say, or None when the turn is not a correction."""
    match = _ASSUMPTION_ID.fullmatch(pointed or "")
    if not match or not message.strip() or goal_id_for(match.group(1)) not in state["goals"] or confirmation_intent(message) is not None:
        return None
    words = owner_text_ok(message)
    if words is None:
        return "say.correction_unclear"
    learned = learn_from_correction(goal_id_for(match.group(1)), pointed or "", words, turn_id=turn_id)
    state["corrections"] = merge_corrections(state["corrections"], [learned["correction"]])
    learning += learned["learning"]
    return "say.correction_learned"


def goal_flow(payload: Mapping[str, Any], piece_states: Mapping[str, Any] | None, *, reasoner: Any = None, judge: Any = None) -> dict[str, Any]:
    """One trial turn on the goal tabs. Reads the owner's words into goals, then builds the outputs the right tab needs, additively beside the
    puzzle. Returns `outputs`, the new `goalState`, `goalFlow` (facts for the caller), `learning` (records for the improvement ledger),
    `calibration` (the judgement log report the board reads) and `question` ({key, kind, text, pieceId, skippable}) or None.

    Flat payload fields: `tab` (INDUCT, GOALS or OPERATIONS), `goalState`, `customerText`, `pointedPieceId` (a goal id, or an assumption id when
    the owner corrects an assumption), `packages` (from the pricing source: packageCode, name, components{componentId, quantity, cadence};
    no price is read), `observedInputs` (what the planner saw on public pages, in words: {text, evidenceRef, sourceId}), `competitors` ({name,
    observation}), `profileSignals`, `previewEdit` {itemId, editedText}, `asOf` (an ISO date), `approved` (the induction is approved),
    `entitlementKnown`, `domain`, `language`, `turnId`, `readerResult` or `readerFailure` for the goal reader, and `judgementResults` or
    `judgementFailure` for a model-backed reasoner that the tool loop already called (or `reasoner` and `judge` passed in directly)."""
    tab = payload.get("tab") if payload.get("tab") in TABS else ("GOALS" if payload.get("goalState") is not None else "INDUCT")
    language = payload.get("language") if payload.get("language") in LANGUAGES else "en"
    resolved = resolve_domain(payload)
    domain = resolved["domain"]
    pack = load_goal_pack(domain)
    induction = load_induction_pack(domain)
    benchmarks = load_benchmarks(domain)
    state = normalised_goal_state(payload.get("goalState"))
    approved = bool(payload.get("approved"))
    as_of = _as_of(payload.get("asOf"))
    message = payload.get("customerText") if isinstance(payload.get("customerText"), str) else ""
    turn_id = str(payload.get("turnId") or "turn_" + hashlib.sha256(json.dumps([message, state, tab], sort_keys=True, default=str).encode()).hexdigest()[:16])[:64]
    learning: list[dict[str, Any]] = []
    question: dict[str, Any] | None = None
    statement: dict[str, str] | None = None
    profile_before = state["profile"]
    pointed = payload.get("pointedPieceId") if isinstance(payload.get("pointedPieceId"), str) else None
    edited = False
    turn_ran = False

    if tab != "INDUCT":
        outcome = None
        if message.strip() or payload.get("readerFailure") is not None:
            outcome = goals_turn(
                state,
                message,
                turn_id=turn_id,
                induction_approved=approved,
                pointed_goal_id=pointed,
                reader=goal_reader_from_payload(payload),
            )
            state = outcome["state"]
            turn_ran = True
            learning += outcome["learning"]
            if outcome["nextQuestion"]:
                question = {"key": outcome["nextQuestion"]["key"], "kind": outcome["nextQuestion"]["kind"], "text": ""}
        corrected = _correct(state, pointed, message, turn_id, learning)
        if corrected:
            statement = {"key": corrected, "kind": "STATEMENT"}
        edit = payload.get("previewEdit")
        if isinstance(edit, Mapping):
            item_id = edit.get("itemId") if isinstance(edit.get("itemId"), str) else ""
            original = state["previewDrafts"].get(item_id)
            new_text = edit.get("editedText")
            if original is not None and isinstance(new_text, str) and new_text.strip():
                learned = learn_from_edit(item_id, original, new_text[:600], turn_id=turn_id)
                state["learned"] = merge_lessons(state["learned"], learned["lessons"])
                state["previewDrafts"][item_id] = new_text[:600]
                learning += learned["learning"]
                edited = True
                statement = {"key": "say.edit_learned", "kind": "STATEMENT"}
            else:
                statement = {"key": "say.edit_unknown", "kind": "STATEMENT"}

    outputs: list[dict[str, Any]] = []
    observations = clean_observations(payload.get("observedInputs"))
    packages = valid_packages(payload.get("packages"))
    entitlement_known = bool(payload.get("entitlementKnown", bool(packages)))
    measures = load_goal_words()["measures"]
    by_measure = {m["measureId"]: m for m in measures}
    piece_labels = {piece["pieceId"]: text(piece["label"], language, 80) for piece in induction["induction"]["pieces"]}
    rule = RuleReasoner(pack, language)
    reasoner = reasoner or reasoner_from_payload(payload)
    goals = list(state["goals"].values())
    views: list[dict[str, Any]] = []
    judgements: list[dict[str, Any]] = []
    comparison: dict[str, Any] = {"fits": [], "recommended": None, "tooSmall": False}
    recommended_units: dict[str, int | float] = {}

    def packet_for(goal: Mapping[str, Any], package: Mapping[str, Any] | None) -> dict[str, Any]:
        measure = by_measure[goal["measureId"]]
        return build_packet(
            pack=pack,
            benchmarks=benchmarks,
            goal=goal,
            measure=measure,
            goal_text=goal_target_text(goal, measure, language),
            state=state,
            piece_states=piece_states,
            piece_labels=piece_labels,
            measures=measures,
            package=package,
            entitlement_known=entitlement_known,
            observations=payload.get("observedInputs"),
            competitors=payload.get("competitors"),
            message=message,
            language=language,
        )

    if tab != "INDUCT" and goals:
        primary_goal = max(goals, key=lambda g: (RUNG_IDS.index(g["rung"]), -goals.index(g)))
        base_fit = evidence_fit(packet_for(primary_goal, None))
        comparison = compare_packages(
            packages,
            goal_rung=primary_goal["rung"],
            base_fit=base_fit,
            entitlement_known=entitlement_known,
        )
        pick = next((p for p in packages if p["packageCode"] == comparison["recommended"]), None)
        recommended_units = package_units(pick) if pick else {}
        for goal in goals:
            measure = by_measure[goal["measureId"]]
            where = _baseline(measure, state)
            packet = packet_for(goal, pick)
            judged = judge_goal(packet, rule, reasoner=reasoner, judge=judge)
            step = ladder_step(goal["rung"], packet["ladder"]["currentStage"] or "FOUND", state["reframed"], goal_id=goal["goalId"]) if not packet["thin"] else {"reframe": None}
            reframe = _reframe(step, language)
            if reframe:
                state["reframed"].append(goal["goalId"])
            state["calibrationLog"] = log_judgement(
                state["calibrationLog"],
                goal_id=goal["goalId"],
                judgement=judged,
                package_code=pick["packageCode"] if pick else None,
                units=recommended_units,
                as_of=payload.get("asOf") if as_of else None,
            )
            cited = [ref.split(":", 1)[1] for reason in judged["reasons"] for ref in reason["evidenceRefs"] if ref.startswith("bench:")]
            views.append(
                {
                    "goal": goal,
                    "measure": measure,
                    "whereNow": where,
                    "judgement": judged,
                    "reframe": reframe,
                    "needs": _needs(measure, where, judged, language),
                    "benchmark": benchmark_note(benchmarks, cited, language),
                    "cited": cited,
                }
            )
            judgements.append({"goalId": goal["goalId"], "fit": judged["fit"], "reasonedBy": judged["reasonedBy"], "refusals": judged["refusals"]})
    elif tab != "INDUCT":
        comparison = compare_packages(packages, goal_rung=None, entitlement_known=entitlement_known)
    recommendation = build_recommendation(comparison, pack, language)

    confirmed = goals_confirmed(state)
    gate = profile_gate(state, approved)
    profile_just_run = profile_before != "RUN" and state["profile"] == "RUN"
    kinds: list[str] = []
    if tab == "GOALS":
        kinds += ["GOALS"] + (["PLAN"] if confirmed else [])
    elif tab == "OPERATIONS":
        kinds += ["PROFILE", "PLAN"] + (["PREVIEW"] if gate["canRun"] else [])
    if profile_just_run or (edited and gate["canRun"]):
        kinds += [kind for kind in ("PROFILE", "PLAN", "PREVIEW") if kind not in kinds]

    if question is not None:
        question["text"] = _question_text(question["key"], language)
    elif tab != "INDUCT":
        if statement is None and profile_just_run:
            statement = {"key": "say.profile_ready", "kind": "STATEMENT"}
        if statement is not None:
            question = {**statement, "text": _question_text(statement["key"], language)}
        else:
            # Each narrowing question is asked once in the conversation; a declined or ignored ask is never repeated. The goal card keeps it.
            asked = next(
                (v["judgement"]["question"] for v in views if v["judgement"].get("question") and f"ask:{v['judgement']['question']['reasonKey']}" not in state["saidOnce"]),
                None,
            )
            if asked:
                state["saidOnce"] = [*state["saidOnce"], f"ask:{asked['reasonKey']}"]
                question = {"key": asked["reasonKey"], "kind": "ASK_INPUT", "text": asked["text"], "pieceId": asked["pieceId"], "skippable": asked["skippable"]}
            elif turn_ran:
                question = {"key": "say.goals_noted", "kind": "STATEMENT", "text": _question_text("say.goals_noted", language)}
    asking = None if question is None or question["kind"] == "STATEMENT" else {"key": question["key"], "text": question["text"]}
    all_cited = [item for view in views for item in view["cited"]]

    if "GOALS" in kinds:
        outputs.append(build_goals_declaration(views, awaiting=state["awaiting"], next_question=asking, language=language))
    if "PROFILE" in kinds:
        computed = compute_profile(pack, clean_readings(pack, payload.get("profileSignals"))) if gate["canRun"] else None
        outputs.append(
            build_profile_declaration(
                pack,
                gate,
                computed,
                recommendation,
                language=language,
                benchmark=benchmark_note(benchmarks, all_cited, language),
            )
        )
    if "PLAN" in kinds:
        composed = compose_tracks(recommended_units, entitlement_known=entitlement_known, said_once=state["saidOnce"])
        state["saidOnce"] = composed["saidOnce"]
        needs = list(dict.fromkeys(need for view in views for need in view["needs"]))
        outputs.append(
            build_plan_declaration(
                pack,
                goal_lines=[goal_target_text(view["goal"], view["measure"], language) for view in views],
                composition=composed["composition"],
                recommendation=recommendation,
                needs_from_us=needs,
                language=language,
                benchmark=benchmark_note(benchmarks, all_cited, language),
            )
        )
    if "PREVIEW" in kinds:
        preview = build_preview(
            pack,
            business_facts(piece_states),
            never_claim=induction["induction"].get("neverClaim", []),
            lessons=state["learned"],
            as_of=as_of,
            language=language,
        )
        if preview is not None:
            state["previewDrafts"] = {draft["itemId"]: draft["text"] for draft in preview["drafts"]}
            outputs.append(build_preview_declaration(pack, preview, state["learned"], language=language))

    return {
        "outputs": outputs,
        "goalState": state,
        "goalFlow": {
            "tab": tab,
            "packId": domain,
            "packSource": resolved["source"],
            "status": "NO_TURN" if tab == "INDUCT" else ("RENDERED" if not (message.strip() or payload.get("readerFailure")) else "TURN"),
            "awaiting": state["awaiting"],
            "profile": state["profile"],
            "goalsConfirmed": confirmed,
            "profileCanRun": gate["canRun"],
            "outputKinds": [declaration["componentKind"] for declaration in outputs],
            "observedRules": {f"obs:{index}": source_rule(pack, entry["sourceId"]) for index, entry in enumerate(observations)},
            "judgements": judgements,
            "learningRecorded": False,
        },
        "learning": learning,
        "calibration": judgement_report(state["calibrationLog"]),
        "question": question,
    }


def goal_text(view: Mapping[str, Any], language: str) -> str:
    return goal_target_text(view["goal"], view["measure"], language)


def _question_text(key: str, language: str) -> str:
    words = load_goal_words()["texts"]
    return text(words[key], language, 400)


__all__ = ["goal_flow", "goal_text"]
