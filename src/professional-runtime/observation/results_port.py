# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1, P4.2 (WC229-R017, WC229-R018: the daily collector records through the platform's signed route and counts a value recorded only on the platform's receipt)
# Constitutional basis: C-049, C-059, C-063, ADR-046
"""The ledger port of the daily collector over the platform's observation-result route.

The collector's `record` is true only when the platform answered with a receipt. A value the source did not give is not sent (the route takes numbers only, and a missing
window is never filled), and is reported as acknowledged so it is not retried forever; it simply has no result. The event id is derived from the relationship, source,
metric and window, so the same day collected twice is one event and the platform answers the second with the first's receipt. History for anomaly detection is read
through an injected reader; with none, no anomaly can be flagged, which is the safe answer.
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Mapping, Sequence
from datetime import date
from typing import Any
from uuid import UUID

from observation.cadence import Target, day_window

Post = Callable[[UUID, UUID, dict[str, Any]], Mapping[str, Any] | None]
History = Callable[[Target, int], Sequence[float]]
_SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{7,127}")


def event_id(target: Target, day: date) -> str:
    start, end = day_window(day)
    digest = hashlib.sha256(
        f"{target.relationship_id}|{target.source}|{target.metric}|{start.isoformat()}|{end.isoformat()}".encode()
    ).hexdigest()
    return f"obs-{digest[:40]}"


def evidence_id(receipt: str) -> str:
    return receipt if _SAFE.fullmatch(receipt) else "rcpt-" + hashlib.sha256(receipt.encode()).hexdigest()[:40]


def result_message(target: Target, day: date, value: float, receipt: str) -> dict[str, Any]:
    start, end = day_window(day)
    return {
        "eventId": event_id(target, day),
        "sequence": 1,
        "source": target.source,
        "metric": target.metric,
        "value": value,
        "unit": target.unit,
        "population": target.population,
        "windowStart": start.isoformat(),
        "windowEnd": end.isoformat(),
        "evidenceId": evidence_id(receipt),
    }


class PlatformLedgerPort:
    def __init__(self, tenant_id: UUID, post: Post, history: History | None = None) -> None:
        self._tenant = tenant_id
        self._post = post
        self._history = history

    def history(self, target: Target, days: int) -> Sequence[float]:
        return self._history(target, days) if self._history is not None else []

    def record(self, target: Target, day: date, value: float | None, receipt: str) -> bool:
        if value is None:
            return True
        try:
            answer = self._post(self._tenant, UUID(target.relationship_id), result_message(target, day, value, receipt))
        except Exception:
            return False
        return answer is not None and bool(answer.get("receiptId"))


__all__ = ["PlatformLedgerPort", "event_id", "evidence_id", "result_message"]
