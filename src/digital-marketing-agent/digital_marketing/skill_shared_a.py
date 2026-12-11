"""Building blocks shared by wave 1 skills 0, 1 and 1b: observation plan, evidence, predictions, goals, wording and policy steps."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §4 (SH-1 to SH-9, SH-11) and §3 (conventions)
# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.4 and §6.2 (step functions, no generator)
# Constitutional basis: C-041, C-049, C-062, C-063, C-091

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from runtime_contract.tool_loop import TOOL_GROUPS, NeedsTools

from .operation import MAXIMUM_OBSERVATIONS, OBSERVATION_BASIS
from .owner_message import MAX_UNKNOWN, item, owner_message, validate_owner_message
from .skills import SkillInputDenied

Request = Callable[..., dict[str, Any]]
Gather = Callable[[dict[str, Any], Mapping[str, dict[str, Any]]], dict[str, Any]]
Assemble = Callable[[dict[str, Any], dict[str, Any], dict[str, Any]], dict[str, Any]]

# SH-1: the four sources a skill may name; every other source is a limitation and is never requested.
SELECTABLE_SOURCES: tuple[str, ...] = tuple(OBSERVATION_BASIS)
NOT_OBSERVABLE_SOURCES: dict[str, str] = {
    "instagram.public_profile": "unverified",
    "facebook.page_public": "unverified",
    "search.local_results": "no_provider",
    "competitor.public": "unverified",
    "meta.page_insights": "meta_step_pending",
    "google.business_profile": "google_access_pending",
    "meta.ad_library": "not_buildable",
}
OWNER_SAID = "OWNER_SAID"
OBSERVED = "OBSERVED"
INFERRED = "INFERRED"
PROVENANCES = frozenset({OWNER_SAID, OBSERVED, INFERRED})
CONFIDENCE_LEVELS = ("low", "medium", "high")
CONFIDENCE_VALUE = {"low": 0.3, "medium": 0.6, "high": 0.85}
PREDICTION_UNITS = frozenset({"enquiries", "bookings", "points", "percent", "posts", "reviews", "calls", "score"})
OWNER_CHANNELS = frozenset({"instagram", "facebook", "whatsapp", "google", "email"})
MAX_POLICY_TEXTS = 6
MAX_PROPOSALS = 30
LAYER = re.compile(r"[a-z0-9_]+@[0-9]+")
CONTEXT_REF = re.compile(r"(obs|fact|ledger)_[a-z0-9]{1,40}")
_QUESTION = re.compile(r"[a-z_]{3,64}")
_DOMAIN = re.compile(r"[a-z0-9_]{2,40}")
_LANGUAGE = re.compile(r"[A-Za-z0-9-]{2,35}")
_UNSAFE_TEXT = re.compile(r"[<>{}`\\]")
# The pattern the platform refuses in tool arguments (pack A section 7); the same shape is refused here before a request is built.
CREDENTIAL_LOOKING = re.compile(
    r"(?i)(bearer\s+[a-z0-9._~+/=-]{16,}|sk-[a-z0-9]{16,}|AIza[0-9A-Za-z_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY|"
    r"(?:api[_-]?key|secret|token|password|vault[_-]?path)\s*[:=]\s*\S{6,}|providers/platform/\S+)"
)
VERDICTS = frozenset({"ALLOW", "ALLOW_WITH_CHANGES", "HOLD_FOR_OWNER", "BLOCK"})


def plain(value: Any, maximum: int = 500) -> str:
    return _UNSAFE_TEXT.sub("", str(value)).strip()[:maximum]


def scalar(value: Any, maximum: int = 120) -> Any:
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return plain(value, maximum)


def stable_key(*parts: Any) -> str:
    return hashlib.sha256("|".join(str(part) for part in parts).encode("utf-8")).hexdigest()[:24]


def reject_credentials(value: Any) -> None:
    """A credential-looking string anywhere in a payload or a tool argument is refused before anything is built from it."""
    if isinstance(value, str):
        if CREDENTIAL_LOOKING.search(value):
            raise SkillInputDenied("DMA_CREDENTIAL_REFUSED")
    elif isinstance(value, Mapping):
        for key, child in value.items():
            reject_credentials(str(key))
            reject_credentials(child)
            if isinstance(child, str):
                reject_credentials(f"{key}={child}")
    elif isinstance(value, (list, tuple)):
        for child in value:
            reject_credentials(child)


def common_options(payload: Mapping[str, Any]) -> dict[str, str]:
    """Language, owner channel, domain and the as-of date: closed values, so nothing odd reaches a policy check or a layer name."""
    language = payload.get("language", "en-IN")
    channel = payload.get("ownerChannel", "whatsapp")
    domain = payload.get("domain", "default")
    if not isinstance(language, str) or _LANGUAGE.fullmatch(language) is None or channel not in OWNER_CHANNELS:
        raise SkillInputDenied("DMA_OPTIONS_INVALID")
    return {
        "language": language,
        "channel": str(channel),
        "domain": domain if isinstance(domain, str) and _DOMAIN.fullmatch(domain) else "default",
        "asOf": plain(payload.get("asOf", ""), 40),
    }


def pinned_layers(payload: Mapping[str, Any], l4: str, domain: str) -> dict[str, str]:
    """`L3` and `L4` by pinned name@version. An unpinned name is refused before any call; L1 and L2 are the platform's, never the skill's."""
    layers = {"L3": f"domain_{domain}@1", "L4": l4}
    supplied = payload.get("promptLayers")
    if supplied is None:
        return layers
    if not isinstance(supplied, Mapping) or {"L1", "L2"} & set(supplied):
        raise SkillInputDenied("DMA_PROMPT_LAYER_NOT_ALLOWED")
    for name, value in supplied.items():
        if name not in {"L3", "L4"} or not isinstance(value, str) or LAYER.fullmatch(value) is None:
            raise SkillInputDenied("prompt_version_unknown")
        layers[str(name)] = value
    return layers


def request_builder(step: int) -> Request:
    """The request builder of a later step. The first step uses the router's builder, which also refuses an undeclared tool."""

    def build(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        reject_credentials(args)
        return {
            "id": f"tr_s{step}{suffix}",
            "group": TOOL_GROUPS[tool],
            "tool": tool,
            "args": args,
            "costClass": cost_class,
            "purpose": purpose[:200],
            "required": required,
        }

    return build


def base_requests(request: Request, context_kinds: Sequence[str], ledger_skill: str) -> list[dict[str, Any]]:
    """SH-8: the ledger is read first, then what the owner said; the cost of one model call is asked before any wording."""
    return [
        request("ledger.read", {"skill": ledger_skill, "days": 90}, "none", "what worked before for this owner", False, "l"),
        request("context.read", {"kinds": list(context_kinds)}, "none", "what the owner has said and connected", False, "c"),
        request(
            "credit.estimate",
            {"items": [{"componentId": "model.mid", "units": 1}]},
            "none",
            "cost of one wording call",
            False,
            "e",
        ),
    ]


def is_competitor_target(entry: Mapping[str, Any]) -> bool:
    target = entry.get("target")
    flags = [entry.get("competitor"), entry.get("role")]
    if isinstance(target, Mapping):
        flags.extend([target.get("competitor"), target.get("role")])
    return any(flag is True or flag == "competitor" for flag in flags)


def plan_observations(
    observations: Any, request: Request, purpose: str
) -> tuple[list[dict[str, Any]], list[dict[str, str]], list[dict[str, str]]]:
    """Requests for the selectable sources only. Anything else, and every competitor target, becomes a limitation, never a request."""
    if not isinstance(observations, list) or len(observations) > 2 * MAXIMUM_OBSERVATIONS:
        raise SkillInputDenied("DMA_OBSERVATIONS_INVALID")
    requests: list[dict[str, Any]] = []
    plan: list[dict[str, str]] = []
    skipped: list[dict[str, str]] = []
    for entry in observations:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("source"), str):
            raise SkillInputDenied("DMA_OBSERVATIONS_INVALID")
        source = str(entry["source"])
        if is_competitor_target(entry):
            skipped.append({"source": plain(source, 40), "gate": "competitor_not_observable"})
            continue
        if source not in SELECTABLE_SOURCES:
            skipped.append({"source": plain(source, 40), "gate": NOT_OBSERVABLE_SOURCES.get(source, "not_selectable")})
            continue
        question, target = entry.get("question"), entry.get("target")
        if (
            not isinstance(question, str)
            or not _QUESTION.fullmatch(question)
            or not isinstance(target, Mapping)
            or len(target) > 4
        ):
            raise SkillInputDenied("DMA_OBSERVATIONS_INVALID")
        if len(plan) >= MAXIMUM_OBSERVATIONS:
            skipped.append({"source": source, "gate": "read_limit"})
            continue
        args: dict[str, Any] = {"source": source, "target": dict(target), "question": question, "purpose": purpose}
        for optional in ("window", "freshness"):
            if optional in entry:
                args[optional] = entry[optional]
        requests.append(request("observe.read", args, "read", f"read {source}", False, f"o{len(plan) + 1}"))
        plan.append({"id": requests[-1]["id"], "source": source, "question": question})
    return requests, plan, skipped


