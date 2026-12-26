"""Fact classes: what a context entry is to the model (confirmed, said, observed, inferred, proposed, decided, superseded, stale), derived at read time."""

# Implements: architecture/reference/components/professional-intelligence-6-context-execution-and-verification-build-pack.md §5 SD-17
# Constitutional basis: C-059 (Implementation Traceability)
#
# Nothing is stored or migrated: the label is computed from provenance, time, the freshness window the AEC declares for the key and `expiresAt`.
# Authority order is Owner > Said > Observed > Inferred, then time. An earlier record of a key is SUPERSEDED when a later record of equal or higher
# authority exists; it is still returned, labelled, and shown only as an "earlier value", never as current.

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime, timedelta, timezone
from typing import Any

CONFIRMED = "CONFIRMED"
SAID = "SAID"
OBSERVED = "OBSERVED"
INFERRED = "INFERRED"
PROPOSED = "PROPOSED"
DECIDED = "DECIDED"
SUPERSEDED = "SUPERSEDED"
STALE = "STALE"
LABELS = (CONFIRMED, SAID, OBSERVED, INFERRED, PROPOSED, DECIDED, SUPERSEDED, STALE)
AUTHORITY = {"OWNER": 4, "SAID": 3, "OBSERVED": 2, "INFERRED": 1}
DECIDED_KINDS = frozenset({"goals", "approved_offers", "workstreams"})
PENDING_STATES = frozenset(
    {"PENDING", "PROPOSED", "AWAITING_APPROVAL", "PENDING_CONFIRMATION"}
)  # the last is the platform's state for a goal or revision the owner has not yet confirmed
EARLIER_VALUE = "earlier value: "
_SUFFIX = {"d": timedelta(days=1), "h": timedelta(hours=1), "m": timedelta(minutes=1), "s": timedelta(seconds=1)}


def parse_window(raw: Any) -> timedelta | None:
    """A freshness window: seconds (a number), `7d` / `12h` / `30m`, or a timedelta. Anything else is no window."""
    if isinstance(raw, timedelta):
        return raw
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        return timedelta(seconds=raw) if raw > 0 else None
    if isinstance(raw, str) and len(raw) >= 2 and raw[-1] in _SUFFIX and raw[:-1].isdigit():
        return int(raw[:-1]) * _SUFFIX[raw[-1]]
    return None


def moment(raw: Any) -> datetime | None:
    if isinstance(raw, datetime):
        value = raw
    elif isinstance(raw, str):
        try:
            value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _iso(raw: Any) -> str | None:
    value = moment(raw)
    return None if value is None else value.isoformat()


def _key(entry: Mapping[str, Any]) -> str:
    return str(entry.get("key") or entry.get("title") or entry.get("id") or "")


def _authority(entry: Mapping[str, Any]) -> int:
    return AUTHORITY.get(str(entry.get("provenance", "")).upper(), 0)


def _time(entry: Mapping[str, Any]) -> datetime:
    return moment(entry.get("observedAt")) or datetime.min.replace(tzinfo=timezone.utc)


key_of, authority_of, time_of = _key, _authority, _time


def is_superseded(entry: Mapping[str, Any], entries: Sequence[Mapping[str, Any]]) -> bool:
    """A later record of the same key with equal or higher authority exists."""
    return any(
        other is not entry
        and _key(other) == _key(entry)
        and _authority(other) >= _authority(entry)
        and _time(other) > _time(entry)
        for other in entries
    )


def base_label(entry: Mapping[str, Any]) -> str:
    state = str(entry.get("state", "")).upper()
    kind = str(entry.get("kind", ""))
    if state in PENDING_STATES or kind in ("proposals", "pending_approvals"):
        return PROPOSED
    if kind in DECIDED_KINDS:
        return DECIDED
    provenance = str(entry.get("provenance", "")).upper()
    if provenance == "OWNER" or (provenance == "SAID" and entry.get("ownerConfirmed") is True):
        return CONFIRMED
    return {"SAID": SAID, "OBSERVED": OBSERVED, "INFERRED": INFERRED}.get(provenance, INFERRED)


def is_stale(entry: Mapping[str, Any], now: datetime, windows: Mapping[str, Any]) -> bool:
    expires = moment(entry.get("expiresAt"))
    if expires is not None and now >= expires:
        return True
    window = parse_window(windows.get(_key(entry)))
    observed = moment(entry.get("observedAt"))
    return window is not None and observed is not None and now - observed > window


def label_of(entry: Mapping[str, Any], entries: Sequence[Mapping[str, Any]], now: datetime, windows: Mapping[str, Any]) -> str:
    if is_superseded(entry, entries):
        return SUPERSEDED
    return STALE if is_stale(entry, now, windows) else base_label(entry)


def classify(
    entries: Sequence[Mapping[str, Any]], *, now: datetime, windows: Mapping[str, Any] | None = None
) -> list[dict[str, Any]]:
    """The request-builder form of each entry: `kind` is its label, `freshness` CURRENT, STALE or SUPERSEDED, and a superseded entry's key reads
    as an earlier value. Ordered by authority and time, newest and strongest first."""
    stamp = moment(now) or datetime.now(timezone.utc)
    limits = windows or {}
    out: list[dict[str, Any]] = []
    for entry in sorted(entries, key=lambda item: (_authority(item), _time(item)), reverse=True):
        label = label_of(entry, entries, stamp, limits)
        out.append(
            {
                "kind": label,
                "key": EARLIER_VALUE + _key(entry) if label == SUPERSEDED else _key(entry),
                "value": entry.get("value"),
                "evidenceRef": entry.get("evidenceRef") or entry.get("sourceRef") or f"context:{_key(entry)}",
                "observedAt": _iso(entry.get("observedAt")),
                "freshness": label if label in (STALE, SUPERSEDED) else "CURRENT",
            }
        )
    return out


__all__ = [
    "AUTHORITY",
    "CONFIRMED",
    "DECIDED",
    "EARLIER_VALUE",
    "INFERRED",
    "LABELS",
    "OBSERVED",
    "PROPOSED",
    "SAID",
    "STALE",
    "SUPERSEDED",
    "authority_of",
    "base_label",
    "classify",
    "is_stale",
    "is_superseded",
    "key_of",
    "label_of",
    "moment",
    "parse_window",
    "time_of",
]
