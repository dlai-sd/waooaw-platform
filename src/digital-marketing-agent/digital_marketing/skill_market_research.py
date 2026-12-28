"""Skill 1 (MARKET_RESEARCH_AND_MATURITY): the maturity assessment and its refresh, with evidence rules, predictions and the readiness gates."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §6 Skill 1 sections 2, 3, 5, 7 and 10 (SK-1-R001 to SK-1-R015)
# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §4 (SH-1 to SH-8)
# Constitutional basis: C-041, C-049, C-062, C-063, C-091

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from decimal import Decimal
from typing import Any

from runtime_contract.tool_loop import NeedsTools

from .diagnosis import diagnose
from .employment import MATURITY_DIMENSIONS, MaturityAssessment, MaturityDimension, assess_maturity
from .owner_message import item, owner_message
from .skill_profiling import _owner_facts, claim_verdict
from .skill_shared_a import (
    INFERRED,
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
    standing_limitations,
    withhold_unchecked_text,
)
from .skill_support_d import make_proposal
from .skill_wave3_common import context_request, entries, result_body as wave3_result_body, stepped
from .skills import SkillInputDenied

SKILL_ID = "MARKET_RESEARCH_AND_MATURITY"
L4_LAYER = "skill_market_research_maturity@1"
ASSESS_MATURITY = "ASSESS_MATURITY"
REFRESH_MATURITY = "REFRESH_MATURITY"
DIAGNOSE = "DIAGNOSE_BOTTLENECK"
# Sources that are not observable yet: shown as limitations, never requested (SK-1-R002, SK-1-R010).
STANDING_UNREADABLE = (
    "instagram.public_profile",
    "facebook.page_public",
    "search.local_results",
    "competitor.public",
    "google.business_profile",
)
MAX_FIXES = 5
_INSTRUCTION = (
    "Return JSON only with dimensions, summary and fixes. dimensions is an object keyed by dimension id ("
    + ", ".join(MATURITY_DIMENSIONS)
    + ")."
    " For each dimension that has evidence give score from 1 to 10, confidence from 0 to 1 and refs, which lists ref values from the"
    " evidence lines. Leave out a dimension without evidence. summary is one short plain paragraph with strengths, weaknesses,"
    " opportunities, threats and the main cause of the biggest pain. fixes is a list, best first, of objects with dimensionId, text,"
    " whoActs (OWNER or AGENT) and lift, where lift has metric, low, high, unit, confidence, horizonDays and basis (ref values)."
    " Use only the evidence lines. Never invent a number and never promise results."
)
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, ASSESS_MATURITY): {"FINDING": "EVIDENCED_FINDING", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, REFRESH_MATURITY): {"FINDING": "EVIDENCED_FINDING", "PREDICTION": "PREDICTION_RANGE", "GOAL": "LADDER_GOAL"},
    (SKILL_ID, DIAGNOSE): {"FINDING": "EVIDENCED_FINDING"},
}


def has_public_target(payload: Mapping[str, Any]) -> bool:
    """Readiness gate "public data only": a handle, a link or a place named, or a connection, or a read already planned."""
    target = payload.get("target")
    named = isinstance(target, Mapping) and any(
        isinstance(target.get(key), str) and target[key].strip() for key in ("handle", "link", "place")
    )
    return bool(named or payload.get("connected") is True or payload.get("observations"))


def _dimension_inputs(raw: Any) -> dict[str, dict[str, Any]]:
    dims: dict[str, dict[str, Any]] = {}
    for entry in raw if isinstance(raw, list) else []:
        if not isinstance(entry, Mapping) or entry.get("dimensionId") not in MATURITY_DIMENSIONS:
            raise SkillInputDenied("DMA_MATURITY_DIMENSION_INVALID")
        score = entry.get("score")
        confidence = entry.get("confidence", 0.5)
        refs = entry.get("evidenceRefs", [])
        if (
            (score is not None and (isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 10))
            or isinstance(confidence, bool)
            or not isinstance(confidence, (int, float))
            or not 0 <= confidence <= 1
            or not isinstance(refs, list)
        ):
            raise SkillInputDenied("DMA_MATURITY_DIMENSION_INVALID")
        dims[str(entry["dimensionId"])] = {
            "score": score,
            "refs": [plain(ref, 256) for ref in refs if isinstance(ref, str) and ref.strip()][:20],
            "confidence": float(confidence),
            "stale": bool(entry.get("stale", False)),
            "at": plain(entry.get("observedAt", ""), 40),
            "provenance": INFERRED if entry.get("provenance") == INFERRED else OBSERVED,
        }
    return dims


def _benchmarks(raw: Any) -> tuple[list[dict[str, Any]], int]:
    """A benchmark line is kept only with its source and date and never from pooled data; otherwise it is dropped."""
    kept: list[dict[str, Any]] = []
    dropped = 0
    for entry in raw if isinstance(raw, list) else []:
        valid = (
            isinstance(entry, Mapping)
            and isinstance(entry.get("measure"), str)
            and isinstance(entry.get("source"), str)
            and bool(entry["source"].strip())
            and bool(str(entry.get("asOf", "")).strip())
            and entry.get("pooled") is not True
        )
        if valid:
            kept.append(
                {
                    "measure": plain(entry["measure"], 64),
                    "value": scalar(entry.get("value")),
                    "source": plain(entry["source"], 200),
                    "asOf": plain(entry["asOf"], 40),
                }
            )
        else:
            dropped += 1
    return kept[:5], dropped


def _inputs(payload: Mapping[str, Any]) -> dict[str, Any]:
    disputed = payload.get("disputedDimensions", [])
    views = payload.get("ownerViews", {})
    if (
        not isinstance(disputed, list)
        or not all(entry in MATURITY_DIMENSIONS for entry in disputed)
        or not isinstance(views, Mapping)
    ):
        raise SkillInputDenied("DMA_MATURITY_DIMENSION_INVALID")
    benchmarks, dropped = _benchmarks(payload.get("benchmarks"))
    return {
        "dims": _dimension_inputs(payload.get("dimensionInputs")),
        "disputed": sorted({str(entry) for entry in disputed}),
        "views": {str(key): plain(value, 300) for key, value in views.items() if key in MATURITY_DIMENSIONS},
        "benchmarks": benchmarks,
        "benchmarksDropped": dropped,
        "confirmed": payload.get("findingsConfirmed") is True,
        "proposeGoals": payload.get("proposeGoals") is True,
    }


def _start(operation: str, payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    reject_credentials(payload)
    observations = payload.get("observations")
    if not observations:
        return None
    options = common_options(payload)
    layers = pinned_layers(payload, L4_LAYER, options["domain"])
    inputs = _inputs(payload)
    requests = base_requests(request, ("facts", "profile", "goals"), SKILL_ID)
    observe_requests, plan, skipped = plan_observations(observations, request, "customer_profiling")
    ids = {str(entry["tool"]).split(".")[0]: str(entry["id"]) for entry in requests}
    requests.extend(observe_requests)
    state = {
        "op": operation,
        "phase": "observe",
        "step": 1,
        "stage": operation,
        "ids": ids,
        "plan": plan,
        "skipped": skipped,
        "layers": layers,
        "inputs": inputs,
        **options,
    }
    return {"state": state, "tool_requests": requests}


def assess_maturity_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    return _start(ASSESS_MATURITY, payload, request)


def refresh_maturity_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    return _start(REFRESH_MATURITY, payload, request)


def _gather(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> dict[str, Any]:
    context = result_data(results.get(str(state["ids"]["context"])))
    said, _, _ = _owner_facts(context.get("facts"), state["asOf"])
    observed, unavailable = read_observations(state["plan"], results)
    evidence = [
        *observed,
        *(
            {"provenance": OWNER_SAID, "key": topic, "value": entry["value"], "evidenceRef": entry["ref"]}
            for topic, entry in said.items()
        ),
    ]
    refs = [str(fact["observationId"]) for fact in observed if fact["observationId"]]
    refs.extend(str(entry["ref"]) for entry in said.values())
    return {
        "said": said,
        "observed": observed,
        "unavailable": unavailable,
        "ledger": ledger_view(results.get(str(state["ids"].get("ledger", "")))),
        "llm": {"text": llm_text(_INSTRUCTION, evidence), "refs": list(dict.fromkeys(refs))} if evidence else None,
    }


def _maturity(dims: Mapping[str, Mapping[str, Any]], disputed: Sequence[str]) -> MaturityAssessment:
    """The audit score is computed by code over the evidenced dimensions; equal weights, no band, no model number."""
    built: dict[str, MaturityDimension] = {}
    for dimension_id in MATURITY_DIMENSIONS:
        value = dims.get(dimension_id)
        built[dimension_id] = MaturityDimension(
            dimension_id=dimension_id,
            score=value["score"] if value else None,
            evidence_refs=tuple(value["refs"]) if value else (),
            confidence=Decimal(str(value["confidence"])) if value else Decimal(0),
            limitations=(),
            disputed=dimension_id in disputed,
            stale=bool(value and value.get("stale")),
        )
    return assess_maturity(built)


def _model_dimensions(parsed: Mapping[str, Any], allowed: Sequence[str]) -> dict[str, dict[str, Any]]:
    """Scores the model proposes are kept only for a known dimension, an integer from 1 to 10 and refs this read produced."""
    raw = parsed.get("dimensions")
    dims: dict[str, dict[str, Any]] = {}
    entries = list(raw.items()) if isinstance(raw, Mapping) else []
    for dimension_id, value in entries:
        if dimension_id not in MATURITY_DIMENSIONS or not isinstance(value, Mapping):
            continue
        score, confidence = value.get("score"), value.get("confidence", 0.5)
        refs = (
            [str(ref) for ref in value.get("refs", []) if isinstance(ref, str) and ref in allowed]
            if isinstance(value.get("refs"), list)
            else []
        )
        if (
            isinstance(score, bool)
            or not isinstance(score, int)
            or not 1 <= score <= 10
            or isinstance(confidence, bool)
            or not isinstance(confidence, (int, float))
            or not 0 <= confidence <= 1
            or not refs
        ):
            continue
        dims[str(dimension_id)] = {
            "score": score,
            "refs": refs[:20],
            "confidence": float(confidence),
            "stale": False,
            "at": "",
            "provenance": INFERRED,
        }
    return dims


def _dimension_finding(
    operation: str, dimension_id: str, value: Mapping[str, Any], stamp: str, disputed: bool, view: str | None
) -> dict[str, Any] | None:
    refs = list(value["refs"])
    observed_at = value["at"] or stamp
    if not refs or not observed_at:
        return None
    limitations = [code for code, flag in (("disputed", disputed), ("stale", bool(value["stale"]))) if flag]
    extra: dict[str, Any] = {
        "dimensionId": dimension_id,
        "score": value["score"],
        "confidence": value["confidence"],
        "limitations": limitations,
    }
    if disputed:
        extra["disputed"] = True
        if view:
            extra["ownerView"] = view
    return finding(
        skill_id=SKILL_ID,
        operation=operation,
        key=f"dimension|{dimension_id}",
        title=dimension_id.replace("_", " ").capitalize(),
        body=None,
        provenance=str(value["provenance"]),
        observed_at=observed_at,
        evidence_refs=refs,
        confidence=float(value["confidence"]),
        payload_type="MATURITY_DIMENSION_FINDING",
        extra=extra,
    )


def _fixes(
    operation: str, parsed: Mapping[str, Any], dims: Mapping[str, Mapping[str, Any]], allowed: Sequence[str], stamp: str
) -> tuple[list[tuple[dict[str, Any], dict[str, Any]]], bool]:
    """Each ranked fix is preceded by its own PREDICTION; a fix whose lift is not a range resting on evidence is dropped."""
    pairs: list[tuple[float, int, dict[str, Any], dict[str, Any]]] = []
    dropped = False
    raw = parsed.get("fixes")
    for index, entry in enumerate(raw[:MAX_FIXES] if isinstance(raw, list) else []):
        if not isinstance(entry, Mapping) or entry.get("dimensionId") not in dims or not stamp:
            dropped = True
            continue
        dimension_id = str(entry["dimensionId"])
        refs = list(dims[dimension_id]["refs"])
        lift = model_prediction(entry.get("lift"), [*allowed, *refs], SKILL_ID, operation, 90, {"dimensionId": dimension_id})
        text = plain(entry.get("text", ""), 300)
        if lift is None or not refs or not text:
            dropped = True
            continue
        who = "OWNER" if entry.get("whoActs") == "OWNER" else "AGENT"
        middle = (float(lift["payload"]["low"]) + float(lift["payload"]["high"])) / 2
        fix = finding(
            skill_id=SKILL_ID,
            operation=operation,
            key=f"fix|{dimension_id}",
            title=f"{dimension_id.replace('_', ' ').capitalize()} fix",
            body=text,
            provenance=INFERRED,
            observed_at=stamp,
            evidence_refs=refs,
            confidence=0.5,
            extra={"detail": {"kind": "ranked_fix", "dimensionId": dimension_id, "whoActs": who}},
        )
        pairs.append((-middle, index, lift, fix))
    ranked: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for rank, (_, _, lift, fix) in enumerate(sorted(pairs, key=lambda pair: (pair[0], pair[1])), 1):
        fix["payload"]["rank"] = rank
        ranked.append((lift, fix))
    return ranked, dropped


def _assemble(state: dict[str, Any], data: dict[str, Any], model: dict[str, Any]) -> dict[str, Any]:
    operation = str(state["op"])
    inputs = state["inputs"]
    observed, said = data["observed"], data["said"]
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

    stamp = str(observed[0]["observedAt"]) if observed else str(state["asOf"])
    allowed = [str(fact["evidenceRef"]) for fact in observed] + [
        str(fact["observationId"]) for fact in observed if fact["observationId"]
    ]
    allowed.extend(str(entry["ref"]) for entry in said.values())
    for value in inputs["dims"].values():
        allowed.extend(value["refs"])
    parsed = model.get("json") if isinstance(model.get("json"), Mapping) else {}
    dims = {**inputs["dims"], **_model_dimensions(parsed or {}, allowed)}
    disputed = list(inputs["disputed"])
    assessment = _maturity(dims, disputed)
    published = assessment.state == "PUBLISHED"

    proposals: list[dict[str, Any]] = []
    for dimension_id in MATURITY_DIMENSIONS:
        if dimension_id in dims:
            proposal = _dimension_finding(
                operation, dimension_id, dims[dimension_id], stamp, dimension_id in disputed, inputs["views"].get(dimension_id)
            )
            if proposal is not None:
                proposals.append(proposal)
    for benchmark in inputs["benchmarks"]:
        proposals.append(
            finding(
                skill_id=SKILL_ID,
                operation=operation,
                key=f"benchmark|{benchmark['measure']}|{benchmark['source']}",
                title=f"Benchmark {benchmark['measure']}".replace("_", " "),
                body=None,
                provenance=OBSERVED,
                observed_at=benchmark["asOf"],
                evidence_refs=[benchmark["source"]],
                confidence=0.6,
                extra={"detail": {"kind": "benchmark", **benchmark}},
            )
        )
    if not inputs["benchmarks"]:
        unknown.append(item("benchmark.none"))
    for topic, entry in said.items():
        related = [fact for fact in observed if fact["question"] == topic]
        if related and stamp:
            shown = ", ".join(f"{fact['key']} {fact['value']}" for fact in related[:3])
            proposals.append(
                finding(
                    skill_id=SKILL_ID,
                    operation=operation,
                    key=f"claim|{topic}",
                    title=f"{topic.replace('_', ' ').capitalize()}: said and observed",
                    body=f"You said {plain(entry['value'], 120)}; the read shows {plain(shown, 160)}.",
                    provenance=OBSERVED,
                    observed_at=str(related[0]["observedAt"]),
                    evidence_refs=[str(entry["ref"]), *(str(fact["evidenceRef"]) for fact in related[:3])],
                    confidence=0.8,
                    extra={
                        "detail": {
                            "kind": "claim_vs_evidence",
                            "topic": topic,
                            "verdict": claim_verdict(topic, entry["value"], related),
                            "said": {"value": entry["value"], "provenance": OWNER_SAID},
                            "observed": {"value": shown, "provenance": OBSERVED},
                        }
                    },
                )
            )
    summary = plain(parsed.get("summary", ""), 900) if model["status"] == "ok" and parsed else ""
    if summary and allowed and stamp:
        proposals.append(
            finding(
                skill_id=SKILL_ID,
                operation=operation,
                key="summary",
                title="Scorecard summary",
                body=summary,
                provenance=INFERRED,
                observed_at=stamp,
                evidence_refs=list(dict.fromkeys(allowed))[:20],
                confidence=0.5,
                extra={"detail": {"kind": "scorecard_summary"}},
            )
        )
    ranked, dropped = _fixes(operation, parsed or {}, dims, allowed, stamp) if model["status"] == "ok" else ([], False)
    predictions: dict[str, dict[str, Any]] = {}
    for lift, fix in ranked:
        proposals.extend([lift, fix])
        predictions[str(fix["payload"]["detail"]["dimensionId"])] = lift
    if dropped:
        priority.append(item("prediction.unavailable"))

    status = "PARTIAL" if limits else "COMPLETE"
    movement_rows: int | None = None
    if operation == REFRESH_MATURITY:
        ledger = data["ledger"]
        if ledger["state"] == "ENOUGH":
            movement_rows = len(ledger["movement"])
        else:
            priority.append(item("not_enough_data", {"topic": "movement"}))
        if inputs["proposeGoals"] and not inputs["confirmed"]:
            status = "NOT_READY"
            priority.append(item("goal.not_ready", {"reason": "findings_unconfirmed"}))
        elif inputs["proposeGoals"] and ledger["state"] == "ENOUGH":
            weakest = sorted(
                (dimension_id for dimension_id in MATURITY_DIMENSIONS if dimension_id not in assessment.missing_dimensions),
                key=lambda dimension_id: (dims[dimension_id]["score"], MATURITY_DIMENSIONS.index(dimension_id)),
            )[:2]
            for dimension_id in weakest:
                if predictions.get(dimension_id) is None:
                    priority.append(item("prediction.unavailable"))
                    continue
                score = int(dims[dimension_id]["score"])
                proposals.append(
                    ladder_goal(
                        skill_id=SKILL_ID,
                        measure=f"{dimension_id.lower()}_score",
                        baseline_value=score,
                        baseline_provenance=OBSERVED,
                        as_of=stamp,
                        source="MATURITY_ASSESSMENT",
                        ladder=({"rung": "up_two_points", "due": "quarter_1"},),
                        target=min(10, score + 2),
                        cadence="QUARTERLY",
                        baseline_extra={"evidenceCoverage": assessment.evidence_coverage},
                    )
                )

    if published:
        maturity_item = item(
            "maturity.published", {"score": str(assessment.audit_score), "coverage": assessment.evidence_coverage}
        )
    else:
        maturity_item = item("maturity.in_progress", {"coverage": assessment.evidence_coverage})
    unknown_items = [maturity_item, *priority, *unknown]
    observed_items = [
        item(
            "dimension.scored",
            {"dimension": dimension_id.lower(), "score": dims[dimension_id]["score"]},
            dims[dimension_id]["refs"][:3],
        )
        for dimension_id in MATURITY_DIMENSIONS
        if dimension_id in dims and dimension_id not in assessment.missing_dimensions
    ][:6]
    message = owner_message(
        observed=observed_items,
        unknown=unknown_items,
        next_step=item("findings.review", {"count": len(proposals)}) if proposals else item("findings.none"),
        evidence_refs=list(dict.fromkeys(allowed))[:20],
    )
    return new_draft(
        operation,
        status,
        limits,
        proposals,
        message,
        maturity={
            "state": "PUBLISHED" if published else "IN_PROGRESS",
            "auditScore": str(assessment.audit_score) if assessment.audit_score is not None else None,
            "displayLevel": assessment.display_level,
            "evidenceCoverage": assessment.evidence_coverage,
            "missingDimensions": list(assessment.missing_dimensions),
        },
        benchmarks={"kept": len(inputs["benchmarks"]), "dropped": inputs["benchmarksDropped"]},
        competitorComparison=None,
        movementRows=movement_rows,
    )


def maturity_resume(state: dict[str, Any], results: Mapping[str, dict[str, Any]]) -> NeedsTools | dict[str, Any]:
    return resume_flow(state, results, _gather, _assemble)


def _not_ready_without_target(operation: str) -> dict[str, Any]:
    return {
        "kind": operation,
        "status": "NOT_READY",
        "limitations": [limitation("no_public_target")],
        "proposals": [],
        "ownerMessage": owner_message(
            unknown=[item("maturity.not_ready", {"reason": "no_public_target"})],
            ask=item("target.ask", {"kind": "handle"}),
        ),
        "maturity": None,
        "sideEffects": [],
    }


def _offline(operation: str, payload: dict[str, Any]) -> dict[str, Any]:
    """The same assessment fed by the payload when no tool loop is offered; with no public target named it is not ready."""
    reject_credentials(payload)
    if not has_public_target(payload):
        return _not_ready_without_target(operation)
    options = common_options(payload)
    said, _, _ = _owner_facts(payload.get("ownerFacts"), options["asOf"])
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
    state = {"op": operation, "skipped": [], "inputs": _inputs(payload), **options}
    data = {
        "said": said,
        "observed": observed,
        "unavailable": unavailable,
        "ledger": ledger_view({"status": "OK", "data": payload.get("ledger") or {}}),
    }
    draft = _assemble(state, data, {"status": "skipped", "text": "", "json": None})
    return withhold_unchecked_text(draft)


def assess_maturity_offline(payload: dict[str, Any]) -> dict[str, Any]:
    return _offline(ASSESS_MATURITY, payload)


def refresh_maturity_offline(payload: dict[str, Any]) -> dict[str, Any]:
    return _offline(REFRESH_MATURITY, payload)


def _validate_diagnosis(payload: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in payload.items() if key in {"asOf", "toolResults"}}


def _plan_diagnosis(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]]
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    requests = [context_request(request, ["facts"])]
    return requests, {"context": requests[0]["id"]}


def _finish_diagnosis(payload: dict[str, Any], res: Mapping[str, Any]) -> dict[str, Any]:
    """The diagnosis: deterministic, no model, from figures the owner stated or the platform observed. One evidenced finding per ranked cause that has facts to cite;
    whether acquisition work may be recommended is stated in the result's limitations and in each finding's detail. An unknown figure is left unknown: with no facts to
    cite there is no finding and no ranking, only the plain statement of what is missing."""
    facts = entries(res.get("context"), "facts")
    finding = diagnose(facts)
    acquisition = finding["acquisition"]
    as_of = str(payload.get("asOf", ""))
    by_id = {str(entry.get("id")): entry for entry in facts}
    proposals: list[dict[str, Any]] = []
    for entry in finding["ranking"]:
        refs = [ref for ref in entry["evidence"] if ref]
        if not refs:
            continue
        observed = {str(by_id.get(ref, {}).get("provenance", "")) for ref in refs}
        proposals.append(
            make_proposal(
                "FINDING",
                (SKILL_ID, DIAGNOSE, as_of, str(entry["rank"]), entry["code"]),
                "Where you are held back" if entry["cause"] != "CAPACITY" else "You are full: more enquiries would not help yet",
                "Each cause cites the figures you gave. A figure you have not given stays unknown; nothing here is invented.",
                {
                    "type": "EVIDENCED_FINDING",
                    "provenance": "OBSERVED" if observed == {"OBSERVED"} else "OWNER_SAID",
                    "observedAt": max((str(by_id.get(ref, {}).get("observedAt", "")) for ref in refs), default="")
                    or as_of
                    or "unknown",
                    "evidenceRefs": refs[:20],
                    "skillId": SKILL_ID,
                    "operation": DIAGNOSE,
                    "rank": entry["rank"],
                    "limitation": entry["code"].lower()[:64],
                    "detail": {"cause": entry["cause"], "figures": entry["figures"], "acquisition": acquisition},
                },
            )
        )
    limitations = [*finding["limitations"], f"acquisition_{acquisition['verdict'].lower()}"]
    limitations.extend(code.lower() for code in finding["unknown"])
    unknown = [item("nei.not_enough_data")] if finding["unknown"] else []
    message = owner_message(
        observed=[
            item("report.ready", {"rows": len(proposals), "measured": 0 if finding["unknown"] else 1, "period": "diagnosis"})
        ]
        if proposals
        else [],
        unknown=unknown,
        next_step=item("report.read"),
        evidence_refs=[ref for entry in proposals for ref in entry["payload"]["evidenceRefs"]],
    )
    return wave3_result_body("DIAGNOSIS", "COMPLETE" if not finding["unknown"] else "PARTIAL", proposals, limitations, message)


_DIAGNOSE_OP, _DIAGNOSE_STEPS = stepped(DIAGNOSE, _validate_diagnosis, _plan_diagnosis, _finish_diagnosis)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, DIAGNOSE): _DIAGNOSE_OP,
    (SKILL_ID, ASSESS_MATURITY): assess_maturity_offline,
    (SKILL_ID, REFRESH_MATURITY): refresh_maturity_offline,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, DIAGNOSE): _DIAGNOSE_STEPS,
    (SKILL_ID, ASSESS_MATURITY): (assess_maturity_start, maturity_resume),
    (SKILL_ID, REFRESH_MATURITY): (refresh_maturity_start, maturity_resume),
}
