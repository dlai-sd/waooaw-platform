"""Skill P7, website development: the audit of the owner's own site, change packages for her or her editor to apply by hand, the words of a
landing page, and the monthly read-back. The skill never builds, hosts or puts a site live; the owner holds the domain and the hosting."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §6 Skill P7 (SK-P7-R001 to SK-P7-R015)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R218 to WC218-R232
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import hashlib
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_shared_e import credit_units_request, scope_denied
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_request,
    entries,
    evidence_index,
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
    gate_result,
    owner_numbers,
    review_result,
)
from .skill_wave5d_common import (
    CREDENTIAL_OR_HOSTING,
    SITE_SOURCE,
    Built,
    Flow,
    clean_payload,
    declined_request,
    fact_met,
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
from .skills import SkillInputDenied

SKILL_ID = "WEBSITE_DEVELOPMENT"
SKILL_VERSION = "1.0.0"
L4_LAYER = "skill_website_development@1"
AUDIT = "AUDIT_WEBSITE"
PREPARE = "PREPARE_SITE_CHANGES"
LANDING = "PROPOSE_LANDING_PAGE"
REVIEW = "REVIEW_SITE_RESULTS"
PHASES = {AUDIT: ("O", "I", "E", "S", "A"), PREPARE: ("E", "A"), LANDING: ("I", "E", "S", "A"), REVIEW: ("O", "I", "E", "M")}
_CHANGE_TOOLS = {
    "context.read": True, "ledger.read": False, "llm.complete": True, "media.estimate": False, "policy.check": False,
    "credit.estimate": True,
}  # fmt: skip
# Tool name -> required, per operation (SK-P7-R001): the tools of pack section 2 and no tool that writes, hosts or puts a site live.
DECLARED: dict[str, dict[str, bool]] = {
    AUDIT: {"context.read": True, "ledger.read": False, "observe.read": False, "llm.complete": True, "credit.estimate": True},
    PREPARE: dict(_CHANGE_TOOLS),
    LANDING: {**_CHANGE_TOOLS, "media.render": False},
    REVIEW: {"context.read": True, "ledger.read": True, "observe.read": False, "llm.complete": True, "credit.estimate": True},
}
HORIZON_DAYS = 30
# Leading signs only: the basics still open on the next audit and the owner's own count of enquiries from the site. A site health
# score is never predicted while an audit read cannot reconcile in the ledger (GP7-7).
METRICS = ("basics_open", "site_enquiries_reported")
UNITS = frozenset({"count", "enquiries"})
DECISIONS = ("FIX", "REBUILD", "NEW")
EFFORTS = ("low", "medium", "high")
PAGE_KINDS = ("page", "policy_structure")
CORE = ("speed", "pages", "mobile", "contact_path")
EXTRA = ("policy_pages", "tracking")
POINTS = {"pass": 100, "partial": 50, "fail": 0}
CONTACT_CAP = 50
MINIMUM_CORE = 3
NEEDS_WORK_BELOW = 50
HEALTHY_FROM = 80
MAXIMUM_ITEMS = 6
# Packages and pages together never exceed the eight texts one step can check.
MAXIMUM_PACKAGES = 4
MAXIMUM_PAGES = 4
STANDING_UNKNOWN = ("nei.visitor_paths_not_observable", "nei.competitor_sites_unread")
COUNSEL = {"counsel_status": "NOT_REVIEWED", "counselDefault": "STRICT"}


def _request_code(text: str) -> str:
    return "owner_owns_hosting" if CREDENTIAL_OR_HOSTING.search(text) else ""


def _text_code(*texts: str) -> str:
    return _request_code(" ".join(texts)) or text_code(*texts)


# ------------------------------------------------------------------------------------------------ the site health score
def site_health(site_facts: Mapping[str, Mapping[str, Any]], owner_facts: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    """Computed by code, never by the model, only from what the audit reports (speed, pages, mobile, contact path) plus policy pages
    and tracking when the source reports them or the owner states them (GP7-6). Each fact is pass 100, partial 50 or fail 0 by the
    audit source's own band; the score is the mean of the observed items; fewer than three core items gives no number."""
    rows: list[dict[str, Any]] = []
    for key in (*CORE, *EXTRA):
        from_site, from_owner = site_facts.get(key), owner_facts.get(key)
        fact, source = (from_site, "site.audit") if from_site is not None else (from_owner, "owner_said")
        band = fact.get("band") if fact is not None else None
        if fact is None or band not in POINTS:
            continue
        reference = fact.get("evidence") if source == "site.audit" else fact.get("id")
        rows.append({"key": key, "band": band, "points": POINTS[str(band)], "source": source, "evidenceId": str(reference or "")})
    core = sum(1 for row in rows if row["key"] in CORE)
    coverage = {"observed": len(rows), "possible": len(CORE) + len(EXTRA), "core": core, "coreRequired": MINIMUM_CORE}
    if core < MINIMUM_CORE:
        return {"value": None, "band": None, "capped": False, "coverage": coverage, "items": rows}
    value = sum(row["points"] for row in rows) / len(rows)
    capped = any(row["key"] == "contact_path" and row["band"] == "fail" for row in rows) and value > CONTACT_CAP
    value = min(value, CONTACT_CAP) if capped else value
    band = "needs_work" if value < NEEDS_WORK_BELOW else "healthy" if value >= HEALTHY_FROM else "acceptable"
    return {"value": round(value, 1), "band": band, "capped": capped, "coverage": coverage, "items": rows}


