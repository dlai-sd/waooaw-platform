"""Chase cadence and delight moments of the trial planner: both are limits written as code over the agent's declared numbers."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.10, §6.11 (WC220-R023, WC220-R025)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from planner_declaration import PlannerDeclaration

QUIET = "QUIET_HOURS"
MUTED = "MUTED"
SNOOZED = "SNOOZED"
ALREADY_DECLARED = "ALREADY_DECLARED_THIS_PERIOD"
NOTHING_TO_ASK = "NOTHING_TO_ASK"
DECLARED = "DECLARED"


@dataclass(frozen=True)
class ChasePrefs:
    """What the owner chose: mute and snooze are honoured, and WhatsApp is used only when she turned it on."""

    muted: bool = False
    snoozed_until: datetime | None = None
    whatsapp_on: bool = False


@dataclass(frozen=True)
class ChaseDecision:
    declare: bool
    reason: str
    period: str | None = None
    ask_ids: tuple[str, ...] = ()
    whatsapp_allowed: bool = False


def _clock(value: str) -> int:
    hours, minutes = value.split(":")
    return int(hours) * 60 + int(minutes)


class ChasePolicy:
    """Chasing is an alert, not a second channel: portal first, one digest a period, quiet hours, mute and snooze. The platform alert policy
    decides the class and the channels again when the NUDGE signal is declared; this gate only never asks for more than it allows."""

    def __init__(self, declaration: PlannerDeclaration) -> None:
        self._config = declaration.section("chase")
        self._first_window = timedelta(hours=int(self._config["firstWindowHours"]))
        self._offset = timedelta(minutes=int(self._config["utcOffsetMinutes"]))
        self._quiet = (_clock(self._config["quietHours"]["start"]), _clock(self._config["quietHours"]["end"]))
        self._prefix = str(self._config["periodPrefix"])
        self._per_digest = int(self._config["maxAsksPerDigest"])

    @property
    def signal(self) -> str:
        return str(self._config["signal"])

    def local(self, moment: datetime) -> datetime:
        return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).astimezone(timezone.utc) + self._offset

    def in_quiet_hours(self, now: datetime) -> bool:
        local = self.local(now)
        minute = local.hour * 60 + local.minute
        start, end = self._quiet
        return minute >= start or minute < end if start > end else start <= minute < end

    def period(self, trial_started_at: datetime, now: datetime) -> str:
        """One ask a day for the first window, then one a week; the period is the alert policy's deduplication key."""
        local = self.local(now)
        started = trial_started_at if trial_started_at.tzinfo else trial_started_at.replace(tzinfo=timezone.utc)
        current = now if now.tzinfo else now.replace(tzinfo=timezone.utc)
        if current - started < self._first_window:
            return f"{self._prefix}:{local.date().isoformat()}"
        year, week, _ = local.isocalendar()
        return f"{self._prefix}:{year}-W{week:02d}"

    def decide(
        self,
        *,
        trial_started_at: datetime,
        now: datetime,
        asks: Sequence[str],
        declined: Collection[str],
        declared_periods: Collection[str],
        prefs: ChasePrefs = ChasePrefs(),
    ) -> ChaseDecision:
        period = self.period(trial_started_at, now)
        if prefs.muted:
            return ChaseDecision(False, MUTED, period)
        if prefs.snoozed_until is not None and self.local(now) < self.local(prefs.snoozed_until):
            return ChaseDecision(False, SNOOZED, period)
        if self.in_quiet_hours(now):
            return ChaseDecision(False, QUIET, period)
        if period in declared_periods:
            return ChaseDecision(False, ALREADY_DECLARED, period)
        open_asks = tuple(ask for ask in asks if ask not in declined)[: self._per_digest]
        if not open_asks:
            return ChaseDecision(False, NOTHING_TO_ASK, period)
        return ChaseDecision(True, DECLARED, period, open_asks, bool(prefs.whatsapp_on))


@dataclass(frozen=True)
class MomentVerdict:
    accepted: bool
    reason: str | None = None
    kind: str | None = None
    size: str | None = None
    flavour_key: str | None = None
    evidence_refs: tuple[str, ...] = ()


class MomentPolicy:
    """A moment is accepted only with evidence that resolves, scaled to the win, at most one large one a day, none during a complaint, and
    never above the level the owner dialled."""

    def __init__(self, declaration: PlannerDeclaration) -> None:
        self._config = declaration.section("moments")
        self._kinds: Mapping[str, str] = self._config["kinds"]
        self._levels: Mapping[str, Sequence[str]] = self._config["levels"]
        self._max_large = int(self._config["maxLargePerDay"])
        self._complaints = frozenset(self._config["complaintSentiments"])
        self._general = str(self._config["generalFlavourPrefix"])
        self.default_level = str(self._config["defaultLevel"])

    def level_for(self, stored: Any) -> str:
        return stored if isinstance(stored, str) and stored in self._levels else self.default_level

    def size_of(self, kind: str) -> str | None:
        return self._kinds.get(kind)

    def admit(
        self,
        kind: str,
        evidence_refs: Sequence[str],
        *,
        known_evidence: Collection[str],
        level: str,
        large_today: int,
        last_owner_sentiment: str | None,
        open_floor_alert: bool,
        domain_flavours: Mapping[str, str] | None = None,
    ) -> MomentVerdict:
        size = self.size_of(kind)
        if size is None:
            return MomentVerdict(False, "MOMENT_KIND_UNKNOWN")
        refs = tuple(evidence_refs)
        if not refs or not all(ref in known_evidence for ref in refs):
            return MomentVerdict(False, "MOMENT_NO_EVIDENCE", kind, size)
        if last_owner_sentiment in self._complaints or open_floor_alert:
            return MomentVerdict(False, "MOMENT_DURING_COMPLAINT", kind, size)
        if size not in self._levels.get(level, ()):
            return MomentVerdict(False, "MOMENT_DIALLED_DOWN", kind, size)
        if size == "LARGE" and large_today >= self._max_large:
            return MomentVerdict(False, "MOMENT_LARGE_LIMIT", kind, size)
        flavour = (domain_flavours or {}).get(kind) or f"{self._general}{kind.lower()}"
        return MomentVerdict(True, None, kind, size, flavour, refs)


__all__ = [
    "ALREADY_DECLARED",
    "ChaseDecision",
    "ChasePolicy",
    "ChasePrefs",
    "DECLARED",
    "MUTED",
    "MomentPolicy",
    "MomentVerdict",
    "NOTHING_TO_ASK",
    "QUIET",
    "SNOOZED",
]
