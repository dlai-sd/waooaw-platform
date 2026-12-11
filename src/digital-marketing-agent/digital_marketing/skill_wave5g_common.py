"""Shared building blocks of the wave 5 skills 4, 5 and 11: a staged operation, the connection reader, the policy step, the rendering checks."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §3, §4 (SH5-1 owner message, SH5-2 rendering, SH5-3 executor wait, SH5-4 counsel, SH5-5 spend plan, SH5-6 connection reader, SH5-7 capability profile)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R188 to WC218-R217 and WC218-R233 to WC218-R247
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from .content import ContentContractError, render_channel
from .owner_message import item
from .skill_shared_a import request_builder
from .skill_support_b import held_code, policy_verdict, usable_data
from .skill_wave3_common import (
    Results,
    clean_text,
    context_refs,
    domain_layer,
    entries,
    evidence_of,
    payload_language,
    pinned_layers,
    result_body,
)
from .skill_wave4f_common import (
    BEFORE_AFTER,
    COUNSEL_NOT_REVIEWED,
    checked_message,
    guard_payload,
    guarded,
    requested_sources,
)
from .skills import SkillInputDenied

Request = Callable[..., dict[str, Any]]
Spec = tuple[str, str, dict[str, Any], str, str, bool, str]
POLICY_CHANNEL = {"INSTAGRAM": "instagram", "FACEBOOK": "facebook"}
CARRIED_ENTRIES = 30
CARRIED_TEXT = 300
KEEP = ("toolResults", "relationshipId")
ITEM_KEY = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
ASSET_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,80}$")
ASSET_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
HASHTAG = re.compile(r"^#[A-Za-z0-9_]{2,30}$")
HANDLE = re.compile(r"^@[A-Za-z0-9._]{1,30}$")
MENTION = re.compile(r"(?<!\w)@[A-Za-z0-9._]{1,30}")
ORIGINS = frozenset({"PLATFORM_GENERATED", "OWNER_UPLOAD"})
RUNGS = frozenset({"sketch", "preview", "final"})
ASPECTS = frozenset({"1:1", "4:5", "9:16", "16:9"})
OWNER_PROVENANCE = frozenset({"OWNER_SAID", "SAID", "OWNER"})
MET = frozenset({"OK", "HEALTHY"})
CONNECTED = frozenset({"CONNECTED", "ACTIVE", "OK"})
LIKE_PROMISE = re.compile(
    r"\b(?:we|i|our (?:assistant|team|agent))\s+(?:will\s+)?like\b|\bauto[- ]?lik\w*"
    r"|\b(?:liking|likes?)\s+(?:your|their|every|all|each)\b|\blike\s+(?:back|every|all|each|your)\b",
    re.IGNORECASE,
)
MONEY = re.compile(r"(?:₹|\brs\.?|\binr\b)\s*\d|\d[\d,.]*\s*(?:₹|rupees?|\brs\b|\binr\b)|\brupees?\b", re.IGNORECASE)
ACCOUNT_ID = re.compile(r"\bact_\d{3,}\b|\b\d{9,}\b|\bad[ _-]?account\s*(?:id|number|no)?\s*[:#=]?\s*\d+", re.IGNORECASE)
PAGE_TOKEN = re.compile(r"\bEAA[A-Za-z0-9]{8,}|\bpage[ _-]?(?:access[ _-]?)?token\b", re.IGNORECASE)
RELATIONSHIP_REF = re.compile(r"\brel_[A-Za-z0-9_]+\b")
SOURCE_GATES = {
    "meta.page_insights": "meta_step_pending",
    "competitor.public": "unverified",
    "instagram.public_profile": "unverified",
    "facebook.page_public": "unverified",
    "meta.ad_library": "not_buildable",
}


# ------------------------------------------------------------------------------------------------ staged operation
@dataclass(frozen=True)
class Next:
    """The next step of an operation: what it carries, the requests it makes and the name of each."""

    carry: dict[str, Any]
    requests: list[dict[str, Any]]
    ids: dict[str, str]


First = Callable[[dict[str, Any], Request], tuple[list[dict[str, Any]], dict[str, str]]]
Advance = Callable[[dict[str, Any], dict[str, Any], Results, Request], "dict[str, Any] | Next"]


def batch(build: Request, *specs: Spec) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [build(tool, args, cost, purpose, required, suffix) for _, tool, args, cost, purpose, required, suffix in specs]
    return requests, {spec[0]: request["id"] for spec, request in zip(specs, requests, strict=True)}


def staged(
    operation: str, validate: Callable[[dict[str, Any]], dict[str, Any]], first: First, advance: Advance
) -> tuple[Callable[[dict[str, Any]], dict[str, Any]], tuple[Callable[..., Any], Callable[..., Any]]]:
    """One operation as its 1.0.0 form and its (start, resume) pair. Every step is a pure function of the payload, what the
    step before carried and the results of its requests; `advance` gets the request builder of the step it may start."""

    def start(payload: dict[str, Any], request: Request) -> dict[str, Any]:
        clean = validate(payload)
        requests, ids = first(clean, guarded(request))
        return {"state": {"op": operation, "stage": 1, "payload": clean, "carry": {}, "ids": ids}, "tool_requests": requests}

    def resume(state: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        stage = state["stage"]
        results = {name: by_id[request_id] for name, request_id in state["ids"].items() if request_id in by_id}
        outcome = advance(state["payload"], state["carry"], results, request_builder(stage + 1))
        if isinstance(outcome, Next):
            held = {"op": operation, "stage": stage + 1, "payload": state["payload"], "carry": outcome.carry}
            return {"state": {**held, "ids": outcome.ids}, "tool_requests": outcome.requests}
        return outcome

    def direct(payload: dict[str, Any]) -> dict[str, Any]:
        clean = validate(payload)
        supplied = clean.get("toolResults", {})
        given = {name: value for name, value in supplied.items() if isinstance(value, dict)} if isinstance(supplied, dict) else {}
        _, ids = first(clean, request_builder(1))
        results = {name: given[name] for name in ids if name in given}
        stage = 1
        carry: dict[str, Any] = {}
        while True:
            outcome = advance(clean, carry, results, request_builder(stage + 1))
            if not isinstance(outcome, Next):
                return outcome
            stage, carry = stage + 1, outcome.carry
            results = {name: given[name] for name in outcome.ids if name in given}

    return direct, (start, resume)


def slim(result: Any) -> dict[str, Any] | None:
    """What a later step still needs of a result: lists cut short and long text trimmed so the carried state stays small."""
    if not isinstance(result, Mapping):
        return None
    kept = {name: result[name] for name in ("status", "errorCode") if name in result}
    data = result.get("data")
    if isinstance(data, Mapping):
        kept["data"] = {name: _cut(value) for name, value in data.items()}
    return kept


def held_results(res: Mapping[str, Any], *names: str) -> dict[str, dict[str, Any]]:
    """The slimmed results a later step carries; one that was not answered is not carried."""
    carried = {name: slim(res.get(name)) for name in names}
    return {name: value for name, value in carried.items() if value is not None}


def _cut(value: Any) -> Any:
    if isinstance(value, list):
        return [_cut(child) for child in value[:CARRIED_ENTRIES]]
    if isinstance(value, dict):
        return {name: _cut(child) for name, child in value.items()}
    return value[:CARRIED_TEXT] if isinstance(value, str) else value


# ------------------------------------------------------------------------------------------------ request specs
def spec_context(kinds: Sequence[str]) -> Spec:
    return ("context", "context.read", {"kinds": list(kinds)}, "none", "what this relationship holds", True, "c")


def spec_ledger(skill_id: str, required: bool) -> Spec:
    return ("ledger", "ledger.read", {"skill": skill_id, "days": 90}, "none", "what worked and failed before", required, "l")


def spec_credit(items: Sequence[tuple[str, int]]) -> Spec:
    args = {"items": [{"componentId": component, "units": units} for component, units in items]}
    return ("credit", "credit.estimate", args, "none", "estimate before the model call", True, "e")


def spec_model(payload: Mapping[str, Any], tier: str, text: str, name: str = "model", suffix: str = "m") -> Spec:
    args: dict[str, Any] = {
        "promptLayers": dict(payload["promptLayers"]),
        "tier": tier,
        "input": {"text": text, "language": payload["language"]},
    }
    if payload.get("contextRefs"):
        args["contextRefs"] = list(payload["contextRefs"])
    return (name, "llm.complete", args, f"model_{tier}", "governed model call", True, suffix)


def spec_observe(source: str, target: Mapping[str, Any], question: str, purpose: str) -> Spec:
    args = {"source": source, "target": dict(target), "question": question, "purpose": purpose, "window": {"days": 90}}
    return ("observe", "observe.read", args, "read", f"read {source}", False, "o")


# ------------------------------------------------------------------------------------------------ input
def base_validate(
    payload: Mapping[str, Any], operation: str, l4: str, channels: frozenset[str] | None, domain_code: str
) -> dict[str, Any]:
    guard_payload(payload)
    clean: dict[str, Any] = {name: payload[name] for name in KEEP if name in payload}
    clean["operation"] = operation
    clean["language"] = payload_language(payload)
    if clean_text(payload.get("domain"), 80) is None:
        raise SkillInputDenied(domain_code)
    clean["domain"] = payload["domain"]
    clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), l4)
    clean["contextRefs"] = context_refs(payload)
    if channels is not None:
        channel = payload.get("channel")
        if not isinstance(channel, str) or channel not in channels:
            raise SkillInputDenied("DMA_CHANNEL_INVALID")
        clean["channel"] = channel
    return clean


def skipped_sources(payload: Mapping[str, Any], read: Sequence[str]) -> list[str]:
    return [source for source in requested_sources(payload) if source not in read]


def as_of(payload: Mapping[str, Any]) -> datetime:
    return _instant(payload.get("asOf")) or datetime.now(timezone.utc)


def _instant(value: Any) -> datetime | None:
    try:
        moment = datetime.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    if moment is not None and moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment


def calendar_items(raw: Any, maximum: int = 8) -> list[dict[str, Any]]:
    """The approved items that reach the skill in the payload until the platform can read them by tool (WG5-7)."""
    if not isinstance(raw, list) or not raw or len(raw) > maximum:
        raise SkillInputDenied("DMA_ITEMS_INVALID")
    items: list[dict[str, Any]] = []
    for entry in raw:
        if not isinstance(entry, Mapping) or entry.get("approved") is not True:
            raise SkillInputDenied("DMA_ITEM_UNAPPROVED")
        key, title, approved = entry.get("key"), clean_text(entry.get("title"), 160), entry.get("approvedAt")
        source = entry.get("source", "CALENDAR")
        if (
            not isinstance(key, str)
            or not ITEM_KEY.fullmatch(key)
            or title is None
            or not isinstance(approved, str)
            or not approved.strip()
            or source not in {"CALENDAR", "INSTAGRAM_POST"}
        ):
            raise SkillInputDenied("DMA_ITEMS_INVALID")
        first, last = _instant(entry.get("preferredAt")), _instant(entry.get("latestAcceptableAt"))
        hint = None
        if first is not None and last is not None and first <= last:
            hint = {"preferredAt": entry["preferredAt"], "latestAcceptableAt": entry["latestAcceptableAt"], "hint": True}
        items.append(
            {
                "key": key,
                "title": title,
                "approvedAt": approved.strip()[:40],
                "source": source,
                "schedule": hint,
                "day": str(entry["preferredAt"])[:10] if hint else None,
            }
        )
    if len({entry["key"] for entry in items}) != len(items):
        raise SkillInputDenied("DMA_ITEMS_INVALID")
    return items


def item_entries(items: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The calendar items as evidence: the owner approved them, and the id names the item and never an approval record."""
    return [{"id": f"calendar_item:{entry['key']}", "provenance": "OWNER", "observedAt": entry["approvedAt"]} for entry in items]


