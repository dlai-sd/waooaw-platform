"""Skill P9, presence builder: the Day 0 plan, the Day 1 kit of text and the guided sign-up steps. The owner creates every account."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §Skill P9 (sections 2 to 10, SK-P9-R001 to R016)
# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.4 and §4.7 (declared tools, OwnerMessage)
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from .owner_message import item, owner_message
from .skill_support_b import (
    Request,
    Requester,
    confirmed_facts,
    finish,
    fold,
    guarded,
    held_code,
    invented_facts,
    key,
    llm_request,
    loop_required,
    not_ready,
    observation,
    pinned_layers,
    plain,
    planned,
    policy_batch,
    policy_stamp,
    policy_verdict,
    proposal,
    range_from_basis,
    ref_of,
    usable_data,
)
from .skills import SkillInputDenied

SKILL_ID = "PRESENCE_BUILDER"
SKILL_VERSION = "1.0.0"
PLAN = "PLAN_PRESENCE"
KIT = "PREPARE_PRESENCE_KIT"
GUIDE = "GUIDE_SETUP_STEP"
KINDS = {PLAN: "PRESENCE_PLAN", KIT: "PRESENCE_KIT", GUIDE: "SETUP_GUIDANCE"}
PHASES = {PLAN: ("O", "I", "E", "S", "A"), KIT: ("I", "E", "A"), GUIDE: ("O", "I", "E", "A", "M")}
DEFAULT_LAYERS = {"L3": "domain_beauty_artist@1", "L4": "skill_presence_builder@1"}
# Tool name -> required. Pack section 2 lists no observe.read for PLAN_PRESENCE but sections 3 and 8 read the named targets with it,
# and no ledger.read for GUIDE_SETUP_STEP although SK-P9-R008 reads the ledger first: both are declared here.
TOOLS: dict[str, dict[str, bool]] = {
    PLAN: {"context.read": False, "ledger.read": False, "observe.read": False, "llm.complete": False, "policy.check": False},
    KIT: {"context.read": False, "llm.complete": False, "policy.check": False},
    GUIDE: {"context.read": False, "ledger.read": False, "llm.complete": False, "policy.check": False},
}
CHANNELS = ("google_business", "instagram", "facebook")
FIELD = re.compile(r"^(name_options|bio|description|category|keywords|post_[1-9])$")
MAXIMUM_DRAFTS = 16
CREATE_REQUEST = "CREATE_ACCOUNTS_FOR_ME"
OWNER_EVENTS = frozenset(
    {
        "HANDLE_TAKEN",
        "VERIFICATION_CODE_REQUESTED",
        "ACCOUNT_CREATED",
        "PRESSED_ALLOW",
        "CHECK_CONNECTIONS",
        "STUCK",
        "CHOSE_NAME",
    }
)
LADDER = (
    {"rung": "names_and_handles_chosen", "due": "day_2"},
    {"rung": "page_instagram_google_created_by_owner", "due": "day_5"},
    {"rung": "all_connected_80_percent_complete", "due": "day_7"},
)
REACH_METRIC = "reach_30d"
# The decided line of G9-6 is code `setup.you_create_you_allow`; its words are in contracts/prompt-layers/skill_presence_builder.wording.json.
SETUP_LINE = "setup.you_create_you_allow"
_NAMED_SOURCES = (
    ("placeRef", "google.place_public", "place", "profile_fields"),
    ("siteRef", "site.audit", "site", "site_basics"),
    ("youtubeRef", "youtube.public", "channel", "channel_basics"),
)
_SELECTABLE = frozenset({"google.place_public", "site.audit", "youtube.public"})


def _decline(op: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    """When the owner asks the agent to create the accounts: a plain refusal that offers guidance and proposes nothing."""
    if payload.get("ownerRequest") != CREATE_REQUEST:
        return None
    not_agreed = op == KIT and payload.get("planAgreed") is not True
    output = not_ready(
        KINDS[op],
        "owner_creates_accounts",
        observed=[item(SETUP_LINE), item("request.declined_create_accounts")],
        next_step=item("guide.offer"),
        status="NOT_READY" if not_agreed else "DECLINED",
    )
    return output


def _gate(op: str, payload: dict[str, Any]) -> dict[str, Any] | None:
    declined = _decline(op, payload)
    if declined is not None:
        return declined
    if op == KIT and payload.get("planAgreed") is not True:
        return not_ready(KINDS[op], "plan_not_agreed", observed=[item(SETUP_LINE)], next_step=item("plan.agree_first"))
    return None


def _fallback(op: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def handler(payload: dict[str, Any]) -> dict[str, Any]:
        return _gate(op, payload) or loop_required(KINDS[op])

    return handler


def _next(state: dict[str, Any], phase: str, **changes: Any) -> dict[str, Any]:
    return {**state, "step": state["step"] + 1, "phase": phase, **changes}


# ---- PLAN_PRESENCE ---------------------------------------------------------------------------------------------------------
def _plan_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    if _gate(PLAN, payload) is not None:
        return None
    layers = pinned_layers(payload, DEFAULT_LAYERS)
    build = guarded(request)
    named_raw = payload.get("named")
    named: dict[str, Any] = named_raw if isinstance(named_raw, dict) else {}
    requests = [
        build("ledger.read", {"skill": SKILL_ID, "days": 90}, "none", "what happened before for this business", False, "l"),
        build(
            "context.read", {"kinds": ["facts", "profile", "brand", "connections"]}, "none", "what the owner has said", False, "c"
        ),
    ]
    ids = {"ledger": requests[0]["id"], "context": requests[1]["id"]}
    for field, source, target_key, question in _NAMED_SOURCES:
        ref = named.get(field)
        if isinstance(ref, str) and ref.strip():  # only a target the owner named is read
            read = build(
                "observe.read",
                {"source": source, "target": {target_key: plain(ref, 120)}, "question": question, "purpose": "set_up_health"},
                "read",
                f"read the {target_key} the owner named",
                False,
                f"o{field[0]}",
            )
            requests.append(read)
            ids[field] = read["id"]
    limits = [{"code": "handle_not_checkable"}]
    limits.extend(
        {"code": "source_not_observable", "source": plain(name, 40)}
        for name in payload.get("wantedSources", [])
        if isinstance(name, str) and name not in _SELECTABLE
    )
    state = {
        "op": PLAN,
        "step": 1,
        "phase": "read",
        "layers": layers,
        "language": plain(payload.get("language", "en"), 35) or "en",
        "asOf": plain(payload.get("asOf", ""), 40),
        "ids": ids,
        "limits": limits,
    }
    return planned(state, requests)


def _channel_states(context: dict[str, Any] | None, public: dict[str, str]) -> dict[str, tuple[str, str | None, str]]:
    """Per channel: how it is known (connection fact, observation, owner word or not at all), its evidence and its provenance."""
    facts = confirmed_facts(context) | {
        fact["key"]: fact
        for fact in (context or {}).get("facts", [])
        if isinstance(fact, dict) and fact.get("provenance") == "OWNER_SAID" and isinstance(fact.get("key"), str)
    }
    connected = {
        entry["channel"]: entry
        for entry in (context or {}).get("connections", [])
        if isinstance(entry, dict) and entry.get("state") == "CONNECTED" and entry.get("channel") in CHANNELS
    }
    states: dict[str, tuple[str, str | None, str]] = {}
    for channel in CHANNELS:
        if channel in connected:
            states[channel] = ("CONNECTED", plain(connected[channel].get("evidence", f"connection:{channel}"), 256), "OBSERVED")
        elif channel in public:
            states[channel] = ("OBSERVED", public[channel], "OBSERVED")
        elif facts.get(f"has_{channel}", {}).get("value") is True:
            states[channel] = ("OWNER_SAID", f"fact:has_{channel}", "OWNER_SAID")
        elif facts.get("has_no_accounts", {}).get("value") is True:
            states[channel] = ("NONE", "fact:has_no_accounts", "OWNER_SAID")
        else:
            states[channel] = ("UNKNOWN", None, "OWNER_SAID")
    return states


def _plan_resume(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if state["phase"] == "order":
        return _plan_finish(state, _order_from_model(state, results.get(state["modelId"])))
    ids = state["ids"]
    limits = list(state["limits"])
    context = usable_data(results.get(ids["context"]))
    if context is None:
        limits.append({"code": "context_unavailable"})
    public: dict[str, str] = {}
    place = observation(results.get(ids.get("placeRef", "")))
    if place is not None:
        public["google_business"] = plain(next(iter(place[0].values()))["evidence"], 256)
    for field in ("siteRef", "youtubeRef"):
        if field in ids and observation(results.get(ids[field])) is None:
            limits.append({"code": "own_side_missing", "source": field.removesuffix("Ref")})
    ledger = usable_data(results.get(ids["ledger"]))
    channels = _channel_states(context, public)
    carried = {
        "limits": limits,
        "channels": {name: list(value) for name, value in channels.items()},
        "adult": _adult_confirmed(context),
        "prediction": range_from_basis(ledger, REACH_METRIC, "people", 30),
    }
    to_create = [name for name in CHANNELS if channels[name][0] in {"NONE", "OWNER_SAID", "OBSERVED"}]
    if len(to_create) >= 2:
        requester = Requester(TOOLS[PLAN], state["step"] + 1)
        text = (
            "Choose which of these channels to set up first for this business: "
            + ", ".join(to_create)
            + ". Answer with the order."
        )
        request = llm_request(requester, state["layers"], text, state["language"], "the order to create the channels", "m")
        return planned(_next(state, "order", **carried, toCreate=to_create, modelId=request["id"]), [request])
    return _plan_finish({**state, **carried, "toCreate": to_create}, to_create)


def _adult_confirmed(context: dict[str, Any] | None) -> bool:
    fact = confirmed_facts(context).get("adult_account_holder")
    return bool(fact and fact.get("value") is True)


def _order_from_model(state: dict[str, Any], result: Any) -> list[str]:
    """The model's order if it is exactly a permutation of the channels still to create; otherwise the default order."""
    data = usable_data(result)
    order = data.get("order") if data else None
    wanted = state["toCreate"]
    if isinstance(order, list) and sorted(order) == sorted(wanted):
        return [str(name) for name in order]
    return list(wanted)


