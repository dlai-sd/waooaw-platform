"""WC-220 wave 6A, the agent side: picture by exception, the ask card, the philosophy line and fit check, and the improvement read (T3-08, T3-09, T3-12)."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.7, §6.9, §6.12, §7 (T3-08, T3-09, T3-12)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

import pytest
from vocabulary_linter import VocabularyLinter

from digital_marketing.improvement import learn_from_edit, merge_lessons
from digital_marketing.operation import induction_turn
from digital_marketing.owner_message import find_owner_prose
from digital_marketing.philosophy import CONFIRMED, FITS, MAYBE_NOT, PROVISIONAL, UNKNOWN, confirm_philosophy, fit_check, infer_philosophy
from digital_marketing.picture import (
    DECLINED,
    OBSERVED,
    ask_card,
    ask_id_for,
    clean_refs,
    confirm_picture,
    findings_are_confirmed,
    is_high_stakes,
    observations_from_facts,
    picture_view,
    piece_status,
    planner_context_fields,
    planner_declaration,
)
from digital_marketing.planner_learning import clean_lessons, fold_ledger_lessons, learned_view, next_draft
from digital_marketing.puzzle import load_induction_pack

ROOT = Path(__file__).resolve().parents[3]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"


def piece(piece_id: str, category: str, **flags: Any) -> dict[str, Any]:
    base = {
        "pieceId": piece_id,
        "categoryId": category,
        "label": {"en": piece_id.replace("_", " ").title()},
        "needed": False,
        "optional": False,
        "weight": 1,
        "ownerOnly": False,
        "publiclyCheckable": False,
        "shape": None,
        "claimCheck": False,
        "requirementRef": None,
    }
    return {**base, **flags}


# A neutral fixture pack that names no domain, and the delivered pack of a second domain: the code must treat both the same.
NEUTRAL: dict[str, Any] = {
    "induction": {
        "pieces": [
            piece("name", "BUSINESS", needed=True, publiclyCheckable=True, requirementRef="REQ-1"),
            piece("audience", "CUSTOMERS", needed=True, ownerOnly=True, weight=4, requirementRef="REQ-2"),
            piece("price", "MONEY", needed=True, publiclyCheckable=True, shape="money", requirementRef="REQ-3"),
            piece("promise", "BRAND", optional=True, claimCheck=True, ownerOnly=True),
            piece("hours", "BUSINESS", optional=True, ownerOnly=True),
            piece("site", "ONLINE", optional=True, publiclyCheckable=True, shape="url"),
        ],
        "neverClaim": ["guaranteed"],
    }
}
SECOND = load_induction_pack("dental_clinic")
PACKS = [pytest.param(NEUTRAL, id="neutral"), pytest.param(SECOND, id="second-domain")]


def seen(ref: str = "obs_1") -> dict[str, Any]:
    return {"state": "SEEN", "value": "x", "basis": "OBSERVED", "evidenceRef": ref}


def told() -> dict[str, Any]:
    return {"state": "TOLD", "value": "x", "basis": "STATED"}


def confirmed() -> dict[str, Any]:
    return {"state": "CONFIRMED", "value": "x", "basis": "STATED", "evidenceRef": "turn_1:0"}


def mandatory(pack: dict[str, Any]) -> list[dict[str, Any]]:
    return [p for p in pack["induction"]["pieces"] if p["needed"] and not p["optional"]]


def ready_states(pack: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Every mandatory piece that can be observed (and is not high stakes) is seen with evidence; the rest are confirmed by the owner."""
    return {
        p["pieceId"]: seen() if p["publiclyCheckable"] and not p["ownerOnly"] and not is_high_stakes(p) else confirmed()
        for p in mandatory(pack)
    }


