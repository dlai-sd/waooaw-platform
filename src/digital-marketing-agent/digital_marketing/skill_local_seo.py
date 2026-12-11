"""Skill 10, local SEO: the plan of pages to write or fix and the page text drafts, from what the site audit and the public listing show.
The owner or her editor applies every change by hand; nothing here edits a site."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §4 Skill 10 (SK-10-R001 to SK-10-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R056 to WC218-R070
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_shared_e import credit_units_request, lesson_proposals
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_request,
    entries,
    finding_proposal,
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
    owner_numbers,
)
from .skill_wave5d_common import (
    PLACE_SOURCE,
    SITE_SOURCE,
    Built,
    Flow,
    choose_tier,
    clean_payload,
    declined_request,
    fact_value,
    gate_common,
    make_flow,
    observe_request,
    observed_evidence,
    parsed_model,
    prediction_before,
    read_source,
    screened,
    sentences_of,
    source_gaps,
    text_code,
)


SKILL_ID = "SEARCH_DISCOVERABILITY"
SKILL_VERSION = "1.0.0"
L4_LAYER = "skill_local_seo@1"
PLAN = "BUILD_LOCAL_SEO_PLAN"
DRAFT = "DRAFT_LOCAL_CONTENT"
PHASES = {PLAN: ("O", "I", "E", "S", "A", "M"), DRAFT: ("I", "E", "A")}
# Tool name -> required, per operation (SK-10-R001). Neither operation can write, send or publish.
DECLARED: dict[str, dict[str, bool]] = {
    PLAN: {"context.read": True, "ledger.read": True, "observe.read": False, "llm.complete": True, "credit.estimate": True},
    DRAFT: {"context.read": True, "ledger.read": False, "llm.complete": True, "policy.check": False, "credit.estimate": True},
}
GATE = (("website_access", "website_access_missing"), ("google_access", "google_access_missing"))
HORIZON_DAYS = 28
# The leading signs a range may be about: review count and the site coverage score (pack section 6). Never a rank or an appearance.
METRICS = ("review_count", "site_coverage_score")
UNITS = frozenset({"reviews", "count", "score", "points", "percent"})
ACTIONS = ("write_page", "fix_page", "fix_title", "fix_description", "add_local_words")
ELEMENTS = ("title", "description", "body", "local_words")
FIGURE_PREFIX = "search_console_"
MAXIMUM_ITEMS = 6
MAXIMUM_DRAFTS = 4
STANDING_UNKNOWN = ("nei.searches_not_observable", "nei.rankings_not_observable", "nei.local_pack_not_observable")


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        return clean_payload(payload, operation, L4_LAYER, "DMA_SEO")

    return validate


def _tier(operation: str) -> Callable[[dict[str, Any]], str]:
    """Only the plan is a ranked recommendation the owner acts on; drafting a page is never frontier work (SK-10-R015)."""

    def tier(clean: dict[str, Any]) -> str:
        return choose_tier("infer", operation == PLAN, clean.get("frontier"))

    return tier


# ------------------------------------------------------------------------------------------------ reads and gate
def _reads(
    operation: str,
) -> Callable[[dict[str, Any], Callable[..., dict[str, Any]]], tuple[list[dict[str, Any]], dict[str, str]]]:
    def reads(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
        plan = operation == PLAN
        units = {f"model.{_tier(operation)(payload)}": 1}
        if plan:
            units["observation.read.site_audit"] = 1 if payload["siteRef"] else 0
            units["observation.read.google_place"] = 1 if payload["placeRef"] else 0
        requests = [
            ledger_request(request, SKILL_ID, plan),
            context_request(request, ["facts", "profile", "brand"]),
            credit_units_request(request, units),
        ]
        ids = {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}
        if plan and payload["siteRef"]:
            requests.append(observe_request(request, SITE_SOURCE, "url", payload["siteRef"], "site_basics", "os"))
            ids["site"] = requests[-1]["id"]
        if plan and payload["placeRef"]:
            requests.append(observe_request(request, PLACE_SOURCE, "placeId", payload["placeRef"], "listing_basics", "op"))
            ids["place"] = requests[-1]["id"]
        return requests, ids

    return reads


def _gate(kind: str) -> Callable[[dict[str, Any], Results], dict[str, Any] | None]:
    def gate(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
        declined = declined_request(kind, payload.get("ownerRequest"), text_code)
        return declined if declined is not None else gate_common(kind, res, GATE)

    return gate


def _model_text(operation: str) -> Callable[[dict[str, Any], Results], str]:
    def text(payload: dict[str, Any], res: Results) -> str:
        return f"operation={operation}; site={'read' if payload['siteRef'] else 'none'}"

    return text


# ------------------------------------------------------------------------------------------------ owner search figures
def _figures(res: Results) -> list[dict[str, Any]]:
    """Search Console figures the owner gave by hand: always OWNER_SAID, never independent and never a basis for a prediction (G10-3)."""
    found: list[dict[str, Any]] = []
    for entry in entries(res.get("context"), "facts"):
        key, observed = entry.get("key"), entry.get("observedAt")
        if isinstance(key, str) and key.startswith(FIGURE_PREFIX) and isinstance(observed, str) and observed.strip():
            found.append(
                {
                    "key": key[:64],
                    "value": entry.get("value") if isinstance(entry.get("value"), (int, float, str)) else None,
                    "id": entry["id"],
                    "observedAt": observed[:40],
                }
            )
    return found[:6]


def _figure_finding(figures: list[dict[str, Any]]) -> dict[str, Any]:
    rows = [
        {"key": figure["key"], "value": clean_text(str(figure["value"]), 40), "evidenceId": figure["id"]} for figure in figures
    ]
    evidence = [{"id": f["id"], "provenance": "OWNER_SAID", "observedAt": f["observedAt"]} for f in figures]
    return finding_proposal(
        "LOCAL_SEO_FINDING", "Search figures you gave", "Figures given by hand, not read from any source.", "OWNER_FIGURE", SKILL_ID,
        figures=rows, provenance="OWNER_SAID", independent=False, usedToReconcile=False, evidence=evidence,
        limitations=["owner_said_only"],
    )  # fmt: skip


# ------------------------------------------------------------------------------------------------ BUILD_LOCAL_SEO_PLAN
def _plan_item(
    raw: Any,
    context: Mapping[str, Any],
    number: int,
) -> tuple[list[dict[str, Any]], dict[str, str] | None]:
    """One plan item with the PREDICTION placed before it, or the reason it is withheld."""
    basis_index, site = context["basisIndex"], context["site"]
    if not isinstance(raw, Mapping):
        return [], {"code": "item_invalid"}
    target, action, after = clean_text(raw.get("target"), 120), raw.get("action"), clean_text(raw.get("after"), 300)
    raw_before = raw.get("before")
    before: Mapping[str, Any] = raw_before if isinstance(raw_before, Mapping) else {}
    before_text, before_id = clean_text(before.get("text"), 300), before.get("evidenceId")
    if not target or action not in ACTIONS or not after:
        return [], {"code": "item_invalid"}
    if not before_text or not isinstance(before_id, str) or before_id not in site["evidence"]:
        return [], {"code": "before_missing"}
    cited = cite(context["index"], raw.get("evidenceIds"))
    if cited is None or not isinstance(before_id, str):
        return [], {"code": "evidence_missing"}
    evidence = cited if before_id in {entry["id"] for entry in cited} else [context["index"][before_id], *cited]
    code = screened([target, after], context, raw.get("language"))
    if code:
        return [], {"code": code}
    prediction = prediction_before(
        raw.get("prediction"), basis_index, METRICS, UNITS, HORIZON_DAYS, SKILL_ID, PLAN, context["forbidden"], target
    )
    if prediction is None:
        return [], {"code": "prediction_missing"}
    body = prediction["payload"]
    finding = finding_proposal(
        "LOCAL_SEO_FINDING", f"Page plan {number}", after, "PLAN_ITEM", SKILL_ID, target, action,
        target=target, action=action, before={"text": before_text, "evidenceId": before_id}, after=after,
        expectedRange={"metric": body["metric"], "low": body["low"], "high": body["high"], "unit": body["unit"],
                       "horizonDays": body["horizonDays"], "confidence": body["confidence"]},
        provenance="INFERRED", evidence=evidence, approval="OWNER_APPROVAL_REQUIRED", applyBy="OWNER_BY_HAND",
        limitations=["executor_not_built"], **context["modelFields"],
    )  # fmt: skip
    return [prediction, finding], None


def _keyword_finding(raw: Any, index: Mapping[str, dict[str, str]]) -> dict[str, Any] | None:
    """The keyword set is proposed from the owner's services and areas, never from searches; it is always INFERRED."""
    if not isinstance(raw, Mapping):
        return None
    words = [clean_text(word, 60) for word in raw.get("words", [])[:10]] if isinstance(raw.get("words"), list) else []
    areas = (
        [clean_text(word, 60) for word in raw.get("neighbourhoods", [])[:6]]
        if isinstance(raw.get("neighbourhoods"), list)
        else []
    )
    evidence = cite(index, raw.get("evidenceIds"))
    if not words or None in words or None in areas or evidence is None:
        return None
    if text_code(*[word for word in words if word]):
        return None
    return finding_proposal(
        "LOCAL_SEO_FINDING", "Keyword set", "Target words and areas from your services, not from searches.", "KEYWORD_SET", SKILL_ID,
        words=words, neighbourhoods=areas, provenance="INFERRED", basis="owner_services_and_areas", evidence=evidence,
        limitations=["searches_not_observable"],
    )  # fmt: skip


