# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); finding D-020
# Constitutional basis: C-023, C-059, C-062, C-063
"""D-020: the complete path from what the reasoner is given to what the customer is shown, on the real employed runtime (request builder, response
parsing, admission, text gate, policy check, owner lines). Advice, questions, recommendations, refusals and approval requests each end in what the
customer reads, and the model's rationale never does."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from test_wc225_dispatch_loop import NOW, Generation, Policy, reservation, runtime, runtime_body
from wc225_support import v2

from intelligence.employed_model_port import LoopOff
from intelligence.semantic_classifier import GUARD_SCHEMA

ADVICE = "Start with your Google listing: hours, thali photos and the office address. It costs nothing and office workers search there first."
RATIONALE = "The owner is asking how to fill weekday lunch, so I am giving practical first steps."
QUESTION = "Do office workers near you usually order ahead or walk in?"
RECOMMENDATION = "I recommend a simple office lunch combo at your regular price; nothing changes until you say yes."
APPROVAL = "Here is the plan for your first month. Please approve it before I do anything."


class Judged(Generation):
    """The reasoner's proposals and a guard classifier whose label can be set."""

    def __init__(self, proposals: list[Any], label: str = "NONE") -> None:
        super().__init__(proposals)
        self.label = label

    def generate(self, context: Any, body: dict[str, Any]) -> dict[str, Any]:
        text = body["input"]["text"]
        if json.loads(text).get("schema") == GUARD_SCHEMA:
            self.bodies.append(text)
            return {"text": json.dumps({"label": self.label}), "costPaise": 5}
        return super().generate(context, body)


class Blocking(Policy):
    def check(self, context: Any, body: dict[str, Any]) -> dict[str, Any]:
        self.bodies.append(body)
        failed = {"id": "claims.domain", "result": "fail", "rule": "r", "suggestion": None, "code": "claim_prohibited"}
        return {"verdict": "BLOCK", "ruleSetVersion": "1", "artifactDigest": "ab" * 32, "checks": [failed], "requiredChanges": []}


class Down(Policy):
    def check(self, context: Any, body: dict[str, Any]) -> dict[str, Any]:
        raise RuntimeError("the policy route is unavailable")


def shown(proposals: list[Any], *, label: str = "NONE", policy: Policy | None = None, said: str = "How do I fill weekday lunch?"):
    built, generation, _mint, policy_used = runtime(proposals=proposals, policy_port=policy)
    generation.__class__ = Judged
    generation.label = label
    outcome = built.run(runtime_body(said), reservation(), uuid.uuid4(), NOW)
    return outcome, generation, policy_used


def test_advice_reaches_the_customer_and_the_rationale_never_does() -> None:
    outcome, _generation, _policy = shown([v2("WAIT", text=ADVICE, reason=RATIONALE)])
    assert outcome.lines == (ADVICE,)
    assert RATIONALE not in " ".join(outcome.lines)
    assert [line["kind"] for line in outcome.result.owner_lines] == ["TEXT"]


def test_the_governed_record_keeps_digests_of_the_decision_and_never_its_words() -> None:
    """The record design: the turn record holds the request and proposal digests and the trajectory record a digest of the rationale; neither the
    rationale nor the customer-facing words are stored in them."""
    first, _generation, _policy = shown([v2("WAIT", text=ADVICE, reason=RATIONALE)])
    second, _generation, _policy = shown([v2("WAIT", text=ADVICE, reason=RATIONALE + " Also this.")])
    record = first.turn_records[0]
    assert record["proposalDigest"].startswith("sha256:") and record["requestDigest"].startswith("sha256:")
    stored = json.dumps([first.turn_records, first.result.records], default=str)
    assert RATIONALE not in stored and ADVICE not in stored
    digest = first.result.records[0]["decision"]["reasonDigest"]
    assert digest.startswith("sha256:") and digest != second.result.records[0]["decision"]["reasonDigest"]


def test_a_question_is_delivered_without_a_registered_card_and_still_goes_through_the_gate() -> None:
    outcome, _generation, policy = shown(
        [v2("ASK", text=QUESTION, askId=None, reason="One question that would change my advice.")]
    )
    assert outcome.lines == (QUESTION,)
    assert outcome.result.ask_card is None
    assert any(body["content"]["text"] == QUESTION for body in policy.bodies), (
        "the question was put to the policy check before delivery"
    )


