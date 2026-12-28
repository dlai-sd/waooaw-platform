# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.1 (WC229-R017: collection reads the source only through the observation gateway)
# Constitutional basis: C-041, C-062, C-063
"""The daily collector's source port over the observation gateway (`observe.read`).

Nothing here reaches a provider: the read goes through the gateway, which has already checked the reservation and the Constitutional Engine decision, and returns small plain
facts with their evidence. The metric the target names is taken from those facts only when it is a plain number (a boolean, text or absent value is never read as one); the fact's
evidence is the receipt the ledger records. A read that did not happen raises, so the collector keeps the day pending; a source that answered without the metric gives a missing
value, never a zero.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from datetime import date
from typing import Any

from observation.cadence import Target
from observation.executor import GatewayPort
from tool_handlers import ToolContext

PURPOSE = "daily_measurement"


class SourceUnavailable(Exception):  # noqa: N818 - a read that did not happen, kept pending by the collector
    pass


class GatewaySourcePort:
    def __init__(
        self,
        gateway: GatewayPort,
        context_for: Callable[[str], ToolContext],
        target_of: Callable[[Target], Mapping[str, Any]],
    ) -> None:
        self._gateway = gateway
        self._context_for = context_for
        self._target_of = target_of

    def read(self, target: Target, day: date) -> Mapping[str, Any]:
        args = {
            "source": target.source,
            "target": dict(self._target_of(target)),
            "question": f"{target.metric} for {day.isoformat()}",
            "purpose": PURPOSE,
            "relationshipId": target.relationship_id,
            "windowDays": 1,
        }
        result = self._gateway.call("observe.read", args, self._context_for(target.relationship_id))
        if result.get("status") != "ok":
            raise SourceUnavailable(str(result.get("status")))
        for fact in result.get("facts", ()):
            if isinstance(fact, Mapping) and fact.get("key") == target.metric:
                value = fact.get("value")
                number = (
                    float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) and value == value else None
                )
                return {"value": number, "receipt": str(fact.get("evidence") or "")}
        return {"value": None, "receipt": f"absent:{target.source}:{target.metric}:{day.isoformat()}"}


__all__ = ["PURPOSE", "GatewaySourcePort", "SourceUnavailable"]
