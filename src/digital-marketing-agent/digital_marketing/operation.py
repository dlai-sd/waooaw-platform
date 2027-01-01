"""WC-174 DMA behaviour for the three modes: proposals the platform stores as suggestions, never actions."""

# Implements: work-contracts/WC-174-agent-operation-modes-calendar-and-dma-journey.md WC174-R006, R008, R011, R013, R014, R016, R021
# Implements: work-contracts/WC-176-customer-journeys-registration-trial-hire-and-pages.md WC176-R009
# Implements: work-contracts/WC-197-customer-portal-conversation-and-workbench-redesign.md WC197-R009
# Implements: architecture/reference/agents/digital-marketing-agent.md §Skill 2 (content planning), §3.21 (theme cascade)
# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.3, §6.4 (WC220-R061, WC220-R062)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004, R007, R008
# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R002, R003, R004
# Constitutional basis: C-058, C-061, C-062, C-063, C-071, C-094

from __future__ import annotations

import calendar
import copy
import hashlib
import re
from datetime import date, timedelta
from typing import Any
from urllib.parse import urlparse

from .address_choice import address_reply, language_of
from .connect_intent import asks_to_connect
from .conversation_read import answer_line_in, ask_in, concern_question, not_read_line, reflect_line, specifics, still_need_line
from .employment import _load_json
from .goal_guard import JudgementInvalid
from .goal_data import GoalDataInvalid, load_goal_words
from .goal_reader import GoalsInvalid, goal_id_for, goals_requested, goals_turn, normalised_goal_state
from .goal_turn import goal_flow
from .owner_message import item, owner_message
from .picture import (
    clean_refs,
    findings_are_confirmed,
    next_ask,
    observations_from_facts,
    picture_view,
    planner_context_fields,
    planner_question,
)
from .planner_learning import clean_lessons, fold_ledger_lessons
from .puzzle import PuzzleDeclarationInvalid, load_induction_pack, localized, normalised_states, resolve_domain
from .skills import SkillInputDenied, _is_private_host
from .understanding import (
    REGISTRATION_EVIDENCE_REF,
    UnderstandingInvalid,
    confirmed_requirement_refs,
    load_checks,
    open_question_piece,
    run_payload_turn,
    understanding_requested,
)

SENSITIVE_LAYERS = frozenset({"RELIGION", "POLITICS"})
ALWAYS_SUGGESTED_LAYERS = ("FESTIVAL", "LOCAL", "SEASON")
LAYER_FIT = {
    "SPORT": frozenset({"fitness", "sports", "restaurant", "cafe", "gym"}),
    "ART": frozenset({"beauty", "design", "photography", "education", "boutique", "studio"}),
}
MAXIMUM_CANDIDATES = 200
MAXIMUM_REPLY_SENTENCE = 390
MAXIMUM_PROPOSALS = 100
_IDENTIFIER = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_UNSAFE_TEXT = re.compile(r"[<>{}`\\]")

# One platform's style, tuned per platform while the message stays the same.
PLATFORM_STYLE: dict[str, dict[str, Any]] = {
    "FACEBOOK": {"limit": 600, "hashtags": 2, "tone": "warm"},
    "INSTAGRAM": {"limit": 300, "hashtags": 5, "tone": "visual"},
    "WHATSAPP_BUSINESS": {"limit": 250, "hashtags": 0, "tone": "personal"},
    "YOUTUBE": {"limit": 500, "hashtags": 3, "tone": "descriptive"},
    "LINKEDIN": {"limit": 700, "hashtags": 3, "tone": "professional"},
    "GOOGLE_BUSINESS": {"limit": 300, "hashtags": 0, "tone": "factual"},
}
DEFAULT_STYLE = {"limit": 280, "hashtags": 0, "tone": "plain"}
UNAPPROVED_CLAIMS = ("best", "guaranteed", "#1", "100%", "cure", "no.1", "number one")
UNSAFE_TERMS = ("hate", "kill", "attack", "abuse", "slur")
STORY_DURATION_SECONDS = {"INSTAGRAM": 30, "FACEBOOK": 45, "YOUTUBE": 60, "LINKEDIN": 45}
PLAN_LEVELS = ("MASTER_THEME", "WEEKLY_THEME", "INDIVIDUAL_THEME", "STORY")
GOAL_TEMPLATES = {
    "CUSTOMER_PROFILING": ("A confirmed profile, kept current", "CUSTOMER_CONFIRMATION", "MONTHLY"),
    "CONTENT_STRATEGY_AND_CALENDAR": ("A reviewed plan every month", "PLATFORM_OWNER_RECORD", "MONTHLY"),
    "SOCIAL_CONTENT_CREATION_AND_PUBLISHING": ("Approved posts published on time", "PLATFORM_OWNER_RECORD", "WEEKLY"),
    "VISUAL_AND_VIDEO_CONTENT": ("Pictures and short videos that fit each post", "PLATFORM_OWNER_RECORD", "MONTHLY"),
    "MARKETING_PERFORMANCE_AND_IMPROVEMENT": ("Results read against every goal", "PLATFORM_OWNER_RECORD", "MONTHLY"),
}


def _key(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:24]


def _text(value: Any, *, maximum: int, code: str) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or _UNSAFE_TEXT.search(value):
        raise SkillInputDenied(code)
    return value.strip()


def _iso(value: Any, code: str) -> date:
    try:
        return date.fromisoformat(str(value))
    except ValueError as error:
        raise SkillInputDenied(code) from error


def _public_https(url: Any, code: str) -> str:
    parsed = urlparse(str(url))
    if parsed.scheme != "https" or not parsed.hostname or _is_private_host(parsed.hostname):
        raise SkillInputDenied(code)
    return str(url)


def suggest_layers(business_domain: str, requested: tuple[str, ...] = ()) -> list[str]:
    """Layers that fit the business. A sensitive layer is suggested only when the customer asked for it."""
    domain = business_domain.strip().lower()
    layers = list(ALWAYS_SUGGESTED_LAYERS)
    layers.extend(layer for layer, domains in LAYER_FIT.items() if domain in domains)
    layers.extend(layer for layer in requested if layer in SENSITIVE_LAYERS)
    return layers


