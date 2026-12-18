"""The goal flow of the trial turn: goals from the owner's words, the calculator, the composer, the profile, the plan and the preview, as outputs."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.5 to §6.11 (WC220-R024, R026 to R030, R039, R049)
# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (GOALS, PROFILE, PLAN, PREVIEW)
# Constitutional basis: C-001, C-049, C-059, C-101
#
# Reused: `goal_reader` (the goal reader and the confirmation turn), `goal_calculator` and `goal_composer` (the one calculator and the composer),
# `goal_profile`, `goal_preview` (which reuses `operation.create_platform_drafts`), `goal_outputs` (the closed declarations), `improvement`
# (lessons and the calibration log). Nothing here is stateful: the caller passes `goalState` back each turn and stores what is returned.
# Nothing here writes, sends, publishes or spends; every output is a proposal or a preview, and in a trial nothing locks (R029).

from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

from .goal_calculator import CalculatorRequestInvalid, calculate, package_ranges
from .goal_composer import (
    assemble_request,
    compare_packages,
    compose_tracks,
    ladder_step,
    owner_inputs_from_pieces,
    package_units,
    season_factors,
    source_rule,
    valid_packages,
)
from .goal_data import DEFAULT_DOMAIN, RUNG_IDS, fill, load_goal_pack, load_goal_words, load_ladder, load_tracks, text
from .goal_outputs import (
    build_goals_declaration,
    build_plan_declaration,
    build_preview_declaration,
    build_profile_declaration,
    build_recommendation,
    guarded_range,
)
from .goal_preview import build_preview, business_facts
from .goal_profile import clean_readings, compute_profile
from .goal_reader import (
    goal_reader_from_payload,
    goals_confirmed,
    goals_turn,
    normalised_goal_state,
    profile_gate,
)
from .improvement import calibration_report, learn_from_edit, log_prediction, merge_lessons
from .puzzle import load_induction_pack, plain_text

LANGUAGES = ("en", "hi", "mr")
TABS = ("INDUCT", "GOALS", "OPERATIONS")
MAX_OBSERVED = 20


def _as_of(value: Any) -> date | None:
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def clean_observed(pack: Mapping[str, Any], observed: Any) -> dict[str, dict[str, Any]]:
    """Funnel inputs read from public pages this turn (from `observe.read`). Only declared inputs with a sane range and an evidence reference
    are kept; each source's rule (store, derive only, live only) is carried so the caller never keeps what its terms do not allow (R058)."""
    declared = {entry["inputId"] for entry in pack["goals"]["funnel"]["inputs"]}
    kept: dict[str, dict[str, Any]] = {}
    for entry in observed[:MAX_OBSERVED] if isinstance(observed, Sequence) and not isinstance(observed, (str, bytes)) else []:
        if not isinstance(entry, Mapping) or entry.get("inputId") not in declared:
            continue
        low, high = entry.get("low"), entry.get("high", entry.get("low"))
        if any(isinstance(n, bool) or not isinstance(n, (int, float)) or n < 0 for n in (low, high)) or low > high:
            continue
        reference = entry.get("evidenceRef")
        if not isinstance(reference, str) or not reference.strip():
            continue
        kept[entry["inputId"]] = {
            "low": low,
            "high": high,
            "evidenceRef": reference[:64],
            "asOf": entry.get("asOf") if isinstance(entry.get("asOf"), str) else None,
            "rule": source_rule(pack, entry.get("sourceId")),
        }
    return kept


def _baseline(measure: Mapping[str, Any], owner: Mapping[str, Any], observed: Mapping[str, Any]) -> dict[str, Any]:
    input_id = measure["baselineInput"]
    if input_id in observed:
        return {"class": "OBSERVED", "amount": int(observed[input_id]["high"])}
    if input_id in owner:
        return {"class": "OWNER_CONFIRMED", "amount": int(owner[input_id]["high"])}
    return {"class": None, "amount": None}


def _target(goal: Mapping[str, Any], where: Mapping[str, Any]) -> float | None:
    if goal["kind"] == "PERCENT_MORE":
        return None if where["amount"] is None else float(math.ceil(where["amount"] * (1 + goal["amount"] / 100) - 1e-9))
    return float(goal["amount"])


