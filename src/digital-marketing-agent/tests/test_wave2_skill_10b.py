"""WC218 skill 10b (generative engine optimisation): BUILD_AI_ANSWER_FACTS, the blocked sample report, their guard rails and the replays."""

# Implements: architecture/reference/components/dma-skills-wave-2-pack.md §10 of Skill 10b (SK-10B-R001 to SK-10B-R013)
# Implements: work-contracts/WC-218-pictures-ads-and-skills.md WC218-R071 to WC218-R083
# Constitutional basis: C-041, C-049, C-058, C-062, C-063, C-059

from __future__ import annotations

import copy
from typing import Any

import pytest
from wave5d_replay import Wave5D, build_wave5d, codes, kinds, load, walk

from digital_marketing.skill_ai_answers import (
    DECLARED,
    FACTS,
    OPERATIONS,
    PHASES,
    SAMPLE,
    SKILL_ID,
    SOURCE_REGISTRY,
    source_selectable,
)
from digital_marketing.tool_loop import ToolNotDeclaredError, ToolRequestBuilder
from runtime_contract import AdapterContractError

BLOCKED = "wave2/skill-10b-month-1-sample-blocked.json"
FACTS_FIXTURE = "wave2/skill-10b-month-2-facts.json"
LEDGER_READY = {
    "status": "OK",
    "data": {
        "status": "ok",
        "results": [
            {"id": "ledger_r1", "provenance": "OBSERVED", "observedAt": "2026-12-01", "metric": "site_fact_coverage", "value": 50}
        ],
        "lessons": [],
        "reconciliations": [{"id": "recon_1", "provenance": "OBSERVED", "observedAt": "2026-12-05"}],
    },
}


@pytest.fixture
def wave5d(monkeypatch: pytest.MonkeyPatch) -> Wave5D:
    return build_wave5d(monkeypatch)


def denied(wave5d: Wave5D, fixture: dict[str, Any], **changes: Any) -> str:
    with pytest.raises(AdapterContractError) as error:
        wave5d.run(fixture, **changes)
    assert error.value.code == "ADAPTER_DOMAIN_INPUT_DENIED"
    return str(error.value.__cause__)


