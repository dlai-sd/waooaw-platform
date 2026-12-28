# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (expertise authoring traceability against the 23 competencies)
# Constitutional basis: C-059 (Implementation Traceability)
"""Which authored expertise stands behind each of the 23 professional competencies, from the committed index and the competency register.

A competency is counted by the depth of what supports it, not by how many catalogue skills have an entry: OWN_TEXT means at least one mapped skill has expertise
text of its own, PACKS_ONLY means every mapped skill is served only by shared packs, NO_ENTRY means a mapped skill has none. Provenance and refusal gates are
counted per pack so regulated guidance stays visible. Nothing here says any of it is reviewed or qualified: every entry is read for its review status.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_expertise_coverage [--write|--check]
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "src/digital-marketing-agent/contracts/skill-expertise.v1.json"
COMPETENCIES = ROOT / "validation/evidence/wc229/registers/competency-register.csv"
OUTPUT = ROOT / "validation/evidence/wc229/registers/expertise-competency-coverage.csv"
HEADER = [
    "competency_id",
    "name",
    "mapped_skills",
    "own_text_skills",
    "pack_only_skills",
    "skills_without_entry",
    "packs_reached",
    "business_type_appendices",
    "regulated_packs",
    "refusal_gate_packs",
    "review_statuses",
    "state",
]


def build() -> str:
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    skills = {item["skillId"]: item for item in index["skills"]}
    packs = {item["packId"]: item for item in index["sharedPacks"]}
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(HEADER)
    with COMPETENCIES.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        mapped = [s for s in row["mapped_skills"].split(";") if s]
        own = [s for s in mapped if s in skills and "file" in skills[s]]
        shared = [s for s in mapped if s in skills and "file" not in skills[s]]
        missing = [s for s in mapped if s not in skills]
        reached = sorted({p for s in mapped if s in skills for p in skills[s].get("packs", [])})
        appendices = [p for p in reached if packs[p].get("applicability", {}).get("level") == "APPENDIX" or p.startswith("APX-")]
        regulated = [p for p in reached if packs[p].get("applicability", {}).get("regulated")]
        gated = [p for p in reached if packs[p].get("gate", {}).get("refusePhrases")]
        statuses = sorted(
            {skills[s]["reviewStatus"] for s in mapped if s in skills} | {packs[p]["reviewStatus"] for p in reached}
        )
        state = "NO_ENTRY" if missing else "OWN_TEXT" if own else "PACKS_ONLY"
        writer.writerow(
            [
                row["competency_id"],
                row["name"],
                ";".join(mapped),
                ";".join(own),
                ";".join(shared),
                ";".join(missing),
                ";".join(reached),
                ";".join(appendices),
                ";".join(regulated),
                ";".join(gated),
                ";".join(statuses),
                state,
            ]
        )
    return out.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    text = build()
    if args.write:
        OUTPUT.write_text(text, encoding="utf-8")
        print(f"wrote {OUTPUT.relative_to(ROOT)}")
        return 0
    if not OUTPUT.is_file() or OUTPUT.read_text(encoding="utf-8") != text:
        print("expertise coverage register is stale: run --write", file=sys.stderr)
        return 1
    print("expertise coverage register: current")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
