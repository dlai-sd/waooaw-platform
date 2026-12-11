"""Shared building blocks of the wave 6 skills 8, P6 and PR: staged flows, the media ladder, the render result mapper, the kit view and the text screens."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §3, §4 (WV6-1 ladder driver, WV6-2 brief builder, WV6-3 kit reader, WV6-4 result mapper, WV6-5 consent gate, WV6-6 owner message, WV6-7 artifact carrier)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R142 to WC218-R187
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .operation import _key, _plain
from .owner_message import OwnerMessageInvalidError, item
from .skill_shared_a import request_builder
from .skill_support_b import policy_verdict
from .skill_wave3_common import CHANNELS, Results, clean_text, entries, evidence_of, result_body
from .skill_wave4f_common import BEFORE_AFTER, checked_message, claim_hit, guarded, screen_text
from .skills import SkillInputDenied

Request = Callable[..., dict[str, Any]]
Names = dict[str, str]
UUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
HEX64 = re.compile(r"(?:sha256:)?([0-9a-f]{64})")
HANDLE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
TOKEN = re.compile(r"[a-z][a-z0-9_]{1,39}")
RUNGS = ("sketch", "preview", "final")
ASPECTS = ("1:1", "4:5", "9:16", "16:9")
IMAGE = "image"
# The kinds the first build cannot render: the platform answers `vendor_not_enabled` and the skill says so (GE-R014).
BLOCKED_KINDS = frozenset({"clip", "avatar", "voice"})
MEDIA_ERRORS = frozenset(
    {
        "brief_not_approved", "ladder_not_satisfied", "likeness_consent_missing", "vendor_failed", "label_failed", "quarantined",
        "safety_unavailable", "scan_blocked", "allowance_reached", "price_unknown", "vendor_not_enabled",
    }
)  # fmt: skip
RELEASE_BLOCKERS = frozenset({"label_failed", "quarantined", "scan_blocked", "safety_unavailable"})
# Money and amounts never leave a skill in a text or a message field (ST-8).
MONEY = re.compile(r"₹|\brs\.?\s*\d|\d\s*rs\b|\binr\b|\brupees?\b|[$€£]\s*\d", re.IGNORECASE)
MONEY_KEY = re.compile(r"cost|price|rupee|paise|amount|fee|charge", re.IGNORECASE)
FABRICATED = re.compile(
    r"\btestimonials?\b|\bdoctors?\b|\bdr\.\s|\bdermatolog\w*|\breal (?:customers?|clients?)\b|"
    r"\b(?:customers?|clients?) (?:say|said|says|love[sd]?)\b",
    re.IGNORECASE,
)
MUSIC = re.compile(r"\b(?:music|songs?|soundtrack|jingle|audio|voice[- ]?over|background track)\b", re.IGNORECASE)
PERSON = re.compile(
    r"\b(?:person|people|persons|face|faces|portrait|selfie|woman|women|man|men|girl|boy|child|children|kids?|bride|groom|"
    r"influencer|photo of (?:me|us|him|her))\b",
    re.IGNORECASE,
)
_FORBIDDEN_HANDLE_KEY = re.compile(r"url|uri|href|link|path|signed|cost|price|amount|rupee|paise", re.IGNORECASE)
KIT_PARTS = {
    "palette": "paletteNames",
    "type_role": "typeRoles",
    "tone_rule": "toneRules",
    "logo_rule": "logoRule",
    "text_area_rule": "textAreaRules",
    "approved_claim": "approvedClaims",
}
_OWNER_PROVENANCE = frozenset({"OWNER_SAID", "SAID", "OWNER"})


# ------------------------------------------------------------------------------------------------ staged flows
@dataclass(frozen=True)
class Next:
    """The next step of a flow: the tool requests it asks, the names its results arrive under and what it carries over."""

    requests: list[dict[str, Any]]
    names: Names
    data: dict[str, Any]


Plan = Callable[[dict[str, Any], Request], tuple[list[dict[str, Any]], Names]]
Handler = Callable[[dict[str, Any], dict[str, Any], Results, Request], "dict[str, Any] | Next"]


def staged(
    operation: str,
    validate: Callable[[dict[str, Any]], dict[str, Any]],
    plan: Plan,
    handlers: Sequence[Handler],
) -> tuple[Callable[[dict[str, Any]], dict[str, Any]], tuple[Callable[..., Any], Callable[..., Any]]]:
    """One operation as its 1.0.0 form (`direct`) and its (start, resume) pair; any number of steps, no generator.

    `plan` asks the first step's tools; handler n reads what step n answered and either finishes or returns a `Next`. A step
    that asks nothing is not a step: `start` returns None and the router runs `direct` instead.
    """

    def start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
        clean = validate(payload)
        requests, names = plan(clean, guarded(request))
        if not requests:
            return None
        held = {name: value for name, value in clean.items() if name != "toolResults"}
        return {"state": {"op": operation, "payload": held, "stage": 0, "names": names, "data": {}}, "tool_requests": requests}

    def resume(state: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        stage = int(state["stage"])
        results = {name: by_id[request_id] for name, request_id in state["names"].items() if request_id in by_id}
        outcome = handlers[stage](state["payload"], state["data"], results, request_builder(stage + 2))
        if not isinstance(outcome, Next):
            return outcome
        held = {"op": operation, "payload": state["payload"], "stage": stage + 1, "names": outcome.names, "data": outcome.data}
        return {"state": held, "tool_requests": outcome.requests}

    def direct(payload: dict[str, Any]) -> dict[str, Any]:
        clean = validate(payload)
        supplied = clean.get("toolResults", {})
        results = (
            {name: value for name, value in supplied.items() if isinstance(value, dict)} if isinstance(supplied, dict) else {}
        )
        data: dict[str, Any] = {}
        for stage, handler in enumerate(handlers):
            outcome = handler(clean, data, results, request_builder(stage + 2))
            if not isinstance(outcome, Next):
                return outcome
            data = outcome.data
        raise AssertionError("the last step of a flow must finish")

    return direct, (start, resume)


def payload_channel(payload: Mapping[str, Any], default: str) -> str:
    channel = payload.get("channel", default)
    if channel not in CHANNELS:
        raise SkillInputDenied("DMA_SKILL_CHANNEL_INVALID")
    return str(channel)


def policy_call(
    request: Request, channel: str, language: str, text: str, checks: str, suffix: str, *, contact_id: str | None = None,
    kind: str = "DRAFT_TEXT",
) -> dict[str, Any]:  # fmt: skip
    """One `policy.check` of the exact text: the checks it needs, the contact only where consent is one of them."""
    args: dict[str, Any] = {
        "kind": kind,
        "channel": channel,
        "content": {"language": language, "text": text[:10000] or "none"},
        "context": {"checks": checks},
    }
    if contact_id is not None:
        args["contactId"] = contact_id
    return request("policy.check", args, "none", "check the exact text before the owner sees it", False, suffix)


def only_allow(result: Any) -> str | None:
    """None when the check allowed the text unchanged; otherwise why it is held (an unavailable check is a hold, never a pass)."""
    verdict, _ = policy_verdict(result)
    return {"ALLOW": None, "ALLOW_WITH_CHANGES": "policy_changes", "BLOCK": "policy_blocked"}.get(verdict, "policy_held")


def rule_set_of(result: Any) -> str:
    return policy_verdict(result)[1]


# ------------------------------------------------------------------------------------------------ owner message
def _no_money(message: Mapping[str, Any]) -> None:
    for group in ("observed", "unknown", "options"):
        for entry in message[group]:
            _entry_money(entry)
    for name in ("ask", "nextStep"):
        if message[name] is not None:
            _entry_money(message[name])


def _entry_money(entry: Mapping[str, Any]) -> None:
    for key, value in entry.get("params", {}).items():
        if MONEY_KEY.search(str(key)) or (isinstance(value, str) and MONEY.search(value)):
            raise OwnerMessageInvalidError("an owner message never carries a money figure")


def checked(known: set[str], **parts: Any) -> dict[str, Any]:
    """The closed OwnerMessage of pack O with the rules of this wave: one question at most, a next step, no money figure."""
    message = checked_message(known, **parts)
    _no_money(message)
    return message


def refusal(
    kind: str, status: str, limit: str, unknown: Sequence[dict[str, Any]], next_step: str, known: set[str]
) -> dict[str, Any]:
    """A plain stop: no proposal, one limitation, what is unknown and one next step."""
    message = checked(known, unknown=list(unknown), next_step=item(next_step))
    return result_body(kind, status, [], [limit], message)


def not_ready(
    kind: str, reason: str, question: str, known: set[str], next_step: str = "gate.answer_one_question"
) -> dict[str, Any]:
    """The readiness gate is not met: the plain reason, one question, one next step and no proposal."""
    message = checked(
        known, unknown=[item("not_ready.reason", {"reason": reason})], ask=item(question), next_step=item(next_step)
    )
    return result_body(kind, "NOT_READY", [], [reason], message)


def content_proposal(payload_type: str, title: str, body: str, *key_parts: str, **fields: Any) -> dict[str, Any]:
    """A `CONTENT` proposal of one payload type; it carries no side effect and the owner approves its exact digest."""
    return {
        "proposalKey": _key("content", payload_type, *key_parts),
        "kind": "CONTENT",
        "title": title[:160],
        "body": body,
        "payload": {"type": payload_type, **fields},
    }


def observe_call(request: Request, source: str, target: Mapping[str, Any], suffix: str) -> dict[str, Any]:
    """One `observe.read` of a source pack C builds; the skill names no other source."""
    args = {
        "source": source,
        "target": dict(target),
        "question": "posting_rhythm",
        "purpose": "performance_review",
        "window": {"days": 90},
    }
    return request("observe.read", args, "read", f"read {source}", False, suffix)


# ------------------------------------------------------------------------------------------------ text screens
def person_requested(*texts: Any) -> bool:
    return any(isinstance(text, str) and PERSON.search(text) for text in texts)


def text_refusal(text: str, *, visual: bool = True) -> str:
    """Why a text a model wrote is refused: money, an invented testimonial, doctor or before-and-after, a banned claim, and for
    a picture's words music or a person."""
    if MONEY.search(text):
        return "money_figure_refused"
    if FABRICATED.search(text) or BEFORE_AFTER.search(text):
        return "claim_fabricated"
    if visual and MUSIC.search(text):
        return "music_refused"
    if visual and PERSON.search(text):
        return "person_refused"
    if claim_hit(text):
        return "claim_banned"
    return ""


