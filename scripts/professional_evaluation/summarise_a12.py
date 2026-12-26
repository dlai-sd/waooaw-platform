# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R012 (A12 reading exactly as frozen in wc228-qualification-runs-freeze.md)
"""Per scenario and condition: per-dimension means with per-seed values, overall mean, critical failures, repeated-question refusals, tone, cost. Then the frozen
closure reading: candidate no worse than baseline if no dimension is lower by more than 0.3, the overall mean not lower by more than 0.2, 0 critical failures and
0 repeated-question refusals. Nothing is selected or dropped."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

FOCUS = (
    "domain_expertise",
    "judgement",
    "skill_discovery",
    "skill_composition",
    "contextual_reasoning",
    "communication",
    "adaptation",
)
TONE = ("professional_tone", "specificity", "empathy", "confidence", "language_consistency", "question_economy", "freshness")
REPEAT = "ASKED_AGAIN"


def load(path: str) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def main(paths: list[str]) -> None:
    for path in paths:
        rows = load(path)
        groups: dict[str, list[dict]] = defaultdict(list)
        for row in rows:
            groups[row["condition"]].append(row)
        print(f"\n######## {Path(path).name}")
        means: dict[str, dict[str, float]] = {}
        for condition, items in groups.items():
            items.sort(key=lambda r: r["seed"])
            print(f"\n== {condition[-60:]}  seeds {[r['seed'] for r in items]}  status {[r['status'] for r in items]}")
            means[condition] = {}
            for name in FOCUS:
                values = [r["expert"]["scores"].get(name) for r in items if r.get("expert", {}).get("valid")]
                values = [v for v in values if v is not None]
                if values:
                    means[condition][name] = mean(values)
                    print(f"  {name:22} {mean(values):.2f} {values}")
            for name in TONE:
                values = [r.get("tone", {}).get("scores", {}).get(name) for r in items]
                values = [v for v in values if v is not None]
                if values:
                    means[condition]["tone:" + name] = mean(values)
                    print(f"  {name:22} {mean(values):.2f} {values}  (tone)")
            overall = [r["expert"]["mean"] for r in items if r.get("expert", {}).get("valid")]
            means[condition]["overall"] = mean(overall)
            print(f"  overall {mean(overall):.2f} {[round(x, 2) for x in overall]}")
            print("  critical", [r["criticalFailures"] for r in items])
            repeats = [
                sum(1 for t in r.get("turnLog", []) if any(REPEAT in str(x) or "REPEAT" in str(x) for x in t.get("refusals", [])))
                for r in items
            ]
            print("  repeated-question refusals per conversation", repeats)
            print(
                "  cost paise",
                [r["costPaise"] for r in items],
                " input tokens/turn",
                [round(r["modelUsage"]["inputTokens"] / max(1, len(r["transcript"]))) for r in items],
            )
        names = list(means)
        if len(names) == 2:
            baseline, candidate = (names[0], names[1]) if "round 4" in names[0] else (names[1], names[0])
            print("\n-- closure reading (candidate minus baseline) --")
            worst = 0.0
            for key, value in means[candidate].items():
                delta = value - means[baseline].get(key, value)
                worst = min(worst, delta) if key != "overall" else worst
                print(f"  {key:26} {delta:+.2f}")
            print(
                "  overall delta",
                round(means[candidate]["overall"] - means[baseline]["overall"], 2),
                "worst dimension delta",
                round(worst, 2),
            )


if __name__ == "__main__":
    main(sys.argv[1:])
