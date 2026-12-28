# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11; cases CT-F18, CT-F19)
# Constitutional basis: C-059, C-089
"""Exposure and lot arithmetic: overrun, expiry, late settlement, rounding, GST, partial refund, replay and the earmark."""

from __future__ import annotations

from meter.capacity_state import (
    Lot,
    excess_paise,
    exposure_paise,
    expire_unknown,
    open_reservation,
    record_partial,
    settle,
    total_exposure_paise,
)


def test_ct_f19_overrun_expiry_and_late_settlement_never_double_count() -> None:
    reservation = open_reservation(1000)
    assert exposure_paise(reservation) == 1000
    partial = record_partial(reservation, 400, 500)  # remainder bounded independently of ceiling minus incurred
    assert exposure_paise(partial) == 900
    assert exposure_paise(expire_unknown(partial)) == 900
    overrun = record_partial(open_reservation(1000), 1300, 200)
    assert (exposure_paise(overrun), excess_paise(overrun)) == (1500, 300)
    late = settle(expire_unknown(overrun), 150)
    assert (exposure_paise(late), late.state) == (1450, "late_settled")
    assert exposure_paise(settle(expire_unknown(overrun), 900)) == 2200
    assert total_exposure_paise([open_reservation(1000), partial, overrun]) == 3400
    assert exposure_paise(settle(partial, 500)) == 900 and settle(partial, 500).unresolved_max_paise == 0


def test_ct_f18_rounding_residual_goes_to_the_refund_side_once_and_replay_changes_nothing() -> None:
    lot = Lot(gross_paid_paise=100, units=3, rate_basis_points=0)
    assert lot.consume("e1", 1) == 33
    assert lot.consume("e1", 1) == 0
    assert lot.close_out("c1") == 67
    assert lot.recognised_paise() + lot.refunded_paise == 100
    assert lot.net_revenue_paise() == 33
    assert lot.close_out("c1") == 0


def test_ct_f18_multi_period_increments_telescope_and_gst_is_excluded() -> None:
    lot = Lot(gross_paid_paise=1000, units=7, rate_basis_points=0)
    assert sum(lot.consume(f"p{i}", u) for i, u in enumerate([1, 2, 1, 3])) == 1000
    assert lot.close_out("c") == 0
    taxed = Lot(gross_paid_paise=11800, units=10, rate_basis_points=1800)
    assert taxed.net_paid_paise == 10000
    taxed.consume("a", 5)
    assert taxed.cap_increment_paise() == 2000


def test_ct_f18_partial_refund_then_close_out_accounts_for_every_paisa() -> None:
    lot = Lot(gross_paid_paise=100, units=3, rate_basis_points=0)
    lot.consume("a", 1)
    assert lot.partial_refund("r1", 1) == 33
    assert lot.partial_refund("r1", 1) == 0
    assert lot.close_out("c") == 34
    assert lot.recognised_paise() + lot.refunded_paise == 100 and lot.net_revenue_paise() == 33


def test_ct_f18_a_reservation_before_consumption_uses_an_earmark_equal_to_the_later_cap_increment() -> None:
    lot = Lot(gross_paid_paise=11800, units=10, rate_basis_points=1800)
    earmark = lot.earmark_paise(4)
    assert lot.recognised_paise() == 0
    lot.consume("x", 4)
    assert earmark == lot.cap_increment_paise()