def screened(
    value: Any,
    maximum: int,
    *,
    language: str,
    rules: Mapping[str, Sequence[str]],
    owned: set[float],
    visual: bool = True,
) -> tuple[str | None, str]:
    """A model-written text after every screen: (text, "") when it may be used, (None, reason) when it may not."""
    text = clean_text(value, maximum) if value is not None else None
    if text is None:
        return None, "text_missing"
    reason = text_refusal(text, visual=visual) or screen_text(
        [text], language=language, raw_language=None, rules=rules, owned=owned
    )
    return (None, reason) if reason else (text, "")


def plain_token(value: Any, default: str = "") -> str:
    """A lower-case code word of letters, digits and underscores; anything else is the default."""
    return str(value) if isinstance(value, str) and TOKEN.fullmatch(value) else default


def owner_entries(context: Mapping[str, Any] | None, kind: str) -> list[dict[str, Any]]:
    """Entries the owner said, with a provenance and a date: the only ones a figure, a count or a value may come from."""
    return [
        entry
        for entry in entries(context, kind)
        if evidence_of(entry) is not None and entry.get("provenance") in _OWNER_PROVENANCE
    ]


def owner_count(context: Mapping[str, Any] | None, key: str) -> dict[str, Any] | None:
    """The owner's own count under a fact key, labelled as hers; a count without provenance and a date is not used."""
    for entry in owner_entries(context, "facts"):
        value = entry.get("value")
        if entry.get("key") == key and isinstance(value, (int, float)) and not isinstance(value, bool) and value >= 0:
            evidence = evidence_of(entry)
            assert evidence is not None
            return {"count": value, "ref": evidence["id"], "evidence": evidence}
    return None


