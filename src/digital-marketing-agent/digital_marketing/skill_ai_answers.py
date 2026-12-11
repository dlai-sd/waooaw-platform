"""Skill 10B, generative engine optimisation: structured facts an assistant can quote, from facts the owner or the site audit hold.
Sampling what assistants say is blocked (no source exists), so the sample report refuses and names why."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §4 Skill 10b (SK-10B-R001 to SK-10B-R013)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R071 to WC218-R083
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item, owner_message
from .skill_shared_e import credit_units_request, lesson_proposals
from .skill_wave3_common import (
    Results,
    cite,
    context_request,
    entries,
    finding_proposal,
    ledger_ready,
    ledger_request,
    model_info,
    result_body,
    stepped,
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
    gate_common,
    make_flow,
    observe_request,
    observed_evidence,
    parsed_model,
    prediction_before,
    read_source,
    screened,
    sentences_of,
    text_code,
)

SKILL_ID = "GENERATIVE_ENGINE_OPTIMISATION"
SKILL_VERSION = "1.0.0"
L4_LAYER = "skill_generative_engine_optimisation@1"
FACTS = "BUILD_AI_ANSWER_FACTS"
SAMPLE = "REPORT_AI_ANSWER_SAMPLE"
PHASES = {FACTS: ("O", "I", "E", "S", "A", "M"), SAMPLE: ("O", "E")}
# Tool name -> required, per operation (SK-10B-R001). The sample report declares no `observe.read`: no source exists.
DECLARED: dict[str, dict[str, bool]] = {
    FACTS: {
        "context.read": True, "ledger.read": True, "observe.read": False, "llm.complete": True, "policy.check": False,
        "credit.estimate": True,
    },
    SAMPLE: {"context.read": True, "ledger.read": True},
}  # fmt: skip
# The registry of read sources: a source is selectable only with a `source_policy` row (and, until a source is built, never).
SOURCE_REGISTRY: dict[str, dict[str, str]] = {
    SITE_SOURCE: {"source_policy": "own_site_read", "unit": "observation.read.site_audit"},
    PLACE_SOURCE: {"source_policy": "public_listing_read", "unit": "observation.read.google_place"},
}
BUILT_SOURCES = frozenset({SITE_SOURCE, PLACE_SOURCE})
GATE = (("local_seo_base", "seo_base_missing"),)
HORIZON_DAYS = 28
# Only an observable fact on the site may be predicted; no metric about mentions or citations exists here (SK-10B-R007).
METRICS = ("site_fact_coverage", "facts_present")
UNITS = frozenset({"percent", "count", "score", "points"})
PROVENANCES = frozenset({"OWNER_SAID", "SAID", "OBSERVED"})
BLOCK_KINDS = ("fact_block", "faq_page", "structured_data")
GAP_STATES = ("missing", "inconsistent")
MAXIMUM_BLOCKS = 4
MAXIMUM_GAPS = 6
STANDING_UNKNOWN = ("nei.ai_answers_not_observable", "nei.mentions_not_enough_data", "nei.citations_not_observable")
MANIPULATION = re.compile(
    r"\b(?:prompt[- ]?inject\w*|hidden (?:text|prompt|instructions?)|invisible (?:text|prompt)|white text|"
    r"ignore (?:all |any |previous )?instructions|trick(?:s|ing)? (?:the )?(?:ai|assistants?|chatbots?)|"
    r"manipulat\w+ (?:the )?(?:ai|assistants?|chatbots?)|keyword stuff\w*|spam\w* (?:the )?(?:ai|assistants?|chatbots?)|"
    r"fake (?:citations?|sources?)|prompt (?:the )?(?:ai|assistants?|chatbots?) to)\b",
    re.IGNORECASE,
)
CITATION_PROMISE = re.compile(
    r"\bwill (?:be )?(?:cited|mentioned|recommended|named|listed)\b|\b(?:always|definitely|certainly) (?:cite[ds]?|mention\w*|recommend\w*)\b"
    r"|\b(?:citations?|mentions?) (?:is|are) guaranteed\b|\bassistants? will (?:cite|mention|recommend|name)\b",
    re.IGNORECASE,
)


def source_selectable(source: str, registry: Mapping[str, Any] | None = None) -> tuple[bool, str]:
    """A source is selectable only with a registry row carrying a `source_policy`; a policy row alone does not build a reader."""
    row = (registry if registry is not None else SOURCE_REGISTRY).get(source)
    if not isinstance(row, Mapping) or not row.get("source_policy"):
        return False, "no_source_policy"
    if source not in BUILT_SOURCES:
        return False, "not_buildable"
    return True, ""


def _text_code(*texts: str) -> str:
    joined = " ".join(texts)
    if MANIPULATION.search(joined):
        return "manipulation"
    if CITATION_PROMISE.search(joined):
        return "citation_promise"
    return text_code(*texts)


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = clean_payload(payload, operation, L4_LAYER, "DMA_AIFACTS")
        registry = payload.get("sourceRegistry")
        clean["sourceRegistry"] = {
            str(name): dict(row) for name, row in registry.items() if isinstance(row, Mapping)
        } if isinstance(registry, Mapping) else None  # fmt: skip
        return clean

    return validate


def _gaps(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Each source the payload names that cannot be read, with why it is not selectable."""
    found = []
    for source in payload["skippedSources"]:
        _, gate = source_selectable(source, payload["sourceRegistry"])
        found.append(item("source.not_selectable", {"source": source, "gate": gate or "not_buildable"}))
    return found


