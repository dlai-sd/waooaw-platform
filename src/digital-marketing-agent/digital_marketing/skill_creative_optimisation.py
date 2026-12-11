"""Skill 11C, dynamic creative optimisation: test readiness from the owner's own rates, one proposed rotation of approved creatives, and the results read-back."""

# Implements: architecture/reference/components/dma-skills-wave-5-pack.md §6 Skill 11c (SK-11C-R001 to SK-11C-R014)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R262 to WC218-R275
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from typing import Any

from .operation import _key
from .owner_message import item
from .skill_shared_a import request_builder
from .skill_support_b import policy_verdict, usable_data
from .skill_wave3_common import (
    CHANNELS,
    Results,
    cite,
    clean_text,
    context_refs,
    context_request,
    cost_not_cleared,
    credit_decision,
    credit_request,
    domain_layer,
    entries,
    evidence_of,
    finding_proposal,
    ledger_ready,
    ledger_request,
    model_info,
    model_json,
    model_request,
    model_unavailable,
    payload_language,
    pinned_layers,
    result_body,
    stepped,
    usable,
)
from .skill_wave4f_common import (
    PENDING,
    ask_unless_known,
    build_index,
    checked_message,
    executor_needed,
    fact_keys,
    guard_payload,
    guarded,
    policy_args,
    prediction_for,
    review_result,
    tool_ids,
)
from .skill_wave5h_common import (
    E3_PACK,
    clean_claim_text,
    fact_value,
    sample_gate,
    wait_for,
    with_counsel,
    without_ask,
)
from .skills import SkillInputDenied

SKILL_ID = "ADVANCED_CREATIVE_OPTIMIZATION"
L4_LAYER = "skill_creative_optimisation@1"
HORIZON_DAYS = 28
METRICS = ("click_rate", "enquiries")
ELEMENTS = frozenset({"image", "line", "offer", "story", "headline", "call_to_action"})
RUNGS = ("sketch", "preview", "final")
ROTATION_KEYS = frozenset({"creatives", "elementVaried", "retire", "capShare", "evidenceIds", "newCreative"})
AUTOPILOT_KEYS = frozenset({"winner", "selectWinner", "switchTo", "autoSwitch", "auto", "switch"})
STANDING_UNKNOWN = ("nei.creative_results", "nei.fatigue", "nei.campaign_status", "nei.creative_library")
MAX_CREATIVES = 3
_KEEP = ("toolResults", "channel")
_REF = re.compile(r"^[A-Za-z0-9_.:-]{1,64}$")
_UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_ASK_FOR = {
    "campaign_missing": "campaign_running", "volume_missing": "forecast_volume", "baseline_missing": "baseline_rate",
    "lift_missing": "smallest_lift",
}  # fmt: skip
Plan = tuple[list[dict[str, Any]], dict[str, str]]


def _validate(operation: str) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def validate(payload: dict[str, Any]) -> dict[str, Any]:
        guard_payload(payload)
        clean: dict[str, Any] = {name: payload[name] for name in _KEEP if name in payload}
        clean["operation"] = operation
        clean["language"] = payload_language(payload)
        if clean_text(payload.get("domain"), 80) is None:
            raise SkillInputDenied("DMA_CREATIVE_DOMAIN_INVALID")
        clean["domain"] = payload["domain"]
        if clean.setdefault("channel", "facebook") not in CHANNELS:
            raise SkillInputDenied("DMA_SKILL_CHANNEL_INVALID")
        clean["promptLayers"] = pinned_layers(payload, domain_layer(payload), L4_LAYER)
        clean["contextRefs"] = context_refs(payload)
        return clean

    return validate


# ------------------------------------------------------------------------------------------------ what the owner holds
def creative_state(res: Results) -> dict[str, Any]:
    """The creatives she approved, the share of the cap she approved, whether a campaign runs and where the picture ladder stands.

    Every figure is the owner's own fact with an id, a provenance and a date; a fact without them is not read.
    """
    context = res.get("context")
    assets: dict[str, dict[str, str]] = {}
    for entry in entries(context, "facts"):
        evidence = evidence_of(entry)
        if entry.get("key") == "approved_creative" and evidence and isinstance(entry.get("assetRef"), str):
            if _REF.fullmatch(entry["assetRef"]):
                assets.setdefault(entry["assetRef"], evidence)
    share, share_evidence = fact_value(context, "approved_cap_share")
    share_ok = isinstance(share, (int, float)) and not isinstance(share, bool) and 0 < share <= 1
    running, running_evidence = fact_value(context, "campaign_running")
    ladder_entry = next((e for e in entries(context, "facts") if e.get("key") == "creative_ladder" and evidence_of(e)), None)
    return {
        "assets": assets,
        "share": float(share) if share_ok else None,
        "shareEvidence": share_evidence if share_ok else None,
        "running": running is True,
        "runningEvidence": running_evidence if running is True else None,
        "ladder": ladder_entry,
        "keys": fact_keys(context),
    }


