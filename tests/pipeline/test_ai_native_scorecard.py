"""T8-06 and T8-08: the declared-tool proxy is reproduced from the declarations and matches the baseline; the scorecard appends one line per month and says what it does not measure."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.4 and §7 T8-06, T8-08 (WC220-R037, R042)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import json
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import ai_native_coverage as coverage  # noqa: E402


@pytest.fixture(scope="module")
def declarations() -> list[dict[str, Any]]:
    return coverage.load_declarations()


@pytest.fixture(scope="module")
def baseline() -> dict[str, Any]:
    return coverage.load_baseline()


def declaration(skill: str, tools: list[str], operation: str = "OP") -> dict[str, Any]:
    return {"skillId": skill, "skillVersion": "1.0.0", "operation": operation, "tools": [{"tool": tool, "required": False} for tool in tools]}


FULL = ["observe.read", "llm.complete", "ledger.read", "policy.check"]


def test_proxy_baseline_reproduces_20_41_and_41_skills_from_the_declarations(declarations: list[dict[str, Any]]) -> None:
    measured = coverage.measure_proxy(declarations)
    assert measured["skills"] == 41 and measured["operations"] == 130
    assert measured["proxy"]["observe"] == {"tool": "observe.read", "skills": 20, "operations": 33}
    assert measured["proxy"]["infer"] == {"tool": "llm.complete", "skills": 41, "operations": 117}
    assert measured["proxy"]["improve"] == {"tool": "ledger.read", "skills": 41, "operations": 104}
    assert measured["floor"]["guard"] == {"tool": "policy.check", "skills": 36, "operations": 72}


def test_proxy_baseline_file_matches_the_declarations_and_is_not_exceeded_downwards(declarations: list[dict[str, Any]], baseline: dict[str, Any]) -> None:
    measured = coverage.measure_proxy(declarations)
    for name, entry in {**baseline["proxy"], **baseline["floor"]}.items():
        now = {**measured["proxy"], **measured["floor"]}[name]
        assert now["tool"] == entry["tool"]
        assert now["skills"] >= entry["skills"]
    assert baseline["measuredOn"] == "2026-12-17"
    assert baseline["notMeasured"] == ["explain", "simulate", "act"]
    assert coverage.below_baseline(measured, baseline) == []


def test_proxy_baseline_the_recorded_baseline_names_the_declarations_it_was_measured_from(declarations: list[dict[str, Any]], baseline: dict[str, Any]) -> None:
    assert baseline["source"] == "src/digital-marketing-agent/contracts/tool-declarations.v1.json"
    assert (ROOT / baseline["source"]).is_file()
    assert baseline["skills"] <= len({item["skillId"] for item in declarations})


def test_proxy_a_share_not_a_count_is_compared() -> None:
    base = coverage.measure_proxy([declaration("A", FULL), declaration("B", FULL)])
    grown = coverage.measure_proxy([declaration("A", FULL), declaration("B", FULL), declaration("C", ["llm.complete", "ledger.read"])])
    assert grown["proxy"]["observe"]["skills"] == base["proxy"]["observe"]["skills"]
    assert coverage.shares(grown)["observe"] == Fraction(2, 3)
    assert coverage.below_baseline(grown, base) == ["guard", "observe"]


def test_proxy_an_exemption_names_the_key_it_lets_through() -> None:
    base = coverage.measure_proxy([declaration("A", FULL)])
    lowered = coverage.measure_proxy([declaration("A", FULL), declaration("B", ["llm.complete", "ledger.read"])])
    assert coverage.below_baseline(lowered, base, frozenset({"observe", "guard"})) == []
    assert coverage.baseline_lowered(base, lowered) == []
    assert coverage.baseline_lowered(lowered, base) == ["guard", "observe"]


def test_proxy_a_skill_counts_once_however_many_operations_declare_the_tool() -> None:
    measured = coverage.measure_proxy([declaration("A", FULL, "ONE"), declaration("A", FULL, "TWO"), declaration("B", ["llm.complete"])])
    assert measured["skills"] == 2 and measured["operations"] == 3
    assert measured["proxy"]["observe"] == {"tool": "observe.read", "skills": 1, "operations": 2}


def test_scorecard_line_states_not_measured_for_explain_simulate_and_act(declarations: list[dict[str, Any]], baseline: dict[str, Any]) -> None:
    line = coverage.scorecard_line("2027-01", "2027-01-31", declarations, baseline)
    for name in ("explain", "simulate", "act"):
        assert line["tests"][name]["status"] == "NOT_MEASURED"
        assert line["tests"][name]["proxy"] is None and line["tests"][name]["until"]
    for name in ("observe", "infer", "improve"):
        assert line["tests"][name]["status"] == "MEASURED"
        assert line["tests"][name]["behaviour"]["status"] == "NO_REPLAY_EVIDENCE_YET"
    assert line["tests"]["observe"]["proxy"]["share"] == round(20 / 41, 4)
    assert "guard" in line["floor"] and "guard" not in line["tests"]
    assert line["note"] == coverage.PROXY_NOTE
    assert line["baseline"]["measuredOn"] == "2026-12-17"
    assert set(line["perSkill"]) == {item["skillId"] for item in declarations}


@pytest.mark.parametrize("month", ["2026-13", "26-12", "2026-1", "December", ""])
def test_scorecard_line_refuses_a_month_that_is_not_year_dash_month(declarations: list[dict[str, Any]], baseline: dict[str, Any], month: str) -> None:
    with pytest.raises(coverage.ScorecardError):
        coverage.scorecard_line(month, "2027-01-31", declarations, baseline)


def test_scorecard_line_fixture_one_line_is_appended_per_later_month(tmp_path: Path, declarations: list[dict[str, Any]], baseline: dict[str, Any]) -> None:
    path = tmp_path / "scorecard.v1.jsonl"
    coverage.append_scorecard(path, coverage.scorecard_line("2026-12", "2026-12-18", declarations, baseline))
    coverage.append_scorecard(path, coverage.scorecard_line("2027-01", "2027-01-31", declarations, baseline))
    lines = path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["month"] for line in lines] == ["2026-12", "2027-01"]
    assert len(coverage.read_scorecard(path)) == 2


@pytest.mark.parametrize("month", ["2026-12", "2026-11"])
def test_scorecard_line_fixture_a_month_is_never_rewritten_or_added_out_of_order(tmp_path: Path, declarations: list[dict[str, Any]], baseline: dict[str, Any], month: str) -> None:
    path = tmp_path / "scorecard.v1.jsonl"
    coverage.append_scorecard(path, coverage.scorecard_line("2026-12", "2026-12-18", declarations, baseline))
    before = path.read_text(encoding="utf-8")
    with pytest.raises(coverage.ScorecardError):
        coverage.append_scorecard(path, coverage.scorecard_line(month, "2027-01-31", declarations, baseline))
    assert path.read_text(encoding="utf-8") == before


def test_the_shipped_scorecard_has_one_valid_line_per_month_in_order() -> None:
    lines = coverage.read_scorecard()
    assert lines, "the scorecard carries the first month"
    months = [line["month"] for line in lines]
    assert months == sorted(set(months))
    for line in lines:
        assert line["schema"] == coverage.SCORECARD_SCHEMA
        assert {name: line["tests"][name]["status"] for name in ("explain", "simulate", "act")} == dict.fromkeys(("explain", "simulate", "act"), "NOT_MEASURED")
        assert line["tests"]["observe"]["proxy"]["tool"] == "observe.read"


def test_the_first_shipped_line_reproduces_the_baseline_proxy_counts(baseline: dict[str, Any]) -> None:
    first = coverage.read_scorecard()[0]
    for name in ("observe", "infer", "improve"):
        assert first["tests"][name]["proxy"]["skills"] >= baseline["proxy"][name]["skills"]
    assert first["baseline"]["proxy"] == {"observe": 20, "infer": 41, "improve": 41, "guard": 36}


def test_the_check_flag_exits_non_zero_only_below_the_baseline(tmp_path: Path, baseline: dict[str, Any]) -> None:
    good = tmp_path / "good.json"
    good.write_text(json.dumps({"declarations": [declaration("A", FULL)]}), encoding="utf-8")
    low = tmp_path / "low.json"
    low.write_text(json.dumps({"declarations": [declaration("A", FULL), declaration("B", ["llm.complete"])]}), encoding="utf-8")
    base = tmp_path / "base.json"
    base.write_text(json.dumps({**baseline, "skills": 1, "proxy": {name: {**entry, "skills": 1} for name, entry in baseline["proxy"].items()}, "floor": {"guard": {"tool": "policy.check", "skills": 1, "operations": 1}}}), encoding="utf-8")
    assert coverage.main(["--declarations", str(good), "--baseline", str(base), "--check"]) == 0
    assert coverage.main(["--declarations", str(low), "--baseline", str(base), "--check"]) == 1
    assert coverage.main(["--declarations", str(low), "--baseline", str(base)]) == 0