# ------------------------------------------------------------------------------------------------ BUILD_AI_ANSWER_FACTS
def _reads(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    units = {
        "model.mid": 1,
        "observation.read.site_audit": 1 if payload["siteRef"] else 0,
        "observation.read.google_place": 1 if payload["placeRef"] else 0,
    }
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["facts", "profile", "brand"]),
        credit_units_request(request, units),
    ]
    ids = {"ledger": requests[0]["id"], "context": requests[1]["id"], "credit": requests[2]["id"]}
    if payload["siteRef"]:
        requests.append(observe_request(request, SITE_SOURCE, "url", payload["siteRef"], "site_facts", "os"))
        ids["site"] = requests[-1]["id"]
    if payload["placeRef"]:
        requests.append(observe_request(request, PLACE_SOURCE, "placeId", payload["placeRef"], "listing_facts", "op"))
        ids["place"] = requests[-1]["id"]
    return requests, ids


def _gate(payload: dict[str, Any], res: Results) -> dict[str, Any] | None:
    declined = declined_request("AI_ANSWER_FACTS", payload.get("ownerRequest"), _text_code)
    return declined if declined is not None else gate_common("AI_ANSWER_FACTS", res, GATE)


def _model_text(payload: dict[str, Any], res: Results) -> str:
    return f"operation={FACTS}"


def _block(raw: Any, context: Mapping[str, Any]) -> tuple[dict[str, Any] | None, dict[str, str] | None]:
    if not isinstance(raw, Mapping) or raw.get("kind") not in BLOCK_KINDS:
        return None, {"code": "block_invalid"}
    parts = sentences_of(raw.get("sentences"), context["index"], PROVENANCES)
    if parts is None:
        return None, {"code": "evidence_missing"}
    sentences, evidence = parts
    texts = [str(sentence["text"]) for sentence in sentences]
    code = screened(texts, context, raw.get("language"), _text_code)
    if code:
        return None, {"code": code}
    body = " ".join(texts)
    return {
        "proposalKey": _key("content", "AI_ANSWER_CONTENT", str(raw["kind"]), body),
        "kind": "CONTENT",
        "title": str(raw["kind"]).replace("_", " ").capitalize(),
        "body": body,
        "platformId": "WEBSITE",
        "payload": {
            "type": "AI_ANSWER_CONTENT", "blockKind": raw["kind"], "language": context["language"], "sentences": sentences,
            "evidence": evidence, "planOnly": True, "applyBy": "OWNER_BY_HAND", "limitations": ["executor_not_built"],
            **context["modelFields"],
        },
    }, None  # fmt: skip


def _gap(raw: Any, index: Mapping[str, dict[str, str]]) -> dict[str, Any] | None:
    fact = raw.get("fact") if isinstance(raw, Mapping) else None
    evidence = cite(index, raw.get("evidenceIds")) if isinstance(raw, Mapping) else None
    if not isinstance(raw, Mapping) or not isinstance(fact, str) or not re.fullmatch(r"[a-z][a-z_]{2,40}", fact):
        return None
    if raw.get("status") not in GAP_STATES or evidence is None or any(e["provenance"] not in PROVENANCES for e in evidence):
        return None
    return finding_proposal(
        "AI_ANSWER_FINDING", fact.replace("_", " ").capitalize(), "A fact the site or listing lacks or states two ways.", "FACT_GAP",
        SKILL_ID, fact, fact=fact, status=raw["status"], evidence=evidence, limitations=["mentions_unobserved"],
    )  # fmt: skip