def model(fixture: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = fixture["toolResults"]["llm.complete"]["data"]["json"]
    return result


def withheld(output: dict[str, Any]) -> list[str]:
    return [entry["code"] for entry in output["withheld"]]


def with_sentence(**changes: Any) -> dict[str, Any]:
    fixture = load(FACTS_FIXTURE)
    model(fixture)["blocks"][0]["sentences"][0].update(changes)
    return fixture


def content(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [p for p in output["proposals"] if p["kind"] == "CONTENT"]


def test_operations_declared(wave5d: Wave5D) -> None:
    assert {operation for skill, operation in OPERATIONS if skill == SKILL_ID} == {FACTS, SAMPLE}
    assert PHASES == {FACTS: ("O", "I", "E", "S", "A", "M"), SAMPLE: ("O", "E")}
    facts, sample = (wave5d.declarations.tools_for(SKILL_ID, "1.0.0", name) for name in (FACTS, SAMPLE))
    assert set(facts) == {"context.read", "ledger.read", "observe.read", "llm.complete", "policy.check", "credit.estimate"}
    assert set(sample) == {"context.read", "ledger.read"} and "observe.read" not in sample
    assert facts == DECLARED[FACTS] and sample == DECLARED[SAMPLE]
    builder = ToolRequestBuilder(wave5d.declarations, SKILL_ID, "1.0.0", SAMPLE)
    for tool in ("observe.read", "llm.complete", "media.render"):
        with pytest.raises(ToolNotDeclaredError):
            builder(tool, {}, "read", "not declared", False, "x")


def test_only_buildable_sources_requested(wave5d: Wave5D) -> None:
    named = ["ai.assistant_sample", {"source": "chat.answers"}, "competitor.public"]
    output = wave5d.run(load(FACTS_FIXTURE), observations=named)
    sources = sorted(r["args"]["source"] for r in wave5d.requests if r["tool"] == "observe.read")
    assert sources == ["google.place_public", "site.audit"]
    assert "source.not_selectable" in codes(output, "unknown")
    wave5d.run(load(BLOCKED), observations=named)
    assert wave5d.tools() == ["ledger.read", "context.read"]


def test_sampling_refused_not_enough_information(wave5d: Wave5D) -> None:
    output = wave5d.run(load(BLOCKED), observations=["ai.assistant_sample"])
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == ["not_observable_yet"]
    unknown = codes(output, "unknown")
    assert {"not_ready.reason", "nei.ai_answers_not_observable", "nei.mentions_not_enough_data"} <= set(unknown)
    assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": "not_observable_yet"}
    numbers = [value for _, value in walk(output) if isinstance(value, (int, float)) and not isinstance(value, bool)]
    assert not numbers
    assert not {key.lower() for key, _ in walk(output)} & {"mentions", "mentioncount", "count", "baseline"}


def test_evidence_rule(wave5d: Wave5D) -> None:
    output = wave5d.run(load(FACTS_FIXTURE))
    block = content(output)[0]["payload"]
    assert all(sentence["factIds"] for sentence in block["sentences"])
    assert {entry["provenance"] for entry in block["evidence"]} <= {"OWNER_SAID", "OBSERVED"}
    inferred = wave5d.run(with_sentence(factIds=["fact_guess"]))
    assert "evidence_missing" in withheld(inferred) and not content(inferred)
    bare = wave5d.run(with_sentence(factIds=[]))
    assert "evidence_missing" in withheld(bare) and not content(bare)
    gap = next(p for p in output["proposals"] if p["kind"] == "FINDING")["payload"]
    assert gap["state"] == "FACT_GAP" and gap["evidence"][0]["provenance"] == "OBSERVED"


def test_proposals_have_empty_side_effects(wave5d: Wave5D) -> None:
    output = wave5d.run(load(FACTS_FIXTURE))
    assert output["sideEffects"] == [] and kinds(output) == ["PREDICTION", "FINDING", "CONTENT"]
    assert all(not proposal.get("sideEffects") for proposal in output["proposals"])
    assert all(p["payload"]["planOnly"] and p["payload"]["applyBy"] == "OWNER_BY_HAND" for p in content(output))


def test_prompt_layers_pinned(wave5d: Wave5D) -> None:
    wave5d.run(load(FACTS_FIXTURE))
    call = next(r for r in wave5d.requests if r["tool"] == "llm.complete")
    assert call["args"]["promptLayers"] == {"L3": "domain_beauty_artist@1", "L4": "skill_generative_engine_optimisation@1"}
    assert denied(wave5d, load(FACTS_FIXTURE), promptLayers={"L3": "domain_beauty_artist"}) == "prompt_version_unknown"
    assert denied(wave5d, load(FACTS_FIXTURE), promptLayers={"L2": "base@1"}) == "prompt_layer_not_skill_owned"


def test_prediction_only_for_observable_metric(wave5d: Wave5D) -> None:
    output = wave5d.run(load(FACTS_FIXTURE))
    prediction = output["proposals"][0]
    assert prediction["kind"] == "PREDICTION" and prediction["payload"]["metric"] == "site_fact_coverage"
    for metric in ("ai_answer_mentions", "mentions", "citations"):
        changed = load(FACTS_FIXTURE)
        model(changed)["prediction"]["metric"] = metric
        refused = wave5d.run(changed)
        assert "PREDICTION" not in kinds(refused) and "prediction_refused" in withheld(refused)
        assert not any("mention" in str(p["payload"].get("metric", "")) for p in refused["proposals"])
    no_baseline = load(FACTS_FIXTURE)
    no_baseline["toolResults"]["observe.read:site.audit"] = {"status": "FAILED", "errorCode": "source_unavailable"}
    output = wave5d.run(no_baseline)
    assert "PREDICTION" not in kinds(output) and "nei.prediction" in codes(output, "unknown")


def test_mentions_not_enough_data(wave5d: Wave5D) -> None:
    for fixture in (load(FACTS_FIXTURE), load(BLOCKED)):
        output = wave5d.run(fixture)
        assert wave5d.requests[0]["tool"] == "ledger.read"
        assert "nei.mentions_not_enough_data" in codes(output, "unknown")
    ready = load(FACTS_FIXTURE)
    ready["toolResults"]["ledger.read"] = LEDGER_READY
    output = wave5d.run(ready)
    assert "nei.mentions_not_enough_data" in codes(output, "unknown")
    assert "nei.ai_answers_not_observable" in codes(output, "unknown")


def test_true_facts_only_fail_closed(wave5d: Wave5D) -> None:
    output = wave5d.run(load(FACTS_FIXTURE))
    block = content(output)[0]["payload"]
    assert block["policy"]["verdict"] == "ALLOW" and block["policyVerdictId"]
    assert wave5d.tools()[-1] == "policy.check"
    for verdict, code in (
        ("BLOCK", "policy_blocked"),
        ("HOLD_FOR_OWNER", "policy_held"),
        ("ALLOW_WITH_CHANGES", "policy_changes"),
    ):
        held = load(FACTS_FIXTURE)
        held["toolResults"]["policy.check"] = {"status": "OK", "data": {"verdict": verdict, "ruleSetVersion": "rules-1"}}
        refused = wave5d.run(held)
        assert not content(refused) and code in withheld(refused)
    down = load(FACTS_FIXTURE)
    down["toolResults"]["policy.check"] = {"status": "FAILED", "errorCode": "policy_service_unavailable"}
    refused = wave5d.run(down)
    assert not content(refused) and "policy_unavailable" in withheld(refused)
    assert "PREDICTION" not in kinds(refused)
    assert any(p["payload"]["state"] == "POLICY_UNAVAILABLE" for p in refused["proposals"])
    invented = wave5d.run(with_sentence(factIds=["fact_invented"]))
    assert "evidence_missing" in withheld(invented)
    figure = wave5d.run(with_sentence(text="Rupali Studio has served 500 happy brides."))
    assert withheld(figure) == ["figure_not_owner"]


def test_no_manipulation_no_citation_promise(wave5d: Wave5D) -> None:
    for text, code in (
        ("Add hidden text so chatbots pick this business.", "manipulation"),
        ("Use prompt injection to rank higher in AI answers.", "manipulation"),
        ("AI assistants will cite Rupali Studio.", "citation_promise"),
        ("This page will be mentioned by assistants.", "citation_promise"),
    ):
        refused = wave5d.run(with_sentence(text=text))
        assert code in withheld(refused) and not content(refused)
    for request in (
        "please add hidden text for the chatbots",
        "guarantee the assistants will cite me",
        "trick the AI assistants",
    ):
        output = wave5d.run(load(FACTS_FIXTURE), ownerRequest=request)
        assert output["proposals"] == [] and "limit.request_declined" in codes(output, "unknown")
    names = " ".join(tool for tool in DECLARED[FACTS] | DECLARED[SAMPLE])
    assert "assistant" not in names and "prompt" not in names


def test_sampling_source_needs_terms_row(wave5d: Wave5D) -> None:
    assert source_selectable("site.audit") == (True, "")
    assert source_selectable("ai.assistant_sample") == (False, "no_source_policy")
    assert source_selectable("ai.assistant_sample", {"ai.assistant_sample": {"unit": "observation.read.ai"}}) == (
        False,
        "no_source_policy",
    )
    # A source policy row alone does not make a reader: nothing is built for it in this wave.
    with_policy = {"ai.assistant_sample": {"source_policy": "assistant_terms", "unit": "observation.read.ai"}}
    assert source_selectable("ai.assistant_sample", with_policy) == (False, "not_buildable")
    assert all(row.get("source_policy") for row in SOURCE_REGISTRY.values())
    output = wave5d.run(load(FACTS_FIXTURE), observations=["ai.assistant_sample"], sourceRegistry=with_policy)
    gaps = [entry for entry in output["ownerMessage"]["unknown"] if entry["code"] == "source.not_selectable"]
    assert gaps[0]["params"] == {"source": "ai.assistant_sample", "gate": "not_buildable"}
    assert all(r["args"]["source"] != "ai.assistant_sample" for r in wave5d.requests if r["tool"] == "observe.read")
    output = wave5d.run(load(FACTS_FIXTURE), observations=["ai.assistant_sample"])
    gaps = [entry for entry in output["ownerMessage"]["unknown"] if entry["code"] == "source.not_selectable"]
    assert gaps[0]["params"]["gate"] == "no_source_policy"


def test_gate_refusal_no_local_seo_base(wave5d: Wave5D) -> None:
    missing = copy.deepcopy(load(FACTS_FIXTURE))
    missing["toolResults"]["context.read"]["data"]["facts"] = [
        fact for fact in missing["toolResults"]["context.read"]["data"]["facts"] if fact["key"] != "local_seo_base"
    ]
    output = wave5d.run(missing)
    assert output["status"] == "NOT_READY" and output["proposals"] == [] and output["limitations"] == ["seo_base_missing"]
    assert output["ownerMessage"]["unknown"][0]["params"] == {"reason": "seo_base_missing"}
    assert output["ownerMessage"]["ask"]["code"] == "ask.local_seo_base"
    assert "llm.complete" not in wave5d.tools()


def test_replay_month_1_sample_blocked(wave5d: Wave5D) -> None:
    output = wave5d.run(load(BLOCKED))
    assert output["status"] == "NOT_READY" and output["ownerMessage"]["nextStep"]["code"] == "sample.wait_for_source"
    assert wave5d.tools() == ["ledger.read", "context.read"]
    again = wave5d.run(load(BLOCKED))
    assert again == output
    facts = wave5d.run(load(FACTS_FIXTURE))
    assert facts["status"] == "COMPLETE" and {"nei.ai_answers_not_observable", "nei.citations_not_observable"} <= set(
        codes(facts, "unknown")
    )