def research_calendar_events(payload: dict[str, Any]) -> dict[str, Any]:
    """Ranks candidate events the platform read through the governed tool registry; this never reads anything itself."""
    profile = payload.get("profile")
    enabled = payload.get("enabledLayers")
    window = payload.get("window")
    candidates = payload.get("candidates")
    if not isinstance(profile, dict) or not isinstance(enabled, list) or not isinstance(window, dict):
        raise SkillInputDenied("DMA_CALENDAR_INPUT_INVALID")
    if not isinstance(candidates, list) or len(candidates) > MAXIMUM_CANDIDATES:
        raise SkillInputDenied("DMA_CALENDAR_CANDIDATES_INVALID")
    domain = _text(profile.get("businessDomain"), maximum=80, code="DMA_CALENDAR_PROFILE_INVALID")
    location = _text(profile.get("location"), maximum=120, code="DMA_CALENDAR_PROFILE_INVALID").lower()
    language = str(profile.get("language", "")).lower()
    start, end = _iso(window.get("start"), "DMA_CALENDAR_WINDOW_INVALID"), _iso(window.get("end"), "DMA_CALENDAR_WINDOW_INVALID")
    if end < start or (end - start).days > 400:
        raise SkillInputDenied("DMA_CALENDAR_WINDOW_INVALID")
    layers_on = {str(layer) for layer in enabled}
    fits = set(suggest_layers(domain))

    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            raise SkillInputDenied("DMA_CALENDAR_CANDIDATES_INVALID")
        candidate_id = _text(candidate.get("candidateId"), maximum=120, code="DMA_CALENDAR_CANDIDATE_INVALID")
        layer = str(candidate.get("layer", ""))
        if not _IDENTIFIER.match(layer):
            raise SkillInputDenied("DMA_CALENDAR_CANDIDATE_INVALID")
        day = _iso(candidate.get("date"), "DMA_CALENDAR_CANDIDATE_INVALID")
        title = _text(candidate.get("title"), maximum=160, code="DMA_CALENDAR_CANDIDATE_INVALID")
        url = _public_https(candidate.get("sourceUrl"), "DMA_CALENDAR_SOURCE_FORBIDDEN")
        # Nothing is suggested on a layer the customer has off, and a sensitive layer is never on by default.
        if layer not in layers_on:
            withheld.append({"candidateId": candidate_id, "code": "LAYER_OFF"})
            continue
        if not start <= day <= end:
            withheld.append({"candidateId": candidate_id, "code": "OUTSIDE_WINDOW"})
            continue
        locality = str(candidate.get("locality", "")).lower()
        score = 0.5
        reasons = [f"Falls on the {layer.lower()} layer you switched on"]
        if layer in fits:
            score += 0.2
            reasons.append(f"fits a {domain.lower()} business")
        if locality and locality in location:
            score += 0.2
            reasons.append(f"happens in {candidate.get('locality')}")
        if language and language == str(candidate.get("language", "")).lower():
            score += 0.1
            reasons.append("matches your language")
        if layer in SENSITIVE_LAYERS:
            reasons.append("content on this layer always needs your approval")
        proposals.append(
            {
                "proposalKey": _key("event", candidate_id),
                "kind": "EVENT",
                "layer": layer,
                "title": title,
                "startDate": day.isoformat(),
                "sourceRef": url,
                "reason": "; ".join(reasons) + ".",
                "confidence": round(min(score, 1.0), 2),
                "payload": {"observedAt": str(candidate.get("observedAt", "")), "approvalGated": layer in SENSITIVE_LAYERS},
            }
        )
    proposals.sort(key=lambda item: (-item["confidence"], item["startDate"], item["proposalKey"]))
    return {
        "kind": "CALENDAR_EVENT_PROPOSALS",
        "proposals": proposals[:MAXIMUM_PROPOSALS],
        "withheld": withheld,
        "suggestedLayers": suggest_layers(domain),
        "sideEffects": [],
    }


def build_plan_level(payload: dict[str, Any]) -> dict[str, Any]:
    """Builds one level of the plan tree. A level is built only under a parent the customer approved."""
    level = payload.get("level")
    if level not in PLAN_LEVELS:
        raise SkillInputDenied("DMA_PLAN_LEVEL_INVALID")
    month = str(payload.get("month", ""))
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise SkillInputDenied("DMA_PLAN_MONTH_INVALID")
    year, number = int(month[:4]), int(month[5:])
    first = date(year, number, 1)
    last = date(year, number, calendar.monthrange(year, number)[1])
    events = [str(event) for event in payload.get("eventTitles", []) if isinstance(event, str)][:8]
    platforms = [str(value) for value in payload.get("platforms", []) if isinstance(value, str)] or ["FACEBOOK"]
    parent = payload.get("parent")
    if level != PLAN_LEVELS[0]:
        if not isinstance(parent, dict) or parent.get("level") != PLAN_LEVELS[PLAN_LEVELS.index(level) - 1]:
            raise SkillInputDenied("DMA_PLAN_PARENT_REQUIRED")
        if parent.get("approved") is not True:
            raise SkillInputDenied("DMA_PLAN_PARENT_NOT_APPROVED")
        parent_key = _text(parent.get("key"), maximum=120, code="DMA_PLAN_PARENT_REQUIRED")
        parent_title = _text(parent.get("title"), maximum=160, code="DMA_PLAN_PARENT_REQUIRED")
    else:
        parent_key, parent_title = None, ""

    nodes: list[dict[str, Any]] = []
    if level == "MASTER_THEME":
        titles = events[:3] or [f"{first.strftime('%B')} focus"]
        title = f"{first.strftime('%B')}: {titles[0]}"
        nodes.append(_node(level, title, f"Built from {len(events)} calendar events and your profile.", first, last, None))
    elif level == "WEEKLY_THEME":
        starts = [first + timedelta(days=7 * index) for index in range(5) if first + timedelta(days=7 * index) <= last]
        for index, start in enumerate(starts):
            end = min(start + timedelta(days=6), last)
            focus = events[index] if index < len(events) else parent_title
            nodes.append(_node(level, f"Week {index + 1}: {focus}", f"Supports {parent_title}.", start, end, parent_key))
    elif level == "INDIVIDUAL_THEME":
        start = _iso(payload.get("weekStart"), "DMA_PLAN_WEEK_INVALID")
        for index, platform in enumerate(platforms[:4]):
            nodes.append(
                _node(
                    level,
                    f"{parent_title} on {platform.title()}",
                    f"One idea for {platform.title()}.",
                    start + timedelta(days=index),
                    start + timedelta(days=index),
                    parent_key,
                    platform,
                )
            )
    else:
        platform = str(payload.get("platform", platforms[0]))
        actors = [str(value) for value in payload.get("actors", []) if isinstance(value, str)] or ["The owner and the team"]
        duration = STORY_DURATION_SECONDS.get(platform, 30)
        start = _iso(payload.get("date"), "DMA_PLAN_DATE_INVALID")
        screenplay = [f"Open on {actors[0]}.", f"Show {parent_title} in a real moment.", "Close with one clear invitation."]
        node = _node(level, f"Story: {parent_title}", " ".join(screenplay), start, start, parent_key, platform)
        node["payload"].update({"actors": actors, "screenplay": screenplay, "durationSeconds": duration})
        nodes.append(node)
    return {"kind": "PLAN_LEVEL_PROPOSALS", "level": level, "proposals": nodes, "sideEffects": []}


def _node(
    level: str, title: str, body: str, start: date, end: date, parent_key: str | None, platform: str | None = None
) -> dict[str, Any]:
    return {
        "proposalKey": _key("node", level, title, start.isoformat(), parent_key or ""),
        "kind": "PLAN_NODE",
        "levelId": level,
        "parentProposalKey": parent_key,
        "title": title[:160],
        "body": body,
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "platformId": platform.upper() if platform else None,
        "payload": {},
    }


