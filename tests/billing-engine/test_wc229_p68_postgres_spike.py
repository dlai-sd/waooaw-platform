# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R050 (P6.8 feasibility spike CT-C01 to CT-C09 against real PostgreSQL)
# Constitutional basis: C-059, C-089
"""P6.8 against a throwaway PostgreSQL: concurrent reservations, atomic capacity and cost-cap enforcement, settlement, retries and uncertain exposure.
Synthetic schema `wc229_spike` is created and dropped here; no live data, no paid call. Set WC229_SPIKE_POSTGRES_URL to a throwaway database."""

from __future__ import annotations

import os
import threading
from collections import Counter
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration
SCHEMA_SQL = Path(__file__).with_name("wc229_p68_spike.sql")


def _url() -> str:
    url = os.getenv("WC229_SPIKE_POSTGRES_URL")
    if not url:
        pytest.skip("WC229_SPIKE_POSTGRES_URL is required (throwaway PostgreSQL)")
    return url


@pytest.fixture
def db():
    import psycopg2

    admin = psycopg2.connect(_url())
    admin.autocommit = True
    with admin.cursor() as cur:
        cur.execute(SCHEMA_SQL.read_text(encoding="utf-8"))
    yield admin
    with admin.cursor() as cur:
        cur.execute("DROP SCHEMA IF EXISTS wc229_spike CASCADE")
    admin.close()


def _pool(db, units: int, cap: int, per_unit: int = 500) -> None:
    with db.cursor() as cur:
        cur.execute("INSERT INTO wc229_spike.pool VALUES ('p', %s, 0, %s, %s)", (units, cap, per_unit))


def _call(sql: str, *args) -> str:
    import psycopg2

    connection = psycopg2.connect(_url())
    connection.autocommit = True
    try:
        with connection.cursor() as cur:
            cur.execute(sql, args)
            return cur.fetchone()[0]
    finally:
        connection.close()


def _parallel(sql: str, argsets: list[tuple]) -> list[str]:
    results: list[str] = []
    barrier = threading.Barrier(len(argsets))

    def run(args: tuple) -> None:
        barrier.wait()
        results.append(_call(sql, *args))

    threads = [threading.Thread(target=run, args=(a,)) for a in argsets]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def _one(db, sql: str, *args):
    with db.cursor() as cur:
        cur.execute(sql, args)
        return cur.fetchone()[0]


def test_ct_c01_weighted_reserve_and_settle_consume_exactly_the_weight_and_the_pool_never_goes_negative(db) -> None:
    _pool(db, 12, 10_000_000)
    for step, weight in (("a", 3), ("b", 4), ("c", 5)):
        assert _call("SELECT wc229_spike.reserve('p', %s, %s)", step, weight) == "RESERVED"
        assert _call("SELECT wc229_spike.settle(%s, %s)", step, weight) == "SETTLED"
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 12
    assert _call("SELECT wc229_spike.reserve('p', 'd', 1)") == "COMPONENT_EXHAUSTED"
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 12


def test_ct_c02_fifty_concurrent_reserves_succeed_exactly_for_the_fitting_number(db) -> None:
    _pool(db, 20, 10_000_000)
    outcomes = Counter(_parallel("SELECT wc229_spike.reserve('p', %s, 1)", [(f"s{n}",) for n in range(50)]))
    assert outcomes == {"RESERVED": 20, "COMPONENT_EXHAUSTED": 30}
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 20
    assert _one(db, "SELECT count(*) FROM wc229_spike.reservation") == 20


def test_ct_c03_concurrent_replay_of_one_step_reserves_once(db) -> None:
    _pool(db, 20, 10_000_000)
    outcomes = Counter(_parallel("SELECT wc229_spike.reserve('p', 'same', 3)", [()] * 12))
    assert outcomes == {"RESERVED": 1, "REPLAY": 11}
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 3


def test_ct_c04_the_period_cost_cap_is_enforced_atomically_under_concurrency(db) -> None:
    # Each unit has a 500 paise ceiling, so a cap of 7,000 paise admits exactly 14 one-unit reservations although 100 units remain.
    _pool(db, 100, 7_000)
    outcomes = Counter(_parallel("SELECT wc229_spike.reserve('p', %s, 1)", [(f"s{n}",) for n in range(40)]))
    assert outcomes == {"RESERVED": 14, "PERIOD_COST_CAP": 26}
    assert _one(db, "SELECT wc229_spike.pool_exposure('p')") == 7_000


def test_ct_c05_partial_settlement_frees_the_remainder_and_replay_adds_nothing(db) -> None:
    _pool(db, 10, 10_000_000)
    _call("SELECT wc229_spike.reserve('p', 'a', 6)")
    assert Counter(_parallel("SELECT wc229_spike.settle('a', 2)", [()] * 8)) == {"SETTLED": 1, "REPLAY": 7}
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 2
    assert _one(db, "SELECT count(*) FROM wc229_spike.cost_event") == 1
    assert _one(db, "SELECT wc229_spike.pool_exposure('p')") == 1_000  # actual incurred only; the unresolved maximum is replaced
    assert _one(db, "SELECT state FROM wc229_spike.reservation WHERE step_id = 'a'") == "partial"