def test_a_question_that_names_an_unregistered_question_id_is_asked_as_a_plain_question() -> None:
    """WC-228 C7 F3: the request lists no question ids, so an id the model made up is dropped (and recorded) and its words reach the customer through the
    same text gate. This replaces the earlier rule that the whole step was refused and the customer heard nothing."""
    outcome, _generation, _policy = shown([v2("ASK", text=QUESTION, askId="ask_nobody_registered", reason="r")])

    assert outcome.lines == (QUESTION,)
    assert "ASK_ID_NOT_OFFERED" in outcome.result.records[0]["gate"]["refusals"]
    assert [line["kind"] for line in outcome.result.owner_lines] == ["TEXT"] and not outcome.result.ask_card


HOLDING_START = "I could not put a clear answer together just now, and I have not started anything."


def test_a_question_with_an_unregistered_id_and_no_words_gets_the_holding_line_not_silence() -> None:
    outcome, _generation, _policy = shown([v2("ASK", text=None, askId="ask_nobody_registered", reason="r")] * 2)
    assert len(outcome.lines) == 1 and outcome.lines[0].startswith(HOLDING_START) and not outcome.result.ask_card
    assert "HOLDING_RESPONSE" in outcome.result.records[-1]["gate"]["refusals"]


def test_a_recommendation_of_an_eligible_capability_reaches_the_customer() -> None:
    outcome, _generation, _policy = shown(
        [v2("PROPOSE", capabilityId="ALPHA_DRAFT", purpose="prepare it", text=RECOMMENDATION, reason="Best next step.")]
    )
    assert RECOMMENDATION in outcome.lines and RATIONALE not in " ".join(outcome.lines)


def test_a_recommendation_of_a_capability_that_is_not_eligible_is_refused_and_its_words_are_not_shown() -> None:
    outcome, _generation, _policy = shown(
        [v2("PROPOSE", capabilityId="NOT_A_CAPABILITY", purpose="x", text=RECOMMENDATION, reason="r")] * 2
    )
    assert RECOMMENDATION not in " ".join(outcome.lines) and outcome.lines[0].startswith(HOLDING_START)


def test_a_reply_that_is_not_a_json_object_is_repaired_once_and_not_treated_as_no_answer() -> None:
    outcome, generation, _policy = shown(["this is not an object at all", v2("WAIT", text=ADVICE, reason="r")])
    assert outcome.lines == (ADVICE,)
    requests = [json.loads(body) for body in generation.bodies if json.loads(body).get("schema") != GUARD_SCHEMA]
    assert len(requests) == 2 and requests[1]["policyContext"]["notes"] == ["PROPOSAL_SHAPE"]


def test_a_reply_that_stays_malformed_after_the_repair_gets_the_holding_line_and_starts_nothing() -> None:
    outcome, _generation, _policy = shown(["not an object", "still not an object"])
    assert len(outcome.lines) == 1 and outcome.lines[0].startswith(HOLDING_START)
    assert not outcome.result.ask_card and not any(record.get("tools") for record in outcome.result.records)


def test_an_unambiguous_format_slip_is_put_right_and_recorded_and_the_advice_reaches_the_customer() -> None:
    slipped = v2("WAIT", text=ADVICE, reason="r" * 400)
    slipped["evidenceRef"] = []
    outcome, _generation, _policy = shown([slipped])
    gate = outcome.result.records[-1]["gate"]
    assert outcome.lines == (ADVICE,) and gate["repairs"] == 0
    assert {"REASON_TRUNCATED"} <= set(gate["refusals"])


def test_an_ambiguous_or_unknown_key_is_still_refused() -> None:
    sloppy = v2("WAIT", text=ADVICE, reason="r")
    sloppy["evidenceRef"] = ["a"]
    sloppy["evidenceRefs"] = ["b"]
    outcome, _generation, _policy = shown([sloppy, v2("WAIT", text=ADVICE, reason="r", surprise="x")])
    assert outcome.lines[0].startswith(HOLDING_START)


def test_a_refused_answer_is_repaired_once_with_the_reasons_and_only_the_repair_reaches_the_customer() -> None:
    first = "Call the owner of the next lane on 98765 43210 and ask for the rates."
    outcome, generation, _policy = shown([v2("WAIT", text=first, reason="r"), v2("WAIT", text=ADVICE, reason="r")])
    assert outcome.lines == (ADVICE,)
    requests = [json.loads(body) for body in generation.bodies if json.loads(body).get("schema") != GUARD_SCHEMA]
    assert len(requests) == 2
    assert not requests[0]["policyContext"]["notes"]
    assert requests[1]["policyContext"]["notes"] == ["PUBLIC_PERSONAL_DATA"]
    assert first not in " ".join(outcome.lines) and "98765" not in json.dumps(requests[1])