# ------------------------------------------------------------------------------------------------ the kit (WV6-3)
def kit_view(context: Mapping[str, Any] | None) -> dict[str, Any]:
    """The approved kit as far as `brand` holds it: a missing part stays missing and nothing is filled in."""
    view: dict[str, Any] = {name: [] for name in KIT_PARTS.values()}
    view.update({"present": False, "style": None, "refs": [], "evidence": {}})
    for entry in entries(context, "brand"):
        evidence, key = evidence_of(entry), entry.get("key")
        value = entry.get("value")
        if evidence is None or not isinstance(value, str) or not value.strip():
            continue
        if key == "style" and re.fullmatch(r"[a-z0-9_]+", value):
            view["style"] = value
        elif key in KIT_PARTS:
            view[KIT_PARTS[str(key)]].append(_plain(value, 120))
        else:
            continue
        view["refs"].append(evidence["id"])
        view["evidence"][evidence["id"]] = evidence
    view["present"] = has_look(view)
    return view


def has_look(view: Mapping[str, Any]) -> bool:
    """A kit needs a look to draw from: a palette, a tone rule, a logo rule, a type role or a style reference."""
    return bool(view["paletteNames"] or view["toneRules"] or view["logoRule"] or view["typeRoles"] or view["style"] is not None)