def test_ct_c06_uncertain_exposure_stays_inside_the_cap_and_blocks_further_reserves_until_resolved(db) -> None:
    _pool(db, 100, 2_000)
    assert _call("SELECT wc229_spike.reserve('p', 'u', 4)") == "RESERVED"  # 2,000 paise: the whole cap
    _call("SELECT wc229_spike.unknown_outcome('u')")
    assert _call("SELECT wc229_spike.reserve('p', 'x', 1)") == "PERIOD_COST_CAP"
    assert _one(db, "SELECT wc229_spike.pool_exposure('p')") == 2_000
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 4  # nothing is released while the outcome is unknown


def test_ct_c07_late_success_restores_held_units_once_records_the_actual_cost_once_and_keeps_exposure_under_concurrency(
    db,
) -> None:
    _pool(db, 100, 2_000)
    _call("SELECT wc229_spike.reserve('p', 'u', 4)")
    _call("SELECT wc229_spike.unknown_outcome('u')")
    assert Counter(_parallel("SELECT wc229_spike.late_success('u', 1200)", [()] * 6)) == {"LATE_SETTLED": 1, "REPLAY": 5}
    assert _one(db, "SELECT wc229_spike.pool_exposure('p')") == 1_200  # the actual cost, counted once, not 2,000 + 1,200
    assert _one(db, "SELECT count(*) FROM wc229_spike.cost_event WHERE step_id = 'u'") == 1
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 0  # WD-52: the held units came back exactly once
    # the restored units do not authorise extra exposure: 800 paise of cap headroom remain, so a 2-unit (1,000 paise) reserve is refused
    assert _call("SELECT wc229_spike.reserve('p', 'y', 2)") == "PERIOD_COST_CAP"
    assert _call("SELECT wc229_spike.reserve('p', 'z', 1)") == "RESERVED"


def test_ct_c10_a_write_off_restores_the_units_once_and_a_late_success_after_it_records_cost_without_a_second_restore(db) -> None:
    _pool(db, 10, 10_000)
    _call("SELECT wc229_spike.reserve('p', 'w', 3)")
    _call("SELECT wc229_spike.unknown_outcome('w')")
    assert Counter(_parallel("SELECT wc229_spike.write_off('w')", [()] * 5)) == {"WRITTEN_OFF": 1, "REPLAY": 4}
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 0
    assert _one(db, "SELECT wc229_spike.pool_exposure('p')") == 0
    assert _call("SELECT wc229_spike.late_success('w', 900)") == "LATE_SETTLED"
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 0  # no second restore
    assert _one(db, "SELECT wc229_spike.pool_exposure('p')") == 900  # the real cost is still recorded


def test_ct_c11_settled_chargeable_work_never_takes_the_late_success_restore_path(db) -> None:
    _pool(db, 10, 10_000)
    _call("SELECT wc229_spike.reserve('p', 'c', 4)")
    _call("SELECT wc229_spike.settle('c', 4)")
    assert _call("SELECT wc229_spike.late_success('c', 2000)") == "REPLAY"
    assert _call("SELECT wc229_spike.write_off('c')") == "REPLAY"
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 4


def test_ct_c08_restore_returns_the_units_once_and_leaves_the_settlement_event_unchanged(db) -> None:
    _pool(db, 10, 10_000_000)
    _call("SELECT wc229_spike.reserve('p', 'a', 5)")
    _call("SELECT wc229_spike.settle('a', 5)")
    assert Counter(_parallel("SELECT wc229_spike.restore('a')", [()] * 6)) == {"RESTORED": 1, "REPLAY": 5}
    assert _one(db, "SELECT used_units FROM wc229_spike.pool") == 0
    assert _one(db, "SELECT paise FROM wc229_spike.cost_event WHERE event_id = 'settle:a'") == 2_500


def test_ct_c09_the_database_refuses_a_direct_over_allocation_and_a_mixed_storm_keeps_every_invariant(db) -> None:
    import psycopg2

    _pool(db, 30, 12_000)
    with pytest.raises(psycopg2.errors.CheckViolation):
        with db.cursor() as cur:
            cur.execute("UPDATE wc229_spike.pool SET used_units = 31")
    steps = [(f"m{n}", 1 + n % 3) for n in range(60)]
    _parallel("SELECT wc229_spike.reserve('p', %s, %s)", steps)
    _parallel("SELECT wc229_spike.settle(%s, 1)", [(s,) for s, _ in steps[::2]])
    _parallel("SELECT wc229_spike.unknown_outcome(%s)", [(s,) for s, _ in steps[1::4]])
    used, units, exposure, cap = _one_row(db)
    assert 0 <= used <= units and exposure <= cap
    assert (
        _one(
            db,
            "SELECT COALESCE(SUM(units), 0) FROM wc229_spike.reservation WHERE state NOT IN ('restored', 'late_settled', 'written_off')",
        )
        == used
    )


def _one_row(db):
    with db.cursor() as cur:
        cur.execute("SELECT used_units, units, wc229_spike.pool_exposure(pool_id), cost_cap_paise FROM wc229_spike.pool")
        return cur.fetchone()
