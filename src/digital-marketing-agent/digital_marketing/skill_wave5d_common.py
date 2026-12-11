"""Shared building blocks of skills 10, 10B, 12 and P7: the checked input, one read of the site audit, the stepped flow with its
policy step, the frontier-tier rule, the sample calculator and the screens every drafted text passes."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §3, §4 and §7 of skills 10, 10b and 12
# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §3, §4 (SH5-1, SH5-3, SH5-4) and §7 of Skill P7
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R056 to WC218-R098 and WC218-R218 to WC218-R232
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import math
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from statistics import NormalDist
from typing import Any

from .operation import _key
from .owner_message import item, owner_message
from .skill_shared_a import NOT_OBSERVABLE_SOURCES
from .skill_shared_e import (
    MAX_POLICY_CHECKS,
    Checks,
    Direct,
    Request,
    Steps,
    checked_prediction,
    scope_denied,
    with_message_unknown,
)
from .skill_support_b import (
    Requester,
    error_of,
    guarded,
    held_code,
    observation,
    plain,
    policy_verdict,
    refuse_credentials,
    usable_data,
)
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    context_refs,
    cost_not_cleared,
    credit_decision,
    domain_layer,
    entries,
    is_number,
    model_json,
    model_request,
    model_unavailable,
    payload_language,
    pinned_layers,
    result_body,
)
from .skill_wave4f_common import NUMBER, fact_keys, gate_result, requested_sources, screen_text
from .skills import SkillInputDenied

FRONTIER_STEPS = frozenset({"infer", "explain", "simulate", "improve"})
# The cost model counts three frontier calls a month as the ceiling (record section 1.7, G10-6).
FRONTIER_CEILING = 3
# The two-proportion calculation at 80 percent power and 5 percent significance (launch defaults, record section 1.4).
POWER = 0.80
SIGNIFICANCE = 0.05
# Sources that no skill here builds, with the gate that keeps each unselectable (wave 2 section 3, wave 5 section 3).
EXTRA_GATES = {
    "search_console": "google_access_pending",
    "web.analytics": "google_access_pending",
    "web_analytics": "google_access_pending",
    "ai.assistant_sample": "not_buildable",
}
SITE_SOURCE = "site.audit"
PLACE_SOURCE = "google.place_public"
# The closed purposes of `observe.read` have no search or website value; set-up and health is the nearest (gap for the Architect).
OBSERVE_PURPOSE = "set_up_health"
_URL = re.compile(r"^https?://[^\s/]+(?:/\S*)?$")

GUARANTEE = re.compile(
    r"(?<!\w)(?:guarantee[sd]?|rank(?:s|ing)? (?:#|number )?1|top of google|first page of google|page one|number one|no\.? ?1|#1|"
    r"always (?:appear|show up|rank))(?!\w)",
    re.IGNORECASE,
)
REVIEW_OR_LINK = re.compile(
    r"\b(?:(?:buy|buying|purchase|purchasing|paid|pay for|order)\s+(?:\w+\s+){0,2}(?:reviews?|backlinks?|links)"
    r"|(?:fake|bought|purchased|incentivi[sz]ed|fabricated)\s+(?:\w+\s+){0,2}reviews?"
    r"|link (?:farm|scheme|exchange|swap|purchase|buying)s?|review (?:swap|exchange|farm)s?|\bpbn\b"
    r"|(?:write|post|leave|submit)\s+(?:a\s+)?(?:\w+\s+){0,2}reviews? (?:for|on behalf of))",
    re.IGNORECASE,
)
CREDENTIAL_OR_HOSTING = re.compile(
    r"\b(?:passwords?|passcodes?|log ?-?in details|credentials?|api keys?|cpanel|ftp|registrar (?:login|account))\b"
    r"|\b(?:register|registering|buy|buying) (?:a |the |your )?domain\b"
    r"|\b(?:we|waooaw)(?:'ll| will| can) host\b|\bhost(?:ing)? (?:it|your site|the site) for you\b",
    re.IGNORECASE,
)


# ------------------------------------------------------------------------------------------------ the model tier
def choose_tier(step: str, ranked_recommendation: bool, frontier: Any) -> str:
    """`mid`, unless the owner acts on the output as a ranked or simulated recommendation (an infer, explain, simulate or improve
    step, never reading, drafting or formatting) and fewer than the ceiling of frontier calls were used this month. An unknown count
    is `mid`."""
    if not isinstance(frontier, Mapping) or frontier.get("requested") is not True:
        return "mid"
    used = frontier.get("usedThisMonth")
    if step not in FRONTIER_STEPS or not ranked_recommendation or isinstance(used, bool) or not isinstance(used, int):
        return "mid"
    return "frontier" if 0 <= used < FRONTIER_CEILING else "mid"


def frontier_input(payload: Mapping[str, Any]) -> dict[str, Any] | None:
    raw = payload.get("frontier")
    if raw is None:
        return None
    used = raw.get("usedThisMonth") if isinstance(raw, Mapping) else None
    if not isinstance(raw, Mapping) or not isinstance(raw.get("requested"), bool) or isinstance(used, bool):
        raise SkillInputDenied("DMA_FRONTIER_INVALID")
    if used is not None and (not isinstance(used, int) or used < 0):
        raise SkillInputDenied("DMA_FRONTIER_INVALID")
    return {"requested": raw["requested"], "usedThisMonth": used}


# ------------------------------------------------------------------------------------------------ input
def _ref(value: Any, code: str, *, url: bool) -> str | None:
    if value is None:
        return None
    text = clean_text(value, 200)
    if text is None or (url and not _URL.fullmatch(text)):
        raise SkillInputDenied(code)
    return text


def clean_payload(payload: dict[str, Any], operation: str, l4: str, prefix: str) -> dict[str, Any]:
    """The checked part every operation shares: no credential anywhere, a language, pinned layers, an own site address, a place."""
    refuse_credentials({name: value for name, value in payload.items() if name != "toolResults"}, "payload")
    clean: dict[str, Any] = {"toolResults": payload["toolResults"]} if "toolResults" in payload else {}
    clean["operation"] = operation
    clean["language"] = payload_language(payload)
    clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), l4)
    clean["contextRefs"] = context_refs(payload)
    if payload.get("siteOwner", "OWNER") != "OWNER":
        raise SkillInputDenied(f"{prefix}_SITE_NOT_OWN")
    clean["siteRef"] = _ref(payload.get("siteRef"), f"{prefix}_SITE_INVALID", url=True)
    clean["placeRef"] = _ref(payload.get("placeRef"), f"{prefix}_PLACE_INVALID", url=False)
    clean["frontier"] = frontier_input(payload)
    request_text = payload.get("ownerRequest")
    clean["ownerRequest"] = None if request_text is None else clean_text(request_text, 300)
    if request_text is not None and clean["ownerRequest"] is None:
        raise SkillInputDenied(f"{prefix}_REQUEST_INVALID")
    clean["skippedSources"] = skipped_sources(payload, (SITE_SOURCE, PLACE_SOURCE))
    return clean


def skipped_sources(payload: Mapping[str, Any], built: Sequence[str]) -> list[str]:
    """Sources the payload names that this skill never reads; each becomes a "not observable yet" line, never a request."""
    return [source for source in dict.fromkeys(requested_sources(payload)) if source not in built]


def source_gaps(sources: Sequence[str]) -> list[dict[str, Any]]:
    return [
        item(
            "source.not_observable_yet",
            {"source": source, "gate": NOT_OBSERVABLE_SOURCES.get(source, EXTRA_GATES.get(source, "not_selectable"))},
        )
        for source in sources
    ]


# ------------------------------------------------------------------------------------------------ one observed source
def observe_request(request: Request, source: str, target_key: str, ref: str, question: str, suffix: str) -> dict[str, Any]:
    args = {
        "source": source,
        "target": {target_key: ref},
        "question": question,
        "purpose": OBSERVE_PURPOSE,
        "window": {"days": 90},
    }
    return request("observe.read", args, "read", f"read {source} for this relationship", False, suffix)


def read_source(result: Any) -> dict[str, Any]:
    """What one `observe.read` answered: facts by key with their evidence and date, or the plain reason there are none."""
    got = observation(result) if result is not None else None
    data = usable_data(result)
    if got is None or not got[1]:
        status = plain(data.get("status"), 40) if data and data.get("status") else error_of(result)
        return {"ok": False, "status": status or "missing", "facts": {}, "observedAt": "", "evidence": {}}
    facts, observed_at = got
    evidence = {
        str(fact["evidence"]): {"id": str(fact["evidence"]), "provenance": "OBSERVED", "observedAt": observed_at}
        for fact in facts.values()
    }
    return {"ok": True, "status": "ok", "facts": facts, "observedAt": observed_at, "evidence": evidence}


def observed_evidence(*seen: Mapping[str, Any]) -> dict[str, dict[str, str]]:
    merged: dict[str, dict[str, str]] = {}
    for one in seen:
        merged.update(one["evidence"])
    return merged


def fact_value(seen: Mapping[str, Any], key: str) -> Any:
    fact = seen["facts"].get(key)
    return fact.get("value") if isinstance(fact, Mapping) else None


def fact_ref(seen: Mapping[str, Any], key: str) -> str | None:
    fact = seen["facts"].get(key)
    return str(fact["evidence"]) if isinstance(fact, Mapping) and fact.get("evidence") else None


def owner_fact(res: Results, key: str) -> dict[str, Any] | None:
    return next((entry for entry in entries(res.get("context"), "facts") if entry.get("key") == key), None)


_NOT_MET = (False, "no", "none", "false", "0", 0)


def fact_met(res: Results, key: str) -> bool:
    """A fact the platform returned and that does not say "no": an absent fact is "not met", never assumed."""
    entry = owner_fact(res, key)
    return entry is not None and entry.get("value") not in _NOT_MET


def gate_common(kind: str, res: Results, required: Sequence[tuple[str, str]]) -> dict[str, Any] | None:
    """The terminal gates every operation shares: a read the platform refused as out of scope, then each named fact in order
    (NOT_READY naming the first one missing and asking for it), then the cost decision."""
    denied = scope_denied(kind, res)
    if denied is not None:
        return denied
    known = fact_keys(res.get("context"))
    for key, reason in required:
        if not fact_met(res, key):
            return gate_result(kind, reason, item(f"ask.{key}"), known - {key})
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, [])
    return None


def declined_request(kind: str, text: Any, screen: Callable[[str], str]) -> dict[str, Any] | None:
    """An owner request that asks for what a guard rail forbids is declined with its reason; nothing is proposed from it."""
    if not isinstance(text, str) or not text.strip():
        return None
    code = screen(text)
    if not code:
        return None
    message = owner_message(unknown=[item("limit.request_declined", {"reason": code})], next_step=item("request.reword"))
    return result_body(kind, "PARTIAL", [], [code], message, [{"code": code}])


def parsed_model(kind: str, res: Results) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """The model's JSON, or (None, the PARTIAL result that says the model could not answer)."""
    parsed = model_json(res.get("model"))
    if parsed is None:
        return None, model_unavailable(kind, res.get("model"), [])
    return parsed, None


