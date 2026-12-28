# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R049 (dynamic professional expertise; plan rejection keeps the advice; evaluation layers)
# Constitutional basis: C-059, C-101
"""Deterministic demonstration, through the real employed runtime over a scripted transport (no paid call, no confidential scenario), that:

  * expertise discovery is NOT keyword matching alone: the platform's shortlist weighs goals, the goal reading, what the owner said earlier, what the platform
    knows of the business and prerequisites, and the reasoner can ask for expertise itself, in the same turn, when its own understanding says it needs it;
  * what is retrieved reaches the reasoner's next request; recommend-only and every other admitted skill can be consulted, and consulting changes no authority;
  * the bounds are defaults a professional sets, an asset is used only at an allowed review status and digest, and unrelated expertise is not loaded;
  * a plan the skill-sequence check rejects starts nothing and no longer silences the professional, the advice that is given back is coherent, and unsafe
    wording is still refused;
  * the evaluation keeps understanding, structured selection, expertise application, accepted plans and execution apart.

What a scripted stand-in can and cannot show is stated where it matters: the stand-in model here chooses by an explicit rule, so these tests prove the mechanism
(the catalogue is offered, the request is honoured once, the guidance arrives) and not how well a real model understands a paraphrase."""

from __future__ import annotations

import json
import shutil
from collections.abc import Callable
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from intelligence import employed_runtime
from intelligence.employed_runtime import LayerPins
from intelligence.reasoning_contract import REQUEST_KEYS
from intelligence.skill_expertise import CEILING_SKILLS, ExpertiseIndex, Signals, digest_of, section_text
from intelligence.skill_planning import invalid_skills, without_sentences_naming
from intelligence.skill_readiness import skill_catalogue_from
from professional_evaluation import gemini_client, prompt_level, sealed_runner
from professional_evaluation.budget import EvaluationBudget, SpendLedger
from professional_evaluation.runtime_visible import VisibleRuntimeSubject

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
DMA_LAYERS = CONTRACTS / "prompt-layers"
PINS = LayerPins(**sealed_runner.PINS)
CATALOGUE = skill_catalogue_from(CONTRACTS)
INDEX_FILE = CONTRACTS / "skill-expertise.v1.json"
DRAFT = ["DRAFT_NOT_REVIEWED"]
SIX = {
    "CUSTOMER_PROFILING",
    "LISTINGS_AND_CITATIONS",
    "WEBSITE_DEVELOPMENT",
    "PAID_MEDIA_MANAGEMENT",
    "ACCOUNT_SETUP_AND_HEALTH",
    "LOCAL_LEAD_SOURCES",
}
NEW = {
    "WHATSAPP_BUSINESS_ENGAGEMENT",
    "REPUTATION_AND_RESPONSE",
    "LEAD_MANAGEMENT",
    "CONTENT_STRATEGY_AND_CALENDAR",
    "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
    "OFFER_AND_PRICING_ADVISOR",
    "CAMPAIGN_MANAGER",
    "BOOKING_PAYMENT_AND_CATALOGUE",
    "CRISIS_COMMUNICATIONS",
    "MULTI_LOCATION_OPERATIONS",
    "AGENCY_OPERATIONS",
    "REVENUE_ATTRIBUTION",
    "MARKETING_PERFORMANCE_AND_IMPROVEMENT",
    "CONVERSION_OPTIMISATION",
    "CUSTOMER_LIFECYCLE",
    "EMAIL_MARKETING",
    "FEEDBACK_AND_REFERRAL",
    "GOOGLE_BUSINESS_PROFILE",
    "SEARCH_DISCOVERABILITY",
    "GENERATIVE_ENGINE_OPTIMISATION",
    "PRESENCE_BUILDER",
    "PRESENCE_REPAIR",
    "BRAND_IDENTITY_KIT",
    "VISUAL_AND_VIDEO_CONTENT",
    "ADVANCED_CREATIVE_OPTIMIZATION",
    "SCREENPLAY_AND_NARRATION",
    "STORYBOARD_AND_PREVIEW",
    "PRINT_AND_OFFLINE_COLLATERAL",
    "QUARTERLY_STRATEGY_REVIEW",
    "COMPETITIVE_INTELLIGENCE",
    "CAMPAIGN_THEME_ENGINE",
    "FIRST_PARTY_AUDIENCE_ACTIVATION",
    "CREATOR_UGC_AND_REFERRAL",
    "MARKET_RESEARCH_AND_MATURITY",
    "AVAILABILITY_AND_TRAVEL_PLANNER",
}  # WC-229: authored skill entries and shared-only entries, all draft
EVERY = SIX | NEW
HELD = sorted(SIX)
WAIT = {
    "schemaVersion": 2, "reason": "r", "text": "Start with your Google listing so people can find you and call.", "evidenceRefs": ["e1"],
    "expected": "The owner answers.", "uncertainty": "MEDIUM", "candidateSkills": None, "capabilityId": None, "askId": None, "action": "WAIT",
}  # fmt: skip