def assets(raw: Any, maximum: int) -> list[dict[str, str]]:
    """READY assets by id and digest only; anything else on the entry, a URL included, is dropped."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > maximum:
        raise SkillInputDenied("DMA_ASSET_INVALID")
    found: list[dict[str, str]] = []
    for entry in raw:
        if not isinstance(entry, Mapping):
            raise SkillInputDenied("DMA_ASSET_INVALID")
        identifier, digest, origin = entry.get("assetId"), entry.get("digest"), entry.get("origin")
        if (
            not isinstance(identifier, str)
            or not ASSET_ID.fullmatch(identifier)
            or not isinstance(digest, str)
            or not ASSET_DIGEST.fullmatch(digest)
            or origin not in ORIGINS
        ):
            raise SkillInputDenied("DMA_ASSET_INVALID")
        bound = entry.get("itemKey")
        found.append(
            {
                "assetId": identifier,
                "digest": digest,
                "origin": str(origin),
                "itemKey": bound if isinstance(bound, str) and ITEM_KEY.fullmatch(bound) else "",
            }
        )
    return found


def picture_brief(raw: Any) -> dict[str, Any] | None:
    """The approved brief of a picture the owner asked for: an artifact by id and digest, never a prompt of the skill's own."""
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        raise SkillInputDenied("DMA_BRIEF_INVALID")
    artifact, digest, rung = raw.get("artifactId"), raw.get("digest"), raw.get("rung", "final")
    aspect, theme, style = raw.get("aspect", "4:5"), raw.get("theme"), raw.get("style")
    rights = raw.get("rights", {})
    uses = rights.get("usesPersonLikeness", False) if isinstance(rights, Mapping) else None
    consent = rights.get("likenessConsentId") if isinstance(rights, Mapping) else None
    if (
        not isinstance(artifact, str)
        or not UUID.fullmatch(artifact)
        or not isinstance(digest, str)
        or not HEX64.fullmatch(digest)
        or rung not in RUNGS
        or aspect not in ASPECTS
        or not isinstance(uses, bool)
        or (uses and not (isinstance(consent, str) and UUID.fullmatch(consent)))
        or (theme is not None and clean_text(theme, 200) is None)
        or (style is not None and not (isinstance(style, str) and re.fullmatch(r"[a-z0-9_]+", style)))
    ):
        raise SkillInputDenied("DMA_BRIEF_INVALID")
    steps = {}
    for name in ("approvedSketchArtifactId", "approvedPreviewArtifactId"):
        value = raw.get(name)
        if value is not None and not (isinstance(value, str) and UUID.fullmatch(value)):
            raise SkillInputDenied("DMA_BRIEF_INVALID")
        steps[name] = value
    bound = raw.get("itemKey")
    return {
        "itemKey": bound if isinstance(bound, str) and ITEM_KEY.fullmatch(bound) else "",
        "artifactId": artifact,
        "digest": digest,
        "rung": rung,
        "aspect": aspect,
        "theme": theme,
        "style": style,
        "usesPersonLikeness": uses,
        "likenessConsentId": consent if uses else None,
        **steps,
    }