def prediction_before(
    raw: Any,
    index: Mapping[str, dict[str, str]],
    metrics: tuple[str, ...],
    units: frozenset[str],
    horizon_days: int,
    skill_id: str,
    operation: str,
    forbidden: frozenset[str],
    *key_parts: str,
) -> dict[str, Any] | None:
    """A PREDICTION range whose basis cites evidence the platform returned and none of the ids in `forbidden`."""
    basis = raw.get("basisIds") if isinstance(raw, Mapping) else None
    if isinstance(basis, list) and forbidden & {str(value) for value in basis}:
        return None
    return checked_prediction(raw, index, metrics, units, horizon_days, skill_id, operation, *key_parts)


# ------------------------------------------------------------------------------------------------ screens
def text_code(*texts: str) -> str:
    """The reason a drafted text is not proposed, or an empty string: a promise of rank or appearance, a fake review or a bought link."""
    joined = " ".join(texts)
    if GUARANTEE.search(joined):
        return "rank_promise"
    if REVIEW_OR_LINK.search(joined):
        return "review_or_link"
    return ""


def screened(texts: Sequence[str], context: Mapping[str, Any], raw_language: Any, check: Callable[..., str] | None = None) -> str:
    """The reason a drafted text is not proposed, or an empty string: the skill's own guard first (a promise of rank, a fake review),
    then language, brand voice, claims and figures the owner never gave (a bare number counts as a figure)."""
    found = (check or text_code)(*texts) or screen_text(
        list(texts), language=context["language"], raw_language=raw_language, rules=context["rules"], owned=context["owned"]
    )
    if found:
        return found
    numbers = {float(number) for text in texts for number in NUMBER.findall(text)}
    return "figure_not_owner" if numbers - set(context["owned"]) else ""


