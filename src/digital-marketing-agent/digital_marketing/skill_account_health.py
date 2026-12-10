"""Skill 1b (ACCOUNT_SETUP_AND_HEALTH): the per-channel completeness check and the proposed set-up fixes; proposals only, nothing is edited."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §6 Skill 1b sections 1, 2, 3, 5, 7 and 10 (SK-1B-R001 to SK-1B-R015)
# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §4 (SH-1 to SH-10)
# Constitutional basis: C-041, C-049, C-062, C-063, C-091

from __future__ import annotations

import functools
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from runtime_contract.tool_loop import NeedsTools

from .employment import _load_json
from .owner_message import item, owner_message
from .skill_shared_a import (
    NOT_OBSERVABLE_SOURCES,
    OBSERVED,
    OWNER_SAID,
    SELECTABLE_SOURCES,
    Request,
    base_requests,
    common_options,
    finding,
    ladder_goal,
    ledger_view,
    limitation,
    llm_text,
    model_prediction,
    new_draft,
    pinned_layers,
    plain,
    plan_observations,
    read_observations,
    reject_credentials,
    result_data,
    resume_flow,
    scalar,
    source_notes,
    stable_key,
    standing_limitations,
    withhold_unchecked_text,
)
from .skills import SkillInputDenied

SKILL_ID = "ACCOUNT_SETUP_AND_HEALTH"
L4_LAYER = "skill_account_setup_health@1"
CHECK_ACCOUNT_HEALTH = "CHECK_ACCOUNT_HEALTH"
PROPOSE_SETUP_FIXES = "PROPOSE_SETUP_FIXES"
CADENCES = ("FIRST", "WEEKLY", "MONTHLY")
CHANNELS = ("google", "website", "facebook", "instagram")
SOURCE_CHANNEL = {"google.place_public": "google", "site.audit": "website"}
# Not observable yet: shown as limitations, never requested (SK-1B-R002).
STANDING_UNREADABLE = ("facebook.page_public", "instagram.public_profile", "meta.page_insights", "google.business_profile")
CONNECTED_STATES = frozenset({"CONNECTED", "ACTIVE", "HEALTHY"})
# Owner tasks that need an access step are done on the platform's own screen, never by handing anything to the skill.
ACCESS_TASKS = frozenset({"verify_profile", "account_recovery", "connect_domain", "connect_channel"})
PROTECTED_ITEMS = frozenset({"name", "address"})
NAP_OWNER_KEY = {"name": "legal_name", "address": "address", "phone": "phone"}
LADDER = (
    {"rung": "above_80_percent", "due": "day_7"},
    {"rung": "tracking_and_links", "due": "day_30"},
    {"rung": "held_above_90_percent", "due": "day_90"},
)
_TASK = re.compile(r"[a-z][a-z_]{2,40}")
_CHECK_INSTRUCTION = (
    "Return JSON only with ranking and prediction. ranking is a list, most useful first, of objects with channel and item taken only"
    " from the gap lines. prediction has metric, low, high, unit, confidence, horizonDays and basis (ref values from the evidence lines)"
    " for the effect of closing the gaps on calls and directions over 30 days. Use only the evidence lines. Never promise results."
)
_FIX_INSTRUCTION = (
    "Return JSON only with drafts, a list of objects with channel, field and text. Draft only the listed targets, in the owner's"
    " language, in plain words, from the evidence lines alone. Never invent a business fact, never promise results, never mention"
    " price guarantees. Targets: "
)
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, CHECK_ACCOUNT_HEALTH): {"FINDING": "ACCOUNT_GAP_FINDING", "PREDICTION": "PREDICTION_RANGE", "GOAL": "LADDER_GOAL"},
    (SKILL_ID, PROPOSE_SETUP_FIXES): {"FINDING": "ACCOUNT_GAP_FINDING", "CONTENT": "SETUP_DRAFT_TEXT"},
}


@functools.cache
def checklist() -> dict[str, Any]:
    return _load_json("setup-checklist.v1.json")


def _present(value: Any) -> bool:
    if value is None or isinstance(value, bool):
        return bool(value)
    if isinstance(value, (int, float)):
        return value > 0
    if isinstance(value, (list, dict)):
        return bool(value)
    return bool(str(value).strip())


def evaluate_channel(
    channel: str, facts: Mapping[str, Mapping[str, Any]], told: Mapping[str, Any], hides_address: bool
) -> list[dict[str, Any]]:
    """Each checklist item as DONE, DOING, OWNER_NEEDED, NOT_OBSERVED or NOT_APPLICABLE. A fact the source did not return is never "missing"."""
    weights = checklist()["weights"]
    rows: list[dict[str, Any]] = []
    for spec in checklist()["channels"][channel]["items"]:
        fact = facts.get(str(spec["fact"])) if spec["fact"] is not None else None
        if spec.get("notApplicableWhen") == "hides_address" and hides_address:
            state = "NOT_APPLICABLE"
        elif fact is not None:
            state = "DONE" if _present(fact["value"]) else ("DOING" if spec["draftable"] else "OWNER_NEEDED")
        else:
            state = "NOT_OBSERVED"
        rows.append(
            {
                "channel": channel,
                "item": spec["item"],
                "weightClass": spec["weight"],
                "weight": int(weights[spec["weight"]]),
                "state": state,
                "ownerSaid": state == "NOT_OBSERVED" and f"{channel}.{spec['item']}" in told,
                "draftable": bool(spec["draftable"]),
                "protected": bool(spec["protected"]),
                "task": spec["task"],
                "ref": str(fact["ref"]) if fact is not None else "",
                "at": str(fact["at"]) if fact is not None else "",
                "obs": str(fact.get("obs", "")) if fact is not None else "",
            }
        )
    return rows


def score_channel(rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Weight of items passing over applicable and observed items; below the coverage minimum there is no score, only the coverage."""
    document = checklist()
    applicable = [row for row in rows if row["state"] != "NOT_APPLICABLE"]
    total = sum(int(row["weight"]) for row in applicable)
    observed = [row for row in applicable if row["state"] != "NOT_OBSERVED"]
    observed_weight = sum(int(row["weight"]) for row in observed)
    passing = sum(int(row["weight"]) for row in observed if row["state"] == "DONE")
    coverage = round(observed_weight / total * 100, 1) if total else 0.0
    score = (
        round(passing / observed_weight * 100, 1) if observed_weight and coverage >= document["coverageMinimumPercent"] else None
    )
    core_pass = all(row["state"] == "DONE" for row in applicable if row["weightClass"] == "CORE")
    return {
        "coveragePercent": coverage,
        "scorePercent": score,
        "complete": bool(core_pass and score is not None and score >= document["completeMinimumPercent"]),
    }


