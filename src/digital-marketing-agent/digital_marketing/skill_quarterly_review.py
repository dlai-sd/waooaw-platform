"""Skill 21, quarterly strategy review: the week-12 review of the quarter and the week-13 goals. It reads only the context and the ledger."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §Skill 21 (SK-21-R001 to SK-21-R013)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R061 to WC217-R073
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from .owner_message import item, owner_message
from .skill_support_b import Requester, policy_verdict
from .skill_support_d import (
    PREDICTION_UNITS,
    agent_stated,
    dated,
    has_contact_data,
    has_money,
    iso_date,
    ledger_index,
    lowered,
    make_proposal,
    prediction_proposal,
    required_date,
)
from .skill_wave3_common import (
    CHANNELS,
    CONFIDENCE,
    Results,
    cite,
    clean_text,
    context_refs,
    context_request,
    cost_not_cleared,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    has_banned_claim,
    is_number,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    not_ready,
    payload_language,
    pinned_layers,
    refuse_observations,
    result_body,
    usable,
)
from .skills import SkillInputDenied

SKILL_ID = "QUARTERLY_STRATEGY_REVIEW"
SKILL_VERSION = "1.0.0"
PREPARE = "PREPARE_QUARTERLY_REVIEW"
PROPOSE = "PROPOSE_QUARTER_GOALS"
L4_LAYER = "skill_quarterly_strategy_review@1"
# Launch defaults (record section 1.5): the owner-in-role confirms them; the platform placeholder for the 60 days is BL 13.1.
MIN_BASELINE_DAYS = 90
MIN_RESULT_DAYS = 60
HORIZON_DAYS = 90
LEDGER_DAYS = 120
MAXIMUM_GOALS = 3
MAXIMUM_LINES = 8
# The four triggers of a plan-upgrade mention (package design section 4).
UPGRADE_TRIGGERS = ("GOAL_CEILING_REACHED", "SKILL_KEPT_ASKED", "DATA_VOLUME_THRESHOLD", "STEP_DOWN_OPTION")
FINDING_KINDS = ("MOVED", "LUCK", "STOP")
NOT_ENOUGH_INFORMATION = ("market_change", "owner_effort", "open_actions")
PHASES = {PREPARE: ("O", "I", "E", "S"), PROPOSE: ("I", "E", "S", "A", "M")}
# Tool name -> required. Neither operation declares observe.read: the skill reads no outside source. credit.estimate is also
# declared for PROPOSE_QUARTER_GOALS, which the pack table omits, so that its model call is cost-cleared as every other one is.
TOOLS: dict[str, dict[str, bool]] = {
    PREPARE: {"context.read": True, "ledger.read": True, "credit.estimate": True, "llm.complete": True, "policy.check": False},
    PROPOSE: {"context.read": True, "ledger.read": True, "credit.estimate": True, "llm.complete": True, "policy.check": False},
}
KINDS = {PREPARE: "QUARTERLY_REVIEW", PROPOSE: "QUARTER_GOALS"}
_KEEP = ("toolResults",)
_TOOL_NAMES = {
    "context.read": "context",
    "ledger.read": "ledger",
    "credit.estimate": "credit",
    "llm.complete": "model",
    "policy.check": "policy",
}
_NO_MOVEMENT = re.compile(r"\bno (?:movement|change|progress)\b|\bflat\b|\bdid not move\b|\bdidn't move\b", re.IGNORECASE)


# ------------------------------------------------------------------------------------------------ input
def _pricing(raw: Any) -> dict[str, dict[str, Any]]:
    """Plan prices exactly as the Pricing Console returned them, by id. Nothing else can show a price."""
    if raw is None:
        return {}
    found = raw.get("entries") if isinstance(raw, Mapping) else None
    if not isinstance(found, list) or len(found) > 10:
        raise SkillInputDenied("DMA_REVIEW_PRICING_INVALID")
    table: dict[str, dict[str, Any]] = {}
    for entry in found:
        reference, plan, unit = (
            clean_text(entry.get("id"), 64) if isinstance(entry, Mapping) else None,
            clean_text(entry.get("plan"), 64) if isinstance(entry, Mapping) else None,
            clean_text(entry.get("unit"), 32) if isinstance(entry, Mapping) else None,
        )
        if reference is None or plan is None or unit is None or not is_number(entry.get("price")) or entry["price"] < 0:
            raise SkillInputDenied("DMA_REVIEW_PRICING_INVALID")
        table[reference] = {"plan": plan, "price": entry["price"], "unit": unit}
    return table


def _owner_said(raw: Any) -> list[dict[str, Any]]:
    """What the owner said in the week-13 conversation, kept as her words: evidence with provenance OWNER_SAID."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > 10:
        raise SkillInputDenied("DMA_REVIEW_OWNER_SAID_INVALID")
    said: list[dict[str, Any]] = []
    for entry in raw:
        reference = clean_text(entry.get("id"), 64) if isinstance(entry, Mapping) else None
        words = clean_text(entry.get("text"), 200) if isinstance(entry, Mapping) else None
        if reference is None or words is None or iso_date(entry.get("observedAt")) is None:
            raise SkillInputDenied("DMA_REVIEW_OWNER_SAID_INVALID")
        said.append({"id": reference, "text": words, "provenance": "OWNER_SAID", "observedAt": str(entry["observedAt"])[:40]})
    return said


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        refuse_observations(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_REVIEW_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        clean["baselineDate"] = required_date(payload, "baselineDate", "DMA_REVIEW_DATES_INVALID").isoformat()
        clean["asOf"] = required_date(payload, "asOf", "DMA_REVIEW_DATES_INVALID").isoformat()
        channel = payload.get("ownerChannel", "whatsapp")
        if channel not in CHANNELS:
            raise SkillInputDenied("DMA_SKILL_CHANNEL_INVALID")
        clean["ownerChannel"] = channel
        clean["pricingConsole"] = _pricing(payload.get("pricingConsole"))
        if operation == PROPOSE:
            clean["reviewAccepted"] = payload.get("reviewAccepted") is True
            clean["ownerSaid"] = _owner_said(payload.get("ownerSaid"))
        return clean

    return validate


def _days_since_baseline(payload: Mapping[str, Any]) -> int:
    return (date.fromisoformat(payload["asOf"]) - date.fromisoformat(payload["baselineDate"])).days


def _gate(payload: Mapping[str, Any]) -> str | None:
    """The readiness gate that needs no read: one quarter since the baseline. Returns the plain reason when it is not met."""
    if _days_since_baseline(payload) < MIN_BASELINE_DAYS:
        return "quarter_not_complete"
    if payload["operation"] == PROPOSE and not payload["reviewAccepted"]:
        return "review_not_accepted"
    return None


# ------------------------------------------------------------------------------------------------ the reads
def _plan(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    if _gate(payload) is not None:
        return [], {}
    text = f"operation={payload['operation']}; asOf={payload['asOf']}"
    requests = [
        request(
            "ledger.read",
            {"skill": SKILL_ID, "days": LEDGER_DAYS},
            "none",
            "every prediction and result of the quarter",
            True,
            "l",
        ),
        context_request(request, ["goals", "profile"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", text),
    ]
    return requests, {_TOOL_NAMES[entry["tool"]]: entry["id"] for entry in requests}


def _ledger_state(res: Results) -> str:
    """ok, thin (the score route answered not_enough_data) or unread."""
    ledger = res.get("ledger")
    if not usable(ledger):
        return "unread"
    assert ledger is not None
    return "ok" if ledger["data"].get("status") == "ok" else "thin"


def _active_goals(res: Results) -> list[dict[str, Any]]:
    return [goal for goal in entries(res.get("context"), "goals") if goal.get("state", "ACTIVE") == "ACTIVE"]


# ------------------------------------------------------------------------------------------------ one goal against the ledger
def _own(records: list[dict[str, Any]], goal_id: str) -> list[dict[str, Any]]:
    return [record for record in records if record.get("goalId") == goal_id and dated(record) is not None]


def _comparable(prediction: Mapping[str, Any], result: Mapping[str, Any]) -> bool:
    """A prediction answers a result only when what each says it is agrees: metric, unit and population are compared where both sides state one (WC229-R021);
    a side that states none leaves the check where it was."""
    for name in ("metric", "unit", "population"):
        a, b = prediction.get(name), result.get(name)
        if a and b and str(a).casefold() != str(b).casefold():
            return False
    return True


def _analyse(
    goal: dict[str, Any],
    predictions: list[dict[str, Any]],
    results: list[dict[str, Any]],
    reconciliations: list[dict[str, Any]],
    as_of: date,
) -> dict[str, Any]:
    """One goal: scorable only with an independent result and at least 60 days of results; a result with no earlier
    prediction is unpredicted and claims no learning; a result outside its range yields the facts of a lesson."""
    goal_id = str(goal["id"])
    mine = [r for r in _own(results, goal_id) if r.get("derivation") == "INDEPENDENT" and is_number(r.get("value"))]
    days: list[date] = []
    for record in mine:
        found = iso_date(dated(record))
        if found is not None:
            days.append(found)
    if not days or (as_of - min(days)).days < MIN_RESULT_DAYS:
        return {"goalId": goal_id, "state": "NOT_ENOUGH_DATA", "citations": [goal_id], "carryForward": True, "scorable": False}
    latest = max(mine, key=lambda r: str(dated(r)))
    result_date = str(dated(latest))
    earlier = [
        p
        for p in _own(predictions, goal_id)
        if is_number(p.get("low"))
        and is_number(p.get("high"))
        and str(dated(p)) <= result_date
        and _comparable(p, latest)
    ]
    base = {"goalId": goal_id, "scorable": True, "resultId": str(latest["id"]), "carryForward": False, "value": latest["value"]}
    if not earlier:
        return {**base, "state": "UNPREDICTED", "citations": [goal_id, str(latest["id"])], "learning": False}
    prediction = max(earlier, key=lambda p: str(dated(p)))
    reconciliation = next(
        (
            r
            for r in reconciliations
            if r.get("predictionId") == prediction["id"]
            and r.get("resultId") == latest["id"]
            and isinstance(r.get("inRange"), bool)
        ),
        None,
    )
    value = latest["value"]
    in_range = bool(reconciliation["inRange"]) if reconciliation else prediction["low"] <= value <= prediction["high"]
    citations = [goal_id, str(prediction["id"]), str(latest["id"]), *([str(reconciliation["id"])] if reconciliation else [])]
    line = {
        **base,
        "state": "IN_RANGE" if in_range else "OUT_OF_RANGE",
        "citations": citations,
        "predictionId": str(prediction["id"]),
    }
    if not in_range:
        line.update(
            {
                "direction": "above" if value > prediction["high"] else "below",
                "reconciliationId": str(reconciliation["id"]) if reconciliation else None,
                "prediction": prediction,
            }
        )
    return line


def _lesson(line: Mapping[str, Any]) -> dict[str, Any] | None:
    """A LESSON from a reconciliation the ledger returned: what was got wrong, and the confidence one step lower."""
    prediction, value = line["prediction"], line["value"]
    if line["reconciliationId"] is None:
        return None
    before = prediction.get("confidence") if prediction.get("confidence") in CONFIDENCE else "low"
    unit = prediction.get("unit") if isinstance(prediction.get("unit"), str) else "count"
    wrong = "too_low" if line["direction"] == "above" else "too_high"
    text = (
        f"Predicted {prediction['low']} to {prediction['high']} {unit}; the result was {value}, {line['direction']} the range. "
        f"The estimate was {wrong.replace('_', ' ')}."
    )
    payload = {
        "type": "QUARTER_LESSON",
        "text": text[:300],
        "experiment": {
            "hypothesis": f"The result would fall between {prediction['low']} and {prediction['high']} {unit}.",
            "outcome": f"The result was {value} {unit}, {line['direction']} the range.",
        },
        "reconciliationId": line["reconciliationId"],
        "gotWrong": wrong,
        "confidence": {"before": before, "after": lowered(before)},
        "predictionId": line["predictionId"],
        "resultId": line["resultId"],
    }
    return make_proposal("LESSON", (SKILL_ID, line["reconciliationId"]), "What the forecast got wrong", text[:300], payload)


# ------------------------------------------------------------------------------------------------ what the model may add
def _claim(value: Any, limit: int) -> str | None:
    text = clean_text(value, limit)
    if text is None or has_banned_claim(text) or has_money(text) or has_contact_data(text):
        return None
    return text


def _movement_unproven(text: str, cited: list[str], unscorable: set[str]) -> bool:
    """A goal with too little data is never said to have "no movement"."""
    return bool(unscorable & set(cited)) and _NO_MOVEMENT.search(text) is not None


def _effort(raw: Any) -> dict[str, Any] | None:
    """The owner effort a goal needs, as a range of hours a week: a single number is refused."""
    if not isinstance(raw, Mapping) or not is_number(raw.get("low")) or not is_number(raw.get("high")):
        return None
    if raw["low"] < 0 or raw["low"] >= raw["high"]:
        return None
    return {"low": raw["low"], "high": raw["high"], "unit": "hours_per_week"}


def _model_lines(
    parsed: Mapping[str, Any], index: Mapping[str, dict[str, str]], unscorable: set[str], withheld: list[dict[str, str]]
) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    raw_lines = parsed.get("lines")
    for raw in raw_lines[:MAXIMUM_LINES] if isinstance(raw_lines, list) else []:
        text = _claim(raw.get("text"), 240) if isinstance(raw, Mapping) else None
        evidence = cite(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
        if text is None or evidence is None:
            withheld.append({"code": "line_uncited"})
        elif _movement_unproven(text, [e["id"] for e in evidence], unscorable):
            withheld.append({"code": "movement_unproven"})
        else:
            lines.append({"goalId": None, "state": "NOTE", "text": text, "citations": [e["id"] for e in evidence]})
    return lines


def _model_findings(
    parsed: Mapping[str, Any],
    index: Mapping[str, dict[str, str]],
    result_ids: set[str],
    unscorable: set[str],
    withheld: list[dict[str, str]],
    used: str,
) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    raw_findings = parsed.get("findings")
    for raw in raw_findings[:4] if isinstance(raw_findings, list) else []:
        if not isinstance(raw, Mapping) or raw.get("kind") not in FINDING_KINDS:
            withheld.append({"code": "finding_invalid"})
            continue
        title, body = _claim(raw.get("title"), 160), _claim(raw.get("body"), 400)
        evidence = cite(index, raw.get("evidenceIds"))
        if title is None or body is None or evidence is None:
            withheld.append({"code": "evidence_missing"})
            continue
        ids = [entry["id"] for entry in evidence]
        if raw["kind"] != "STOP" and not result_ids & set(ids):
            withheld.append({"code": "evidence_missing"})
        elif _movement_unproven(f"{title} {body}", ids, unscorable):
            withheld.append({"code": "movement_unproven"})
        else:
            payload = {
                "type": "QUARTERLY_FINDING",
                "finding": raw["kind"],
                "evidence": evidence,
                "limitations": [],
                "modelUsed": used,
            }
            findings.append(make_proposal("FINDING", (SKILL_ID, str(raw["kind"]), title), title, body, payload, sourceRef=ids[0]))
    return findings


def _upgrade_candidate(
    parsed: Mapping[str, Any],
    index: Mapping[str, dict[str, str]],
    pricing: Mapping[str, Mapping[str, Any]],
    withheld: list[dict[str, str]],
) -> dict[str, Any] | None:
    """The closing advisory section, at most once: one of the four triggers, evidence that was returned, calm wording with no
    amount in it. A price appears only by reference to an entry the Pricing Console returned."""
    raw = parsed.get("upgrade")
    if raw is None:
        return None
    if not isinstance(raw, Mapping):
        withheld.append({"code": "upgrade_invalid"})
        return None
    text, evidence = _claim(raw.get("text"), 300), cite(index, raw.get("evidenceIds"))
    reference = raw.get("priceRef")
    if raw.get("trigger") not in UPGRADE_TRIGGERS or text is None or evidence is None:
        withheld.append({"code": "upgrade_invalid"})
        return None
    if reference is not None and (not isinstance(reference, str) or reference not in pricing):
        withheld.append({"code": "price_unsourced"})
        return None
    price = {"ref": reference, **pricing[reference]} if isinstance(reference, str) else None
    return {"trigger": raw["trigger"], "text": text, "evidence": [e["id"] for e in evidence], "price": price}


def _closing(pending: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "trigger": pending["trigger"],
        "text": pending["text"],
        "evidenceIds": list(pending["evidence"]),
        "price": pending["price"],
        "voiceCheck": "ALLOW",
        "action": None,
    }


# ------------------------------------------------------------------------------------------------ PREPARE_QUARTERLY_REVIEW
def _digest(
    part: str, payload: Mapping[str, Any], lines: list[dict[str, Any]], alternatives: list[dict[str, Any]], used: str
) -> dict[str, Any]:
    body = {
        "type": "QUARTERLY_REVIEW_DIGEST",
        "part": part,
        "asOf": payload["asOf"],
        "baselineDate": payload["baselineDate"],
        "lines": lines,
        "alternatives": alternatives,
        "notEnoughInfo": list(NOT_ENOUGH_INFORMATION),
        "closing": None,
        "modelUsed": used,
    }
    return make_proposal(
        "DIGEST", (SKILL_ID, part, payload["asOf"]), f"Quarter review to {payload['asOf']}", part.replace("_", " ").lower(), body
    )


def _nei_items() -> list[dict[str, Any]]:
    return [item("nei.market_change"), item("nei.owner_effort"), item("limit.open_actions_unreadable")]


def _plan_setting(
    payload: Mapping[str, Any], goals: list[dict[str, Any]], lines: list[dict[str, Any]], index: Mapping[str, dict[str, str]]
) -> dict[str, Any]:
    """Under half the goals scorable: reconfirm the goals, score nothing, say nothing about an upgrade."""
    reconfirm = [{"goalId": str(goal["id"]), "state": "RECONFIRM", "citations": [str(goal["id"])]} for goal in goals]
    digest = _digest("PLAN_SETTING_REVIEW", payload, reconfirm, [], "none")
    message = owner_message(
        observed=[item("review.plan_setting", {"goals": len(goals), "scorable": sum(1 for line in lines if line["scorable"])})],
        unknown=[item("nei.not_enough_data"), *_nei_items()],
        ask=item("ask.reconfirm_goals"),
        evidence_refs=[str(goal["id"]) for goal in goals],
    )
    return result_body(KINDS[PREPARE], "PARTIAL", [digest], ["plan_setting"], message)


def _prepare_draft(payload: dict[str, Any], res: Results) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """The review, without any closing advisory section, and the closing section the model proposed (held until it is checked)."""
    kind = KINDS[PREPARE]
    state = _ledger_state(res)
    if state != "ok":
        return not_ready(kind, "ledger_thin" if state == "thin" else "ledger_unread", "ask.review_when_ready"), None
    goals = _active_goals(res)
    if not goals:
        return not_ready(kind, "goals_missing", "ask.set_goals"), None
    ledger = res.get("ledger")
    predictions, results = entries(ledger, "predictions"), entries(ledger, "results")
    reconciliations, lessons = entries(ledger, "reconciliations"), entries(ledger, "lessons")
    as_of = date.fromisoformat(payload["asOf"])
    lines = [_analyse(goal, predictions, results, reconciliations, as_of) for goal in goals]
    index = ledger_index(
        {"goals": goals, "predictions": predictions, "results": results, "lessons": lessons, "reconciliations": reconciliations}
    )
    if sum(1 for line in lines if line["scorable"]) * 2 < len(goals):
        return _plan_setting(payload, goals, lines, index), None
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, []), None
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), []), None
    used = model_info(res.get("model"))["modelUsed"]
    withheld: list[dict[str, str]] = []
    unscorable = {line["goalId"] for line in lines if not line["scorable"]}
    result_ids = {str(r["id"]) for r in results if r.get("derivation") == "INDEPENDENT"}
    proposals: list[dict[str, Any]] = []
    lesson_proposals: list[dict[str, Any]] = []
    for line in lines:
        if line["state"] == "OUT_OF_RANGE":
            lesson = _lesson(line)
            if lesson is None:
                withheld.append({"code": "lesson_uncited"})
            else:
                lesson_proposals.append(lesson)
    alternatives: list[dict[str, Any]] = []
    raw_alternatives = parsed.get("alternatives")
    for raw in raw_alternatives[:3] if isinstance(raw_alternatives, list) else []:
        title = _claim(raw.get("title"), 160) if isinstance(raw, Mapping) else None
        effort = _effort(raw.get("ownerEffort")) if isinstance(raw, Mapping) else None
        expected = raw.get("expectedRange") if isinstance(raw, Mapping) else None
        prediction = prediction_proposal(
            expected if isinstance(expected, Mapping) else None, index, None, HORIZON_DAYS, SKILL_ID, PREPARE, title or ""
        )
        if title is None or effort is None or prediction is None:
            withheld.append({"code": "range_missing"})
            continue
        proposals.append(prediction)
        alternatives.append({"title": title, "ownerEffort": effort, "predictionKey": prediction["proposalKey"]})
    model_lines = _model_lines(parsed, index, unscorable, withheld)
    digest = _digest(
        "REVIEW",
        payload,
        [*({k: v for k, v in line.items() if k in _LINE_FIELDS} for line in lines), *model_lines],
        alternatives,
        used,
    )
    findings = _model_findings(parsed, index, result_ids, unscorable, withheld, used)
    pending = _upgrade_candidate(parsed, index, payload["pricingConsole"], withheld)
    proposals.extend([digest, *findings, *lesson_proposals])
    stated = agent_stated(results)
    scored = sum(1 for line in lines if line["state"] in {"IN_RANGE", "OUT_OF_RANGE"})
    unknown = [*_nei_items(), *([item("nei.not_enough_data")] if unscorable else [])]
    message = owner_message(
        observed=[item("review.ready", {"goals": len(goals), "scored": scored})],
        unknown=unknown,
        next_step=item("review.read"),
        evidence_refs=list(index)[:20],
    )
    limitations = ["market_unread", "effort_unobserved", *(["agent_stated_excluded"] if stated else [])]
    return result_body(kind, "COMPLETE", proposals, limitations, message, withheld), pending


_LINE_FIELDS = frozenset(
    {
        "goalId",
        "state",
        "citations",
        "carryForward",
        "learning",
        "direction",
        "resultId",
        "predictionId",
        "value",
        "reconciliationId",
    }
)


def _attach_upgrade(output: dict[str, Any], pending: dict[str, Any] | None, policy: Mapping[str, Any] | None) -> dict[str, Any]:
    """The closing advisory section, only when the voice check returned ALLOW; held, changed or unchecked wording is dropped."""
    if pending is None:
        return output
    verdict, _ = policy_verdict(policy)
    if verdict != "ALLOW":
        output["withheld"].append({"code": "upgrade_unchecked"})
        output["limitations"].append("upgrade_unchecked")
        return output
    for proposal in output["proposals"]:
        if proposal["kind"] == "DIGEST":
            proposal["payload"]["closing"] = _closing(pending)
    return output


# ------------------------------------------------------------------------------------------------ PROPOSE_QUARTER_GOALS
def _goal_title(goal: Mapping[str, Any]) -> str:
    return clean_text(goal.get("title"), 160) or clean_text(goal.get("metric"), 160) or str(goal["id"])


def _new_goal(
    raw: Any, index: Mapping[str, dict[str, str]], active: Mapping[str, dict[str, Any]], used: str, withheld: list[dict[str, str]]
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """One proposed goal with its prediction. No baseline, no goal; no range with a basis, no goal; a single number is refused."""
    if not isinstance(raw, Mapping):
        withheld.append({"code": "goal_invalid"})
        return None
    title, metric = _claim(raw.get("title"), 160), raw.get("metric")
    baseline = raw.get("baseline")
    reference = baseline.get("ref") if isinstance(baseline, Mapping) else None
    evidence = cite(index, raw.get("evidenceIds"))
    carry_of = raw.get("carryOf")
    if title is None or not isinstance(metric, str) or evidence is None or not is_number(raw.get("target")):
        withheld.append({"code": "goal_invalid"})
        return None
    if (
        not isinstance(baseline, Mapping)
        or not isinstance(reference, str)
        or reference not in index
        or baseline.get("value") is None
    ):
        withheld.append({"code": "baseline_missing"})
        return None
    if carry_of is not None and (not isinstance(carry_of, str) or carry_of not in active):
        withheld.append({"code": "goal_invalid"})
        return None
    effort = _effort(raw.get("ownerEffort"))
    expected = raw.get("expectedRange")
    prediction = prediction_proposal(
        {**expected, "metric": metric} if isinstance(expected, Mapping) else None,
        index,
        None,
        HORIZON_DAYS,
        SKILL_ID,
        PROPOSE,
        title,
    )
    if effort is None or prediction is None:
        withheld.append({"code": "range_missing"})
        return None
    unit = expected["unit"] if isinstance(expected, Mapping) and expected.get("unit") in PREDICTION_UNITS else "count"
    payload = {
        "type": "QUARTER_GOAL",
        "carry": "CARRIED" if carry_of else "NEW",
        "goalId": carry_of,
        "title": title,
        "metric": metric,
        "unit": unit,
        "baseline": {"value": baseline["value"], "ref": reference, "provenance": index[reference]["provenance"]},
        "target": raw["target"],
        "ownerEffort": effort,
        "predictionKey": prediction["proposalKey"],
        "evidence": evidence,
        "reason": None,
        "authorityState": "PROPOSED",
        "needsOwnerApproval": True,
        "modelUsed": used,
    }
    goal = make_proposal(
        "GOAL", (SKILL_ID, str(carry_of or ""), title, metric), title, title, payload, sourceRef=evidence[0]["id"]
    )
    return prediction, goal


def _left_goal(goal: Mapping[str, Any], carry: str, reason: str, index: Mapping[str, dict[str, str]]) -> dict[str, Any]:
    """A goal the plan does not carry: proposed to drop with its reason, or carried forward unchanged for lack of data."""
    goal_id = str(goal["id"])
    entry = index.get(goal_id, {"id": goal_id, "provenance": "OWNER_SAID", "observedAt": ""})
    payload = {
        "type": "QUARTER_GOAL",
        "carry": carry,
        "goalId": goal_id,
        "title": _goal_title(goal),
        "metric": goal.get("metric") if isinstance(goal.get("metric"), str) else None,
        "unit": None,
        "baseline": None,
        "target": None,
        "ownerEffort": None,
        "predictionKey": None,
        "evidence": [entry],
        "reason": reason,
        "authorityState": "PROPOSED",
        "needsOwnerApproval": True,
        "modelUsed": "none",
    }
    return make_proposal(
        "GOAL", (SKILL_ID, carry, goal_id), _goal_title(goal), reason.replace("_", " "), payload, sourceRef=goal_id
    )


def _finish_propose(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = KINDS[PROPOSE]
    reason = _gate(payload)
    if reason == "quarter_not_complete":
        return not_ready(kind, reason, "ask.review_when_ready")
    if reason is not None:
        return not_ready(kind, reason, "ask.accept_review")
    state = _ledger_state(res)
    if state != "ok":
        return not_ready(kind, "ledger_thin" if state == "thin" else "ledger_unread", "ask.review_when_ready")
    goals = _active_goals(res)
    ledger = res.get("ledger")
    predictions, results = entries(ledger, "predictions"), entries(ledger, "results")
    reconciliations, lessons = entries(ledger, "reconciliations"), entries(ledger, "lessons")
    as_of = date.fromisoformat(payload["asOf"])
    lines = {str(goal["id"]): _analyse(goal, predictions, results, reconciliations, as_of) for goal in goals}
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    index = ledger_index(
        {"goals": goals, "predictions": predictions, "results": results, "lessons": lessons, "reconciliations": reconciliations}
    )
    index.update(ledger_index({"said": payload["ownerSaid"]}))
    used = model_info(res.get("model"))["modelUsed"]
    active = {str(goal["id"]): goal for goal in goals}
    withheld: list[dict[str, str]] = []
    proposals: list[dict[str, Any]] = []
    carried: set[str] = set()
    raw_goals = parsed.get("goals")
    new_goals = 0
    for raw in raw_goals if isinstance(raw_goals, list) else []:
        if new_goals == MAXIMUM_GOALS:
            break
        built = _new_goal(raw, index, active, used, withheld)
        if built is None:
            continue
        new_goals += 1
        proposals.extend(built)
        if built[1]["payload"]["goalId"]:
            carried.add(built[1]["payload"]["goalId"])
    drops = parsed.get("drop") if parsed is not None else None
    reasons = {
        str(entry.get("goalId")): _claim(entry.get("reason"), 160)
        for entry in (drops if isinstance(drops, list) else [])
        if isinstance(entry, Mapping)
    }
    left: list[dict[str, Any]] = []
    for goal_id, goal in active.items():
        if goal_id in carried:
            continue
        if not lines[goal_id]["scorable"]:
            left.append(_left_goal(goal, "CARRY_FORWARD", "not_enough_data", index))
        else:
            left.append(_left_goal(goal, "DROP_PROPOSED", reasons.get(goal_id) or "not_carried_forward", index))
    proposals.extend(left)
    plan_lines = [
        {
            "goalId": p["payload"]["goalId"],
            "state": p["payload"]["carry"],
            "citations": [e["id"] for e in p["payload"]["evidence"]],
        }
        for p in proposals
        if p["kind"] == "GOAL"
    ]
    digest = _digest("PLAN", payload, plan_lines, [], used)
    proposals.append(digest)
    dropped = sum(1 for p in left if p["payload"]["carry"] == "DROP_PROPOSED")
    message = owner_message(
        observed=[item("goals.proposed", {"count": new_goals, "dropped": dropped})] if new_goals else [],
        unknown=[*_nei_items(), *([] if new_goals else [item("nei.no_goal_with_range")])],
        next_step=item("goals.review") if proposals else None,
        evidence_refs=list(index)[:20],
    )
    status = "COMPLETE" if new_goals == MAXIMUM_GOALS else "PARTIAL"
    return result_body(kind, status, proposals, ["market_unread", "effort_unobserved"], message, withheld)


# ------------------------------------------------------------------------------------------------ the operations
def _finish_direct(operation: str) -> Callable[[dict[str, Any], Results], dict[str, Any]]:
    def finish(payload: dict[str, Any], res: Results) -> dict[str, Any]:
        reason = _gate(payload)
        if reason == "quarter_not_complete":
            return not_ready(KINDS[operation], reason, "ask.review_when_ready")
        if operation == PROPOSE:
            return _finish_propose(payload, res)
        output, pending = _prepare_draft(payload, res)
        return _attach_upgrade(output, pending, res.get("policy"))

    return finish


def _stepped(
    operation: str,
) -> tuple[Callable[[dict[str, Any]], dict[str, Any]], tuple[Callable[..., Any], Callable[..., Any]]]:
    """(1.0.0 form, (start, resume)). PREPARE has a second step: the voice check of the closing advisory section, which exists
    only after the model has written it."""
    validate, finish = _validate(operation), _finish_direct(operation)

    def start(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> dict[str, Any] | None:
        clean = validate(payload)
        requests, ids = _plan(clean, request)
        if not requests:
            return None
        return {"state": {"op": operation, "step": 1, "payload": clean, "ids": ids}, "tool_requests": requests}

    def resume(state: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        payload = state["payload"]
        results: Results = {name: by_id[request_id] for name, request_id in state["ids"].items() if request_id in by_id}
        if state["step"] == 2:
            return _attach_upgrade(state["draft"], state["pending"], results.get("policy"))
        if operation == PROPOSE:
            return finish(payload, results)
        draft, pending = _prepare_draft(payload, results)
        if pending is None:
            return draft
        checked = Requester(TOOLS[operation], 2)(
            "policy.check",
            {
                "kind": "OWNER_TEXT",
                "channel": payload["ownerChannel"],
                "content": {"language": payload["language"], "text": pending["text"][:10000]},
                "context": {"checks": ["claims.domain", "voice.conduct"], "domain": payload["domain"]},
            },
            "none",
            "voice check on the closing advisory section",
            False,
            "p",
        )
        next_state = {
            "op": operation,
            "step": 2,
            "payload": payload,
            "ids": {"policy": checked["id"]},
            "draft": draft,
            "pending": pending,
        }
        return {"state": next_state, "tool_requests": [checked]}

    def direct(payload: dict[str, Any]) -> dict[str, Any]:
        clean = validate(payload)
        supplied = clean.get("toolResults", {})
        results = (
            {name: value for name, value in supplied.items() if isinstance(value, dict)} if isinstance(supplied, dict) else {}
        )
        return finish(clean, results)

    return direct, (start, resume)


_PREPARE, _PREPARE_STEPS = _stepped(PREPARE)
_PROPOSE, _PROPOSE_STEPS = _stepped(PROPOSE)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, PREPARE): _PREPARE,
    (SKILL_ID, PROPOSE): _PROPOSE,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, PREPARE): _PREPARE_STEPS,
    (SKILL_ID, PROPOSE): _PROPOSE_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, PREPARE): {
        "DIGEST": "QUARTERLY_REVIEW_DIGEST",
        "FINDING": "QUARTERLY_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "QUARTER_LESSON",
    },
    (SKILL_ID, PROPOSE): {"GOAL": "QUARTER_GOAL", "PREDICTION": "PREDICTION_RANGE", "DIGEST": "QUARTERLY_REVIEW_DIGEST"},
}
