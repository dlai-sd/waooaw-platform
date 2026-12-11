"""Shared building blocks of the wave 3 skills (TH, OFR, 18): pinned layers, evidence, ledger, predictions and the step wrapper."""

# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §3, §4 (SH3-3 to SH3-9)
# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.4 and §6.2 (step functions)
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import calendar
import json
import re
from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from .operation import UNAPPROVED_CLAIMS, _key, _plain, _UNSAFE_TEXT
from .owner_message import item, owner_message
from .skills import SkillInputDenied

SKILL_VERSION = "1.0.0"
LAYER = re.compile(r"^[a-z0-9_]+@[0-9]+$")
CONTEXT_REF = re.compile(r"^(obs|fact|ledger)_[a-z0-9]{1,40}$")
MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")
USABLE = frozenset({"OK", "PARTIAL"})
PROVENANCE = frozenset({"OWNER_SAID", "SAID", "OBSERVED", "INFERRED", "OWNER", "DOMAIN_LAYER"})
CONFIDENCE = ("low", "medium", "high")
CHANNELS = frozenset({"instagram", "facebook", "whatsapp", "google", "email"})
MAX_ENTRIES = 200
_BANNED = re.compile("|".join(f"(?<!\\w){re.escape(term)}(?!\\w)" for term in UNAPPROVED_CLAIMS), re.IGNORECASE)
_UNIT = re.compile(r"^[A-Za-z][A-Za-z %/_-]{0,29}$")
_CURRENCY_UNIT = re.compile(r"₹|\brs\b|\binr\b|rupee", re.IGNORECASE)

Results = dict[str, dict[str, Any]]
Plan = Callable[[dict[str, Any], Callable[..., dict[str, Any]]], tuple[list[dict[str, Any]], dict[str, str]]]
Finish = Callable[[dict[str, Any], Results], dict[str, Any]]


def is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def clean_text(value: Any, maximum: int) -> str | None:
    """Plain text without markup characters, or None when it is empty, too long or unsafe."""
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or _UNSAFE_TEXT.search(value):
        return None
    return value.strip()


def has_banned_claim(*texts: str) -> bool:
    return any(_BANNED.search(text) for text in texts)


def safe_date(value: Any, default: date) -> date | None:
    """An ISO date, the default when absent, None when present but malformed."""
    if value is None:
        return default
    try:
        return date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None


def month_bounds(month: str) -> tuple[date, date]:
    year, number = int(month[:4]), int(month[5:])
    return date(year, number, 1), date(year, number, calendar.monthrange(year, number)[1])


# ------------------------------------------------------------------------------------------------ input and layers
def payload_language(payload: Mapping[str, Any]) -> str:
    language = payload.get("language", "en")
    if not isinstance(language, str) or not 2 <= len(language) <= 35:
        raise SkillInputDenied("DMA_SKILL_LANGUAGE_INVALID")
    return language


def refuse_observations(payload: Mapping[str, Any]) -> None:
    """These skills declare no `observe.read`: a payload that asks for a source is refused, never answered from a guess."""
    if payload.get("observations"):
        raise SkillInputDenied("DMA_SKILL_SOURCE_FORBIDDEN")


def pinned_layers(payload: Mapping[str, Any], default_l3: str | None, default_l4: str) -> dict[str, str]:
    """L3 and L4 by pinned name@version. L1 and L2 are never sent: Business Platform chooses them (ADR-064)."""
    supplied = payload.get("promptLayers", {})
    if not isinstance(supplied, Mapping):
        raise SkillInputDenied("prompt_version_unknown")
    if "L1" in supplied or "L2" in supplied:
        raise SkillInputDenied("prompt_layer_not_skill_owned")
    l3 = supplied.get("L3", default_l3)
    layers = {"L3": l3, "L4": supplied.get("L4", default_l4)}
    for value in layers.values():
        if not isinstance(value, str) or not LAYER.fullmatch(value):
            raise SkillInputDenied("prompt_version_unknown")
    return {name: str(value) for name, value in layers.items()}


def domain_layer(payload: Mapping[str, Any]) -> str | None:
    domain = payload.get("domain")
    if not isinstance(domain, str) or not domain.strip():
        return None
    slug = re.sub(r"[^a-z0-9]+", "_", domain.strip().lower()).strip("_")
    return f"domain_{slug}@1" if slug else None


def context_refs(payload: Mapping[str, Any]) -> list[str]:
    refs = payload.get("contextRefs", [])
    if (
        not isinstance(refs, list)
        or len(refs) > 20
        or not all(isinstance(ref, str) and CONTEXT_REF.fullmatch(ref) for ref in refs)
    ):
        raise SkillInputDenied("DMA_SKILL_CONTEXT_REFS_INVALID")
    return list(refs)