def overall_score(channel_results: Sequence[Mapping[str, Any]]) -> float | None:
    """Equal-weight mean of the owner's channels in scope that have a score."""
    scores = [
        float(result["scorePercent"]) for result in channel_results if result["inScope"] and result["scorePercent"] is not None
    ]
    return round(sum(scores) / len(scores), 1) if scores else None


def _cadence(payload: Mapping[str, Any]) -> str:
    cadence = payload.get("cadence", "FIRST")
    if not isinstance(cadence, str) or cadence not in CADENCES:
        raise SkillInputDenied("DMA_CADENCE_INVALID")
    return cadence


def _previous(raw: Any) -> dict[str, Any] | None:
    if raw is None:
        return None
    channels = raw.get("channels", {}) if isinstance(raw, Mapping) else None
    overall = raw.get("overall") if isinstance(raw, Mapping) else None
    numbers = [*(channels.values() if isinstance(channels, Mapping) else [None]), *([] if overall is None else [overall])]
    if not isinstance(channels, Mapping) or any(
        isinstance(n, bool) or not isinstance(n, (int, float)) or not 0 <= n <= 100 for n in numbers
    ):
        raise SkillInputDenied("DMA_PREVIOUS_INVALID")
    return {"overall": overall, "channels": {str(key): float(value) for key, value in channels.items() if key in CHANNELS}}


def _connected(entries: Any) -> list[str]:
    return sorted(
        {
            str(entry["channel"])
            for entry in (entries if isinstance(entries, list) else [])
            if isinstance(entry, Mapping)
            and entry.get("channel") in CHANNELS
            and (entry.get("connected") is True or entry.get("state") in CONNECTED_STATES)
        }
    )


def _owner_values(entries: Any, as_of: str) -> dict[str, dict[str, Any]]:
    """What the owner said or confirmed: the only source of drafted text, and the owner's side of name-address-phone."""
    told: dict[str, dict[str, Any]] = {}
    for entry in entries if isinstance(entries, list) else []:
        if not isinstance(entry, Mapping) or not isinstance(entry.get("key"), str):
            continue
        if entry.get("provenance") != OWNER_SAID and entry.get("state") != "CONFIRMED":
            continue
        key = plain(entry["key"], 64)
        fallback = "fact_" + re.sub(r"[^a-z0-9]", "", key.lower())
        told[key] = {
            "value": scalar(entry.get("value"), 200),
            "ref": plain(entry.get("evidenceRef") or entry.get("turnId") or entry.get("id") or fallback, 256),
            "at": plain(entry.get("observedAt") or entry.get("recordedAt") or as_of, 40),
        }
    return told


