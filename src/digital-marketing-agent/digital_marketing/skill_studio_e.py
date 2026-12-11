"""Shared building blocks of the content studio skills SP, BR and SB: the staged operation wrapper, the independent ledger view, tool answers, handles and messages."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §3 to §10 Skill SP (SK-SP-R001 to SK-SP-R014)
# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §3 to §10 Skills BR and SB (SK-BR-R001 to R014, SK-SB-R001 to R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R099 to WC218-R141
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from .operation import _plain
from .owner_message import item
from .skill_shared_a import request_builder
from .skill_wave3_common import (
    USABLE,
    Results,
    clean_text,
    context_refs,
    domain_layer,
    entries,
    ledger_ready,
    payload_language,
    pinned_layers,
    refuse_observations,
    result_body,
    usable,
)
from .skill_wave4f_common import (
    BEFORE_AFTER,
    brand_rules,
    checked_message,
    gate_result,
    guard_payload,
    owner_numbers,
    prediction_for,
    screen_text,
)
from .skills import SkillInputDenied

Request = Callable[..., dict[str, Any]]
Advance = Callable[[dict[str, Any], int, Results, dict[str, Any], Request], dict[str, Any]]
PENDING = "_pending"
MAX_STAGES = 6
TOOL_NAMES = {
    "context.read": "context",
    "ledger.read": "ledger",
    "credit.estimate": "credit",
    "llm.complete": "model",
    "policy.check": "policy",
    "media.estimate": "estimate",
    "media.render": "render",
}
ARTIFACT_ID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
DIGEST = re.compile(r"^[0-9a-f]{64}$")
PROTECTED_KEYS = frozenset({"business_name", "legal_name", "address", "phone", "hours", "opening_hours", "website"})
# What a media error word is shown as: a closed list of plain codes, never the vendor's text.
MEDIA_WORDS = frozenset(
    {
        "ladder_not_satisfied", "safety_unavailable", "brief_not_approved", "likeness_consent_missing", "label_failed",
        "media_quarantine", "vendor_not_enabled", "not_enabled",
    }
)  # fmt: skip
POLICY_VERDICTS = frozenset({"ALLOW", "ALLOW_WITH_CHANGES", "HOLD_FOR_OWNER", "BLOCK"})
INDEX_CAP = 100


# ------------------------------------------------------------------------------------------------ input
def common_payload(payload: dict[str, Any], operation: str, l4: str) -> dict[str, Any]:
    """What every studio operation accepts: no credential, no observation source, a language, a domain and pinned layers."""
    guard_payload(payload)
    refuse_observations(payload)
    clean: dict[str, Any] = {name: payload[name] for name in ("toolResults",) if name in payload}
    clean["operation"] = operation
    clean["language"] = payload_language(payload)
    if clean_text(payload.get("domain"), 80) is None:
        raise SkillInputDenied("DMA_STUDIO_DOMAIN_INVALID")
    clean["domain"] = payload["domain"]
    clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), l4)
    clean["contextRefs"] = context_refs(payload)
    return clean


def approved_reference(raw: Any) -> dict[str, Any] | None:
    """An approved item the platform passed in (a theme, a script, a sketch): its key, title and the owner's approval; else None."""
    if not isinstance(raw, Mapping) or raw.get("approved") is not True:
        return None
    key = clean_text(raw.get("key"), 120)
    if key is None:
        return None
    kept: dict[str, Any] = {"key": key, "approved": True}
    for name in ("title", "body", "startDate", "endDate", "supersedes"):
        value = raw.get(name)
        if isinstance(value, str) and clean_text(value, 600) is not None:
            kept[name] = value.strip()
    return kept


def artifact_of(raw: Any) -> dict[str, str] | None:
    """An artifact id and its digest, only in the shape the media tools accept."""
    if not isinstance(raw, Mapping):
        return None
    ident, digest = raw.get("artifactId"), raw.get("digest")
    if (
        not isinstance(ident, str)
        or not ARTIFACT_ID.fullmatch(ident)
        or not isinstance(digest, str)
        or not DIGEST.fullmatch(digest)
    ):
        return None
    return {"artifactId": ident, "digest": digest}


