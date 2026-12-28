"""Skill BR, brand identity kit: three kit options from the owner's own words, template specs from the approved kit, and a text-only consistency check."""

# Implements: architecture/reference/components/dma-skills-wave-6-pack.md §Skill BR (SK-BR-R001 to SK-BR-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R113 to WC218-R126
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_studio_e import (
    PROTECTED_KEYS,
    Request,
    artifact_of,
    common_payload,
    compact_ledger,
    cost_stop,
    credit_read,
    estimate_read,
    independent,
    not_ready_result,
    pending,
    policy_read,
    prediction_of,
    render_handles,
    say,
    screening_carry,
    staged,
    stopped,
    text_problem,
    trim_index,
)
from .skill_wave3_common import (
    CHANNELS,
    Results,
    clean_text,
    context_request,
    credit_request,
    entries,
    finding_proposal,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    result_body,
)
from .skill_wave4f_common import build_index, fact_keys, policy_args, review_result
from .skills import SkillInputDenied

SKILL_ID = "BRAND_IDENTITY_KIT"
L4_LAYER = "skill_brand_kit@1"
HORIZON_DAYS = 30
METRIC = "on_brand_share"
OPTIONS = 3
PROPOSE, BUILD, CHECK = "PROPOSE_BRAND_KIT_OPTIONS", "BUILD_BRAND_TEMPLATES", "CHECK_BRAND_CONSISTENCY"
KINDS = {PROPOSE: "BRAND_KIT_OPTIONS", BUILD: "BRAND_TEMPLATES", CHECK: "BRAND_CONSISTENCY_CHECK"}
TEMPLATE_TYPES = ("post", "story", "reel_cover", "card", "flyer")
MODES = frozenset({"NEW", "REFRESH"})
LOGO_SOURCES = frozenset({"OWNER_DESCRIBED", "NONE", "WORDMARK_TEXT"})
ROLES = frozenset({"heading", "body", "accent"})
OWNER_PROVENANCE = frozenset({"OWNER_SAID", "OWNER", "SAID"})
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
# WC-229 P1.6: words that state a certification, a result or a comparison. English cues only; the platform's claims check does the refusing, this only makes the
# claim visible to it with the evidence the owner's own facts really give.
CLAIM_CUES = (
    (
        re.compile(
            r"\b(?:iso[- ]?\d*|certified|certification|accredited|licensed|licenced|award[- ]winning|authori[sz]ed (?:dealer|partner|service))\b",
            re.I,
        ),
        "CERTIFICATION",
    ),
    (re.compile(r"(?:#\s?1\b|\bno\.?\s?1\b|\bnumber one\b|\bbest[- ]selling\b|\bguaranteed results?\b)", re.I), "PERFORMANCE"),
    (re.compile(r"\b(?:better than|cheaper than|top[- ]rated|best in)\b", re.I), "COMPARATIVE"),
    (
        re.compile(r"\b(?:testimonials?|our (?:clients|customers|patients) say|what (?:clients|customers|patients) say)\b", re.I),
        "TESTIMONIAL",
    ),
)
CLAIM_KINDS = frozenset(
    {"CERTIFICATION", "RIGHTS", "PERFORMANCE", "COMPARATIVE", "TESTIMONIAL", "PERSON_LIKENESS", "MINOR", "OTHER"}
)
CONSENT_KEYS = frozenset({"consent", "testimonial_consent", "likeness_consent"})
GUARDIAN_KEYS = frozenset({"guardian_consent"})
DOCUMENT_KEYS = frozenset({"certificate", "certification", "document", "registration"})
LICENCE_KEYS = frozenset({"licence", "license"})
ITEM_ID = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
COLOUR_WORDS = frozenset(
    {
        "red", "orange", "yellow", "green", "blue", "purple", "pink", "teal", "maroon", "navy", "gold", "silver", "black",
        "white", "grey", "gray", "brown", "beige", "cream", "ivory", "turquoise", "magenta", "violet", "lavender", "coral",
        "peach", "mint", "saffron", "olive", "burgundy",
    }
)  # fmt: skip
WORD = re.compile(r"[a-z]+")
STANDING_LIMITS = ["look_unread", "competitor_styles_unread", "engagement_unread", "logo_file_off"]
STANDING_UNKNOWN = ["nei.current_look", "nei.competitor_styles", "nei.look_engagement", "nei.logo_file", "limit.apply_by_hand"]
TOOLS = {
    PROPOSE: frozenset({"context.read", "ledger.read", "credit.estimate", "llm.complete", "policy.check"}),
    BUILD: frozenset({"context.read", "credit.estimate", "llm.complete", "media.estimate", "media.render", "policy.check"}),
    CHECK: frozenset({"ledger.read", "context.read", "credit.estimate", "llm.complete"}),
}