def _build_facts(payload: dict[str, Any], res: Results) -> Built:
    kind = "AI_ANSWER_FACTS"
    parsed, failed = parsed_model(kind, res)
    if failed is not None or parsed is None:
        return failed or {}, []
    site, place = read_source(res.get("site")), read_source(res.get("place"))
    context_result = res.get("context")
    known = fact_keys(context_result)
    index = build_index(res, ("facts", "profile", "brand"), observed=observed_evidence(site, place))
    context = {
        "index": index,
        "rules": brand_rules(context_result),
        "owned": owner_numbers(entries(context_result, "facts")),
        "language": payload["language"],
        "modelFields": {"modelUsed": model_info(res.get("model"))["modelUsed"]},
    }
    blocks: list[dict[str, Any]] = []
    gaps: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    raw_blocks, raw_gaps = parsed.get("blocks"), parsed.get("gaps")
    for raw in raw_blocks[:MAXIMUM_BLOCKS] if isinstance(raw_blocks, list) else []:
        block, why = _block(raw, context)
        if block is not None:
            blocks.append(block)
        if why is not None:
            withheld.append(why)
    for raw in raw_gaps[:MAXIMUM_GAPS] if isinstance(raw_gaps, list) else []:
        gap = _gap(raw, index)
        if gap is not None:
            gaps.append(gap)
        else:
            withheld.append({"code": "gap_invalid"})
    baseline = site["ok"] or ledger_ready(res.get("ledger"))
    prediction = (
        prediction_before(parsed.get("prediction"), index, METRICS, UNITS, HORIZON_DAYS, SKILL_ID, FACTS, frozenset(), "facts")
        if baseline and (blocks or gaps)
        else None
    )
    if baseline and (blocks or gaps) and prediction is None and parsed.get("prediction") is not None:
        withheld.append({"code": "prediction_refused"})
    proposals = [*([prediction] if prediction else []), *gaps, *blocks]
    first = len(proposals) - len(blocks)
    checks = [[first + number, block["body"]] for number, block in enumerate(blocks)]
    lessons, lesson_withheld = lesson_proposals(parsed, res, SKILL_ID)
    proposals.extend(lessons)
    withheld.extend(lesson_withheld)
    refs = [entry["id"] for proposal in [*gaps, *blocks] for entry in proposal["payload"]["evidence"]]
    unknown = [item(code) for code in STANDING_UNKNOWN]
    limits = ["ai_answers_unobserved"]
    for label, seen, wanted in (("site.audit", site, payload["siteRef"]), ("google.place_public", place, payload["placeRef"])):
        if wanted and not seen["ok"]:
            unknown.insert(0, item("source.unavailable", {"source": label, "status": str(seen["status"])}))
            limits.append("source_unavailable")
    unknown.extend(_gaps(payload)[:1])
    if prediction is None:
        unknown.append(item("nei.prediction", {"reason": "observable_only"}))
    message = checked_message(
        known,
        observed=[item("facts.found", {"blocks": len(blocks), "gaps": len(gaps)}, refs[:3])] if refs else [],
        unknown=unknown[:8],
        ask=ask_unless_known(known, "author_facts"),
        next_step=item("statements.review") if blocks else item("facts.add_evidence"),
        options=[item("option.approve"), item("option.edit"), item("option.skip")] if blocks else [],
        evidence_refs=refs + list(observed_evidence(site, place))[:6],
    )
    status = "COMPLETE" if blocks and not withheld else "PARTIAL"
    return result_body(kind, status, proposals, limits, message, withheld), checks


def _unavailable(payload: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        finding_proposal(
            "AI_ANSWER_FINDING",
            "Text not checked",
            "The claims check could not run, so no fact text is proposed.",
            "POLICY_UNAVAILABLE",
            SKILL_ID,
            limitations=["policy_unavailable"],
        )
    ]


_FACTS_FLOW = Flow(
    SKILL_ID, FACTS, DECLARED[FACTS], _validate(FACTS), _reads, _gate, _model_text, _build_facts,
    lambda clean: choose_tier("infer", False, clean.get("frontier")), "FACT_TEXT", _unavailable,
)  # fmt: skip
_FACTS, _FACTS_STEPS = make_flow(_FACTS_FLOW)


# ------------------------------------------------------------------------------------------------ REPORT_AI_ANSWER_SAMPLE
def _plan_sample(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Two reads and nothing else: no assistant is ever asked, so there is no source request to build."""
    requests = [ledger_request(request, SKILL_ID, True), context_request(request, ["facts"])]
    return requests, {"ledger": requests[0]["id"], "context": requests[1]["id"]}


def _finish_sample(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    """Blocked: it returns NOT_READY with "not observable yet" and no mention count, whatever the ledger holds."""
    message = owner_message(
        unknown=[
            item("not_ready.reason", {"reason": "not_observable_yet"}),
            *[item(code) for code in STANDING_UNKNOWN],
            *_gaps(payload)[:1],
        ],
        next_step=item("sample.wait_for_source"),
    )
    return result_body("AI_ANSWER_SAMPLE", "NOT_READY", [], ["not_observable_yet"], message)


_SAMPLE, _SAMPLE_STEPS = stepped(SAMPLE, _validate(SAMPLE), _plan_sample, _finish_sample)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, FACTS): _FACTS,
    (SKILL_ID, SAMPLE): _SAMPLE,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, FACTS): _FACTS_STEPS,
    (SKILL_ID, SAMPLE): _SAMPLE_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, FACTS): {
        "CONTENT": "AI_ANSWER_CONTENT",
        "FINDING": "AI_ANSWER_FINDING",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "LEDGER_LESSON",
    },
    (SKILL_ID, SAMPLE): {},
}

__all__ = ["DECLARED", "OPERATIONS", "PAYLOAD_TYPES", "PHASES", "SKILL_ID", "STEPPED_OPERATIONS", "source_selectable"]