def _normal(field: str, value: Any) -> str:
    text = re.sub(r"[^a-z0-9]", "", str(value).lower())
    return text[-10:] if field == "phone" else text


def consistency(
    facts: Mapping[str, Mapping[str, Mapping[str, Any]]], told: Mapping[str, Mapping[str, Any]]
) -> list[dict[str, Any]]:
    """Name, address and phone across Google, the website and the owner's own words. Facebook and Instagram are named as not checked."""
    found: list[dict[str, Any]] = []
    for field in ("name", "address", "phone"):
        values: list[tuple[str, str, str, str]] = []
        for channel in ("google", "website"):
            fact = facts.get(channel, {}).get(field)
            if fact is not None and _present(fact["value"]) and _normal(field, fact["value"]):
                values.append((channel, _normal(field, fact["value"]), str(fact["ref"]), str(fact["at"])))
        owner = told.get(NAP_OWNER_KEY[field])
        if owner is not None and _present(owner["value"]) and _normal(field, owner["value"]):
            values.append(("owner", _normal(field, owner["value"]), str(owner["ref"]), str(owner["at"])))
        observed_values = [value for value in values if value[0] != "owner"]
        if len(values) < 2 or not observed_values:
            continue
        base = values[0][1]
        if all(base in other[1] or other[1] in base for other in values[1:]):
            continue
        found.append(
            {
                "field": field,
                "channel": observed_values[0][0],
                "refs": [value[2] for value in values],
                "at": observed_values[0][3],
            }
        )
    return found


def _task(code: str) -> dict[str, str]:
    return {"code": code, "where": "platform_screen" if code in ACCESS_TASKS else "own_account"}


def account_gap_finding(
    operation: str,
    channel: str,
    checklist_item: str,
    state: str,
    refs: Sequence[str],
    observed_at: str,
    *,
    rank: int | None = None,
    task: str | None = None,
    provenance: str = OBSERVED,
) -> dict[str, Any]:
    """SH-5 for 1b: a gap needs provenance, a date and an evidence reference; a not-observed item is refused, never called "missing"."""
    if state not in {"DOING", "OWNER_NEEDED"} or channel not in CHANNELS:
        raise SkillInputDenied("DMA_GAP_NOT_OBSERVED")
    if not refs or not observed_at:
        raise SkillInputDenied("DMA_PROVENANCE_MISSING")
    extra: dict[str, Any] = {"channel": channel, "checklistItem": checklist_item, "state": state}
    if rank is not None:
        extra["rank"] = rank
    if state == "OWNER_NEEDED":
        extra["actor"] = "OWNER"
        extra["ownerTask"] = _task(task or "confirm_details")
    return finding(
        skill_id=SKILL_ID,
        operation=operation,
        key=f"gap|{channel}|{checklist_item}",
        title=f"{channel} {checklist_item}".replace("_", " ").capitalize(),
        body=None,
        provenance=provenance,
        observed_at=observed_at,
        evidence_refs=refs,
        confidence=0.8 if provenance == OBSERVED else 0.5,
        payload_type="ACCOUNT_GAP_FINDING",
        extra=extra,
    )


def _facts_by_channel(observed: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, dict[str, Any]]]:
    grouped: dict[str, dict[str, dict[str, Any]]] = {}
    for fact in observed:
        channel = SOURCE_CHANNEL.get(str(fact["source"]))
        if channel is not None:
            grouped.setdefault(channel, {})[str(fact["key"])] = {
                "value": fact["value"],
                "ref": fact["evidenceRef"],
                "at": fact["observedAt"],
                "obs": fact["observationId"],
            }
    return grouped