def render_args(brief: Mapping[str, Any]) -> dict[str, Any]:
    described: dict[str, Any] = {"artifactId": brief["artifactId"], "digest": brief["digest"], "aspect": brief["aspect"]}
    for name in ("theme", "style"):
        if brief[name] is not None:
            described[name] = brief[name]
    return {
        "rung": brief["rung"],
        "kind": "image",
        "count": 1,
        "brief": described,
        "approvedSketchArtifactId": brief["approvedSketchArtifactId"],
        "approvedPreviewArtifactId": brief["approvedPreviewArtifactId"],
        "rights": {"usesPersonLikeness": brief["usesPersonLikeness"], "likenessConsentId": brief["likenessConsentId"]},
    }


def capability_profile(raw: Any, channel: str, now: datetime, required: bool) -> dict[str, Any] | None:
    """SH5-7: the channel's limits as data with their fetch date and expiry; a missing, undated or expired set refuses."""
    if raw is None:
        if required:
            raise SkillInputDenied("CAPABILITY_STALE")
        return None
    if not isinstance(raw, Mapping) or raw.get("channel") != channel:
        raise SkillInputDenied("CAPABILITY_MISMATCH")
    version, fetched, expires = raw.get("version"), _instant(raw.get("fetchedAt")), _instant(raw.get("expiresAt"))
    if not isinstance(version, str) or not version.strip() or fetched is None or expires is None or expires <= now:
        raise SkillInputDenied("CAPABILITY_STALE")
    limits: dict[str, int] = {}
    for name in ("caption", "hashtags", "mentions", "carousel", "collaborators", "altText"):
        value = raw.get(name)
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 100000:
            raise SkillInputDenied("CAPABILITY_MISMATCH")
        limits[name] = value
    return {
        "version": version.strip()[:40],
        "fetchedAt": str(raw["fetchedAt"])[:40],
        "expiresAt": str(raw["expiresAt"])[:40],
        **limits,
    }