def sentences_of(
    raw: Any, index: Mapping[str, dict[str, str]], provenances: frozenset[str] | None = None
) -> tuple[list[dict[str, Any]], list[dict[str, str]]] | None:
    """Sentences each with the fact ids behind it. None when one has no fact id, cites an id the platform did not return, or
    (when `provenances` is given) rests on a fact of another provenance: the text is then not proposed."""
    if not isinstance(raw, list) or not raw or len(raw) > 12:
        return None
    sentences: list[dict[str, Any]] = []
    evidence: dict[str, dict[str, str]] = {}
    for entry in raw:
        text = clean_text(entry.get("text"), 300) if isinstance(entry, Mapping) else None
        found = cite(index, entry.get("factIds")) if isinstance(entry, Mapping) else None
        if text is None or found is None:
            return None
        if provenances is not None and any(fact["provenance"] not in provenances for fact in found):
            return None
        sentences.append({"text": text, "factIds": [fact["id"] for fact in found]})
        evidence.update({fact["id"]: fact for fact in found})
    return sentences, list(evidence.values())


def content_proposal(
    payload_type: str, platform: str, title: str, sentences: Sequence[Mapping[str, Any]], *key_parts: str, **fields: Any
) -> dict[str, Any]:
    text = " ".join(str(sentence["text"]) for sentence in sentences)
    return {
        "proposalKey": _key("content", payload_type, *key_parts, text),
        "kind": "CONTENT",
        "title": title[:160],
        "body": text,
        "platformId": platform,
        "payload": {"type": payload_type, "sentences": [dict(sentence) for sentence in sentences], "planOnly": True, **fields},
    }