# ------------------------------------------------------------------------------------------------ staged operations
def tool_ids(requests: Sequence[dict[str, Any]]) -> dict[str, str]:
    return {TOOL_NAMES[request["tool"]]: request["id"] for request in requests}


def pending(requests: list[dict[str, Any]], carry: dict[str, Any]) -> dict[str, Any]:
    """The step needs more tools: the next requests and what the next step must remember (never a tool result as a whole)."""
    return {PENDING: {"requests": requests, "carry": carry}}


def _direct_request(
    tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str
) -> dict[str, Any]:
    return {"id": f"tr_d{suffix}", "tool": tool, "args": args}


def _later(step: int, allowed: frozenset[str]) -> Request:
    """The request builder of a later step; it refuses a tool the operation did not declare, as the first step's builder does."""
    build = request_builder(step)

    def request(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        if tool not in allowed:
            raise SkillInputDenied("DMA_STUDIO_TOOL_NOT_DECLARED")
        return build(tool, args, cost_class, purpose, required, suffix)

    return request


def staged(
    operation: str,
    validate: Callable[[dict[str, Any]], dict[str, Any]],
    gate: Callable[[dict[str, Any]], dict[str, Any] | None],
    plan: Callable[[dict[str, Any], Request], list[dict[str, Any]]],
    advance: Advance,
    allowed: frozenset[str],
) -> tuple[Callable[[dict[str, Any]], dict[str, Any]], tuple[Callable[..., Any], Callable[..., Any]]]:
    """One operation as its 1.0.0 form and its (start, resume) pair, in as many steps as the tools need.

    `gate` is the readiness check that needs no tool: when it holds the operation answers at once and asks for nothing.
    `advance` reads one step's answers and returns the finished result or `pending(...)` for the next step.
    """

    def start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
        clean = validate(payload)
        if gate(clean) is not None:
            return None
        requests = plan(clean, request)
        state = {"op": operation, "payload": clean, "stage": 1, "ids": tool_ids(requests), "carry": {}}
        return {"state": state, "tool_requests": requests}

    def resume(state: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        stage = int(state["stage"])
        results = {name: by_id[request_id] for name, request_id in state["ids"].items() if request_id in by_id}
        outcome = advance(state["payload"], stage, results, state["carry"], _later(stage + 1, allowed))
        if PENDING not in outcome:
            return outcome
        wanted = outcome[PENDING]
        next_state = {
            "op": operation,
            "payload": state["payload"],
            "stage": stage + 1,
            "ids": tool_ids(wanted["requests"]),
            "carry": wanted["carry"],
        }
        return {"state": next_state, "tool_requests": wanted["requests"]}

    def direct(payload: dict[str, Any]) -> dict[str, Any]:
        clean = validate(payload)
        held = gate(clean)
        if held is not None:
            return held
        supplied = clean.get("toolResults", {})
        results = (
            {name: value for name, value in supplied.items() if isinstance(value, dict)} if isinstance(supplied, dict) else {}
        )
        carry: dict[str, Any] = {}
        for stage in range(1, MAX_STAGES + 1):
            outcome = advance(clean, stage, results, carry, _direct_request)
            if PENDING not in outcome:
                return outcome
            carry = outcome[PENDING]["carry"]
        raise SkillInputDenied("DMA_STUDIO_STAGES_EXCEEDED")  # pragma: no cover

    return direct, (start, resume)


# ------------------------------------------------------------------------------------------------ what a tool answered
def independent(result: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The ledger answer with only the results the platform measured itself; an `AGENT_STATED` or owner-said value never counts."""
    if not usable(result):
        return dict(result) if isinstance(result, Mapping) else None
    assert result is not None
    data = dict(result["data"])
    rows = data.get("results")
    if isinstance(rows, list):
        data["results"] = [row for row in rows if isinstance(row, Mapping) and row.get("derivation") == "INDEPENDENT"]
    return {**result, "data": data}


def compact_ledger(result: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """What a later step needs of a ledger answer that holds data: ids, provenance and dates only, at most forty of each."""
    if not ledger_ready(result):
        return None
    keep = ("id", "provenance", "observedAt", "derivation")
    slim = {
        name: [{field: row[field] for field in keep if field in row} for row in entries(result, name)[:40]] for name in _GROUPS
    }
    return {"status": "OK", "data": {"status": "ok", **slim}}


_GROUPS = ("results", "lessons", "reconciliations")


def credit_read(result: Mapping[str, Any] | None) -> tuple[str, str | None]:
    """The credit decision and the estimate id. A refused ladder still carries `DENY`; a missing or odd answer is never PROCEED."""
    data = result.get("data") if isinstance(result, Mapping) else None
    if not isinstance(data, Mapping) or data.get("decision") not in {"PROCEED", "NEEDS_OWNER_YES", "DENY"}:
        return "MISSING", None
    decision = str(data["decision"])
    if decision == "PROCEED" and (not isinstance(result, Mapping) or result.get("status") not in USABLE):
        return "MISSING", None
    estimate = data.get("estimateId")
    return decision, _plain(estimate, 64) if isinstance(estimate, str) and estimate.strip() else None


def estimate_read(result: Mapping[str, Any] | None) -> tuple[bool, str | None]:
    """Whether `media.estimate` answered usably and cleared the round, and the estimate id it gave."""
    if not usable(result):
        return False, None
    assert result is not None
    data = result["data"]
    decision = data.get("decision")
    estimate = data.get("estimateId")
    cleared = decision in (None, "PROCEED") and isinstance(estimate, str) and bool(estimate.strip())
    return cleared, _plain(estimate, 64) if cleared else None


def policy_read(result: Mapping[str, Any] | None) -> tuple[str, str, str | None]:
    """`PASS` (ALLOW only), `HELD` (any other verdict) or `NOT_CHECKED` (no usable answer, or the check service down), the verdict, a reference to it.

    The reference is the rule set and the digest of the text the check ran on; without a digest there is none.
    """
    if usable(result):
        assert result is not None
        data = result["data"]
        verdict = data.get("verdict")
        if verdict in POLICY_VERDICTS:
            digest, rule_set = data.get("artifactDigest"), data.get("ruleSetVersion")
            ref = f"{_plain(rule_set, 40)}@{_plain(digest, 80)}" if isinstance(digest, str) and digest.strip() else None
            return ("PASS" if verdict == "ALLOW" else "HELD"), str(verdict), ref
    return "NOT_CHECKED", "NOT_ENABLED", None


def media_word(code: Any) -> str:
    text = str(code or "").lower()
    return text if text in MEDIA_WORDS else "media_error"


def render_handles(result: Mapping[str, Any] | None) -> tuple[list[dict[str, str]], str, str | None]:
    """Handles only (asset id and digest), a plain limitation when nothing was made, and the job reference. No path, no price."""
    if not isinstance(result, Mapping):
        return [], "media_missing", None
    data = result.get("data") if isinstance(result.get("data"), Mapping) else {}
    assert isinstance(data, Mapping)
    if result.get("status") not in USABLE or not data:
        return [], media_word(result.get("errorCode")), None
    job = data.get("jobId")
    job_ref = _plain(job, 64) if isinstance(job, str) and job.strip() else None
    if data.get("state") != "READY":
        return [], media_word(data.get("errorCode") or data.get("state")), job_ref
    handles: list[dict[str, str]] = []
    assets = data.get("assets")
    for asset in assets[:10] if isinstance(assets, list) else []:
        if (
            isinstance(asset, Mapping)
            and asset.get("kind") == "image"
            and isinstance(asset.get("assetId"), str)
            and isinstance(asset.get("digest"), str)
        ):
            handles.append({"assetId": _plain(asset["assetId"], 64), "digest": _plain(asset["digest"], 80)})
    return handles, "" if handles else "media_empty", job_ref


# ------------------------------------------------------------------------------------------------ text checks
def strings_of(value: Any) -> list[str]:
    """Every text in a nested structure, for the checks that run on all of a proposal's words."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, Mapping):
        return [text for child in value.values() for text in strings_of(child)]
    if isinstance(value, (list, tuple)):
        return [text for child in value for text in strings_of(child)]
    return []


def screening_carry(context: Mapping[str, Any] | None) -> dict[str, Any]:
    """What a later step needs to screen words: the owner's banned words and approved claims, and every figure she gave."""
    facts = entries(context, "facts")
    return {"rules": brand_rules(context), "owned": sorted(owner_numbers(facts))}


def text_problem(texts: Sequence[str], carry: Mapping[str, Any], language: str, raw_language: Any) -> str:
    """The first reason these words may not go to the owner: language, brand voice, a claim, a figure she never gave, before and after."""
    code = screen_text(
        texts,
        language=language,
        raw_language=raw_language,
        rules=carry["rules"],
        owned={float(number) for number in carry["owned"]},
    )
    if code:
        return code
    return "before_after_banned" if any(BEFORE_AFTER.search(text) for text in texts) else ""


def prediction_of(
    raw: Any, index: Mapping[str, dict[str, str]], metric: str, horizon: int, skill_id: str, operation: str, *key: str
) -> tuple[dict[str, Any] | None, str]:
    """A PREDICTION or the reason it is not recorded: no basis cited (no baseline), a single number, or nothing offered (NEI)."""
    if raw is None:
        return None, "prediction_nei"
    baseline = isinstance(raw, Mapping) and _basis_cited(index, raw.get("basisIds"))
    return prediction_for(raw, index, (metric,), horizon, skill_id, operation, baseline, *key)


def _basis_cited(index: Mapping[str, dict[str, str]], raw: Any) -> bool:
    return isinstance(raw, list) and bool(raw) and all(isinstance(value, str) and value in index for value in raw)


def trim_index(index: Mapping[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """What a step passes on of the evidence it may cite: a hundred entries at most."""
    return dict(list(index.items())[:INDEX_CAP])


# ------------------------------------------------------------------------------------------------ results and messages
def say(
    *,
    observed: Sequence[dict[str, Any]] = (),
    unknown: Sequence[dict[str, Any]] = (),
    ask: dict[str, Any] | None = None,
    next_step: str,
    options: Sequence[str] = (),
    refs: Sequence[str] = (),
) -> dict[str, Any]:
    """The closed OwnerMessage with a next step always present and a ref on every observed entry."""
    return checked_message(
        set(),
        observed=observed,
        unknown=unknown,
        ask=ask,
        next_step=item(next_step),
        options=[item(code) for code in options],
        evidence_refs=list(refs),
    )


def not_ready_result(kind: str, reason: str, question: str) -> dict[str, Any]:
    """The readiness gate is not met: the reason, one question, a next step and no proposal."""
    return gate_result(kind, reason, item(question), set())


def stopped(
    kind: str, code: str, params: Mapping[str, Any], limitation: str, ask: dict[str, Any] | None = None
) -> dict[str, Any]:
    """The step stops with nothing proposed: why, in a code, and at most the one question that would let it go on."""
    message = say(unknown=[item(code, params)], ask=ask, next_step="step.stopped")
    return result_body(kind, "PARTIAL", [], [limitation], message)


def cost_stop(kind: str, decision: str) -> dict[str, Any]:
    """Credit guard said stop: `NEEDS_OWNER_YES` asks for her yes, anything else (`DENY`, no answer) asks for nothing."""
    ask = item("ask.approve_cost") if decision == "NEEDS_OWNER_YES" else None
    return stopped(kind, "limit.cost_not_cleared", {"decision": decision.lower()}, "cost_not_cleared", ask)


def add_standing(body: dict[str, Any], unknown: Sequence[str], limitations: Sequence[str]) -> dict[str, Any]:
    """Add what this skill can never see (as unknown lines and limitations) to a finished result, keeping its message otherwise."""
    previous = body["ownerMessage"]
    known = {entry["code"] for entry in previous["unknown"]}
    extra = [item(code) for code in unknown if code not in known]
    message = checked_message(
        set(),
        observed=previous["observed"],
        unknown=[*previous["unknown"], *extra],
        ask=previous["ask"],
        next_step=previous["nextStep"] or item("step.stopped"),
        options=previous["options"],
        evidence_refs=previous["evidenceRefs"],
    )
    return {**body, "ownerMessage": message, "limitations": list(dict.fromkeys([*body["limitations"], *limitations]))}
