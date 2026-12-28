# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11, G-31.2 Option C)
# Constitutional basis: C-034, C-059, C-089
"""Option C: the reservation period keeps only what it needs to stay covered; the authorised increment is conserved. The numbers are the worked example of the decision item."""

from meter.top_up_cap import Plan, plan_cross_period, plan_same_period


def test_the_worked_example_retains_220_recognises_100_and_conserves_the_increment_of_320() -> None:
    # P1 held 1,400 (subscription 1,000 + earmark 400); incurred 900 + 320; 8 consumed units give an increment of 320
    plan = plan_cross_period(earmark=400, held=1400, incurred=1220, unresolved=0, increment=320)
    assert plan == Plan(reversal=180, recognition=100, retained=220)
    assert plan.retained + plan.recognition == 320  # the authorised increment, once
    assert 1400 - plan.reversal >= 1220  # the reservation period stays covered
    assert (
        1000 + plan.retained + 1000 + plan.recognition == 2320 == 40 * 5800 // 100
    )  # the cumulative cap equals 40 percent of the revenue recognised


def test_with_headroom_the_earmark_is_reversed_in_full_and_the_whole_increment_recognised_later() -> None:
    assert plan_cross_period(earmark=400, held=1400, incurred=300, unresolved=0, increment=320) == Plan(400, 320, 0)


def test_the_unused_part_of_the_earmark_is_never_kept_and_a_release_keeps_nothing() -> None:
    # 2 of 10 units unused: the earmark of 80 for them is released even when the period needs cover
    plan = plan_cross_period(earmark=400, held=1400, incurred=1320, unresolved=0, increment=320)
    assert plan == Plan(reversal=80, recognition=0, retained=320) and plan.retained <= 320
    assert (
        plan_cross_period(earmark=400, held=1400, incurred=1220, unresolved=0, increment=0) == "GATED_CROSS_PERIOD"
    )  # a release cannot keep cover: nothing is written


def test_cover_that_would_need_more_than_the_authorised_increment_stays_held_and_unresolved_exposure_is_told_apart() -> None:
    assert plan_cross_period(earmark=400, held=1400, incurred=1500, unresolved=0, increment=320) == "GATED_CROSS_PERIOD"
    assert plan_cross_period(earmark=400, held=1400, incurred=900, unresolved=500, increment=100) == "HELD_EXPOSURE"


def test_in_one_period_the_earmark_is_reversed_in_full_and_the_increment_recognised_so_the_total_is_unchanged() -> None:
    assert plan_same_period(earmark=120, held=620, incurred=300, unresolved=0, increment=120) == Plan(120, 120, 0)
    assert plan_same_period(earmark=400, held=1400, incurred=1300, unresolved=0, increment=100) == "GATED_CROSS_PERIOD"