# --- T3-08: picture by exception ---------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("pack", PACKS)
def test_t3_08_observed_facts_with_evidence_count_as_confirmed_and_the_picture_is_ready_only_when_every_mandatory_piece_is(pack: dict[str, Any]) -> None:
    states = ready_states(pack)
    view = picture_view(pack, states)
    assert view["ready"] and view["state"] == "READY" and view["confirmedMandatory"] == view["mandatory"] == len(mandatory(pack))
    assert any(status == OBSERVED for status in view["statuses"].values())
    missing = next(p for p in mandatory(pack) if states[p["pieceId"]]["state"] == "CONFIRMED")
    broken = {**states, missing["pieceId"]: {"state": "WAIT"}}
    not_ready = picture_view(pack, broken)
    assert not not_ready["ready"] and not_ready["state"] == "NOT_READY" and not_ready["confirmedMandatory"] == view["mandatory"] - 1


@pytest.mark.parametrize("pack", PACKS)
def test_t3_08_what_the_owner_said_is_confirmed_only_when_she_confirms_the_picture(pack: dict[str, Any]) -> None:
    states = {p["pieceId"]: told() for p in mandatory(pack)}
    assert not picture_view(pack, states)["ready"]
    after = confirm_picture(pack, states, turn_ref="turn_2:0")
    assert picture_view(pack, after)["ready"] and all(after[p["pieceId"]]["state"] == "CONFIRMED" for p in mandatory(pack))


@pytest.mark.parametrize("pack", PACKS)
def test_t3_08_an_observed_fact_the_owner_disputes_is_not_confirmed_and_is_asked_once(pack: dict[str, Any]) -> None:
    states = ready_states(pack)
    observed = next(p["pieceId"] for p in mandatory(pack) if states[p["pieceId"]]["state"] == "SEEN")
    disputed = {**states, observed: {"state": "CHECK", "value": "y", "basis": "STATED", "asked": False}}
    view = picture_view(pack, disputed)
    assert not view["ready"] and ask_id_for(observed) in [ask["askId"] for ask in view["asks"]]
    after_asking = {**states, observed: {"state": "CHECK", "value": "y", "basis": "STATED", "asked": True}}
    quiet = picture_view(pack, after_asking)
    assert quiet["statuses"][observed] == DECLINED and ask_id_for(observed) not in [ask["askId"] for ask in quiet["asks"]]


@pytest.mark.parametrize("pack", PACKS)
def test_t3_08_the_agent_asks_only_for_what_it_cannot_observe_and_every_ask_carries_a_reason_a_gain_an_effort_and_a_skip(pack: dict[str, Any]) -> None:
    view = picture_view(pack, {})
    observable = {
        p["pieceId"] for p in pack["induction"]["pieces"] if p["publiclyCheckable"] and not p["ownerOnly"]
    }
    assert observable and set(view["toObserve"]) == observable
    assert not {ask["pieceId"] for ask in view["asks"]} & observable
    assert view["asks"] and all(
        ask["observable"] is False and ask["skippable"] is True and ask["reasonKey"] and ask["unlocksKey"] and ask["effortKey"] for ask in view["asks"]
    )
    tried = picture_view(pack, {}, observation_failed=sorted(observable))
    assert observable <= {ask["pieceId"] for ask in tried["asks"]} and not tried["toObserve"]


@pytest.mark.parametrize("pack", PACKS)
def test_t3_08_mandatory_asks_come_first_and_the_rest_by_value_per_unit_of_effort(pack: dict[str, Any]) -> None:
    asks = picture_view(pack, {}, observation_failed=[p["pieceId"] for p in pack["induction"]["pieces"]])["asks"]
    flags = [ask["mandatory"] for ask in asks]
    assert flags == sorted(flags, reverse=True)
    optional = [ask for ask in asks if not ask["mandatory"]]
    ratios = [ask["narrowing"] / ask["effort"] for ask in optional]
    assert ratios == sorted(ratios, reverse=True)


