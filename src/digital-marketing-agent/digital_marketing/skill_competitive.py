"""Skill 13, competitive intelligence: the comparison set the owner confirms, the baseline and the gap report, as proposals only."""

# Implements: architecture/reference/components/dma-skills-wave-1-pack.md §Skill 13 (sections 2 to 10, SK-13-R001 to R015)
# Implements: architecture/reference/components/dma-group-a-skill-invocation-build-pack.md §4.4 and §4.7 (declared tools, OwnerMessage)
# Constitutional basis: C-041, C-049, C-062, C-063, C-059

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from . import market_view
from .owner_message import item, owner_message
from .skill_support_b import (
    EvidenceMissingError,
    Request,
    Requester,
    copies_text,
    enough_data,
    error_of,
    finish,
    fold,
    guarded,
    key,
    llm_request,
    loop_required,
    not_ready,
    observation,
    pinned_layers,
    planned,
    plain,
    policy_request,
    policy_stamp,
    policy_verdict,
    proposal,
    range_from_basis,
    ref_of,
    usable_data,
)
from .skills import SkillInputDenied

SKILL_ID = "COMPETITIVE_INTELLIGENCE"
SKILL_VERSION = "1.0.0"
MAXIMUM_COMPETITORS = 3
DEFAULT_LAYERS = {"L3": "domain_beauty_artist@1", "L4": "skill_competitive_intelligence@1"}
PROPOSE = "PROPOSE_COMPARISON_SET"
BASELINE = "BASELINE_COMPETITORS"
REPORT = "COMPETITIVE_GAP_REPORT"
KINDS = {PROPOSE: "COMPARISON_SET_PROPOSAL", BASELINE: "COMPETITIVE_BASELINE", REPORT: "COMPETITIVE_GAP_REPORT"}
PHASES = {PROPOSE: ("I", "A"), BASELINE: ("O", "I", "E"), REPORT: ("O", "I", "E", "S", "A", "M")}
# Tool name -> required; every tool is optional, so a refused or failed read leaves a partial answer, never a guess.
TOOLS: dict[str, dict[str, bool]] = {
    PROPOSE: {"context.read": False, "policy.check": False},
    BASELINE: {
        "context.read": False,
        "ledger.read": False,
        "credit.estimate": False,
        "observe.read": False,
        "llm.complete": False,
    },
    REPORT: {
        "context.read": False,
        "ledger.read": False,
        "credit.estimate": False,
        "observe.read": False,
        "llm.complete": False,
        "policy.check": False,
    },
}
# Sources the registry does not make selectable yet (pack C 14.1, 14.2): never requested, always named as not observable.
NOT_OBSERVABLE = ("competitor.public", "meta.ad_library", "search.local_results")
MEASURES = ("rating", "review_count")
# What each measure is expressed in, so a fact can be judged for applicability by the market-view rules (WC229-R006).
MEASURE_UNITS = {"rating": "STARS_5", "review_count": "COUNT"}
GAP_METRIC = "enquiries_90d"
QUARTER_DAYS = 90
LADDER = (
    {"rung": "top_three_gaps_named_one_acted", "due": "quarter_1"},
    {"rung": "gap_halved_on_two_measures", "due": "quarter_2"},
    {"rung": "gap_not_easily_closed", "due": "quarter_3"},
)
# Google-derived competitor data is kept for the requesting relationship only and for 30 days at most (G13-1, FD-22).
RETENTION = {"tag": "google_derived", "maxDays": 30, "scope": "REQUESTING_RELATIONSHIP"}
MAXIMUM_TEXTS = 15