def _leading_signs(site: Mapping[str, Any], place: Mapping[str, Any]) -> dict[str, Any] | None:
    signs: list[dict[str, Any]] = []
    for metric, seen, key in (("site_coverage_score", site, "coverage_score"), ("review_count", place, "review_count")):
        value, ref = fact_value(seen, key), (seen["facts"].get(key) or {}).get("evidence")
        if isinstance(value, (int, float)) and not isinstance(value, bool) and ref:
            signs.append({"metric": metric, "value": value, "evidenceId": str(ref)})
    if not signs:
        return None
    evidence = [
        {**(site if sign["metric"] == "site_coverage_score" else place)["evidence"][sign["evidenceId"]]} for sign in signs
    ]
    return finding_proposal(
        "LOCAL_SEO_FINDING", "Leading signs", "What the audit and the listing show now.", "LEADING_SIGNS", SKILL_ID,
        signs=signs, evidence=evidence, limitations=["rankings_not_observable"],
    )  # fmt: skip


def _build_plan(payload: dict[str, Any], res: Results) -> Built:
    kind = "LOCAL_SEO_PLAN"
    parsed, failed = parsed_model(kind, res)
    if failed is not None or parsed is None:
        return failed or {}, []
    site, place = read_source(res.get("site")), read_source(res.get("place"))
    context_result = res.get("context")
    known = fact_keys(context_result)
    figures = _figures(res)
    index = build_index(res, ("facts", "profile", "brand"), observed=observed_evidence(site, place))
    forbidden = frozenset(figure["id"] for figure in figures)
    context = {
        "index": index,
        "basisIndex": {key: value for key, value in index.items() if key not in forbidden},
        "site": site,
        "forbidden": forbidden,
        "rules": brand_rules(context_result),
        "owned": owner_numbers(entries(context_result, "facts")),
        "language": payload["language"],
        "modelFields": {"modelUsed": model_info(res.get("model"))["modelUsed"]},
    }
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    keywords = _keyword_finding(parsed.get("keywordSet"), index)
    if keywords is not None:
        proposals.append(keywords)
    elif parsed.get("keywordSet") is not None:
        withheld.append({"code": "keywords_dropped"})
    raw_items = parsed.get("items")
    planned = 0
    for number, raw in enumerate(raw_items[:MAXIMUM_ITEMS] if isinstance(raw_items, list) else [], 1):
        made, why = _plan_item(raw, context, number)
        proposals.extend(made)
        planned += 1 if made else 0
        if why is not None:
            withheld.append(why)
    signs = _leading_signs(site, place)
    if signs is not None:
        proposals.append(signs)
    if figures:
        proposals.append(_figure_finding(figures))
    ready = ledger_ready(res.get("ledger"))
    if not ready:
        proposals.append(
            finding_proposal(
                "LOCAL_SEO_FINDING",
                "Not enough data",
                "Results take months; leading signs only.",
                "NOT_ENOUGH_DATA",
                SKILL_ID,
                limitations=["ledger_thin"],
            )
        )
    lessons, lesson_withheld = lesson_proposals(parsed, res, SKILL_ID)
    proposals.extend(lessons)
    withheld.extend(lesson_withheld)
    return _result(kind, payload, res, known, proposals, withheld, planned, site, place, ready, figures), []