@pytest.mark.parametrize("pack", PACKS)
def test_t3_08_a_declined_ask_is_never_offered_again(pack: dict[str, Any]) -> None:
    first = picture_view(pack, {})["asks"][0]
    again = picture_view(pack, {}, declined=[first["askId"]])
    assert first["askId"] not in [ask["askId"] for ask in again["asks"]] and again["statuses"][first["pieceId"]] == DECLINED
    skipped = picture_view(pack, {first["pieceId"]: {"state": "MISSING", "asked": True}})
    assert first["askId"] not in [ask["askId"] for ask in skipped["asks"]]
    assert first["mandatory"] is False or not again["ready"]


def test_t3_08_a_fee_or_a_claim_is_always_asked_explicitly_even_when_it_was_observed() -> None:
    price = next(p for p in NEUTRAL["induction"]["pieces"] if p["pieceId"] == "price")
    assert is_high_stakes(price) and piece_status(price, {"state": "SEEN", "basis": "OBSERVED", "evidenceRef": "obs_1", "pending": None}) == "CHECK_WITH_OWNER"
    states = {**ready_states(NEUTRAL), "price": seen()}
    view = picture_view(NEUTRAL, states)
    assert not view["ready"] and ask_id_for("price") in [ask["askId"] for ask in view["asks"]]
    assert confirm_picture(NEUTRAL, states, turn_ref="turn_3:0")["price"]["state"] == "SEEN"
    assert picture_view(NEUTRAL, {**states, "price": confirmed()})["ready"]
    claim = next(p for p in SECOND["induction"]["pieces"] if p.get("claimCheck"))
    assert piece_status(claim, {"state": "SEEN", "basis": "OBSERVED", "evidenceRef": "obs_1", "pending": None}) == "CHECK_WITH_OWNER"


@pytest.mark.parametrize("pack", PACKS)
def test_t3_08_no_goal_is_allowed_before_the_picture_is_ready_and_the_findings_are_confirmed(pack: dict[str, Any]) -> None:
    states = ready_states(pack)
    assert picture_view(pack, states)["goalAllowed"] is False
    findings = picture_view(pack, states, findings_confirmed=True)
    assert findings["goalAllowed"] and set(findings["satisfied"]) == {"PICTURE_READY", "FINDINGS_CONFIRMED"}
    assert not picture_view(pack, {}, findings_confirmed=True)["goalAllowed"]
    assert "FINDINGS_CONFIRMED" not in picture_view(pack, {}, findings_confirmed=True)["satisfied"]


@pytest.mark.parametrize("pack", PACKS)
def test_t3_08_the_view_becomes_the_planners_context_with_only_the_targets_that_can_be_read(pack: dict[str, Any]) -> None:
    view = picture_view(pack, {})
    refs = {piece_id: f"search:{piece_id} nearby" for piece_id in view["toObserve"][:2]}
    fields = planner_context_fields(view, pack, refs)
    assert fields["asks"] and {t["capabilityId"] for t in fields["observeTargets"]} == {"FIRST_PICTURE"}
    assert [t["targetRef"] for t in fields["observeTargets"]] == list(refs.values())
    assert planner_context_fields(view, pack)["observeTargets"] == []


def test_t3_08_the_ask_card_speaks_in_the_owners_language_and_passes_the_vocabulary_linter() -> None:
    linter = VocabularyLinter.from_files(CONTRACTS / "vocabulary-rules.v1.json", CONTRACTS / "domain-vocabulary.v1.json")
    ask = picture_view(NEUTRAL, {})["asks"][0]
    for language, code in (("en", "en-IN"), ("hi", "hi-IN"), ("mr", "mr-IN")):
        card = ask_card(ask, language)
        assert card["skippable"] is True and all(card[name] for name in ("reason", "unlocks", "effort", "skip"))
        for name in ("reason", "unlocks", "effort", "skip"):
            assert linter.lint(card[name], language=code).ok, (language, name)
    assert re.search(r"[\u0900-\u097F]", ask_card(ask, "mr")["reason"]) and "audience" in ask_card(ask, "en")["reason"]