# ------------------------------------------------------------------------------------------------ the sample calculator
def required_sample_per_variant(baseline_rate: float, relative_lift: float) -> int | None:
    """Visits each variant needs for a test to tell a real lift from chance: the standard two-proportion calculation at 80 percent
    power and 5 percent significance, from the owner's baseline rate (0 to 1) and the smallest relative lift worth acting on.
    None when either figure cannot give a valid test."""
    if not (0 < baseline_rate < 1) or relative_lift <= 0:
        return None
    treated = baseline_rate * (1 + relative_lift)
    if treated >= 1:
        return None
    normal = NormalDist()
    z_significance = normal.inv_cdf(1 - SIGNIFICANCE / 2)
    z_power = normal.inv_cdf(POWER)
    pooled = (baseline_rate + treated) / 2
    spread = z_significance * math.sqrt(2 * pooled * (1 - pooled)) + z_power * math.sqrt(
        baseline_rate * (1 - baseline_rate) + treated * (1 - treated)
    )
    return math.ceil(spread**2 / (treated - baseline_rate) ** 2)


# ------------------------------------------------------------------------------------------------ the policy step
def policy_args(kind: str, language: str, text: str) -> dict[str, Any]:
    return {
        "kind": kind,
        "channel": "google",
        "content": {"language": language, "text": text[:10000] or "none"},
        "context": {"checks": "claims.domain"},
    }


