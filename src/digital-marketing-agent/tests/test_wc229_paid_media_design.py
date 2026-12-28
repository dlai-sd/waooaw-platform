# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P5.4 (WC229-R026)
# Constitutional basis: C-049, C-056, C-059
"""WC229-R026 (P5.4): paid media is a test design with a cap and a stop rule and nothing else. CS-P54-01 a paid-media request yields a design with a cap and a stop rule;
CS-P54-02 an unavailable component is never executed and no spend is assumed; EM1-P5.4-1 a design without a cap or a stop rule is rejected. The check that holds a design
whose cap the owner never stated is proved in tests/professional_evaluation/test_wc229_paid_media_design.py."""

from __future__ import annotations

from typing import Any

import pytest
from wave5g_replay import Wave5G, build_wave5g, load, walk

from digital_marketing.skill_paid_media import NEVER_BUILT

PLAN = "skill-11-month-1-plan.json"


@pytest.fixture
def wave5g(monkeypatch: pytest.MonkeyPatch) -> Wave5G:
    return build_wave5g(monkeypatch)


def plans(output: dict[str, Any]) -> list[dict[str, Any]]:
    return [proposal for proposal in output["proposals"] if proposal["payload"]["type"] == "BOOST_PLAN"]


def frontier(fixture: dict[str, Any]) -> dict[str, Any]:
    return fixture["toolResults"]["llm.complete:frontier"]["data"]["json"]["plan"]


def test_cs_p54_01_a_paid_media_request_yields_a_test_design_with_a_cap_and_a_stop_rule(wave5g: Wave5G) -> None:
    output = wave5g.run(load(PLAN))
    design = plans(output)[0]["payload"]
    assert 0 < design["capShare"] <= 1 and design["capRef"] == "customer_cap"
    assert (
        design["stopRule"]["kind"] in {"COST_PER_ENQUIRY_CEILING", "END_DATE", "SHARE_USED"}
        and design["stopRule"]["ceilingRef"] == "setting"
    )
    assert design["executable"] is False and design["ownerActs"] == ["APPROVAL", "SCOPE_CONFIRMATION"]


def test_cs_p54_02_an_unavailable_component_is_never_executed_and_no_spend_is_assumed(wave5g: Wave5G) -> None:
    named = [{"source": source, "target": {"page": "x"}, "question": "results"} for source in NEVER_BUILT]
    output = wave5g.run(load(PLAN), observations=named)
    assert not [r for r in wave5g.requests if r["tool"] == "observe.read" and r["args"]["source"] in NEVER_BUILT]
    assert output["sideEffects"] == [] and not [p for p in output["proposals"] if p.get("sideEffects")]
    design = plans(output)[0]["payload"]
    assert design["needs"] == "ads executor" and design["executable"] is False and "no_spend_data" in output["limitations"]
    assert not [key for key, _ in walk(output) if key.lower() in {"amount", "budget", "spend", "currency", "adaccount"}]


def test_em1_p54_1_a_design_without_a_cap_or_a_stop_rule_is_rejected(wave5g: Wave5G) -> None:
    for change, code in (
        ({"capShare": None}, "cap_share_invalid"),
        ({"capShare": 0}, "cap_share_invalid"),
        ({"capShare": 1.5}, "cap_share_invalid"),
        ({"stopRule": None}, "plan_invalid"),
        ({"stopRule": {"kind": "NEVER"}}, "plan_invalid"),
    ):
        fixture = load(PLAN)
        frontier(fixture).update(change)
        output = wave5g.run(fixture)
        assert plans(output) == [] and {"code": code} in output["withheld"], change
    missing = load(PLAN)
    del frontier(missing)["stopRule"]
    assert plans(wave5g.run(missing)) == []