def test_t3_08_the_delivered_induction_turn_gains_the_ask_card_only_when_the_planner_is_on_and_never_asks_a_declined_ask() -> None:
    base = {
        "operation": "INDUCTION_TURN",
        "domain": "dental_clinic",
        "engagementMode": "TRIAL",
        "answeredTurns": 3,
        "customerText": "Mostly families and working adults",
        "pointedPieceId": "who",
        "pieceStates": {},
    }
    plain = induction_turn(copy.deepcopy(base))
    assert plain["nextQuestion"]["pieceId"] == "name" and "askId" not in plain["nextQuestion"]
    on = induction_turn({**copy.deepcopy(base), "planner": {"enabled": True}})
    question = on["nextQuestion"]
    assert question["kind"] == "ASK_PIECE" and question["skippable"] is True and question["askId"] == ask_id_for(question["pieceId"])
    assert question["pieceId"] != "name" and question["unlocksKey"] and question["effortKey"] and question["text"]
    declined = induction_turn({**copy.deepcopy(base), "planner": {"enabled": True, "declinedAsks": [question["askId"]]}})
    assert declined["nextQuestion"]["askId"] != question["askId"]
    assert induction_turn({**copy.deepcopy(base), "planner": {"enabled": False}})["nextQuestion"]["pieceId"] == "name"


def test_the_planner_declaration_data_is_complete_for_the_three_languages() -> None:
    declaration = planner_declaration()
    texts = declaration["texts"]
    needed = {declaration["ask"]["reasonKey"], declaration["ask"]["unlocksDefaultKey"], declaration["ask"]["skipKey"], *declaration["ask"]["unlocksByCategory"].values()}
    needed |= set(declaration["ask"]["effortRank"]) | set(declaration["firstTurn"]["textKeyByFact"].values()) | {declaration["firstTurn"]["nothingKey"]}
    needed |= {"stop.line", "cap.line", "wait.line", "fallback.neutral", "read.could_not.line", "read.not_built.line"}
    needed |= {key for by_fact in declaration["firstTurn"]["textKeyBySource"].values() for key in by_fact.values()}
    assert needed <= set(texts) and set(declaration["ask"]["effortByShape"].values()) | {declaration["ask"]["effortDefaultKey"]} <= set(declaration["ask"]["effortRank"])
    for key in needed:
        assert {"en-IN", "hi-IN", "mr-IN"} <= set(texts[key]), key
    for rule in declaration["hostileRules"]:
        re.compile(rule["pattern"])
    assert declaration["steps"] == {"default": 6, "hard": 12} and declaration["chase"]["signal"] == "NUDGE"


# --- T3-09: the philosophy line and the fit check -----------------------------------------------------------------------------------
def test_t3_09_the_line_is_inferred_from_the_owners_own_words_and_is_provisional_until_she_confirms_it() -> None:
    line = infer_philosophy(["Hello. We make every visit easy. We believe clear prices matter. Call us."])
    assert line is not None and line["line"] == "We believe clear prices matter." and line["state"] == PROVISIONAL
    assert line["basis"] == "OWNER_WORDS" and line["evidenceRef"] == "owner:0"
    assert confirm_philosophy(line)["state"] == CONFIRMED
    rewritten = confirm_philosophy(line, edited_line="Clear prices, always <b>kept</b>.")
    assert rewritten["state"] == CONFIRMED and rewritten["basis"] == "OWNER_STATED" and "<" not in rewritten["line"]


def test_t3_09_with_no_belief_in_her_words_the_line_comes_from_what_customers_praise_and_from_nothing_else() -> None:
    praised = infer_philosophy(["We sell things."], [{"text": "Always on time and kind.", "evidenceRef": "obs_r1"}])
    assert praised is not None and praised["basis"] == "PRAISE" and praised["evidenceRef"] == "obs_r1" and praised["state"] == PROVISIONAL
    assert infer_philosophy(["We sell things."], [{"text": "No source", "evidenceRef": ""}]) is None
    assert infer_philosophy([]) is None


