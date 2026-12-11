# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §4 K4, §12 GK-R011 (WC216-R043)
# constitutional_basis: C-059, C-063
"""Schedule settings: read per plan from the environment's settings, never defaulted; a missing one fails start-up and names itself."""

from __future__ import annotations

from datetime import time

import pytest

import wc216_support as support
from scheduler.runtime import compose_scheduler
from scheduler.settings import ScheduleSettings, ScheduleSettingsError, load_scheduler_settings, scheduler_enabled

ENVIRONMENT = {
    "Scheduler__Enabled": "true",
    "DMA_DAILY_CAP_INSTAGRAM": "2",
    "DMA_DAILY_CAP_FACEBOOK": "1",
    "DMA_DAILY_CAP_GOOGLE": "1",
    "DMA_PUBLISH_QUIET_WINDOW": "22:00-08:00",
    "Scheduler__TimeZone": "Asia/Kolkata",
    "DMA_POST_GAP_MINUTES": "30",
    "DMA_RETRY_DELAY_MINUTES": "5",
}


def test_settings_are_read_from_the_environment_per_plan() -> None:
    settings = ScheduleSettings.from_environment(ENVIRONMENT)
    assert (settings.min_gap_minutes, settings.retry_delay_minutes) == (30, 5)
    assert (settings.quiet_window.start, settings.quiet_window.end, settings.quiet_window.zone_name) == (
        time(22),
        time(8),
        "Asia/Kolkata",
    )
    assert (
        settings.cap_for("instagram"),
        settings.cap_for("facebook"),
        settings.cap_for("google"),
        settings.cap_for("tiktok"),
    ) == (2, 1, 1, 0)
    plan = settings.with_plan(channel_caps={"google": 3})
    assert (plan.cap_for("google"), settings.cap_for("google")) == (3, 1)


def test_the_scheduler_is_off_unless_the_value_is_exactly_true() -> None:
    assert load_scheduler_settings({}) is None
    assert not scheduler_enabled({"Scheduler__Enabled": "yes"})
    assert load_scheduler_settings({**ENVIRONMENT, "Scheduler__Enabled": "false"}) is None


@pytest.mark.parametrize(
    "missing",
    [
        "DMA_DAILY_CAP_INSTAGRAM",
        "DMA_DAILY_CAP_FACEBOOK",
        "DMA_DAILY_CAP_GOOGLE",
        "DMA_PUBLISH_QUIET_WINDOW",
        "Scheduler__TimeZone",
        "DMA_POST_GAP_MINUTES",
        "DMA_RETRY_DELAY_MINUTES",
    ],
)
def test_with_the_scheduler_on_a_missing_setting_fails_start_up_and_names_it(missing: str) -> None:
    environment = {key: value for key, value in ENVIRONMENT.items() if key != missing}
    with pytest.raises(ScheduleSettingsError, match=missing):
        load_scheduler_settings(environment)
    # Start-up composes the scheduler from the same call, so the runtime refuses to come up rather than guess.
    with pytest.raises(ScheduleSettingsError, match=missing):
        compose_scheduler(
            environment,
            credentials=None,
            business_platform_url=None,
            store=None,
            temporal_client=lambda: None,  # type: ignore[arg-type]
        )


def test_every_problem_is_listed_at_once() -> None:
    with pytest.raises(ScheduleSettingsError) as error:
        ScheduleSettings.from_environment({"Scheduler__Enabled": "true"})
    assert len(error.value.problems) == 7


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("DMA_DAILY_CAP_INSTAGRAM", "-1"),
        ("DMA_DAILY_CAP_GOOGLE", "one"),
        ("DMA_POST_GAP_MINUTES", "1.5"),
        ("DMA_RETRY_DELAY_MINUTES", "0"),
        ("DMA_PUBLISH_QUIET_WINDOW", "22:00"),
        ("DMA_PUBLISH_QUIET_WINDOW", "22:00-22:00"),
        ("DMA_PUBLISH_QUIET_WINDOW", "25:00-08:00"),
        ("Scheduler__TimeZone", "Mars/Olympus"),
    ],
)
def test_a_malformed_setting_is_refused_by_name(name: str, value: str) -> None:
    with pytest.raises(ScheduleSettingsError, match=name):
        ScheduleSettings.from_environment({**ENVIRONMENT, name: value})


def test_a_plans_channel_cap_must_be_a_whole_number() -> None:
    with pytest.raises(ScheduleSettingsError):
        support.schedule_settings().with_plan(channel_caps={"google": -1})


def test_the_quiet_window_may_wrap_midnight_or_not() -> None:
    wrapping = support.schedule_settings().quiet_window
    assert (
        wrapping.contains(support.ist(9, 23))
        and wrapping.contains(support.ist(10, 7, 59))
        and not wrapping.contains(support.ist(10, 8))
    )
    same_day = support.schedule_settings(window=("12:00", "14:00", "Asia/Kolkata")).quiet_window
    assert same_day.contains(support.ist(9, 13)) and not same_day.contains(support.ist(9, 14))
    assert same_day.end_after(support.ist(9, 13)) == support.ist(9, 14)