def _plan_finish(state: dict[str, Any], order: list[str]) -> dict[str, Any]:
    channels = {name: tuple(value) for name, value in state["channels"].items()}
    as_of = state["asOf"] or "not_dated"
    proposals: list[dict[str, Any]] = []
    steps = [(name, index) for index, name in enumerate(order, 1)]
    steps += [(name, len(order) + index) for index, name in enumerate((n for n in CHANNELS if channels[n][0] == "CONNECTED"), 1)]
    for channel, rank in steps:
        status, evidence, provenance = channels[channel]
        step, step_state = ("create_account", "OWNER_NEEDED") if status == "NONE" else ("connect_account", "OWNER_NEEDED")
        if status == "CONNECTED":
            step, step_state = "connected", "DONE"
        proposals.append(
            proposal(
                "FINDING",
                [PLAN, channel, step],
                f"{channel.replace('_', ' ').capitalize()}: {step.replace('_', ' ')}",
                {
                    "type": "PRESENCE_STEP_FINDING",
                    "skillId": SKILL_ID,
                    "operation": PLAN,
                    "channel": channel,
                    "step": step,
                    "state": step_state,
                    "order": rank,
                    "provenance": provenance,
                    "evidenceRefs": [str(evidence)],
                    "observedAt": as_of,
                },
                "A step the owner does; the text is prepared next.",
            )
        )
    known = [name for name in CHANNELS if channels[name][0] != "UNKNOWN"]
    if known:
        reached = sum(1 for name in known if channels[name][0] in {"CONNECTED", "OBSERVED"})
        baseline = "none" if all(channels[name][0] == "NONE" for name in known) else f"{reached}_of_{len(CHANNELS)}_channels"
        goal = {
            "type": "LADDER_GOAL",
            "skillId": SKILL_ID,
            "measure": "accounts_live_and_complete_within_7_days",
            "baseline": {"value": baseline, "provenance": "OWNER_SAID" if baseline == "none" else "OBSERVED"},
            "asOf": as_of,
            "source": "OWNER_SAID" if baseline == "none" else "CONNECTION_FACTS",
            "ladder": [dict(rung) for rung in LADDER],
            "target": "seven_days",
            "cadence": "WEEKLY",
            "authorityState": "CUSTOMER_APPROVAL",
        }
        proposals.append(
            proposal(
                "GOAL",
                [PLAN, "accounts"],
                "Accounts live and complete within 7 days",
                goal,
                "Baseline comes from what is connected or what you said.",
            )
        )
    limits = list(state["limits"])
    prediction = state.get("prediction")
    if prediction is not None:
        proposals.append(
            proposal(
                "PREDICTION",
                [PLAN, REACH_METRIC],
                "Expected reach in 30 days",
                {**prediction, "skillId": SKILL_ID, "operation": PLAN},
                "A range from a dated basis.",
            )
        )
    else:
        limits.append({"code": "data_not_enough"})
    unknown_channels = [name for name in CHANNELS if channels[name][0] == "UNKNOWN"]
    if not state["adult"]:
        ask: dict[str, Any] | None = item("plan.confirm_adult_account_holder")
    elif unknown_channels:
        ask = item("presence.tell_existing_channels", {"channel": unknown_channels[0]})
    else:
        ask = item("plan.agree")
    message = owner_message(
        observed=[
            item(SETUP_LINE),
            item("account.personal_never_converted"),
            *(
                item("channel.status", {"channel": name, "state": channels[name][0].lower()}, [str(channels[name][1])])
                for name in CHANNELS
                if channels[name][1]
            ),
        ],
        unknown=_limit_items(limits),
        ask=ask,
        next_step=item("plan.review", {"count": len(proposals)}),
    )
    return finish(KINDS[PLAN], "COMPLETE", proposals, message, limitations=[entry["code"] for entry in limits])