# ------------------------------------------------------------------------------------------------ input and gates
def _words(value: Any, limit: int, maximum: int) -> list[str]:
    found = value if isinstance(value, list) else []
    return [text for text in (clean_text(entry, maximum) for entry in found[:limit]) if text is not None]


def _kit(raw: Any) -> dict[str, Any] | None:
    """The kit the owner approved, as the platform passes it in: a reference, its colour names, tone rules and the artifact."""
    if not isinstance(raw, Mapping) or raw.get("approved") is not True:
        return None
    ref = clean_text(raw.get("ref"), 120)
    if ref is None:
        return None
    return {
        "ref": ref,
        "title": clean_text(raw.get("title"), 80),
        "paletteNames": _words(raw.get("paletteNames"), 8, 40),
        "avoidWords": [word.lower() for word in _words(raw.get("avoidWords"), 10, 40)],
        "artifact": artifact_of(raw),
    }


def _items(raw: Any) -> list[dict[str, Any]]:
    """New proposals to check: their id, the day the platform showed them, their text and the colour names of their brief."""
    found = raw if isinstance(raw, list) else []
    items: list[dict[str, Any]] = []
    for entry in found[:20]:
        if not isinstance(entry, Mapping):
            continue
        ident, text, when = entry.get("id"), clean_text(entry.get("text"), 600), clean_text(entry.get("observedAt"), 40)
        if not isinstance(ident, str) or not ITEM_ID.fullmatch(ident) or text is None or when is None:
            continue
        brief = entry.get("briefColours")
        items.append({"id": ident, "text": text, "observedAt": when, "briefColours": _words(brief, 8, 40)})
    return items


def _answer(raw: Any) -> dict[str, str] | None:
    """The owner's own "on brand" answer: an id, yes, partly or no, and the day she gave it."""
    if not isinstance(raw, Mapping):
        return None
    ident, answer, when = raw.get("id"), raw.get("answer"), clean_text(raw.get("observedAt"), 40)
    if not isinstance(ident, str) or not ITEM_ID.fullmatch(ident) or answer not in {"yes", "partly", "no"} or when is None:
        return None
    return {"id": ident, "answer": str(answer), "observedAt": when}


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        clean = common_payload(payload, operation, L4_LAYER)
        channel = payload.get("channel", "instagram")
        if channel not in CHANNELS:
            raise SkillInputDenied("DMA_BR_CHANNEL_INVALID")
        clean["channel"] = channel
        clean["logoRequest"] = "AI_MADE" if payload.get("logoRequest") == "AI_MADE" else None
        if operation == PROPOSE:
            mode = payload.get("mode", "NEW")
            if mode not in MODES:
                raise SkillInputDenied("DMA_BR_MODE_INVALID")
            clean["mode"] = mode
            return clean
        clean["kit"] = _kit(payload.get("kit"))
        if operation == BUILD:
            wanted = payload.get("samples", 0)
            if not isinstance(wanted, int) or isinstance(wanted, bool) or not 0 <= wanted <= len(TEMPLATE_TYPES):
                raise SkillInputDenied("DMA_BR_SAMPLES_INVALID")
            artifact = clean["kit"]["artifact"] if clean["kit"] else None
            clean["samples"] = wanted if artifact else 0
            clean["samplesAsked"] = wanted
            types = _words(payload.get("templates"), len(TEMPLATE_TYPES), 20)
            clean["templates"] = [name for name in types if name in TEMPLATE_TYPES] or list(TEMPLATE_TYPES)
        else:
            clean["items"] = _items(payload.get("items"))
            clean["onBrandAnswer"] = _answer(payload.get("onBrandAnswer"))
        return clean

    return validate


def _gate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any] | None]:
    kind = KINDS[operation]

    def gate(payload: dict[str, Any]) -> dict[str, Any] | None:
        """Readiness without a tool. An AI-made logo is never offered while no clash check exists; templates need an approved kit."""
        if payload["logoRequest"] == "AI_MADE":
            finding = finding_proposal(
                "BRAND_DRIFT", "Not available yet", "An AI-made logo is not offered.", "NOT_AVAILABLE", "ai_logo"
            )
            message = say(unknown=[item("limit.ai_logo_not_available")], next_step="logo.describe_or_wordmark")
            return result_body(kind, "PARTIAL", [finding], ["ai_logo_off"], message)
        if operation != PROPOSE and payload["kit"] is None:
            return not_ready_result(kind, "kit_not_approved", "ask.approve_kit")
        return None

    return gate


def _colours(text: str) -> set[str]:
    return {word for word in WORD.findall(text.lower()) if word in COLOUR_WORDS}


def _kit_colours(names: list[str]) -> set[str]:
    return {colour for name in names for colour in _colours(name)}


