"""Skill 12, conversion optimisation: the changes that make a visit more likely to become an enquiry, and a test only when the owner's
own traffic can settle it. Without enough visits the changes are labelled directional and nothing is tested."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §4 Skill 12 (SK-12-R001 to SK-12-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R084 to WC218-R098
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_shared_e import credit_units_request, lesson_proposals, with_message_unknown
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_request,
    entries,
    finding_proposal,
    is_number,
    ledger_ready,
    ledger_request,
    model_info,
    result_body,
)
from .skill_wave4f_common import (
    ask_unless_known,
    brand_rules,
    build_index,
    checked_message,
    fact_keys,
    gate_result,
    owner_numbers,
)
from .skill_wave5d_common import (
    SITE_SOURCE,
    Built,
    Flow,
    choose_tier,
    clean_payload,
    declined_request,
    gate_common,
    make_flow,
    observe_request,
    observed_evidence,
    owner_fact,
    parsed_model,
    prediction_before,
    read_source,
    required_sample_per_variant,
    screened,
    sentences_of,
    source_gaps,
    text_code,
)

SKILL_ID = "CONVERSION_OPTIMISATION"
SKILL_VERSION = "1.0.0"
L4_LAYER = "skill_conversion_optimisation@1"
ASSESS = "ASSESS_CONVERSION_PATH"
TEST = "PROPOSE_CONVERSION_TEST"
PHASES = {ASSESS: ("O", "I", "E", "S", "A", "M"), TEST: ("I", "E", "S", "A")}
_TOOLS = {
    "context.read": True,
    "ledger.read": False,
    "observe.read": False,
    "llm.complete": True,
    "credit.estimate": True,
    "policy.check": False,
}
# Tool name -> required, per operation (SK-12-R001): exactly the six tools of the pack; no analytics, no write and no send tool.
DECLARED: dict[str, dict[str, bool]] = {ASSESS: {**_TOOLS, "ledger.read": True}, TEST: dict(_TOOLS)}
ACCESS = ("website_edit_access", "website_edit_access")
HORIZON_DAYS = 28
# The test period is the forecast window; one control and one variant share the forecast visits.
VARIANTS = 2
METRICS = ("enquiries_reported", "click_to_call_reported")
UNITS = frozenset({"enquiries", "calls", "count", "percent"})
CHANGE_ELEMENTS = (
    "contact_path",
    "call_button",
    "headline",
    "button_text",
    "form_length",
    "layout",
    "page_speed",
    "mobile_layout",
)
TEST_ELEMENTS = ("headline", "button_text", "form_length", "layout")
NO_TEST = "NO_TEST_NOT_ENOUGH_TRAFFIC"
MAXIMUM_CHANGES = 6
STANDING_UNKNOWN = ("nei.visitor_paths_not_observable", "nei.conversion_rate_not_observable")


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        return clean_payload(payload, operation, L4_LAYER, "DMA_CONVERSION")

    return validate


def _tier(operation: str) -> Callable[[dict[str, Any]], str]:
    """Ranking changes by likely effect is a recommendation the owner acts on; writing a variant is drafting, never frontier work."""

    def tier(clean: dict[str, Any]) -> str:
        return choose_tier("infer", operation == ASSESS, clean.get("frontier"))

    return tier


def _reads(
    operation: str,
) -> Callable[[dict[str, Any], Callable[..., dict[str, Any]]], tuple[list[dict[str, Any]], dict[str, str]]]:
    def reads(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
        units = {f"model.{_tier(operation)(payload)}": 1, "observation.read.site_audit": 1 if payload["siteRef"] else 0}
        requests = [
            ledger_request(request, SKILL_ID, operation == ASSESS),
            context_request(request, ["facts", "profile", "brand"]),
            credit_units_request(request, units),
        ]
        ids = {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}
        if payload["siteRef"]:
            requests.append(observe_request(request, SITE_SOURCE, "url", payload["siteRef"], "contact_path_facts", "os"))
            ids["site"] = requests[-1]["id"]
        return requests, ids

    return reads


# ------------------------------------------------------------------------------------------------ the traffic rule
def _figure(res: Results, key: str) -> float | None:
    entry = owner_fact(res, key)
    value = entry.get("value") if entry else None
    return float(value) if isinstance(value, (int, float)) and is_number(value) and value >= 0 else None


def traffic_state(res: Results) -> dict[str, Any]:
    """Whether the owner's own figures let a test run: the required sample per variant (worked out from her baseline rate and the
    smallest lift worth acting on) against the visits forecast within 28 days. Nothing here is a fixed visit count."""
    rate, lift = _figure(res, "baseline_conversion_rate"), _figure(res, "smallest_worthwhile_lift")
    visits = _figure(res, "visits_forecast_28d")
    required = required_sample_per_variant(rate / 100, lift / 100) if rate is not None and lift is not None else None
    reason = (
        "baseline_unknown" if rate is None else "lift_unknown" if lift is None else "figures_invalid" if required is None
        else "forecast_short" if visits is None or visits // VARIANTS < required else ""
    )  # fmt: skip
    return {
        "canTest": reason == "",
        "reason": reason,
        "requiredPerVariant": required,
        "forecastVisits": None if visits is None else int(visits),
    }


def _gate(operation: str) -> Callable[[dict[str, Any], Results], dict[str, Any] | None]:
    kind = "CONVERSION_PATH_ASSESSMENT" if operation == ASSESS else "CONVERSION_TEST_PROPOSAL"

    def gate(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
        declined = declined_request(kind, payload.get("ownerRequest"), text_code)
        if declined is not None:
            return declined
        done = gate_common(kind, res, [ACCESS])
        if done is not None or operation == ASSESS:
            return done
        if _figure(res, "visits_forecast_28d") is None:
            # An unknown traffic figure is a refusal of the test as well as an unmet gate item (SK-12-R009, SK-12-R012).
            missing = gate_result(kind, "traffic_fact_missing", item("ask.visits_forecast_28d"), fact_keys(res.get("context")))
            with_message_unknown(missing, item("no_test_not_enough_traffic"))
            return missing
        return None

    return gate


def _frontier_limit(payload: dict[str, Any], operation: str) -> list[str]:
    """A requested frontier call that the step or the monthly ceiling did not allow is stated, never silent."""
    frontier = payload.get("frontier")
    requested = isinstance(frontier, Mapping) and frontier.get("requested") is True
    return ["frontier_declined"] if requested and _tier(operation)(payload) != "frontier" else []


def _model_text(operation: str) -> Callable[[dict[str, Any], Results], str]:
    def text(payload: dict[str, Any], res: Results) -> str:
        return f"operation={operation}"

    return text


# ------------------------------------------------------------------------------------------------ one reversible change
def _change(raw: Any, context: Mapping[str, Any], number: int, level: str) -> tuple[list[dict[str, Any]], dict[str, str] | None]:
    """One change with its PREDICTION placed before it. It needs `before` (a site audit fact) and a `rollback`, or it is refused."""
    if not isinstance(raw, Mapping):
        return [], {"code": "change_invalid"}
    element, target, after = raw.get("element"), clean_text(raw.get("target"), 120), clean_text(raw.get("after"), 300)
    raw_before = raw.get("before")
    before: Mapping[str, Any] = raw_before if isinstance(raw_before, Mapping) else {}
    before_text, before_id = clean_text(before.get("text"), 300), before.get("evidenceId")
    rollback = clean_text(raw.get("rollback"), 300)
    if element not in CHANGE_ELEMENTS or not target or not after:
        return [], {"code": "change_invalid"}
    if not before_text or not isinstance(before_id, str) or before_id not in context["site"]["evidence"] or not rollback:
        return [], {"code": "not_reversible"}
    cited = cite(context["index"], raw.get("evidenceIds"))
    if cited is None:
        return [], {"code": "evidence_missing"}
    evidence = cited if before_id in {entry["id"] for entry in cited} else [context["index"][before_id], *cited]
    code = screened([target, after], context, raw.get("language"))
    if code:
        return [], {"code": code}
    prediction = prediction_before(
        raw.get("prediction"), context["index"], METRICS, UNITS, HORIZON_DAYS, SKILL_ID, context["operation"], frozenset(), target
    )
    if prediction is None:
        return [], {"code": "prediction_missing"}
    body = prediction["payload"]
    rank = raw.get("rank") if isinstance(raw.get("rank"), int) and not isinstance(raw.get("rank"), bool) else number
    finding = finding_proposal(
        "CONVERSION_FINDING", f"Change {number}", after, "CHANGE", SKILL_ID, str(element), target,
        element=element, target=target, before={"text": before_text, "evidenceId": before_id}, after=after, reversible=True,
        rollback=rollback, evidenceLevel=level, rank=rank, evidence=evidence, approval="OWNER_APPROVAL_REQUIRED",
        applyBy="OWNER_BY_HAND", limitations=["executor_not_built"],
        expectedRange={"metric": body["metric"], "low": body["low"], "high": body["high"], "unit": body["unit"],
                       "horizonDays": body["horizonDays"], "confidence": body["confidence"]},
        **context["modelFields"],
    )  # fmt: skip
    return [prediction, finding], None


def _context(operation: str, payload: dict[str, Any], res: Results) -> dict[str, Any]:
    site = read_source(res.get("site"))
    return {
        "operation": operation,
        "index": build_index(res, ("facts", "profile", "brand"), observed=observed_evidence(site)),
        "site": site,
        "rules": brand_rules(res.get("context")),
        "owned": owner_numbers(entries(res.get("context"), "facts")),
        "language": payload["language"],
        "modelFields": {"modelUsed": model_info(res.get("model"))["modelUsed"]},
    }


def _changes(
    parsed: Mapping[str, Any], context: Mapping[str, Any], level: str
) -> tuple[list[dict[str, Any]], list[dict[str, str]], int]:
    raw = parsed.get("changes")
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    made = 0
    for number, entry in enumerate(raw[:MAXIMUM_CHANGES] if isinstance(raw, list) else [], 1):
        items, why = _change(entry, context, number, level)
        proposals.extend(items)
        made += 1 if items else 0
        if why is not None:
            withheld.append(why)
    return proposals, withheld, made


def _message(
    payload: dict[str, Any],
    res: Results,
    context: Mapping[str, Any],
    made: int,
    proposals: list[dict[str, Any]],
    extra: list[dict[str, Any]],
) -> dict[str, Any]:
    known = fact_keys(res.get("context"))
    site = context["site"]
    unknown = [*extra, *[item(code) for code in STANDING_UNKNOWN]]
    if not ledger_ready(res.get("ledger")):
        unknown.insert(0, item("nei.not_enough_data"))
        unknown.append(item("nei.no_winner_called"))
    if payload["siteRef"] and not site["ok"]:
        unknown.insert(0, item("source.unavailable", {"source": SITE_SOURCE, "status": str(site["status"])}))
    unknown.extend(source_gaps(payload["skippedSources"])[:1])
    refs = [
        entry["id"]
        for proposal in proposals
        if proposal["kind"] == "FINDING"
        for entry in proposal["payload"].get("evidence", [])
    ]
    site_refs = list(site["evidence"])[:6]
    observed = [item("site.audit_read", {"count": len(site["facts"])}, site_refs)] if site_refs else []
    if made:
        observed.append(item("changes.ready", {"count": made}, refs[:3]))
    return checked_message(
        known,
        observed=observed,
        unknown=unknown[:8],
        ask=ask_unless_known(known, "weekly_enquiries"),
        next_step=item("changes.approve_first") if made else item("changes.add_evidence"),
        options=[item("option.approve"), item("option.change"), item("option.skip")] if made else [],
        evidence_refs=[*refs, *site_refs],
    )


# ------------------------------------------------------------------------------------------------ ASSESS_CONVERSION_PATH
def _build_assess(payload: dict[str, Any], res: Results) -> Built:
    kind = "CONVERSION_PATH_ASSESSMENT"
    parsed, failed = parsed_model(kind, res)
    if failed is not None or parsed is None:
        return failed or {}, []
    context = _context(ASSESS, payload, res)
    proposals, withheld, made = _changes(parsed, context, "DIRECTIONAL_NOT_TESTED")
    ready = ledger_ready(res.get("ledger"))
    if not ready:
        proposals.append(
            finding_proposal(
                "CONVERSION_FINDING",
                "Not enough data",
                "The ledger holds too little to call a winner.",
                "NOT_ENOUGH_DATA",
                SKILL_ID,
                limitations=["ledger_thin"],
            )
        )
    lessons, lesson_withheld = lesson_proposals(parsed, res, SKILL_ID)
    proposals.extend(lessons)
    withheld.extend(lesson_withheld)
    limits = ["visitor_paths_unobserved"] + ([] if ready else ["ledger_thin"]) + _frontier_limit(payload, ASSESS)
    message = _message(payload, res, context, made, proposals, [])
    return result_body(kind, "COMPLETE" if made and not withheld else "PARTIAL", proposals, limits, message, withheld), []


# ------------------------------------------------------------------------------------------------ PROPOSE_CONVERSION_TEST
def _test_pair(
    raw: Any, context: Mapping[str, Any], traffic: Mapping[str, Any]
) -> tuple[list[dict[str, Any]], dict[str, str] | None]:
    """The one test: its reversible change, the variant text (policy-checked later) and the range placed before them."""
    if not isinstance(raw, Mapping) or raw.get("element") not in TEST_ELEMENTS:
        return [], {"code": "test_invalid"}
    hypothesis = clean_text(raw.get("hypothesis"), 300)
    parts = sentences_of(raw.get("variantSentences"), context["index"])
    if hypothesis is None:
        return [], {"code": "test_invalid"}
    if parts is None:
        return [], {"code": "evidence_missing"}
    sentences, evidence = parts
    texts = [str(sentence["text"]) for sentence in sentences]
    code = screened(texts, context, raw.get("language"))
    if code:
        return [], {"code": code}
    change = {**raw, "target": raw.get("target") or str(raw["element"]), "after": f"Use the approved {raw['element']} variant"}
    made, why = _change(change, context, 1, "TEST_CANDIDATE")
    if why is not None:
        return [], why
    prediction, finding = made
    finding["payload"].update(
        {
            "changeCount": 1,
            "hypothesis": hypothesis,
            "requiredPerVariant": traffic["requiredPerVariant"],
            "forecastVisits": traffic["forecastVisits"],
        }
    )
    body = " ".join(texts)
    content = {
        "proposalKey": _key("content", "CONVERSION_CONTENT", str(raw["element"]), body),
        "kind": "CONTENT",
        "title": f"Variant {raw['element']}"[:160],
        "body": body,
        "platformId": "WEBSITE",
        "payload": {
            "type": "CONVERSION_CONTENT", "element": raw["element"], "hypothesis": hypothesis, "oneChange": True,
            "language": context["language"], "sentences": sentences, "evidence": evidence, "planOnly": True,
            "applyBy": "OWNER_BY_HAND", "limitations": ["executor_not_built"], **context["modelFields"],
        },
    }  # fmt: skip
    return [prediction, finding, content], None


def _build_test(payload: dict[str, Any], res: Results) -> Built:
    kind = "CONVERSION_TEST_PROPOSAL"
    parsed, failed = parsed_model(kind, res)
    if failed is not None or parsed is None:
        return failed or {}, []
    context = _context(TEST, payload, res)
    traffic = traffic_state(res)
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    checks: list[list[Any]] = []
    extra: list[dict[str, Any]] = []
    made = 0
    if not traffic["canTest"]:
        proposals, withheld, made = _changes(parsed, context, "DIRECTIONAL_NOT_TESTED")
        proposals.append(
            finding_proposal(
                "CONVERSION_FINDING",
                "No test",
                "Too few visits to tell a real change from chance.",
                "NO_TEST",
                SKILL_ID,
                code=NO_TEST,
                reason=traffic["reason"],
                requiredPerVariant=traffic["requiredPerVariant"],
                forecastVisits=traffic["forecastVisits"],
                limitations=["no_test"],
            )
        )
        extra.append(item("no_test_not_enough_traffic", {"reason": traffic["reason"]}))
    else:
        raw_tests = parsed.get("tests")
        tests: list[Any] = raw_tests if isinstance(raw_tests, list) else [parsed.get("test")]
        if len(tests) > 1:
            withheld.append({"code": "one_change_only"})
        pair, why = _test_pair(tests[0] if tests else None, context, traffic)
        proposals.extend(pair)
        made = 1 if pair else 0
        if why is not None:
            withheld.append(why)
        checks = [[len(proposals) - 1, proposals[-1]["body"], [len(proposals) - 2]]] if pair else []
    lessons, lesson_withheld = lesson_proposals(parsed, res, SKILL_ID)
    proposals.extend(lessons)
    withheld.extend(lesson_withheld)
    message = _message(payload, res, context, made, proposals, extra)
    limits = ["visitor_paths_unobserved"] + ([] if traffic["canTest"] else ["no_test"]) + _frontier_limit(payload, TEST)
    status = "COMPLETE" if traffic["canTest"] and made and not withheld else "PARTIAL"
    return result_body(kind, status, proposals, limits, message, withheld), checks


def _unavailable(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """The claims check could not run: a FINDING without variant copy takes the text's place."""
    return [
        finding_proposal(
            "CONVERSION_FINDING",
            "Text not checked",
            "The claims check could not run, so no variant text is proposed.",
            "POLICY_UNAVAILABLE",
            SKILL_ID,
            limitations=["policy_unavailable"],
        )
    ]