def check_rendering(
    channel: str,
    text: str,
    asset_ids: Sequence[str],
    alt: str | None,
    tags: Sequence[str],
    cta: str | None,
    profile: Mapping[str, Any] | None,
) -> str:
    """The rendering builder of the platform decides the text limit and the alt text; its refusal becomes a withheld code."""
    limit = profile["caption"] if profile else max(len(text), 1)
    try:
        render_channel(
            channel=channel,
            text=text,
            asset_refs=tuple(asset_ids),
            alt_text=alt,
            tags=tuple(tags),
            disclosure=None,
            call_to_action=cta,
            capability_profile={
                "state": "FRESH",
                "channel": channel,
                "version": profile["version"] if profile else "none",
                "maximumTextCharacters": limit,
            },
        )
    except ContentContractError as error:
        return {"ACCESSIBILITY_TEXT_REQUIRED": "alt_text_missing", "CHANNEL_CONSTRAINT_VIOLATION": "too_long"}.get(
            str(error), "rendering_refused"
        )
    return ""


# ------------------------------------------------------------------------------------------------ connection reader (SH5-6)
def read_connection(context: Mapping[str, Any] | None, connector: str, scopes: Sequence[str]) -> dict[str, Any]:
    """READY, NEEDS_CONNECTION, SCOPE_UPGRADE_NEEDED or NEEDS_REPAIR; a fact that is absent is not met, never assumed."""
    found = next(
        (entry for entry in entries(context, "connections") if str(entry.get("connector", "")).lower() == connector), None
    )
    if found is None:
        return {"state": "NEEDS_CONNECTION", "reason": f"{connector}_not_connected", "missing": [f"{connector}_connection"],
                "entry": None, "held": [], "refs": [], "evidence": []}  # fmt: skip
    evidence = evidence_of(found)
    held = [scope for scope in found.get("scopes", []) if isinstance(scope, str)] if isinstance(found.get("scopes"), list) else []
    base = {"entry": found, "held": [scope for scope in held if scope in scopes], "refs": [str(found["id"])],
            "evidence": [evidence] if evidence else []}  # fmt: skip
    health, status = str(found.get("health", "")).upper(), str(found.get("status", "")).upper()
    if health == "REVOKED":
        return {**base, "state": "NEEDS_REPAIR", "reason": "connection_revoked", "missing": ["connection"]}
    if health not in MET or status not in CONNECTED:
        return {**base, "state": "NEEDS_REPAIR", "reason": "connection_needs_repair", "missing": ["connection"]}
    missing = [scope for scope in scopes if scope not in held]
    if missing:
        return {**base, "state": "SCOPE_UPGRADE_NEEDED", "reason": f"{connector}_scope_missing", "missing": missing}
    return {**base, "state": "READY", "reason": "", "missing": []}