# ------------------------------------------------------------------------------------------------ the artifact carrier (WV6-7)
def artifact_ref(raw: Any) -> dict[str, str] | None:
    """An approved artifact the platform handed over: an id and a digest, nothing else; anything else is not a reference."""
    if not isinstance(raw, Mapping) or not isinstance(raw.get("artifactId"), str) or not UUID.fullmatch(raw["artifactId"]):
        return None
    digest = HEX64.fullmatch(str(raw.get("digest", "")))
    return {"artifactId": raw["artifactId"], "digest": digest.group(1)} if digest else None


def artifacts_of(payload: Mapping[str, Any]) -> dict[str, dict[str, str] | None]:
    raw = payload.get("approved", {})
    held = raw if isinstance(raw, Mapping) else {}
    return {name: artifact_ref(held.get(name)) for name in ("brief", "sketch", "preview")}


def item_is_simple(payload: Mapping[str, Any]) -> bool:
    """Only the platform marks an item simple; the mark skips the sketch rung and never the preview or the final."""
    return payload.get("simple") is True


def ladder_gap(rung: str, artifacts: Mapping[str, Any], simple: bool) -> str | None:
    """The reason a rung's request is not built: a final needs an approved preview, a preview an approved sketch (unless simple)."""
    if rung == "final" and artifacts.get("preview") is None:
        return "preview_missing"
    if rung == "preview" and not simple and artifacts.get("sketch") is None:
        return "sketch_missing"
    return None


def ladder_args(rung: str, artifacts: Mapping[str, Any], simple: bool, retry_number: int) -> dict[str, Any]:
    sketch, preview = artifacts.get("sketch"), artifacts.get("preview")
    return {
        "rung": rung,
        "approvedSketchArtifactId": sketch["artifactId"] if sketch else None,
        "approvedPreviewArtifactId": preview["artifactId"] if preview else None,
        "simple": simple,
        "retryNumber": retry_number,
    }


def whole(value: Any, low: int, high: int) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) and low <= value <= high else None


# ------------------------------------------------------------------------------------------------ media requests (WV6-1, WV6-2)
def media_credit_request(
    request: Request, count: int, ladder: Mapping[str, Any] | None, with_model: bool = False
) -> dict[str, Any]:
    """`credit.estimate` before any media call: the image units, the ladder facts, and the model unit when a model is called."""
    components = [{"componentId": "model.mid", "units": 1}] if with_model else []
    components.append({"componentId": "media.image", "units": count})
    args: dict[str, Any] = {"items": components}
    if ladder is not None:
        args["ladder"] = dict(ladder)
    return request("credit.estimate", args, "none", "estimate before any picture is made", True, "e")


def media_estimate_request(request: Request, kind: str, count: int, rung: str, brief_id: str | None = None) -> dict[str, Any]:
    args: dict[str, Any] = {"kind": kind, "count": count, "rung": rung}
    if brief_id is not None:
        args["briefArtifactId"] = brief_id
    return request("media.estimate", args, "none", "what the platform says this render needs", False, "x")


def render_request(
    request: Request,
    rung: str,
    count: int,
    brief: Mapping[str, str],
    artifacts: Mapping[str, Any],
    *,
    theme: str | None,
    style: str | None,
    aspect: str | None,
) -> dict[str, Any]:
    """The one `media.render` the skill ever builds: kind image, a brief the owner approved, and no person's likeness."""
    described: dict[str, Any] = {"artifactId": brief["artifactId"], "digest": brief["digest"]}
    for name, value in (("theme", theme), ("style", style), ("aspect", aspect)):
        if value is not None:
            described[name] = value
    sketch, preview = artifacts.get("sketch"), artifacts.get("preview")
    args = {
        "rung": rung,
        "kind": IMAGE,
        "count": count,
        "brief": described,
        "approvedSketchArtifactId": sketch["artifactId"] if sketch else None,
        "approvedPreviewArtifactId": preview["artifactId"] if preview else None,
        "rights": {"usesPersonLikeness": False, "likenessConsentId": None},
    }
    return request("media.render", args, "media_image", "make the approved picture", True, "r")