@pytest.mark.parametrize("pack", PACKS)
def test_t3_09_an_output_that_matches_the_line_fits_and_a_mismatched_one_may_not(pack: dict[str, Any]) -> None:
    line = {"line": "We believe clear prices matter.", "state": PROVISIONAL}
    good = fit_check("We keep our prices clear and easy to find.", line, pack)
    assert good["fit"] == FITS and good["provisional"] is True and not good["blocked"]
    assert fit_check("We keep our prices clear.", confirm_philosophy(line), pack)["provisional"] is False
    loud = fit_check("BEST OFFER EVER!!! Number one in town, 100% sure!", line, pack)
    assert loud["fit"] == MAYBE_NOT and set(loud["dimensions"].values()) == {"OFF"}
    assert fit_check("We keep our prices clear.", line, pack, model_blocks=True)["fit"] == MAYBE_NOT


@pytest.mark.parametrize("pack", PACKS)
def test_t3_09_a_number_needs_proof_and_with_proof_it_fits(pack: dict[str, Any]) -> None:
    line = {"line": "We believe clear prices matter.", "state": CONFIRMED}
    assert fit_check("We have 62 reviews.", line, pack)["dimensions"]["PROOF"] == "OFF"
    assert fit_check("We have 62 reviews.", line, pack, proof_refs=["obs_1"])["fit"] == FITS


def test_t3_09_the_line_never_creates_a_claim_because_the_domain_layers_never_claim_list_still_blocks() -> None:
    word = next(w for w in SECOND["induction"]["neverClaim"] if w in planner_declaration()["philosophy"]["promiseWords"])
    line = {"line": f"We {word} the result.", "state": CONFIRMED}
    output = f"We {word} the result."
    verdict = fit_check(output, line, SECOND)
    assert verdict["dimensions"]["PROMISE"] == "OK"
    assert verdict["claims"]["ok"] is False and verdict["blocked"] is True
    neutral = fit_check("Our work is guaranteed.", {"line": "Our work is guaranteed.", "state": CONFIRMED}, NEUTRAL)
    assert neutral["blocked"] is True and fit_check("Our work is careful.", {"line": "x", "state": CONFIRMED}, NEUTRAL)["blocked"] is False


def test_t3_09_with_no_line_the_fit_is_unknown_and_the_claims_check_still_runs() -> None:
    verdict = fit_check("Our work is guaranteed.", None, NEUTRAL)
    assert verdict["fit"] == UNKNOWN and verdict["blocked"] is True
    assert fit_check("Our work is careful.", None, NEUTRAL)["fit"] == UNKNOWN


# --- T3-12: the improvement read ---------------------------------------------------------------------------------------------------
ORIGINAL = "Smile brighter! #smile #happy Book today."
EDITED = "Smile brighter. Book today."
NEW_DRAFT = "Fresh look! #new #glow Come in today."


def test_t3_12_an_owner_edit_changes_the_next_draft_and_one_edit_is_a_preference_to_try_not_a_rule() -> None:
    lessons = learn_from_edit("item_1", ORIGINAL, EDITED, turn_id="turn_1")["lessons"]
    assert "AVOID_HASHTAGS" in {lesson["kind"] for lesson in lessons} and all(lesson["count"] == 1 for lesson in lessons)
    view = learned_view(lessons)
    assert view["rules"] == [] and len(view["trying"]) == len(lessons)
    draft = next_draft(NEW_DRAFT, lessons)
    assert draft["text"] != NEW_DRAFT and "#" not in draft["text"] and draft["applied"]
    assert draft["learned"] == []


def test_t3_12_a_second_consistent_edit_makes_it_a_rule_that_is_stated_in_plain_words() -> None:
    first = learn_from_edit("item_1", ORIGINAL, EDITED, turn_id="turn_1")["lessons"]
    second = learn_from_edit("item_2", "Glow up! #glow #new Visit us.", "Glow up. Visit us.", turn_id="turn_2")["lessons"]
    merged = merge_lessons(first, second)
    rules = learned_view(merged)["rules"]
    assert [rule["kind"] for rule in rules] == ["AVOID_HASHTAGS"] and rules[0]["count"] == 2
    assert next_draft(NEW_DRAFT, merged)["learned"] == ["I learned: no hashtags on our posts."]