# ------------------------------------------------------------------------------------------------ plans
def _plan_propose(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    return [
        context_request(request, ["facts", "profile", "brand", "approved_offers"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
    ]


def _plan_build(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    samples = payload["samples"]
    items: list[dict[str, Any]] = [{"componentId": "model.mid", "units": 1}]
    args: dict[str, Any] = {"items": items}
    requests = [context_request(request, ["facts", "brand"])]
    if samples:
        artifact = payload["kit"]["artifact"]["artifactId"]
        items.append({"componentId": "media.image", "units": samples})
        args["ladder"] = {"rung": "preview", "approvedSketchArtifactId": artifact, "retryNumber": 0}
    requests.append(request("credit.estimate", args, "none", "estimate before the model call and the samples", True, "e"))
    if samples:
        wanted = {
            "kind": "image",
            "count": samples,
            "rung": "preview",
            "briefArtifactId": payload["kit"]["artifact"]["artifactId"],
        }
        requests.append(request("media.estimate", wanted, "none", "estimate of the sample round", False, "x"))
    return requests


def _plan_check(payload: dict[str, Any], request: Request) -> list[dict[str, Any]]:
    return [ledger_request(request, SKILL_ID, True), context_request(request, ["facts", "brand"]), credit_request(request, "mid")]


def _facts_gate(kind: str, context: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """Without anything the owner said about her business there is nothing to build a kit from: one question."""
    if any(entry.get("provenance") in OWNER_PROVENANCE for entry in entries(context, "facts")):
        return None
    return not_ready_result(kind, "owner_facts_missing", "ask.business_facts")


def _fact_map(context: Mapping[str, Any] | None) -> dict[str, dict[str, str]]:
    """What a later step may need of a fact: its key, value and state. A hundred at most, nothing else."""
    known: dict[str, dict[str, str]] = {}
    for kind in ("facts", "profile"):
        for entry in entries(context, kind):
            value = entry.get("value")
            known.setdefault(
                str(entry["id"]),
                {
                    "key": str(entry.get("key", "")),
                    "value": str(value)[:120] if value is not None else "",
                    "state": str(entry.get("state", "")),
                    "provenance": str(entry.get("provenance", "")),
                },
            )
    return dict(list(known.items())[:100])


# ------------------------------------------------------------------------------------------------ kit options
def _owner_evidence(index: Mapping[str, dict[str, str]], raw: Any) -> list[dict[str, str]]:
    """The owner's own words an element cites: only entries the platform returned, with provenance OWNER_SAID, and their date."""
    ids = raw if isinstance(raw, list) else []
    return [
        index[value]
        for value in ids[:10]
        if isinstance(value, str) and value in index and index[value]["provenance"] == "OWNER_SAID"
    ]


def _element(
    text: Any, raw_ids: Any, index: Mapping[str, dict[str, str]], maximum: int
) -> tuple[dict[str, Any] | None, list[dict[str, str]]]:
    """One part of an option: its words, and either the owner's words it cites or the mark that it is only proposed."""
    clean = clean_text(text, maximum)
    if clean is None:
        return None, []
    evidence = _owner_evidence(index, raw_ids)
    return {
        "text": clean,
        "source": "OWNER_SAID" if evidence else "PROPOSED",
        "evidenceRefs": [entry["id"] for entry in evidence],
    }, evidence


def _mappings(value: Any, limit: int) -> list[Mapping[str, Any]]:
    return [entry for entry in value[:limit] if isinstance(entry, Mapping)] if isinstance(value, list) else []


def _protected(entry: Mapping[str, str] | None) -> bool:
    """A fact the kit may not change: confirmed or verified, one of the identity details, or one nobody can vouch for."""
    return entry is None or entry["state"] in {"CONFIRMED", "VERIFIED"} or entry["key"] in PROTECTED_KEYS


def _basis(entry: Mapping[str, str], fact: Mapping[str, str] | None) -> str | None:
    """What kind of support one cited record gives, from the platform's own record and never from the model: a verified document or licence fact is that;
    a record the platform observed is OBSERVED; the owner's words are OWNER_SAID; anything inferred supports nothing."""
    key, state = (fact or {}).get("key", ""), (fact or {}).get("state", "")
    if state == "VERIFIED" and key in DOCUMENT_KEYS:
        return "DOCUMENT"
    if state == "VERIFIED" and key in LICENCE_KEYS:
        return "LICENCE"
    if state == "VERIFIED" and key in CONSENT_KEYS:
        return "CONSENT_RECORD"
    if state == "VERIFIED" and key in GUARDIAN_KEYS:
        return "GUARDIAN_CONSENT"
    if entry["provenance"] == "OBSERVED":
        return "OBSERVED"
    return "OWNER_SAID" if entry["provenance"] in OWNER_PROVENANCE else None


def _evidence_of(refs: Any, index: Mapping[str, dict[str, str]], facts: Mapping[str, Mapping[str, str]]) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    for ref in (refs if isinstance(refs, list) else [])[:10]:
        if isinstance(ref, str) and ref in index and (basis := _basis(index[ref], facts.get(ref))) is not None:
            found.append({"ref": ref, "basis": basis})
    return found


def _claims(
    raw: Any,
    words: list[str],
    cited: Mapping[str, dict[str, str]],
    index: Mapping[str, dict[str, str]],
    facts: Mapping[str, Mapping[str, str]],
) -> tuple[list[dict[str, Any]], bool]:
    """The claims an option makes: those the model declared (a closed kind; evidence only from records the platform returned, with the support each really gives)
    and those its words state that it did not declare (a certification, a result, a comparison), with the evidence in the owner's own facts that contains the
    words. False when a declared claim is malformed: the option is withheld rather than guessed at. An empty list means the option states none."""
    claims: list[dict[str, Any]] = []
    for entry in _mappings(raw, 8):
        kind, text = entry.get("kind"), clean_text(entry.get("text"), 300)
        if kind not in CLAIM_KINDS or text is None:
            return [], False
        claims.append({"kind": kind, "text": text, "evidence": _evidence_of(entry.get("evidenceIds"), index, facts)})
    declared = {claim["kind"] for claim in claims}
    sentence = " ".join(words)
    for pattern, kind in CLAIM_CUES:
        match = pattern.search(sentence)
        if match is None or kind in declared:
            continue
        support = [
            ref for ref, fact in facts.items() if ref in cited and match.group(0).lower() in str(fact.get("value", "")).lower()
        ]
        stated = next((word for word in words if pattern.search(word)), match.group(0))
        claims.append({"kind": kind, "text": stated[:300], "evidence": _evidence_of(support, index, facts)})
    return claims, True


def _option(
    raw: Any, payload: Mapping[str, Any], carry: Mapping[str, Any], info: Mapping[str, str]
) -> tuple[dict[str, Any] | None, list[str]]:
    """One kit option from the model's answer, or None and the plain codes of what was refused or left out."""
    if not isinstance(raw, Mapping):
        return None, ["option_invalid"]
    index, facts = carry["index"], carry["facts"]
    title = clean_text(raw.get("title"), 80)
    if title is None:
        return None, ["option_invalid"]
    if any(_protected(facts.get(str(entry.get("factId")))) for entry in _mappings(raw.get("factChanges"), 10)):
        return None, ["verified_fact_edit"]
    logo = raw.get("logoRule")
    source = logo.get("source") if isinstance(logo, Mapping) else None
    logo_evidence = _owner_evidence(index, logo.get("evidenceIds")) if isinstance(logo, Mapping) else []
    if source not in LOGO_SOURCES or (source == "OWNER_DESCRIBED" and not logo_evidence):
        return None, ["logo_not_allowed"]
    withheld: list[str] = []
    evidence: dict[str, dict[str, str]] = {entry["id"]: entry for entry in logo_evidence}
    palette: list[dict[str, Any]] = []
    for entry in _mappings(raw.get("paletteNames"), 6):
        element, cited = _element(entry.get("name"), entry.get("evidenceIds"), index, 40)
        if element is None:
            continue
        palette.append({"name": element["text"], "source": element["source"], "evidenceRefs": element["evidenceRefs"]})
        hex_value = entry.get("hex")
        # A colour value is kept only when the owner's own cited words hold it.
        if isinstance(hex_value, str) and HEX.fullmatch(hex_value):
            if any(hex_value.lower() in facts.get(ref, {}).get("value", "").lower() for ref in element["evidenceRefs"]):
                palette[-1]["hex"] = hex_value
        evidence.update({found["id"]: found for found in cited})
    tone: list[dict[str, Any]] = []
    lines: list[dict[str, Any]] = []
    for target, name, limit in ((tone, "toneRules", 5), (lines, "exampleLines", 4)):
        for entry in _mappings(raw.get(name), limit):
            element, cited = _element(entry.get("text"), entry.get("evidenceIds"), index, 160)
            if element is not None:
                target.append(element)
                evidence.update({found["id"]: found for found in cited})
    roles = _roles(raw.get("typeRoles"), facts, withheld)
    changed = _words(raw.get("whatChanged"), 4, 160)
    if len(palette) < 2 or not tone or not lines:
        return None, ["option_invalid"]
    if not evidence:
        return None, ["evidence_missing"]
    words = [title, *(entry["name"] for entry in palette), *(entry["text"] for entry in [*tone, *lines]), *changed]
    problem = text_problem(words, carry, payload["language"], raw.get("language"))
    if problem:
        return None, [problem]
    claims, well_formed = _claims(
        raw.get("claims"), [title, *(entry["text"] for entry in [*tone, *lines])], evidence, index, facts
    )
    if not well_formed:
        return None, ["claim_invalid"]
    logo_payload: dict[str, Any] = {"source": source, "evidenceRefs": [entry["id"] for entry in logo_evidence]}
    if source == "WORDMARK_TEXT":
        logo_payload["text"] = clean_text(logo.get("text"), 80) if isinstance(logo, Mapping) else None
    return {
        "type": "BRAND_KIT_OPTION",
        "title": title,
        "mode": payload["mode"],
        "paletteNames": palette,
        "typeRoles": roles,
        "toneRules": tone,
        "logoRule": logo_payload,
        "exampleLines": lines,
        "whatChanged": changed,
        "evidence": list(evidence.values()),
        "limitations": [*STANDING_LIMITS],
        "policyVerdict": None,
        **dict(info),
        **({"claims": claims} if claims else {}),
    }, withheld


def _roles(raw: Any, facts: Mapping[str, Mapping[str, str]], withheld: list[str]) -> list[dict[str, Any]]:
    """Type roles; a font is only one the owner named (a fact with key `font`), and its licence is never checked."""
    roles: list[dict[str, Any]] = []
    for entry in (raw if isinstance(raw, list) else [])[:3]:
        if not isinstance(entry, Mapping) or entry.get("role") not in ROLES:
            continue
        fact = facts.get(str(entry.get("fontFactId")))
        named = fact is not None and fact["key"] == "font" and fact["provenance"] in OWNER_PROVENANCE and bool(fact["value"])
        if not named:
            withheld.append("font_not_named")
        font = (
            {"factId": str(entry["fontFactId"]), "name": fact["value"], "licenceStatus": "not checked"}
            if named and fact
            else None
        )
        roles.append({"role": entry["role"], "fontRef": font})
    return roles


def _advance_propose(
    payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request
) -> dict[str, Any]:
    kind = KINDS[PROPOSE]
    if stage == 1:
        context = res.get("context")
        held = _facts_gate(kind, context)
        if held is not None:
            return held
        decision, _ = credit_read(res.get("credit"))
        if decision != "PROCEED":
            return cost_stop(kind, decision)
        ledger = independent(res.get("ledger"))
        index = build_index({"context": context or {}, "ledger": ledger or {}}, ("facts", "profile", "brand", "approved_offers"))
        state = {
            "index": trim_index(index),
            "facts": _fact_map(context),
            "known": sorted(fact_keys(context)),
            "ledgerReady": ledger_ready(ledger),
            **screening_carry(context),
        }
        text = f"operation={PROPOSE}; mode={payload['mode']}; options={OPTIONS}"
        return pending([model_request(request, payload, "mid", text)], state)
    if stage == 2:
        return _options_step(payload, res, carry, request)
    return _options_final(payload, res, carry)


def _options_step(payload: dict[str, Any], res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    kind = KINDS[PROPOSE]
    parsed = model_json(res.get("model"))
    if parsed is None:
        code = str((res.get("model") or {}).get("errorCode") or "no_result")[:64]
        return stopped(kind, "limit.model_unavailable", {"code": code}, "model_unavailable")
    info = model_info(res.get("model"))
    chosen: list[dict[str, Any]] = []
    withheld: list[str] = []
    raw_options = parsed.get("options")
    for raw in raw_options[:6] if isinstance(raw_options, list) else []:
        option, codes = _option(raw, payload, carry, info)
        withheld.extend(codes)
        if option is None:
            continue
        if any(option["title"] == other["title"] for other in chosen):
            withheld.append("option_repeated")
        elif len(chosen) < OPTIONS:
            chosen.append(option)
    prediction, reason = prediction_of(
        parsed.get("prediction"), carry["index"], METRIC, HORIZON_DAYS, SKILL_ID, PROPOSE, payload["mode"]
    )
    state = {**carry, "options": chosen, "withheld": withheld, "prediction": prediction, "reason": reason}
    if not chosen:
        return _options_final(payload, {}, state)
    text = " ".join(entry["text"] for option in chosen for entry in [*option["toneRules"], *option["exampleLines"]])
    args = policy_args(payload["language"], payload["channel"], text, "claims.domain")
    check = request("policy.check", args, "none", "check the exact words before the owner sees them", False, "p")
    return pending([check], state)


def _options_final(payload: dict[str, Any], res: Results, carry: dict[str, Any]) -> dict[str, Any]:
    kind = KINDS[PROPOSE]
    chosen = [dict(option) for option in carry["options"]]
    withheld = [{"code": code} for code in dict.fromkeys(carry["withheld"])]
    state = "NOT_CHECKED"
    if chosen:
        state, verdict, _ = policy_read(res.get("policy"))
        if state == "HELD":
            message = say(unknown=[item("limit.policy_held", {"verdict": verdict.lower()})], next_step="kit.try_again")
            return result_body(kind, "PARTIAL", [], ["policy_held"], message, [*withheld, {"code": "policy_held"}])
    alternatives = _key("alternatives", "BRAND_KIT", *sorted(option["title"] for option in chosen))
    proposals: list[dict[str, Any]] = []
    for option in chosen:
        option["alternativesKey"] = alternatives
        if state == "PASS":
            option["policyVerdict"] = "PASS"
        else:
            option["limitations"] = [*option["limitations"], "claims_unchecked"]
        proposals.append(
            {
                "proposalKey": _key("kit-option", alternatives, option["title"]),
                "kind": "CONTENT",
                "title": option["title"],
                "body": option["exampleLines"][0]["text"],
                "payload": option,
            }
        )
    prediction = carry["prediction"]
    if prediction is not None:
        proposals.insert(0, prediction)
    if len(chosen) < OPTIONS:
        proposals.append(
            finding_proposal(
                "BRAND_DRIFT", "Thin evidence", "Fewer than three kit options had the owner's words to stand on.", "THIN_EVIDENCE", "kit",
                limitations=["thin_evidence"],
            )
        )  # fmt: skip
    unknown = [item(code) for code in STANDING_UNKNOWN]
    if state == "NOT_CHECKED" and chosen:
        unknown.append(item("limit.claims_unchecked"))
    if prediction is None:
        unknown.append(item("nei.prediction"))
    refs = list(dict.fromkeys(entry["id"] for option in chosen for entry in option["evidence"]))
    ask = (
        None
        if {"colour", "color", "brand_colour", "logo", "logo_description"} & set(carry["known"])
        else item("ask.colours_or_logo")
    )
    message = say(
        observed=[item("kit.options_ready", {"count": len(chosen)}, refs[:3])] if chosen and refs else [],
        unknown=unknown,
        ask=ask,
        next_step="kit.pick_one" if chosen else "kit.try_again",
        options=["option.first", "option.second", "option.third", "option.change_one"] if chosen else [],
        refs=refs,
    )
    limitations = [*STANDING_LIMITS, *(["claims_unchecked"] if state == "NOT_CHECKED" and chosen else [])]
    if prediction is None:
        limitations.append(carry["reason"])
    return result_body(kind, "COMPLETE" if len(chosen) == OPTIONS else "PARTIAL", proposals, limitations, message, withheld)


# ------------------------------------------------------------------------------------------------ templates
def _template(
    raw: Any, payload: Mapping[str, Any], carry: Mapping[str, Any], info: Mapping[str, str]
) -> tuple[dict[str, Any] | None, str]:
    """One template spec from the approved kit only: a closed type, its layout in words, safe areas, and no colour the kit lacks."""
    if not isinstance(raw, Mapping) or raw.get("templateType") not in payload["templates"]:
        return None, "template_invalid"
    layout = clean_text(raw.get("layoutText"), 300)
    areas = _words(raw.get("safeAreas"), 4, 60)
    if layout is None or not areas:
        return None, "template_invalid"
    if _colours(layout) - _kit_colours(payload["kit"]["paletteNames"]):
        return None, "colour_not_kit"
    problem = text_problem([layout, *areas], carry, payload["language"], raw.get("language"))
    if problem:
        return None, problem
    return {
        "type": "TEMPLATE_DRAFT",
        "templateType": raw["templateType"],
        "layoutText": layout,
        "safeAreas": areas,
        "kitRef": payload["kit"]["ref"],
        "limitations": [],
        "policyVerdict": None,
        **dict(info),
    }, ""


def _advance_build(payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    kind = KINDS[BUILD]
    if stage == 1:
        context = res.get("context")
        held = _facts_gate(kind, context)
        if held is not None:
            return held
        decision, _ = credit_read(res.get("credit"))
        if decision != "PROCEED":
            return cost_stop(kind, decision)
        limits = ["kit_artifact_missing"] if payload["samplesAsked"] and not payload["samples"] else []
        ready, estimate = estimate_read(res.get("estimate")) if payload["samples"] else (False, None)
        if payload["samples"] and not ready:
            limits.append("estimate_missing")
        text = f"operation={BUILD}; templates={','.join(payload['templates'])}; kit={payload['kit']['ref']}"
        requests = [model_request(request, payload, "mid", text)]
        if ready:
            artifact = payload["kit"]["artifact"]
            args = {
                "rung": "preview",
                "kind": "image",
                "count": payload["samples"],
                "brief": {
                    "artifactId": artifact["artifactId"],
                    "digest": artifact["digest"],
                    "theme": (payload["kit"]["title"] or "brand kit")[:200],
                },
                "approvedSketchArtifactId": artifact["artifactId"],
                "rights": {"usesPersonLikeness": False, "likenessConsentId": None},
            }
            requests.append(
                request("media.render", args, "media_image", "sample renders of the approved kit, preview rung only", False, "r")
            )
        return pending(requests, {**screening_carry(context), "limits": limits, "notMade": list(limits), "estimateRef": estimate})
    if stage == 2:
        return _templates_step(payload, res, carry, request)
    return _templates_final(payload, res, carry)


def _templates_step(payload: dict[str, Any], res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    kind = KINDS[BUILD]
    parsed = model_json(res.get("model"))
    if parsed is None:
        code = str((res.get("model") or {}).get("errorCode") or "no_result")[:64]
        return stopped(kind, "limit.model_unavailable", {"code": code}, "model_unavailable")
    info = model_info(res.get("model"))
    templates: list[dict[str, Any]] = []
    withheld: list[str] = []
    raw_templates = parsed.get("templates")
    for raw in raw_templates[:8] if isinstance(raw_templates, list) else []:
        built, code = _template(raw, payload, carry, info)
        if built is None:
            withheld.append(code)
        elif any(built["templateType"] == other["templateType"] for other in templates):
            withheld.append("template_repeated")
        else:
            templates.append(built)
    handles: list[dict[str, str]] = []
    limits = list(carry["limits"])
    not_made = list(carry["notMade"])
    if "render" in res:
        handles, limit, job = render_handles(res["render"])
        if limit:
            limits.append(limit)
            not_made.append(limit)
        carry = {**carry, "job": job}
    state = {**carry, "templates": templates, "withheld": withheld, "handles": handles, "limits": limits, "notMade": not_made}
    if not templates:
        return _templates_final(payload, {}, state)
    text = " ".join(f"{entry['layoutText']} {' '.join(entry['safeAreas'])}" for entry in templates)
    args = policy_args(payload["language"], payload["channel"], text, "ai.label")
    return pending([request("policy.check", args, "none", "check the exact template words", False, "p")], state)


def _templates_final(payload: dict[str, Any], res: Results, carry: dict[str, Any]) -> dict[str, Any]:
    kind = KINDS[BUILD]
    templates = [dict(entry) for entry in carry["templates"]]
    withheld = [{"code": code} for code in dict.fromkeys(carry["withheld"])]
    state = "NOT_CHECKED"
    if templates:
        state, verdict, _ = policy_read(res.get("policy"))
        if state == "HELD":
            message = say(unknown=[item("limit.policy_held", {"verdict": verdict.lower()})], next_step="templates.try_again")
            return result_body(kind, "PARTIAL", [], ["policy_held"], message, [*withheld, {"code": "policy_held"}])
    handles = carry["handles"]
    proposals: list[dict[str, Any]] = []
    for position, template in enumerate(templates):
        if state == "PASS":
            template["policyVerdict"] = "PASS"
        if position < len(handles):
            template["previewHandles"] = [handles[position]]
        proposals.append(
            {
                "proposalKey": _key("template", payload["kit"]["ref"], template["templateType"]),
                "kind": "CONTENT",
                "title": f"{template['templateType']} template"[:160],
                "body": template["layoutText"],
                "payload": template,
            }
        )
    limits = list(carry["limits"])
    unknown = [item("nei.sample_matches_logo"), item("limit.apply_by_hand")]
    if state == "NOT_CHECKED" and templates:
        limits.append("claims_unchecked")
        unknown.append(item("limit.claims_unchecked"))
    for code in carry["notMade"]:
        unknown.append(item("limit.sample_not_made", {"code": code}))
    refs = [payload["kit"]["ref"], *([carry["job"]] if carry.get("job") else [])]
    message = say(
        observed=[item("kit.approved", {"ref": payload["kit"]["ref"]}, refs[:1])] if templates else [],
        unknown=unknown,
        ask=item("ask.which_template_first") if templates else None,
        next_step="templates.approve" if templates else "templates.try_again",
        options=["option.approve", "option.edit", "option.skip"] if templates else [],
        refs=refs,
    )
    return result_body(kind, "COMPLETE" if templates else "PARTIAL", proposals, [*dict.fromkeys(limits)], message, withheld)


# ------------------------------------------------------------------------------------------------ consistency
def _drift(entry: Mapping[str, Any], kit: Mapping[str, Any]) -> list[str]:
    """Why a new proposal's words or brief drift from the approved kit: a colour the kit lacks, a word it avoids. Text only."""
    allowed = _kit_colours(kit["paletteNames"])
    rules: list[str] = []
    if (_colours(entry["text"]) | _kit_colours(entry["briefColours"])) - allowed:
        rules.append("colour_off_kit")
    lowered = entry["text"].lower()
    if any(re.search(f"(?<!\\w){re.escape(word)}(?!\\w)", lowered) for word in kit["avoidWords"]):
        rules.append("word_avoided")
    return rules


def _drift_findings(payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for entry in payload["items"]:
        rules = _drift(entry, payload["kit"])
        if rules:
            findings.append(
                finding_proposal(
                    "BRAND_DRIFT", "Drift in the text", "The words or brief of one new proposal differ from the approved kit.", "DRIFT",
                    entry["id"], *rules, proposalId=entry["id"], rules=rules, basis="TEXT_ONLY", kitRef=payload["kit"]["ref"],
                    evidence=[{"id": entry["id"], "provenance": "OBSERVED", "observedAt": entry["observedAt"]}],
                )
            )  # fmt: skip
    return findings


def _owner_finding(answer: Mapping[str, str]) -> dict[str, Any]:
    """The owner's "on brand" answer, recorded as what she said: never independent, never a reconciliation of a prediction."""
    return finding_proposal(
        "BRAND_DRIFT", "Her own answer", "The owner's own answer on whether the output is on brand.", "OWNER_ANSWER", answer["id"],
        answer=answer["answer"], provenance="OWNER_SAID", independent=False, reconcilesPrediction=False,
        evidence=[{"id": answer["id"], "provenance": "OWNER_SAID", "observedAt": answer["observedAt"]}],
    )  # fmt: skip


def _advance_check(payload: dict[str, Any], stage: int, res: Results, carry: dict[str, Any], request: Request) -> dict[str, Any]:
    if stage == 1:
        held = _facts_gate(KINDS[CHECK], res.get("context"))
        if held is not None:
            return held
        ledger = independent(res.get("ledger"))
        extras = _drift_findings(payload)
        if payload["onBrandAnswer"]:
            extras.append(_owner_finding(payload["onBrandAnswer"]))
        if not ledger_ready(ledger):
            return _check_result(payload, {"ledger": ledger or {}, "credit": res.get("credit") or {}}, extras)
        decision, _ = credit_read(res.get("credit"))
        if decision != "PROCEED":
            return cost_stop(KINDS[CHECK], decision)
        state = {"ledger": compact_ledger(ledger), "credit": {"status": "OK", "data": {"decision": "PROCEED"}}, "extras": extras}
        return pending([model_request(request, payload, "mid", f"operation={CHECK}")], state)
    ledger_res = {"ledger": carry["ledger"], "credit": carry["credit"], "model": res.get("model") or {}}
    return _check_result(payload, ledger_res, carry["extras"])


def _check_result(payload: dict[str, Any], res: Results, extras: list[dict[str, Any]]) -> dict[str, Any]:
    kind = KINDS[CHECK]
    ready = ledger_ready(res.get("ledger"))
    body = review_result(
        payload, res, skill_id=SKILL_ID, kind=kind, finding_type="BRAND_DRIFT", known={"check"}, ask_key="check",
        nei=(), thin_nei=("nei.brand_score",), extra=extras,
    )  # fmt: skip
    proposals = list(body["proposals"])
    if not ready:
        proposals.extend(extras)
    drift = [entry for entry in extras if entry["payload"]["state"] == "DRIFT"]
    refs = [payload["kit"]["ref"], *(entry["payload"]["proposalId"] for entry in drift)]
    answer = payload["onBrandAnswer"]
    observed = (
        [item("check.items_read", {"count": len(payload["items"]), "drift": len(drift)}, refs[:3])] if payload["items"] else []
    )
    if answer:
        observed.append(item("owner.on_brand_answer", {"answer": answer["answer"]}, [answer["id"]]))
    unknown = [item("nei.post_look"), item("limit.apply_by_hand")]
    if not ready:
        unknown.insert(0, item("nei.brand_score"))
    if "model_unavailable" in body["limitations"] or "cost_not_cleared" in body["limitations"]:
        unknown.append(item("limit.read_back_stopped"))
    message = say(
        observed=observed,
        unknown=unknown,
        ask=None if answer else item("ask.on_brand"),
        next_step="drift.fix_flagged" if drift else "drift.none_found",
        options=["option.fix", "option.ignore"] if drift else [],
        refs=[*refs, *([answer["id"]] if answer else [])],
    )
    return {**body, "proposals": proposals, "ownerMessage": message, "limitations": [*body["limitations"], "post_look_unread"]}


_PROPOSE, _PROPOSE_STEPS = staged(PROPOSE, _validate(PROPOSE), _gate(PROPOSE), _plan_propose, _advance_propose, TOOLS[PROPOSE])
_BUILD, _BUILD_STEPS = staged(BUILD, _validate(BUILD), _gate(BUILD), _plan_build, _advance_build, TOOLS[BUILD])
_CHECK, _CHECK_STEPS = staged(CHECK, _validate(CHECK), _gate(CHECK), _plan_check, _advance_check, TOOLS[CHECK])

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, PROPOSE): _PROPOSE,
    (SKILL_ID, BUILD): _BUILD,
    (SKILL_ID, CHECK): _CHECK,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, PROPOSE): _PROPOSE_STEPS,
    (SKILL_ID, BUILD): _BUILD_STEPS,
    (SKILL_ID, CHECK): _CHECK_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, PROPOSE): {"PREDICTION": "PREDICTION_RANGE", "CONTENT": "BRAND_KIT_OPTION", "FINDING": "BRAND_DRIFT"},
    (SKILL_ID, BUILD): {"CONTENT": "TEMPLATE_DRAFT", "FINDING": "BRAND_DRIFT"},
    (SKILL_ID, CHECK): {"FINDING": "BRAND_DRIFT", "LESSON": "LEDGER_LESSON"},
}