def _check_data(
    state: Mapping[str, Any],
    observed: Sequence[Mapping[str, Any]],
    unavailable: list[dict[str, str]],
    connected: list[str],
    told: Mapping[str, Mapping[str, Any]],
    ledger: dict[str, Any],
    with_model: bool,
) -> dict[str, Any]:
    grouped = _facts_by_channel(observed)
    rows = {channel: evaluate_channel(channel, grouped.get(channel, {}), told, bool(state["hides"])) for channel in CHANNELS}
    gaps = [row for channel in CHANNELS for row in rows[channel] if row["state"] in {"DOING", "OWNER_NEEDED"}]
    evidence = [
        {"provenance": OBSERVED, "key": f"{row['channel']}.{row['item']}", "value": "failing", "evidenceRef": row["ref"]}
        for row in gaps
    ]
    refs = list(dict.fromkeys(row["obs"] for row in gaps if row["obs"]))
    return {
        "rows": rows,
        "connected": connected,
        "disagreements": consistency(grouped, told),
        "unavailable": unavailable,
        "ledger": ledger,
        "llm": {"text": llm_text(_CHECK_INSTRUCTION, evidence), "refs": refs} if with_model and gaps else None,
    }


def _check_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    reject_credentials(payload)
    cadence = _cadence(payload)
    observations = payload.get("observations")
    if not observations:
        return None
    options = common_options(payload)
    layers = pinned_layers(payload, L4_LAYER, options["domain"])
    previous = _previous(payload.get("previous"))
    requests = base_requests(request, ("connections", "profile", "brand"), SKILL_ID)
    observe_requests, plan, skipped = plan_observations(observations, request, "set_up_health")
    ids = {str(entry["tool"]).split(".")[0]: str(entry["id"]) for entry in requests}
    requests.extend(observe_requests)
    state = {
        "op": CHECK_ACCOUNT_HEALTH,
        "phase": "observe",
        "step": 1,
        "ids": ids,
        "plan": plan,
        "skipped": skipped,
        "layers": layers,
        "cadence": cadence,
        "hides": payload.get("hidesAddress") is True,
        "previous": previous,
        **options,
    }
    return {"state": state, "tool_requests": requests}


