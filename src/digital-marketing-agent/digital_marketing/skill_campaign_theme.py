"""Skill TH, campaign and theme engine: three master themes, the theme cascade under an approved master, and the results read-back."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §6 Skill TH (SK-TH-R001 to SK-TH-R014)
# Implements: work-contracts/WC-214-first-release-skills.md WC214-R090 to WC214-R103
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from .operation import SENSITIVE_LAYERS, _key, _node
from .owner_message import item, owner_message
from .skill_wave3_common import (
    MONTH,
    Results,
    calendar_entries,
    cite,
    clean_text,
    context_refs,
    context_request,
    cost_not_cleared,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    evidence_index,
    finding_proposal,
    finish_review,
    has_banned_claim,
    ledger_group,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    month_bounds,
    not_ready,
    payload_language,
    pinned_layers,
    policy_request,
    policy_state,
    prediction_proposal,
    range_of,
    refuse_observations,
    result_body,
    safe_date,
    stepped,
)
from .skills import SkillInputDenied

SKILL_ID = "CAMPAIGN_THEME_ENGINE"
L4_LAYER = "skill_theme_engine@1"
MASTER_OPTIONS = 3
HORIZON_DAYS = 28
METRICS = ("theme_engagement", "campaign_outcome")
UNREAD = ["competitors_unread", "engagement_unread"]
_KEEP = ("calendar", "channel", "toolResults")
_TOOL_NAMES = {
    "context.read": "context",
    "ledger.read": "ledger",
    "credit.estimate": "credit",
    "llm.complete": "model",
    "policy.check": "policy",
}


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        refuse_observations(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_THEME_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        enabled = payload.get("enabledLayers", [])
        if not isinstance(enabled, list) or not all(isinstance(layer, str) for layer in enabled):
            raise SkillInputDenied("DMA_THEME_LAYERS_INVALID")
        clean["enabledLayers"] = list(enabled)
        month = payload.get("month")
        if (month is None and operation != "REVIEW_THEME_RESULTS") or (
            month is not None and not (isinstance(month, str) and MONTH.fullmatch(month))
        ):
            raise SkillInputDenied("DMA_PLAN_MONTH_INVALID")
        if month is not None:
            clean["month"] = month
        platforms = payload.get("platforms", ["FACEBOOK"])
        if not isinstance(platforms, list) or not platforms or not all(isinstance(value, str) for value in platforms):
            raise SkillInputDenied("DMA_THEME_PLATFORMS_INVALID")
        clean["platforms"] = [value.upper() for value in platforms[:4]]
        if operation == "BUILD_THEME_CASCADE":
            clean["parent"] = _approved_parent(payload.get("parent"))
        return clean

    return validate


def _approved_parent(parent: Any) -> dict[str, Any]:
    """The cascade is built only under the one master theme the owner approved (the rule `build_plan_level` applies)."""
    if not isinstance(parent, Mapping) or parent.get("level") != "MASTER_THEME":
        raise SkillInputDenied("DMA_PLAN_PARENT_REQUIRED")
    if parent.get("approved") is not True:
        raise SkillInputDenied("DMA_PLAN_PARENT_NOT_APPROVED")
    key, title = clean_text(parent.get("key"), 120), clean_text(parent.get("title"), 160)
    if key is None or title is None:
        raise SkillInputDenied("DMA_PLAN_PARENT_REQUIRED")
    kept: dict[str, Any] = {"level": "MASTER_THEME", "approved": True, "key": key, "title": title}
    for name in ("body", "startDate", "endDate"):
        if isinstance(parent.get(name), str):
            kept[name] = parent[name]
    return kept


def _ids(requests: list[dict[str, Any]]) -> dict[str, str]:
    return {_TOOL_NAMES[request["tool"]]: request["id"] for request in requests}


def _plan_master(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    text = f"operation=PROPOSE_MASTER_THEMES; month={payload['month']}; options={MASTER_OPTIONS}"
    requests = [
        context_request(request, ["profile", "facts", "goals", "approved_offers", "brand"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "frontier"),
        model_request(request, payload, "frontier", text),
    ]
    return requests, _ids(requests)


def _plan_cascade(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    parent = payload["parent"]
    text = f"operation=BUILD_THEME_CASCADE; month={payload['month']}; master={parent['key']}"
    # The policy check runs on the only text held before the model answers, the approved master: a step runs once.
    checked = f"{parent['title']} {parent.get('body', '')}".strip()
    requests = [
        context_request(request, ["profile", "facts", "goals", "approved_offers"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", text),
        policy_request(request, payload, "CLAIMS_DOMAIN", checked),
    ]
    return requests, _ids(requests)


def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["goals", "facts"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_THEME_RESULTS"),
    ]
    return requests, _ids(requests)


def _gate(kind: str, payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    """Readiness: a confirmed profile, a maturity score and a calendar in the pinned L3 layer; otherwise one question."""
    profile, facts = entries(res.get("context"), "profile"), entries(res.get("context"), "facts")
    if not any(entry.get("state") == "CONFIRMED" for entry in profile):
        return not_ready(kind, "profile_unconfirmed", "ask.confirm_profile")
    if not any(entry.get("key") == "maturity_score" and entry.get("value") is not None for entry in [*profile, *facts]):
        return not_ready(kind, "score_missing", "ask.maturity_score")
    if not calendar_entries(payload):
        return not_ready(kind, "calendar_missing", "ask.festival_dates")
    return None


def _index(payload: dict[str, Any], res: Results) -> tuple[dict[str, dict[str, str]], dict[str, str]]:
    context = res.get("context")
    calendar = calendar_entries(payload)
    groups = [entries(context, kind) for kind in ("profile", "facts", "goals", "approved_offers", "brand")]
    index = evidence_index(
        *groups, calendar, ledger_group(res.get("ledger"), "results"), ledger_group(res.get("ledger"), "lessons")
    )
    layers = {str(entry["id"]): str(entry["layer"]) for entry in calendar if isinstance(entry.get("layer"), str)}
    return index, layers


def _screen(
    raw: Any, payload: dict[str, Any], index: dict[str, dict[str, str]], layers: dict[str, str]
) -> tuple[dict[str, Any] | None, str]:
    """One model option: a reason, evidence it cites, the owner's language and no sensitive layer the owner left off."""
    if not isinstance(raw, Mapping):
        return None, "option_invalid"
    title, reason = clean_text(raw.get("title"), 160), clean_text(raw.get("reason"), 300)
    if title is None or reason is None:
        return None, "option_invalid"
    if raw.get("language", payload["language"]) != payload["language"]:
        return None, "language_mismatch"
    cited = raw.get("evidenceIds")
    named = raw.get("layer")
    seen = {named if isinstance(named, str) else None}
    if isinstance(cited, list):
        seen.update(layers.get(value) for value in cited if isinstance(value, str))
    if any(layer in SENSITIVE_LAYERS and layer not in payload["enabledLayers"] for layer in seen):
        return None, "layer_off"
    evidence = cite(index, cited)
    if evidence is None:
        return None, "evidence_missing"
    if has_banned_claim(title, reason):
        return None, "claim_banned"
    return {"title": title, "reason": reason, "evidence": evidence}, ""