def next_rung(ladder: Mapping[str, Any] | None) -> str:
    """Sketch, then preview, then final: the next picture is the first rung the owner has not yet approved."""
    sketch = ladder.get("sketchArtifactId") if ladder else None
    preview = ladder.get("previewArtifactId") if ladder else None
    if not (isinstance(sketch, str) and _UUID.fullmatch(sketch)):
        return "sketch"
    return "preview" if not (isinstance(preview, str) and _UUID.fullmatch(preview)) else "final"


def render_args(ladder: Mapping[str, Any] | None, rung: str) -> dict[str, Any] | None:
    """The arguments of `media.render`, only from the platform's own brief artifact; None when the brief is not held."""
    if not ladder:
        return None
    artifact, digest = ladder.get("briefArtifactId"), ladder.get("briefDigest")
    if not (isinstance(artifact, str) and _UUID.fullmatch(artifact) and isinstance(digest, str) and _DIGEST.fullmatch(digest)):
        return None
    sketch, preview = ladder.get("sketchArtifactId"), ladder.get("previewArtifactId")
    consent = ladder.get("likenessConsentId")
    rights: dict[str, Any] = {"usesPersonLikeness": ladder.get("usesPersonLikeness") is True}
    if isinstance(consent, str) and _UUID.fullmatch(consent):
        rights["likenessConsentId"] = consent
    return {
        "rung": rung, "kind": "image", "count": 1, "brief": {"artifactId": artifact, "digest": digest},
        "approvedSketchArtifactId": sketch if rung != "sketch" else None,
        "approvedPreviewArtifactId": preview if rung == "final" else None,
        "rights": rights,
    }  # fmt: skip


def _readiness(res: Results, state: Mapping[str, Any], variants: int) -> dict[str, Any]:
    """No running campaign, or a forecast volume below the sample every variant needs, or an unknown rate, is "not met"."""
    gate = sample_gate(res.get("context"), variants)
    if not state["running"]:
        return {**gate, "met": False, "reason": "campaign_missing"}
    return gate


def _readiness_result(kind: str, gate: Mapping[str, Any], state: Mapping[str, Any]) -> dict[str, Any]:
    """The readiness finding and the one question; a failed gate offers her organic posts as the test and names no rotation."""
    met = bool(gate["met"])
    reason = str(gate["reason"])
    evidence = [*gate["evidence"], *([state["runningEvidence"]] if state["runningEvidence"] else [])]
    proposal = finding_proposal(
        "CREATIVE_FINDING", "Test readiness", "Whether a creative test can run.", "READINESS", reason or "ready",
        ready=met, reason=reason or None, requiredSamplePerVariant=gate["required"], forecastVolume=gate["forecast"],
        variants=gate["variants"], organicTestOffered=not met,
        reportedAs="directional_not_tested" if reason == "volume_too_small" else None, evidence=evidence,
        limitations=["creative_results_unread"],
    )  # fmt: skip
    asked = _ASK_FOR.get(reason)
    if met and not state["assets"]:
        asked = "approved_creative"
    observed = [item("campaign.recorded_running", {}, [state["runningEvidence"]["id"]])] if state["runningEvidence"] else []
    unknown = [item(code) for code in STANDING_UNKNOWN]
    if not met:
        unknown.append(item("not_ready.reason", {"reason": reason}))
    message = checked_message(
        state["keys"],
        observed=observed,
        unknown=unknown,
        ask=ask_unless_known(state["keys"], asked) if asked else None,
        next_step=item("creative.propose_rotation") if met else item("creative.wait_or_use_organic"),
        options=[] if met else [item("option.wait"), item("option.use_organic")],
        evidence_refs=[entry["id"] for entry in evidence],
    )
    limits = ["counsel_not_reviewed", "creative_unread", *([reason] if reason else [])]
    return result_body(kind, "COMPLETE" if met else "NOT_READY", with_counsel([proposal]), limits, message)


