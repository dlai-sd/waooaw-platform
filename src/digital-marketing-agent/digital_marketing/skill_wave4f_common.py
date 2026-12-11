"""Shared building blocks of the wave 4 skills 2, 6, P8 and AVL: guarded requests, one observed source, owner message checks, results read-back."""

# Implements: architecture/reference/components/dma-skills-wave-4-pack.md §3, §4 (SH4-1 owner message, SH4-2 executor note, SH4-3 counsel, SH4-4 owner figures)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R145 to WC217-R199
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from .operation import UNAPPROVED_CLAIMS, _plain
from .owner_message import OwnerMessageInvalidError, item, owner_message
from .skill_shared_a import NOT_OBSERVABLE_SOURCES, reject_credentials, request_builder
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    entries,
    evidence_index,
    finding_proposal,
    finish_review,
    is_number,
    ledger_ready,
    model_info,
    model_json,
    prediction_proposal,
    result_body,
)
from .skills import SkillInputDenied

Request = Callable[..., dict[str, Any]]
PENDING = "_pending"
USABLE = frozenset({"OK", "PARTIAL"})
TOOL_NAMES = {
    "context.read": "context",
    "ledger.read": "ledger",
    "observe.read": "observe",
    "credit.estimate": "credit",
    "llm.complete": "model",
    "policy.check": "policy",
}
# The closed list of ADR-069 operations (SH4-2); `none` is the value where no operation exists.
ADR069_OPERATIONS = frozenset(
    {
        "gbp.post.create", "gbp.profile.update", "gbp.review.reply", "email.send", "meta.ads.boost.create",
        "meta.ads.boost.activate", "meta.ads.boost.pause", "meta.ads.budget.update", "booking.hold", "booking.confirm",
        "booking.cancel", "payment.link.create", "none",
    }
)  # fmt: skip
E1_PACK = "dma-executors-pack.md#3"
E2_PACK = "dma-executors-pack.md#4"
E4_PACK = "dma-executors-pack.md#6"
PREDICTION_UNITS = frozenset(
    {"enquiries", "bookings", "points", "percent", "posts", "reviews", "calls", "score", "people", "count"}
)
COUNSEL_NOT_REVIEWED = {"counselStatus": "NOT_REVIEWED", "counselDefault": "STRICT"}
CONSENT_NOT_CHECKED = {"state": "not checked", "source": "contact book not built"}
MEDICAL_OR_GUARANTEE = re.compile(
    r"(?<!\w)(?:cures?|cured|heals?|healed|clinically|dermatolog\w*|medical(?:ly)?|prescri\w+|guarantee[sd]?|"
    r"permanent(?:ly)?|risk[- ]free|100\s*%)(?!\w)",
    re.IGNORECASE,
)
BEFORE_AFTER = re.compile(r"\bbefore\s*(?:and|&|/|-|to)?\s*after\b", re.IGNORECASE)
FIGURE = re.compile(r"(\d+(?:\.\d+)?)\s*%|(?:₹|\brs\.?|\binr)\s*(\d[\d,]*(?:\.\d+)?)", re.IGNORECASE)
NUMBER = re.compile(r"\d+(?:\.\d+)?")
_LEDGER_FIELDS = ("results", "lessons")
_FACT_SKIP = frozenset({"id", "key", "provenance", "observedAt", "turnId"})


# ------------------------------------------------------------------------------------------------ requests and steps
def guarded(request: Request) -> Request:
    """A credential-looking value in any tool argument is refused before the request exists (pack A section 7)."""

    def build(tool: str, args: dict[str, Any], cost_class: str, purpose: str, required: bool, suffix: str) -> dict[str, Any]:
        reject_credentials(args)
        return request(tool, args, cost_class, purpose, required, suffix)

    return build


def guard_payload(payload: Mapping[str, Any]) -> None:
    """A credential-looking value anywhere in an invocation payload is refused before anything is built from it."""
    reject_credentials({name: value for name, value in payload.items() if name != "toolResults"})


def tool_ids(requests: Sequence[dict[str, Any]]) -> dict[str, str]:
    return {TOOL_NAMES[request["tool"]]: request["id"] for request in requests}


