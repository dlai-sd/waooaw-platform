# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P2.1 (WC229-R010: every calendar item has an objective, a review and an observation plan, and respects capacity and lead time)
# Constitutional basis: C-049, C-059, C-062
"""The plan each calendar item carries, derived from records and rules rather than written by the model.

The objective is the approved theme the item serves (the parent the owner approved) and the metric it will be judged on; the review and observation window come
from the rules file; lead time and weekly capacity are checks, and an item that fails either is withheld with its reason, never moved or dropped quietly.
Nothing here invents a figure: with no planning date the lead time is unchecked and the item says so.
"""

from __future__ import annotations

import json
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from typing import Any

RULES_PATH = Path(__file__).resolve().parent.parent / "contracts" / "calendar-rules.v1.json"
LEAD_TIME_SHORT = "lead_time_short"
CAPACITY_EXCEEDED = "capacity_exceeded"
LEAD_TIME_UNCHECKED = "lead_time_unchecked"


def load_rules() -> dict[str, Any]:
    rules: dict[str, Any] = json.loads(RULES_PATH.read_text(encoding="utf-8"))
    return rules


def _day(raw: Any) -> date | None:
    try:
        return date.fromisoformat(str(raw)[:10])
    except ValueError:
        return None


def plan_items(
    items: list[dict[str, Any]], parent: dict[str, Any], as_of: Any, rules: dict[str, Any] | None = None
) -> tuple[list[dict[str, Any]], list[dict[str, str]], list[str]]:
    """The items with their plan, the withheld codes, and the limitations. `items` are sorted by date; the earliest of a crowded week are kept."""
    rule = rules or load_rules()
    today = _day(as_of) if as_of is not None else None
    kept: list[dict[str, Any]] = []
    withheld: list[dict[str, str]] = []
    limits: list[str] = []
    weekly: Counter[tuple[str, str]] = Counter()
    for entry in items:
        day = date.fromisoformat(entry["date"])
        lead = int(rule["leadDays"].get(entry["format"], max(rule["leadDays"].values())))
        if today is not None and day < today + timedelta(days=lead):
            withheld.append({"code": LEAD_TIME_SHORT})
            continue
        week = (entry["channel"], entry["week"])
        if weekly[week] >= int(rule["maxPostsPerWeekPerChannel"]):
            withheld.append({"code": CAPACITY_EXCEEDED})
            continue
        weekly[week] += 1
        close = day + timedelta(days=int(rule["observeAfterDays"]))
        kept.append(
            {
                **entry,
                "plan": {
                    "objective": {"themeKey": parent["key"], "theme": parent["title"], "metric": rule["observeMetric"]},
                    "leadDays": lead,
                    "observe": {"metric": rule["observeMetric"], "from": day.isoformat(), "to": close.isoformat()},
                    "reviewOn": close.isoformat(),
                },
            }
        )
    if today is None:
        limits.append(LEAD_TIME_UNCHECKED)
    return kept, withheld, limits


__all__ = ["CAPACITY_EXCEEDED", "LEAD_TIME_SHORT", "LEAD_TIME_UNCHECKED", "load_rules", "plan_items"]