def test_t3_12_what_the_ledger_returns_is_cleaned_and_a_lesson_never_touches_a_claim() -> None:
    assert clean_lessons([{"lessonId": "x", "kind": "NOT_A_KIND", "count": 1}, "text", {"lessonId": "y", "kind": "AVOID_EMOJI", "count": 0}, None]) == []
    assert clean_lessons("not a list") == []
    kept = clean_lessons([{"lessonId": "ls_1", "kind": "AVOID_EMOJI", "count": 1, "text": "I learned: no emoji on our posts."}])
    assert len(kept) == 1
    assert next_draft("We never claim a cure.", kept)["text"] == "We never claim a cure."


def test_the_two_data_files_of_the_planner_are_valid_json_with_the_marker_lines() -> None:
    for name in ("planner-declaration.v1.json", "trial-tools.v1.json"):
        document = json.loads((CONTRACTS / name).read_text(encoding="utf-8"))
        assert "Implements: architecture/reference/components/" in document["description"] and "C-059" in document["description"]


# --- the wiring: the resolved domain, the references the platform registered, what was read, and the ledger ----------------------------
TURN = {
    "operation": "INDUCTION_TURN",
    "engagementMode": "TRIAL",
    "answeredTurns": 3,
    "customerText": "Mostly families and working adults",
    "pointedPieceId": "who",
    "pieceStates": {},
}


def planner_turn(payload_changes: dict[str, Any], planner: dict[str, Any] | None = None) -> dict[str, Any]:
    return induction_turn({**copy.deepcopy(TURN), **payload_changes, "planner": {"enabled": True, **(planner or {})}})


@pytest.mark.parametrize(
    ("changes", "domain"),
    [
        ({"domain": "dental_clinic"}, "dental_clinic"),
        ({"domain": "restaurant"}, "restaurant"),
        ({"profile": {"businessDomain": "beauty_artist"}}, "beauty_artist"),
        ({}, "general_local_business"),
        ({"domain": "not_a_domain"}, "general_local_business"),
    ],
)
def test_the_planner_context_names_the_domain_of_the_resolved_pack_and_never_a_default_domain(changes: dict[str, Any], domain: str) -> None:
    context = planner_turn(changes)["plannerContext"]
    assert context["domain"] == domain and isinstance(context["domainFlavours"], dict)


def test_the_planner_context_is_absent_when_the_planner_is_off_and_a_reference_is_offered_only_where_the_platform_registered_one() -> None:
    assert "plannerContext" not in induction_turn(copy.deepcopy(TURN))
    unread = planner_turn({"domain": "restaurant"})["plannerContext"]
    assert unread["toObserve"] and unread["observeTargets"] == []
    piece = unread["toObserve"][0]
    read = planner_turn({"domain": "restaurant"}, {"refs": {piece: "https://example.org", "unknown_piece": "x", "bad": 5, "long": "y" * 400}})["plannerContext"]
    assert [target["targetRef"] for target in read["observeTargets"]] == ["https://example.org"] and read["observeTargets"][0]["capabilityId"] == "FIRST_PICTURE"
    assert clean_refs({"a": "ok", "b": "two\nlines", "c": 3, 4: "x"}) == {"a": "ok"} and clean_refs("not a map") == {}


def test_a_piece_with_no_reference_is_asked_once_the_agent_is_told_it_could_not_be_read() -> None:
    first = planner_turn({"domain": "restaurant"})["plannerContext"]
    piece = first["toObserve"][0]
    after = planner_turn({"domain": "restaurant"}, {"observationFailed": [piece]})["plannerContext"]
    assert piece not in after["toObserve"] and f"ask_{piece}" in [ask["askId"] for ask in after["asks"]]