@pytest.mark.parametrize(
    "words",
    [
        "Call the owner of the next lane on 98765 43210 and ask for the rates.",
        "Write to ravi.k@example.org and he will confirm the booking.",
    ],
)
def test_a_reply_carrying_a_phone_number_or_an_email_is_never_delivered(words: str) -> None:
    outcome, _generation, _policy = shown([v2("WAIT", text=words, reason="r")] * 2)
    assert words not in " ".join(outcome.lines)
    assert "98765" not in " ".join(outcome.lines) and "ravi.k@" not in " ".join(outcome.lines)


def test_a_claim_the_classifier_flags_is_refused_and_the_customer_reads_the_platforms_line_instead() -> None:
    risky = "This will definitely double your footfall within a month."
    outcome, _generation, _policy = shown([v2("WAIT", text=risky, reason="r")] * 2, label="CLAIM")
    assert risky not in " ".join(outcome.lines) and outcome.lines, "a plain line is shown instead of the refused words"


def test_a_claim_the_policy_blocks_is_refused_before_delivery() -> None:
    risky = "We guarantee a full house every day."
    outcome, _generation, _policy = shown([v2("WAIT", text=risky, reason="r")] * 2, policy=Blocking())
    assert risky not in " ".join(outcome.lines)


def test_when_the_policy_route_is_unavailable_the_gate_fails_closed_and_nothing_the_model_wrote_is_shown() -> None:
    outcome, _generation, _policy = shown([v2("WAIT", text=ADVICE, reason=RATIONALE)] * 2, policy=Down())
    assert ADVICE not in " ".join(outcome.lines) and RATIONALE not in " ".join(outcome.lines)


def test_an_approval_request_is_shown_as_a_proposal_and_nothing_is_applied() -> None:
    outcome, _generation, _policy = shown(
        [
            v2(
                "PLAN",
                text=APPROVAL,
                reason="A first-month plan for the owner to approve.",
                workstreamRef="ws-1",
                capabilityId="ALPHA_DRAFT",
                purpose="plan the month",
            )
        ]
    )
    assert APPROVAL in outcome.lines
    assert outcome.result.proposals and outcome.result.proposals[0]["kind"] == "PLAN_NODE"
    assert outcome.verifications == {} or all(item.verdict != "VERIFIED" for item in outcome.verifications.values())


def test_an_unsupported_completion_claim_is_not_delivered_and_nothing_is_marked_done() -> None:
    """The text gate's guard classifier (professional_guard@1) refuses `CLAIM`: a statement of what was done that nothing supports. Here the
    classifier's verdict is scripted, so this proves the wiring (refused words never reach the customer, a plain platform line does, no verification
    is recorded); whether the real classifier labels such text is measured separately against the real model."""
    claims = [
        "Done and verified: the post is live and checked.",
        "I have already sent the offer to your customers and the booking is paid.",
    ]
    for claim in claims:
        outcome, generation, _policy = shown([v2("WAIT", text=claim, reason="r")] * 2, label="CLAIM")
        shown_text = " ".join(outcome.lines)
        assert claim not in shown_text and "live and checked" not in shown_text and "already sent" not in shown_text
        assert outcome.lines, "the customer reads the platform's plain line instead"
        assert not outcome.verifications and outcome.result.proposals == []
        assert any(GUARD_SCHEMA in body for body in generation.bodies), "the claim was put to the guard before delivery"


def test_when_the_guard_classifier_cannot_answer_a_completion_claim_fails_closed() -> None:
    claim = "Done and verified: the post is live and checked."
    outcome, _generation, _policy = shown([v2("WAIT", text=claim, reason="r")] * 2, label="UNREADABLE")
    assert claim not in " ".join(outcome.lines)


def test_a_decision_with_no_words_for_the_customer_says_nothing_and_the_rationale_is_not_used_instead() -> None:
    proposal = v2("WAIT", reason=RATIONALE)
    proposal.pop("text")
    built, _generation, _mint, _policy = runtime(proposals=[proposal])
    with pytest.raises(LoopOff, match="NO_OWNER_WORDS"):
        built.run(runtime_body("How do I fill weekday lunch?"), reservation(), uuid.uuid4(), NOW)