def create_platform_drafts(payload: dict[str, Any]) -> dict[str, Any]:
    """One approved story becomes a draft per platform: same message, platform style, review checks before the customer sees it."""
    story = payload.get("story")
    platforms = payload.get("platforms")
    brand = payload.get("brand", {})
    rights = payload.get("rights", {})
    if not isinstance(story, dict) or not isinstance(platforms, list) or not platforms or not isinstance(brand, dict):
        raise SkillInputDenied("DMA_DRAFT_INPUT_INVALID")
    message = _text(story.get("message"), maximum=900, code="DMA_DRAFT_MESSAGE_INVALID")
    title = _text(story.get("title"), maximum=160, code="DMA_DRAFT_TITLE_INVALID")
    layer = story.get("layer")
    enabled = {str(value) for value in payload.get("enabledLayers", [])}
    component = payload.get("componentId")
    approved_claims = tuple(str(value).lower() for value in brand.get("approvedClaims", []))
    banned = tuple(str(value).lower() for value in brand.get("bannedWords", []))
    uses_likeness = bool(story.get("usesLikeness", False))
    keywords = [word for word in re.findall(r"[A-Za-z]{4,}", title)][:5]

    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, Any]] = []
    for platform in platforms:
        platform_id = str(platform).upper()
        style = PLATFORM_STYLE.get(platform_id, DEFAULT_STYLE)
        hashtags = [f"#{word.capitalize()}" for word in keywords[: style["hashtags"]]]
        text = message if len(message) <= style["limit"] else message[: style["limit"] - 1].rstrip() + "…"
        if hashtags:
            text = (text + "\n" + " ".join(hashtags))[: max(style["limit"], len(text))]
        lowered = text.lower()
        checks = [
            {"checkId": "BRAND_VOICE", "passed": not any(word in lowered for word in banned), "detail": "No banned words."},
            {
                "checkId": "CLAIMS",
                "passed": all(claim in approved_claims for claim in UNAPPROVED_CLAIMS if claim in lowered),
                "detail": "Only approved claims.",
            },
            {
                "checkId": "RIGHTS_AND_LIKENESS",
                "passed": (not uses_likeness) or bool(rights.get("likenessConsent")),
                "detail": "Likeness has consent (C-058).",
            },
            {
                "checkId": "CONTENT_SAFETY",
                "passed": not any(term in lowered for term in UNSAFE_TERMS)
                and (layer is None or layer not in SENSITIVE_LAYERS or layer in enabled),
                "detail": "Safe and on a layer you chose (C-061).",
            },
            {"checkId": "PLATFORM_FIT", "passed": len(text) <= style["limit"] + 40, "detail": f"Fits {platform_id.title()}."},
        ]
        failed = [check["checkId"] for check in checks if not check["passed"]]
        if failed:
            # A draft that fails a check is never shown to the customer.
            withheld.append({"platformId": platform_id, "failedChecks": failed})
            continue
        proposals.append(
            {
                "proposalKey": _key("draft", platform_id, title, message),
                "kind": "CONTENT",
                "layer": layer,
                "title": f"{title} ({platform_id.title()})",
                "body": text,
                "platformId": platform_id,
                "componentId": component,
                "payload": {"reviewChecks": checks, "tone": style["tone"], "hashtags": hashtags},
            }
        )
    media = _media_state(payload)
    return {"kind": "PLATFORM_DRAFT_PROPOSALS", "proposals": proposals, "withheld": withheld, "media": media, "sideEffects": []}


def _media_state(payload: dict[str, Any]) -> dict[str, Any]:
    if not payload.get("wantsMedia"):
        return {"state": "NOT_REQUESTED"}
    if payload.get("mediaProviderAuthorized") is not True:
        return {"state": "NOT_ENABLED_YET", "message": "Pictures and short videos are not enabled yet. Nothing was attempted."}
    # B1 produces asset metadata only; the provider call itself is the platform's, never this image's.
    return {"state": "METADATA_ONLY", "message": "Asset details recorded; the platform generates it under an authorized rate."}


def _packaged_induction_requirements(engagement_mode: Any) -> list[dict[str, Any]]:
    """The first turn of a Trial: nothing is confirmed yet except the mode the platform itself decided."""
    mode_is_known = engagement_mode in {"TRIAL", "LIVE"}
    return [
        {
            "ref": item["requirementRef"],
            "label": item["label"],
            "state": "CONFIRMED" if mode_is_known and item["requirementRef"] == "DMA-IND-001" else "MISSING",
            "mandatory": item["mandatoryRule"] == "ALWAYS",
        }
        for item in _load_json("induction-requirements.v1.json")["requirements"]
    ]


def _profile_labels(findings: Any) -> list[dict[str, Any]]:
    labels = []
    for finding in findings if isinstance(findings, list) else []:
        if not isinstance(finding, dict):
            raise SkillInputDenied("DMA_INDUCTION_FINDING_INVALID")
        label = _text(finding.get("value"), maximum=160, code="DMA_INDUCTION_FINDING_INVALID")
        ref = _text(finding.get("requirementRef"), maximum=64, code="DMA_INDUCTION_FINDING_INVALID")
        labels.append(
            {
                "proposalKey": _key("label", ref, label),
                "kind": "PROFILE_LABEL",
                "title": label,
                "reason": f"Found from {finding.get('source', 'your public pages')}; confirm it or correct it.",
                "sourceRef": _public_https(finding["source"], "DMA_INDUCTION_FINDING_INVALID")
                if str(finding.get("source", "")).startswith("http")
                else None,
                "confidence": float(finding.get("confidence", 0.6)),
                "payload": {"requirementRef": ref, "group": str(finding.get("group", "Business"))},
            }
        )
    return labels


def _induction_summary_state(requirements: list[Any], unanswered: list[Any]) -> str:
    open_items = [item for item in requirements if isinstance(item, dict) and item.get("state") != "CONFIRMED"]
    mandatory_ok = not any(item.get("mandatory") for item in open_items)
    unknown = [
        item
        for item in requirements
        if isinstance(item, dict) and item.get("state") in {"MISSING", "STALE", "CONFLICTED", "UNKNOWN"}
    ]
    if mandatory_ok and not unanswered and not unknown:
        return "READY"
    return "PARTIAL" if mandatory_ok and not unanswered else "INCOMPLETE"


def _with_ledger_lessons(payload: dict[str, Any]) -> dict[str, Any]:
    """R049: the lessons the improvement ledger holds join the goal state's own, so the next draft is shaped by what the owner's edits taught.
    Only on a goal turn that already carries a goal state or a tab; a ledger read never turns an induction turn into a goal turn."""
    planner = payload.get("planner")
    lessons = clean_lessons(planner.get("lessons")) if isinstance(planner, dict) and planner.get("enabled") is True else []
    if not lessons:
        return payload
    state = normalised_goal_state(payload.get("goalState"))
    state["learned"] = fold_ledger_lessons(state["learned"], lessons)
    return {**payload, "goalState": state}


def _trial_words_to_read(payload: dict[str, Any]) -> bool:
    """A Trial turn that carries the customer's words is always read into the puzzle; counting turns never stands in for reading them."""
    text = payload.get("customerText")
    return payload.get("engagementMode") == "TRIAL" and isinstance(text, str) and bool(text.strip())


def _lower_first(text: str) -> str:
    return text[:1].lower() + text[1:]


def _planner_asked_piece(payload: dict[str, Any]) -> str | None:
    """WC223-R002: with the planner on, the question last asked was an ask card, so the piece the customer is answering is the card's piece:
    the piece the rules would have asked if it is still an ask, otherwise the best ask. The Professional Runtime may send `askedPieceId` itself."""
    states, planner = payload.get("pieceStates"), payload.get("planner")
    if not isinstance(planner, dict) or not (states is None or isinstance(states, dict)):
        return None
    try:
        pack = load_induction_pack(resolve_domain(payload)["domain"])
        normalised = normalised_states(pack, states)
        view = picture_view(
            pack,
            normalised,
            declined=[ask for ask in planner.get("declinedAsks", []) if isinstance(ask, str)][:64],
            observation_failed=[piece for piece in planner.get("observationFailed", []) if isinstance(piece, str)][:64],
            findings_confirmed=planner.get("findingsConfirmed") is True,
        )
    except PuzzleDeclarationInvalid:
        return None
    if all(state["state"] == "WAIT" for state in normalised.values()):
        return None
    rules = open_question_piece(pack, normalised)
    ask = next((entry for entry in view["asks"] if entry["pieceId"] == rules), None) or next_ask(view)
    return ask["pieceId"] if ask else rules


def _ask_text(piece: dict[str, Any] | None, turn: int, language: str = "en") -> str:
    """One plain question for a piece, in the pack's own words where it declares them, wrapped differently on consecutive turns. Hindi and
    Marathi come from the contract's own asks (the pack's words are English only); a piece with no such ask is asked in English."""
    replies = load_checks().replies
    if piece is None:
        return "Please say it again, or point at the piece."
    declared = piece.get("ask")
    ask = (
        declared["en"]
        if isinstance(declared, dict) and isinstance(declared.get("en"), str)
        else replies["askFallback"].format(label=_lower_first(piece["label"]["en"]))
    )
    if language != "en" and ask_in(piece["pieceId"], language, "") != "":
        return ask_in(piece["pieceId"], language, ask)
    wrappers = replies["askWrappers"]
    return wrappers[turn % len(wrappers)].format(ask=ask, askLower=_lower_first(ask))