def _gather_check(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> dict[str, Any]:
    context = result_data(results.get(str(state["ids"]["context"])))
    observed, unavailable = read_observations(state["plan"], results)
    return _check_data(
        state,
        observed,
        unavailable,
        _connected(context.get("connections")),
        _owner_values(context.get("profile"), state["asOf"]),
        ledger_view(results.get(str(state["ids"].get("ledger", "")))),
        True,
    )


def _ranks(parsed: Mapping[str, Any], gaps: Mapping[tuple[str, str], Mapping[str, Any]]) -> dict[tuple[str, str], int]:
    """The model's order for the gaps it names, then the rest by weight; the rank is an impact claim, never a "what worked" claim."""
    order: list[tuple[str, str]] = []
    raw = parsed.get("ranking")
    for entry in raw if isinstance(raw, list) else []:
        key = (str(entry.get("channel")), str(entry.get("item"))) if isinstance(entry, Mapping) else None
        if key is not None and key in gaps and key not in order:
            order.append(key)
    rest = sorted(
        (key for key in gaps if key not in order), key=lambda key: (-int(gaps[key]["weight"]), CHANNELS.index(key[0]), key[1])
    )
    return {key: position for position, key in enumerate([*order, *rest], 1)}


def _movement(
    previous: Mapping[str, Any] | None, overall: float | None, results: Sequence[Mapping[str, Any]]
) -> dict[str, Any] | None:
    if previous is None:
        return None
    channels = {
        str(result["channel"]): round(float(result["scorePercent"]) - previous["channels"][result["channel"]], 1)
        for result in results
        if result["scorePercent"] is not None and result["channel"] in previous["channels"]
    }
    delta = round(overall - float(previous["overall"]), 1) if overall is not None and previous["overall"] is not None else None
    return {"overall": delta, "channels": channels}


def _assemble_check(state: dict[str, Any], data: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    operation = CHECK_ACCOUNT_HEALTH
    rows = data["rows"]
    limits, unknown = source_notes(data["unavailable"], state["skipped"])
    named = {str(entry["params"]["source"]) for entry in unknown if "params" in entry and "source" in entry["params"]}
    for source in STANDING_UNREADABLE:
        if source not in named:
            unknown.append(item("source.not_observable_yet", {"source": source, "gate": NOT_OBSERVABLE_SOURCES[source]}))
    limits = [*limits, *standing_limitations(STANDING_UNREADABLE)]
    priority: list[dict[str, Any]] = []
    if model["status"] == "unavailable":
        limits.append(limitation("model_unavailable"))
        priority.append(item("model.unavailable"))

    channel_results: list[dict[str, Any]] = []
    for channel in CHANNELS:
        score = score_channel(rows[channel])
        counts = {
            name: sum(1 for row in rows[channel] if row["state"] == name)
            for name in ("DONE", "DOING", "OWNER_NEEDED", "NOT_OBSERVED")
        }
        if counts["NOT_OBSERVED"]:
            limits.append(limitation("items_not_observed", channel=channel))
        channel_results.append(
            {
                "channel": channel,
                "connected": channel in data["connected"],
                "inScope": channel in data["connected"] or counts["DONE"] + counts["DOING"] + counts["OWNER_NEEDED"] > 0,
                **score,
                "done": counts["DONE"],
                "doing": counts["DOING"],
                "ownerNeeded": counts["OWNER_NEEDED"],
                "notObserved": counts["NOT_OBSERVED"],
            }
        )
    overall = overall_score(channel_results)
    in_scope = [result for result in channel_results if result["inScope"]]
    coverage = round(sum(float(result["coveragePercent"]) for result in in_scope) / len(in_scope), 1) if in_scope else 0.0

    gaps = {
        (row["channel"], row["item"]): row
        for channel in CHANNELS
        for row in rows[channel]
        if row["state"] in {"DOING", "OWNER_NEEDED"}
    }
    parsed = model.get("json") if isinstance(model.get("json"), Mapping) else {}
    allowed = [str(row["ref"]) for row in gaps.values() if row["ref"]] + [str(row["obs"]) for row in gaps.values() if row["obs"]]
    predicted = (
        model_prediction(parsed.get("prediction"), allowed, SKILL_ID, operation, 30)
        if model["status"] == "ok" and parsed and gaps
        else None
    )
    ranks = _ranks(parsed or {}, gaps) if predicted is not None else {}
    if gaps and predicted is None and model["status"] != "skipped":
        priority.append(item("prediction.unavailable"))

    proposals: list[dict[str, Any]] = [predicted] if predicted is not None else []
    for key, row in gaps.items():
        proposals.append(
            account_gap_finding(
                operation,
                row["channel"],
                row["item"],
                row["state"],
                [row["ref"]],
                row["at"],
                rank=ranks.get(key),
                task=row["task"],
            )
        )
    for entry in data["disagreements"]:
        if (entry["channel"], entry["field"]) in gaps:
            continue
        proposals.append(
            account_gap_finding(
                operation,
                entry["channel"],
                entry["field"],
                "OWNER_NEEDED",
                entry["refs"],
                entry["at"],
                task=f"confirm_{entry['field']}",
            )
        )
    stamp = next((str(row["at"]) for channel in CHANNELS for row in rows[channel] if row["at"]), str(state["asOf"]))
    if state["cadence"] == "FIRST":
        if overall is None or not stamp:
            priority.append(item("goal.baseline_missing"))
        elif predicted is None:
            priority.append(item("prediction.unavailable"))
        else:
            proposals.append(
                ladder_goal(
                    skill_id=SKILL_ID,
                    measure="account_completeness",
                    baseline_value=overall,
                    baseline_provenance=OBSERVED,
                    as_of=stamp,
                    source="ACCOUNT_CHECKLIST",
                    ladder=LADDER,
                    target=80,
                    cadence="MONTHLY",
                    baseline_extra={"coveragePercent": coverage},
                )
            )
    if data["ledger"]["state"] != "ENOUGH":
        priority.extend([item("not_enough_data", {"topic": "effect"}), item("not_enough_data", {"topic": "fix_order"})])
    ask = item("consistency.ask", {"field": data["disagreements"][0]["field"]}) if data["disagreements"] else None
    shown = [
        item(
            "channel.score",
            {"channel": result["channel"], "score": result["scorePercent"], "coverage": result["coveragePercent"]},
        )
        for result in channel_results
        if result["inScope"]
    ]
    message = owner_message(
        observed=shown,
        unknown=[*priority, *unknown],
        ask=ask,
        next_step=item("findings.review", {"count": len(proposals)}) if proposals else item("findings.none"),
        evidence_refs=list(dict.fromkeys(allowed))[:20],
    )
    return new_draft(
        operation,
        "PARTIAL" if limits else "COMPLETE",
        limits,
        proposals,
        message,
        cadence=state["cadence"],
        channels=channel_results,
        overall={"scorePercent": overall, "coveragePercent": coverage},
        movement=_movement(state["previous"], overall, channel_results),
        consistency={
            "checked": ["google", "website"],
            "disagreements": [entry["field"] for entry in data["disagreements"]],
            "notChecked": ["facebook", "instagram"],
        },
        effectObserved=None,
        orderEvidence=None,
    )


def check_account_health_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    return _check_start(payload, request)


def check_account_health_resume(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> NeedsTools | dict[str, Any]:
    return resume_flow(state, results, _gather_check, _assemble_check)


def check_account_health(payload: dict[str, Any]) -> dict[str, Any]:
    """The same check fed by the payload when no tool loop is offered; the same rules, no model and no free text."""
    reject_credentials(payload)
    cadence = _cadence(payload)
    options = common_options(payload)
    observed: list[dict[str, Any]] = []
    for fact in payload.get("facts", []):
        if (
            not isinstance(fact, Mapping)
            or not isinstance(fact.get("key"), str)
            or fact.get("source") not in SELECTABLE_SOURCES
            or not str(fact.get("observedAt", "")).strip()
            or not str(fact.get("evidenceRef", "")).strip()
        ):
            raise SkillInputDenied("DMA_PROVENANCE_MISSING")
        observed.append(
            {
                "key": plain(fact["key"], 64),
                "value": scalar(fact.get("value")),
                "source": str(fact["source"]),
                "observedAt": plain(fact["observedAt"], 40),
                "evidenceRef": plain(fact["evidenceRef"], 256),
                "observationId": plain(fact.get("observationId", ""), 40),
            }
        )
    unavailable = [
        {
            "source": plain(entry["source"], 40),
            "question": plain(entry.get("question", ""), 64),
            "status": plain(entry.get("status", "unknown"), 40),
        }
        for entry in payload.get("unavailable", [])
        if isinstance(entry, Mapping) and isinstance(entry.get("source"), str)
    ]
    state: dict[str, Any] = {
        "op": CHECK_ACCOUNT_HEALTH,
        "skipped": [],
        "cadence": cadence,
        "hides": payload.get("hidesAddress") is True,
        "previous": _previous(payload.get("previous")),
        **options,
    }
    data = _check_data(
        state,
        observed,
        unavailable,
        _connected(payload.get("connections")),
        _owner_values(payload.get("profile"), options["asOf"]),
        ledger_view({"status": "OK", "data": payload.get("ledger") or {}}),
        False,
    )
    return withhold_unchecked_text(_assemble_check(state, data, {"status": "skipped", "text": "", "json": None}))


def _gaps(raw: Any) -> list[dict[str, Any]]:
    gaps: list[dict[str, Any]] = []
    for entry in raw if isinstance(raw, list) else []:
        if (
            not isinstance(entry, Mapping)
            or entry.get("channel") not in CHANNELS
            or not isinstance(entry.get("checklistItem"), str)
            or entry.get("state") not in {"DOING", "OWNER_NEEDED", "NOT_OBSERVED"}
        ):
            raise SkillInputDenied("DMA_GAP_INVALID")
        refs = entry.get("evidenceRefs", [])
        gaps.append(
            {
                "channel": str(entry["channel"]),
                "item": plain(entry["checklistItem"], 40),
                "state": str(entry["state"]),
                "refs": [plain(ref, 256) for ref in refs if isinstance(ref, str) and ref.strip()][:20]
                if isinstance(refs, list)
                else [],
                "at": plain(entry.get("observedAt", ""), 40),
                "disagrees": entry.get("disagrees") is True,
            }
        )
    return gaps[:20]


def _owner_tasks(raw: Any) -> list[dict[str, str]]:
    tasks: list[dict[str, str]] = []
    for entry in raw if isinstance(raw, list) else []:
        if (
            not isinstance(entry, Mapping)
            or entry.get("channel") not in CHANNELS
            or _TASK.fullmatch(str(entry.get("code", ""))) is None
        ):
            raise SkillInputDenied("DMA_OWNER_TASK_INVALID")
        tasks.append({"channel": str(entry["channel"]), "code": str(entry["code"])})
    return tasks[:10]


def _spec(channel: str, item_id: str) -> Mapping[str, Any] | None:
    return next((spec for spec in checklist()["channels"][channel]["items"] if spec["item"] == item_id), None)


def _fixes_state(operation_payload: Mapping[str, Any], options: Mapping[str, str]) -> dict[str, Any]:
    return {
        "gaps": _gaps(operation_payload.get("gaps")),
        "tasks": _owner_tasks(operation_payload.get("ownerTasks")),
        **options,
    }


def _candidates(gaps: Sequence[Mapping[str, Any]]) -> list[tuple[str, str]]:
    """Fields the skill may draft: observed, fixable by wording, never the legal name or the address."""
    return [
        (str(gap["channel"]), str(gap["item"]))
        for gap in gaps
        if gap["state"] == "DOING"
        and gap["item"] not in PROTECTED_ITEMS
        and (_spec(gap["channel"], gap["item"]) or {}).get("draftable") is True
    ]


def _fixes_data(
    state: Mapping[str, Any], told: Mapping[str, Mapping[str, Any]], connected: list[str], with_model: bool
) -> dict[str, Any]:
    facts = [
        {"key": key, "value": entry["value"], "ref": entry["ref"]} for key, entry in told.items() if _present(entry["value"])
    ][:20]
    targets = _candidates(state["gaps"])
    llm = None
    if with_model and targets and facts:
        evidence = [
            {"provenance": OWNER_SAID, "key": fact["key"], "value": fact["value"], "evidenceRef": fact["ref"]} for fact in facts
        ]
        text = llm_text(_FIX_INSTRUCTION + ", ".join(f"{channel}.{field}" for channel, field in targets), evidence)
        llm = {"text": text, "refs": [fact["ref"] for fact in facts]}
    return {"connected": connected, "facts": facts, "unavailable": [], "llm": llm}


def _fixes_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    reject_credentials(payload)
    if not payload.get("gaps"):
        return None
    options = common_options(payload)
    layers = pinned_layers(payload, L4_LAYER, options["domain"])
    requests = [
        request(
            "context.read",
            {"kinds": ["connections", "profile", "brand"]},
            "none",
            "what the owner has said and connected",
            False,
            "c",
        ),
        request(
            "credit.estimate",
            {"items": [{"componentId": "model.mid", "units": 1}]},
            "none",
            "cost of one drafting call",
            False,
            "e",
        ),
    ]
    ids = {str(entry["tool"]).split(".")[0]: str(entry["id"]) for entry in requests}
    state = {
        "op": PROPOSE_SETUP_FIXES,
        "phase": "observe",
        "step": 1,
        "ids": ids,
        "plan": [],
        "skipped": [],
        "layers": layers,
        **_fixes_state(payload, options),
    }
    return {"state": state, "tool_requests": requests}


def _gather_fixes(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> dict[str, Any]:
    context = result_data(results.get(str(state["ids"]["context"])))
    return _fixes_data(state, _owner_values(context.get("profile"), state["asOf"]), _connected(context.get("connections")), True)


def _drafts(
    parsed: Mapping[str, Any], targets: Sequence[tuple[str, str]], facts: Sequence[Mapping[str, Any]], language: str
) -> list[dict[str, Any]]:
    refs = [str(fact["ref"]) for fact in facts][:20]
    drafts: list[dict[str, Any]] = []
    raw = parsed.get("drafts")
    seen: set[tuple[str, str]] = set()
    for entry in raw if isinstance(raw, list) else []:
        if not isinstance(entry, Mapping):
            continue
        key = (str(entry.get("channel")), str(entry.get("field")))
        text = plain(entry.get("text", ""), 600)
        if key not in targets or key in seen or not text or not refs:
            continue
        seen.add(key)
        drafts.append(
            {
                "proposalKey": stable_key("draft", *key),
                "kind": "CONTENT",
                "title": f"{key[0]} {key[1]}".replace("_", " ").capitalize(),
                "body": text,
                "sourceRef": refs[0],
                "confidence": 0.5,
                "payload": {
                    "type": "SETUP_DRAFT_TEXT",
                    "target": {"channel": key[0], "field": key[1]},
                    "language": language,
                    "text": text,
                    "autoApply": False,
                    "fromFacts": refs,
                    "pasteOnly": True,
                },
            }
        )
    return drafts


def _assemble_fixes(state: dict[str, Any], data: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    operation = PROPOSE_SETUP_FIXES
    gaps, tasks, connected = state["gaps"], state["tasks"], data["connected"]
    limits: list[dict[str, Any]] = []
    unknown: list[dict[str, Any]] = []
    priority: list[dict[str, Any]] = []
    if model["status"] == "unavailable":
        limits.append(limitation("model_unavailable"))
        priority.append(item("model.unavailable"))
    proposals: list[dict[str, Any]] = []
    ask: dict[str, Any] | None = None
    skipped_gaps = 0
    for gap in gaps:
        spec = _spec(gap["channel"], gap["item"])
        if gap["state"] == "NOT_OBSERVED":
            skipped_gaps += 1
            continue
        if gap["item"] in PROTECTED_ITEMS and ask is None and (gap["disagrees"] or gap["state"] == "OWNER_NEEDED"):
            ask = item("consistency.ask", {"field": gap["item"]})
        if gap["state"] == "DOING" and gap["item"] not in PROTECTED_ITEMS and spec is not None and spec["draftable"]:
            continue
        try:
            proposals.append(
                account_gap_finding(
                    operation,
                    gap["channel"],
                    gap["item"],
                    "OWNER_NEEDED",
                    gap["refs"],
                    gap["at"],
                    task=str(spec["task"]) if spec else None,
                )
            )
        except SkillInputDenied:
            priority.append(item("gap.no_evidence", {"channel": gap["channel"], "item": gap["item"]}))
    if skipped_gaps:
        unknown.append(item("gaps.not_observed", {"count": skipped_gaps}))
    stamp = str(state["asOf"])
    channels = sorted(
        {str(gap["channel"]) for gap in gaps if gap["state"] != "NOT_OBSERVED"} | {task["channel"] for task in tasks},
        key=CHANNELS.index,
    )
    statuses = [
        {
            "channel": channel,
            "status": "READY" if channel in connected else "NOT_READY",
            "reason": None if channel in connected else "no_connection",
        }
        for channel in channels
    ]
    for channel in channels:
        if channel not in connected and stamp:
            proposals.append(
                account_gap_finding(
                    operation,
                    channel,
                    "connection",
                    "OWNER_NEEDED",
                    [f"context:connections:{channel}"],
                    stamp,
                    task="connect_channel",
                    provenance="INFERRED",
                )
            )
    for task in tasks:
        if stamp:
            proposals.append(
                account_gap_finding(
                    operation,
                    task["channel"],
                    task["code"],
                    "OWNER_NEEDED",
                    [f"checklist:{task['channel']}:{task['code']}"],
                    stamp,
                    task=task["code"],
                    provenance="INFERRED",
                )
            )
    targets = _candidates(gaps)
    parsed = model.get("json") if isinstance(model.get("json"), Mapping) else {}
    drafts = _drafts(parsed or {}, targets, data["facts"], str(state["language"])) if model["status"] == "ok" else []
    if targets and not data["facts"]:
        priority.append(item("drafts.no_facts"))
    elif targets and not drafts:
        priority.append(item("drafts.unavailable"))
    proposals = [*drafts, *proposals]
    ready = [entry for entry in statuses if entry["status"] == "READY"]
    status = "NOT_READY" if statuses and not ready else ("PARTIAL" if len(ready) < len(statuses) or limits else "COMPLETE")
    message = owner_message(
        unknown=[
            *priority,
            *unknown,
            *[
                item("channel.not_ready", {"channel": entry["channel"], "reason": "no_connection"})
                for entry in statuses
                if entry["status"] == "NOT_READY"
            ],
        ],
        ask=ask,
        next_step=item("drafts.review", {"count": len(drafts)}) if drafts else item("tasks.review", {"count": len(proposals)}),
        evidence_refs=list(dict.fromkeys(ref for gap in gaps for ref in gap["refs"]))[:20],
    )
    return new_draft(operation, status, limits, proposals, message, channels=statuses, ownerTasks=len(proposals) - len(drafts))


def propose_setup_fixes_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    return _fixes_start(payload, request)


def propose_setup_fixes_resume(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> NeedsTools | dict[str, Any]:
    return resume_flow(state, results, _gather_fixes, _assemble_fixes)


def propose_setup_fixes(payload: dict[str, Any]) -> dict[str, Any]:
    """The same proposals fed by the payload when no tool loop is offered: owner tasks and questions, no drafted text."""
    reject_credentials(payload)
    options = common_options(payload)
    state = {"op": PROPOSE_SETUP_FIXES, **_fixes_state(payload, options)}
    data = _fixes_data(
        state, _owner_values(payload.get("profile"), options["asOf"]), _connected(payload.get("connections")), False
    )
    return withhold_unchecked_text(_assemble_fixes(state, data, {"status": "skipped", "text": "", "json": None}))


OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, CHECK_ACCOUNT_HEALTH): check_account_health,
    (SKILL_ID, PROPOSE_SETUP_FIXES): propose_setup_fixes,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, CHECK_ACCOUNT_HEALTH): (check_account_health_start, check_account_health_resume),
    (SKILL_ID, PROPOSE_SETUP_FIXES): (propose_setup_fixes_start, propose_setup_fixes_resume),
}