def result_ok(result: Mapping[str, Any] | None) -> bool:
    return isinstance(result, Mapping) and result.get("status") in {"OK", "PARTIAL"}


def result_data(result: Mapping[str, Any] | None) -> dict[str, Any]:
    if result_ok(result) and result is not None and isinstance(result.get("data"), Mapping):
        return dict(result["data"])
    return {}


def read_observations(
    plan: Sequence[Mapping[str, Any]], results: Mapping[str, dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """SH-2: each fact as {key, value, provenance, observedAt, evidenceRef}. An unread or undated source is a limitation, not a value."""
    facts: list[dict[str, Any]] = []
    unavailable: list[dict[str, str]] = []
    for entry in plan:
        result = results.get(str(entry["id"]), {})
        data_raw = result.get("data")
        data: Mapping[str, Any] = data_raw if isinstance(data_raw, Mapping) else {}
        raw = [fact for fact in data.get("facts", []) if isinstance(fact, Mapping) and isinstance(fact.get("key"), str)]
        status = plain(result.get("errorCode") or data.get("status") or result.get("status") or "unknown", 40)
        if not result_ok(result) or data.get("status") not in {"ok", "partial"} or not raw:
            unavailable.append({"source": str(entry["source"]), "question": str(entry["question"]), "status": status})
            continue
        observed_at = plain(data.get("observedAt", ""), 40)
        if not observed_at:
            unavailable.append({"source": str(entry["source"]), "question": str(entry["question"]), "status": "undated"})
            continue
        observation_id = plain(data.get("observationId", ""), 40)
        for fact in raw:
            reference = plain(fact.get("evidence", ""), 256) or (
                f"observation:{observation_id}" if observation_id else f"observation:{entry['source']}"
            )
            facts.append(
                {
                    "key": plain(fact["key"], 64),
                    "value": scalar(fact.get("value")),
                    "provenance": OBSERVED,
                    "observedAt": observed_at,
                    "evidenceRef": reference,
                    "source": str(entry["source"]),
                    "question": str(entry["question"]),
                    "observationId": observation_id,
                }
            )
    return facts, unavailable


def limitation(code: str, **params: Any) -> dict[str, Any]:
    """A limitation is a code and short values, never a sentence (each string stays under four words)."""
    return {"code": code, **{name: plain(value, 40) for name, value in params.items()}}


def standing_limitations(sources: Sequence[str]) -> list[dict[str, Any]]:
    return [
        limitation("source_not_observable", source=source, gate=NOT_OBSERVABLE_SOURCES[source])
        for source in sources
        if source in NOT_OBSERVABLE_SOURCES
    ]


def source_notes(
    unavailable: Sequence[Mapping[str, Any]], skipped: Sequence[Mapping[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """SH-3: the limitation and the owner-message line for each source that could not be read. `terms_blocked` drops the question."""
    limits: list[dict[str, Any]] = []
    unknown: list[dict[str, Any]] = []
    for entry in unavailable:
        status = str(entry.get("status", "unknown"))
        limits.append(limitation("source_unavailable", source=entry["source"], status=status))
        if status == "terms_blocked":
            unknown.append(item("question.dropped", {"question": str(entry.get("question", "")), "reason": "terms_blocked"}))
        else:
            unknown.append(item("source.unavailable", {"source": str(entry["source"]), "status": status}))
    for entry in skipped:
        limits.append(limitation("source_not_observable", source=entry["source"], gate=entry["gate"]))
        unknown.append(item("source.not_observable_yet", {"source": str(entry["source"]), "gate": str(entry["gate"])}))
    return dedupe(limits), unknown


def dedupe(limits: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[Any, ...]] = set()
    kept: list[dict[str, Any]] = []
    for entry in limits:
        signature = tuple(sorted(entry.items()))
        if signature not in seen:
            seen.add(signature)
            kept.append(entry)
    return kept


def ledger_view(result: Mapping[str, Any] | None) -> dict[str, Any]:
    """SH-8: `not_enough_data` is an answer. Anything but a clear "ok" with data is treated as thin, and no movement is stated."""
    data = result_data(result)
    enough = data.get("status") == "ok" or data.get("score") is not None
    movement = []
    for row in data.get("movement", []) if enough and isinstance(data.get("movement"), list) else []:
        if isinstance(row, Mapping) and isinstance(row.get("measure"), str):
            movement.append(
                {
                    "measure": plain(row["measure"], 64),
                    "baseline": scalar(row.get("baseline")),
                    "current": scalar(row.get("current")),
                    "source": plain(row.get("source", ""), 64),
                    "freshness": plain(row.get("freshness", ""), 40),
                }
            )
    return {"state": "ENOUGH" if enough else "THIN", "movement": movement[:6]}


def require_provenance(proposal: Mapping[str, Any]) -> None:
    """GB-R002: a FINDING or PROFILE_LABEL without provenance, a date and an evidence reference is refused."""
    payload = proposal.get("payload")
    refs = payload.get("evidenceRefs") if isinstance(payload, Mapping) else None
    if (
        not isinstance(payload, Mapping)
        or payload.get("provenance") not in PROVENANCES
        or not isinstance(payload.get("observedAt"), str)
        or not payload["observedAt"].strip()
        or not isinstance(refs, list)
        or not refs
        or not all(isinstance(ref, str) and ref.strip() for ref in refs)
    ):
        raise SkillInputDenied("DMA_PROVENANCE_MISSING")


def finding(
    *,
    skill_id: str,
    operation: str,
    key: str,
    title: str,
    body: str | None,
    provenance: str,
    observed_at: str,
    evidence_refs: Sequence[str],
    confidence: float,
    payload_type: str = "EVIDENCED_FINDING",
    extra: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """SH-5: one finding shape for every skill of the wave."""
    refs = [plain(ref, 256) for ref in evidence_refs if ref]
    proposal: dict[str, Any] = {
        "proposalKey": stable_key("finding", skill_id, operation, key),
        "kind": "FINDING",
        "title": plain(title, 160) or "Finding",
        "body": body,
        "sourceRef": refs[0] if refs else None,
        "confidence": round(confidence, 2),
        "payload": {
            "type": payload_type,
            "provenance": provenance,
            "observedAt": plain(observed_at, 40),
            "evidenceRefs": refs[:20],
            "skillId": skill_id,
            "operation": operation,
            **(extra or {}),
        },
    }
    require_provenance(proposal)
    return proposal


def prediction(
    *,
    skill_id: str,
    operation: str,
    metric: Any,
    low: Any,
    high: Any,
    unit: Any,
    confidence: Any,
    horizon_days: Any,
    basis: Any,
    extra: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """SH-7: a range with confidence, horizon and cited basis. A single number, a currency unit or a missing basis is refused."""
    numbers = (low, high)
    if any(isinstance(number, bool) or not isinstance(number, (int, float)) or not math.isfinite(number) for number in numbers):
        raise SkillInputDenied("DMA_PREDICTION_NOT_A_RANGE")
    if not low < high:
        raise SkillInputDenied("DMA_PREDICTION_NOT_A_RANGE")
    horizon_ok = isinstance(horizon_days, int) and not isinstance(horizon_days, bool) and 1 <= horizon_days <= 365
    metric_ok = isinstance(metric, str) and re.fullmatch(r"[a-z][a-z0-9_]{2,63}", metric) is not None
    if confidence not in CONFIDENCE_LEVELS or unit not in PREDICTION_UNITS or not horizon_ok or not metric_ok:
        raise SkillInputDenied("DMA_PREDICTION_INVALID")
    references = [plain(ref, 256) for ref in basis if isinstance(ref, str) and ref.strip()] if isinstance(basis, list) else []
    if not references:
        raise SkillInputDenied("DMA_PREDICTION_BASIS_MISSING")
    return {
        "proposalKey": stable_key("prediction", skill_id, operation, metric, (extra or {}).get("dimensionId", "")),
        "kind": "PREDICTION",
        "title": str(metric).replace("_", " ")[:160],
        "body": None,
        "sourceRef": references[0],
        "confidence": CONFIDENCE_VALUE[str(confidence)],
        "payload": {
            "type": "PREDICTION_RANGE",
            "metric": metric,
            "low": low,
            "high": high,
            "unit": unit,
            "confidence": confidence,
            "horizonDays": horizon_days,
            "basis": references[:20],
            "skillId": skill_id,
            "operation": operation,
            **(extra or {}),
        },
    }


def model_prediction(
    raw: Any,
    allowed_refs: Sequence[str],
    skill_id: str,
    operation: str,
    default_horizon: int,
    extra: Mapping[str, Any] | None = None,
) -> dict[str, Any] | None:
    """The model proposes a range; the code keeps it only when it is a real range resting on evidence this read produced."""
    if not isinstance(raw, Mapping):
        return None
    allowed = set(allowed_refs)
    basis = (
        [ref for ref in raw.get("basis", []) if isinstance(ref, str) and ref in allowed]
        if isinstance(raw.get("basis"), list)
        else []
    )
    try:
        return prediction(
            skill_id=skill_id,
            operation=operation,
            metric=raw.get("metric"),
            low=raw.get("low"),
            high=raw.get("high"),
            unit=raw.get("unit"),
            confidence=raw.get("confidence"),
            horizon_days=raw.get("horizonDays", default_horizon),
            basis=basis,
            extra=extra,
        )
    except SkillInputDenied:
        return None


def ladder_goal(
    *,
    skill_id: str,
    measure: str,
    baseline_value: Any,
    baseline_provenance: str,
    as_of: str,
    source: str,
    ladder: Sequence[Mapping[str, str]],
    target: Any,
    cadence: str,
    baseline_extra: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """SH-6: a goal without a measure, a baseline with its provenance and a date is refused (GB-R005)."""
    if not measure or baseline_value is None or baseline_provenance not in {OWNER_SAID, OBSERVED} or not as_of:
        raise SkillInputDenied("DMA_GOAL_BASELINE_MISSING")
    if cadence not in {"WEEKLY", "MONTHLY", "QUARTERLY"}:
        raise SkillInputDenied("DMA_GOAL_CADENCE_INVALID")
    return {
        "proposalKey": stable_key("goal", skill_id, measure),
        "kind": "GOAL",
        "title": plain(measure.replace("_", " "), 160),
        "sourceRef": source,
        "payload": {
            "type": "LADDER_GOAL",
            "skillId": skill_id,
            "measure": measure,
            "baseline": {"value": baseline_value, "provenance": baseline_provenance, **(baseline_extra or {})},
            "asOf": plain(as_of, 40),
            "source": source,
            "ladder": [dict(rung) for rung in ladder][:6],
            "target": target,
            "cadence": cadence,
            "authorityState": "CUSTOMER_APPROVAL",
        },
    }


def parse_model_json(text: Any) -> dict[str, Any] | None:
    if not isinstance(text, str):
        return None
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.strip("`").removeprefix("json").strip()
    try:
        value = json.loads(stripped)
    except ValueError:
        return None
    return dict(value) if isinstance(value, dict) else None


def model_summary(model: Mapping[str, Any]) -> str:
    """The model's words for the picture: the `summary` of its JSON, or its plain text when it did not answer in JSON."""
    parsed = model.get("json")
    if isinstance(parsed, Mapping):
        return plain(parsed.get("summary", ""), 900)
    return plain(model.get("text", ""), 900)


def llm_text(instruction: str, facts: Sequence[Mapping[str, Any]]) -> str:
    """The instruction and the short facts; free text read from outside travels by `contextRefs`, never inside this text."""
    lines = []
    for fact in facts[:40]:
        value = fact.get("value")
        if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9 ._:/-]{0,60}", value) is None:
            continue
        lines.append(f"{fact.get('provenance', '')} {fact.get('key', '')}={value} ref={fact.get('evidenceRef', '')}")
    return (instruction + "\n" + "\n".join(lines))[:32000]


def credit_allows(result: Mapping[str, Any] | None) -> bool:
    data = result_data(result)
    return "decision" in data and data["decision"] not in {"DENY", "NEEDS_OWNER_YES"}


def add_unknown(draft: dict[str, Any], entry: dict[str, Any]) -> None:
    unknown = draft["ownerMessage"]["unknown"]
    if len(unknown) >= MAX_UNKNOWN:
        unknown[-1] = entry
    else:
        unknown.append(entry)


def new_draft(
    kind: str,
    status: str,
    limits: Sequence[dict[str, Any]],
    proposals: Sequence[dict[str, Any]],
    message: dict[str, Any],
    **extra: Any,
) -> dict[str, Any]:
    return {
        "kind": kind,
        "status": status,
        "limitations": dedupe(limits),
        "proposals": list(proposals)[:MAX_PROPOSALS],
        "ownerMessage": message,
        **extra,
        "sideEffects": [],
    }


def finish(draft: dict[str, Any]) -> dict[str, Any]:
    """The terminal output: a CONTENT proposal whose text was held is not offered, and the owner message is the closed schema."""
    proposals = [
        proposal for proposal in draft["proposals"] if not (proposal.get("kind") == "CONTENT" and not proposal.get("body"))
    ]
    message = dict(draft["ownerMessage"])
    message["unknown"] = list(message["unknown"])[:MAX_UNKNOWN]
    return {**draft, "proposals": proposals[:MAX_PROPOSALS], "ownerMessage": validate_owner_message(message), "sideEffects": []}


def withhold_unchecked_text(draft: dict[str, Any]) -> dict[str, Any]:
    """Without the loop nothing can be policy-checked, so no free text is offered: only structure."""
    for proposal in draft["proposals"]:
        proposal["body"] = None
    return finish(draft)


def read_verdict(result: Mapping[str, Any] | None) -> tuple[str, list[tuple[str, str]]]:
    """An unavailable or unreadable check is a hold, never a pass (pack I)."""
    data = result_data(result)
    verdict = data.get("verdict")
    if verdict not in VERDICTS:
        return "UNAVAILABLE", []
    changes = [
        (str(change["from"]), str(change["to"]))
        for change in data.get("requiredChanges", [])
        if isinstance(change, Mapping) and isinstance(change.get("from"), str) and isinstance(change.get("to"), str)
    ]
    return str(verdict), changes


def _set_text(proposal: dict[str, Any], text: str | None) -> None:
    proposal["body"] = text
    payload = proposal.get("payload")
    if isinstance(payload, dict) and "text" in payload and text is not None:
        payload["text"] = text


def begin_policy(state: dict[str, Any], draft: dict[str, Any]) -> NeedsTools | dict[str, Any]:
    """Every owner-facing text goes through `policy.check` before the owner sees it; more texts than the limit are held."""
    texts = [
        (index, str(proposal["body"]))
        for index, proposal in enumerate(draft["proposals"])
        if isinstance(proposal.get("body"), str) and proposal["body"].strip()
    ]
    for index, _ in texts[MAX_POLICY_TEXTS:]:
        draft["proposals"][index]["body"] = None
    checked = texts[:MAX_POLICY_TEXTS]
    if not checked:
        return finish(draft)
    step = int(state["step"]) + 1
    build = request_builder(step)
    requests = [
        build(
            "policy.check",
            {
                "kind": "OWNER_TEXT",
                "channel": state["channel"],
                "content": {"language": state["language"], "text": text[:10000]},
                "context": {"checks": ["claims.domain", "voice.conduct"], "domain": state["domain"]},
            },
            "none",
            "check the owner-facing text",
            False,
            f"p{number}",
        )
        for number, (_, text) in enumerate(checked, 1)
    ]
    checks = [
        {"id": request["id"], "index": index, "text": text} for request, (index, text) in zip(requests, checked, strict=True)
    ]
    held_state = {
        "op": state["op"],
        "phase": "policy",
        "step": step,
        "draft": draft,
        "checks": checks,
        "language": state["language"],
        "channel": state["channel"],
        "domain": state["domain"],
    }
    return NeedsTools(held_state, tuple(requests))


def _continue_policy(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> NeedsTools | dict[str, Any]:
    draft = state["draft"]
    first_round = state["phase"] == "policy"
    held = 0
    again: list[dict[str, Any]] = []
    for check in state["checks"]:
        proposal = draft["proposals"][check["index"]]
        verdict, changes = read_verdict(results.get(str(check["id"])))
        if verdict == "ALLOW":
            _set_text(proposal, check["text"])
            continue
        if verdict == "ALLOW_WITH_CHANGES" and first_round:
            changed = str(check["text"])
            for before, after in changes:
                changed = changed.replace(before, after)
            if changed != check["text"] and changed.strip():
                _set_text(proposal, changed)
                again.append({"index": check["index"], "text": changed})
                continue
        proposal["body"] = None
        held += 1
    if held:
        add_unknown(draft, item("text.held", {"count": held}))
    if not again:
        return finish(draft)
    step = int(state["step"]) + 1
    build = request_builder(step)
    requests = [
        build(
            "policy.check",
            {
                "kind": "OWNER_TEXT",
                "channel": state["channel"],
                "content": {"language": state["language"], "text": entry["text"][:10000]},
                "context": {"checks": ["claims.domain", "voice.conduct"], "domain": state["domain"]},
            },
            "none",
            "check the changed owner-facing text again",
            False,
            f"p{number}",
        )
        for number, entry in enumerate(again, 1)
    ]
    checks = [{"id": request["id"], **entry} for request, entry in zip(requests, again, strict=True)]
    return NeedsTools({**state, "phase": "recheck", "step": step, "checks": checks}, tuple(requests))


def resume_flow(
    state: dict[str, Any], results: Mapping[str, dict[str, Any]], gather: Gather, assemble: Assemble
) -> NeedsTools | dict[str, Any]:
    """observe -> (word) -> policy -> (recheck) -> result. Each phase is a pure function of the state and the results."""
    phase = state.get("phase", "observe")
    if phase == "observe":
        data = gather(state, results)
        llm = data.pop("llm", None)
        if isinstance(llm, dict) and credit_allows(results.get(str(state["ids"].get("credit", "")))):
            step = int(state["step"]) + 1
            args: dict[str, Any] = {
                "promptLayers": dict(state["layers"]),
                "tier": "mid",
                "input": {"text": str(llm["text"])[:32000], "language": state["language"]},
            }
            references = [str(ref) for ref in llm.get("refs", []) if CONTEXT_REF.fullmatch(str(ref))][:20]
            if references:
                args["contextRefs"] = references
            request = request_builder(step)("llm.complete", args, "model_mid", "word the findings from the evidence", False, "w")
            return NeedsTools({**state, "phase": "word", "step": step, "wordId": request["id"], "data": data}, (request,))
        status = "skipped" if llm is None else "unavailable"
        return begin_policy(state, assemble(state, data, {"status": status, "text": "", "json": None}))
    if phase == "word":
        answer = results.get(str(state["wordId"]), {})
        raw = ""
        if result_ok(answer) and isinstance(result_data(answer).get("text"), str):
            raw = result_data(answer)["text"][:8000]
        model = {"status": "ok" if raw.strip() else "unavailable", "text": plain(raw, 4000), "json": parse_model_json(raw)}
        return begin_policy(state, assemble(state, state["data"], model))
    return _continue_policy(state, results)


def message_for(
    observed: Sequence[dict[str, Any]],
    unknown: Sequence[dict[str, Any]],
    ask: dict[str, Any] | None,
    next_step: dict[str, Any] | None,
    refs: Sequence[str],
) -> dict[str, Any]:
    return owner_message(observed=observed, unknown=unknown, ask=ask, next_step=next_step, evidence_refs=refs)