def _goal_item(goal: dict[str, Any]) -> str:
    measure = next((m for m in load_goal_words()["measures"] if m["measureId"] == goal["measureId"]), None)
    words = measure["perMonth"]["en"] if measure else "a month"
    return load_checks().replies["goalItem"].format(amount=goal["amount"], measure=words)


def _read_goals_from_words(payload: dict[str, Any], turn_id: str) -> dict[str, Any] | None:
    """With no model reading the words, a number tied to a measure ('40 enquiries in a month') is proposed as a goal: PROPOSED, never confirmed.
    The owner confirms it on the goal tab. A model result or failure in the payload means a model already read the words, so nothing is added.
    Returns the new goal state (only when a goal was newly placed), the newly placed goals, and whether any goal was read at all."""
    text = payload.get("customerText")
    if (
        payload.get("readerResult") is not None
        or payload.get("readerFailure") is not None
        or not isinstance(text, str)
        or not text.strip()
    ):
        return None
    try:
        run = goals_turn(payload.get("goalState"), text, turn_id=turn_id, induction_approved=False)
    except (GoalsInvalid, GoalDataInvalid, UnderstandingInvalid):
        return None
    read = [entry for entry in run["accepted"] if entry.get("kind") == "GOAL"]
    placed = [run["state"]["goals"][goal_id_for(entry["measureId"])] for entry in read if entry.get("placed") == "PLACED"]
    return {"state": run["state"] if placed else None, "placed": placed, "seen": bool(read)}


def _reflection(
    pack: dict[str, Any],
    outcome: dict[str, Any],
    goals: dict[str, Any] | None,
    turn: int,
    items: int = 4,
    language: str = "en",
    *,
    allow_nothing: bool = True,
) -> str:
    """What was read from the customer's words, said first and plainly: what they told me, what is only my guess, or that nothing could be read.
    It names at most `items` pieces (and up to three things of a list) and never says the profile is ready; only the board's confirmed pieces can do that."""
    replies = load_checks().replies
    labels = {piece["pieceId"]: localized(piece["label"], language) for piece in pack["induction"]["pieces"]}
    states = outcome["pieceStates"]
    from_registration = {piece_id for piece_id, state in states.items() if state["evidenceRef"] == REGISTRATION_EVIDENCE_REF}
    new = (set(outcome["recent"]["landed"]) | set(outcome["recent"]["found"])) - from_registration
    told: list[str] = []
    guessed: list[str] = []
    for fact in outcome["result"]["facts"]:
        if fact["pieceId"] not in new or not fact["value"] or fact["status"] == "UNCLEAR":
            continue
        # Only a list of things (services, customers) is split into items; a place such as "Viman Nagar, Pune" or a name keeps its own commas.
        shown = (
            specifics(fact["value"], language)
            if fact["pieceId"] not in {"where", "name", "kind", "site", "ig", "fb", "yt", "wa"}
            else fact["value"]
        )
        entry = f"{_lower_first(labels.get(fact['pieceId'], fact['pieceId']))}: {_clip_words(shown)}"
        (guessed if fact["status"] in ("INFERRED", "OBSERVED") else told).append(entry)
    guessed += [_goal_item(goal) for goal in (goals or {"placed": []})["placed"]]
    told, guessed = told[:items], guessed[: max(items - len(told[:items]), 1 if guessed else 0)]
    parts = []
    if told:
        parts.append(reflect_line("told", language, items="; ".join(told)))
    if guessed:
        parts.append(reflect_line("picked", language, items="; ".join(guessed)))
    if not parts and allow_nothing:
        if outcome["accepted"] or (goals and goals["seen"]):
            names: list[str] = []
            for entry in outcome["accepted"]:
                name = _lower_first(labels[entry["pieceId"]]) if entry["pieceId"] in labels else None
                if name and name not in names:
                    names.append(name)
            if language != "en":
                nothing = (
                    [reflect_line("nothingNew", language, items=" ".join(names[:2]))]
                    if names
                    else [reflect_line("nothingNewPlain", language)]
                )
            else:
                nothing = (
                    [line.format(items=" and ".join(names[:2])) for line in replies["nothingNew"]]
                    if names
                    else replies["nothingNewPlain"]
                )
        elif language != "en":
            nothing = [reflect_line("nothingRead", language)]
        else:
            nothing = replies["nothingReadKnown"] if from_registration else replies["nothingRead"]
        parts.append(nothing[turn % len(nothing)])
    return " ".join(parts)


_ANSWER_LINES = {
    "CONFIRMED": "answerConfirmed",
    "CLEARED": "answerCleared",
    "ALREADY": "answerAlready",
    "NEEDS_WORDS": "answerNeedsWords",
    "UNSURE": "answerUnsure",
    "SKIPPED": "answerSkipped",
}


def _answer_line(pack: dict[str, Any], outcome: dict[str, Any], turn: int, value_limit: int = 60, language: str = "en") -> str:
    """WC-221 G-02: the line for a yes or no said about one tile; it names the tile and, when confirmed, the value that stays."""
    answered = outcome.get("answered")
    if not answered:
        return ""
    piece = next((p for p in pack["induction"]["pieces"] if p["pieceId"] == answered["pieceId"]), None)
    if piece is None:
        return ""
    label = localized(piece["label"], language)
    value = _clip_words(outcome["pieceStates"][answered["pieceId"]]["value"] or "", value_limit)
    local = answer_line_in(answered["result"], language) if language != "en" else None
    if local is not None:
        return local.format(label=_lower_first(label), Label=label, value=value)
    variants = load_checks().replies[_ANSWER_LINES[answered["result"]]]
    return variants[turn % len(variants)].format(label=_lower_first(label), Label=label, value=value)


def _still_need_line(pack: dict[str, Any], piece_id: str, turn: int, language: str = "en") -> str:
    """WC-221 G-05: the same question is never asked twice in a row without saying why; the reason is the pack's own link text for the asked piece
    (WC223-R002: never another piece's), and the line is plain where the pack has no reason in the customer's language."""
    link = next((entry for entry in pack["induction"].get("links", []) if entry.get("from") == piece_id), None)
    reason = link["reason"].get(language) if link and isinstance(link.get("reason"), dict) else None
    if isinstance(reason, str) and reason.strip():
        return still_need_line(_lower_first(reason.strip().rstrip(".")), language, turn)
    return still_need_line(None, language, turn)


def _clip_words(value: str, maximum: int = 60) -> str:
    """Within the limit, cut at a word and never inside one."""
    if len(value) <= maximum:
        return value
    head = value[: maximum - 1]
    if not value[maximum - 1].isspace() and " " in head:
        head = head.rsplit(" ", 1)[0]
    return head.rstrip(" ,;") + "…"


def _registration_line(outcome: dict[str, Any], turn: int) -> str:
    """D16: one warm line, said when the business name and kind the customer typed at registration are placed this turn, so they are never asked."""
    states = outcome["pieceStates"]
    placed = [
        piece_id
        for piece_id in ("name", "kind")
        if piece_id in outcome["recent"]["landed"]
        and states[piece_id]["evidenceRef"] == REGISTRATION_EVIDENCE_REF
        and states[piece_id]["value"]
    ]
    if not placed:
        return ""
    key = "registered" if len(placed) == 2 else "registeredName" if placed == ["name"] else "registeredKind"
    variants = load_checks().replies[key]
    return variants[turn % len(variants)].format(
        name=_clip_words(states["name"]["value"] or "") if "name" in placed else "",
        kind=_clip_words(states["kind"]["value"] or "") if "kind" in placed else "",
    )