# ---- PREPARE_PRESENCE_KIT --------------------------------------------------------------------------------------------------
def _kit_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    if _gate(KIT, payload) is not None:
        return None
    layers = pinned_layers(payload, DEFAULT_LAYERS)
    channels = [name for name in payload.get("channels", CHANNELS) if name in CHANNELS] or list(CHANNELS)
    read = guarded(request)(
        "context.read", {"kinds": ["facts", "profile", "brand"]}, "none", "the facts the owner confirmed", False, "c"
    )
    state = {
        "op": KIT,
        "step": 1,
        "phase": "facts",
        "layers": layers,
        "language": plain(payload.get("language", "en"), 35) or "en",
        "contextId": read["id"],
        "channels": channels,
    }
    return planned(state, [read])


def _kit_resume(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    phase = state["phase"]
    if phase == "facts":
        facts = confirmed_facts(usable_data(results.get(state["contextId"])))
        if "business_name" not in facts:
            return not_ready(
                KINDS[KIT],
                "facts_missing",
                ask=item("facts.need", {"key": "business_name"}),
                observed=[item(SETUP_LINE)],
                status="NEEDS_FACTS",
            )
        requester = Requester(TOOLS[KIT], state["step"] + 1)
        text = (
            "Prepare the first presence kit for these channels: "
            + ", ".join(state["channels"])
            + ". For each channel give name options, a bio, a description, a category, keywords and first posts. Use only the confirmed facts."
        )
        request = llm_request(requester, state["layers"], text, state["language"], "the text of the presence kit", "m")
        known = {name: {"value": fact.get("value")} for name, fact in facts.items()}
        return planned(_next(state, "model", facts=known, modelId=request["id"]), [request])
    if phase == "model":
        drafts, withheld = _accept_drafts(state, results.get(state["modelId"]))
        checking = {**state, "phase": "check", "drafts": drafts, "withheld": withheld, "verdicts": [], "start": 0, "checkIds": []}
        return _check_or_finish(checking, results={}, first=True)
    return _check_or_finish(state, results, first=False)


def _accept_drafts(state: dict[str, Any], result: Any) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Only text that uses confirmed facts and invents no number; anything else is withheld and never sent to a check."""
    data = usable_data(result)
    raw = data.get("items") if data else None
    if not isinstance(raw, list):
        return [], [{"code": "model_unavailable", "ref": "kit"}]
    facts = state["facts"]
    drafts: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        channel, field, text = entry.get("channel"), entry.get("field"), plain(entry.get("text", ""), 2000)
        used = entry.get("usedFacts", [])
        if (
            channel not in state["channels"]
            or not isinstance(channel, str)
            or not isinstance(field, str)
            or not FIELD.fullmatch(field)
            or not text
            or not isinstance(used, list)
        ):
            continue
        if (channel, field) in seen:
            continue
        seen.add((channel, field))
        reference = ref_of(channel, field)
        if invented_facts(text, used, facts):
            withheld.append({"code": "draft_invented_fact", "ref": reference})
        elif len(drafts) >= MAXIMUM_DRAFTS:
            withheld.append({"code": "draft_over_limit", "ref": reference})
        else:
            drafts.append({"channel": channel, "field": field, "text": text, "usedFacts": [str(name) for name in used]})
    return drafts, withheld


def _check_or_finish(state: dict[str, Any], results: dict[str, dict[str, Any]], *, first: bool) -> dict[str, Any]:
    verdicts = list(state["verdicts"])
    if not first:
        for position, check_id in zip(
            range(state["start"], state["start"] + len(state["checkIds"])), state["checkIds"], strict=True
        ):
            verdicts.append((position, *policy_verdict(results.get(check_id))))
    start = state["start"] + len(state["checkIds"])
    if start < len(state["drafts"]):
        requester = Requester(TOOLS[KIT], state["step"] + 1)
        requests = policy_batch(requester, state["drafts"], start, state["language"], "PRESENCE_KIT_TEXT")
        batch = {**state, "verdicts": verdicts, "start": start, "checkIds": [request["id"] for request in requests]}
        return planned({**batch, "step": state["step"] + 1}, requests)
    return _kit_finish(state, verdicts)


def _kit_finish(state: dict[str, Any], verdicts: list[Any]) -> dict[str, Any]:
    proposals: list[dict[str, Any]] = []
    withheld = list(state["withheld"])
    for position, verdict, rule_set in verdicts:
        draft = state["drafts"][position]
        held = held_code(verdict)
        if held is not None:
            withheld.append({"code": held, "ref": ref_of(draft["channel"], draft["field"])})
            continue
        proposals.append(
            proposal(
                "CONTENT",
                [KIT, draft["channel"], draft["field"], key(draft["text"])],
                f"{draft['channel'].replace('_', ' ').capitalize()}: {draft['field'].replace('_', ' ')}",
                {
                    "type": "PRESENCE_KIT_TEXT",
                    "target": {"channel": draft["channel"], "field": draft["field"]},
                    "language": state["language"],
                    "text": draft["text"],
                    "usedFacts": draft["usedFacts"],
                    "provenance": "OWNER_SAID_OR_CONFIRMED",
                    "policy": policy_stamp(verdict, rule_set),
                    "appliedBy": "OWNER",
                },
                "Prepared text; you paste it into your own account.",
            )
        )
    unknown = [item("pictures.later_step"), item("handle.not_checkable")]
    unknown += [item("draft.withheld", {"reason": entry["code"]}) for entry in withheld[:4]]
    message = owner_message(
        observed=[item(SETUP_LINE), item("kit.ready", {"count": len(proposals)})] if proposals else [item(SETUP_LINE)],
        unknown=unknown,
        next_step=item("kit.review", {"count": len(proposals)}) if proposals else item("findings.none"),
    )
    status = "COMPLETE" if proposals and not withheld else "PARTIAL"
    return finish(
        KINDS[KIT], status, proposals, message, withheld=withheld, limitations=["pictures_later_step", "handle_not_checkable"]
    )


# ---- GUIDE_SETUP_STEP ------------------------------------------------------------------------------------------------------
def _guide_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    if _gate(GUIDE, payload) is not None:
        return None
    turn = _turn(payload)
    build = guarded(request)
    ledger = build("ledger.read", {"skill": SKILL_ID, "days": 90}, "none", "what happened before for this business", False, "l")
    context = build("context.read", {"kinds": ["connections"]}, "none", "which accounts are connected", False, "c")
    state = {"op": GUIDE, "step": 1, "phase": "guide", "turn": turn, "ids": {"ledger": ledger["id"], "context": context["id"]}}
    return planned(state, [ledger, context])


def _turn(payload: dict[str, Any]) -> dict[str, Any]:
    """The owner's turn as a closed event: nothing else of it is kept, so a code or a document number never travels on."""
    raw = payload.get("ownerTurn")
    if not isinstance(raw, dict) or raw.get("event") not in OWNER_EVENTS or not isinstance(raw.get("id"), str) or not raw["id"]:
        raise SkillInputDenied("DMA_PRESENCE_TURN_INVALID")
    channel = raw.get("channel") if raw.get("channel") in CHANNELS else None
    handles = [plain(name, 60) for name in raw.get("candidates", []) if isinstance(name, str)][:8]
    taken = [plain(name, 60) for name in raw.get("takenHandles", []) if isinstance(name, str)][:8]
    if isinstance(raw.get("handle"), str):
        taken = [*taken, plain(raw["handle"], 60)] if raw["event"] == "HANDLE_TAKEN" else taken
    return {
        "id": plain(raw["id"], 64),
        "event": raw["event"],
        "channel": channel,
        "candidates": handles,
        "taken": taken,
        "chosen": plain(raw.get("chosen", ""), 60) if raw["event"] == "CHOSE_NAME" else "",
        "field": raw.get("field") if raw.get("field") in {"name", "handle", "category"} else "name",
    }


def _guide_resume(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    turn = state["turn"]
    ref = f"turn:{turn['id']}"
    context = usable_data(results.get(state["ids"]["context"]))
    connected = {
        entry["channel"]: plain(entry.get("evidence", f"connection:{entry['channel']}"), 256)
        for entry in (context or {}).get("connections", [])
        if isinstance(entry, dict) and entry.get("state") == "CONNECTED" and entry.get("channel") in CHANNELS
    }
    channel = turn["channel"]
    proposals: list[dict[str, Any]] = []
    observed: list[dict[str, Any]] = [item(SETUP_LINE)]
    unknown: list[dict[str, Any]] = [item("ranking.not_enough_data")]
    options: list[dict[str, Any]] = []
    ask: dict[str, Any] | None = None
    next_step: dict[str, Any] | None = None
    event = turn["event"]

    def step(step_name: str, step_state: str, provenance: str, evidence: str, rank: int = 1) -> dict[str, Any]:
        return proposal(
            "FINDING",
            [GUIDE, turn["id"], step_name],
            f"{(channel or 'setup').replace('_', ' ').capitalize()}: {step_name.replace('_', ' ')}",
            {
                "type": "PRESENCE_STEP_FINDING",
                "skillId": SKILL_ID,
                "operation": GUIDE,
                "channel": channel or "none",
                "step": step_name,
                "state": step_state,
                "order": rank,
                "provenance": provenance,
                "evidenceRefs": [evidence],
                "observedAt": "owner_turn",
            },
            "Where you are in the sign-up.",
        )

    def stall(step_name: str) -> None:
        proposals.append(step(step_name, "OWNER_NEEDED", "OWNER_SAID", ref))
        proposals.append(
            proposal(
                "LESSON",
                [GUIDE, turn["id"], step_name],
                f"Stalled at {step_name.replace('_', ' ')}",
                {
                    "type": "RELATIONSHIP_LESSON",
                    "lessonCode": "owner_stalled_at_step",
                    "step": step_name,
                    "scope": "THIS_RELATIONSHIP_ONLY",
                    "basis": [ref],
                },
                "Kept for this business only; it ranks nothing.",
            )
        )

    if event == "HANDLE_TAKEN":
        taken = {fold(name) for name in turn["taken"]}
        choices = [name for name in turn["candidates"] if fold(name) not in taken][:3]
        unknown.append(item("handle.not_checkable"))
        stall("handle_taken")
        if len(choices) == 3:
            options = [item("handle.option", {"handle": name, "rank": index}) for index, name in enumerate(choices, 1)]
            ask = item("handle.pick_one", {"channel": channel or "none"})
            next_step = item("handle.try_on_screen", {"handle": choices[0]})
        else:
            ask = item("handle.need_more_candidates", {"have": len(choices)})
    elif event == "VERIFICATION_CODE_REQUESTED":
        observed.append(item("setup.owner_does_identity_step", {"channel": channel or "none"}))
        proposals.append(step("verification", "OWNER_NEEDED", "OWNER_SAID", ref))
        next_step = item("setup.you_do_this_step", {"channel": channel or "none"})
    elif event == "ACCOUNT_CREATED":
        proposals.append(step("press_allow", "DOING", "OWNER_SAID", ref))
        unknown.append(item("connection.waiting_for_allow", {"channel": channel or "none"}))
        next_step = item("setup.press_allow", {"channel": channel or "none"})
    elif event in {"PRESSED_ALLOW", "CHECK_CONNECTIONS"}:
        if channel in connected:
            proposals.append(step("connected", "DONE", "OBSERVED", connected[channel]))
        else:
            proposals.append(step("press_allow", "DOING", "OWNER_SAID", ref))
            unknown.append(item("connection.waiting_for_allow", {"channel": channel or "none"}))
        waiting = [name for name in CHANNELS if name not in connected and name != channel]
        next_step = item("setup.next_channel", {"channel": waiting[0]}) if waiting else item("setup.all_connected")
    elif event == "STUCK":
        stall("owner_stuck")
        ask = item("stall.which_step", {"channel": channel or "none"})
    elif event == "CHOSE_NAME" and turn["chosen"]:
        proposals.append(
            proposal(
                "PROFILE_LABEL",
                [GUIDE, turn["id"], turn["field"]],
                turn["chosen"],
                {
                    "type": "PRESENCE_NAME_LABEL",
                    "channel": channel or "none",
                    "field": turn["field"],
                    "value": turn["chosen"],
                    "provenance": "OWNER_SAID",
                    "state": "PROPOSED",
                },
                "The name you chose; confirm it to keep it.",
            )
        )
        ask = item("label.confirm", {"field": turn["field"]})
    for name in CHANNELS:
        if name in connected:
            observed.append(item("channel.connected", {"channel": name}, [connected[name]]))
        else:
            unknown.append(item("channel.not_connected", {"channel": name}))
    message = owner_message(
        observed=observed,
        unknown=unknown,
        ask=ask,
        next_step=next_step,
        options=options,
        evidence_refs=[ref, *connected.values()],
    )
    return finish(
        KINDS[GUIDE], "COMPLETE", proposals, message, limitations=["handle_not_checkable"] if event == "HANDLE_TAKEN" else []
    )


_LIMIT_CODES = {
    "handle_not_checkable": "handle.not_checkable",
    "source_not_observable": "source.not_observable_yet",
    "own_side_missing": "source.unavailable",
    "context_unavailable": "context.unavailable",
    "data_not_enough": "data.not_enough",
}


def _limit_items(limits: list[dict[str, str]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for entry in limits:
        params = {name: entry[name] for name in ("source",) if name in entry}
        built = item(_LIMIT_CODES[entry["code"]], params or None)
        if built not in items:
            items.append(built)
    return items


def _resume(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    op = state["op"]
    if op == PLAN:
        return _plan_resume(state, results)
    if op == KIT:
        return _kit_resume(state, results)
    if op == GUIDE:
        return _guide_resume(state, results)
    raise SkillInputDenied("DMA_PRESENCE_OPERATION_INVALID")


OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, PLAN): _fallback(PLAN),
    (SKILL_ID, KIT): _fallback(KIT),
    (SKILL_ID, GUIDE): _fallback(GUIDE),
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, PLAN): (_plan_start, _resume),
    (SKILL_ID, KIT): (_kit_start, _resume),
    (SKILL_ID, GUIDE): (_guide_start, _resume),
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, PLAN): {"FINDING": "PRESENCE_STEP_FINDING", "GOAL": "LADDER_GOAL", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, KIT): {"CONTENT": "PRESENCE_KIT_TEXT", "PROFILE_LABEL": "PRESENCE_NAME_LABEL"},
    (SKILL_ID, GUIDE): {
        "FINDING": "PRESENCE_STEP_FINDING",
        "PROFILE_LABEL": "PRESENCE_NAME_LABEL",
        "LESSON": "RELATIONSHIP_LESSON",
    },
}

__all__ = ["OPERATIONS", "PAYLOAD_TYPES", "STEPPED_OPERATIONS"]
