# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R028 (C7: skill evaluation on gold-labelled scenarios in five domains)
# Constitutional basis: C-059
"""Scores skill selection, order validity and invalid composition on the gold scenarios, per domain, against each domain's own baseline (the first skills of
the library in name order, which is what a shortlist with no reading of the objective would give). Deterministic and free: no model is called."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from intelligence.skill_planning import plan_for, replan, shortlist, validate_sequence
from intelligence.skill_readiness import RUNNABLE_NOW, skill_catalogue_from

ROOT = Path(__file__).resolve().parents[2]
GOLD = ROOT / "tests/fixtures/professional-evaluation/skills/wc228-gold-skill-scenarios.v1.json"
CONTRACTS = ROOT / "src/digital-marketing-agent/contracts"
LIMIT = 5


def evaluate() -> dict[str, object]:
    library = skill_catalogue_from(CONTRACTS)
    availability = {skill: RUNNABLE_NOW for skill in library}
    baseline_list = sorted(library)[:LIMIT]
    domains = json.loads(GOLD.read_text(encoding="utf-8"))["domains"]
    report: dict[str, object] = {}
    for domain, scenarios in domains.items():
        found = baseline_found = valid = rejected = injected = stale_kept = changes = 0
        for index, scenario in enumerate(scenarios):
            gold = scenario["gold"]
            listed = shortlist(library, scenario["objective"], limit=LIMIT)["skills"]
            found += all(skill in listed for skill in gold)  # type: ignore[operator]
            baseline_found += all(skill in baseline_list for skill in gold)
            plan = plan_for(library, gold, availability=availability)
            valid += plan.ok and validate_sequence(library, plan.order) == []
            if len(plan.order) > 1:  # the same steps in the opposite order are an invalid composition and must be refused
                injected += 1
                rejected += bool(validate_sequence(library, list(reversed(plan.order))))
            other = scenarios[(index + 1) % len(scenarios)]["gold"]
            second, stale = replan(library, plan.order, other, availability=availability)
            changes += 1
            stale_kept += len(set(stale) & set(second.order))
        count = len(scenarios)
        report[domain] = {
            "scenarios": count,
            "selectionRecallAt5": round(found / count, 2),
            "baselineRecallAt5": round(baseline_found / count, 2),
            "validPlans": f"{valid}/{count}",
            "invalidCompositionsRejected": f"{rejected}/{injected}",
            "staleStepsKept": stale_kept,
            "objectiveChanges": changes,
        }
    return {"schema": "waooaw.skill-evaluation/v1", "library": len(library), "shortlistLimit": LIMIT, "domains": report}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    text = json.dumps(evaluate(), indent=1, sort_keys=True) + "\n"
    if args.write:
        args.write.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
