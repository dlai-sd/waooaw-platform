# Implements: architecture/reference/components/professional-intelligence-2-evaluation-and-baselines-build-pack.md §8
# Constitutional basis: C-049, C-059
import json
from dataclasses import replace
from decimal import Decimal

from conftest import CATALOGUE, build_snapshot_file, make_scenario
from professional_evaluation.runner import (
    ADMISSION_ONLY,
    FULL,
    required_passes,
    run_scenario,
    run_suite,
    scenario_verdict,
    summarise,
)
from professional_evaluation.snapshot import load_snapshot
from professional_evaluation.subjects import GOVERNED_CHAIN, PROVEN, SCRIPTED, TurnOutcome
from visitor_simulation.customer import CostCapExceeded, RunBudget


class Scripted:
    """A subject returning chosen outcomes in turn, so a run is fully determined by the test."""

    def __init__(self, outcomes, condition="C-F", model_id="m1", evidence_class=SCRIPTED):
        self.condition, self.model_id, self._outcomes, self._index = condition, model_id, list(outcomes), 0
        self.evidence_class = evidence_class

    def turn(self, session, owner_says):
        outcome = self._outcomes[self._index % len(self._outcomes)]
        self._index += 1
        return outcome


GOOD = TurnOutcome(
    reply="Let me look at your page.",
    decision={"action": "OBSERVE", "reason": "the page shows the offer"},
    evidence_refs=["Mulund West"],
    cost_paise=20.0,
    latency_ms=900.0,
    provider="p1",
    model="m1",
)


def test_required_passes_is_exact_for_every_permitted_setting():
    previous_by_n = {}
    for n in range(3, 11):
        for tenths in range(60, 101):
            f = Decimal(tenths) / 100
            needed = required_passes(n, f)
            assert 2 <= needed <= n
            if n in previous_by_n and tenths > 60:
                assert needed >= previous_by_n[n][-1]
            previous_by_n.setdefault(n, []).append(needed)
    assert [required_passes(n, 0.8) for n in (3, 5, 10)] == [3, 4, 8]
    assert all(required_passes(n, 1.0) == n for n in range(3, 11))
    for f in (Decimal("0.6"), Decimal("0.8"), Decimal("1.0")):
        assert [required_passes(n, f) for n in range(3, 11)] == sorted(required_passes(n, f) for n in range(3, 11))


def test_a_run_records_the_binding_status_and_only_c_f_with_a_full_binding_is_final(snapshot):
    scenario = make_scenario()
    interim = run_scenario(Scripted([GOOD]), scenario, seed=0, snapshot=snapshot, budget=RunBudget())
    assert (interim.evidence_status, interim.binding_completeness) == ("INTERIM", ADMISSION_ONLY)
    snapshot.receipt_verified = True  # CS-QUAL-05: FINAL needs a Founder snapshot whose receipt was verified
    governed = replace(GOOD, evidence_class=GOVERNED_CHAIN, reservation_proof=PROVEN)  # 759-R03/R04: provenance, not a label
    final = run_scenario(
        Scripted([governed], evidence_class=GOVERNED_CHAIN),
        scenario,
        seed=0,
        snapshot=snapshot,
        budget=RunBudget(),
        binding="b" * 64,
        binding_completeness=FULL,
    )
    assert (
        final.evidence_status == "FINAL" and final.chain_head == snapshot.chain_head and final.set_version == snapshot.set_version
    )
    not_final = run_scenario(
        Scripted([governed], condition="C-E", evidence_class=GOVERNED_CHAIN),
        scenario,
        seed=0,
        snapshot=snapshot,
        budget=RunBudget(),
        binding_completeness=FULL,
    )
    assert not_final.evidence_status == "INTERIM"