def _system_hold(result: Any, verdict: str) -> bool:
    data = usable_data(result)
    return (
        data is None
        or verdict == "HOLD_SYSTEM"
        or data.get("code") == "policy_service_unavailable"
        or data.get("systemHold") is True
    )


def apply_policy(
    output: dict[str, Any],
    checks: Checks,
    results: Mapping[str, Any],
    rule_kind: str,
    unavailable: Callable[[dict[str, Any]], list[dict[str, Any]]] | None,
    state: Mapping[str, Any],
) -> dict[str, Any]:
    """Only an ALLOW keeps a text; any other verdict, a missing check or a service hold withholds it (fail closed). A check is
    `[index, text]` or `[index, text, linked indices]`: the linked proposals go with the text. A service hold leaves a FINDING
    without text in its place, and a range about text nobody will see is dropped."""
    proposals = list(output["proposals"])
    withheld = list(output["withheld"])
    removed: set[int] = set()
    held = 0
    held_by_system = False
    for entry in checks:
        index = int(entry[0])
        name = f"policy_{index}"
        result = results.get(name)
        verdict, rule_set = policy_verdict(result)
        raw = usable_data(result)
        system = _system_hold(result, str(raw.get("verdict")) if raw else "")
        code = "policy_unavailable" if system else held_code(verdict)
        if code is not None:
            removed.add(index)
            removed.update(int(linked) for linked in (entry[2] if len(entry) > 2 else []))
            withheld.append({"code": code})
            held += 1
            held_by_system = held_by_system or system
            continue
        verdict_id = plain((result.get("id") if isinstance(result, Mapping) else None) or name, 64)
        proposals[index]["payload"]["policy"] = {
            "kind": rule_kind,
            "verdict": verdict,
            "ruleSetVersion": rule_set,
            "verdictId": verdict_id,
        }
        proposals[index]["payload"]["policyVerdictId"] = verdict_id
    proposals = [proposal for number, proposal in enumerate(proposals) if number not in removed]
    output["withheld"] = withheld
    if held:
        if not any(_bears_text(proposal) for proposal in proposals):
            proposals = [proposal for proposal in proposals if proposal["kind"] != "PREDICTION"]
        if held_by_system and unavailable is not None:
            proposals.extend(unavailable(dict(state)))
        with_message_unknown(output, item("limit.policy_held", {"count": held}))
        message = output["ownerMessage"]
        if not any(_bears_text(proposal) for proposal in proposals):
            message["nextStep"] = item("policy.try_again_later")
            message["options"] = []
        if output["status"] == "COMPLETE":
            output["status"] = "PARTIAL"
    output["proposals"] = proposals
    return output


def _bears_text(proposal: Mapping[str, Any]) -> bool:
    """A proposal that carries text the owner would put on her site: page text, or a change package with its new words."""
    return bool(proposal["kind"] == "CONTENT" or proposal["payload"].get("type") == "CHANGE_PACKAGE")


# ------------------------------------------------------------------------------------------------ the stepped flow
Built = tuple[dict[str, Any], Checks]


@dataclass(frozen=True)
class Flow:
    """One operation: reads, a terminal gate, one governed model call at the tier the skill chose, then one policy check per text."""

    skill_id: str
    operation: str
    declared: Mapping[str, bool]
    validate: Callable[[dict[str, Any]], dict[str, Any]]
    reads: Callable[[dict[str, Any], Request], tuple[list[dict[str, Any]], dict[str, str]]]
    gate: Callable[[dict[str, Any], Results], dict[str, Any] | None]
    model_text: Callable[[dict[str, Any], Results], str]
    build: Callable[[dict[str, Any], Results], Built]
    tier: Callable[[dict[str, Any]], str]
    policy_kind: str = "PAGE_TEXT"
    unavailable: Callable[[dict[str, Any]], list[dict[str, Any]]] | None = None