def _members(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """The confirmed comparison set. A name the owner removed or swapped is dropped here and is never read or kept."""
    removed = {fold(name) for name in payload.get("removedNames", []) if isinstance(name, str)}
    members: list[dict[str, Any]] = []
    for entry in payload.get("comparisonSet", []):
        if not isinstance(entry, dict) or entry.get("confirmed") is not True or not isinstance(entry.get("name"), str):
            continue
        name = plain(entry["name"], 120)
        if not name or fold(name) in removed:
            continue
        place = entry.get("placeRef")
        label = entry.get("labelRef")
        members.append(
            {
                "labelRef": plain(label, 64) if isinstance(label, str) and label else key("cmp", fold(name)),
                "name": name,
                "placeRef": plain(place, 120) if isinstance(place, str) and place.strip() else None,
                "visibility": "LOGIN_ONLY" if entry.get("visibility") == "LOGIN_ONLY" else "PUBLIC",
            }
        )
    return members


def _gate(op: str, members: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Readiness: a confirmed set of one to three, else NOT_READY, one question and no read."""
    if not members:
        return not_ready(
            KINDS[op], "comparison_set_missing", ask=item("comparison.name_up_to_three", {"max": MAXIMUM_COMPETITORS})
        )
    if len(members) > MAXIMUM_COMPETITORS:
        return not_ready(
            KINDS[op],
            "too_many_competitors",
            ask=item("comparison.choose_three", {"count": len(members)}),
            options=[item("comparison.candidate", {"name": member["name"]}) for member in members[:4]],
        )
    return None


# ---- PROPOSE_COMPARISON_SET -----------------------------------------------------------------------------------------
def _comparison_output(names: list[str], removed: set[str], limits: list[dict[str, str]]) -> dict[str, Any]:
    kept: list[str] = []
    dropped: list[dict[str, str]] = []
    for name in names:
        clean = plain(name, 120)
        if not clean or fold(clean) in {fold(existing) for existing in kept}:
            continue
        if fold(clean) in removed:
            dropped.append({"code": "owner_removed", "ref": ref_of("cmp", fold(clean))})
        else:
            kept.append(clean)
    extra = _limit_items(limits)
    if not kept or len(kept) > MAXIMUM_COMPETITORS:
        output = _gate(PROPOSE, [{"name": name} for name in kept])
        if output is None:
            raise SkillInputDenied("DMA_COMPETITIVE_SET_INVALID")
        output["ownerMessage"] = owner_message(
            unknown=[*output["ownerMessage"]["unknown"], *extra],
            ask=output["ownerMessage"]["ask"],
            options=output["ownerMessage"]["options"],
        )
        output["withheld"] = dropped
        return output
    labels = [
        proposal(
            "PROFILE_LABEL",
            ["cmp", fold(name)],
            name,
            {
                "type": "COMPARISON_LABEL",
                "role": "COMPETITOR",
                "provenance": "OWNER_SAID",
                "name": name,
                "labelRef": key("cmp", fold(name)),
                "state": "PROPOSED",
            },
            "A business the owner named; she confirms it or removes it.",
        )
        for name in kept
    ]
    ask = item("comparison.confirm_three" if len(kept) == MAXIMUM_COMPETITORS else "comparison.confirm_set", {"count": len(kept)})
    message = owner_message(
        observed=[item("comparison.proposed", {"count": len(kept)})],
        unknown=extra,
        ask=ask,
        next_step=item("comparison.read_after_confirm"),
    )
    return finish(KINDS[PROPOSE], "AWAITING_OWNER", labels, message, withheld=dropped, limitations=[x["code"] for x in limits])


def propose_comparison_set(payload: dict[str, Any]) -> dict[str, Any]:
    names = payload.get("names")
    if not isinstance(names, list):
        return loop_required(KINDS[PROPOSE])
    return _comparison_output([name for name in names if isinstance(name, str)], _removed(payload), [])


def _removed(payload: dict[str, Any]) -> set[str]:
    return {fold(name) for name in payload.get("removedNames", []) if isinstance(name, str)}


def _propose_start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
    if isinstance(payload.get("names"), list):
        return None
    read = guarded(request)("context.read", {"kinds": ["facts", "profile"]}, "none", "the names the owner gave", False, "c")
    state = {"op": PROPOSE, "step": 1, "phase": "names", "contextId": read["id"], "removed": sorted(_removed(payload))}
    return planned(state, [read])


def _propose_resume(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    result = results.get(state["contextId"], {})
    data = usable_data(result)
    limits: list[dict[str, str]] = []
    if data is None:
        limits.append({"code": "scope_denied" if error_of(result) == "scope_denied" else "context_unavailable"})
    names = [
        str(fact["value"])
        for fact in (data or {}).get("facts", [])
        if isinstance(fact, dict) and fact.get("key") == "competitor_name" and fact.get("provenance") == "OWNER_SAID"
    ]
    return _comparison_output(names, set(state["removed"]), limits)


# ---- BASELINE_COMPETITORS and COMPETITIVE_GAP_REPORT ----------------------------------------------------------------
def build_gap_finding(measure: str, own: Any, competitor: Any, member: dict[str, Any]) -> dict[str, Any] | None:
    """A gap or a lead needs both sides observed, each with its evidence; one side missing is refused, a tie is no finding."""
    for side_name, side in (("own", own), ("competitor", competitor)):
        value = side.get("value") if isinstance(side, dict) else None
        if (
            not isinstance(side, dict)
            or side.get("provenance") != "OBSERVED"
            or not side.get("evidence")
            or not isinstance(value, (int, float))
            or isinstance(value, bool)
        ):
            raise EvidenceMissingError(side_name)
    if own["value"] == competitor["value"]:
        return None
    return {
        "measure": measure,
        "ownValue": own["value"],
        "competitorRef": member["labelRef"],
        "competitorName": member["name"],
        "competitorValue": competitor["value"],
        "side": "TRAIL" if competitor["value"] > own["value"] else "LEAD",
        "evidenceRefs": [str(own["evidence"]), str(competitor["evidence"])],
        "provenance": {"ownValue": "OBSERVED", "competitorValue": "OBSERVED"},
    }


def _start_reads(op: str) -> Callable[[dict[str, Any], Request], dict[str, Any] | None]:
    def start(payload: dict[str, Any], request: Request) -> dict[str, Any] | None:
        members = _members(payload)
        if _gate(op, members) is not None:
            return None  # NOT_READY reads nothing
        layers = pinned_layers(payload, DEFAULT_LAYERS) if op == REPORT else dict(DEFAULT_LAYERS)
        build = guarded(request)
        own_raw = payload.get("own")
        own: dict[str, Any] = own_raw if isinstance(own_raw, dict) else {}
        policy_raw = payload.get("sourcePolicy")
        policy: dict[str, Any] = policy_raw if isinstance(policy_raw, dict) else {}
        enabled = "competitor_place" in policy.get("targetClasses", [])
        limits: list[dict[str, str]] = []
        competitors: list[dict[str, Any]] = []
        for member in members:
            if member["visibility"] == "LOGIN_ONLY":
                limits.append({"code": "competitor_login_only", "name": member["name"]})
            elif member["placeRef"] is None:
                limits.append({"code": "competitor_place_unnamed", "name": member["name"]})
            elif not enabled:
                limits.append({"code": "competitor_reads_off"})
            else:
                competitors.append(member)
        requests = [
            build(
                "ledger.read",
                {"skill": SKILL_ID, "days": QUARTER_DAYS},
                "none",
                "what worked before for this business",
                False,
                "l",
            ),
            build("context.read", {"kinds": ["facts", "profile"]}, "none", "what the owner has said", False, "c"),
        ]
        ids: dict[str, str] = {"ledger": requests[0]["id"], "context": requests[1]["id"]}
        plan = (
            ("place", own.get("placeRef"), "google.place_public", "place", "rating_and_reviews"),
            ("site", own.get("siteRef"), "site.audit", "site", "site_basics"),
        )
        reads = []
        for name, ref, source, target_key, question in plan:
            if isinstance(ref, str) and ref.strip():
                reads.append(
                    build(
                        "observe.read",
                        {
                            "source": source,
                            "target": {target_key: plain(ref, 120)},
                            "question": question,
                            "purpose": "competitive_intelligence",
                        },
                        "read",
                        f"read the business's own {name}",
                        False,
                        f"o{name[0]}",
                    )
                )
                ids[name] = reads[-1]["id"]
        if own.get("instagramConnected") is True:
            reads.append(
                build(
                    "observe.read",
                    {
                        "source": "instagram.connected_media",
                        "target": {"platform": "instagram"},
                        "question": "posting_rhythm",
                        "purpose": "competitive_intelligence",
                    },
                    "read",
                    "read the business's own Instagram",
                    False,
                    "oi",
                )
            )
            ids["instagram"] = reads[-1]["id"]
        units = {
            "observation.read.google_place": (1 if "place" in ids else 0) + len(competitors),
            "observation.read.site_audit": 1 if "site" in ids else 0,
        }
        items = [{"componentId": name, "units": count} for name, count in units.items() if count]
        if items:
            requests.append(build("credit.estimate", {"items": items}, "none", "what these reads cost", False, "e"))
        requests.extend(reads)
        state = {
            "op": op,
            "step": 1,
            "phase": "own",
            "layers": layers,
            "language": plain(payload.get("language", "en"), 35) or "en",
            "asOf": plain(payload.get("asOf", ""), 40),
            # the platform's observation record, when it served one: a side the record does not support is not compared (source fidelity)
            **({"observationRecord": payload["observationRecord"]} if isinstance(payload.get("observationRecord"), dict) else {}),
            "ids": ids,
            "limits": limits,
            "competitors": competitors,
            "members": members,
        }
        return planned(state, requests)

    return start


def _resume(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    phase = state["phase"]
    if state["op"] == PROPOSE:
        return _propose_resume(state, results)
    if phase == "own":
        return _after_own(state, results)
    if phase == "competitors":
        return _after_competitors(state, results)
    if phase == "respond":
        return _after_response(state, results)
    if phase == "check":
        return _after_check(state, results)
    raise SkillInputDenied("DMA_COMPETITIVE_PHASE_INVALID")


def _next(state: dict[str, Any], phase: str, **changes: Any) -> dict[str, Any]:
    return {**state, "step": state["step"] + 1, "phase": phase, **changes}


def _after_own(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    ids = state["ids"]
    limits = list(state["limits"])
    context = results.get(ids["context"], {})
    if usable_data(context) is None:
        limits.append({"code": "scope_denied" if error_of(context) == "scope_denied" else "context_unavailable"})
    ledger = usable_data(results.get(ids["ledger"]))
    own: dict[str, Any] = {}
    for name in ("place", "site", "instagram"):
        if name not in ids:
            continue
        read = observation(results.get(ids[name]))
        if read is None:
            limits.append({"code": "own_side_missing", "source": name})
            continue
        facts, observed_at = read
        own[name] = {
            "observedAt": observed_at,
            "facts": {
                fact_key: {"value": fact.get("value"), "evidence": plain(fact["evidence"], 256)}
                for fact_key, fact in facts.items()
            },
        }
    prediction = range_from_basis(ledger, GAP_METRIC, "enquiries", QUARTER_DAYS)
    carried = {
        "own": own,
        "limits": limits,
        "prediction": prediction,
        "enough": enough_data(ledger, GAP_METRIC) or prediction is not None,
    }
    if not state["competitors"] or "place" not in own:
        return _conclude({**state, **carried}, {}, [])
    requester = Requester(TOOLS[state["op"]], state["step"] + 1)
    requests = []
    for index, member in enumerate(state["competitors"]):
        target = {"place": member["placeRef"]}  # the platform's source policy classifies the target; no flag is typed here
        requests.append(
            requester(
                "observe.read",
                {
                    "source": "google.place_public",
                    "target": target,
                    "question": "rating_and_reviews",
                    "purpose": "competitive_intelligence",
                },
                "read",
                "read a place the owner named",
                False,
                f"k{index}",
            )
        )
    return planned(_next(state, "competitors", **carried, readIds=[request["id"] for request in requests]), requests)


def _after_competitors(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    limits = list(state["limits"])
    comp: dict[str, Any] = {}
    texts: list[str] = []
    for member, read_id in zip(state["competitors"], state["readIds"], strict=True):
        result = results.get(read_id, {})
        read = observation(result)
        if read is None:
            code = error_of(result)
            reason = {"terms_blocked": "competitor_terms_blocked", "target_class_not_enabled": "competitor_reads_off"}
            limits.append({"code": reason.get(code, "competitor_read_partial"), "name": member["name"]})
            continue
        facts, observed_at = read
        data = usable_data(result) or {}
        if data.get("status") == "partial" or any(measure not in facts for measure in MEASURES):
            limits.append({"code": "competitor_read_partial", "name": member["name"]})
        comp[member["labelRef"]] = {
            "member": member,
            "observedAt": observed_at,
            "facts": {
                fact_key: {"value": fact.get("value"), "evidence": plain(fact["evidence"], 256)}
                for fact_key, fact in facts.items()
            },
        }
        texts.extend(
            plain(review.get("text"), 300)
            for review in data.get("reviews", [])[:5]
            if isinstance(review, dict) and review.get("text")
        )
    return _conclude({**state, "limits": limits}, comp, texts[:MAXIMUM_TEXTS])


def _applicable(
    measure: str, side: dict[str, Any], observed_at: Any, as_of: Any, rules: market_view.MarketRules, record: Any = None
) -> bool:
    """Whether one side of a comparison is still applicable evidence: dated, in a comparable unit and within what its measure allows (the market-view rules). A side
    that is not is not compared and is not invented; without a date to judge against, nothing is changed."""
    today = market_view._day(as_of)
    if today is None:
        return True
    fact = {
        "measure": measure,
        "value": side.get("value"),
        "unit": MEASURE_UNITS[measure],
        "observedAt": observed_at,
        "source": {"kind": "GOOGLE_LISTING", "ref": side.get("evidence")},
    }
    reasons = [
        reason for reason in market_view.judge(fact, today, rules, record) if reason not in (market_view.NO_VALUE, market_view.NO_SOURCE)
    ]
    return not reasons


def _findings(state: dict[str, Any], comp: dict[str, Any]) -> list[dict[str, Any]]:
    own = state["own"].get("place", {}).get("facts", {})
    own_observed = state["own"].get("place", {}).get("observedAt")
    rules = market_view.load_rules()
    # The platform's observation record, when the caller served one: a side that the record does not support is not compared (source fidelity). Absent, nothing changes.
    record = state.get("observationRecord") if isinstance(state.get("observationRecord"), dict) else None
    findings: list[dict[str, Any]] = []
    for entry in comp.values():
        for measure in MEASURES:
            if (
                measure in own
                and measure in entry["facts"]
                and _applicable(measure, entry["facts"][measure], entry["observedAt"], state.get("asOf"), rules, record)
                and _applicable(measure, own[measure], own_observed or entry["observedAt"], state.get("asOf"), rules, record)
            ):
                try:
                    found = build_gap_finding(
                        measure,
                        {**own[measure], "provenance": "OBSERVED"},
                        {**entry["facts"][measure], "provenance": "OBSERVED"},
                        entry["member"],
                    )
                except EvidenceMissingError:
                    continue  # a side that is not a number is not compared
                if found is not None:
                    found["observedAt"] = entry["observedAt"]
                    findings.append(found)
    return findings


def _conclude(state: dict[str, Any], comp: dict[str, Any], texts: list[str]) -> dict[str, Any]:
    findings = _findings(state, comp)
    trailing = [found for found in findings if found["side"] == "TRAIL"]
    if state["op"] == REPORT and trailing:
        largest = max(
            trailing, key=lambda found: (found["competitorValue"] - found["ownValue"]) / max(found["competitorValue"], 1)
        )
        requester = Requester(TOOLS[REPORT], state["step"] + 1)
        text = f"Propose one response to the largest gap on {largest['measure']}. Use only the business's own facts."
        request = llm_request(requester, state["layers"], text, state["language"], "one response to the largest gap", "m")
        return planned(
            _next(state, "respond", findings=findings, texts=texts, target=largest["measure"], modelId=request["id"]), [request]
        )
    return _final(state, findings, None, None)


def _after_response(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    limits = list(state["limits"])
    data = usable_data(results.get(state["modelId"]))
    response = data.get("response") if data else None
    text = plain(response.get("text"), 400) if isinstance(response, dict) else ""
    if not text:
        limits.append({"code": "model_unavailable"})
        return _final({**state, "limits": limits}, state["findings"], None, None)
    if copies_text(text, state["texts"]):
        limits.append({"code": "response_copied"})
        return _final({**state, "limits": limits}, state["findings"], None, None)
    requester = Requester(TOOLS[REPORT], state["step"] + 1)
    check = policy_request(requester, "COMPETITIVE_RESPONSE", "google_business", text, state["language"], "p")
    return planned(_next(state, "check", responseText=text, checkId=check["id"]), [check])


def _after_check(state: dict[str, Any], results: dict[str, dict[str, Any]]) -> dict[str, Any]:
    verdict, rule_set = policy_verdict(results.get(state["checkId"]))
    withheld = []
    response: dict[str, Any] | None = {"text": state["responseText"], "policy": policy_stamp(verdict, rule_set)}
    if verdict != "ALLOW":
        withheld.append({"code": "response_held", "ref": ref_of("response", state["target"])})
        response = None
    return _final(state, state["findings"], response, withheld)


def _gap_proposal(op: str, found: dict[str, Any]) -> dict[str, Any]:
    payload = {
        "type": "COMPETITIVE_GAP_FINDING",
        "skillId": SKILL_ID,
        "operation": op,
        "side": found["side"],
        "measure": found["measure"],
        "ownValue": found["ownValue"],
        "competitorRef": found["competitorRef"],
        "competitorValue": found["competitorValue"],
        "evidenceRefs": found["evidenceRefs"],
        "provenance": found["provenance"],
        "observedAt": found["observedAt"],
        "retention": dict(RETENTION),
    }
    title = f"{found['measure'].replace('_', ' ').capitalize()}: you {found['ownValue']}, {found['competitorName']} {found['competitorValue']}"
    return proposal(
        "FINDING",
        [op, found["measure"], found["competitorRef"]],
        title,
        payload,
        "Both sides were read and are shown with their source.",
    )


def _final(
    state: dict[str, Any], findings: list[dict[str, Any]], response: dict[str, Any] | None, withheld: list[dict[str, str]] | None
) -> dict[str, Any]:
    op = state["op"]
    limits = list(state["limits"])
    prediction = state.get("prediction")
    if op == REPORT and not state.get("enough", False):
        limits.append({"code": "data_not_enough"})
    proposals = [_gap_proposal(op, found) for found in findings]
    as_of = (
        state["asOf"]
        or next((entry["observedAt"] for entry in state["own"].values() if entry.get("observedAt")), "")
        or "not_dated"
    )
    if op == BASELINE:
        trailing = sum(1 for found in findings if found["side"] == "TRAIL")
        goal = {
            "type": "LADDER_GOAL",
            "skillId": SKILL_ID,
            "measure": "competitive_gaps_acted_on_per_quarter",
            "baseline": {"value": str(trailing), "provenance": "OBSERVED"},
            "asOf": as_of,
            "source": "OBSERVED",
            "ladder": [dict(rung) for rung in LADDER],
            "target": "gaps_acted_on",
            "cadence": "MONTHLY",
            "authorityState": "CUSTOMER_APPROVAL",
        }
        proposals.append(
            proposal("GOAL", [op, "gaps"], "Competitive gaps acted on each quarter", goal, "Baseline is the count of gaps named.")
        )
    response_key = None
    if op == REPORT and response is not None:
        if prediction is not None:
            proposals.append(
                proposal(
                    "PREDICTION",
                    [op, "range"],
                    "Expected range before acting",
                    {**prediction, "skillId": SKILL_ID, "operation": op},
                    "A range from this business's own results.",
                )
            )
        expected: Any = (
            {key_name: prediction[key_name] for key_name in ("metric", "low", "high", "unit", "confidence", "horizonDays")}
            if prediction is not None
            else "impact_unknown"
        )
        evidence = [ref for found in findings if found["measure"] == state["target"] for ref in found["evidenceRefs"]]
        reply = proposal(
            "FINDING",
            [op, "response", state["target"]],
            "One response to the largest gap",
            {
                "type": "COMPETITIVE_GAP_FINDING",
                "skillId": SKILL_ID,
                "operation": op,
                "side": "RESPONSE",
                "measure": state["target"],
                "evidenceRefs": list(dict.fromkeys(evidence)),
                "provenance": {"response": "INFERRED"},
                "observedAt": as_of,
                "response": {"text": response["text"], "expectedRange": expected},
                "policy": response["policy"],
            },
            "Written for this business only, from what was seen.",
        )
        response_key = reply["proposalKey"]
        proposals.append(reply)
    if op == REPORT:
        lines = [
            {"findingKey": made["proposalKey"], "measure": made["payload"]["measure"], "side": made["payload"]["side"]}
            for made in proposals
            if made["kind"] == "FINDING" and made["payload"]["side"] != "RESPONSE"
        ]
        digest = {
            "type": "COMPETITIVE_GAP_DIGEST",
            "period": as_of,
            "lines": lines,
            "limitations": list(dict.fromkeys(entry["code"] for entry in limits)),
            "responseKey": response_key,
        }
        proposals.append(
            proposal("DIGEST", [op, as_of], "Where you trail and where you lead", digest, "Each line cites a finding.")
        )
    status = "PARTIAL" if any(entry["code"] != "data_not_enough" for entry in limits) else "COMPLETE"
    observed = [
        item(
            "gap.found",
            {"measure": found["measure"], "side": found["side"].lower(), "competitor": found["competitorName"]},
            found["evidenceRefs"],
        )
        for found in findings
    ]
    unknown = [*_limit_items(limits), *(item("source.not_observable_yet", {"source": source}) for source in NOT_OBSERVABLE)]
    message = owner_message(
        observed=observed,
        unknown=unknown,
        next_step=item("report.review", {"count": len(proposals)}) if proposals else item("findings.none"),
        evidence_refs=[ref for found in findings for ref in found["evidenceRefs"]],
    )
    return finish(KINDS[op], status, proposals, message, withheld=withheld or [], limitations=[entry["code"] for entry in limits])


_LIMIT_CODES = {
    "competitor_reads_off": "competitor.reads_not_enabled",
    "competitor_terms_blocked": "competitor.terms_blocked",
    "competitor_login_only": "competitor.login_only",
    "competitor_place_unnamed": "competitor.place_not_named",
    "competitor_read_partial": "competitor.read_partial",
    "own_side_missing": "source.unavailable",
    "scope_denied": "scope.denied",
    "context_unavailable": "context.unavailable",
    "data_not_enough": "data.not_enough",
    "model_unavailable": "model.unavailable",
    "response_copied": "response.refused",
}


def _limit_items(limits: list[dict[str, str]]) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for entry in limits:
        params: dict[str, Any] = {name: entry[name] for name in ("name", "source") if name in entry}
        built = item(_LIMIT_CODES[entry["code"]], params or None)
        if built not in items:
            items.append(built)
    return items


def _fallback(op: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def handler(payload: dict[str, Any]) -> dict[str, Any]:
        return _gate(op, _members(payload)) or loop_required(KINDS[op])

    return handler


baseline_competitors = _fallback(BASELINE)
competitive_gap_report = _fallback(REPORT)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, PROPOSE): propose_comparison_set,
    (SKILL_ID, BASELINE): baseline_competitors,
    (SKILL_ID, REPORT): competitive_gap_report,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, PROPOSE): (_propose_start, _resume),
    (SKILL_ID, BASELINE): (_start_reads(BASELINE), _resume),
    (SKILL_ID, REPORT): (_start_reads(REPORT), _resume),
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, PROPOSE): {"PROFILE_LABEL": "COMPARISON_LABEL"},
    (SKILL_ID, BASELINE): {"FINDING": "COMPETITIVE_GAP_FINDING", "GOAL": "LADDER_GOAL"},
    (SKILL_ID, REPORT): {
        "FINDING": "COMPETITIVE_GAP_FINDING",
        "DIGEST": "COMPETITIVE_GAP_DIGEST",
        "PREDICTION": "PREDICTION_RANGE",
        "LESSON": "RELATIONSHIP_LESSON",
    },
}

__all__ = ["OPERATIONS", "PAYLOAD_TYPES", "STEPPED_OPERATIONS", "build_gap_finding"]