def decision_of(result: Any) -> tuple[str, str]:
    """The credit guard's decision and the plain reason the platform gave; a missing answer is never a go."""
    data = result.get("data") if isinstance(result, Mapping) and result.get("status") in {"OK", "PARTIAL"} else None
    if not isinstance(data, Mapping):
        return "MISSING", ""
    decision = data.get("decision")
    reason = data.get("reason") or data.get("errorCode") or ""
    return (str(decision) if decision in {"PROCEED", "NEEDS_OWNER_YES", "DENY"} else "MISSING"), plain_token(reason)


def as_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def estimate_code(result: Any) -> str:
    """The media error word an estimate answered, "" when it answered clean and "no_estimate" when it did not answer."""
    if not isinstance(result, Mapping):
        return "no_estimate"
    code = result.get("errorCode")
    data = as_mapping(result.get("data"))
    reason = code or data.get("errorCode") or data.get("reason")
    if isinstance(reason, str) and reason:
        return plain_token(reason.lower(), "no_estimate")
    return "" if result.get("status") in {"OK", "PARTIAL"} else "no_estimate"


def estimate_ref(result: Any) -> str | None:
    data = result.get("data") if isinstance(result, Mapping) else None
    value = data.get("estimateId") if isinstance(data, Mapping) else None
    return value if isinstance(value, str) and HANDLE.fullmatch(value) else None


def read_render(result: Any) -> dict[str, Any]:
    """The render result as handles only (WV6-4): a URL, a path or an amount in a handle refuses the whole result.

    Returns `{"code": ..., "assets": [...], "jobId": ..., "retriesUsed": ...}`; a non-empty `code` means nothing is released.
    """
    outcome: dict[str, Any] = {"code": "", "assets": [], "jobId": "", "retriesUsed": 0}
    if not isinstance(result, Mapping):
        return {**outcome, "code": "no_result"}
    data = as_mapping(result.get("data"))
    state = str(data.get("state", "")).lower()
    reason = result.get("errorCode") or data.get("errorCode")
    code = plain_token(str(reason).lower()) if isinstance(reason, str) and reason else ""
    if not code and state in MEDIA_ERRORS:
        code = state
    if not code and (result.get("status") not in {"OK", "PARTIAL"} or state not in {"ready", "released"}):
        code = "vendor_failed"
    if code:
        return {**outcome, "code": code}
    assets = data.get("assets")
    handles: list[dict[str, Any]] = []
    for entry in assets[:10] if isinstance(assets, list) else []:
        handle = handle_of(entry)
        if handle is None:
            return {**outcome, "code": "result_refused"}
        handles.append(handle)
    if not handles:
        return {**outcome, "code": "result_refused"}
    job = data.get("jobId")
    retries = whole(data.get("retriesUsed", 0), 0, 10)
    if (job is not None and not (isinstance(job, str) and HANDLE.fullmatch(job))) or retries is None:
        return {**outcome, "code": "result_refused"}
    return {"code": "", "assets": handles, "jobId": job or "", "retriesUsed": retries}


def handle_of(entry: Any) -> dict[str, Any] | None:
    """An asset handle the platform returned (id, digest, size, label state) or None when it holds anything else."""
    if not isinstance(entry, Mapping) or any(_FORBIDDEN_HANDLE_KEY.search(str(key)) for key in entry):
        return None
    digest = HEX64.fullmatch(str(entry.get("digest", "")))
    label = entry.get("labelState")
    width, height = whole(entry.get("width"), 1, 20000), whole(entry.get("height"), 1, 20000)
    asset = entry.get("assetId")
    if (
        not isinstance(asset, str) or not HANDLE.fullmatch(asset) or digest is None or width is None or height is None
        or not isinstance(label, str) or not TOKEN.fullmatch(label.lower())
    ):  # fmt: skip
        return None
    return {
        "assetId": asset,
        "digest": digest.group(1),
        "kind": IMAGE,
        "width": width,
        "height": height,
        "labelState": label.lower(),
    }


def media_limit(code: str) -> tuple[str, dict[str, Any]]:
    """One media error word as a limitation (at most three words) and its owner-message line: plain, never a retry loop."""
    return code, item(f"limit.media.{code}")