def _period(raw: Mapping[str, Any], first: date, last: date) -> tuple[date, date] | None:
    start, end = safe_date(raw.get("startDate"), first), safe_date(raw.get("endDate"), last)
    return (start, end) if start is not None and end is not None and start <= end else None


def _stamp(
    node: dict[str, Any], node_type: str, screened: dict[str, Any], info: dict[str, str], extra: Mapping[str, Any]
) -> None:
    node["payload"] = {
        "type": node_type,
        "evidence": screened["evidence"],
        "limitations": [],
        "modelUsed": info["modelUsed"],
        **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {}),
        **extra,
    }


def _finish_master(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "MASTER_THEME_PROPOSALS"
    gate = _gate(kind, payload, res)
    if gate is not None:
        return gate
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    index, layers = _index(payload, res)
    info = model_info(res.get("model"))
    first, last = month_bounds(payload["month"])
    chosen: list[tuple[dict[str, Any], tuple[date, date], dict[str, Any] | None]] = []
    withheld: list[dict[str, str]] = []
    raw_options = parsed.get("options")
    for raw in raw_options[:6] if isinstance(raw_options, list) else []:
        screened, code = _screen(raw, payload, index, layers)
        period = _period(raw, first, last) if screened is not None else None
        if screened is None or period is None:
            withheld.append({"code": code or "option_invalid"})
        elif any(screened["title"] == other[0]["title"] for other in chosen):
            withheld.append({"code": "option_repeated"})
        elif len(chosen) < MASTER_OPTIONS:
            chosen.append((screened, period, range_of(raw.get("expectedRange"), index)))
    alternatives = _key("alternatives", payload["month"], *sorted(entry[0]["title"] for entry in chosen))
    proposals: list[dict[str, Any]] = []
    for screened, (start, end), expected in chosen:
        node = _node("MASTER_THEME", screened["title"], screened["reason"], start, end, None)
        _stamp(node, "MASTER_THEME", screened, info, {"expectedRange": expected, "alternativesKey": alternatives})
        node["payload"]["limitations"] = [*UNREAD, *([] if expected else ["range_nei"])]
        proposals.append(node)
    nodes = list(proposals)
    if len(nodes) < MASTER_OPTIONS:
        proposals.append(
            finding_proposal(
                "THEME_FINDING", "Thin evidence", "Fewer than three themes had evidence to stand on.", "THIN_EVIDENCE",
                payload["month"], limitations=["thin_evidence"], modelUsed=info["modelUsed"],
            )
        )  # fmt: skip
    unknown = [item("nei.competitor_themes"), item("nei.theme_engagement"), item("nei.city_events")]
    if any(node["payload"]["expectedRange"] is None for node in nodes):
        unknown.append(item("nei.expected_range"))
    if not ledger_ready(res.get("ledger")):
        unknown.append(item("nei.not_enough_data"))
    limitations = [*UNREAD, "city_events_unread", *(["model_fallback"] if "fallbackFrom" in info else [])]
    message = owner_message(
        observed=[item("themes.options_ready", {"count": len(nodes)})] if nodes else [],
        unknown=unknown,
        next_step=item("themes.pick_one") if nodes else None,
        options=[item("theme.option", {"key": node["proposalKey"], "level": "MASTER_THEME"}) for node in nodes],
        evidence_refs=[entry["id"] for node in nodes for entry in node["payload"]["evidence"]],
    )
    return result_body(kind, "COMPLETE" if len(nodes) == MASTER_OPTIONS else "PARTIAL", proposals, limitations, message, withheld)


def _finish_cascade(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "THEME_CASCADE_PROPOSALS"
    gate = _gate(kind, payload, res)
    if gate is not None:
        return gate
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    policy = policy_state(res.get("policy"))
    if policy in {"FAIL", "HOLD_FOR_OWNER"}:
        message = owner_message(unknown=[item("limit.policy_held", {"verdict": policy.lower()})])
        return result_body(kind, "PARTIAL", [], ["policy_held"], message)
    index, layers = _index(payload, res)
    info = model_info(res.get("model"))
    parent = payload["parent"]
    first, last = month_bounds(payload["month"])
    first, last = safe_date(parent.get("startDate"), first) or first, safe_date(parent.get("endDate"), last) or last
    limitations = [
        *UNREAD,
        *([] if policy == "PASS" else ["claims_unchecked"]),
        *(["model_fallback"] if "fallbackFrom" in info else []),
    ]
    extra = {"policyVerdict": "PASS" if policy == "PASS" else None}
    withheld: list[dict[str, str]] = []
    weeks: dict[int, dict[str, Any]] = {}
    raw_weeks = parsed.get("weekly")
    for position, raw in enumerate(raw_weeks[:6] if isinstance(raw_weeks, list) else []):
        screened, code = _screen(raw, payload, index, layers)
        period = _period(raw, first, last) if screened is not None else None
        if screened is not None and raw.get("parentKey", parent["key"]) != parent["key"]:
            screened, code = None, "chain_broken"
        if screened is None or period is None:
            withheld.append({"code": code or "option_invalid"})
            continue
        node = _node("WEEKLY_THEME", screened["title"], screened["reason"], period[0], period[1], parent["key"])
        _stamp(node, "THEME_LEVEL", screened, info, extra)
        weeks[position] = node
    posts: list[dict[str, Any]] = []
    raw_posts = parsed.get("individual")
    for raw in raw_posts[:18] if isinstance(raw_posts, list) else []:
        screened, code = _screen(raw, payload, index, layers)
        week_index = raw.get("weekIndex") if isinstance(raw, Mapping) else None
        week = weeks.get(week_index) if isinstance(week_index, int) and not isinstance(week_index, bool) else None
        day = (
            safe_date(raw.get("date"), date.fromisoformat(week["startDate"]))
            if week is not None and screened is not None
            else None
        )
        if screened is not None and (week is None or day is None):
            screened, code = None, "chain_broken"
        if screened is None or week is None or day is None:
            withheld.append({"code": code or "option_invalid"})
            continue
        platform = str(raw.get("platform", "")).upper()
        platform = platform if platform in payload["platforms"] else payload["platforms"][0]
        node = _node("INDIVIDUAL_THEME", screened["title"], screened["reason"], day, day, week["proposalKey"], platform)
        _stamp(node, "THEME_LEVEL", screened, info, extra)
        posts.append(node)
    nodes = [*weeks.values(), *posts]
    for node in nodes:
        node["payload"]["limitations"] = list(limitations)
    prediction = prediction_proposal(parsed.get("prediction"), index, METRICS, HORIZON_DAYS, parent["key"])
    proposals = [*([prediction] if prediction else []), *nodes]
    unknown = [item("nei.competitor_themes"), item("nei.theme_engagement")]
    if policy != "PASS":
        unknown.append(item("limit.claims_unchecked"))
    if prediction is None:
        unknown.append(item("nei.prediction"))
    message = owner_message(
        observed=[item("cascade.ready", {"weeks": len(weeks), "posts": len(posts)})] if nodes else [],
        unknown=unknown,
        next_step=item("cascade.review") if nodes else None,
        evidence_refs=[entry["id"] for node in nodes for entry in node["payload"]["evidence"]],
    )
    status = "COMPLETE" if nodes and prediction else "PARTIAL"
    return result_body(kind, status, proposals, [*limitations, *([] if prediction else ["prediction_nei"])], message, withheld)


def _finish_review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    return finish_review(payload, res, kind="THEME_RESULTS_REVIEW", finding_type="THEME_FINDING", skill_id=SKILL_ID)


_MASTER, _MASTER_STEPS = stepped("PROPOSE_MASTER_THEMES", _validate("PROPOSE_MASTER_THEMES"), _plan_master, _finish_master)
_CASCADE, _CASCADE_STEPS = stepped("BUILD_THEME_CASCADE", _validate("BUILD_THEME_CASCADE"), _plan_cascade, _finish_cascade)
_REVIEW, _REVIEW_STEPS = stepped("REVIEW_THEME_RESULTS", _validate("REVIEW_THEME_RESULTS"), _plan_review, _finish_review)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "PROPOSE_MASTER_THEMES"): _MASTER,
    (SKILL_ID, "BUILD_THEME_CASCADE"): _CASCADE,
    (SKILL_ID, "REVIEW_THEME_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "PROPOSE_MASTER_THEMES"): _MASTER_STEPS,
    (SKILL_ID, "BUILD_THEME_CASCADE"): _CASCADE_STEPS,
    (SKILL_ID, "REVIEW_THEME_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "PROPOSE_MASTER_THEMES"): {"PLAN_NODE": "MASTER_THEME", "FINDING": "THEME_FINDING"},
    (SKILL_ID, "BUILD_THEME_CASCADE"): {"PLAN_NODE": "THEME_LEVEL", "PREDICTION": "PREDICTION_RANGE", "FINDING": "THEME_FINDING"},
    (SKILL_ID, "REVIEW_THEME_RESULTS"): {"FINDING": "THEME_FINDING", "LESSON": "LEDGER_LESSON"},
}