# ------------------------------------------------------------------------------------------------ tool requests
def context_request(request: Callable[..., dict[str, Any]], kinds: list[str]) -> dict[str, Any]:
    return request("context.read", {"kinds": kinds}, "none", "what this relationship holds", True, "c")


def ledger_request(request: Callable[..., dict[str, Any]], skill_id: str, required: bool) -> dict[str, Any]:
    return request("ledger.read", {"skill": skill_id, "days": 90}, "none", "what worked and failed before", required, "l")


def credit_request(request: Callable[..., dict[str, Any]], tier: str) -> dict[str, Any]:
    items = [{"componentId": f"model.{tier}", "units": 1}]
    return request("credit.estimate", {"items": items}, "none", "estimate before the model call", True, "e")


def model_request(request: Callable[..., dict[str, Any]], payload: Mapping[str, Any], tier: str, text: str) -> dict[str, Any]:
    args: dict[str, Any] = {
        "promptLayers": dict(payload["promptLayers"]),
        "tier": tier,
        "input": {"text": text, "language": payload["language"]},
    }
    if payload.get("contextRefs"):
        args["contextRefs"] = list(payload["contextRefs"])
    return request("llm.complete", args, f"model_{tier}", "governed model call", True, "m")


def policy_request(request: Callable[..., dict[str, Any]], payload: Mapping[str, Any], kind: str, text: str) -> dict[str, Any]:
    channel = payload.get("channel", "facebook")
    if channel not in CHANNELS:
        raise SkillInputDenied("DMA_SKILL_CHANNEL_INVALID")
    args = {
        "kind": kind,
        "channel": channel,
        "content": {"language": payload["language"], "text": text[:10000]},
        "context": {"checks": "offer.terms,claims.domain" if kind == "OFFER_TERMS" else "claims.domain"},
    }
    return request("policy.check", args, "none", "policy check on the text held", False, "p")