def _responses(
    pack: Mapping[str, Any],
    goal: Mapping[str, Any],
    measure: Mapping[str, Any],
    target: float | None,
    owner: Mapping[str, Any],
    observed: Mapping[str, Any],
    packages: Sequence[Mapping[str, Any]],
    as_of: date | None,
) -> tuple[dict[str, Any] | None, dict[str, dict[str, Any] | None]]:
    """The same calculator, the same inputs, once for no package and once for each published package (only the counted units change).
    With no package read the capacity is unknown, so the unconstrained request carries no capacity model and never claims a zero."""
    request = assemble_request(
        pack,
        rung=measure["rung"],
        request_id=f"calc_{goal['goalId']}",
        owner_inputs=owner,
        observed_inputs=observed,
        units={},
        target=target,
        as_of=as_of,
    )
    by_package: dict[str, dict[str, Any] | None] = {}
    for package in packages:
        try:
            by_package[package["packageCode"]] = package_ranges(request, [package])["packages"][0]["response"]
        except CalculatorRequestInvalid:
            by_package[package["packageCode"]] = None
    try:
        unconstrained = {**request, "funnel": {**request["funnel"], "capacityModel": None}}
        return calculate(unconstrained), by_package
    except CalculatorRequestInvalid:
        return None, by_package


def _one_question(response: Mapping[str, Any] | None, pack: Mapping[str, Any], language: str) -> dict[str, Any] | None:
    """The one question that would narrow most, only when the owner can answer it; a missing pack prior is a gap for the board, not a question."""
    specs = {entry["inputId"]: entry for entry in pack["goals"]["funnel"]["inputs"]}
    for missing in (response or {}).get("missing", []):
        spec = specs.get(missing["inputId"], {})
        if spec.get("ownerAnswerable") and spec.get("question"):
            return {"key": spec["question"]["key"], "text": text(spec["question"], language)}
    return None


def _reframe(step: Mapping[str, Any], language: str) -> dict[str, Any] | None:
    """The one reframe of a goal the evidence cannot support yet: the stages on the way, said once (the caller keeps `reframed`)."""
    ladder = load_ladder()
    rungs = {rung["rungId"]: rung for rung in ladder["rungs"]}
    stages = step["reframe"]["stages"] if step["reframe"] else None
    if not stages:
        return None
    labels = [text(rungs[rung]["label"], language, 60) for rung in stages]
    join = ladder["reframe"]["stageJoin"].get(language) or ladder["reframe"]["stageJoin"]["en"]
    sentence = f"{text(ladder['reframe']['intro'], language)} {join.join(labels)}"
    return {"text": plain_text(sentence), "stages": [{"rungId": rung, "label": label} for rung, label in zip(stages, labels)]}


def _needs(measure: Mapping[str, Any], where: Mapping[str, Any], language: str) -> list[str]:
    track = next((t for t in load_tracks()["tracks"] if measure["rung"] in t["rungs"]), None)
    needs = [text(need, language) for need in (track["needs"] if track else [])]
    if where["class"] is None:
        needs.append(fill(text(load_goal_words()["texts"]["need.baseline"], language), {"short": text(measure["short"], language, 60)}))
    return needs[:6]


def _curve(pack: Mapping[str, Any], shown: Mapping[str, Any], as_of: date | None, language: str) -> list[dict[str, Any]]:
    """The monthly curve of the plan: the stated range per month, shaped by the pack's season factors where they are known and flat where not."""
    horizon = int(pack["goals"]["horizonDays"])
    texts = pack["goals"]["seasonCalendar"]["texts"]
    factors = season_factors(pack, as_of, horizon)
    months = max(1, round(horizon / 30))
    known = bool(factors) and all(entry["low"] is not None for entry in factors)
    rng = shown["range"]
    curve: list[dict[str, Any]] = []
    for index in range(months):
        low = high = None
        if rng is not None:
            low, high = rng["low"], rng["high"]
            if known:
                average_low = sum(e["low"] for e in factors) / len(factors)
                average_high = sum(e["high"] for e in factors) / len(factors)
                low = math.floor(rng["low"] * factors[index]["low"] / average_low + 1e-9)
                high = math.ceil(rng["high"] * factors[index]["high"] / average_high - 1e-9)
        curve.append(
            {
                "monthIndex": index + 1,
                "month": factors[index]["month"] if factors else None,
                "low": low,
                "high": high,
                "seasonState": "KNOWN" if known else "UNKNOWN",
                "seasonText": text(texts["known" if known else "unknown"], language),
            }
        )
    return curve