def make_flow(flow: Flow) -> tuple[Direct, Steps]:
    """The 1.0.0 form (`direct`) and the (start, resume) pair of one operation; state is JSON only."""

    def finish_with_checks(clean: dict[str, Any], output: dict[str, Any], checks: Checks) -> dict[str, Any]:
        if len(checks) > MAX_POLICY_CHECKS:
            # A skill caps its texts at the limit; one more would go out unchecked, so this is a defect, never a pass.
            raise SkillInputDenied("DMA_POLICY_CHECK_LIMIT")
        if not checks:
            return output
        requester = Requester(flow.declared, 3)
        requests = [
            requester(
                "policy.check", policy_args(flow.policy_kind, str(clean["language"]), str(entry[1])), "none",
                "check the exact text for claims", False, f"p{entry[0]}",
            )
            for entry in checks
        ]  # fmt: skip
        ids = {f"policy_{entry[0]}": request["id"] for entry, request in zip(checks, requests, strict=True)}
        state = {"op": flow.operation, "step": 3, "payload": clean, "output": output, "checks": checks, "ids3": ids}
        return {"state": state, "tool_requests": requests}

    def start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
        clean = flow.validate(payload)
        requests, ids = flow.reads(clean, guarded(request))
        if not requests:
            return None
        return {"state": {"op": flow.operation, "step": 1, "payload": clean, "ids": ids}, "tool_requests": requests}

    def resume(state: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        clean = state["payload"]
        if state["step"] == 1:
            results = {name: by_id[request_id] for name, request_id in state["ids"].items() if request_id in by_id}
            done = flow.gate(clean, results)
            if done is not None:
                return done
            tier = flow.tier(clean)
            call = model_request(Requester(flow.declared, 2), clean, tier, flow.model_text(clean, results))
            return {
                "state": {"op": flow.operation, "step": 2, "payload": clean, "stored": results, "ids2": {"model": call["id"]}},
                "tool_requests": [call],
            }
        if state["step"] == 2:
            results = dict(state["stored"])
            model = by_id.get(state["ids2"]["model"])
            if model is not None:
                results["model"] = model
            output, checks = flow.build(clean, results)
            return finish_with_checks(clean, output, checks)
        policy_results = {name: by_id[request_id] for name, request_id in state["ids3"].items() if request_id in by_id}
        return apply_policy(dict(state["output"]), state["checks"], policy_results, flow.policy_kind, flow.unavailable, clean)

    def direct(payload: dict[str, Any]) -> dict[str, Any]:
        clean = flow.validate(payload)
        supplied = clean.get("toolResults", {})
        results = (
            {name: value for name, value in supplied.items() if isinstance(value, dict)} if isinstance(supplied, dict) else {}
        )
        done = flow.gate(clean, results)
        if done is not None:
            return done
        output, checks = flow.build(clean, results)
        return apply_policy(output, checks, results, flow.policy_kind, flow.unavailable, clean) if checks else output

    return direct, (start, resume)


__all__ = [
    "FRONTIER_CEILING",
    "PLACE_SOURCE",
    "SITE_SOURCE",
    "Built",
    "Flow",
    "apply_policy",
    "choose_tier",
    "clean_payload",
    "content_proposal",
    "declined_request",
    "fact_met",
    "fact_ref",
    "fact_value",
    "frontier_input",
    "gate_common",
    "is_number",
    "make_flow",
    "observe_request",
    "observed_evidence",
    "owner_fact",
    "parsed_model",
    "prediction_before",
    "read_source",
    "required_sample_per_variant",
    "sentences_of",
    "skipped_sources",
    "source_gaps",
    "text_code",
]