def stepped(
    operation: str, validate: Callable[[dict[str, Any]], dict[str, Any]], plan: Plan, finish: Finish
) -> tuple[Callable[[dict[str, Any]], dict[str, Any]], tuple[Callable[..., Any], Callable[..., Any]]]:
    """One operation as its 1.0.0 form (`direct`) and its (start, resume) pair; no generator, state is the payload."""

    def start(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> dict[str, Any] | None:
        clean = validate(payload)
        requests, ids = plan(clean, request)
        if not requests:
            return None
        return {"state": {"op": operation, "payload": clean, "ids": ids}, "tool_requests": requests}

    def resume(state: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        results = {name: by_id[request_id] for name, request_id in state["ids"].items() if request_id in by_id}
        return finish(state["payload"], results)

    def direct(payload: dict[str, Any]) -> dict[str, Any]:
        clean = validate(payload)
        supplied = clean.get("toolResults", {})
        results = (
            {name: value for name, value in supplied.items() if isinstance(value, dict)} if isinstance(supplied, dict) else {}
        )
        return finish(clean, results)

    return direct, (start, resume)


# ------------------------------------------------------------------------------------------------ reading results
def usable(result: Mapping[str, Any] | None) -> bool:
    return isinstance(result, Mapping) and result.get("status") in USABLE and isinstance(result.get("data"), Mapping)


def entries(result: Mapping[str, Any] | None, kind: str) -> list[dict[str, Any]]:
    if not usable(result):
        return []
    assert result is not None
    found = result["data"].get(kind, [])
    if not isinstance(found, list):
        return []
    return [
        entry for entry in found[:MAX_ENTRIES] if isinstance(entry, dict) and isinstance(entry.get("id"), str) and entry["id"]
    ]


def evidence_of(entry: Mapping[str, Any]) -> dict[str, str] | None:
    """An entry is evidence only with an id, a known provenance and a date."""
    provenance, observed = entry.get("provenance"), entry.get("observedAt")
    if provenance not in PROVENANCE or not isinstance(observed, str) or not observed.strip():
        return None
    return {"id": str(entry["id"]), "provenance": str(provenance), "observedAt": _plain(observed, 40)}


def evidence_index(*groups: list[dict[str, Any]]) -> dict[str, dict[str, str]]:
    index: dict[str, dict[str, str]] = {}
    for group in groups:
        for entry in group:
            evidence = evidence_of(entry)
            if evidence is not None:
                index.setdefault(evidence["id"], evidence)
    return index


def calendar_entries(payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Season and festival entries of the pinned L3 layer, as evidence with provenance DOMAIN_LAYER."""
    layer = payload.get("calendar")
    if not isinstance(layer, Mapping) or not isinstance(layer.get("layerRef"), str) or not LAYER.fullmatch(layer["layerRef"]):
        return []
    as_of, found = layer.get("asOf"), layer.get("entries")
    if not isinstance(as_of, str) or not as_of or not isinstance(found, list):
        return []
    return [
        {**entry, "provenance": "DOMAIN_LAYER", "observedAt": as_of}
        for entry in found[:MAX_ENTRIES]
        if isinstance(entry, dict) and isinstance(entry.get("id"), str) and entry["id"]
    ]


def cite(index: Mapping[str, dict[str, str]], raw_ids: Any) -> list[dict[str, str]] | None:
    """The evidence entries a reason cites; None when it cites nothing or anything the platform did not return."""
    if not isinstance(raw_ids, list) or not raw_ids or len(raw_ids) > 10:
        return None
    if not all(isinstance(value, str) and value in index for value in raw_ids):
        return None
    return [index[value] for value in dict.fromkeys(raw_ids)]


def model_json(result: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not usable(result):
        return None
    assert result is not None
    text = result["data"].get("text")
    if not isinstance(text, str):
        return None
    try:
        parsed = json.loads(text)
    except ValueError:
        return None
    return parsed if isinstance(parsed, dict) else None


def model_info(result: Mapping[str, Any] | None) -> dict[str, str]:
    data = result["data"] if usable(result) and result is not None else {}
    info = {"modelUsed": _plain(data.get("modelUsed", "unknown"), 40)}
    if data.get("fallbackFrom"):
        info["fallbackFrom"] = _plain(data["fallbackFrom"], 40)
    return info


def credit_decision(result: Mapping[str, Any] | None) -> str:
    if not usable(result):
        return "MISSING"
    assert result is not None
    decision = result["data"].get("decision")
    return str(decision) if decision in {"PROCEED", "NEEDS_OWNER_YES", "DENY"} else "MISSING"


def policy_state(result: Mapping[str, Any] | None) -> str:
    """PASS, FAIL or HOLD_FOR_OWNER from the checker, otherwise NOT_ENABLED: a missing or refused check is never a pass."""
    if usable(result):
        assert result is not None
        verdict = result["data"].get("verdict")
        if verdict in {"PASS", "FAIL", "HOLD_FOR_OWNER"}:
            return str(verdict)
    return "NOT_ENABLED"


def ledger_ready(result: Mapping[str, Any] | None) -> bool:
    if not usable(result):
        return False
    assert result is not None
    data = result["data"]
    return data.get("status") == "ok" and isinstance(data.get("results"), list) and bool(data["results"])


def ledger_group(result: Mapping[str, Any] | None, kind: str) -> list[dict[str, Any]]:
    return entries(result, kind) if ledger_ready(result) else []


# ------------------------------------------------------------------------------------------------ proposals
def range_of(raw: Any, index: Mapping[str, dict[str, str]]) -> dict[str, Any] | None:
    """An expected range only as low < high with a unit and a basis that cites evidence; otherwise None (NEI)."""
    if not isinstance(raw, Mapping) or not is_number(raw.get("low")) or not is_number(raw.get("high")):
        return None
    unit = raw.get("unit")
    basis = cite(index, raw.get("basisIds"))
    if raw["low"] >= raw["high"] or not isinstance(unit, str) or not _UNIT.fullmatch(unit) or _CURRENCY_UNIT.search(unit):
        return None
    if basis is None:
        return None
    return {"low": raw["low"], "high": raw["high"], "unit": unit, "basis": [entry["id"] for entry in basis]}


def prediction_proposal(
    raw: Any, index: Mapping[str, dict[str, str]], metrics: tuple[str, ...], horizon_days: int, *key_parts: str
) -> dict[str, Any] | None:
    """A PREDICTION proposal (range, confidence, horizon, basis) or None: a single number or an empty basis is refused."""
    if not isinstance(raw, Mapping) or raw.get("metric") not in metrics or raw.get("confidence") not in CONFIDENCE:
        return None
    horizon = raw.get("horizonDays", horizon_days)
    bounds = range_of(raw, index)
    if bounds is None or isinstance(horizon, bool) or not isinstance(horizon, int) or not 1 <= horizon <= 365:
        return None
    metric = str(raw["metric"])
    return {
        "proposalKey": _key("prediction", metric, *key_parts),
        "kind": "PREDICTION",
        "title": metric.replace("_", " "),
        "body": f"Expected {bounds['low']} to {bounds['high']} {bounds['unit']} in {horizon} days.",
        "payload": {
            "type": "PREDICTION_RANGE",
            "metric": metric,
            "low": bounds["low"],
            "high": bounds["high"],
            "unit": bounds["unit"],
            "confidence": raw["confidence"],
            "horizonDays": horizon,
            "basis": bounds["basis"],
        },
    }


def finding_proposal(payload_type: str, title: str, body: str, state: str, *key_parts: str, **fields: Any) -> dict[str, Any]:
    return {
        "proposalKey": _key("finding", payload_type, state, *key_parts),
        "kind": "FINDING",
        "title": title[:160],
        "body": body,
        "payload": {"type": payload_type, "state": state, **fields},
    }


def result_body(
    kind: str,
    status: str,
    proposals: list[dict[str, Any]],
    limitations: list[str],
    message: dict[str, Any],
    withheld: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    return {
        "kind": kind,
        "status": status,
        "limitations": list(dict.fromkeys(limitations)),
        "proposals": proposals,
        "withheld": withheld or [],
        "ownerMessage": message,
        "sideEffects": [],
    }


def not_ready(kind: str, reason: str, question: str, limitations: list[str] | None = None) -> dict[str, Any]:
    """The readiness gate is not met: the plain reason, one question and no proposal (SH3-6)."""
    message = owner_message(unknown=[item("not_ready.reason", {"reason": reason})], ask=item(question))
    return result_body(kind, "NOT_READY", [], limitations or [reason], message)


def cost_not_cleared(kind: str, decision: str, limitations: list[str]) -> dict[str, Any]:
    ask = item("ask.approve_cost") if decision == "NEEDS_OWNER_YES" else None
    message = owner_message(unknown=[item("limit.cost_not_cleared", {"decision": decision.lower()})], ask=ask)
    return result_body(kind, "PARTIAL", [], [*limitations, "cost_not_cleared"], message)


def model_unavailable(kind: str, result: Mapping[str, Any] | None, limitations: list[str]) -> dict[str, Any]:
    code = _plain(result.get("errorCode") or "no_result", 64) if isinstance(result, Mapping) else "no_result"
    message = owner_message(unknown=[item("limit.model_unavailable", {"code": code})])
    return result_body(kind, "PARTIAL", [], [*limitations, "model_unavailable"], message)


def finish_review(payload: dict[str, Any], res: Results, *, kind: str, finding_type: str, skill_id: str) -> dict[str, Any]:
    """Results read-back: ledger first; thin data says "not enough data", records no LESSON and claims no improvement."""
    if not ledger_ready(res.get("ledger")):
        finding = finding_proposal(
            finding_type, "Not enough data", "The ledger holds too little to read results.", "NOT_ENOUGH_DATA", skill_id
        )
        message = owner_message(unknown=[item("nei.not_enough_data")])
        return result_body(kind, "PARTIAL", [finding], ["ledger_thin"], message)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), [])
    records = entries(res.get("ledger"), "results") + entries(res.get("ledger"), "lessons")
    index = evidence_index(records)
    reconciliations = {entry["id"] for entry in entries(res.get("ledger"), "reconciliations")}
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    raw_finding = parsed.get("finding")
    if isinstance(raw_finding, Mapping):
        title, body = clean_text(raw_finding.get("title"), 160), clean_text(raw_finding.get("body"), 400)
        evidence = cite(index, raw_finding.get("evidenceIds"))
        if title and body and evidence and not has_banned_claim(title, body):
            proposals.append(
                finding_proposal(
                    finding_type,
                    title,
                    body,
                    "RESULTS",
                    skill_id,
                    title,
                    evidence=evidence,
                    modelUsed=model_info(res.get("model")),
                )
            )
        else:
            withheld.append({"code": "evidence_missing"})
    for raw in parsed.get("lessons", []) if isinstance(parsed.get("lessons"), list) else []:
        text = clean_text(raw.get("text"), 300) if isinstance(raw, Mapping) else None
        hypothesis = clean_text(raw.get("hypothesis"), 200) if isinstance(raw, Mapping) else None
        outcome = clean_text(raw.get("outcome"), 200) if isinstance(raw, Mapping) else None
        if not (text and hypothesis and outcome) or raw.get("reconciliationId") not in reconciliations or has_banned_claim(text):
            withheld.append({"code": "lesson_uncited"})
            continue
        proposals.append(
            {
                "proposalKey": _key("lesson", skill_id, str(raw["reconciliationId"]), text),
                "kind": "LESSON",
                "title": text[:160],
                "body": text,
                "payload": {
                    "type": "LEDGER_LESSON",
                    "text": text,
                    "experiment": {"hypothesis": hypothesis, "outcome": outcome},
                    "reconciliationId": str(raw["reconciliationId"]),
                },
            }
        )
    message = owner_message(
        observed=[item("results.read", {"count": len(proposals)})] if proposals else [],
        unknown=[] if proposals else [item("nei.nothing_to_keep")],
        next_step=item("results.review") if proposals else None,
        evidence_refs=list(index)[:20],
    )
    return result_body(kind, "COMPLETE" if proposals else "PARTIAL", proposals, [], message, withheld)