def _result(
    kind: str,
    payload: dict[str, Any],
    res: Results,
    known: set[str],
    proposals: list[dict[str, Any]],
    withheld: list[dict[str, str]],
    planned: int,
    site: Mapping[str, Any],
    place: Mapping[str, Any],
    ready: bool,
    figures: list[dict[str, Any]],
) -> dict[str, Any]:
    limits = ["searches_not_observable", "rankings_not_observable"]
    unknown = [item(code) for code in STANDING_UNKNOWN]
    if not ready:
        unknown.insert(0, item("nei.not_enough_data"))
        limits.append("ledger_thin")
    if figures:
        unknown.append(item("limit.owner_said_figures", {"count": len(figures)}))
    for label, seen in (("site.audit", site), ("google.place_public", place)):
        wanted = payload["siteRef"] if label == "site.audit" else payload["placeRef"]
        if wanted and not seen["ok"]:
            unknown.insert(0, item("source.unavailable", {"source": label, "status": str(seen["status"])}))
            limits.append("source_unavailable")
    unknown.extend(source_gaps(payload["skippedSources"])[:1])
    frontier = payload.get("frontier")
    if isinstance(frontier, Mapping) and frontier.get("requested") is True and choose_tier("infer", True, frontier) != "frontier":
        limits.append("frontier_declined")
    refs = list(observed_evidence(site, place))[:6]
    observed = [item("audit.read", {"count": len(site["facts"]) + len(place["facts"])}, refs)] if refs else []
    plan_refs = [
        entry["id"]
        for proposal in proposals
        if proposal["payload"].get("state") == "PLAN_ITEM"
        for entry in proposal["payload"]["evidence"]
    ]
    if planned:
        observed.append(item("plan.items", {"count": planned}, plan_refs[:3]))
    message = checked_message(
        known,
        observed=observed,
        unknown=unknown[:8],
        ask=ask_unless_known(known, "target_areas"),
        next_step=item("plan.approve_first") if planned else item("plan.add_evidence"),
        options=[item("option.approve"), item("option.change"), item("option.skip")] if planned else [],
        evidence_refs=[*plan_refs, *refs],
    )
    status = "COMPLETE" if planned and not withheld else "PARTIAL"
    return result_body(kind, status, proposals, limits, message, withheld)