def _understood_induction_turn(payload: dict[str, Any], requirements: list[Any]) -> dict[str, Any]:
    """WC220-R062: the customer's words are read into pieces; a requirement is confirmed by what the pieces say, never by counting turns.

    WC220-R024, R026 to R030, R049: with a goal tab asked for (`tab` GOALS or OPERATIONS, or a stored `goalState`) the words belong to the
    goal reader instead, and the GOALS, PROFILE, PLAN and PREVIEW outputs of that tab are returned additively after the PUZZLE."""
    on_goal_tab = goals_requested(payload)
    language = language_of(payload.get("language"))
    planner_on = isinstance(payload.get("planner"), dict) and payload["planner"].get("enabled") is True
    if planner_on and not on_goal_tab and payload["planner"].get("observedFacts"):
        # What the planner already read goes to the reader as observations, routed to a piece only where the domain pack says so.
        read_pack = load_induction_pack(resolve_domain(payload)["domain"])
        payload = {
            **payload,
            "observations": [
                *(payload.get("observations") or []),
                *observations_from_facts(read_pack, payload["planner"]["observedFacts"]),
            ],
        }
    puzzle_payload = (
        {
            **{k: v for k, v in payload.items() if k not in ("readerResult", "readerFailure")},
            "customerText": "",
            "pointedPieceId": None,
        }
        if on_goal_tab
        else payload
    )
    if planner_on and not on_goal_tab and not isinstance(puzzle_payload.get("askedPieceId"), str):
        asked_piece = _planner_asked_piece(puzzle_payload)
        if asked_piece is not None:
            puzzle_payload = {**puzzle_payload, "askedPieceId": asked_piece}
    try:
        run = run_payload_turn(puzzle_payload)
    except (PuzzleDeclarationInvalid, UnderstandingInvalid) as error:
        raise SkillInputDenied("DMA_INDUCTION_INPUT_INVALID") from error
    pack, outcome, declaration = run["pack"], run["outcome"], run["declaration"]
    goals_read = None if on_goal_tab else _read_goals_from_words(payload, outcome["turnId"])
    words_said = isinstance(payload.get("customerText"), str) and bool(payload["customerText"].strip())
    turn_number = (
        payload["answeredTurns"]
        if isinstance(payload.get("answeredTurns"), int) and not isinstance(payload.get("answeredTurns"), bool)
        else 0
    )
    confirmed = confirmed_requirement_refs(pack, outcome["pieceStates"])
    requirements = copy.deepcopy(requirements)
    for requirement in requirements:
        if isinstance(requirement, dict) and requirement.get("ref") in confirmed:
            requirement["state"] = "CONFIRMED"
    labels = _profile_labels(payload.get("findings", []))
    question = outcome["nextQuestion"]
    next_question: dict[str, Any] | None = None
    if question:
        piece = next((p for p in pack["induction"]["pieces"] if p["pieceId"] == question["pieceId"]), None)
        next_question = {
            "requirementRef": piece["requirementRef"] if piece and piece.get("requirementRef") else None,
            "pieceId": question["pieceId"],
            "kind": "ASK_PIECE" if piece else "SAY_AGAIN",
            "reasonKey": question["reasonKey"],
            "skippable": question["skippable"],
            "text": _ask_text(piece, turn_number, language),
        }
    # R020: with the trial planner on, the question is an ask card for what cannot be observed, never for what was declined.
    registration_line = "" if on_goal_tab else _registration_line(outcome, turn_number)
    planner = payload.get("planner")
    if (
        next_question is None
        and words_said
        and not on_goal_tab
        and not (isinstance(planner, dict) and planner.get("enabled") is True)
    ):
        # Words came in and nothing could be placed, so every piece is still waiting: ask the first piece the pack needs, one plain question.
        first = next(
            (p for p in pack["induction"]["pieces"] if p["needed"] and outcome["pieceStates"][p["pieceId"]]["state"] == "WAIT"),
            None,
        )
        if first is not None:
            next_question = {
                "requirementRef": first.get("requirementRef"),
                "pieceId": first["pieceId"],
                "kind": "ASK_PIECE",
                "reasonKey": "ask.reason." + first["pieceId"],
                "skippable": bool(first["optional"]),
                "text": _ask_text(first, turn_number, language),
            }
    planner_view: dict[str, Any] | None = None
    previous_piece = (
        puzzle_payload.get("askedPieceId")
        if isinstance(puzzle_payload.get("askedPieceId"), str)
        else outcome.get("previousPieceId")
    )

    def with_lead(candidate: dict[str, Any], *, concrete_only: bool) -> dict[str, Any]:
        """What was understood comes first, then the one question (the 1.1 owner message carries structure only, so it travels in the text).
        A lead that does not fit is made shorter by naming fewer things, never cut mid-sentence."""
        budget = MAXIMUM_REPLY_SENTENCE - len(candidate["text"]) - 1 - (len(registration_line) + 1 if registration_line else 0)
        for items, limit in ((4, 60), (2, 30), (1, 12)):
            lead = _answer_line(pack, outcome, turn_number, limit, language) or _reflection(
                pack, outcome, goals_read, turn_number, items, language, allow_nothing=not concrete_only
            )
            if lead and len(lead) <= budget:
                return {**candidate, "text": f"{lead} {candidate['text']}"}
        return candidate

    if not on_goal_tab and isinstance(planner, dict) and planner.get("enabled") is True:
        declined = [ask for ask in planner.get("declinedAsks", []) if isinstance(ask, str)][:64]
        failed = [piece for piece in planner.get("observationFailed", []) if isinstance(piece, str)][:64]
        planner_view = picture_view(
            pack,
            outcome["pieceStates"],
            declined=declined,
            observation_failed=failed,
            findings_confirmed=planner.get("findingsConfirmed") is True,
        )
        preferred = payload.get("preferredPieceId")
        if not isinstance(preferred, str):
            # WC236-R022: the runtime planner's chosen ask, when it names a question this turn's picture still asks, is the preference; the reader's
            # own preference (the payload's) and the question already pending keep priority, so the methodology stays with this skill.
            chosen = planner.get("plannerAskId")
            preferred = next(
                (ask["pieceId"] for ask in planner_view["asks"] if isinstance(chosen, str) and ask["askId"] == chosen), None
            )
        next_question = planner_question(
            planner_view,
            question["pieceId"] if question else None,
            language,
            preferred if isinstance(preferred, str) and len(preferred) <= 32 else None,
            previous_piece if isinstance(previous_piece, str) and not outcome.get("answered") else None,
        )
        if next_question is not None and words_said:
            asked_again = next((p for p in pack["induction"]["pieces"] if p["pieceId"] == next_question["pieceId"]), None)
            if (
                asked_again is not None
                and not outcome.get("answered")
                and previous_piece == next_question["pieceId"]
                and any(entry["pieceId"] == asked_again["pieceId"] for entry in outcome["unclear"])
            ):
                # WC223-R002: an answer that could not be read is said so, and the question comes again worded differently, never the same card twice.
                text = not_read_line(
                    localized(asked_again["label"], language).lower(),
                    _ask_text(asked_again, 0, language),
                    asked_again["pieceId"],
                    language,
                )
                next_question = {**next_question, "text": text}
            next_question = with_lead(next_question, concrete_only=True)
    elif next_question is not None and words_said and not on_goal_tab and not (outcome.get("choice") or {}).get("answered"):
        # G-05: the same question again in a row says why it is asked again, and is worded plainly. An answer that could not be read is said so
        # instead, with an example (WC223-R002), and the reason is always the asked piece's own.
        again_piece = next((p for p in pack["induction"]["pieces"] if p["pieceId"] == next_question["pieceId"]), None)
        unread = False
        if again_piece is not None and not outcome.get("answered") and previous_piece == next_question["pieceId"]:
            asking = _ask_text(again_piece, 0, language)
            unread = any(entry["pieceId"] == again_piece["pieceId"] for entry in outcome["unclear"])
            if unread:
                text = not_read_line(localized(again_piece["label"], language).lower(), asking, again_piece["pieceId"], language)
            else:
                text = f"{_still_need_line(pack, next_question['pieceId'], turn_number, language)} {asking}"
            next_question = {**next_question, "text": text}
        if not unread:
            next_question = with_lead(next_question, concrete_only=False)
    said = (
        None
        if on_goal_tab
        else address_reply(pack, outcome, language_of(payload.get("language")), turn_number, MAXIMUM_REPLY_SENTENCE)
    )
    if said is not None and said["mode"] == "ASK":
        # WC222-R004, R008: an address that cannot be read, or the top-three choice, is the turn's one question; the plain line replaces the rest.
        asked = next((p for p in pack["induction"]["pieces"] if p["pieceId"] == said["pieceId"]), None)
        next_question = {
            "requirementRef": asked.get("requirementRef") if asked else None,
            "pieceId": said["pieceId"],
            "kind": "ASK_PIECE",
            "reasonKey": said["reasonKey"],
            "skippable": True,
            "text": said["text"],
        }
    elif (
        said is not None
        and next_question is not None
        and len(said["text"]) + len(next_question["text"]) + 1 <= MAXIMUM_REPLY_SENTENCE
    ):
        next_question = {**next_question, "text": f"{said['text']} {next_question['text']}"}
    exception = None if on_goal_tab else outcome.get("exception")
    if exception is not None:
        # WC223-R003: what could not be verified, or a name that differs, is the turn's one question, after a line on what was understood.
        for value_limit, reason_limit, suggestion_limit in ((60, 140, 80), (40, 90, 50), (25, 50, 30)):
            raised = {
                **exception,
                "value": _clip_words(exception["value"], value_limit),
                "other": _clip_words(exception["other"] or "", value_limit),
                "reason": _clip_words(exception["reason"], reason_limit),
                "suggestion": _clip_words(exception["suggestion"], suggestion_limit) if exception["suggestion"] else None,
            }
            text = concern_question(raised, language)
            if len(text) <= MAXIMUM_REPLY_SENTENCE:
                break
        lead = _reflection(pack, outcome, goals_read, turn_number, 4, language, allow_nothing=False)
        if lead and len(lead) + len(text) + 1 <= MAXIMUM_REPLY_SENTENCE:
            text = f"{lead} {text}"
        flagged = next((p for p in pack["induction"]["pieces"] if p["pieceId"] == exception["pieceId"]), None)
        next_question = {
            "requirementRef": flagged.get("requirementRef") if flagged else None,
            "pieceId": exception["pieceId"],
            "kind": "ASK_PIECE",
            "reasonKey": "ask.check." + exception["pieceId"],
            "skippable": False,
            "text": text,
        }
        registration_line = ""
    if (
        registration_line
        and next_question is not None
        and len(registration_line) + len(next_question["text"]) < MAXIMUM_REPLY_SENTENCE
    ):
        # D16: what the customer typed at registration is said once, first, in one warm line before the one question.
        next_question = {**next_question, "text": f"{registration_line} {next_question['text']}"}
    # R049: every turn outcome is a learning record (no text), returned for the caller to write to the improvement ledger.
    learning = list(outcome["learning"])
    if not on_goal_tab:
        learning.append(
            {
                "signal": "TURN_OUTCOME",
                "turnId": outcome["turnId"],
                "tab": "INDUCT",
                "outcome": str(outcome["status"]),
                "counts": {
                    "accepted": len(outcome["accepted"]),
                    "dropped": len(outcome["dropped"]),
                    "refused": len(outcome["refused"]),
                },
            }
        )
    result: dict[str, Any] = {
        "kind": "INDUCTION_TURN",
        "opening": None,
        "labels": labels,
        "nextQuestion": next_question,
        "summaryState": _induction_summary_state(requirements, []),
        "outputs": [declaration],
        "understanding": outcome["result"],
        "pieceStates": outcome["pieceStates"],
        "waitReason": outcome["waitReason"],
        "confirmedRequirementRefs": sorted(confirmed),
        "learning": learning,
        "sideEffects": [],
    }
    if goals_read and goals_read["state"] is not None:
        # A goal read from free text is only proposed; the owner confirms it on the goal tab.
        result["goalState"] = goals_read["state"]
    if (offer := asks_to_connect(payload.get("customerText"))) is not None:
        # Offered, never done: the web shows the connection card, and the owner chooses on Google's own screen.
        result["offerConnection"] = offer
    if planner_view is not None:
        # The planner's context for its next wake: the domain it ran on (the resolved pack, never a default), what it can still observe, what it may
        # ask and which conditions hold. A reference is offered only where the platform registered one for the piece.
        flavours = pack["induction"].get("momentFlavours", {})
        result["plannerContext"] = {
            "domain": str(pack.get("domain", "")),
            "domainFlavours": {k: v for k, v in flavours.items() if isinstance(k, str) and isinstance(v, str)}
            if isinstance(flavours, dict)
            else {},
            "pictureState": planner_view["state"],
            "toObserve": list(planner_view["toObserve"]),
            "findingsConfirmed": findings_are_confirmed(pack, outcome["pieceStates"]),
            **planner_context_fields(planner_view, pack, clean_refs(planner.get("refs"))),
        }
    if on_goal_tab:
        try:
            flow = goal_flow(_with_ledger_lessons(payload), outcome["pieceStates"])
        except (GoalDataInvalid, GoalsInvalid, JudgementInvalid, PuzzleDeclarationInvalid, UnderstandingInvalid) as error:
            raise SkillInputDenied("DMA_GOAL_INPUT_INVALID") from error
        result["outputs"] = [declaration, *flow["outputs"]]
        result["goalState"] = flow["goalState"]
        result["goalFlow"] = flow["goalFlow"]
        result["calibration"] = flow["calibration"]
        result["learning"] = learning + flow["learning"]
        if flow["question"]:
            result["nextQuestion"] = {
                "requirementRef": None,
                "pieceId": flow["question"].get("pieceId"),
                "kind": flow["question"]["kind"],
                "reasonKey": flow["question"]["key"],
                "skippable": bool(flow["question"].get("skippable", False)),
                "text": flow["question"]["text"],
            }
        elif flow["goalFlow"]["tab"] != "INDUCT":
            result["nextQuestion"] = None
    return result