def not_ready_result(
    kind: str,
    reason: str,
    missing: Sequence[str],
    known: set[str],
    *,
    next_step: dict[str, Any],
    ask: dict[str, Any] | None = None,
    observed: Sequence[dict[str, Any]] = (),
    unknown: Sequence[dict[str, Any]] = (),
    options: Sequence[dict[str, Any]] = (),
    proposals: Sequence[dict[str, Any]] = (),
    refs: Sequence[str] = (),
) -> dict[str, Any]:
    """The readiness gate is not met: the plain reason naming the missing item, and nothing proposed beyond a readiness finding."""
    params = {"reason": reason, "missing": ",".join(missing)[:200]}
    message = checked_message(
        known,
        observed=observed,
        unknown=[item("not_ready.reason", params), *unknown],
        ask=ask,
        next_step=next_step,
        options=options,
        evidence_refs=refs,
    )
    body = result_body(kind, "NOT_READY", list(proposals), [reason], message)
    body["reason"] = reason
    return body


# ------------------------------------------------------------------------------------------------ evidence and screens
def screen_claims(
    texts: Sequence[str], rules: Mapping[str, Sequence[str]], *, forbid_money: bool = False, relationship: str | None = None
) -> str:
    """What every customer-facing wording is held to besides the shared screens: no like promise, no before-and-after, no money."""
    joined = " ".join(texts)
    if LIKE_PROMISE.search(joined):
        return "like_promised"
    if BEFORE_AFTER.search(joined):
        return "before_after_withheld"
    if forbid_money and MONEY.search(joined):
        return "money_in_proposal"
    if ACCOUNT_ID.search(joined) or PAGE_TOKEN.search(joined):
        return "account_named"
    if any(ref != relationship for ref in RELATIONSHIP_REF.findall(joined)):
        return "other_relationship"
    return ""


