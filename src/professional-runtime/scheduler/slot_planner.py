# Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md §5.2, §7 (SlotPlanner K2), §12 GK-R001 to GK-R004, GK-R023 (WC216-R033, WC216-R034, WC216-R035, WC216-R036, WC216-R032)
# Constitutional basis: C-023, C-059, C-063
"""SlotPlanner: a pure function from a request, the plan's schedule settings, the existing bookings and the clock to a slot or a refusal."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from scheduler import SCHEDULE_HORIZON_DAYS
from scheduler.settings import ScheduleSettings

SCHEDULED = "SCHEDULED"
MOVED = "MOVED"
REFUSED = "REFUSED"

NONE = "NONE"
QUIET_WINDOW = "QUIET_WINDOW"
CAP_REACHED = "CAP_REACHED"
CONFLICT = "CONFLICT"
LATEST_PASSED = "LATEST_PASSED"
CHANNEL_NOT_READY = "CHANNEL_NOT_READY"
ARTIFACT_NOT_LOCKED = "ARTIFACT_NOT_LOCKED"

# A booking that still occupies its slot. A cancelled or slipped one frees it.
ACTIVE_STATES = frozenset({"SCHEDULED", "WAITING", "DISPATCHING", "RETRYING", "COMPLETED"})
_MAX_STEPS = 10_000


@dataclass(frozen=True)
class BookedSlot:
    artifact_digest: str
    channel: str
    scheduled_for: datetime
    state: str


@dataclass(frozen=True)
class SlotRequest:
    """The proposal of pack K 5.1 plus the two facts the planner is not allowed to assume: the lock and the channel readiness."""

    artifact_digest: str
    channel: str
    preferred_at: datetime
    latest_acceptable_at: datetime | None
    locked_digest: str | None
    channel_ready: bool


@dataclass(frozen=True)
class CapCheck:
    channel: str
    booked_today: int
    cap: int


@dataclass(frozen=True)
class SlotDecision:
    decision: str
    scheduled_for: datetime | None
    reason: str
    cap_check: CapCheck | None = None

    def to_wire(self) -> dict[str, Any]:
        wire: dict[str, Any] = {
            "decision": self.decision,
            "scheduledFor": self.scheduled_for.isoformat() if self.scheduled_for else None,
            "reason": self.reason,
        }
        if self.cap_check is not None:
            wire["capCheck"] = {
                "channel": self.cap_check.channel,
                "bookedToday": self.cap_check.booked_today,
                "cap": self.cap_check.cap,
            }
        return wire


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SlotPlanner:
    """Section 7 in order. The cap, the quiet window and the gap are the plan's settings; nothing here names a number of them."""

    def __init__(
        self,
        settings: ScheduleSettings,
        clock: Callable[[], datetime] = _utc_now,
        horizon: timedelta = timedelta(days=SCHEDULE_HORIZON_DAYS),
    ) -> None:
        self._settings = settings
        self._clock = clock
        self._horizon = horizon

    def plan(self, request: SlotRequest, existing: Sequence[BookedSlot]) -> SlotDecision:
        if request.locked_digest is None or request.locked_digest != request.artifact_digest:
            return SlotDecision(REFUSED, None, ARTIFACT_NOT_LOCKED)
        if not request.channel_ready:
            return SlotDecision(REFUSED, None, CHANNEL_NOT_READY)
        settings = self._settings
        window = settings.quiet_window
        cap = settings.cap_for(request.channel)
        if cap <= 0:
            return SlotDecision(REFUSED, None, CAP_REACHED, CapCheck(request.channel, 0, cap))
        now = self._clock()
        others = [
            slot
            for slot in existing
            if slot.channel == request.channel and slot.state in ACTIVE_STATES and slot.artifact_digest != request.artifact_digest
        ]
        # The horizon bounds every workflow's life; a slot beyond it, or beyond the owner's own latest time, is refused.
        limit = now + self._horizon
        if request.latest_acceptable_at is not None:
            limit = min(limit, request.latest_acceptable_at)
        candidate = max(request.preferred_at, now)
        reason = NONE
        for _ in range(_MAX_STEPS):
            if candidate > limit:
                return SlotDecision(REFUSED, None, LATEST_PASSED)
            if window.contains(candidate):
                candidate = window.end_after(candidate)
                reason = reason if reason != NONE else QUIET_WINDOW
                continue
            day = window.local_day(candidate)
            booked_today = sum(1 for slot in others if window.local_day(slot.scheduled_for) == day)
            if booked_today >= cap:
                candidate = window.next_day_start(candidate)
                reason = reason if reason != NONE else CAP_REACHED
                continue
            close = [slot for slot in others if abs(slot.scheduled_for - candidate) < settings.min_gap]
            if close:
                candidate = max(slot.scheduled_for for slot in close) + settings.min_gap
                reason = reason if reason != NONE else CONFLICT
                continue
            return SlotDecision(
                SCHEDULED if reason == NONE else MOVED,
                candidate.astimezone(window.zone),
                reason,
                CapCheck(request.channel, booked_today, cap),
            )
        return SlotDecision(REFUSED, None, LATEST_PASSED)
