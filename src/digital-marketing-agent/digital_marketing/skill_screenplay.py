"""Skill SP, screenplay and narration writer: a 15-second reel script as text and a shot list, its revision on the owner's note, and the results read-back."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §6 Skill SP (SK-SP-R001 to SK-SP-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R099 to WC218-R112
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from .operation import _key, _node
from .owner_message import item
from .skill_studio_e import (
    Request,
    add_standing,
    approved_reference,
    common_payload,
    compact_ledger,
    cost_stop,
    credit_read,
    independent,
    not_ready_result,
    pending,
    policy_read,
    prediction_of,
    say,
    screening_carry,
    staged,
    stopped,
    strings_of,
    text_problem,
    trim_index,
)
from .skill_wave3_common import (
    CHANNELS,
    Results,
    cite,
    clean_text,
    context_request,
    credit_request,
    entries,
    evidence_index,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    range_of,
    result_body,
)
from .skill_wave4f_common import build_index, policy_args, review_result
from .skills import SkillInputDenied

SKILL_ID = "SCREENPLAY_AND_NARRATION"
L4_LAYER = "skill_screenplay@1"
HORIZON_DAYS = 14
METRIC = "first_time_approval"
MAX_SCENES = 6
LANGUAGE_CHECK = "not checked by a native speaker"
VOICES = frozenset({"owner", "synthetic", "none"})
NOTE_ID = re.compile(r"^[a-z][a-z0-9_]{2,39}$")
AVATAR_OR_VOICE = re.compile(r"avatar|voice", re.IGNORECASE)
WRITE, REVISE, REVIEW = "WRITE_REEL_SCRIPT", "REVISE_SCRIPT", "REVIEW_SCRIPT_RESULTS"
STANDING_LIMITS = ["watch_through_unread", "competitor_reels_unread", "language_unchecked", "video_not_rendered"]
STANDING_UNKNOWN = ["nei.watch_through", "nei.competitor_reels", "limit.language_not_checked"]
TOOLS = {
    WRITE: frozenset({"context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"}),
    REVISE: frozenset({"context.read", "credit.estimate", "llm.complete", "policy.check"}),
    REVIEW: frozenset({"ledger.read", "context.read", "credit.estimate", "llm.complete"}),
}


# ------------------------------------------------------------------------------------------------ input and gate
def _iso(value: Any) -> str | None:
    if value is None:
        return None
    try:
        return date.fromisoformat(str(value)).isoformat()
    except ValueError as error:
        raise SkillInputDenied("DMA_SP_DATE_INVALID") from error


def _note(raw: Any) -> dict[str, str] | None:
    """The owner's note on a script: an id, her words and the day she said them. Kept as evidence of the successor."""
    if not isinstance(raw, Mapping):
        return None
    ident, text, when = raw.get("id"), clean_text(raw.get("text"), 500), clean_text(raw.get("observedAt"), 40)
    if not isinstance(ident, str) or not NOTE_ID.fullmatch(ident) or text is None or when is None:
        return None
    return {"id": ident, "text": text, "observedAt": when}


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = common_payload(payload, operation, L4_LAYER)
        if operation == REVIEW:
            return clean
        channel = payload.get("channel", "instagram")
        if channel not in CHANNELS:
            raise SkillInputDenied("DMA_SP_CHANNEL_INVALID")
        clean["channel"] = channel
        platform = payload.get("platform")
        if platform is not None and clean_text(platform, 30) is None:
            raise SkillInputDenied("DMA_SP_PLATFORM_INVALID")
        clean["platform"] = platform
        depth = payload.get("planDepth")
        clean["avatarOrVoiceAsked"] = isinstance(depth, str) and AVATAR_OR_VOICE.search(depth) is not None
        clean["theme"] = approved_reference(payload.get("theme"))
        clean["date"] = _iso(payload.get("date"))
        if clean["theme"] is not None and clean["date"] is None and _iso(clean["theme"].get("startDate")) is None:
            raise SkillInputDenied("DMA_SP_DATE_INVALID")
        if operation == REVISE:
            earlier = payload.get("earlier")
            key = clean_text(earlier.get("key"), 120) if isinstance(earlier, Mapping) else None
            clean["earlier"] = {"key": key} if key else None
            clean["ownerNote"] = _note(payload.get("ownerNote"))
        return clean

    return validate