def test_what_the_planner_read_reaches_the_reader_and_lands_on_a_piece_only_where_the_pack_says_so() -> None:
    pack = {"induction": {"pieces": NEUTRAL["induction"]["pieces"], "factPieces": {"review_count": "name"}}}
    facts = [
        {"key": "review_count", "value": 62, "source": "google.place_public", "observedAt": "2026-12-18T03:00:00Z", "evidenceRef": "obs_1"},
        {"key": "rating", "value": "4.5", "source": "google.place_public", "observedAt": "2026-12-18T03:00:00Z", "evidenceRef": "obs_2"},
        {"key": "no_evidence", "value": 1},
        "junk",
    ]
    entries = observations_from_facts(pack, facts)
    assert [(entry["observationId"], entry["pieceId"], entry["value"]) for entry in entries] == [("obs_1", "name", "62"), ("obs_2", None, "4.5")]
    assert observations_from_facts({"induction": {"pieces": []}}, facts)[0]["pieceId"] is None and observations_from_facts(pack, "not a list") == []
    turn = planner_turn({"domain": "restaurant"}, {"observedFacts": facts})
    assert turn["sideEffects"] == [] and turn["understanding"] is not None


def test_the_ledger_lessons_join_the_goal_state_without_being_counted_again_for_being_read_twice() -> None:
    held = [{"lessonId": "ls_a", "kind": "AVOID_HASHTAGS", "detail": {}, "evidenceRef": "turn_1:i", "count": 1, "text": "I learned: no hashtags on our posts."}]
    ledger = [{**held[0], "count": 2}, {"lessonId": "ls_b", "kind": "AVOID_EMOJI", "detail": {}, "evidenceRef": "ledger", "count": 1, "text": "I learned: no emoji on our posts."}]
    folded = fold_ledger_lessons(held, ledger)
    assert {lesson["lessonId"]: lesson["count"] for lesson in folded} == {"ls_a": 2, "ls_b": 1}
    assert {lesson["lessonId"]: lesson["count"] for lesson in fold_ledger_lessons(folded, ledger)} == {"ls_a": 2, "ls_b": 1}
    assert fold_ledger_lessons(held, [{"lessonId": "bad", "kind": "NOT_A_KIND", "count": 1}]) == held


def test_the_planner_context_is_structured_data_so_the_owner_prose_guard_does_not_read_it_as_free_prose() -> None:
    turn = planner_turn({"domain": "restaurant"})
    assert turn["plannerContext"]["asks"] and any(len(str(ask["label"]).split()) >= 3 for ask in turn["plannerContext"]["asks"])
    assert find_owner_prose({"plannerContext": turn["plannerContext"]}) == []
    assert not any(path.startswith("plannerContext") for path in find_owner_prose(turn))


@pytest.mark.parametrize("pack", PACKS)
def test_findings_are_confirmed_only_by_the_owners_explicit_word_on_every_needed_piece_never_by_an_observation(pack: dict[str, Any]) -> None:
    states = ready_states(pack)
    assert picture_view(pack, states)["ready"] and findings_are_confirmed(pack, states) is False
    everything = {p["pieceId"]: confirmed() for p in mandatory(pack)}
    assert findings_are_confirmed(pack, everything) is True
    one_short = {**everything, mandatory(pack)[0]["pieceId"]: seen()}
    assert findings_are_confirmed(pack, one_short) is False
    assert findings_are_confirmed(pack, {}) is False and findings_are_confirmed(pack, None) is False
    assert findings_are_confirmed({"induction": {"pieces": []}}, {}) is False


def test_the_planner_context_tells_the_runtime_whether_the_findings_are_confirmed_so_it_can_write_the_fact() -> None:
    context = planner_turn({"domain": "restaurant"})["plannerContext"]
    assert context["findingsConfirmed"] is False
    pack = load_induction_pack("restaurant")
    states = {p["pieceId"]: confirmed() for p in mandatory(pack)}
    assert planner_turn({"domain": "restaurant", "pieceStates": states, "customerText": "", "pointedPieceId": None})["plannerContext"]["findingsConfirmed"] is True