def _flow(operation: str, build: Callable[[dict[str, Any], Results], Built]) -> Flow:
    return Flow(
        SKILL_ID,
        operation,
        DECLARED[operation],
        _validate(operation),
        _reads(operation),
        _gate(operation),
        _model_text(operation),
        build,
        _tier(operation),
        "VARIANT_TEXT",
        _unavailable,
    )


_ASSESS, _ASSESS_STEPS = make_flow(_flow(ASSESS, _build_assess))
_TEST, _TEST_STEPS = make_flow(_flow(TEST, _build_test))

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, ASSESS): _ASSESS,
    (SKILL_ID, TEST): _TEST,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, ASSESS): _ASSESS_STEPS,
    (SKILL_ID, TEST): _TEST_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, ASSESS): {"FINDING": "CONVERSION_FINDING", "PREDICTION": "PREDICTION_RANGE", "LESSON": "LEDGER_LESSON"},
    (SKILL_ID, TEST): {"CONTENT": "CONVERSION_CONTENT", "FINDING": "CONVERSION_FINDING", "PREDICTION": "PREDICTION_RANGE"},
}

__all__ = ["DECLARED", "OPERATIONS", "PAYLOAD_TYPES", "PHASES", "SKILL_ID", "STEPPED_OPERATIONS", "traffic_state"]