def _gate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any] | None]:
    kind = "SCRIPT_REVISION" if operation == REVISE else "SCRIPT_PROPOSAL"

    def gate(payload: dict[str, Any]) -> dict[str, Any] | None:
        """Readiness without a tool: an approved theme (and, to revise, the earlier script and the owner's note)."""
        if operation == REVIEW:
            return None
        if payload["theme"] is None:
            return not_ready_result(kind, "theme_not_approved", "ask.approve_theme")
        if operation == REVISE and payload["earlier"] is None:
            return not_ready_result(kind, "script_not_named", "ask.which_script")
        if operation == REVISE and payload["ownerNote"] is None:
            return not_ready_result(kind, "note_missing", "ask.script_change")
        return None

    return gate


def _day(payload: Mapping[str, Any]) -> date:
    """The day the script is for: the one the invocation names, else the first day of the approved theme."""
    return date.fromisoformat(payload["date"] or payload["theme"]["startDate"])


# ------------------------------------------------------------------------------------------------ plans
def _plan_write(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    return [
        context_request(request, ["brand", "profile", "facts"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
    ]


def _plan_revise(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    return [context_request(request, ["brand", "profile", "facts"]), credit_request(request, "mid")]


def _plan_review(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    return [ledger_request(request, SKILL_ID, True), context_request(request, ["goals", "facts"]), credit_request(request, "mid")]


# ------------------------------------------------------------------------------------------------ the script
def _lines(raw: Any, limit: int) -> list[Mapping[str, Any]]:
    return [entry for entry in raw[:limit] if isinstance(entry, Mapping)] if isinstance(raw, list) else []


def _scene_number(value: Any, scenes: set[int]) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and value in scenes else None


def _hook(raw: Any, index: Mapping[str, dict[str, str]]) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """The hook line with the evidence it stands on, or marked NEI: a hook never claims evidence nobody returned."""
    text = clean_text(raw.get("text"), 120) if isinstance(raw, Mapping) else None
    if text is None:
        return None, []
    evidence = cite(index, raw.get("evidenceIds"))
    if evidence is None:
        return {"text": text, "state": "NEI", "evidence": []}, []
    return {"text": text, "state": "EVIDENCED", "evidence": evidence}, evidence


def _comparison(raw: Any, hook: Mapping[str, Any], ledger_index: Mapping[str, dict[str, str]]) -> dict[str, Any] | None:
    """Two hooks side by side; a watch-through range only with a basis in the ledger, otherwise NEI."""
    if not isinstance(raw, Mapping) or not isinstance(raw.get("options"), list):
        return None
    options = [text for text in (clean_text(entry, 120) for entry in raw["options"][:2]) if text is not None]
    chosen = raw.get("chosen")
    if len(options) != 2 or chosen not in (0, 1) or isinstance(chosen, bool) or options[chosen] != hook["text"]:
        return None
    expected = range_of(raw.get("watchThrough"), ledger_index)
    return {"options": options, "chosen": chosen, "watchThrough": expected, "state": "RANGE" if expected else "NEI"}


def _script(
    raw: Any, payload: Mapping[str, Any], carry: Mapping[str, Any], info: Mapping[str, str]
) -> tuple[dict[str, Any] | None, str]:
    """The script payload built from the model's answer, or None and why it is withheld. Nothing the checks refuse is kept."""
    if not isinstance(raw, Mapping):
        return None, "script_invalid"
    title = clean_text(raw.get("title"), 160)
    scenes: list[dict[str, Any]] = []
    for entry in _lines(raw.get("scenes"), MAX_SCENES):
        description, seconds = clean_text(entry.get("description"), 200), entry.get("seconds")
        if (
            entry.get("scene") != len(scenes) + 1
            or description is None
            or not isinstance(seconds, int)
            or isinstance(seconds, bool)
            or not 1 <= seconds <= 30
        ):
            return None, "scene_invalid"
        scenes.append({"scene": len(scenes) + 1, "seconds": seconds, "description": description})
    duration = raw.get("durationSeconds")
    if title is None or not scenes:
        return None, "script_invalid"
    if duration != sum(scene["seconds"] for scene in scenes):
        return None, "duration_mismatch"
    numbers = {scene["scene"] for scene in scenes}
    on_screen = [
        {"scene": number, "text": text}
        for entry in _lines(raw.get("onScreenText"), 12)
        if (number := _scene_number(entry.get("scene"), numbers)) is not None
        and (text := clean_text(entry.get("text"), 80)) is not None
    ]
    shots = [
        {"scene": number, "shot": shot, "ownerFilms": entry.get("ownerFilms") is not False}
        for entry in _lines(raw.get("shotList"), 12)
        if (number := _scene_number(entry.get("scene"), numbers)) is not None
        and (shot := clean_text(entry.get("shot"), 200)) is not None
    ]
    spoken: list[dict[str, Any]] = []
    index = carry["index"]
    for entry in _lines(_lines_of(raw.get("narration")), 12):
        number, text = _scene_number(entry.get("scene"), numbers), clean_text(entry.get("text"), 200)
        phrase = entry.get("phraseId")
        if number is None or text is None:
            continue
        if phrase is not None and (not isinstance(phrase, str) or index.get(phrase, {}).get("provenance") != "OWNER_SAID"):
            return None, "phrase_not_owner"
        spoken.append({"scene": number, "text": text, **({"phraseId": phrase} if phrase else {})})
    hook, hook_evidence = _hook(raw.get("hook"), index)
    if hook is None or not shots:
        return None, "script_invalid"
    comparison = _comparison(raw.get("hookComparison"), hook, carry["ledgerIndex"])
    voice = raw.get("narrationVoice") if raw.get("narrationVoice") in VOICES else "none"
    words = [title, hook["text"], *strings_of(comparison["options"] if comparison else []), *strings_of(scenes)]
    words += [*strings_of(on_screen), *strings_of(spoken), *strings_of(shots)]
    problem = text_problem(words, carry, payload["language"], raw.get("language"))
    if problem:
        return None, problem
    extra = cite(index, raw.get("evidenceIds")) or []
    evidence = list({entry["id"]: entry for entry in [*hook_evidence, *extra]}.values())
    limits = [*STANDING_LIMITS]
    if hook["state"] == "NEI":
        limits.append("hook_nei")
    if comparison is not None and comparison["state"] == "NEI":
        limits.append("watch_through_nei")
    if payload["avatarOrVoiceAsked"]:
        limits.append("avatar_voice_off")
    return {
        "type": "STORY",
        "title": title,
        "hook": hook,
        "hookComparison": comparison,
        "scenes": scenes,
        "onScreenText": on_screen,
        "narration": {"language": payload["language"], "lines": spoken},
        "shotList": shots,
        "durationSeconds": duration,
        "languageCheck": LANGUAGE_CHECK,
        "aiLabelPlanned": voice == "synthetic",
        "evidence": evidence,
        "limitations": limits,
        "policyVerdict": None,
        **dict(info),
    }, ""


def _lines_of(raw: Any) -> Any:
    return raw.get("lines") if isinstance(raw, Mapping) else None


# ------------------------------------------------------------------------------------------------ WRITE and REVISE
def _advance_script(
    operation: str, payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request
) -> dict[str, Any]:
    kind = "SCRIPT_REVISION" if operation == REVISE else "SCRIPT_PROPOSAL"
    if stage == 1:
        return _read_step(operation, kind, payload, res, request)
    if stage == 2:
        return _model_step(operation, kind, payload, res, carry, request)
    return _policy_step(operation, kind, payload, res, carry)


def _read_step(operation: str, kind: str, payload: dict[str, Any], res: Results, request: Request) -> dict[str, Any]:
    context = res.get("context")
    if not entries(context, "brand"):
        return not_ready_result(kind, "brand_voice_missing", "ask.brand_voice")
    decision, _ = credit_read(res.get("credit"))
    if decision != "PROCEED":
        return cost_stop(kind, decision)
    ledger = independent(res.get("ledger")) if operation == WRITE else None
    note = payload.get("ownerNote")
    notes = [{"id": note["id"], "provenance": "OWNER_SAID", "observedAt": note["observedAt"]}] if note else []
    index = build_index({"context": context or {}, "ledger": ledger or {}}, ("brand", "profile", "facts"), notes)
    ledger_index = (
        evidence_index(entries(ledger, "results"), entries(ledger, "lessons"))
        if ledger is not None and ledger_ready(ledger)
        else {}
    )
    carry = {"index": trim_index(index), "ledgerIndex": trim_index(ledger_index), **screening_carry(context)}
    theme = payload["theme"]
    text = f"operation={operation}; theme={theme['key']}; language={payload['language']}; scenes<={MAX_SCENES}"
    if operation == REVISE:
        text += f"; earlier={payload['earlier']['key']}; note={payload['ownerNote']['text']}"
    return pending([model_request(request, payload, "mid", text)], carry)


def _model_step(
    operation: str, kind: str, payload: dict[str, Any], res: Results, carry: dict[str, Any], request: Request
) -> dict[str, Any]:
    parsed = model_json(res.get("model"))
    if parsed is None:
        code = str((res.get("model") or {}).get("errorCode") or "no_result")[:64]
        return stopped(kind, "limit.model_unavailable", {"code": code}, "model_unavailable")
    script, problem = _script(parsed.get("script"), payload, carry, model_info(res.get("model")))
    if script is None:
        withheld = [{"code": problem}]
        message = say(unknown=[item("limit.script_withheld", {"code": problem})], next_step="script.try_again")
        return result_body(kind, "PARTIAL", [], [problem], message, withheld)
    prediction: dict[str, Any] | None = None
    reason = ""
    if operation == WRITE:
        prediction, reason = prediction_of(
            parsed.get("prediction"), carry["index"], METRIC, HORIZON_DAYS, SKILL_ID, WRITE, payload["theme"]["key"]
        )
    text = " ".join(
        [script["title"], script["hook"]["text"], *strings_of(script["onScreenText"]), *strings_of(script["narration"]["lines"])]
    )
    args = policy_args(payload["language"], payload["channel"], text, "claims.domain,ai.label")
    check = request("policy.check", args, "none", "check the exact script before the owner sees it", False, "p")
    return pending([check], {**carry, "script": script, "prediction": prediction, "reason": reason})


def _policy_step(operation: str, kind: str, payload: dict[str, Any], res: Results, carry: dict[str, Any]) -> dict[str, Any]:
    state, verdict, _ = policy_read(res.get("policy"))
    if state == "HELD":
        message = say(unknown=[item("limit.policy_held", {"verdict": verdict.lower()})], next_step="script.try_again")
        return result_body(kind, "PARTIAL", [], ["policy_held"], message, [{"code": "policy_held"}])
    script: dict[str, Any] = dict(carry["script"])
    limitations = list(script["limitations"])
    if state == "PASS":
        script["policyVerdict"] = "PASS"
    else:
        limitations.append("claims_unchecked")
    theme = payload["theme"]
    note: dict[str, Any] = payload.get("ownerNote") or {}
    if operation == REVISE:
        script["supersedes"] = payload["earlier"]["key"]
        script["ownerNote"] = {"id": note["id"], "provenance": "OWNER_SAID", "observedAt": note["observedAt"]}
        script["evidence"] = [*script["evidence"], script["ownerNote"]]
    script["limitations"] = limitations
    day = _day(payload)
    node = _node("STORY", script["title"], script["hook"]["text"], day, day, theme["key"], payload.get("platform"))
    if operation == REVISE:
        node["proposalKey"] = _key("story", theme["key"], payload["earlier"]["key"], note["id"])
    node["payload"] = script
    prediction = carry["prediction"]
    proposals = [*([prediction] if prediction else []), node]
    if prediction is None and operation == WRITE:
        limitations.append(carry["reason"] or "prediction_nei")
    refs = [theme["key"], *(entry["id"] for entry in script["evidence"])]
    unknown = [item(code) for code in STANDING_UNKNOWN]
    if state != "PASS":
        unknown.append(item("limit.claims_unchecked"))
    if script["hook"]["state"] == "NEI":
        unknown.append(item("nei.hook_evidence"))
    if prediction is None and operation == WRITE:
        unknown.append(item("nei.prediction"))
    if payload["avatarOrVoiceAsked"]:
        unknown.append(item("limit.avatar_voice_not_enabled"))
    message = say(
        observed=[item("script.ready", {"scenes": len(script["scenes"]), "seconds": script["durationSeconds"]}, refs[:3])],
        unknown=unknown,
        next_step="script.review_and_approve",
        options=["option.approve", "option.change", "option.stop"],
        refs=refs,
    )
    done = prediction is not None or operation == REVISE
    return result_body(kind, "COMPLETE" if done else "PARTIAL", proposals, [*dict.fromkeys(limitations)], message)


# ------------------------------------------------------------------------------------------------ REVIEW
def _advance_review(payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    kind = "SCRIPT_RESULTS_REVIEW"
    if stage == 1:
        ledger = independent(res.get("ledger"))
        if not ledger_ready(ledger):
            return _read_back(payload, {"ledger": ledger or {}, "credit": res.get("credit") or {}})
        decision, _ = credit_read(res.get("credit"))
        if decision != "PROCEED":
            return cost_stop(kind, decision)
        text = "operation=REVIEW_SCRIPT_RESULTS"
        return pending(
            [model_request(request, payload, "mid", text)],
            {"ledger": compact_ledger(ledger), "credit": {"status": "OK", "data": {"decision": "PROCEED"}}},
        )
    return _read_back(payload, {"ledger": carry["ledger"], "credit": carry["credit"], "model": res.get("model") or {}})


def _read_back(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    body = review_result(
        payload,
        res,
        skill_id=SKILL_ID,
        kind="SCRIPT_RESULTS_REVIEW",
        finding_type="SCRIPT_FINDING",
        known={"review"},
        ask_key="review",
        nei=("nei.watch_through", "nei.competitor_reels"),
        thin_nei=("nei.reel_result",),
    )
    return add_standing(body, [], ["watch_through_unread", "competitor_reels_unread"])


def _advance_write(payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    return _advance_script(WRITE, payload, stage, res, carry, request)


def _advance_revise(payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    return _advance_script(REVISE, payload, stage, res, carry, request)


_WRITE, _WRITE_STEPS = staged(WRITE, _validate(WRITE), _gate(WRITE), _plan_write, _advance_write, TOOLS[WRITE])
_REVISE, _REVISE_STEPS = staged(REVISE, _validate(REVISE), _gate(REVISE), _plan_revise, _advance_revise, TOOLS[REVISE])
_REVIEW, _REVIEW_STEPS = staged(REVIEW, _validate(REVIEW), _gate(REVIEW), _plan_review, _advance_review, TOOLS[REVIEW])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, WRITE): _WRITE,
    (SKILL_ID, REVISE): _REVISE,
    (SKILL_ID, REVIEW): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, WRITE): _WRITE_STEPS,
    (SKILL_ID, REVISE): _REVISE_STEPS,
    (SKILL_ID, REVIEW): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, WRITE): {"PREDICTION": "PREDICTION_RANGE", "PLAN_NODE": "STORY"},
    (SKILL_ID, REVISE): {"PLAN_NODE": "STORY"},
    (SKILL_ID, REVIEW): {"FINDING": "SCRIPT_FINDING", "LESSON": "LEDGER_LESSON"},
}