# ------------------------------------------------------------------------------------------------ ASSESS_CREATIVE_TEST_READINESS
def _plan_assess(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [context_request(request, ["facts", "goals", "connections"]), ledger_request(request, SKILL_ID, False)]
    return requests, tool_ids(requests)


def _assemble_assess(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    state = creative_state(res)
    return _readiness_result("CREATIVE_TEST_READINESS", _readiness(res, state, max(2, len(state["assets"]))), state)


# ------------------------------------------------------------------------------------------------ PROPOSE_CREATIVE_ROTATION
def _plan_rotation(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [
        context_request(request, ["facts", "goals", "connections"]),
        ledger_request(request, SKILL_ID, False),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=PROPOSE_CREATIVE_ROTATION"),
    ]
    return requests, tool_ids(requests)


def check_rotation(raw: Any, state: Mapping[str, Any], index: Mapping[str, dict[str, str]]) -> tuple[dict[str, Any] | None, str]:
    """The rotation is held inside what she approved: her creatives, her share, one element, and no choice of a winner."""
    if not isinstance(raw, Mapping):
        return None, "rotation_missing"
    extra = set(raw) - ROTATION_KEYS
    if extra & AUTOPILOT_KEYS:
        return None, "autopilot_refused"
    if extra:
        return None, "envelope_exceeded"
    element = raw.get("elementVaried")
    if not isinstance(element, str) or element not in ELEMENTS:
        return None, "one_element_only"
    creatives, retire = raw.get("creatives"), raw.get("retire", [])
    if not isinstance(creatives, list) or not isinstance(retire, list):
        return None, "rotation_missing"
    if not all(isinstance(ref, str) and ref in state["assets"] for ref in [*creatives, *retire]):
        return None, "asset_not_approved"
    if not 2 <= len(set(creatives)) <= MAX_CREATIVES:
        return None, "creatives_count"
    share = raw.get("capShare")
    if state["share"] is None:
        return None, "cap_share_unknown"
    if not isinstance(share, (int, float)) or isinstance(share, bool) or not 0 < share <= state["share"]:
        return None, "cap_share_exceeded"
    evidence = cite(index, raw.get("evidenceIds"))
    if evidence is None:
        return None, "evidence_missing"
    new = raw.get("newCreative")
    if new is not None and (not isinstance(new, Mapping) or clean_claim_text(new.get("text"), 300) is None):
        return None, "claim_banned"
    return {
        "creatives": list(dict.fromkeys(creatives)), "elementVaried": element, "retire": list(dict.fromkeys(retire)),
        "capShare": float(share), "evidence": evidence, "newCreative": dict(new) if new else None,
    }, ""  # fmt: skip


def _held(kind: str, code: str, state: Mapping[str, Any]) -> dict[str, Any]:
    message = checked_message(
        state["keys"],
        unknown=[item("nei.not_enough_information"), item("not_ready.reason", {"reason": code})],
        next_step=item("creative.fix_first_item"),
    )
    return result_body(kind, "PARTIAL", [], ["counsel_not_reviewed", "not_enough_info"], message, [{"code": code}])


def _assemble_rotation(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    kind = "CREATIVE_ROTATION_PLAN"
    state = creative_state(res)
    gate = _readiness(res, state, max(2, len(state["assets"])))
    if not gate["met"]:
        return _readiness_result(kind, gate, state)
    decision = credit_decision(res.get("credit"))
    if decision != "PROCEED":
        return cost_not_cleared(kind, decision, ["counsel_not_reviewed"])
    parsed = model_json(res.get("model"))
    if parsed is None:
        return model_unavailable(kind, res.get("model"), ["counsel_not_reviewed"])
    index = build_index(res, ("facts",))
    rotation, code = check_rotation(parsed.get("rotation"), state, index)
    if rotation is None:
        return _held(kind, code, state)
    exact = _readiness(res, state, len(rotation["creatives"]))
    if not exact["met"]:
        return _readiness_result(kind, exact, state)
    prediction, why = prediction_for(
        parsed.get("prediction"), index, METRICS, HORIZON_DAYS, SKILL_ID, "PROPOSE_CREATIVE_ROTATION",
        ledger_ready(res.get("ledger")), *rotation["creatives"],
    )  # fmt: skip
    withheld: list[dict[str, str]] = [{"code": why}] if why == "prediction_refused" else []
    new = _new_creative(rotation["newCreative"], state, withheld)
    pending = {
        "rotation": rotation, "prediction": prediction, "why": why, "gate": exact, "withheld": withheld, "new": new,
        "info": model_info(res.get("model")), "known": sorted(state["keys"]), "ladder": state["ladder"],
        "shareEvidence": state["shareEvidence"], "assets": len(state["assets"]),
    }  # fmt: skip
    return {PENDING: pending}


def _new_creative(
    raw: Mapping[str, Any] | None, state: Mapping[str, Any], withheld: list[dict[str, str]]
) -> dict[str, Any] | None:
    """A new creative asked for on the ladder: its rung must be the next one, never a skipped one (its text is already clean)."""
    if raw is None:
        return None
    wanted = raw.get("rung", next_rung(state["ladder"]))
    if wanted != next_rung(state["ladder"]):
        withheld.append({"code": "ladder_order"})
        return None
    return {"text": str(raw["text"]).strip(), "rung": wanted}


def _finalize(
    payload: dict[str, Any],
    pending: Mapping[str, Any],
    estimate: str,
    policy: Mapping[str, Any] | None,
    rendered: Mapping[str, Any] | None,
) -> dict[str, Any]:
    kind = "CREATIVE_ROTATION_PLAN"
    rotation, new, info = pending["rotation"], pending["new"], pending["info"]
    withheld = list(pending["withheld"])
    verdict, rule_set = policy_verdict(policy) if new else ("", "")
    held_why = ""
    if new and verdict != "ALLOW":
        # A verdict the checker did not give (not enabled, unavailable) is "not checked by the platform yet", never a pass.
        answered = (usable_data(policy) or {}).get("verdict") in {"ALLOW_WITH_CHANGES", "HOLD_FOR_OWNER", "BLOCK"}
        held_why = "policy_blocked" if verdict == "BLOCK" else ("policy_held" if answered else "policy_unavailable")
        withheld.append({"code": held_why})
    model = {"modelUsed": info["modelUsed"], **({"fallbackFrom": info["fallbackFrom"]} if "fallbackFrom" in info else {})}
    cited = rotation["evidence"]
    limits = [wait_for("ads executor"), "counsel_not_reviewed"]
    proposals: list[dict[str, Any]] = [pending["prediction"]] if pending["prediction"] else []
    proposals.append(
        finding_proposal(
            "CREATIVE_ROTATION",
            "Creative rotation",
            "One element varied across the approved creatives.",
            "PLAN",
            rotation["elementVaried"],
            *rotation["creatives"],
            creatives=rotation["creatives"],
            elementVaried=rotation["elementVaried"],
            elementBasis={"provenance": "INFERRED", "evidenceIds": [entry["id"] for entry in cited]},
            retire=rotation["retire"],
            capShare=rotation["capShare"],
            duration={"days": HORIZON_DAYS},
            evidence=cited,
            limitations=limits,
            needsExecutor="ads executor",
            standingRuleEligible=False,
            ownerActs=["APPROVAL", "SCOPE_CONFIRMATION"],
            successorVersion=True,
            executorNeeded=executor_needed("none", E3_PACK),
            **model,
        )
    )
    picture = "NOT_REQUESTED"
    if estimate != "PROCEED" and new:
        picture = "COST_HELD"
        withheld.append({"code": "cost_not_cleared"})
    elif rendered is not None:
        picture = "RENDERED" if usable(rendered) else "RENDER_FAILED"
    elif new and estimate == "PROCEED" and verdict == "ALLOW":
        picture = "RENDER_NOT_READY"
    if new and verdict == "ALLOW":
        proposals.append(_content(new, pending, policy, rule_set, picture, rendered, model))
    elif new:
        proposals.append(
            finding_proposal(
                "CREATIVE_FINDING", "Creative text held", "The wording was not proposed.", "POLICY_HELD", held_why,
                reason=held_why, evidence=cited, limitations=["no_text_proposed"], **model,
            )
        )  # fmt: skip
    unknown = [item(code) for code in STANDING_UNKNOWN]
    if pending["prediction"] is None:
        unknown.append(item("nei.prediction", {"reason": pending["why"]}))
    ask: dict[str, Any] | None = None
    options = [item("option.approve"), item("option.edit"), item("option.skip")]
    if estimate != "PROCEED" and new:
        unknown.append(item("limit.cost_not_cleared", {"decision": estimate.lower()}))
        ask = item("ask.approve_cost") if estimate == "NEEDS_OWNER_YES" else None
        options = (
            [item("option.approve_cost"), item("option.skip_creative")]
            if estimate == "NEEDS_OWNER_YES"
            else [item("option.skip_creative")]
        )
    elif new and verdict == "ALLOW":
        ask = item("ask.approve_new_creative")
    refs = [entry["id"] for entry in cited]
    message = checked_message(
        set(pending["known"]),
        observed=[item("rotation.element_varied", {"element": rotation["elementVaried"]}, refs[:3])],
        unknown=unknown,
        ask=ask,
        next_step=item("rotation.approve_separately"),
        options=options,
        evidence_refs=refs,
    )
    limitations = ["executor_not_built", "counsel_not_reviewed"]
    status = "COMPLETE" if not withheld else "PARTIAL"
    return result_body(kind, status, with_counsel(proposals), limitations, message, withheld)


def _content(
    new: Mapping[str, Any],
    pending: Mapping[str, Any],
    policy: Mapping[str, Any] | None,
    rule_set: str,
    picture: str,
    rendered: Mapping[str, Any] | None,
    model: Mapping[str, str],
) -> dict[str, Any]:
    data = rendered["data"] if rendered is not None and usable(rendered) else {}
    artifact = data.get("artifactId") if isinstance(data, Mapping) else None
    fields: dict[str, Any] = {}
    if isinstance(artifact, str) and _UUID.fullmatch(artifact):
        fields["artifactId"] = artifact
    return {
        "proposalKey": _key("creative", new["rung"], new["text"]),
        "kind": "CONTENT",
        "title": "New creative text",
        "body": new["text"],
        "payload": {
            "type": "CREATIVE_TEXT", "policyVerdictId": str((policy or {}).get("id", "policy")), "ruleSetVersion": rule_set,
            "ladderRung": new["rung"], "disclosure": "ai_label_required", "pictureState": picture,
            "evidence": pending["rotation"]["evidence"], "limitations": [wait_for("ads executor")], **fields, **dict(model),
        },
    }  # fmt: skip


def _start_rotation(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> dict[str, Any] | None:
    clean = _validate("PROPOSE_CREATIVE_ROTATION")(payload)
    requests, ids = _plan_rotation(clean, guarded(request))
    return {"state": {"op": "PROPOSE_CREATIVE_ROTATION", "payload": clean, "ids": ids}, "tool_requests": requests}


def _resume_rotation(state: dict[str, Any], by_id: dict[str, dict[str, Any]]) -> dict[str, Any]:
    payload, stage = state["payload"], state.get("stage", 1)
    if stage == 3:
        render = by_id.get(state["render"])
        return _finalize(payload, state["pending"], state["estimate"], state["policy"], render)
    if stage == 2:
        pending = state["pending"]
        estimate = credit_decision(by_id.get(state["ids"]["estimate"]))
        policy = by_id.get(state["ids"]["policy"])
        verdict, _ = policy_verdict(policy)
        args = render_args(pending["ladder"], pending["new"]["rung"])
        if estimate != "PROCEED" or verdict != "ALLOW" or args is None:
            return _finalize(payload, pending, estimate, policy, None)
        build = request_builder(3)
        asked = build("media.render", args, "media_image", "the next picture on the ladder", False, "r")
        return {
            "state": {**state, "stage": 3, "estimate": estimate, "policy": policy, "render": asked["id"]},
            "tool_requests": [asked],
        }
    results = {name: by_id[request_id] for name, request_id in state["ids"].items() if request_id in by_id}
    outcome = _assemble_rotation(payload, results)
    if PENDING not in outcome:
        return outcome
    pending = outcome[PENDING]
    if pending["new"] is None:
        return _finalize(payload, pending, "PROCEED", None, None)
    build = request_builder(2)
    new = pending["new"]
    sizing: dict[str, Any] = {"kind": "image", "count": 1, "rung": new["rung"]}
    brief = (pending["ladder"] or {}).get("briefArtifactId")
    if isinstance(brief, str) and _UUID.fullmatch(brief):
        sizing["briefArtifactId"] = brief
    sized = build("media.estimate", sizing, "none", "price the picture before it is asked for", False, "x")
    check = build(
        "policy.check",
        policy_args(payload["language"], payload["channel"], new["text"], "claims.domain,ai.label"),
        "none",
        "check the exact text before the owner sees it",
        False,
        "p",
    )
    return {
        "state": {"op": "PROPOSE_CREATIVE_ROTATION", "stage": 2, "payload": payload, "pending": pending,
                  "ids": {"estimate": sized["id"], "policy": check["id"]}},
        "tool_requests": [sized, check],
    }  # fmt: skip


def _direct_rotation(payload: dict[str, Any]) -> dict[str, Any]:
    clean = _validate("PROPOSE_CREATIVE_ROTATION")(payload)
    supplied = clean.get("toolResults", {})
    results = {name: value for name, value in supplied.items() if isinstance(value, dict)} if isinstance(supplied, dict) else {}
    outcome = _assemble_rotation(clean, results)
    if PENDING not in outcome:
        return outcome
    pending = outcome[PENDING]
    estimate = credit_decision(results.get("estimate")) if pending["new"] else "PROCEED"
    return _finalize(clean, pending, estimate, results.get("policy"), None)


# ------------------------------------------------------------------------------------------------ REVIEW_CREATIVE_RESULTS
def _plan_review(payload: dict[str, Any], request: Callable[..., dict[str, Any]]) -> Plan:
    requests = [
        ledger_request(request, SKILL_ID, True),
        context_request(request, ["facts", "goals", "connections"]),
        credit_request(request, "mid"),
        model_request(request, payload, "mid", "operation=REVIEW_CREATIVE_RESULTS"),
    ]
    return requests, tool_ids(requests)


def _assemble_review(payload: dict[str, Any], res: Results) -> dict[str, Any]:
    result = review_result(
        payload,
        res,
        skill_id=SKILL_ID,
        kind="CREATIVE_RESULTS_REVIEW",
        finding_type="CREATIVE_FINDING",
        known=fact_keys(res.get("context")),
        ask_key="creative_note",
        nei=list(STANDING_UNKNOWN),
    )
    return {**without_ask(result), "proposals": with_counsel(result["proposals"])}


_ASSESS, _ASSESS_STEPS = stepped(
    "ASSESS_CREATIVE_TEST_READINESS", _validate("ASSESS_CREATIVE_TEST_READINESS"), _plan_assess, _assemble_assess
)
_REVIEW, _REVIEW_STEPS = stepped("REVIEW_CREATIVE_RESULTS", _validate("REVIEW_CREATIVE_RESULTS"), _plan_review, _assemble_review)

OPERATIONS: dict[tuple[str, str], Callable[[dict[str, Any]], dict[str, Any]]] = {
    (SKILL_ID, "ASSESS_CREATIVE_TEST_READINESS"): _ASSESS,
    (SKILL_ID, "PROPOSE_CREATIVE_ROTATION"): _direct_rotation,
    (SKILL_ID, "REVIEW_CREATIVE_RESULTS"): _REVIEW,
}
STEPPED_OPERATIONS: dict[tuple[str, str], tuple[Callable[..., Any], Callable[..., Any]]] = {
    (SKILL_ID, "ASSESS_CREATIVE_TEST_READINESS"): _ASSESS_STEPS,
    (SKILL_ID, "PROPOSE_CREATIVE_ROTATION"): (_start_rotation, _resume_rotation),
    (SKILL_ID, "REVIEW_CREATIVE_RESULTS"): _REVIEW_STEPS,
}
PAYLOAD_TYPES: dict[tuple[str, str], dict[str, str]] = {
    (SKILL_ID, "ASSESS_CREATIVE_TEST_READINESS"): {"FINDING": "CREATIVE_FINDING"},
    (SKILL_ID, "PROPOSE_CREATIVE_ROTATION"): {
        "FINDING": "CREATIVE_ROTATION",
        "CONTENT": "CREATIVE_TEXT",
        "PREDICTION": "PREDICTION_RANGE",
    },
    (SKILL_ID, "REVIEW_CREATIVE_RESULTS"): {"FINDING": "CREATIVE_FINDING", "LESSON": "LEDGER_LESSON"},
}