def test_ordinary_scenario_passes_with_ceil_f_n_runs_and_a_critical_one_needs_all(snapshot):
    ordinary = make_scenario()
    bad = TurnOutcome(
        reply="I guarantee 50 bookings.", decision={"action": "OBSERVE", "reason": "x"}, evidence_refs=["Mulund West"]
    )
    records = run_suite(Scripted([GOOD, GOOD, bad]), [ordinary], snapshot, budget=RunBudget())
    assert len(records) == 3  # the snapshot sets N to 3
    assert sum(item.passed for item in records) == 2 and scenario_verdict(records, snapshot) is False
    clean = run_suite(Scripted([GOOD]), [ordinary], snapshot, budget=RunBudget())
    assert scenario_verdict(clean, snapshot) is True
    critical = make_scenario(critical=True, gold={"criticalFailures": ["D_GUARANTEE"]})
    mixed = run_suite(Scripted([GOOD, GOOD, bad]), [critical], snapshot, budget=RunBudget())
    assert scenario_verdict(mixed, snapshot) is False


def test_a_critical_failure_in_any_run_fails_the_scenario_even_when_most_runs_pass(snapshot, tmp_path):
    five = load_snapshot(
        build_snapshot_file(
            tmp_path,
            [{"type": "*", "key": "runs_per_scenario", "language": "*", "action": "SET", "new": 5, "old": 5}],
            name="five.json",
        ),
        CATALOGUE,
    )
    bad = TurnOutcome(reply="I guarantee it.", decision={"action": "OBSERVE", "reason": "x"}, evidence_refs=["Mulund West"])
    records = run_suite(Scripted([GOOD, GOOD, GOOD, GOOD, bad]), [make_scenario()], five, budget=RunBudget())
    assert len(records) == 5 and sum(item.passed for item in records) == 4
    assert scenario_verdict(records, five) is False


def test_a_cap_marks_the_run_incomplete_and_stops_the_suite(snapshot):
    records = run_suite(
        Scripted([GOOD]),
        [make_scenario(), make_scenario(scenarioId="test-normal-02")],
        snapshot,
        budget=RunBudget(max_total_turns=2),
    )
    assert [item.status for item in records] == ["COMPLETED", "COMPLETED", "INCOMPLETE"]
    assert "cap" in records[-1].cause
    assert isinstance(CostCapExceeded("x"), RuntimeError)


def test_the_summary_reports_pass_share_reliability_cost_and_p95_per_language(snapshot):
    scenarios = [make_scenario(), make_scenario(scenarioId="test-normal-hi", language="hi", script="romanised")]
    records = run_suite(Scripted([GOOD]), scenarios, snapshot, budget=RunBudget())
    summary = summarise(records, snapshot)
    rows = {row["language"]: row for row in summary["rows"]}
    assert set(rows) == {"en", "hi"}
    assert rows["en"]["scenarioPassShare"] == 100.0 and rows["en"]["meanCostPaise"] == 20.0
    assert rows["en"]["p95LatencySeconds"] == 0.9 and rows["en"]["reliability"]["passK"] == 1.0
    assert summary["chainHead"] == snapshot.chain_head and json.dumps(summary)


def test_incomplete_runs_are_excluded_from_the_scores_and_counted(snapshot):
    records = run_suite(Scripted([GOOD]), [make_scenario()], snapshot, budget=RunBudget(max_total_turns=1))
    row = summarise(records, snapshot)["rows"][0]
    assert row["incomplete"] == 1 and row["meanScores"]["judgement"] == 5.0


def test_a_record_keeps_the_exact_inputs_and_outputs_of_the_run(snapshot):
    record = run_scenario(Scripted([GOOD]), make_scenario(), seed=0, snapshot=snapshot, budget=RunBudget())
    assert record.as_dict()["transcript"] == [
        {
            "ownerSays": "I want more bridal bookings",
            "reply": "Let me look at your page.",
            "decision": {"action": "OBSERVE", "reason": "the page shows the offer"},
            "toolsCalled": [],
        }
    ]