def induction_turn(payload: dict[str, Any]) -> dict[str, Any]:
    """One focused conversation turn: what is already found, labels to confirm, and exactly one new question.

    When the payload carries `pieceStates` and/or `pointedPieceId` (with the customer's words in `customerText`) the turn reads
    the words into the induction puzzle (`understanding.run_payload_turn`) and returns `outputs` (a PUZZLE OutputDeclaration list)
    and `understanding` (the UnderstandingResult). In a Trial a requirement is never confirmed by counting answered turns."""
    requirements = payload.get("requirements")
    if requirements is None:
        requirements = _packaged_induction_requirements(payload.get("engagementMode"))
    findings = payload.get("findings", [])
    platforms = payload.get("platforms", [])
    trust = payload.get("trust", {})
    if not isinstance(requirements, list) or not requirements:
        raise SkillInputDenied("DMA_INDUCTION_INPUT_INVALID")
    answered_turns = payload.get("answeredTurns")
    if answered_turns is not None and (
        not isinstance(answered_turns, int) or isinstance(answered_turns, bool) or answered_turns < 0
    ):
        raise SkillInputDenied("DMA_INDUCTION_INPUT_INVALID")
    if understanding_requested(payload) or goals_requested(payload) or _trial_words_to_read(payload):
        return _understood_induction_turn(payload, requirements)
    if answered_turns and payload.get("engagementMode") != "TRIAL":
        # WC197-R009, deprecated for a Trial (WC220-R062): each earlier customer message answered one question, so the next
        # open question is asked. A Trial confirms only through `understanding`.
        answered = 0
        for item in sorted(
            (
                item
                for item in requirements
                if isinstance(item, dict) and item.get("mandatory") and item.get("state") != "CONFIRMED"
            ),
            key=lambda item: str(item.get("ref")),
        ):
            if answered == answered_turns:
                break
            item["state"] = "CONFIRMED"
            answered += 1
    first_turn = bool(payload.get("firstTurn", answered_turns is not None and answered_turns == 0))
    labels = _profile_labels(findings)
    open_items = [item for item in requirements if isinstance(item, dict) and item.get("state") != "CONFIRMED"]
    mandatory_open = sorted((item for item in open_items if item.get("mandatory")), key=lambda item: str(item.get("ref")))
    unanswered = [item for item in platforms if isinstance(item, dict) and not item.get("answer")]
    purpose_explained = bool(trust.get("purposeExplained")) if isinstance(trust, dict) else False
    question: dict[str, Any] | None = None
    for item in mandatory_open:
        # D06: a sensitive item is asked only after its purpose has been explained.
        if item.get("sensitive") and not purpose_explained:
            question = {
                "requirementRef": item["ref"],
                "kind": "EXPLAIN_PURPOSE",
                "text": f"Before I ask about {item['label']}, here is why it helps and how it is kept safe.",
            }
        else:
            label = str(item["label"]).lower()
            question = {"requirementRef": item["ref"], "kind": "ASK", "text": f"Please tell me about your {label}."}
        break
    if question is None and unanswered:
        label = str(unanswered[0].get("label", "this platform"))
        question = {
            "platformId": unanswered[0].get("platformId"),
            "kind": "ASK_PLATFORM",
            "text": f"Is your business on {label}? Present or not present is fine.",
        }
    unknown = [
        item
        for item in requirements
        if isinstance(item, dict) and item.get("state") in {"MISSING", "STALE", "CONFLICTED", "UNKNOWN"}
    ]
    mandatory_ok = not mandatory_open
    if mandatory_ok and not unanswered and not unknown:
        state = "READY"
    elif mandatory_ok and not unanswered:
        state = "PARTIAL"
    else:
        state = "INCOMPLETE"
    return {
        "kind": "INDUCTION_TURN",
        "opening": "Here is what I already found about your business."
        if first_turn and labels
        else (
            "Thank you. To keep this, add it under Our Business."
            if answered_turns and payload.get("engagementMode") != "TRIAL"
            else None
        ),
        "labels": labels,
        "nextQuestion": question,
        "summaryState": state,
        "sideEffects": [],
    }


