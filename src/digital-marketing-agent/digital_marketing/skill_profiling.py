"""Skill 0 (CUSTOMER_PROFILING): the first picture and its refresh, plus the one-question and goal-readiness guards on the existing operations."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §6 Skill 0 sections 2, 3, 5, 7 and 10 (SK-0-R001 to SK-0-R015)
# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §4 (SH-1 to SH-9)
# Constitutional basis: C-041, C-049, C-062, C-063, C-091

from __future__ import annotations

import copy
import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from runtime_contract.tool_loop import NeedsTools

from .employment import _load_json
from .operation import _packaged_induction_requirements, induction_turn, propose_goals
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
    model_summary,
    new_draft,
    pinned_layers,
    plain,
    plan_observations,
    read_observations,
    reject_credentials,
    require_provenance,
    result_data,
    resume_flow,
    scalar,
    source_notes,
    stable_key,
    standing_limitations,
    withhold_unchecked_text,
)
from .skills import SkillInputDenied

SKILL_ID = "CUSTOMER_PROFILING"
L4_LAYER = "skill_customer_profiling@1"
FIRST_PICTURE = "FIRST_PICTURE"
REFRESH_PICTURE = "REFRESH_PICTURE"
# The claims a buildable source can observe; every other owner claim is "not checkable" and stays out of the denominator.
CHECKABLE_TOPICS = {
    "posting_rhythm": "instagram.connected_media",
    "rating": "google.place_public",
    "opening_hours": "google.place_public",
    "site_contact_path": "site.audit",
}
STANDING_UNREADABLE = ("instagram.public_profile", "facebook.page_public", "search.local_results", "competitor.public")
LADDER = (
    {"rung": "confirmed_picture", "due": "first_session"},
    {"rung": "ninety_day_goal", "due": "end_of_first_session"},
    {"rung": "monthly_refresh", "due": "every_month"},
)
OWNER_SAID_WEIGHT = 0.5  # LD: an owner-said field counts half until the owner confirms it (record section 1.1)
_MONTH = re.compile(r"\d{4}-(0[1-9]|1[0-2])")
_MEASURE = re.compile(r"[a-z][a-z0-9_]{2,63}")
_INSTRUCTION = (
    "Return JSON only with a summary and a prediction. The summary is one short plain paragraph that names strengths, weaknesses, "
    "opportunities and threats from the evidence lines. The prediction has metric, low, high, unit, confidence, horizonDays and "
    "basis, where basis lists ref values from the evidence lines. Use only the evidence lines. If evidence is thin, say it is "
    "not enough information and give no prediction. Never promise results."
)
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, FIRST_PICTURE): {
        "FINDING": "EVIDENCED_FINDING",
        "PROFILE_LABEL": "EVIDENCED_PROFILE_LABEL",
        "PREDICTION": "PREDICTION_RANGE",
        "GOAL": "LADDER_GOAL",
    },
    (SKILL_ID, REFRESH_PICTURE): {
        "FINDING": "EVIDENCED_FINDING",
        "PROFILE_LABEL": "EVIDENCED_PROFILE_LABEL",
        "PREDICTION": "PREDICTION_RANGE",
        "GOAL": "LADDER_GOAL",
        "DIGEST": "MONTHLY_DIGEST",
    },
}


def _mandatory_refs(entries: Sequence[Any] = ()) -> list[str]:
    """The mandatory set: the one the entries flag themselves when they do, otherwise the packaged requirements marked ALWAYS."""
    flagged = [entry for entry in entries if isinstance(entry, Mapping) and "mandatory" in entry]
    if flagged:
        return sorted({str(entry.get("requirementRef", entry.get("ref"))) for entry in flagged if entry["mandatory"] is True})
    return sorted(
        str(entry["requirementRef"])
        for entry in _load_json("induction-requirements.v1.json")["requirements"]
        if entry["mandatoryRule"] == "ALWAYS"
    )


def _confirmed(entry: Mapping[str, Any]) -> bool:
    """Confirmed by the owner, or observed with an evidence reference and not disputed."""
    return entry.get("state") == "CONFIRMED" or (
        entry.get("provenance") == OBSERVED and bool(entry.get("evidenceRefs")) and not entry.get("disputed")
    )


def profile_measures(entries: Any) -> dict[str, Any]:
    """Profile completeness from item states by the section 1 formula: code, never the model, and always with its coverage."""
    listed = entries if isinstance(entries, list) else []
    latest: dict[str, Mapping[str, Any]] = {}
    for entry in listed:
        ref = entry.get("requirementRef", entry.get("ref")) if isinstance(entry, Mapping) else None
        if isinstance(ref, str):
            latest[ref] = entry
    mandatory = _mandatory_refs(listed)
    confirmed = said = 0
    open_refs: list[str] = []
    for ref in mandatory:
        entry = latest.get(ref)
        if entry is not None and _confirmed(entry):
            confirmed += 1
            continue
        open_refs.append(ref)
        if entry is not None and OWNER_SAID in {entry.get("provenance"), entry.get("state")}:
            said += 1
    total = len(mandatory)
    return {
        "mandatoryFields": total,
        "confirmedFields": confirmed,
        "ownerSaidFields": said,
        "completenessPercent": round((confirmed + OWNER_SAID_WEIGHT * said) / total * 100, 1) if total else None,
        "gateMet": total > 0 and confirmed == total,
        "openRefs": open_refs,
    }


def claim_verdict(topic: str, said_value: Any, facts: Sequence[Mapping[str, Any]]) -> str | None:
    """supported or contradicted when the observed facts can judge the claim, otherwise no verdict (launch default thresholds)."""
    by_key = {str(fact["key"]): fact.get("value") for fact in facts}
    if topic == "posting_rhythm":
        posts = by_key.get("posts_last_90d")
        words = str(said_value).lower()
        expected = (
            60 if ("daily" in words or "every day" in words) else 13 if "week" in words else 3 if "month" in words else None
        )
        if isinstance(posts, (int, float)) and not isinstance(posts, bool) and expected is not None:
            return "supported" if posts >= 0.7 * expected else "contradicted"
    if topic == "rating":
        observed = by_key.get("rating")
        match = re.search(r"\d+(?:\.\d+)?", str(said_value))
        if isinstance(observed, (int, float)) and not isinstance(observed, bool) and match is not None:
            return "supported" if abs(float(match.group()) - observed) <= 0.2 else "contradicted"
    return None


def claims_checked(said: Mapping[str, Mapping[str, Any]], observed: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Share of checkable owner claims that now carry an evidence verdict; a claim no buildable source can see is not counted."""
    checkable = [topic for topic in said if topic in CHECKABLE_TOPICS]
    verdicts: dict[str, str] = {}
    for topic in checkable:
        facts = [fact for fact in observed if fact["source"] == CHECKABLE_TOPICS[topic] and fact["question"] == topic]
        verdict = claim_verdict(topic, said[topic]["value"], facts) if facts else None
        if verdict is not None:
            verdicts[topic] = verdict
    return {
        "checkableClaims": len(checkable),
        "checkedClaims": len(verdicts),
        "notCheckableClaims": len(said) - len(checkable),
        "sharePercent": round(len(verdicts) / len(checkable) * 100, 1) if checkable else None,
        "verdicts": verdicts,
    }