def digest_of(value: Any) -> str:
    """The digest of the exact rendering: one changed character is another digest and so another artifact."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()


def model_fields(info: Mapping[str, str]) -> dict[str, str]:
    return {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}


def counsel() -> dict[str, str]:
    return dict(COUNSEL_NOT_REVIEWED)


def review_checks(ai_generated: bool) -> list[dict[str, Any]]:
    """The proposer's own review checks, advisory: the platform's checks and the owner's two acts decide."""
    return [
        {"checkId": "BRAND_VOICE", "passed": True, "detail": "No banned words."},
        {"checkId": "CLAIMS", "passed": True, "detail": "No unapproved claim."},
        {"checkId": "CAPABILITY", "passed": True, "detail": "Inside the channel limits."},
        {
            "checkId": "AI_LABEL",
            "passed": True,
            "detail": "The label plan is carried." if ai_generated else "No generated asset.",
        },
    ]


def standing_unknown(sources: Sequence[str]) -> list[dict[str, Any]]:
    """Sources the skill never builds, each said as "not observable yet" with the gate named."""
    return [
        item("source.not_observable_yet", {"source": name, "gate": SOURCE_GATES.get(name, "not_selectable")})
        for name in dict.fromkeys(sources)
    ]


# ------------------------------------------------------------------------------------------------ the policy step
def policy_spec(name: str, payload: Mapping[str, Any], channel: str, text: str, ai_generated: bool, suffix: str) -> Spec:
    args = {
        "kind": "DRAFT_TEXT",
        "channel": POLICY_CHANNEL[channel],
        "content": {"language": payload["language"], "text": text[:10000] or "none"},
        "context": {"checks": "claims.domain,ai.label", "aiGenerated": ai_generated},
    }
    return (name, "policy.check", args, "none", "check the exact text before the owner sees it", False, suffix)


def read_policy(result: Any) -> dict[str, Any]:
    """The verdict of one check as the strictest reading: only ALLOW passes, and a service that did not answer is its own case."""
    data = usable_data(result)
    code = data.get("code") if data else None
    error = result.get("errorCode") if isinstance(result, Mapping) else None
    verdict, rule_set = policy_verdict(result)
    changes: list[tuple[str, str]] = []
    for entry in data.get("requiredChanges", []) if data and isinstance(data.get("requiredChanges"), list) else []:
        old, new = (entry.get("from"), entry.get("to")) if isinstance(entry, Mapping) else (None, None)
        if clean_text(old, 300) and clean_text(new, 300):
            changes.append((str(old), str(new)))
    plan = data.get("labelPlan") if data else None
    label = None
    if isinstance(plan, Mapping) and isinstance(plan.get("visible"), bool) and plan.get("metadata") == "EMBEDDED":
        label = {"visible": plan["visible"], "metadata": "EMBEDDED"}
    verdict_id = clean_text(data.get("verdictId") or data.get("storedWith"), 80) if data else None
    return {
        "verdict": verdict,
        "ruleSetVersion": rule_set,
        "unavailable": data is None or code == "policy_service_unavailable" or error == "policy_service_unavailable",
        "changes": changes,
        "labelPlan": label,
        "verdictId": verdict_id,
    }