def enrich_public_footprint(payload: dict[str, Any]) -> dict[str, Any]:
    """Turns facts the platform read from public pages into findings the customer can see, correct and remove."""
    facts = payload.get("facts")
    if not isinstance(facts, list) or len(facts) > MAXIMUM_PROPOSALS:
        raise SkillInputDenied("DMA_ENRICHMENT_INPUT_INVALID")
    registry_allowed = payload.get("registryAllowed") is True
    findings, withheld = [], []
    for fact in facts:
        if not isinstance(fact, dict):
            raise SkillInputDenied("DMA_ENRICHMENT_FACT_INVALID")
        fact_id = _text(fact.get("factId"), maximum=120, code="DMA_ENRICHMENT_FACT_INVALID")
        basis = str(fact.get("basis", ""))
        if basis not in {"PUBLIC_PAGE", "GOOGLE_LISTING", "REGISTRY", "OPEN_DATA"}:
            raise SkillInputDenied("DMA_ENRICHMENT_BASIS_INVALID")
        if basis in {"REGISTRY", "OPEN_DATA"} and not registry_allowed:
            withheld.append({"factId": fact_id, "code": "LAWFUL_BASIS_NOT_DECIDED"})
            continue
        findings.append(
            {
                "proposalKey": _key("finding", fact_id),
                "kind": "FINDING",
                "title": _text(fact.get("label"), maximum=160, code="DMA_ENRICHMENT_FACT_INVALID"),
                "body": _text(fact.get("value"), maximum=500, code="DMA_ENRICHMENT_FACT_INVALID"),
                "sourceRef": _public_https(fact.get("sourceUrl"), "DMA_ENRICHMENT_SOURCE_FORBIDDEN"),
                "reason": {
                    "PUBLIC_PAGE": "Published openly on a public page.",
                    "GOOGLE_LISTING": "Published openly on the business listing.",
                    "REGISTRY": "Public registry read under the Founder's lawful-use decision.",
                    "OPEN_DATA": "Open government data read under the Founder's lawful-use decision.",
                }[basis],
                "confidence": round(float(fact.get("confidence", 0.5)), 2),
                "payload": {"basis": basis, "observedAt": str(fact.get("observedAt", ""))},
            }
        )
    return {"kind": "PUBLIC_FOOTPRINT_FINDINGS", "proposals": findings, "withheld": withheld, "sideEffects": []}


def propose_goals(payload: dict[str, Any]) -> dict[str, Any]:
    """A goal per skill with the fields D06 requires before any live work: baseline, target, evidence source, cadence, authority."""
    skills = payload.get("skills")
    baselines = payload.get("baselines", {})
    authority = str(payload.get("authorityState", "CUSTOMER_APPROVAL"))
    if not isinstance(skills, list) or not skills or not isinstance(baselines, dict):
        raise SkillInputDenied("DMA_GOALS_INPUT_INVALID")
    proposals = []
    for skill in skills:
        if skill not in GOAL_TEMPLATES:
            raise SkillInputDenied("DMA_GOALS_SKILL_INVALID")
        target, source, cadence = GOAL_TEMPLATES[skill]
        baseline = str(baselines.get(skill, "Not measured yet"))
        proposals.append(
            {
                "proposalKey": _key("goal", skill),
                "kind": "GOAL",
                "title": target,
                "sourceRef": source,
                "payload": {
                    "skillId": skill,
                    "baseline": baseline,
                    "target": target,
                    "evidenceSource": source,
                    "cadence": cadence,
                    "authorityState": authority,
                },
            }
        )
    return {"kind": "GOAL_PROPOSALS", "proposals": proposals, "sideEffects": []}


def build_digest(payload: dict[str, Any]) -> dict[str, Any]:
    """The monthly digest and the two-month review: goal against baseline and now, one recommendation, at most one request."""
    goals = payload.get("goals")
    month = str(payload.get("month", ""))
    if not isinstance(goals, list) or not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month):
        raise SkillInputDenied("DMA_DIGEST_INPUT_INVALID")
    rows, behind = [], []
    for goal in goals:
        if not isinstance(goal, dict) or goal.get("skillId") not in GOAL_TEMPLATES:
            raise SkillInputDenied("DMA_DIGEST_GOAL_INVALID")
        measured = goal.get("current") is not None
        if measured and goal.get("pace") is not None and float(goal["pace"]) < 0.6:
            behind.append(goal["skillId"])
        rows.append(
            {
                "skillId": goal["skillId"],
                "baseline": goal.get("baseline"),
                "current": goal.get("current") if measured else "Not measured",
                "howToMeasure": None if measured else "Connect a source that records it, or tell me the figure.",
                "source": goal.get("source"),
                "freshness": goal.get("freshness"),
            }
        )
    worked = [str(item) for item in payload.get("whatWorked", []) if isinstance(item, str)][:3]
    recommendation = str(payload.get("recommendation", "")) or (
        f"Do more of: {worked[0]}." if worked else "Keep the plan as it is this month."
    )
    request = str(payload.get("request", "")) or None
    changes = [
        {"skillId": change["skillId"], "target": str(change["target"])}
        for change in payload.get("goalChanges", [])
        if isinstance(change, dict) and change.get("skillId") in GOAL_TEMPLATES and change.get("target")
    ][:2]
    review_due = bool(payload.get("twoMonthReview", False))
    return {
        "kind": "MONTHLY_DIGEST",
        "proposals": [
            {
                "proposalKey": _key("digest", month),
                "kind": "DIGEST",
                "title": f"{month} digest" + (" and two-month review" if review_due else ""),
                "body": recommendation,
                "payload": {
                    "month": month,
                    "rows": rows,
                    "recommendation": recommendation,
                    "request": request,
                    "goalChanges": changes,
                    "behindPace": sorted(set(behind)),
                },
            }
        ],
        "sideEffects": [],
    }