def _owner_facts(facts: Any, as_of: str) -> tuple[dict[str, dict[str, Any]], list[dict[str, Any]], int]:
    """The owner's own words from `context.read` facts: kept as OWNER_SAID with the turn that carried them."""
    said: dict[str, dict[str, Any]] = {}
    labels: list[dict[str, Any]] = []
    undated = 0
    for fact in facts if isinstance(facts, list) else []:
        if not isinstance(fact, Mapping) or fact.get("provenance") != OWNER_SAID or not isinstance(fact.get("key"), str):
            continue
        key = plain(fact["key"], 64)
        at = plain(fact.get("observedAt") or fact.get("recordedAt") or as_of, 40)
        ref = plain(fact.get("evidenceRef") or fact.get("turnId") or fact.get("id") or "fact_" + key.replace("_", ""), 256)
        said[key] = {"value": scalar(fact.get("value")), "ref": ref, "at": at}
        if isinstance(fact.get("requirementRef"), str):
            if not at:
                undated += 1
                continue
            labels.append(
                {
                    "requirementRef": plain(fact["requirementRef"], 64),
                    "group": plain(fact.get("group", "Business"), 64) or "Business",
                    "title": plain(fact.get("value"), 160),
                    "ref": ref,
                    "at": at,
                }
            )
    return said, labels, undated


