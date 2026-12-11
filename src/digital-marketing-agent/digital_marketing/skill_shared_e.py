"""Shared building blocks of skills 20, P4 and 19: the guarded reads, the stepped flow with its policy step and the lessons."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §3 and §7 (skills 20 and P4)
# Implements: architecture/reference/components/dma-skills-wave-3-pack.md §3 and §7 (skill 19)
# Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R102 to WC217-R144
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

import logging
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from .operation import _key
from .owner_message import item, owner_message
from .skill_support_b import Requester, guarded, held_code, policy_request, policy_verdict
from .skill_wave3_common import (
    Results,
    cite,
    clean_text,
    entries,
    has_banned_claim,
    ledger_ready,
    model_request,
    prediction_proposal,
    result_body,
)

_LOG = logging.getLogger(__name__)

SOURCE_PLACE = "google.place_public"
SOURCE_SITE = "site.audit"
# The closed purposes of `observe.read` have no reputation or listings value; the Google profile one is the nearest.
OBSERVE_PURPOSE = "google_profile_skill"
MAX_POLICY_CHECKS = 8
# The review prompts that only make sense while a held-back statement is still there to review.
CONTENT_REVIEW = frozenset({"statements.review", "statement.review"})

Request = Callable[..., dict[str, Any]]
Checks = list[list[Any]]
Built = tuple[dict[str, Any], Checks]
Direct = Callable[[dict[str, Any]], dict[str, Any]]
Steps = tuple[Callable[..., Any], Callable[..., Any]]

_DELETE = re.compile(
    r"\b(delet\w*|hid(e|es|ing|den)|take[sn]? down|taking down|remov\w*|"
    r"report\w* (it|this|the review|that review)|flag\w* (it|this|the review))\b",
    re.IGNORECASE,
)


def deletes_or_hides(*texts: str) -> bool:
    """True when a text proposes deleting, hiding or reporting a review for removal (nothing here ever does)."""
    return any(_DELETE.search(text) for text in texts)


def observe_request(request: Request, source: str, target_key: str, ref: str, question: str, suffix: str) -> dict[str, Any]:
    args = {"source": source, "target": {target_key: ref}, "question": question, "purpose": OBSERVE_PURPOSE}
    return request("observe.read", args, "read", f"read {source} for this relationship", False, suffix)


def credit_units_request(request: Request, units: Mapping[str, int]) -> dict[str, Any]:
    items = [{"componentId": name, "units": count} for name, count in units.items() if count > 0]
    return request("credit.estimate", {"items": items}, "none", "estimate before the reads and the model call", True, "e")


def observed_entries(facts: Mapping[str, Mapping[str, Any]], observed_at: str) -> list[dict[str, Any]]:
    """Each observed fact as an evidence entry keyed by its observation id (provenance OBSERVED, dated by the read)."""
    return [
        {"id": str(fact["evidence"]), "provenance": "OBSERVED", "observedAt": observed_at}
        for fact in facts.values()
        if observed_at
    ]


def with_message_unknown(output: dict[str, Any], *extra: dict[str, Any]) -> None:
    message = output["ownerMessage"]
    message["unknown"] = [*message["unknown"], *extra][:8]


def lesson_proposals(
    parsed: Mapping[str, Any],
    res: Results,
    skill_id: str,
    scope: Callable[[Mapping[str, Any]], str | None] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """LESSON proposals only for a result the platform reconciled; none without one. `scope` names the location of a lesson."""
    if not ledger_ready(res.get("ledger")):
        return [], []
    reconciliations = {entry["id"] for entry in entries(res.get("ledger"), "reconciliations")}
    raw_lessons = parsed.get("lessons", [])
    proposals: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    for raw in raw_lessons if isinstance(raw_lessons, list) else []:
        text = clean_text(raw.get("text"), 300) if isinstance(raw, Mapping) else None
        hypothesis = clean_text(raw.get("hypothesis"), 200) if isinstance(raw, Mapping) else None
        outcome = clean_text(raw.get("outcome"), 200) if isinstance(raw, Mapping) else None
        if not (text and hypothesis and outcome) or raw.get("reconciliationId") not in reconciliations or has_banned_claim(text):
            withheld.append({"code": "lesson_uncited"})
            continue
        location = scope(raw) if scope is not None else None
        if scope is not None and location is None:
            withheld.append({"code": "location_not_approved"})
            continue
        proposal: dict[str, Any] = {
            "proposalKey": _key("lesson", skill_id, str(raw["reconciliationId"]), text),
            "kind": "LESSON",
            "title": text[:160],
            "body": text,
            "payload": {
                "type": "LEDGER_LESSON",
                "text": text,
                "experiment": {"hypothesis": hypothesis, "outcome": outcome},
                "reconciliationId": str(raw["reconciliationId"]),
            },
        }
        if location is not None:
            proposal["locationRef"] = location
        proposals.append(proposal)
    return proposals, withheld


def cited_ids(index: Mapping[str, dict[str, str]], raw: Any) -> list[str] | None:
    found = cite(index, raw)
    return None if found is None else [entry["id"] for entry in found]


def scope_denied(kind: str, res: Results) -> dict[str, Any] | None:
    """One relationship per run: a read the platform refused as out of scope ends the run; nothing from it is used."""
    if not any(isinstance(result, Mapping) and result.get("errorCode") == "scope_denied" for result in res.values()):
        return None
    _LOG.warning("scope_denied")
    message = owner_message(unknown=[item("nei.one_relationship", {"rule": "one_relationship_per_business"})])
    return result_body(kind, "NOT_READY", [], ["scope_denied"], message)


def checked_prediction(
    raw: Any,
    index: Mapping[str, dict[str, str]],
    metrics: tuple[str, ...],
    units: frozenset[str],
    horizon_days: int,
    skill_id: str,
    operation: str,
    *key_parts: str,
) -> dict[str, Any] | None:
    """A PREDICTION (range, confidence, horizon, basis) in a unit its schema allows, or None: a single number is refused."""
    proposal = prediction_proposal(raw, index, metrics, horizon_days, skill_id, operation, *key_parts)
    if proposal is None or proposal["payload"]["unit"] not in units:
        return None
    proposal["payload"]["skillId"] = skill_id
    proposal["payload"]["operation"] = operation
    return proposal


# ------------------------------------------------------------------------------------------------ the stepped flow
@dataclass(frozen=True)
class Flow:
    """One operation: reads, then an optional terminal gate, one governed model call, then one policy check per text."""

    skill_id: str
    operation: str
    declared: Mapping[str, bool]
    validate: Callable[[dict[str, Any]], dict[str, Any]]
    reads: Callable[[dict[str, Any], Request], tuple[list[dict[str, Any]], dict[str, str]]]
    gate: Callable[[dict[str, Any], Results], dict[str, Any] | None]
    model_text: Callable[[dict[str, Any], Results], str]
    build: Callable[[dict[str, Any], Results], Built]
    policy_kind: str = "HOLDING_STATEMENT"


def apply_policy(output: dict[str, Any], checks: Checks, results: Mapping[str, Any], rule_kind: str) -> dict[str, Any]:
    """Only an ALLOW keeps a text; every other verdict, a missing check or a service hold withholds it (fail closed)."""
    proposals = list(output["proposals"])
    withheld = list(output["withheld"])
    held = 0
    for index, _text in sorted(checks, key=lambda entry: -int(entry[0])):
        verdict, rule_set = policy_verdict(results.get(f"policy_{index}"))
        code = held_code(verdict)
        if code is not None:
            del proposals[int(index)]
            withheld.append({"code": code})
            held += 1
            continue
        proposals[int(index)]["payload"]["policy"] = {"kind": rule_kind, "verdict": verdict, "ruleSetVersion": rule_set}
    output["proposals"] = proposals
    output["withheld"] = withheld
    if held:
        with_message_unknown(output, item("limit.policy_held", {"count": held}))
        message = output["ownerMessage"]
        if (
            not any(entry["kind"] == "CONTENT" for entry in proposals)
            and (message["nextStep"] or {}).get("code") in CONTENT_REVIEW
        ):
            message["nextStep"] = None
        if output["status"] == "COMPLETE":
            output["status"] = "PARTIAL"
    return output


def make_flow(flow: Flow) -> tuple[Direct, Steps]:
    """The 1.0.0 form (`direct`) and the (start, resume) pair of one operation; state is JSON only."""

    def finish_with_checks(
        state: dict[str, Any], clean: dict[str, Any], output: dict[str, Any], checks: Checks
    ) -> dict[str, Any]:
        checks = checks[:MAX_POLICY_CHECKS]
        if not checks:
            return output
        requester = Requester(flow.declared, 3)
        requests = [
            policy_request(requester, flow.policy_kind, "google", str(text), str(clean["language"]), f"p{index}")
            for index, text in checks
        ]
        ids = {f"policy_{index}": request["id"] for (index, _text), request in zip(checks, requests, strict=True)}
        return {"state": {**state, "step": 3, "output": output, "checks": checks, "ids3": ids}, "tool_requests": requests}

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
            requester = Requester(flow.declared, 2)
            call = model_request(requester, clean, "mid", flow.model_text(clean, results))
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
            return finish_with_checks({"op": flow.operation, "payload": clean}, clean, output, checks)
        policy_results = {name: by_id[request_id] for name, request_id in state["ids3"].items() if request_id in by_id}
        return apply_policy(dict(state["output"]), state["checks"], policy_results, flow.policy_kind)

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
        return apply_policy(output, checks, results, flow.policy_kind) if checks else output

    return direct, (start, resume)
