"""WC229-R010: every calendar item has an objective, a review and an observation plan; lead time and weekly capacity are checked, never silently bent."""

from __future__ import annotations

from typing import Any

from wave3_replay import load  # noqa: F401  (keeps the shared conftest path)

from digital_marketing.skill_calendar_plan import CAPACITY_EXCEEDED, LEAD_TIME_SHORT, LEAD_TIME_UNCHECKED, plan_items

PARENT = {"key": "theme_master_dec", "title": "December glow"}
RULES = {"leadDays": {"static": 2, "reel": 5}, "observeAfterDays": 7, "observeMetric": "engagement_per_post", "maxPostsPerWeekPerChannel": 2}


def entry(day: str, format_: str = "static", channel: str = "facebook", week: str = "2026-12-07") -> dict[str, Any]:
    return {"date": day, "format": format_, "channel": channel, "week": week, "title": day}


def test_every_kept_item_carries_an_objective_a_review_and_an_observation_plan() -> None:
    kept, withheld, limits = plan_items([entry("2026-12-09")], PARENT, "2026-12-01", RULES)
    assert withheld == [] and limits == []
    plan = kept[0]["plan"]
    assert plan["objective"] == {"themeKey": "theme_master_dec", "theme": "December glow", "metric": "engagement_per_post"}
    assert plan["observe"] == {"metric": "engagement_per_post", "from": "2026-12-09", "to": "2026-12-16"} and plan["reviewOn"] == "2026-12-16"


def test_an_item_planned_inside_its_lead_time_is_withheld_with_the_reason_and_a_longer_format_needs_longer() -> None:
    kept, withheld, _ = plan_items([entry("2026-12-02"), entry("2026-12-04", "reel"), entry("2026-12-08", "reel")], PARENT, "2026-12-01", RULES)
    assert [item["date"] for item in kept] == ["2026-12-08"] and withheld == [{"code": LEAD_TIME_SHORT}, {"code": LEAD_TIME_SHORT}]


def test_a_crowded_week_keeps_the_earliest_posts_up_to_the_limit_and_names_the_rest() -> None:
    items = [entry(f"2026-12-{day:02d}") for day in (8, 9, 10)] + [entry("2026-12-09", channel="instagram")]
    kept, withheld, _ = plan_items(items, PARENT, "2026-12-01", RULES)
    assert [(item["channel"], item["date"]) for item in kept] == [("facebook", "2026-12-08"), ("facebook", "2026-12-09"), ("instagram", "2026-12-09")]
    assert withheld == [{"code": CAPACITY_EXCEEDED}]


def test_with_no_planning_date_lead_time_is_unchecked_and_says_so_rather_than_passing() -> None:
    kept, withheld, limits = plan_items([entry("2026-12-02")], PARENT, None, RULES)
    assert len(kept) == 1 and withheld == [] and limits == [LEAD_TIME_UNCHECKED]