def _goal_spec(raw: Any) -> dict[str, Any] | None:
    if raw is None:
        return None
    if (
        not isinstance(raw, Mapping)
        or not isinstance(raw.get("measure"), str)
        or _MEASURE.fullmatch(raw["measure"]) is None
        or not isinstance(raw.get("target"), (int, float, str))
        or isinstance(raw.get("target"), bool)
    ):
        raise SkillInputDenied("DMA_GOAL_INPUT_INVALID")
    return {"measure": raw["measure"], "target": scalar(raw["target"]), "cadence": str(raw.get("cadence", "MONTHLY"))}


def _stage(operation: str, payload: Mapping[str, Any]) -> str:
    if operation == REFRESH_PICTURE:
        return "REFRESH"
    stage = payload.get("stage", "OPEN")
    if stage not in {"OPEN", "FINISH"}:
        raise SkillInputDenied("DMA_STAGE_INVALID")
    return str(stage)


def _picture_start(operation: str, payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    """Reads in one step, ledger first: what worked before, what the owner said, the cost of wording, and each named source."""
    reject_credentials(payload)
    observations = payload.get("observations")
    if not observations:
        return None
    options = common_options(payload)
    stage = _stage(operation, payload)
    layers = pinned_layers(payload, L4_LAYER, options["domain"])
    goal = _goal_spec(payload.get("goal"))
    requests = base_requests(request, ("facts", "profile", "goals"), SKILL_ID)
    observe_requests, plan, skipped = plan_observations(observations, request, "customer_profiling")
    ids = {str(entry["tool"]).split(".")[0]: str(entry["id"]) for entry in requests}
    requests.extend(observe_requests)
    state = {
        "op": operation,
        "phase": "observe",
        "step": 1,
        "stage": stage,
        "ids": ids,
        "plan": plan,
        "skipped": skipped,
        "layers": layers,
        "goal": goal,
        "month": plain(payload.get("month", ""), 7),
        **options,
    }
    return {"state": state, "tool_requests": requests}


def first_picture_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    return _picture_start(FIRST_PICTURE, payload, request)


def refresh_picture_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    return _picture_start(REFRESH_PICTURE, payload, request)


def _gather(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> dict[str, Any]:
    context = result_data(results.get(str(state["ids"]["context"])))
    said, labels, undated = _owner_facts(context.get("facts"), state["asOf"])
    observed, unavailable = read_observations(state["plan"], results)
    evidence = [
        *observed,
        *(
            {"provenance": OWNER_SAID, "key": topic, "value": entry["value"], "evidenceRef": entry["ref"]}
            for topic, entry in said.items()
        ),
    ]
    refs = [str(fact["observationId"]) for fact in observed if fact["observationId"]]
    refs.extend(entry["ref"] for entry in said.values())
    return {
        "said": said,
        "labels": labels[:10],
        "undated": undated,
        "observed": observed,
        "unavailable": unavailable,
        "ledger": ledger_view(results.get(str(state["ids"].get("ledger", "")))),
        "measures": profile_measures(context.get("profile")),
        "llm": {"text": llm_text(_INSTRUCTION, evidence), "refs": list(dict.fromkeys(refs))} if evidence else None,
    }


def _label(entry: Mapping[str, Any]) -> dict[str, Any]:
    proposal: dict[str, Any] = {
        "proposalKey": stable_key("label", entry["requirementRef"], entry["title"]),
        "kind": "PROFILE_LABEL",
        "title": entry["title"] or "Profile label",
        "body": None,
        "sourceRef": entry["ref"],
        "confidence": 0.9,
        "payload": {
            "type": "EVIDENCED_PROFILE_LABEL",
            "requirementRef": entry["requirementRef"],
            "group": entry["group"],
            "provenance": OWNER_SAID,
            "observedAt": entry["at"],
            "evidenceRefs": [entry["ref"]],
        },
    }
    require_provenance(proposal)
    return proposal


def _topic_pairs(
    operation: str, said: Mapping[str, Mapping[str, Any]], observed: Sequence[Mapping[str, Any]], claims: Mapping[str, Any]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The owner's claim and the observed fact side by side (both kept, neither overwrites the other) and the items that say so."""
    proposals: list[dict[str, Any]] = []
    items: list[dict[str, Any]] = []
    for topic, entry in said.items():
        related = [fact for fact in observed if fact["question"] == topic]
        if not related:
            continue
        verdict = claims["verdicts"].get(topic)
        shown = ", ".join(f"{fact['key']} {fact['value']}" for fact in related[:3])
        refs = [entry["ref"], *(str(fact["evidenceRef"]) for fact in related[:3])]
        proposals.append(
            finding(
                skill_id=SKILL_ID,
                operation=operation,
                key=f"claim|{topic}",
                title=f"{topic.replace('_', ' ').capitalize()}: said and observed",
                body=f"You said {plain(entry['value'], 120)}; the read shows {plain(shown, 160)}.",
                provenance=OBSERVED,
                observed_at=str(related[0]["observedAt"]),
                evidence_refs=refs,
                confidence=0.8,
                extra={
                    "detail": {
                        "kind": "claim_vs_evidence",
                        "topic": topic,
                        "verdict": verdict,
                        "said": {"value": entry["value"], "provenance": OWNER_SAID},
                        "observed": {"value": shown, "provenance": OBSERVED},
                    }
                },
            )
        )
        items.append(item("fact.said", {"topic": topic, "value": scalar(entry["value"])}, [entry["ref"]]))
        if verdict is not None:
            items.append(
                item(
                    "claim.gap" if verdict == "contradicted" else "claim.supported",
                    {"topic": topic},
                    [str(related[0]["evidenceRef"])],
                )
            )
    return proposals, items


def _ask(said: Mapping[str, Any], unavailable: Sequence[Mapping[str, Any]], measures: Mapping[str, Any]) -> dict[str, Any] | None:
    """Exactly one objective question, and never about a fact already observed or confirmed."""
    for entry in unavailable:
        if entry["status"] != "terms_blocked" and entry["question"] not in said:
            return item("topic.ask", {"topic": str(entry["question"])})
    if measures["openRefs"]:
        return item("induction.ask", {"requirementRef": str(measures["openRefs"][0]), "kind": "ask"})
    return None


def _goal(
    state: Mapping[str, Any], said: Mapping[str, Mapping[str, Any]], observed: Sequence[Mapping[str, Any]]
) -> dict[str, Any] | None:
    spec = state["goal"]
    measure = str(spec["measure"])
    if measure in said:
        value, provenance, as_of = said[measure]["value"], OWNER_SAID, said[measure]["at"] or state["asOf"]
    else:
        match = next((fact for fact in observed if fact["key"] == measure), None)
        if match is None:
            return None
        value, provenance, as_of = match["value"], OBSERVED, str(match["observedAt"])
    try:
        return ladder_goal(
            skill_id=SKILL_ID,
            measure=measure,
            baseline_value=value,
            baseline_provenance=provenance,
            as_of=as_of,
            source="OWNER_CONFIRMATION",
            ladder=LADDER,
            target=spec["target"],
            cadence=spec["cadence"],
        )
    except SkillInputDenied:
        return None


def _digest(rows: Sequence[Mapping[str, Any]], month: str) -> dict[str, Any]:
    return {
        "proposalKey": stable_key("digest", SKILL_ID, month),
        "kind": "DIGEST",
        "title": f"{month} what moved",
        "body": None,
        "payload": {
            "type": "MONTHLY_DIGEST",
            "month": month,
            "rows": [dict(row) for row in rows],
            "recommendation": "",
            "request": None,
            "goalChanges": [],
            "behindPace": [],
        },
    }


def _assemble(state: dict[str, Any], data: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    operation, stage = str(state["op"]), str(state["stage"])
    said, observed, measures = data["said"], data["observed"], data["measures"]
    limits, unknown = source_notes(data["unavailable"], state["skipped"])
    named = {str(entry["params"]["source"]) for entry in unknown if "params" in entry and "source" in entry["params"]}
    for source in STANDING_UNREADABLE:
        if source not in named:
            unknown.append(item("source.not_observable_yet", {"source": source, "gate": NOT_OBSERVABLE_SOURCES[source]}))
    limits = [*limits, *standing_limitations(STANDING_UNREADABLE)]
    # What the owner must not miss goes first: the owner message keeps only its first eight unknowns.
    priority: list[dict[str, Any]] = []
    if data["undated"]:
        priority.append(item("fact.undated", {"count": data["undated"]}))
    if model["status"] == "unavailable":
        limits.append(limitation("model_unavailable"))
        priority.append(item("model.unavailable"))
    claims = claims_checked(said, observed)

    proposals = [_label(entry) for entry in data["labels"]]
    for fact in observed:
        proposals.append(
            finding(
                skill_id=SKILL_ID,
                operation=operation,
                key=f"{fact['source']}|{fact['key']}|{fact['value']}",
                title=str(fact["key"]).replace("_", " ").capitalize(),
                body=None,
                provenance=OBSERVED,
                observed_at=str(fact["observedAt"]),
                evidence_refs=[str(fact["evidenceRef"])],
                confidence=0.8,
                extra={"detail": {"source": fact["source"], "key": fact["key"], "value": fact["value"]}},
            )
        )
    pairs, pair_items = _topic_pairs(operation, said, observed, claims)
    proposals.extend(pairs)
    allowed = [str(fact["evidenceRef"]) for fact in observed] + [
        str(fact["observationId"]) for fact in observed if fact["observationId"]
    ]
    allowed.extend(str(entry["ref"]) for entry in said.values())
    parsed = model.get("json") if isinstance(model.get("json"), Mapping) else {}
    summary = model_summary(model) if model["status"] == "ok" else ""
    if summary and observed:
        proposals.append(
            finding(
                skill_id=SKILL_ID,
                operation=operation,
                key="summary",
                title="Picture summary",
                body=summary,
                provenance="INFERRED",
                observed_at=str(observed[0]["observedAt"]),
                evidence_refs=allowed[:20],
                confidence=0.5,
                extra={"detail": {"kind": "picture_summary"}},
            )
        )
    predicted = (
        model_prediction(parsed.get("prediction"), allowed, SKILL_ID, operation, 90)
        if model["status"] == "ok" and parsed
        else None
    )
    wants_goal = state["goal"] is not None or stage == "FINISH"
    movement: list[dict[str, Any]] | None = None
    status = "PARTIAL" if limits else "COMPLETE"
    if operation == REFRESH_PICTURE:
        ledger = data["ledger"]
        if ledger["state"] == "ENOUGH":
            movement = ledger["movement"]
            if movement and _MONTH.fullmatch(state["month"]):
                proposals.append(_digest(movement, state["month"]))
        else:
            priority.append(item("not_enough_data", {"topic": "movement"}))
    if predicted is not None and (not wants_goal or measures["gateMet"]):
        proposals.append(predicted)
    if wants_goal and not measures["gateMet"]:
        status = "NOT_READY"
        priority.append(item("goal.not_ready", {"reason": "mandatory_unconfirmed", "confirmed": measures["confirmedFields"]}))
    elif wants_goal and state["goal"] is not None and not (operation == REFRESH_PICTURE and movement is None):
        goal = _goal(state, said, observed)
        if goal is None:
            priority.append(item("goal.baseline_missing"))
        elif predicted is None:
            priority.append(item("prediction.unavailable"))
        else:
            proposals.append(goal)
    refs = list(
        dict.fromkeys([*(str(fact["evidenceRef"]) for fact in observed), *(str(entry["ref"]) for entry in said.values())])
    )
    items = [*pair_items, *_unpaired(observed, said)]
    message = owner_message(
        observed=items,
        unknown=[*priority, *unknown],
        ask=_ask(said, data["unavailable"], measures),
        next_step=item("goal.review")
        if any(p["kind"] == "GOAL" for p in proposals)
        else item("findings.review", {"count": len(proposals)}),
        evidence_refs=refs,
    )
    return new_draft(
        operation,
        status,
        limits,
        proposals,
        message,
        profile={key: measures[key] for key in ("mandatoryFields", "confirmedFields", "ownerSaidFields", "completenessPercent")},
        claimsChecked=claims,
        pictureReady=bool(measures["gateMet"]) and stage != "OPEN",
        movementRows=None if movement is None else len(movement),
        score=None,
    )


def _unpaired(observed: Sequence[Mapping[str, Any]], said: Mapping[str, Any]) -> list[dict[str, Any]]:
    return [
        item(
            "fact.observed",
            {"topic": fact["question"], "key": fact["key"], "value": fact["value"], "source": fact["source"]},
            [str(fact["evidenceRef"])],
        )
        for fact in observed
        if fact["question"] not in said
    ]


def picture_resume(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> NeedsTools | dict[str, Any]:
    return resume_flow(state, results, _gather, _assemble)


def _offline_data(payload: Mapping[str, Any], options: Mapping[str, str]) -> dict[str, Any]:
    """The same inputs as the loop reads, fed by the payload: used when no tool loop is offered. Nothing is invented."""
    said, labels, undated = _owner_facts(payload.get("ownerFacts"), options["asOf"])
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
                "provenance": OBSERVED,
                "observedAt": plain(fact["observedAt"], 40),
                "evidenceRef": plain(fact["evidenceRef"], 256),
                "source": str(fact["source"]),
                "question": plain(fact.get("question", fact["key"]), 64),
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
    return {
        "said": said,
        "labels": labels[:10],
        "undated": undated,
        "observed": observed,
        "unavailable": unavailable,
        "ledger": ledger_view({"status": "OK", "data": payload.get("ledger") or {}}),
        "measures": profile_measures(payload.get("profile")),
    }


def _offline(operation: str, payload: dict[str, Any]) -> dict[str, Any]:
    reject_credentials(payload)
    options = common_options(payload)
    state: dict[str, Any] = {
        "op": operation,
        "stage": _stage(operation, payload),
        "skipped": [],
        "goal": _goal_spec(payload.get("goal")),
        "month": plain(payload.get("month", ""), 7),
        **options,
    }
    draft = _assemble(state, _offline_data(payload, options), {"status": "skipped", "text": "", "json": None})
    return withhold_unchecked_text(draft)


def first_picture(payload: dict[str, Any]) -> dict[str, Any]:
    return _offline(FIRST_PICTURE, payload)


def refresh_picture(payload: dict[str, Any]) -> dict[str, Any]:
    return _offline(REFRESH_PICTURE, payload)


def _observed_refs(payload: Mapping[str, Any]) -> set[str]:
    findings = payload.get("findings") or []
    refs = {str(entry["requirementRef"]) for entry in findings if isinstance(entry, Mapping) and "requirementRef" in entry}
    refs.update(
        str(entry.get("ref"))
        for entry in payload.get("requirements") or []
        if isinstance(entry, Mapping) and entry.get("state") == OBSERVED
    )
    return refs


def induction_turn_one_question(payload: dict[str, Any]) -> dict[str, Any]:
    """The existing turn, unchanged, unless it would ask about a fact already found or observed: then the next open one is asked."""
    result = induction_turn(copy.deepcopy(payload))
    question = result.get("nextQuestion")
    observed = _observed_refs(payload)
    if not isinstance(question, dict) or question.get("requirementRef") not in observed:
        return result
    adjusted = copy.deepcopy(payload)
    requirements = adjusted.get("requirements")
    if requirements is None:
        requirements = _packaged_induction_requirements(adjusted.get("engagementMode"))
    for requirement in requirements:
        if isinstance(requirement, dict) and requirement.get("ref") in observed:
            requirement["state"] = "CONFIRMED"
    adjusted["requirements"] = requirements
    second = induction_turn(adjusted)
    return {**second, "summaryState": result["summaryState"]}


def propose_goals_gated(payload: dict[str, Any]) -> dict[str, Any]:
    """Readiness gate G1 (amended 2026-12-10): no GOAL until every mandatory field is confirmed; otherwise the operation is as before."""
    requirements = payload.get("requirements")
    if requirements is None:
        return propose_goals(payload)
    measures = profile_measures(requirements)
    if measures["gateMet"]:
        return propose_goals(payload)
    ask = item("induction.ask", {"requirementRef": str(measures["openRefs"][0]), "kind": "ask"}) if measures["openRefs"] else None
    return {
        "kind": "GOAL_PROPOSALS",
        "status": "NOT_READY",
        "limitations": [limitation("mandatory_unconfirmed")],
        "proposals": [],
        "ownerMessage": owner_message(
            unknown=[item("goal.not_ready", {"reason": "mandatory_unconfirmed", "confirmed": measures["confirmedFields"]})],
            ask=ask,
        ),
        "profile": {
            key: measures[key] for key in ("mandatoryFields", "confirmedFields", "ownerSaidFields", "completenessPercent")
        },
        "sideEffects": [],
    }


OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "INDUCTION_TURN"): induction_turn_one_question,
    (SKILL_ID, "PROPOSE_GOALS"): propose_goals_gated,
    (SKILL_ID, FIRST_PICTURE): first_picture,
    (SKILL_ID, REFRESH_PICTURE): refresh_picture,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, FIRST_PICTURE): (first_picture_start, picture_resume),
    (SKILL_ID, REFRESH_PICTURE): (refresh_picture_start, picture_resume),
}