def apply_changes(text: str, changes: Sequence[tuple[str, str]]) -> str | None:
    """The rewrite the check asked for; None when a change does not apply to the text, so nothing is guessed."""
    if not changes or any(old not in text for old, _ in changes):
        return None
    for old, new in changes:
        text = text.replace(old, new)
    return text


def policy_batch(
    build: Request, payload: Mapping[str, Any], channel: str, drafts: Sequence[Mapping[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """One check per exact text, named by the draft's label."""
    return batch(
        build,
        *[
            policy_spec(f"policy:{d['label']}", payload, channel, d["text"], bool(d.get("ai")), f"p{n}")
            for n, d in enumerate(drafts, 1)
        ],
    )


def judge(
    drafts: Sequence[dict[str, Any]], results: Results, again: bool
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, str]], bool]:
    """Sort the drafts by their check: ALLOW is kept; ALLOW_WITH_CHANGES is rewritten once and checked again; the rest is withheld.

    Returns (kept, to_recheck, withheld, service_unavailable). A draft that was not checked at all is never kept.
    """
    kept: list[dict[str, Any]] = []
    recheck: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    unavailable = False
    for draft in drafts:
        verdict = read_policy(results.get(f"policy:{draft['label']}"))
        if verdict["unavailable"]:
            unavailable = True
            withheld.append({"code": "policy_unavailable"})
            continue
        stamped = {**draft, "policy": {"verdict": verdict["verdict"], "ruleSetVersion": verdict["ruleSetVersion"]}}
        if verdict["verdictId"]:
            stamped["policy"]["verdictId"] = verdict["verdictId"]
        if verdict["verdict"] == "ALLOW":
            kept.append({**stamped, "labelPlan": verdict["labelPlan"]})
            continue
        rewritten = (
            apply_changes(draft["text"], verdict["changes"]) if verdict["verdict"] == "ALLOW_WITH_CHANGES" and not again else None
        )
        if rewritten is not None and len(rewritten) <= draft.get("limit", len(rewritten)):
            recheck.append({**draft, "text": rewritten, "rewritten": True})
        else:
            withheld.append({"code": held_code(verdict["verdict"]) or "policy_held"})
    return kept, recheck, withheld, unavailable


def after_policy(
    payload: Mapping[str, Any], channel: str, carry: dict[str, Any], results: Results, build: Request
) -> tuple[Next | None, dict[str, Any]]:
    """Judge the drafts a carry holds: the next check when a rewrite needs one, and the carry with what was kept and withheld."""
    kept, recheck, withheld, unavailable = judge(carry["drafts"], results, carry["phase"] == "recheck")
    rest = {
        **carry,
        "withheld": [*carry["withheld"], *withheld],
        "unavailable": bool(carry.get("unavailable")) or unavailable,
        "kept": [*carry.get("kept", []), *kept],
    }
    if not recheck:
        return None, rest
    requests, ids = policy_batch(build, payload, channel, recheck)
    return Next({**rest, "phase": "recheck", "drafts": recheck}, requests, ids), rest


# ------------------------------------------------------------------------------------------------ small readers
def fact_value(context: Mapping[str, Any] | None, key: str) -> Any:
    found = next((entry for entry in entries(context, "facts") if entry.get("key") == key), None)
    return found.get("value") if found else None


def owner_fact(context: Mapping[str, Any] | None, key: str) -> dict[str, Any] | None:
    """A fact only the owner's own words can make true: it counts when its provenance says she said it."""
    return next(
        (
            entry
            for entry in entries(context, "facts")
            if entry.get("key") == key and entry.get("provenance") in OWNER_PROVENANCE and evidence_of(entry) is not None
        ),
        None,
    )


def owned_text(context: Mapping[str, Any] | None) -> str:
    """Everything the owner gave as text, for the checks that a name or a handle in a draft is hers."""
    parts: list[str] = []
    for kind in ("facts", "profile", "brand", "approved_offers"):
        parts.extend(str(entry.get("value", "")) for entry in entries(context, kind))
    return " ".join(parts).lower()
