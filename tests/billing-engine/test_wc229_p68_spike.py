# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R050 (P6.8 feasibility spike CT-C01 to CT-C09)
# Constitutional basis: C-059, C-089
"""P6.8 synthetic spike cases on the throwaway pool model. Feasibility only: see wc229_pool_spike for what this does and does not show."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))

from wc229_pool_spike import Pool, RefusedError


def test_ct_c01_weighted_reserve_and_settle_consume_exactly_the_weight_and_the_pool_never_goes_negative() -> None:
    pool = Pool(units=12, cost_cap_paise=100_000)
    for step, weight in (("a", 3), ("b", 4), ("c", 5)):
        pool.reserve(step, weight)
        pool.settle(step, weight)
    assert pool.used_units() == 12
    with pytest.raises(RefusedError) as refused:
        pool.reserve("d", 1)
    assert refused.value.reason == "COMPONENT_EXHAUSTED" and pool.used_units() == 12


def test_ct_c02_concurrent_reserves_succeed_exactly_for_the_fitting_number_and_replay_changes_nothing() -> None:
    pool = Pool(units=20, cost_cap_paise=10_000_000)
    outcomes: list[str] = []

    def attempt(n: int) -> None:
        try:
            pool.reserve(f"s{n}", 1)
            outcomes.append("ok")
        except RefusedError:
            outcomes.append("refused")

    threads = [threading.Thread(target=attempt, args=(n,)) for n in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert outcomes.count("ok") == 20 and outcomes.count("refused") == 30 and pool.used_units() == 20
    before = pool.used_units()
    for n in range(50):
        if f"s{n}" in pool.reserved:
            pool.reserve(f"s{n}", 1)
    assert pool.used_units() == before


def test_ct_c03_partial_completion_frees_the_remainder_and_records_the_work_state_and_cost_events() -> None:
    pool = Pool(units=10, cost_cap_paise=100_000)
    pool.reserve("a", 5)
    receipt = pool.settle("a", 3)
    assert (receipt.work_state, receipt.units, receipt.cost_events) == ("PARTIAL", 3, [("SETTLED", 1500)])
    assert pool.used_units() == 3
    assert pool.settle("a", 3).cost_events == [("SETTLED", 1500)]


def test_ct_c04_an_unknown_outcome_keeps_units_and_exposure_committed_and_nothing_is_retried_blindly() -> None:
    pool = Pool(units=5, cost_cap_paise=100_000)
    pool.reserve("a", 5)
    pool.unknown_outcome("a")
    assert pool.reserved["a"].work_state == "UNCERTAIN"
    assert pool.period_exposure_paise() == 2500
    with pytest.raises(RefusedError):
        pool.reserve("b", 1)


def test_ct_c05_a_late_success_is_one_late_settlement_absorbed_by_the_platform_and_not_charged_to_the_allocation() -> None:
    pool = Pool(units=5, cost_cap_paise=100_000)
    pool.reserve("a", 5)
    pool.unknown_outcome("a")
    pool.late_success("a", 1800)
    pool.late_success("a", 1800)
    assert pool.late_settlements == [("a", 1800)]
    assert pool.reserved["a"].work_state == "LATE_SETTLED"
    assert pool.period_exposure_paise() == 1800
    assert pool.used_units() == 0  # WD-52: the held units came back once, and the second late success restored nothing more


def test_ct_c06_a_defect_rejection_restores_units_once_and_leaves_the_settlement_unchanged() -> None:
    pool = Pool(units=5, cost_cap_paise=100_000)
    pool.reserve("a", 4)
    pool.settle("a", 4)
    events = list(pool.reserved["a"].cost_events)
    pool.restore("a", "REJECTED_DEFECT")
    pool.restore("a", "REJECTED_DEFECT")
    assert pool.restores == {"a": 4} and pool.used_units() == 0
    assert pool.reserved["a"].cost_events == events and pool.reserved["a"].restored_for == "REJECTED_DEFECT"


def test_ct_c07_a_reserve_that_would_breach_the_period_cost_cap_is_refused_before_any_provider_call() -> None:
    pool = Pool(units=100, cost_cap_paise=3000)
    pool.reserve("a", 5)  # ceiling 2500
    with pytest.raises(RefusedError) as refused:
        pool.reserve("b", 2)  # would make 3500
    assert refused.value.reason == "PERIOD_COST_CAP" and pool.used_units() == 5


def test_ct_c08_two_activities_of_one_component_reserve_under_distinct_step_identities_with_idempotent_replay() -> None:
    pool = Pool(units=10, cost_cap_paise=100_000)
    first = pool.reserve("inv1:post", 3)
    second = pool.reserve("inv1:image", 4)
    assert first is not second and pool.used_units() == 7
    assert pool.reserve("inv1:post", 3) is first and pool.reserve("inv1:image", 4) is second and pool.used_units() == 7


def test_ct_c09_production_cannot_draw_on_the_funded_continuity_component() -> None:
    production = Pool(units=2, cost_cap_paise=100_000)
    continuity = Pool(units=3, cost_cap_paise=100_000)
    production.reserve("p1", 2)
    with pytest.raises(RefusedError):
        production.reserve("p2", 1)
    assert continuity.reserve("c1", 1).units == 1 and continuity.used_units() == 1 and production.used_units() == 2
