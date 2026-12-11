# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §4 K4, §8 ScheduleSettings, §12 GK-R011, GK-R023 (WC216-R043, WC216-R032)
# Constitutional basis: C-023, C-059, C-063
"""Schedule settings: caps, publishing quiet window, minimum gap and retry, read from settings and never from code.

The publishing quiet window here protects posts. It is not the `quiet_hours` of the policy check (messages to people) and it is not the
owner alert quiet hours of pack N: three separate settings that are never merged (pack K section 15).
There is no default for any value. When the scheduler is on and one is missing or malformed, start-up fails and names it (GK-R011).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ENABLED_KEY = "Scheduler__Enabled"
# The launch settings of WC-212 carry the caps, the window, the gap and the retry delay; only the time zone is new. A missing one fails start-up.
CHANNEL_CAP_KEYS = {
    "instagram": "DMA_DAILY_CAP_INSTAGRAM",
    "facebook": "DMA_DAILY_CAP_FACEBOOK",
    "google": "DMA_DAILY_CAP_GOOGLE",
}
QUIET_WINDOW_KEY = "DMA_PUBLISH_QUIET_WINDOW"  # HH:MM-HH:MM
TIME_ZONE_KEY = "Scheduler__TimeZone"  # the business's IANA zone, no default (pack K 15.2)
MIN_GAP_KEY = "DMA_POST_GAP_MINUTES"
RETRY_DELAY_KEY = "DMA_RETRY_DELAY_MINUTES"
_CLOCK = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


class ScheduleSettingsError(ValueError):
    """A schedule setting is missing or malformed. It names every setting at fault so one start-up shows the whole list."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("schedule settings invalid: " + "; ".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class QuietWindow:
    """A daily window in the business's own time zone, in which nothing is published. It may wrap midnight."""

    start: time
    end: time
    zone_name: str

    def __post_init__(self) -> None:
        if self.start == self.end:
            raise ValueError("a quiet window cannot start and end at the same time")

    @property
    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.zone_name)

    @classmethod
    def parse(cls, value: Mapping[str, object]) -> QuietWindow:
        if set(value) != {"start", "end", "time_zone"}:
            raise ValueError("the quiet window is an object with exactly start, end and time_zone")
        clock: dict[str, time] = {}
        for name in ("start", "end"):
            raw = value[name]
            match = _CLOCK.fullmatch(raw) if isinstance(raw, str) else None
            if match is None:
                raise ValueError(f"{name} must be written HH:MM")
            clock[name] = time(int(match.group(1)), int(match.group(2)))
        zone_name = value["time_zone"]
        if not isinstance(zone_name, str) or not zone_name:
            raise ValueError("time_zone must be an IANA zone name")
        try:
            ZoneInfo(zone_name)
        except (ZoneInfoNotFoundError, ValueError) as error:
            raise ValueError(f"time_zone {zone_name!r} is not a known zone") from error
        return cls(clock["start"], clock["end"], zone_name)

    def _local_clock(self, moment: datetime) -> time:
        return moment.astimezone(self.zone).time().replace(tzinfo=None)

    def contains(self, moment: datetime) -> bool:
        local = self._local_clock(moment)
        if self.start < self.end:
            return self.start <= local < self.end
        return local >= self.start or local < self.end

    def end_after(self, moment: datetime) -> datetime:
        """The first instant at or after `moment` that is outside the window: the window's end, never earlier."""
        if not self.contains(moment):
            return moment
        local = moment.astimezone(self.zone)
        wraps_to_tomorrow = self.start > self.end and local.time().replace(tzinfo=None) >= self.start
        day = local.date() + timedelta(days=1 if wraps_to_tomorrow else 0)
        return datetime.combine(day, self.end, tzinfo=self.zone)

    def local_day(self, moment: datetime) -> date:
        """The business's calendar day of `moment`; the cap counts bookings of this day."""
        return moment.astimezone(self.zone).date()

    def next_day_start(self, moment: datetime) -> datetime:
        local = moment.astimezone(self.zone)
        return datetime.combine(local.date() + timedelta(days=1), time(0, 0), tzinfo=self.zone)


@dataclass(frozen=True)
class ScheduleSettings:
    """Per plan: a daily cap for each channel, the window, the gap and the delay of the one retry. A channel with no cap does not post."""

    quiet_window: QuietWindow
    min_gap_minutes: int
    retry_delay_minutes: int
    channel_caps: Mapping[str, int] = field(default_factory=dict)

    def cap_for(self, channel: str) -> int:
        return self.channel_caps.get(channel, 0)

    @property
    def min_gap(self) -> timedelta:
        return timedelta(minutes=self.min_gap_minutes)

    def with_plan(
        self, *, channel_caps: Mapping[str, int] | None = None, quiet_window: QuietWindow | None = None
    ) -> ScheduleSettings:
        """The settings of one plan: its own channel caps and window over the environment's values."""
        merged = {**self.channel_caps, **(channel_caps or {})}
        if any(isinstance(cap, bool) or not isinstance(cap, int) or cap < 0 for cap in merged.values()):
            raise ScheduleSettingsError(["a plan's channel cap must be a whole number of at least 0"])
        return replace(self, channel_caps=merged, quiet_window=quiet_window or self.quiet_window)

    @classmethod
    def from_environment(cls, environment: Mapping[str, str]) -> ScheduleSettings:
        problems: list[str] = []

        def whole(key: str, minimum: int) -> int | None:
            raw = environment.get(key)
            if raw is None or not raw.strip():
                problems.append(f"{key} is missing")
                return None
            if not re.fullmatch(r"\d{1,6}", raw.strip()) or int(raw) < minimum:
                problems.append(f"{key} must be a whole number of at least {minimum}")
                return None
            return int(raw)

        cap_values = {channel: whole(key, 0) for channel, key in CHANNEL_CAP_KEYS.items()}
        gap = whole(MIN_GAP_KEY, 0)
        delay = whole(RETRY_DELAY_KEY, 1)
        window: QuietWindow | None = None
        window_raw = environment.get(QUIET_WINDOW_KEY)
        zone = environment.get(TIME_ZONE_KEY)
        if zone is None or not zone.strip():
            problems.append(f"{TIME_ZONE_KEY} is missing")
        if window_raw is None or not window_raw.strip():
            problems.append(f"{QUIET_WINDOW_KEY} is missing")
        elif zone is not None and zone.strip():
            try:
                start, _, end = window_raw.strip().partition("-")
                window = QuietWindow.parse({"start": start, "end": end, "time_zone": zone.strip()})
            except ValueError as error:
                problems.append(f"{QUIET_WINDOW_KEY} or {TIME_ZONE_KEY}: {error}")
        caps = {channel: value for channel, value in cap_values.items() if value is not None}
        if problems or gap is None or delay is None or window is None:
            raise ScheduleSettingsError(problems)
        return cls(window, gap, delay, caps)


def scheduler_enabled(environment: Mapping[str, str]) -> bool:
    """Off unless the value is exactly true; an absent or unreadable value is off (settings policy S1)."""
    return environment.get(ENABLED_KEY, "").strip().lower() == "true"


def load_scheduler_settings(environment: Mapping[str, str]) -> ScheduleSettings | None:
    """None while the scheduler is off. While it is on, a missing or malformed setting raises and start-up stops."""
    if not scheduler_enabled(environment):
        return None
    return ScheduleSettings.from_environment(environment)