# ------------------------------------------------------------------------------------------------ DRAFT_LOCAL_CONTENT
def _draft_proposal(raw: Any, context: Mapping[str, Any]) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    if not isinstance(raw, Mapping) or raw.get("element") not in ELEMENTS:
        return None, {"code": "draft_invalid"}
    page = clean_text(raw.get("page"), 80)
    parts = sentences_of(raw.get("sentences"), context["index"])
    if page is None:
        return None, {"code": "draft_invalid"}
    if parts is None:
        return None, {"code": "evidence_missing"}
    sentences, evidence = parts
    texts = [str(sentence["text"]) for sentence in sentences]
    code = screened(texts, context, raw.get("language"))
    if code:
        return None, {"code": code}
    proposal = {
        "proposalKey": _key("content", "LOCAL_SEO_CONTENT", page, str(raw["element"]), " ".join(texts)),
        "kind": "CONTENT",
        "title": f"{page} {raw['element']}"[:160],
        "body": " ".join(texts),
        "platformId": "WEBSITE",
        "payload": {
            "type": "LOCAL_SEO_CONTENT", "page": page, "element": raw["element"], "language": context["language"],
            "sentences": sentences, "evidence": evidence, "planOnly": True, "approval": "OWNER_APPROVAL_REQUIRED",
            "applyBy": "OWNER_BY_HAND", "limitations": ["executor_not_built"], **context["modelFields"],
        },
    }  # fmt: skip
    return proposal, None