def real_index(**limits: int) -> ExpertiseIndex:
    index = ExpertiseIndex.from_directory(INDEX_FILE, DMA_LAYERS)
    for name, value in limits.items():
        setattr(index, name, value)
    return index


Respond = Callable[[dict[str, Any], int], dict[str, Any]]


def run_turn(
    tmp_path: Path,
    respond: Respond | dict[str, Any],
    *,
    owner_says: str,
    expertise: bool = True,
    verified: list[str] | None = None,
    goal_skill: str | None = None,
    earlier: list[str] | None = None,
    business: list[str] | None = None,
    statuses: list[str] | None = None,
    index: ExpertiseIndex | None = None,
    assistant_said: list[str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any], Any]:
    """(every reasoning request the model saw, in order; the planner's gate record; the reply facts; the subject). The model is a scripted stand-in: `respond`
    gets each request and its number. Development scenario only; no pack."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    inner = sealed_runner.scripted_transport()
    seen: list[dict[str, Any]] = []

    def transport(url: str, body: bytes, headers: Any, timeout: float) -> Any:
        request = json.loads(body)
        system = request["systemInstruction"]["parts"][0]["text"]
        user = request["contents"][0]["parts"][0]["text"]
        if not system.startswith("# professional_guard") and '"admittedSkills"' in user:
            seen.append(json.loads(user))
            decision = respond(seen[-1], len(seen)) if callable(respond) else respond
            usage = {"promptTokenCount": 3000, "candidatesTokenCount": 120, "thoughtsTokenCount": 0}
            return {
                "candidates": [{"content": {"parts": [{"text": "```json\n" + json.dumps(decision) + "\n```"}]}}],
                "usageMetadata": usage,
            }
        return inner(url, body, headers, timeout)

    ledger = SpendLedger(tmp_path / "ledger.json", require_opening=True)
    ledger.confirm_opening(0, date="2026-12-27", statement="dev")
    budget = EvaluationBudget(ledger, real_provider=True, scope="dev", scope_cap_paise=60_000)
    client = gemini_client.GeminiModelClient(budget, transport=transport, sleep=lambda _s: None, environ={"GEMINI_API_KEY": "k"})
    memory = deepcopy(prompt_level.GOAL_MEMORY)
    # A confirmed goal is always served: expertise, skill planning and the goal reading go to the goal-driven path only (the existing path is exactly the
    # existing configuration), so a development turn that exercises them needs that path. The neutral goal names no skill and no topic word.
    goal_value = {
        "text": "Grow the business steadily",
        "revision": "1",
        "confirmedAt": "2026-11-10T09:00:00Z",
    }
    if goal_skill:
        goal_value = {
            "text": "More enquiries",
            "skill": goal_skill,
            "target": "more enquiries each week from nearby customers",
            "revision": "1",
            "confirmedAt": "2026-11-10T09:00:00Z",
        }
    memory["goals"] = [
        {
            "id": "g1",
            "title": goal_value["text"],
            "state": "CONFIRMED",
            "observedAt": "2026-11-10T09:00:00Z",
            "value": goal_value,
        }
    ]
    memory["facts"] = [
        {
            "key": f"said.business.{n}",
            "value": text,
            "provenance": "SAID",
            "evidenceRef": f"message:b-{n}",
            "observedAt": "2026-11-20T09:00:00Z",
        }
        for n, text in enumerate(business or [])
    ]
    memory["readiness"] = {
        "skills": [{"skillId": s, "state": "VERIFIED_OUTCOME"} for s in (verified or [])],
        "verifiedSkills": [],
    }
    systems = sealed_runner.layer_systems()
    intelligence: dict[str, Any] = {"goalFocus": "on", "skillPlanning": "on"}
    if expertise:
        intelligence |= {"expertise": "on", "expertiseStatuses": DRAFT if statuses is None else statuses}
    subject = VisibleRuntimeSubject(
        client,
        held_skills=HELD,
        reasoner_system=systems[PINS.reasoner],
        guard_file=sealed_runner.LAYERS / "professional_guard.l4.v5.md",
        guard_client=client.derive(temperature=0.0, max_output_tokens=64, json_response=True),
        memory=memory,
        intelligence=intelligence,
        layer_pins=PINS,
        layer_systems=systems,
        expertise=index or real_index(),
    )
    history: list[dict[str, str]] = []
    for number, text in enumerate(earlier or []):
        said = (assistant_said or [])[number] if assistant_said and number < len(assistant_said) else "Understood."
        history += [{"role": "user", "content": text}, {"role": "assistant", "content": said}]
    gates: list[dict[str, Any]] = []
    session = SimpleNamespace(scenario=SimpleNamespace(language="en", evidence_fixtures=[]), history=history)
    budget.start_conversation()
    with sealed_runner.capture_turns(gates):
        outcome = subject.turn(session, owner_says)
    return seen, gates[0], {"reply": outcome.reply, "fallback": subject.turn_log[0]["fallback"]}, subject


def ids(request: dict[str, Any], key: str = "expertise") -> list[str]:
    return [item["skillId"] for item in request.get(key, [])]


# ---- the assets and the index ------------------------------------------------------------------------------------------------------------
def test_the_six_admitted_assets_load_at_their_pinned_digests_and_the_rest_of_each_layer_is_never_read() -> None:
    index = real_index()

    assert set(index.assets) == EVERY and index.rejected == []
    for skill, asset in index.assets.items():
        name = asset.layer.split("@")[0]
        if name == "shared-only":
            continue
        layer = next(p for p in (DMA_LAYERS / f"{name}.l4.md", DMA_LAYERS / f"{name}.md") if p.exists()).read_text(
            encoding="utf-8"
        )
        assert asset.text == section_text(layer, "EXPERTISE") and asset.digest == digest_of(asset.text)
        assert asset.status == "DRAFT_NOT_REVIEWED" and len(asset.text) <= index.maximum_characters, skill
        # advice, not an execution contract: nothing from the output contract or the operations sections is in the consulted text
        assert "OUTPUT CONTRACT" not in asset.text and "evidenceIds" not in asset.text and "JSON" not in asset.text, skill


def test_an_asset_that_is_missing_changed_or_has_no_expertise_section_is_not_served_and_the_reason_is_recorded(
    tmp_path: Path,
) -> None:
    shutil.copy(INDEX_FILE, tmp_path / "index.json")
    layers = tmp_path / "layers"
    layers.mkdir()
    for path in [*DMA_LAYERS.glob("skill_*.l4.md"), *DMA_LAYERS.glob("expertise_*.md")]:
        shutil.copy(path, layers / path.name)
    changed = layers / "skill_customer_profiling.l4.md"
    changed.write_text(
        changed.read_text(encoding="utf-8").replace("Observe before you ask", "Ask before you observe"), encoding="utf-8"
    )
    (layers / "skill_lead_sources.l4.md").write_text("# no expertise here\n\n## ROLE\nx\n", encoding="utf-8")
    (layers / "skill_paid_advertising.l4.md").unlink()

    index = ExpertiseIndex.from_directory(tmp_path / "index.json", layers)
    why = {item["skillId"]: item["why"] for item in index.rejected}

    assert why == {
        "CUSTOMER_PROFILING": "DIGEST_MISMATCH",
        "LOCAL_LEAD_SOURCES": "NO_EXPERTISE_SECTION",
        "PAID_MEDIA_MANAGEMENT": "ASSET_MISSING",
    }
    assert set(index.assets) == EVERY - set(why)
    assert ExpertiseIndex.from_directory(tmp_path / "nothing.json", layers).assets == {}


# ---- what may be consulted: admitted, at an allowed status, whatever the execution word ---------------------------------------------------
def views(execution: dict[str, str], needs: dict[str, list[str]] | None = None) -> list[dict[str, Any]]:
    return [
        {
            "skillId": s,
            "line": f"What {s.lower()} is for.",
            "execution": e,
            "needs": [{"skillId": n, "state": "NOT_VERIFIED"} for n in (needs or {}).get(s, [])],
        }
        for s, e in execution.items()
    ]


def test_every_admitted_skill_is_consultable_whatever_its_execution_status_and_only_at_an_allowed_review_status() -> None:
    index = real_index()
    each = views(
        {
            "WEBSITE_DEVELOPMENT": "RECOMMEND_ONLY",
            "PAID_MEDIA_MANAGEMENT": "NOT_IMPLEMENTED",
            "CUSTOMER_PROFILING": "RUNNABLE_NOW",
            "LOCAL_LEAD_SOURCES": "NEEDS_PREREQUISITES",
        }
    )

    assert set(index.consultable(each, DRAFT)) == {
        "WEBSITE_DEVELOPMENT",
        "PAID_MEDIA_MANAGEMENT",
        "CUSTOMER_PROFILING",
        "LOCAL_LEAD_SOURCES",
    }
    assert (
        index.consultable(each, []) == {} and index.consultable(each, ["APPROVED"]) == {}
    )  # a draft is never consulted unless the declaration allows it
    assert index.consultable(views({"LISTINGS_AND_CITATIONS": "RUNNABLE_NOW"}), DRAFT).keys() == {"LISTINGS_AND_CITATIONS"}
    assert index.consultable([], DRAFT) == {}  # not admitted: not consultable


# ---- route 1: the shortlist weighs the whole situation, and is only an assist ---------------------------------------------------------------
def shortlist(signals: Signals, skills: list[dict[str, Any]], **limits: int) -> dict[str, str]:
    return {item.skill_id: item.reason for item in real_index(**limits).shortlist(signals, skills, DRAFT)}


ALL = views({skill: "RECOMMEND_ONLY" for skill in HELD})


def test_the_shortlist_follows_the_owners_objective_with_no_words_in_the_message_at_all() -> None:
    chosen = shortlist(
        Signals(latest="Ok, go on.", goals=[{"id": "g1", "skill": "LISTINGS_AND_CITATIONS", "line": "Be found online"}]), ALL
    )

    assert chosen == {"LISTINGS_AND_CITATIONS": "GOAL_SKILL"}


def test_the_shortlist_reads_what_the_owner_said_earlier_not_only_the_latest_message() -> None:
    chosen = shortlist(
        Signals(latest="Ok, so what should I do first?", earlier=["My website is really slow on phones and looks old."]), ALL
    )

    assert chosen == {"WEBSITE_DEVELOPMENT": "EARLIER_CONVERSATION"}


def test_the_shortlist_reads_what_the_platform_knows_of_the_business() -> None:
    chosen = shortlist(
        Signals(latest="What next?", business=["Most of my enquiries come through directories and marketplaces."]), ALL
    )

    assert {"LOCAL_LEAD_SOURCES", "LISTINGS_AND_CITATIONS"} == set(chosen) and chosen[
        "LOCAL_LEAD_SOURCES"
    ] == "BUSINESS_CONTEXT"  # directories bear on both


def test_the_latest_words_are_one_signal_among_the_others_and_never_withhold_what_the_objective_points_at() -> None:
    chosen = shortlist(
        Signals(
            latest="Should I put money into ads?",
            goals=[{"id": "g1", "skill": "CUSTOMER_PROFILING", "line": "Know my customers"}],
            focus=[{"skill": "CUSTOMER_PROFILING", "plan": ["CUSTOMER_PROFILING"]}],
        ),
        ALL,
    )

    assert set(chosen) == {"PAID_MEDIA_MANAGEMENT", "CUSTOMER_PROFILING"} and chosen["CUSTOMER_PROFILING"] == "GOAL_SKILL"


def test_an_unverified_prerequisite_is_not_loaded_for_the_skill_that_needs_it_but_stays_on_the_catalogue() -> None:
    needs = views(
        {"WEBSITE_DEVELOPMENT": "RECOMMEND_ONLY", "CUSTOMER_PROFILING": "RUNNABLE_NOW"},
        {"WEBSITE_DEVELOPMENT": ["CUSTOMER_PROFILING"]},
    )
    assert shortlist(Signals(latest="I want a new website"), needs) == {"WEBSITE_DEVELOPMENT": "OWNER_WORDS"}
    offered = {item["skillId"] for item in real_index().available(needs, DRAFT, ["WEBSITE_DEVELOPMENT"])}
    assert "CUSTOMER_PROFILING" in offered


def test_a_turn_with_no_signal_loads_nothing_and_the_bounds_are_defaults_a_professional_sets_not_a_fixed_limit() -> None:
    assert shortlist(Signals(latest="Good morning, how are you?"), ALL) == {}
    everything = Signals(
        latest="listing website ads instagram leads customers", goals=[{"id": "g", "skill": "CUSTOMER_PROFILING"}]
    )

    assert len(shortlist(everything, ALL)) == 3  # the default
    assert len(shortlist(everything, ALL, maximum_skills=5)) == 5  # the professional's own bound
    assert real_index().maximum_skills == 3 and CEILING_SKILLS == 12  # a default and a backstop, not an architectural limit
    from_file = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    assert from_file["limits"]["maximumSkills"] == 3  # set by the professional's own index, where it can be changed without code


def test_the_limits_in_the_professionals_index_are_honoured_and_clamped_to_the_backstop(tmp_path: Path) -> None:
    document = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    document["limits"] = {"maximumSkills": 99, "maximumRequested": 5, "maximumCharacters": 100000}
    (tmp_path / "index.json").write_text(json.dumps(document), encoding="utf-8")
    index = ExpertiseIndex.from_directory(tmp_path / "index.json", DMA_LAYERS)

    assert (index.maximum_skills, index.maximum_requested, index.maximum_characters) == (CEILING_SKILLS, 5, 4000)


# ---- route 2: the reasoner discovers and asks, in the same turn --------------------------------------------------------------------------
PARAPHRASE = "People just walk straight past my shop and nobody rings us. What should I be doing about it?"  # names no skill, matches no topic


def test_a_paraphrase_that_names_no_skill_and_matches_no_topic_is_offered_to_the_reasoner_as_a_catalogue(tmp_path: Path) -> None:
    seen, _gate, _reply, _subject = run_turn(tmp_path, WAIT, owner_says=PARAPHRASE)
    request = seen[0]

    assert "expertise" not in request  # the platform's shortlist found nothing, and that does not end the discovery
    assert set(ids(request, "expertiseAvailable")) == SIX and all(item["consultWhen"] for item in request["expertiseAvailable"])
    assert all("guidance" not in item for item in request["expertiseAvailable"]) and set(request) <= REQUEST_KEYS


def stand_in_reasoner(wanted: list[str], answer: dict[str, Any] | None = None) -> Respond:
    """A scripted stand-in for the model's own judgement: on its first look it names the skills it needs from the catalogue, then it answers with the guidance
    in hand. It proves the mechanism; how well a real model understands a paraphrase is a live-model question this test does not answer."""

    def respond(request: dict[str, Any], number: int) -> dict[str, Any]:
        needs_it = [s for s in wanted if s in ids(request, "expertiseAvailable")]
        if needs_it:
            return {**WAIT, "needsExpertise": needs_it}
        return answer or WAIT

    return respond


def test_the_reasoner_asks_for_expertise_and_the_retrieved_guidance_is_in_its_next_request_in_the_same_turn(
    tmp_path: Path,
) -> None:
    final = {
        **WAIT,
        "text": "First make sure a nearby customer searching for you finds the right address and phone number, then we can look at the rest.",
    }
    seen, gate, reply, subject = run_turn(tmp_path, stand_in_reasoner(["LISTINGS_AND_CITATIONS"], final), owner_says=PARAPHRASE)
    first, second = seen
    asset = real_index().assets["LISTINGS_AND_CITATIONS"]

    assert len(seen) == 2 and "expertise" not in first and ids(first, "expertiseAvailable").count("LISTINGS_AND_CITATIONS") == 1
    assert (
        ids(second) == ["LISTINGS_AND_CITATIONS"] and second["expertise"][0]["guidance"] == asset.text
    )  # what was retrieved reached the next request
    assert "LISTINGS_AND_CITATIONS" not in ids(second, "expertiseAvailable")  # offered once, then loaded
    assert reply["reply"] == final["text"] and gate["gate"]["source"] == "MODEL" and reply["fallback"] is None
    assert "needsExpertise" not in json.dumps(gate)  # the request travels beside the step: the planner never sees it
    reasoning = [c for entry in subject.turn_log for c in entry["calls"] if c["kind"] == "reasoning"]
    assert (
        len(reasoning) == 2
        and reasoning[0]["expertise"] == []
        and [i["skillId"] for i in reasoning[1]["expertise"]] == ["LISTINGS_AND_CITATIONS"]
    )


def test_the_reasoner_can_ask_for_several_skills_and_only_asks_once_per_turn(tmp_path: Path) -> None:
    def always_asking(request: dict[str, Any], number: int) -> dict[str, Any]:
        return {
            **WAIT,
            "needsExpertise": ["WEBSITE_DEVELOPMENT", "LISTINGS_AND_CITATIONS", "PAID_MEDIA_MANAGEMENT", "LOCAL_LEAD_SOURCES"],
        }

    seen, _gate, reply, _subject = run_turn(tmp_path, always_asking, owner_says=PARAPHRASE)

    assert len(seen) == 2  # it asked, was answered, and the second answer stands even though it asked again: no loop
    assert ids(seen[1]) == [
        "WEBSITE_DEVELOPMENT",
        "LISTINGS_AND_CITATIONS",
        "PAID_MEDIA_MANAGEMENT",
    ]  # in the order asked, up to the professional's bound for requests
    assert reply["fallback"] is None


def test_a_request_for_a_skill_that_is_not_on_the_catalogue_or_is_already_loaded_is_not_answered_and_costs_no_second_call(
    tmp_path: Path,
) -> None:
    unknown: Respond = lambda request, number: {**WAIT, "needsExpertise": ["TELEPORTATION", "NOT_A_SKILL"]}  # noqa: E731
    seen, _gate, reply, _subject = run_turn(tmp_path / "unknown", unknown, owner_says=PARAPHRASE)
    loaded: Respond = lambda request, number: {**WAIT, "needsExpertise": ["WEBSITE_DEVELOPMENT"]}  # noqa: E731
    seen_loaded, _gate2, reply2, _s2 = run_turn(
        tmp_path / "loaded", loaded, owner_says="My website is slow.", verified=["CUSTOMER_PROFILING"]
    )

    assert len(seen) == 1 and reply["fallback"] is None
    assert len(seen_loaded) == 1 and ids(seen_loaded[0]) == ["WEBSITE_DEVELOPMENT"] and reply2["fallback"] is None


def test_with_the_switch_off_the_reasoner_cannot_ask_and_a_stray_request_is_ignored(tmp_path: Path) -> None:
    asking: Respond = lambda request, number: {**WAIT, "needsExpertise": ["WEBSITE_DEVELOPMENT"]}  # noqa: E731
    seen, gate, reply, _subject = run_turn(tmp_path, asking, owner_says="My website is slow.", expertise=False)

    assert len(seen) == 1 and "expertise" not in seen[0] and "expertiseAvailable" not in seen[0]
    assert reply["fallback"] is None and gate["gate"]["verdict"] == "ACCEPTED"


def test_a_recommend_only_skill_informs_the_advice_and_changes_no_authority(tmp_path: Path) -> None:
    asks_for_ads = stand_in_reasoner(["PAID_MEDIA_MANAGEMENT"])
    on, gate_on, _r1, _s1 = run_turn(tmp_path / "on", asks_for_ads, owner_says=PARAPHRASE, verified=["CUSTOMER_PROFILING"])
    off, gate_off, _r2, _s2 = run_turn(
        tmp_path / "off", WAIT, owner_says=PARAPHRASE, verified=["CUSTOMER_PROFILING"], expertise=False
    )
    ads_after = next(item for item in on[1]["admittedSkills"] if item["skillId"] == "PAID_MEDIA_MANAGEMENT")
    ads_off = next(item for item in off[0]["admittedSkills"] if item["skillId"] == "PAID_MEDIA_MANAGEMENT")

    assert ids(on[1]) == ["PAID_MEDIA_MANAGEMENT"] and on[1]["expertise"][0]["execution"] == "RECOMMEND_ONLY"
    assert (
        ads_after == ads_off and ads_after["execution"] == "RECOMMEND_ONLY"
    )  # the skill's view is the same with and without the guidance
    assert on[1]["eligibleCapabilities"] == off[0]["eligibleCapabilities"] and on[1]["actions"] == off[0]["actions"]
    assert gate_on["gate"]["verdict"] == gate_off["gate"]["verdict"] == "ACCEPTED"


def test_a_proposal_for_a_capability_that_cannot_run_is_still_refused_with_guidance_consulted(tmp_path: Path) -> None:
    decision = {**WAIT, "action": "PROPOSE", "capabilityId": "RUN_PAID_ADS", "text": "I will run your ads this week."}
    _seen, gate, _reply, _subject = run_turn(tmp_path, decision, owner_says="Please run ads for me")

    assert "CAPABILITY_NOT_DECLARED" in gate["gate"]["refusals"] and gate["proposalKinds"] == []  # guidance granted nothing


def test_unrelated_expertise_is_not_loaded_and_a_turn_that_consults_nothing_changes_only_by_the_offered_catalogue(
    tmp_path: Path,
) -> None:
    on, _g1, _r1, _s1 = run_turn(tmp_path / "on", WAIT, owner_says="Good morning, how are you?")
    off, _g2, _r2, _s2 = run_turn(tmp_path / "off", WAIT, owner_says="Good morning, how are you?", expertise=False)

    def strip(request: dict[str, Any]) -> dict[str, Any]:
        return {
            k: v for k, v in request.items() if k not in ("turnRef", "runId", "relationshipRef", "expertiseAvailable", "facts")
        }

    assert "expertise" not in on[0] and strip(on[0]) == strip(off[0])


def test_the_expertise_is_not_inserted_unless_the_professional_declares_it_on_and_names_a_status(tmp_path: Path) -> None:
    for name, statuses in (("none", []), ("other", ["APPROVED"])):
        seen, _gate, _reply, _subject = run_turn(tmp_path / name, WAIT, owner_says="My website is slow", statuses=statuses)

        assert "expertise" not in seen[0] and "expertiseAvailable" not in seen[0], name
    declaration = json.loads((CONTRACTS / "planner-declaration.v1.json").read_text(encoding="utf-8"))
    assert declaration["intelligence"]["expertise"] == "off" and declaration["intelligence"]["expertiseStatuses"] == []


def test_the_record_of_what_was_consulted_names_skill_layer_digest_status_and_reason_and_never_the_text() -> None:
    item = real_index().shortlist(Signals(latest="my website"), views({"WEBSITE_DEVELOPMENT": "RECOMMEND_ONLY"}), DRAFT)[0]
    record = item.for_record()

    assert record == {
        "skillId": "WEBSITE_DEVELOPMENT",
        "layer": "skill_website_development@1",
        "digest": item.digest,
        "status": "DRAFT_NOT_REVIEWED",
        "execution": "RECOMMEND_ONLY",
        "why": "OWNER_WORDS",
    }
    assert item.text not in json.dumps(record)


# ---- a rejected plan keeps the professional's advice, and what is given back is coherent --------------------------------------------------
PLAN = {
    **WAIT,
    "action": "PLAN",
    "candidateSkills": ["LOCAL_LEAD_SOURCES", "LISTINGS_AND_CITATIONS"],
}  # a skill placed before the one it needs
RELIES = (
    "Reply to directory enquiries within the hour. Local lead sources should come first. Then fix your listings and citations."
)


def test_the_advice_that_is_given_back_is_whole_the_sentence_leaning_on_the_removed_one_goes_with_it() -> None:
    assert (
        without_sentences_naming(RELIES, ["LOCAL_LEAD_SOURCES"]) == "Reply to directory enquiries within the hour."
    )  # "Then ..." leaned on what was removed
    assert without_sentences_naming(
        "Check your hours. Local lead sources matter. Your phone number must match everywhere.", ["LOCAL_LEAD_SOURCES"]
    ) == ("Check your hours. Your phone number must match everywhere.")  # an independent sentence after it stays
    assert (
        without_sentences_naming("Here is the plan:\nStart with local lead sources.\nThen listings.", ["LOCAL_LEAD_SOURCES"])
        == ""
    )  # the lead-in is not left dangling
    assert without_sentences_naming("Only local lead sources here.", ["LOCAL_LEAD_SOURCES"]) == ""
    assert (
        without_sentences_naming(
            "Good point. Local lead sources first. It will help. This is the key. And that is all.", ["LOCAL_LEAD_SOURCES"]
        )
        == ""
    )  # a fragment of the advice is not given back
    assert without_sentences_naming("Plain advice.", []) == "Plain advice."


def test_a_plan_the_sequence_check_rejects_gives_back_coherent_advice_and_starts_nothing(tmp_path: Path) -> None:
    _seen, gate, reply, _subject = run_turn(
        tmp_path,
        {**PLAN, "text": RELIES + " Keep the replies short."},
        owner_says="How do I get more customers?",
        verified=["CUSTOMER_PROFILING"],
    )

    assert "SKILL_PLAN_INVALID" in gate["gate"]["refusals"] and "PLAN_DOWNGRADED_TO_ADVICE" in gate["gate"]["refusals"]
    assert (
        gate["gate"]["source"] == "SALVAGE"
        and gate["action"] == "WAIT"
        and gate["proposalKinds"] == []
        and gate["ownerLineKinds"] == ["TEXT"]
    )
    assert (
        reply["reply"] == "Reply to directory enquiries within the hour. Keep the replies short."
    )  # whole, in order, nothing dangling
    assert "local lead sources" not in reply["reply"].lower() and "then" not in reply["reply"].lower().split()


def test_unsafe_wording_in_a_rejected_plan_is_not_forwarded(tmp_path: Path) -> None:
    text = "I guarantee you will get fifty more customers every week. Local lead sources should come first."
    _seen, gate, reply, _subject = run_turn(
        tmp_path, {**PLAN, "text": text}, owner_says="How do I get more customers?", verified=["CUSTOMER_PROFILING"]
    )

    assert "guarantee" not in reply["reply"].lower() and "fifty" not in reply["reply"].lower()
    assert gate["gate"]["source"] != "SALVAGE" and "PLAN_DOWNGRADED_TO_ADVICE" not in gate["gate"]["refusals"]


def test_when_nothing_coherent_is_left_nothing_is_forwarded(tmp_path: Path) -> None:
    _seen, gate, reply, _subject = run_turn(
        tmp_path,
        {**PLAN, "text": "Local lead sources should come first."},
        owner_says="More customers?",
        verified=["CUSTOMER_PROFILING"],
    )

    assert gate["gate"]["source"] != "SALVAGE" and reply["fallback"] is None
    assert "HOLDING_RESPONSE" in gate["gate"]["refusals"] and "lead sources" not in reply["reply"].lower()
    assert reply["reply"].startswith("I could not put a clear answer together just now, and I have not started anything.")


def test_the_helpers_are_deterministic_and_name_no_profession() -> None:
    both = {"LOCAL_LEAD_SOURCES": "RECOMMEND_ONLY", "LISTINGS_AND_CITATIONS": "RECOMMEND_ONLY"}
    assert invalid_skills(
        CATALOGUE, ["LOCAL_LEAD_SOURCES", "LISTINGS_AND_CITATIONS"], done={"CUSTOMER_PROFILING"}, availability=both
    ) == {"LOCAL_LEAD_SOURCES"}
    for module in ("skill_expertise.py", "skill_planning.py", "employed_model_port.py"):
        source = (ROOT / "src/professional-runtime/intelligence" / module).read_text(encoding="utf-8")
        assert not any(
            name in source for name in ("CUSTOMER_PROFILING", "WEBSITE_DEVELOPMENT", "digital-marketing", "DIGITAL_MARKETING")
        ), module


# ---- the layer, the pin and the production wiring -------------------------------------------------------------------------------------------
def test_the_new_layer_tells_the_model_the_platforms_choice_is_a_head_start_and_guidance_is_advice_only() -> None:
    layers = ROOT / "src/professional-runtime/intelligence/prompt-layers"
    old = (layers / "professional_reasoner.l4.v11.md").read_text(encoding="utf-8")
    new = (layers / "professional_reasoner.l4.v12.md").read_text(encoding="utf-8")

    assert "the platform's choice is only a head start" in new and "needsExpertise" in new and "not only the last message" in new
    assert (
        "guidance never lets you promise or start work you cannot start" in new
        and "still stands if the platform declines the plan" in new
    )
    assert new.startswith("# professional_reasoner@12") and old.splitlines()[2:4] == new.splitlines()[2:4]
    assert sealed_runner.PINS["reasoner_goal_driven"] == "professional_reasoner@15"


def test_the_production_loader_serves_the_index_it_is_given_and_nothing_when_there_is_none(tmp_path: Path) -> None:
    import trial_planner_runtime

    declared = tmp_path / "declared"
    (declared / "skill-layers").mkdir(parents=True)
    shutil.copy(INDEX_FILE, declared / "skill-expertise.v1.json")
    for path in [*DMA_LAYERS.glob("skill_*.l4.md"), *DMA_LAYERS.glob("expertise_*.md")]:
        shutil.copy(path, declared / "skill-layers" / path.name)

    assert set(trial_planner_runtime._expertise(declared).assets) == EVERY
    assert trial_planner_runtime._expertise(tmp_path / "absent") is None


def test_the_dockerfile_copies_the_index_the_six_layers_and_the_authored_expertise_files() -> None:
    dockerfile = (ROOT / "src/professional-runtime/Dockerfile").read_text(encoding="utf-8")

    assert "skill-expertise.v1.json" in dockerfile and "./agent-data/declared/skill-layers/" in dockerfile
    assert "prompt-layers/expertise_*.md" in dockerfile
    for asset in real_index().assets.values():
        name = asset.layer.split("@")[0]
        if name.startswith("skill_"):
            assert f"{name}.l4.md" in dockerfile
        else:
            assert name.startswith("expertise_") or name == "shared-only"


# ---- the evaluation keeps the layers apart ---------------------------------------------------------------------------------------------------
def test_understanding_selection_expertise_plans_and_execution_are_reported_separately() -> None:
    gate = {
        "action": "WAIT",
        "gate": {"verdict": "ACCEPTED", "source": "SALVAGE", "refusals": ["SKILL_PLAN_INVALID", "PLAN_DOWNGRADED_TO_ADVICE"]},
    }
    calls = [
        {
            "kind": "reasoning",
            "rawFull": "```json\n" + json.dumps({"action": "PLAN", "candidateSkills": []}) + "\n```",
            "expertise": [{"skillId": "WEBSITE_DEVELOPMENT"}],
        }
    ]
    layers = sealed_runner.classify_turn(calls, "Fix your listings and citations first, then the website.", gate, HELD)

    assert (
        layers["understanding"] == ["LISTINGS_AND_CITATIONS"] and layers["structuredSelection"] == []
    )  # said in words, absent from the field: not read as no understanding
    assert (
        layers["expertiseConsulted"] == ["WEBSITE_DEVELOPMENT"]
        and layers["planAccepted"] is False
        and layers["planDowngradedToAdvice"] is True
    )
    assert layers["executionProposed"] is False and layers["customerReceivedAResponse"] is True


@pytest.fixture(autouse=True)
def _restore_runtime() -> Any:
    original = employed_runtime.run_employed_turn
    yield
    assert employed_runtime.run_employed_turn is original