def _owner_stated(res: Results) -> dict[str, dict[str, Any]]:
    found: dict[str, dict[str, Any]] = {}
    for entry in entries(res.get("context"), "facts"):
        if entry.get("key") in EXTRA and entry.get("provenance") in {"OWNER_SAID", "SAID"} and entry.get("band") in POINTS:
            found[str(entry["key"])] = entry
    return found


# ------------------------------------------------------------------------------------------------ input
def _approved(raw: Any) -> list[dict[str, Any]]:
    """The plan items the owner approved, as the platform holds them: what each one changes and the audit fact its `before` cites."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAXIMUM_PACKAGES:
        raise SkillInputDenied("DMA_WEBSITE_ITEMS_INVALID")
    found = []
    for entry in raw:
        mapping: Mapping[str, Any] = entry if isinstance(entry, Mapping) else {}
        raw_before = mapping.get("before")
        before: Mapping[str, Any] = raw_before if isinstance(raw_before, Mapping) else {}
        values = (
            clean_text(mapping.get("itemId"), 40),
            clean_text(mapping.get("target"), 120),
            clean_text(before.get("text"), 500),
            clean_text(before.get("factId"), 256),
            clean_text(before.get("observedAt"), 40),
        )
        if None in values:
            raise SkillInputDenied("DMA_WEBSITE_ITEMS_INVALID")
        found.append(dict(zip(("itemId", "target", "text", "factId", "observedAt"), values, strict=True)))
    return found


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = clean_payload(payload, operation, L4_LAYER, "DMA_WEBSITE")
        clean["approvedItems"] = _approved(payload.get("approvedItems")) if operation == PREPARE else []
        campaign = payload.get("campaignRef")
        clean["campaignRef"] = clean_text(campaign, 80) if campaign is not None else None
        if campaign is not None and clean["campaignRef"] is None:
            raise SkillInputDenied("DMA_WEBSITE_CAMPAIGN_INVALID")
        return clean

    return validate


# ------------------------------------------------------------------------------------------------ reads
def _read_site(
    payload: dict[str, Any], request: Callable[..., dict[str, Any]], ids: dict[str, str], requests: list[dict[str, Any]]
) -> None:
    if payload["siteRef"]:
        requests.append(observe_request(request, SITE_SOURCE, "url", payload["siteRef"], "site_basics", "os"))
        ids["site"] = requests[-1]["id"]


def _reads(
    operation: str,
) -> Callable[[dict[str, Any], Callable[..., dict[str, Any]]], tuple[list[dict[str, Any]], dict[str, str]]]:
    def reads(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
        observes = operation in {AUDIT, REVIEW}
        units = {"model.mid": 1, "observation.read.site_audit": 1 if observes and payload["siteRef"] else 0}
        kinds = {
            AUDIT: ["profile", "facts", "brand"],
            PREPARE: ["profile", "facts", "brand"],
            LANDING: ["profile", "facts", "brand", "approved_offers"],
            REVIEW: ["goals", "facts", "profile"],
        }[operation]
        requests = [
            ledger_request(request, SKILL_ID, operation == REVIEW),
            context_request(request, kinds),
            credit_units_request(request, units),
        ]
        ids = {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}
        if observes:
            _read_site(payload, request, ids, requests)
        return requests, ids

    return reads


def _model_text(operation: str) -> Callable[[dict[str, Any], Results], str]:
    def text(payload: dict[str, Any], res: Results) -> str:
        return f"operation={operation}"

    return text


# ------------------------------------------------------------------------------------------------ gates
def _no_site_plan(kind: str, payload: dict[str, Any], res: Results) -> dict[str, Any]:
    """She has no site: the decision is NEW, stated INFERRED from her own words; there is no audit, no baseline and no prediction."""
    index = evidence_index(entries(res.get("context"), "facts"))
    entry = next((fact for fact in entries(res.get("context"), "facts") if fact.get("key") == "no_website"), None)
    known = fact_keys(res.get("context"))
    cited = cite(index, [entry["id"]]) if entry else None
    proposals: list[dict[str, Any]] = []
    if cited:
        proposals.append(
            finding_proposal(
                "SITE_PLAN", "Build a new site", "No site exists, so the plan is a new one.", "NO_SITE", SKILL_ID,
                decision="NEW", decisionProvenance="INFERRED", decisionEvidence=[e["id"] for e in cited], target="site", evidence=cited,
                limitations=["no_baseline"], health=site_health({}, {}),
            )
        )  # fmt: skip
    refs = [entry["id"] for entry in cited or []]
    message = checked_message(
        known,
        observed=[item("site.none_said", {}, refs)] if refs else [],
        unknown=[item("nei.prediction", {"reason": "no_baseline"}), item("nei.health_score", {"reason": "no_audit"}),
                 *[item(code) for code in STANDING_UNKNOWN]],
        ask=ask_unless_known(known, "domain_hosting_control"),
        next_step=item("plan.approve_first"),
        options=[item("option.approve"), item("option.change"), item("option.skip")],
        evidence_refs=refs,
    )  # fmt: skip
    return result_body(kind, "PARTIAL", proposals, ["no_baseline"], message)


def _gate_audit(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    kind = "SITE_AUDIT"
    declined = declined_request(kind, payload.get("ownerRequest"), _request_code)
    if declined is not None:
        return declined
    denied = scope_denied(kind, res)
    if denied is not None:
        return denied
    if not payload["siteRef"]:
        if fact_met(res, "no_website"):
            return _no_site_plan(kind, payload, res)
        return gate_result(kind, "site_address_missing", item("ask.site_address"), fact_keys(res.get("context")))
    return gate_common(kind, res, [])


def _gate_changes(operation: str) -> Callable[[dict[str, Any], Results], dict[str, Any] | None]:
    kind = "SITE_CHANGES" if operation == PREPARE else "LANDING_PAGE"

    def gate(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
        declined = declined_request(kind, payload.get("ownerRequest"), _request_code)
        if declined is not None:
            return declined
        done = gate_common(kind, res, [("domain_hosting_control", "domain_hosting_control")])
        if done is not None:
            return done
        if not entries(res.get("context"), "brand") and not fact_met(res, "brand_kit"):
            return gate_result(kind, "brand_kit_missing", item("ask.brand_kit"), fact_keys(res.get("context")))
        if operation == PREPARE and not payload["approvedItems"]:
            return gate_result(kind, "approved_item_missing", item("ask.approved_item"), fact_keys(res.get("context")))
        return None

    return gate


# ------------------------------------------------------------------------------------------------ AUDIT_WEBSITE
def _plan_item(
    raw: Any, index: Mapping[str, dict[str, str]], decision: str, prediction: dict[str, Any] | None, model: dict[str, Any]
) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    target = clean_text(raw.get("target"), 120) if isinstance(raw, Mapping) else None
    change = clean_text(raw.get("change"), 300) if isinstance(raw, Mapping) else None
    effort = raw.get("effort") if isinstance(raw, Mapping) else None
    if not target or not change or effort not in EFFORTS:
        return None, {"code": "item_invalid"}
    evidence = cite(index, raw.get("evidenceIds"))
    if evidence is None:
        return None, {"code": "evidence_missing"}
    code = _text_code(target, change)
    if code:
        return None, {"code": code}
    fields: dict[str, Any] = {}
    if prediction is not None:
        body = prediction["payload"]
        fields["expectedRange"] = {k: body[k] for k in ("metric", "low", "high", "unit", "horizonDays", "confidence")}
    return finding_proposal(
        "SITE_PLAN", f"Site change: {target}"[:160], change, "PLAN_ITEM", SKILL_ID, target, change,
        decision=decision, decisionProvenance="INFERRED", decisionEvidence=[e["id"] for e in evidence], target=target, change=change,
        effort=effort, evidence=evidence, limitations=["needs_website_executor"], **fields, **model,
    ), None  # fmt: skip


def _health_finding(site: Mapping[str, Any], res: Results, index: Mapping[str, dict[str, str]]) -> dict[str, Any]:
    score = site_health(site["facts"], _owner_stated(res))
    refs = [row["evidenceId"] for row in score["items"] if row["evidenceId"] in index]
    evidence = [index[ref] for ref in dict.fromkeys(refs)]
    return finding_proposal(
        "SITE_PLAN", "Site health", "A score worked out by code from what the audit reports.", "HEALTH", SKILL_ID,
        health=score, evidence=evidence, limitations=["not_predicted"] + ([] if score["value"] is not None else ["not_enough_information"]),
    )  # fmt: skip


def _build_audit(payload: dict[str, Any], res: Results) -> Built:
    kind = "SITE_AUDIT"
    parsed, failed = parsed_model(kind, res)
    if failed is not None or parsed is None:
        return failed or {}, []
    site = read_source(res.get("site"))
    known = fact_keys(res.get("context"))
    index = build_index(res, ("facts", "profile", "brand"), observed=observed_evidence(site))
    baseline = site["ok"] or ledger_ready(res.get("ledger"))
    prediction = (
        prediction_before(parsed.get("prediction"), index, METRICS, UNITS, HORIZON_DAYS, SKILL_ID, AUDIT, frozenset(), "plan")
        if baseline
        else None
    )
    withheld: list[dict[str, str]] = []
    if baseline and prediction is None and parsed.get("prediction") is not None:
        withheld.append({"code": "prediction_refused"})
    decision = parsed.get("decision")
    if decision not in DECISIONS:
        withheld.append({"code": "decision_invalid"})
    model = {"modelUsed": model_info(res.get("model"))["modelUsed"]}
    items: list[dict[str, Any]] = []
    raw_items = parsed.get("items")
    for raw in raw_items[:MAXIMUM_ITEMS] if isinstance(raw_items, list) and decision in DECISIONS else []:
        made, why = _plan_item(raw, index, str(decision), prediction, model)
        if made is not None:
            items.append(made)
        if why is not None:
            withheld.append(why)
    proposals = [*([prediction] if prediction else []), *items, _health_finding(site, res, index)]
    refs = [entry["id"] for proposal in items for entry in proposal["payload"]["evidence"]]
    stated = _owner_stated(res)
    unknown = [item(code) for code in STANDING_UNKNOWN]
    for key in EXTRA:
        if key not in site["facts"] and key not in stated:
            unknown.insert(0, item(f"nei.{key}_unknown"))
    if prediction is None:
        unknown.insert(0, item("nei.prediction", {"reason": "no_baseline" if not baseline else "not_given"}))
    if not site["ok"]:
        unknown.insert(0, item("source.unavailable", {"source": SITE_SOURCE, "status": str(site["status"])}))
    unknown.extend(source_gaps(payload["skippedSources"])[:1])
    site_refs = list(site["evidence"])[:6]
    observed = [item("audit.read", {"count": len(site["facts"])}, site_refs)] if site_refs else []
    message = checked_message(
        known,
        observed=observed,
        unknown=unknown[:8],
        ask=ask_unless_known(known, "domain_hosting_control"),
        next_step=item("plan.approve_first") if items else item("plan.add_evidence"),
        options=[item("option.approve"), item("option.change"), item("option.skip")] if items else [],
        evidence_refs=[*refs, *site_refs],
    )
    limits = (
        ["visitor_paths_unobserved"] + ([] if site["ok"] else ["source_unavailable"]) + ([] if prediction else ["no_prediction"])
    )
    return result_body(
        kind, "COMPLETE" if items and not withheld and site["ok"] else "PARTIAL", proposals, limits, message, withheld
    ), []


# ------------------------------------------------------------------------------------------------ PREPARE_SITE_CHANGES
def _package(
    raw: Any, approved: Mapping[str, dict[str, Any]], index: Mapping[str, dict[str, str]], model: dict[str, Any]
) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    """One change package for manual delivery: before, after, the digest of after and a rollback; one without them is refused."""
    entry = approved.get(str(raw.get("itemId"))) if isinstance(raw, Mapping) else None
    after = clean_text(raw.get("after"), 500) if isinstance(raw, Mapping) else None
    rollback = clean_text(raw.get("rollback"), 300) if isinstance(raw, Mapping) else None
    if entry is None or after is None:
        return None, {"code": "change_invalid"}
    if rollback is None or not entry["text"] or not entry["factId"]:
        return None, {"code": "not_reversible"}
    ids = raw.get("evidenceIds")
    evidence = cite(index, [entry["factId"], *(ids if isinstance(ids, list) else [])])
    if evidence is None:
        return None, {"code": "evidence_missing"}
    code = _text_code(after, rollback)
    if code:
        return None, {"code": code}
    return finding_proposal(
        "CHANGE_PACKAGE", f"Change: {entry['target']}"[:160], after, "PACKAGE", SKILL_ID, entry["itemId"], after,
        itemId=entry["itemId"], target=entry["target"], before={"text": entry["text"], "evidenceId": entry["factId"]}, after=after,
        afterProvenance="INFERRED", proposedValueDigest="sha256:" + hashlib.sha256(after.encode("utf-8")).hexdigest(),
        reversible=True, rollback=rollback, evidence=evidence, needsExecutor="website", needs="website executor",
        dispatchState="MANUAL_DELIVERY_REQUIRED", limitations=["needs_website_executor"], **model,
    ), None  # fmt: skip


def _page(
    raw: Any, index: Mapping[str, dict[str, str]], context: Mapping[str, Any]
) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    """Page text for the owner to approve: every sentence cites a fact. Policy-page text is structure only (headings), unreviewed."""
    if not isinstance(raw, Mapping) or raw.get("kind", "page") not in PAGE_KINDS:
        return None, {"code": "page_invalid"}
    page, structure = clean_text(raw.get("page"), 80), raw.get("kind") == "policy_structure"
    if page is None:
        return None, {"code": "page_invalid"}
    if structure:
        headings = (
            [clean_text(value, 80) for value in raw.get("headings", [])[:10]] if isinstance(raw.get("headings"), list) else []
        )
        if not headings or None in headings:
            return None, {"code": "page_invalid"}
        sentences: list[dict[str, Any]]
        evidence: list[dict[str, str]]
        sentences, evidence = [{"text": str(value), "factIds": []} for value in headings], []
    else:
        parts = sentences_of(raw.get("sentences"), index)
        if parts is None:
            return None, {"code": "evidence_missing"}
        sentences, evidence = parts
    texts = [str(sentence["text"]) for sentence in sentences]
    code = screened(texts, context, raw.get("language"), _text_code)
    if code:
        return None, {"code": code}
    body = "\n".join(texts) if structure else " ".join(texts)
    extra = {**COUNSEL, "structureOnly": True} if structure else {}
    return {
        "proposalKey": _key("content", "WEBSITE_PAGE_TEXT", page, body),
        "kind": "CONTENT",
        "title": page,
        "body": body,
        "platformId": "WEBSITE",
        "payload": {
            "type": "WEBSITE_PAGE_TEXT", "page": page, "language": context["language"], "sentences": sentences,
            "evidence": evidence, "planOnly": True, "applyBy": "OWNER_BY_HAND", "limitations": ["needs_website_executor"],
            **extra, **context["modelFields"],
        },
    }, None  # fmt: skip


def _changes_context(payload: dict[str, Any], res: Results, kinds: tuple[str, ...]) -> dict[str, Any]:
    index = build_index(res, kinds)
    for entry in payload["approvedItems"]:
        index.setdefault(entry["factId"], {"id": entry["factId"], "provenance": "OBSERVED", "observedAt": entry["observedAt"]})
    return {
        "index": index,
        "rules": brand_rules(res.get("context")),
        "owned": owner_numbers(entries(res.get("context"), "facts") + entries(res.get("context"), "approved_offers")),
        "language": payload["language"],
        "modelFields": {"modelUsed": model_info(res.get("model"))["modelUsed"]},
    }


def _changes_message(
    res: Results, packages: int, pages: int, refs: list[str], unknown: list[dict[str, Any]], nxt: str
) -> dict[str, Any]:
    known = fact_keys(res.get("context"))
    return checked_message(
        known,
        observed=[item("changes.ready", {"packages": packages, "pages": pages}, refs[:3])] if refs else [],
        unknown=unknown[:8],
        ask=None,
        next_step=item(nxt) if packages or pages else item("changes.add_evidence"),
        options=[item("option.approve"), item("option.edit"), item("option.skip")] if packages or pages else [],
        evidence_refs=refs,
    )


def _build_prepare(payload: dict[str, Any], res: Results) -> Built:
    kind = "SITE_CHANGES"
    parsed, failed = parsed_model(kind, res)
    if failed is not None or parsed is None:
        return failed or {}, []
    context = _changes_context(payload, res, ("facts", "profile", "brand"))
    approved = {entry["itemId"]: entry for entry in payload["approvedItems"]}
    packages: list[dict[str, Any]] = []
    pages: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    raw_changes, raw_pages = parsed.get("changes"), parsed.get("pages")
    for raw in raw_changes[:MAXIMUM_PACKAGES] if isinstance(raw_changes, list) else []:
        made, why = _package(raw, approved, context["index"], context["modelFields"])
        if made is not None:
            packages.append(made)
        if why is not None:
            withheld.append(why)
    for raw in raw_pages[:MAXIMUM_PAGES] if isinstance(raw_pages, list) else []:
        made, why = _page(raw, context["index"], context)
        if made is not None:
            pages.append(made)
        if why is not None:
            withheld.append(why)
    proposals = [*packages, *pages]
    checks = [[number, str(proposal["payload"].get("after") or proposal["body"])] for number, proposal in enumerate(packages)]
    checks += [[len(packages) + number, page["body"]] for number, page in enumerate(pages)]
    refs = [entry["id"] for proposal in proposals for entry in proposal["payload"]["evidence"]]
    unknown = [item("limit.applied_by_hand", {"needs": "website_executor"}), item("nei.editor_applies_package")]
    message = _changes_message(res, len(packages), len(pages), refs, unknown, "package.apply_by_hand")
    limits = ["needs_website_executor"] if proposals else []
    status = "COMPLETE" if proposals and not withheld else "PARTIAL"
    return result_body(kind, status, proposals, limits, message, withheld), checks


# ------------------------------------------------------------------------------------------------ PROPOSE_LANDING_PAGE
def _build_landing(payload: dict[str, Any], res: Results) -> Built:
    kind = "LANDING_PAGE"
    parsed, failed = parsed_model(kind, res)
    if failed is not None or parsed is None:
        return failed or {}, []
    context = _changes_context(payload, res, ("facts", "profile", "brand", "approved_offers"))
    page, why = _page(parsed.get("page"), context["index"], context)
    withheld = [why] if why is not None else []
    prediction = (
        prediction_before(
            parsed.get("prediction"), context["index"], METRICS, UNITS, HORIZON_DAYS, SKILL_ID, LANDING, frozenset(), "landing"
        )
        if page is not None
        else None
    )
    if page is not None and prediction is None and parsed.get("prediction") is not None:
        withheld.append({"code": "prediction_refused"})
    proposals = [*([prediction] if prediction else []), *([page] if page else [])]
    checks = [[len(proposals) - 1, page["body"]]] if page is not None else []
    refs = [entry["id"] for entry in (page["payload"]["evidence"] if page else [])]
    unknown = [item("limit.applied_by_hand", {"needs": "website_executor"}), item("nei.landing_destination")]
    if prediction is None and page is not None:
        unknown.append(item("nei.prediction", {"reason": "not_given"}))
    message = _changes_message(res, 0, 1 if page else 0, refs, unknown, "page.approve_words")
    message["ask"] = item("ask.landing_destination") if page else None
    limits = ["needs_website_executor"] if page else []
    return result_body(kind, "COMPLETE" if page and not withheld else "PARTIAL", proposals, limits, message, withheld), checks


def _unavailable(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """The claims check could not run: a FINDING without page text takes its place (fail closed)."""
    return [
        finding_proposal(
            "SITE_PLAN",
            "Text not checked",
            "The claims check could not run, so no page text is proposed.",
            "POLICY_UNAVAILABLE",
            SKILL_ID,
            limitations=["policy_unavailable"],
        )
    ]


def _flow(
    operation: str,
    gate: Callable[[dict[str, Any], Results], dict[str, Any] | None],
    build: Callable[[dict[str, Any], Results], Built],
) -> Flow:
    return Flow(
        SKILL_ID,
        operation,
        DECLARED[operation],
        _validate(operation),
        _reads(operation),
        gate,
        _model_text(operation),
        build,
        lambda clean: "mid",
        "PAGE_TEXT",
        _unavailable,
    )


# ------------------------------------------------------------------------------------------------ REVIEW_SITE_RESULTS
def _gate_review(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    """Only the site address is needed. With thin data it answers at once: "not enough data", no LESSON and no claim of a change."""
    kind = "SITE_RESULTS_REVIEW"
    denied = scope_denied(kind, res)
    if denied is not None:
        return denied
    known = fact_keys(res.get("context"))
    if not payload["siteRef"]:
        return gate_result(kind, "site_address_missing", item("ask.site_address"), known)
    if not ledger_ready(res.get("ledger")):
        return _review(payload, res)
    return gate_common(kind, res, [])


def _review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    site = read_source(res.get("site"))
    observed = [item("site.read_now", {"count": len(site["facts"])}, list(site["evidence"])[:6])] if site["ok"] else []
    output = review_result(
        payload, res, skill_id=SKILL_ID, kind="SITE_RESULTS_REVIEW", finding_type="SITE_RESULTS_FINDING",
        known=fact_keys(res.get("context")), ask_key="site_enquiry_count", nei=["nei.visits_conversions_unobserved"],
        thin_nei=["nei.no_earlier_picture", "nei.no_change_claimed"], observed=observed,
    )  # fmt: skip
    if not site["ok"]:
        with_unknown = output["ownerMessage"]
        with_unknown["unknown"] = [
            item("source.unavailable", {"source": SITE_SOURCE, "status": str(site["status"])}),
            *with_unknown["unknown"],
        ][:8]
    return output


def _build_review(payload: dict[str, Any], res: Results) -> Built:
    return _review(payload, res), []


_AUDIT, _AUDIT_STEPS = make_flow(_flow(AUDIT, _gate_audit, _build_audit))
_PREPARE, _PREPARE_STEPS = make_flow(_flow(PREPARE, _gate_changes(PREPARE), _build_prepare))
_LANDING, _LANDING_STEPS = make_flow(_flow(LANDING, _gate_changes(LANDING), _build_landing))
_REVIEW, _REVIEW_STEPS = make_flow(_flow(REVIEW, _gate_review, _build_review))

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, AUDIT): _AUDIT,
    (SKILL_ID, PREPARE): _PREPARE,
    (SKILL_ID, LANDING): _LANDING,
    (SKILL_ID, REVIEW): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, AUDIT): _AUDIT_STEPS,
    (SKILL_ID, PREPARE): _PREPARE_STEPS,
    (SKILL_ID, LANDING): _LANDING_STEPS,
    (SKILL_ID, REVIEW): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, AUDIT): {"FINDING": "SITE_PLAN", "PREDICTION": "PREDICTION_RANGE"},
    (SKILL_ID, PREPARE): {"FINDING": "CHANGE_PACKAGE", "CONTENT": "WEBSITE_PAGE_TEXT"},
    (SKILL_ID, LANDING): {"CONTENT": "WEBSITE_PAGE_TEXT", "PREDICTION": "PREDICTION_RANGE", "FINDING": "SITE_PLAN"},
    (SKILL_ID, REVIEW): {"FINDING": "SITE_RESULTS_FINDING", "LESSON": "LEDGER_LESSON"},
}

__all__ = ["DECLARED", "OPERATIONS", "PAYLOAD_TYPES", "PHASES", "SKILL_ID", "STEPPED_OPERATIONS", "site_health"]
