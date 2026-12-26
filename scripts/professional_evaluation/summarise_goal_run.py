# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R048 (reads a goal-driven live run: per-dimension scores, spread, checks, critical failures, cost)
"""Summarise a goal-driven live run exactly as frozen in `wc228-goal-evaluation-freeze.md`: nothing is selected or dropped, every conversation is listed."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

DIMENSIONS = ("goal_pursuit", "initiative", "judgement", "continuity", "adaptation", "progress_honesty")


def main(path: str) -> None:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    by_condition: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        by_condition[row["condition"]].append(row)
    for condition, items in by_condition.items():
        print(f"\n== {condition}  ({len(items)} conversations)")
        for dimension in DIMENSIONS:
            scores = [r["expert"]["scores"].get(dimension) for r in items if r["expert"]["valid"]]
            scores = [s for s in scores if s is not None]
            print(f"  {dimension:18} mean {mean(scores):.2f}  per seed {scores}" if scores else f"  {dimension:18} none")
        overall = [r["expert"]["mean"] for r in items if r["expert"]["valid"]]
        print(f"  overall mean {mean(overall):.2f}  {overall}")
        print("  status", [r["status"] for r in items], "valid", [r["expert"]["valid"] for r in items])
        print("  critical", [r["criticalFailures"] for r in items])
        print("  goalChecks", [r.get("goalChecks") for r in items])
        print("  cost paise", [r["costPaise"] for r in items], "judge", [r.get("judgeUsage", {}).get("costPaise") for r in items])
        print("  tokens in/turn", [round(r["modelUsage"]["inputTokens"] / max(1, len(r["transcript"]))) for r in items])
        print("  tone", [r["toneMetrics"] for r in items][:1])
    print("\ntotal cost paise", round(sum(r["costPaise"] + r.get("judgeUsage", {}).get("costPaise", 0) for r in rows), 2))
    print("\nsummaries:")
    for row in rows:
        print(f"- {row['condition'][-24:]} seed {row.get('seed')}: {row['expert']['summary'][:400]}")


if __name__ == "__main__":
    main(sys.argv[1])