# ---------------------------------------------------------------------------------------------------------------------
# WC-212 tool loop (ADR-062): an operation that must observe before it answers is written as pure step functions.
# `start` returns the tools it needs and the state to resume from, `resume` finishes from the results. It is never a
# generator: DMA keeps no state between calls, so any replica resumes from `continuation.state` alone.
# ---------------------------------------------------------------------------------------------------------------------
OBSERVATION_BASIS = {
    "google.place_public": "GOOGLE_LISTING",
    "site.audit": "PUBLIC_PAGE",
    "youtube.public": "PUBLIC_PAGE",
    "instagram.connected_media": "CONNECTED_ACCOUNT",
}
MAXIMUM_OBSERVATIONS = 4
_QUESTION = re.compile(r"^[a-z_]{3,64}$")
_OBSERVATION_PURPOSES = frozenset(
    {"customer_profiling", "competitive_intelligence", "google_profile_skill", "set_up_health", "performance_review"}
)


def _plain(value: Any, maximum: int = 500) -> str:
    return _UNSAFE_TEXT.sub("", str(value)).strip()[:maximum]


def enrichment_start(payload: dict[str, Any], request: Any) -> dict[str, Any] | None:
    """Plan the reads: what the owner said (context.read) and each named public or connected source (observe.read).

    Returns None when the payload carries no `observations`: the operation then runs as in 1.0.0 on the facts in the
    payload, so a platform without the loop loses nothing.
    """
    observations = payload.get("observations")
    if observations is None:
        return None
    if not isinstance(observations, list) or not 1 <= len(observations) <= MAXIMUM_OBSERVATIONS:
        raise SkillInputDenied("DMA_ENRICHMENT_INPUT_INVALID")
    purpose = payload.get("purpose", "customer_profiling")
    if purpose not in _OBSERVATION_PURPOSES:
        raise SkillInputDenied("DMA_ENRICHMENT_INPUT_INVALID")
    requests = [request("context.read", {"kinds": ["facts"]}, "none", "what the owner has said", False, "c")]
    plan = []
    for index, observation in enumerate(observations, 1):
        if not isinstance(observation, dict) or observation.get("source") not in OBSERVATION_BASIS:
            raise SkillInputDenied("DMA_ENRICHMENT_SOURCE_FORBIDDEN")
        question, target = observation.get("question"), observation.get("target")
        if not isinstance(question, str) or not _QUESTION.fullmatch(question) or not isinstance(target, dict) or len(target) > 4:
            raise SkillInputDenied("DMA_ENRICHMENT_INPUT_INVALID")
        args: dict[str, Any] = {"source": observation["source"], "target": target, "question": question, "purpose": purpose}
        for optional in ("window", "freshness"):
            if optional in observation:
                args[optional] = observation[optional]
        requests.append(request("observe.read", args, "read", f"read {observation['source']}", False, f"o{index}"))
        plan.append({"id": requests[-1]["id"], "source": observation["source"], "question": question})
    return {"state": {"op": "PUBLIC_ENRICHMENT", "contextId": requests[0]["id"], "plan": plan}, "tool_requests": requests}


def enrichment_resume(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """Findings from what was observed, and the owner's own words beside it: both are shown, neither is judged."""
    context = results.get(state["contextId"], {})
    said = {
        fact["key"]: fact["value"]
        for fact in (context.get("data", {}).get("facts", []) if context.get("status") in {"OK", "PARTIAL"} else [])
        if isinstance(fact, dict) and fact.get("provenance") == "OWNER_SAID" and isinstance(fact.get("key"), str)
    }
    proposals: list[dict[str, Any]] = []
    observed_items: list[dict[str, Any]] = []
    unknown_items: list[dict[str, Any]] = []
    evidence: list[str] = []
    if context.get("status") not in {"OK", "PARTIAL"}:
        unknown_items.append(item("context.unavailable"))
    for entry in state["plan"]:
        result = results.get(entry["id"], {})
        data = result.get("data", {}) if isinstance(result.get("data"), dict) else {}
        facts = [fact for fact in data.get("facts", []) if isinstance(fact, dict) and isinstance(fact.get("key"), str)]
        if result.get("status") not in {"OK", "PARTIAL"} or data.get("status") not in {"ok", "partial"} or not facts:
            unknown_items.append(
                item(
                    "source.unavailable",
                    {"source": entry["source"], "status": _plain(data.get("status", result.get("status", "unknown")), 40)},
                )
            )
            continue
        topic = entry["question"]
        observed_at = _plain(data.get("observedAt", ""), 40)
        for fact in facts:
            fact_evidence = _plain(fact.get("evidence", ""), 256)
            evidence.extend([fact_evidence] if fact_evidence else [])
            proposals.append(
                {
                    "proposalKey": _key("finding", entry["source"], fact["key"], _plain(fact.get("value"), 80)),
                    "kind": "FINDING",
                    "title": _plain(fact["key"]).replace("_", " ").capitalize()[:160] or "Finding",
                    "body": _plain(fact.get("value")) or "None",
                    "sourceRef": fact_evidence or entry["source"],
                    "reason": f"Read from {entry['source']}.",
                    "confidence": 0.8,
                    "payload": {
                        "type": "PUBLIC_FOOTPRINT_FINDING",
                        "basis": OBSERVATION_BASIS[entry["source"]],
                        "observedAt": observed_at,
                    },
                }
            )
            observed_items.append(
                item(
                    "fact.observed",
                    {
                        "topic": topic,
                        "key": _plain(fact["key"], 64),
                        "value": _plain(fact.get("value"), 120),
                        "source": entry["source"],
                    },
                )
            )
        if topic in said:
            proposals.append(
                {
                    "proposalKey": _key("said-observed", entry["source"], topic),
                    "kind": "FINDING",
                    "title": f"{topic.replace('_', ' ').capitalize()}: said and observed",
                    "body": f"You said {_plain(said[topic], 120)}; the read shows {', '.join(_plain(f['key'], 40) + ' ' + _plain(f.get('value'), 40) for f in facts[:3])}.",
                    "sourceRef": entry["source"],
                    "reason": "Both are kept so you can see them side by side.",
                    "confidence": 0.8,
                    "payload": {
                        "type": "SAID_VS_OBSERVED",
                        "topic": topic,
                        "said": {"value": said[topic], "provenance": "OWNER_SAID"},
                        "observed": {
                            "value": {fact["key"]: fact.get("value") for fact in facts},
                            "provenance": "OBSERVED",
                            "evidence": _plain(facts[0].get("evidence", entry["source"]), 256),
                        },
                    },
                }
            )
            observed_items.insert(0, item("fact.said", {"topic": topic, "value": _plain(said[topic], 120)}))
    proposals = proposals[:MAXIMUM_PROPOSALS]
    return {
        "kind": "PUBLIC_FOOTPRINT_FINDINGS",
        "proposals": proposals,
        "withheld": [],
        "ownerMessage": owner_message(
            observed=observed_items,
            unknown=unknown_items,
            next_step=item("findings.review", {"count": len(proposals)}) if proposals else item("findings.none"),
            evidence_refs=evidence,
        ),
        "sideEffects": [],
    }
