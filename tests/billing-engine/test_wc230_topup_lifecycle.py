"""WC230-R005 (T10, T16): a top-up lot carries over while the hire lives and its unused part is refunded at termination in proportion; consumed capacity is not."""

import copy

from meter.capacity_state import Lot
from payment.topup_lifecycle import carried_over, terminate_topups, unused_units


def lots() -> dict[str, Lot]:
    return {
        "a": Lot(gross_paid_paise=11800, units=1000, rate_basis_points=1800),
        "b": Lot(gross_paid_paise=5900, units=500, rate_basis_points=1800),
    }


def test_t10_a_renewal_leaves_every_open_topup_lot_untouched() -> None:
    held = lots()
    held["a"].consume("e1", 250)
    before = copy.deepcopy(held)
    after = carried_over(held)
    assert after == before and unused_units(after["a"]) == 750
    held["b"].close_out("x")
    assert set(carried_over(held)) == {"a"}


def test_t10_termination_refunds_the_unused_part_in_proportion_and_recognised_plus_refunded_is_the_net_paid_exactly() -> None:
    held = lots()
    held["a"].consume("e1", 250)
    result = terminate_topups(held, "term-1")
    net_a = held["a"].net_paid_paise
    assert result.recognised_paise["a"] == net_a * 250 // 1000
    assert result.refunds_paise["a"] == net_a - result.recognised_paise["a"]
    assert result.refunds_paise["b"] == held["b"].net_paid_paise
    for lot in held.values():
        assert lot.recognised_paise() + lot.refunded_paise == lot.net_paid_paise


def test_t16_consumed_capacity_is_not_refunded_and_a_fully_consumed_lot_refunds_nothing() -> None:
    held = lots()
    held["a"].consume("e1", 1000)
    result = terminate_topups(held, "term-2")
    assert result.refunds_paise["a"] == 0 and result.recognised_paise["a"] == held["a"].net_paid_paise


def test_a_replayed_termination_and_a_closed_lot_refund_nothing_again() -> None:
    held = lots()
    first = terminate_topups(held, "term-3")
    again = terminate_topups(held, "term-3")
    assert first.total_refund_paise > 0 and again.total_refund_paise == 0 and unused_units(held["a"]) == 0