def _build_draft(payload: dict[str, Any], res: Results) -> Built:
    kind = "LOCAL_CONTENT_DRAFTS"
    parsed, failed = parsed_model(kind, res)
    if failed is not None or parsed is None:
        return failed or {}, []
    context_result = res.get("context")
    known = fact_keys(context_result)
    index = build_index(res, ("facts", "profile", "brand"))
    context = {
        "index": index,
        "rules": brand_rules(context_result),
        "owned": owner_numbers(entries(context_result, "facts")),
        "language": payload["language"],
        "modelFields": {"modelUsed": model_info(res.get("model"))["modelUsed"]},
    }
    ready = ledger_ready(res.get("ledger"))
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    drafts: list[dict[str, Any]] = []
    raw_drafts = parsed.get("drafts")
    for raw in raw_drafts[:MAXIMUM_DRAFTS] if isinstance(raw_drafts, list) else []:
        draft, why = _draft_proposal(raw, context)
        if draft is not None:
            drafts.append(draft)
        if why is not None:
            withheld.append(why)
    forbidden = frozenset(figure["id"] for figure in _figures(res))
    basis = {key: value for key, value in index.items() if key not in forbidden}
    prediction = (
        prediction_before(parsed.get("prediction"), basis, METRICS, UNITS, HORIZON_DAYS, SKILL_ID, DRAFT, forbidden, "drafts")
        if ready and drafts
        else None
    )
    if prediction is not None:
        proposals.append(prediction)
    elif ready and drafts and parsed.get("prediction") is not None:
        withheld.append({"code": "prediction_refused"})
    first = len(proposals)
    proposals.extend(drafts)
    checks = [[first + number, draft["body"]] for number, draft in enumerate(drafts)]
    refs = [entry["id"] for draft in drafts for entry in draft["payload"]["evidence"]]
    unknown = [item("limit.nothing_edited_yet")] if drafts else []
    if not ready:
        unknown.append(item("nei.not_enough_data"))
    elif prediction is None and drafts:
        unknown.append(item("nei.prediction"))
    message = checked_message(
        known,
        observed=[item("facts.used", {"count": len(refs)}, refs[:3])] if refs else [],
        unknown=unknown[:8],
        ask=ask_unless_known(known, "target_areas"),
        next_step=item("statements.review") if drafts else item("drafts.add_evidence"),
        options=[item("option.approve"), item("option.edit"), item("option.skip")] if drafts else [],
        evidence_refs=refs,
    )
    limits = ["executor_not_built"] if drafts else []
    output = result_body(kind, "COMPLETE" if drafts and not withheld else "PARTIAL", proposals, limits, message, withheld)
    return output, checks


def _unavailable(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """The policy service could not answer: a FINDING that says so, with no page text (fail closed)."""
    return [
        finding_proposal(
            "LOCAL_SEO_FINDING",
            "Text not checked",
            "The claims check could not run, so no page text is proposed.",
            "POLICY_UNAVAILABLE",
            SKILL_ID,
            limitations=["policy_unavailable"],
        )
    ]


def _flow(operation: str, build: Callable[[dict[str, Any], Results], Built]) -> Flow:
    kind = "LOCAL_SEO_PLAN" if operation == PLAN else "LOCAL_CONTENT_DRAFTS"
    return Flow(
        SKILL_ID,
        operation,
        DECLARED[operation],
        _validate(operation),
        _reads(operation),
        _gate(kind),
        _model_text(operation),
        build,
        _tier(operation),
        "PAGE_TEXT",
        _unavailable,
    )


_PLAN, _PLAN_STEPS = make_flow(_flow(PLAN, _build_plan))
_DRAFT, _DRAFT_STEPS = make_flow(_flow(DRAFT, _build_draft))

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, PLAN): _PLAN,
    (SKILL_ID, DRAFT): _DRAFT,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, PLAN): _PLAN_STEPS,
    (SKILL_ID, DRAFT): _DRAFT_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, PLAN): {"FINDING": "LOCAL_SEO_FINDING", "PREDICTION": "PREDICTION_RANGE", "LESSON": "LEDGER_LESSON"},
    (SKILL_ID, DRAFT): {"CONTENT": "LOCAL_SEO_CONTENT", "PREDICTION": "PREDICTION_RANGE", "FINDING": "LOCAL_SEO_FINDING"},
}

__all__ = ["DECLARED", "OPERATIONS", "PAYLOAD_TYPES", "PHASES", "SKILL_ID", "STEPPED_OPERATIONS"]