def goal_flow(payload: Mapping[str, Any], piece_states: Mapping[str, Any] | None) -> dict[str, Any]:
    """One trial turn on the goal tabs. Reads the owner's words into goals, then builds the outputs the right tab needs, additively beside the
    puzzle. Returns `outputs`, the new `goalState`, `goalFlow` (facts for the caller), `learning` (records for the improvement ledger),
    `calibration` (the report the board reads) and `question` ({key, kind, text}) or None.

    Flat payload fields: `tab` (INDUCT, GOALS or OPERATIONS), `goalState`, `customerText`, `pointedPieceId` (a goal id on the goal tab),
    `packages` (from the pricing source: packageCode, name, components{componentId, quantity, cadence}; no price is read), `observedInputs`,
    `profileSignals`, `previewEdit` {itemId, editedText}, `asOf` (an ISO date), `approved` (the induction is approved), `entitlementKnown`,
    `domain`, `language`, `turnId`, and `readerResult` or `readerFailure` for the goal reader."""
    tab = payload.get("tab") if payload.get("tab") in TABS else ("GOALS" if payload.get("goalState") is not None else "INDUCT")
    language = payload.get("language") if payload.get("language") in LANGUAGES else "en"
    domain = payload.get("domain") or DEFAULT_DOMAIN
    pack = load_goal_pack(domain)
    induction = load_induction_pack(domain)
    state = normalised_goal_state(payload.get("goalState"))
    approved = bool(payload.get("approved"))
    as_of = _as_of(payload.get("asOf"))
    message = payload.get("customerText") if isinstance(payload.get("customerText"), str) else ""
    turn_id = str(payload.get("turnId") or "turn_" + hashlib.sha256(json.dumps([message, state, tab], sort_keys=True, default=str).encode()).hexdigest()[:16])[:64]
    learning: list[dict[str, Any]] = []
    question: dict[str, Any] | None = None
    statement: dict[str, str] | None = None
    profile_before = state["profile"]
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
                pointed_goal_id=payload.get("pointedPieceId") if isinstance(payload.get("pointedPieceId"), str) else None,
                reader=goal_reader_from_payload(payload),
            )
            state = outcome["state"]
            turn_ran = True
            learning += outcome["learning"]
            if outcome["nextQuestion"]:
                question = {"key": outcome["nextQuestion"]["key"], "kind": outcome["nextQuestion"]["kind"], "text": ""}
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
    observed = clean_observed(pack, payload.get("observedInputs"))
    owner = {**owner_inputs_from_pieces(pack, piece_states), **{k: dict(v) for k, v in state["baselines"].items()}}
    packages = valid_packages(payload.get("packages"))
    entitlement_known = bool(payload.get("entitlementKnown", bool(packages)))
    measures = {m["measureId"]: m for m in load_goal_words()["measures"]}
    known_inputs = {*observed, *owner}
    goals = list(state["goals"].values())
    views: list[dict[str, Any]] = []
    comparison: dict[str, Any] = {"fits": [], "recommended": None, "tooSmall": False}
    recommended_units: dict[str, int | float] = {}
    if tab != "INDUCT" and goals:
        per_goal: dict[str, tuple[dict[str, Any] | None, dict[str, dict[str, Any] | None]]] = {}
        wheres: dict[str, dict[str, Any]] = {}
        for goal in goals:
            measure = measures[goal["measureId"]]
            wheres[goal["goalId"]] = _baseline(measure, owner, observed)
            per_goal[goal["goalId"]] = _responses(pack, goal, measure, _target(goal, wheres[goal["goalId"]]), owner, observed, packages, as_of)
        primary_goal = max(goals, key=lambda g: (RUNG_IDS.index(g["rung"]), -goals.index(g)))
        comparison = compare_packages(
            packages,
            goal_rung=primary_goal["rung"],
            ranges=per_goal[primary_goal["goalId"]][1],
            entitlement_known=entitlement_known,
        )
        pick = next((p for p in packages if p["packageCode"] == comparison["recommended"]), None)
        recommended_units = package_units(pick) if pick else {}
        for goal in goals:
            measure, where = measures[goal["measureId"]], wheres[goal["goalId"]]
            base, by_package = per_goal[goal["goalId"]]
            response = by_package.get(comparison["recommended"]) if comparison["recommended"] else base
            response = response or base
            shown = guarded_range(
                response,
                text(measure["perMonth"], language, 60),
                [goal["amount"], where["amount"] or 0, _target(goal, where) or 0],
                language,
            )
            step = ladder_step(goal["rung"], known_inputs, state["reframed"], goal_id=goal["goalId"])
            reframe = _reframe(step, language)
            if reframe:
                state["reframed"].append(goal["goalId"])
            if shown["range"] is not None and response is not None:
                state["calibrationLog"] = log_prediction(state["calibrationLog"], goal_id=goal["goalId"], response=response, as_of=payload.get("asOf") if as_of else None)
            views.append(
                {
                    "goal": goal,
                    "measure": measure,
                    "whereNow": where,
                    "shown": shown,
                    "reframe": reframe,
                    "needs": _needs(measure, where, language),
                    "oneQuestion": _one_question(response, pack, language),
                    "basis": sorted({entry["evidenceClass"] for entry in (response or {}).get("basis", [])}),
                }
            )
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
            # Each input question is asked once; a declined or ignored ask is never repeated.
            asked = next((v["oneQuestion"] for v in views if v["oneQuestion"] and f"ask:{v['oneQuestion']['key']}" not in state["saidOnce"]), None)
            if asked:
                state["saidOnce"] = [*state["saidOnce"], f"ask:{asked['key']}"]
                question = {"key": asked["key"], "kind": "ASK_INPUT", "text": asked["text"]}
            elif turn_ran:
                question = {"key": "say.goals_noted", "kind": "STATEMENT", "text": _question_text("say.goals_noted", language)}
    asking = None if question is None or question["kind"] == "STATEMENT" else {"key": question["key"], "text": question["text"]}

    if "GOALS" in kinds:
        outputs.append(build_goals_declaration(views, awaiting=state["awaiting"], next_question=asking, language=language))
    if "PROFILE" in kinds:
        computed = compute_profile(pack, clean_readings(pack, payload.get("profileSignals"))) if gate["canRun"] else None
        outputs.append(build_profile_declaration(pack, gate, computed, recommendation, language=language))
    if "PLAN" in kinds:
        composition_units = recommended_units
        composed = compose_tracks(composition_units, entitlement_known=entitlement_known, said_once=state["saidOnce"])
        state["saidOnce"] = composed["saidOnce"]
        primary_view = max(views, key=lambda v: (RUNG_IDS.index(v["goal"]["rung"]), -views.index(v)), default=None)
        needs = list(dict.fromkeys(need for view in views for need in view["needs"]))
        outputs.append(
            build_plan_declaration(
                pack,
                goal_lines=[goal_text(view, language) for view in views],
                primary=primary_view,
                composition=composed["composition"],
                curve=_curve(pack, primary_view["shown"] if primary_view else {"range": None}, as_of, language),
                recommendation=recommendation,
                needs_from_us=needs,
                language=language,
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
            "status": "NO_TURN" if tab == "INDUCT" else ("RENDERED" if not (message.strip() or payload.get("readerFailure")) else "TURN"),
            "awaiting": state["awaiting"],
            "profile": state["profile"],
            "goalsConfirmed": confirmed,
            "profileCanRun": gate["canRun"],
            "outputKinds": [declaration["componentKind"] for declaration in outputs],
            "observedRules": {input_id: entry["rule"] for input_id, entry in observed.items()},
            "learningRecorded": False,
        },
        "learning": learning,
        "calibration": calibration_report(state["calibrationLog"]),
        "question": question,
    }


def goal_text(view: Mapping[str, Any], language: str) -> str:
    from .goal_outputs import goal_target_text

    return goal_target_text(view["goal"], view["measure"], language)


def _question_text(key: str, language: str) -> str:
    words = load_goal_words()["texts"]
    return text(words[key], language, 400)


__all__ = ["clean_observed", "goal_flow", "goal_text"]