def observe_request(request: Request, source: str, target: Mapping[str, Any], question: str, purpose: str) -> dict[str, Any]:
    args = {"source": source, "target": dict(target), "question": question, "purpose": purpose, "window": {"days": 90}}
    return request("observe.read", args, "read", f"read {source}", False, "o")


def policy_args(language: str, channel: str, text: str, checks: str) -> dict[str, Any]:
    return {
        "kind": "DRAFT_TEXT",
        "channel": channel,
        "content": {"language": language, "text": text[:10000] or "none"},
        "context": {"checks": checks},
    }


Plan = Callable[[dict[str, Any], Request], tuple[list[dict[str, Any]], dict[str, str]]]
Assemble = Callable[[dict[str, Any], Results], dict[str, Any]]
PolicyTexts = Callable[[dict[str, Any], dict[str, Any]], dict[str, str]]
Finalize = Callable[[dict[str, Any], dict[str, Any], dict[str, dict[str, Any] | None]], dict[str, Any]]


def stepped_checked(
    operation: str,
    validate: Callable[[dict[str, Any]], dict[str, Any]],
    plan: Plan,
    assemble: Assemble,
    texts: PolicyTexts,
    finalize: Finalize,
) -> tuple[Callable[[dict[str, Any]], dict[str, Any]], tuple[Callable[..., Any], Callable[..., Any]]]:
    """One operation as its 1.0.0 form and its (start, resume) pair; the exact texts are policy-checked in a second step.

    `assemble` returns a finished result or `{PENDING: ...}`; `texts` names the text to check per channel, and `finalize`
    builds the result from what was checked. A check that did not answer is passed on as None, never as a pass.
    """

    def start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
        clean = validate(payload)
        requests, ids = plan(clean, guarded(request))
        if not requests:
            return None
        return {"state": {"op": operation, "payload": clean, "ids": ids}, "tool_requests": requests}

    def resume(state: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
        payload = state["payload"]
        if state.get("stage") == 2:
            checked = {channel: by_id.get(request_id) for channel, request_id in state["policy"].items()}
            return finalize(payload, state["pending"], checked)
        results = {name: by_id[request_id] for name, request_id in state["ids"].items() if request_id in by_id}
        outcome = assemble(payload, results)
        if PENDING not in outcome:
            return outcome
        pending = outcome[PENDING]
        wanted = texts(payload, pending)
        if not wanted:
            return finalize(payload, pending, {})
        build = request_builder(2)
        requests: list[dict[str, Any]] = []
        ids: dict[str, str] = {}
        for index, (channel, text) in enumerate(sorted(wanted.items()), 1):
            args = policy_args(payload["language"], channel, text, "claims.domain,ai.label")
            reject_credentials(args)
            requests.append(
                build("policy.check", args, "none", "check the exact text before the owner sees it", False, f"p{index}")
            )
            ids[channel] = requests[-1]["id"]
        return {
            "state": {"op": operation, "stage": 2, "payload": payload, "pending": pending, "policy": ids},
            "tool_requests": requests,
        }

    def direct(payload: dict[str, Any]) -> dict[str, Any]:
        clean = validate(payload)
        supplied = clean.get("toolResults", {})
        results = (
            {name: value for name, value in supplied.items() if isinstance(value, dict)} if isinstance(supplied, dict) else {}
        )
        outcome = assemble(clean, results)
        if PENDING not in outcome:
            return outcome
        pending = outcome[PENDING]
        wanted = texts(clean, pending)
        return finalize(clean, pending, {channel: results.get(f"policy:{channel}", results.get("policy")) for channel in wanted})

    return direct, (start, resume)


# ------------------------------------------------------------------------------------------------ one observed source
def read_observation(result: Mapping[str, Any] | None, payload: Mapping[str, Any]) -> dict[str, Any]:
    """What one `observe.read` answered: dated facts with evidence, or the plain status that says why there are none."""
    seen: dict[str, Any] = {"ok": False, "status": "missing", "facts": [], "observedAt": "", "observationId": "", "evidence": {}}
    if not isinstance(result, Mapping):
        return seen
    if result.get("errorCode") == "scope_denied":
        return {**seen, "status": "scope_denied"}
    data = result.get("data")
    if result.get("status") not in USABLE or not isinstance(data, Mapping):
        return {**seen, "status": _plain(result.get("errorCode") or str(result.get("status", "missing")).lower(), 40)}
    if data.get("status") not in {"ok", "partial"}:
        return {**seen, "status": _plain(str(data.get("status") or "source_unavailable"), 40)}
    relationship = data.get("relationshipId")
    if isinstance(relationship, str) and payload.get("relationshipId") not in (None, relationship):
        return {**seen, "status": "other_relationship"}
    observed_at = data.get("observedAt")
    raw = data.get("facts")
    if not isinstance(observed_at, str) or not observed_at.strip():
        return {**seen, "status": "undated"}
    if not isinstance(raw, list):
        return {**seen, "status": "empty"}
    observation_id = _plain(data.get("observationId", ""), 40)
    facts: list[dict[str, Any]] = []
    evidence: dict[str, dict[str, str]] = {}
    for fact in raw[:60]:
        if not isinstance(fact, Mapping) or not isinstance(fact.get("key"), str):
            continue
        key = _plain(fact["key"], 64)
        ref = _plain(fact.get("evidence", ""), 256) or f"observation:{observation_id or 'read'}#{key}"
        value = fact.get("value")
        stars = fact.get("stars")
        retention = fact.get("retention") if isinstance(fact.get("retention"), Mapping) else {}
        days = retention.get("days") if isinstance(retention, Mapping) else None
        facts.append(
            {
                "key": key,
                "value": _plain(value, 500)
                if isinstance(value, str)
                else (value if is_number(value) or isinstance(value, bool) else None),
                "ref": ref,
                "stars": stars if isinstance(stars, (int, float)) and not isinstance(stars, bool) and 1 <= stars <= 5 else None,
                "retentionDays": days if isinstance(days, (int, float)) and not isinstance(days, bool) else None,
            }
        )
        evidence[ref] = {"id": ref, "provenance": "OBSERVED", "observedAt": _plain(observed_at, 40)}
    if not facts:
        return {**seen, "status": "empty"}
    return {
        "ok": True,
        "status": str(data["status"]),
        "facts": facts,
        "observedAt": _plain(observed_at, 40),
        "observationId": observation_id,
        "evidence": evidence,
    }


def standing_gaps(sources: Sequence[str]) -> tuple[list[str], list[dict[str, Any]]]:
    """Sources the skill never builds: a limitation and the owner-message line that says they are not observable yet."""
    limits: list[str] = []
    unknown: list[dict[str, Any]] = []
    for source in dict.fromkeys(sources):
        limits.append("source_not_observable")
        unknown.append(
            item("source.not_observable_yet", {"source": source, "gate": NOT_OBSERVABLE_SOURCES.get(source, "not_selectable")})
        )
    return limits, unknown


def requested_sources(payload: Mapping[str, Any]) -> list[str]:
    """The sources a payload names as plain strings; the skill builds none of them beyond the one it declares."""
    named = payload.get("observations", [])
    if not isinstance(named, list):
        return []
    found = [entry if isinstance(entry, str) else entry.get("source") for entry in named[:8] if isinstance(entry, (str, Mapping))]
    return [_plain(source, 40) for source in found if isinstance(source, str) and source]


# ------------------------------------------------------------------------------------------------ facts and evidence
def fact_keys(context: Mapping[str, Any] | None) -> set[str]:
    return {str(entry["key"]) for entry in entries(context, "facts") if isinstance(entry.get("key"), str)}


def confirmed_profile(context: Mapping[str, Any] | None) -> bool:
    """A profile counts once the owner has confirmed at least one entry; a skill never confirms for her."""
    return any(
        entry.get("state") == "CONFIRMED" or entry.get("provenance") == "CONFIRMED" for entry in entries(context, "profile")
    )


def first_fact(context: Mapping[str, Any] | None, key: str) -> dict[str, Any] | None:
    return next((entry for entry in entries(context, "facts") if entry.get("key") == key), None)


def owner_numbers(found: Sequence[Mapping[str, Any]]) -> set[float]:
    """Every number the owner gave in the facts passed in; a figure no entry holds is not the owner's (SH4-4)."""
    owned: set[float] = set()
    for entry in found:
        for name, value in entry.items():
            if name in _FACT_SKIP:
                continue
            if is_number(value):
                owned.add(float(value))
            elif isinstance(value, str):
                owned.update(float(number) for number in NUMBER.findall(value))
    return owned


def text_figures(*texts: str) -> list[float]:
    figures: list[float] = []
    for text in texts:
        figures.extend(float((match.group(1) or match.group(2)).replace(",", "")) for match in FIGURE.finditer(text))
    return figures


def claim_hit(text: str, approved: Sequence[str] = ()) -> bool:
    """A banned claim not on the owner's approved list, or a medical or guaranteed-result claim (stricter default)."""
    lowered = text.lower()
    for term in UNAPPROVED_CLAIMS:
        if term in {claim.lower() for claim in approved}:
            continue
        if re.search(f"(?<!\\w){re.escape(term)}(?!\\w)", lowered):
            return True
    return MEDICAL_OR_GUARANTEE.search(text) is not None


def evidence_for(index: Mapping[str, dict[str, str]], ids: Any) -> list[dict[str, str]] | None:
    return cite(index, ids)


def brand_rules(context: Mapping[str, Any] | None) -> dict[str, list[str]]:
    """The owner's banned words and approved claims from the `brand` context, lower-cased."""
    rules: dict[str, list[str]] = {"banned": [], "approved": []}
    names = {"banned_word": "banned", "approved_claim": "approved"}
    for entry in entries(context, "brand"):
        group = names.get(str(entry.get("key")))
        if group and isinstance(entry.get("value"), str):
            rules[group].append(entry["value"].lower())
    return rules


def screen_text(
    texts: Sequence[str], *, language: str, raw_language: Any, rules: Mapping[str, Sequence[str]], owned: set[float]
) -> str:
    """The checks every customer-facing wording passes: language, brand voice, claims, and figures the owner never gave."""
    if raw_language is not None and raw_language != language:
        return "language_mismatch"
    joined = " ".join(texts)
    lowered = joined.lower()
    if any(re.search(f"(?<!\\w){re.escape(word)}(?!\\w)", lowered) for word in rules["banned"]):
        return "brand_voice"
    if claim_hit(joined, rules["approved"]):
        return "claim_banned"
    if any(figure not in owned for figure in text_figures(*texts)):
        return "figure_not_owner"
    return ""


def build_index(
    res: Results,
    kinds: Sequence[str],
    *extra: list[dict[str, Any]],
    observed: Mapping[str, dict[str, str]] | None = None,
) -> dict[str, dict[str, str]]:
    """Every entry a reason may cite: the context kinds, the ledger records when it holds data, and what was observed."""
    index = evidence_index(*[entries(res.get("context"), kind) for kind in kinds], *extra)
    if ledger_ready(res.get("ledger")):
        index.update(evidence_index(*[entries(res.get("ledger"), name) for name in _LEDGER_FIELDS]))
    for ref, entry in (observed or {}).items():
        index.setdefault(ref, entry)
    return index


# ------------------------------------------------------------------------------------------------ owner message
def ask_unless_known(known: set[str], key: str, params: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    """The one question, or none when the fact is already in `context.read` (GO-R007)."""
    return None if key in known else item(f"ask.{key}", params)


def checked_message(known: set[str], **parts: Any) -> dict[str, Any]:
    """The closed OwnerMessage with one more rule: a nextStep is present and no question is about a fact already held."""
    message = owner_message(**parts)
    if message["nextStep"] is None:
        raise OwnerMessageInvalidError("nextStep is required")
    if any(not entry.get("evidenceRefs") for entry in message["observed"]):
        raise OwnerMessageInvalidError("an observed entry needs an evidence ref")
    ask = message["ask"]
    if ask is not None and ask["code"].startswith("ask.") and ask["code"][4:] in known:
        raise OwnerMessageInvalidError("ask is about a fact already in context")
    return message


def gate_result(kind: str, reason: str, question: dict[str, Any], known: set[str]) -> dict[str, Any]:
    """The readiness gate is not met: the plain reason, one question, one next step and no proposal."""
    message = checked_message(
        known, unknown=[item("not_ready.reason", {"reason": reason})], ask=question, next_step=item("gate.answer_one_question")
    )
    return result_body(kind, "NOT_READY", [], [reason], message)


def executor_needed(operation: str, pack: str) -> dict[str, str]:
    """SH4-2: what a plan-only proposal waits for; the operation is one of the ADR-069 names or `none`."""
    if operation not in ADR069_OPERATIONS:
        raise SkillInputDenied("DMA_EXECUTOR_OPERATION_UNKNOWN")
    return {"operation": operation, "pack": pack}


# ------------------------------------------------------------------------------------------------ predictions and review
def prediction_for(
    raw: Any,
    index: Mapping[str, dict[str, str]],
    metrics: tuple[str, ...],
    horizon_days: int,
    skill_id: str,
    operation: str,
    baseline: bool,
    *key_parts: str,
) -> tuple[dict[str, Any] | None, str]:
    """A PREDICTION only with a baseline, as a range with a basis; otherwise None and the reason (NEI, never a single number)."""
    if not baseline:
        return None, "no_baseline"
    if raw is None:
        return None, "prediction_nei"
    if not isinstance(raw, Mapping) or raw.get("unit") not in PREDICTION_UNITS:
        return None, "prediction_refused"
    proposal = prediction_proposal(raw, index, metrics, horizon_days, *key_parts)
    if proposal is None:
        return None, "prediction_refused"
    proposal["payload"].update({"skillId": skill_id, "operation": operation})
    return proposal, ""


def review_result(
    payload: dict[str, Any],
    res: Results,
    *,
    skill_id: str,
    kind: str,
    finding_type: str,
    known: set[str],
    ask_key: str,
    nei: Sequence[str],
    thin_nei: Sequence[str] = (),
    observed: Sequence[dict[str, Any]] = (),
    extra: Sequence[dict[str, Any]] = (),
) -> dict[str, Any]:
    """Results read-back for the four skills: ledger first, thin data says so and records no LESSON, one question, one next step."""
    base = finish_review(payload, res, kind=kind, finding_type=finding_type, skill_id=skill_id)
    if "cost_not_cleared" in base["limitations"] or "model_unavailable" in base["limitations"]:
        return base
    ready = ledger_ready(res.get("ledger"))
    proposals = list(base["proposals"])
    parsed = model_json(res.get("model")) if ready else None
    raw = parsed.get("experiment") if parsed else None
    if isinstance(raw, Mapping):
        records = entries(res.get("ledger"), "results") + entries(res.get("ledger"), "lessons")
        title, body = clean_text(raw.get("title"), 160), clean_text(raw.get("body"), 400)
        evidence = cite(evidence_index(records), raw.get("evidenceIds"))
        if title and body and evidence and not claim_hit(f"{title} {body}"):
            proposals.append(
                finding_proposal(
                    finding_type, title, body, "EXPERIMENT", skill_id, "experiment", title,
                    evidence=evidence, modelUsed=model_info(res.get("model")),
                )
            )  # fmt: skip
    proposals.extend(extra if ready else [])
    has_experiment = any(proposal["payload"].get("state") == "EXPERIMENT" for proposal in proposals)
    previous = base["ownerMessage"]
    refs = previous["evidenceRefs"]
    held = [item(entry["code"], entry.get("params"), refs[:3]) for entry in previous["observed"] if refs]
    message = checked_message(
        known,
        observed=[*held, *observed],
        unknown=[*previous["unknown"], *[item(code) for code in nei], *([item(code) for code in thin_nei] if not ready else [])],
        ask=ask_unless_known(known, ask_key),
        next_step=item("results.review") if ready and proposals else item("results.wait_for_data"),
        options=[item("option.agree"), item("option.change"), item("option.not_now")] if has_experiment else [],
        evidence_refs=refs,
    )
    return result_body(kind, base["status"], proposals, base["limitations"], message, base["withheld"])
