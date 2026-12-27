# Implements: validation/evidence/wc229/wc229-final-integration-plan.md section 8 (execution methodology and requirement-level traceability)
# Constitutional basis: C-059 (Implementation Traceability)
"""Builds the WC-229 workstream map: every story and every non-story requirement to its primary workstream, contributing workstreams, components, shared
foundations, decisions, acceptance specifications and evidence path. Consolidating stories into workstreams never removes a story: this check fails if any
contract story or ledger requirement is missing, duplicated or unassigned. No model, network, spend or write outside the WC-229 registers.

Run (Docker runner): PYTHONPATH=scripts python -m professional_evaluation.wc229_workstream_map [--write|--check]
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "work-contracts/WC-229-dma-professional-competency-upgrade.md"
LEDGER = ROOT / "work-contracts/WC-229-requirements.yaml"
TRACE = ROOT / "validation/evidence/wc229/registers/csa-acceptance-traceability.csv"
OUT = ROOT / "validation/evidence/wc229/registers/implementation-workstream-map.csv"

WORKSTREAMS = {
    "WS-1": "Foundations and evidence binding (read-only)",
    "WS-2": "Billing, capacity and cost core",
    "WS-3": "Employment and commercial lifecycle",
    "WS-4": "Observation, learning, memory and consent",
    "WS-5": "Capacity planning, conversation and customer experience",
    "WS-6": "Creative production, media and claims",
    "WS-7": "Approval, publication and receipts",
    "WS-8": "Campaign and calendar operations",
    "WS-9": "Professional assets and skill content",
    "WS-10": "Qualification and evaluation",
    "WS-X": "Governance rules (apply to every workstream)",
}
FOUNDATIONS = {
    "SF-1": "Pooled reservation, cost events, period exposure, restore (WBE)",
    "SF-2": "Observation record, metric identity, scheduler collection activity",
    "SF-3": "Erasable payload store, consent state, export",
    "SF-4": "Plan, lifecycle and projection state tables with transition tests",
    "SF-5": "Owner-language rules, essential-intent table, vocabulary linter",
    "SF-6": "Fixtures, Docker harness and evidence folder layout",
}
# story: (primary, contributing, components, foundations, decisions)
M: dict[str, tuple[str, str, str, str, str]] = {
    "P0.1": ("WS-1", "", "DMA", "SF-6", ""),
    "P0.2": ("WS-1", "WS-2", "WBE", "", "WD-39"),
    "P0.3": ("WS-1", "WS-10", "Evaluation", "SF-6", "WD-33"),
    "P0.4": ("WS-1", "", "CE;BP;PR;WBE", "SF-6", "WD-22"),
    "P1.1": ("WS-5", "WS-9", "DMA;PR", "SF-4", "WD-04"),
    "P1.2": ("WS-9", "WS-4", "BP;DMA", "SF-3", ""),
    "P1.3": ("WS-9", "", "PR;DMA", "", ""),
    "P1.4": ("WS-2", "WS-9", "WBE;DMA", "SF-1", "WD-07;WD-14"),
    "P1.5": ("WS-9", "", "DMA", "", ""),
    "P1.6": ("WS-6", "WS-9", "DMA", "", ""),
    "P1.7": ("WS-5", "WS-9", "DMA;PR", "SF-4", "WD-20;WD-30"),
    "P1.8": ("WS-5", "WS-9", "PR;DMA", "SF-4", "WD-30"),
    "P1.9": ("WS-9", "WS-5", "DMA", "SF-5", "WD-28;WD-29"),
    "P2.1": ("WS-8", "WS-5", "BP;DMA", "SF-4", "WD-04"),
    "P2.2": ("WS-6", "WS-9", "DMA;PR", "SF-1", ""),
    "P2.3": ("WS-6", "WS-2", "AIR;PR;DMA", "SF-1", "WD-23;WD-24"),
    "P2.4": ("WS-6", "", "Founder", "", "WD-26"),
    "P2.5": ("WS-6", "WS-9", "DMA", "", ""),
    "P2.6": ("WS-6", "WS-7", "AIR;DMA", "SF-1", "WD-26"),
    "P3.1": ("WS-7", "", "BP", "SF-4", ""),
    "P3.2": ("WS-7", "WS-2", "BP;PR", "SF-1;SF-4", ""),
    "P3.3": ("WS-8", "WS-2", "DMA;BP", "SF-4", ""),
    "P3.4": ("WS-7", "WS-8", "BP", "SF-4", "WD-22"),
    "P3.5": ("WS-8", "", "DMA;BP", "SF-4", ""),
    "P4.1": ("WS-4", "", "PR;BP", "SF-2", "WD-22"),
    "P4.2": ("WS-4", "", "PR;BP", "SF-2", "WD-22"),
    "P4.3": ("WS-4", "WS-5", "DMA;PR", "SF-2", ""),
    "P4.4": ("WS-4", "WS-5", "DMA", "SF-2", ""),
    "P4.5": ("WS-4", "WS-6", "DMA", "SF-2", ""),
    "P4.6": ("WS-4", "WS-9", "PR;BP;DMA", "SF-2;SF-3", "WD-27;WD-05"),
    "P4.7": ("WS-4", "", "PR;BP", "SF-2;SF-3", "WD-22;WD-27"),
    "P5.1": ("WS-9", "WS-6", "DMA", "", "WD-28"),
    "P5.2": ("WS-9", "WS-7", "DMA;BP", "SF-3", "WD-28"),
    "P5.3": ("WS-9", "", "DMA", "", "WD-12"),
    "P5.4": ("WS-9", "WS-2", "DMA", "SF-1", ""),
    "P5.5": ("WS-6", "WS-9", "DMA;PR", "SF-3", "WD-28"),
    "P6.1": ("WS-2", "", "WBE;PR", "SF-1", "WD-13;WD-23"),
    "P6.2": ("WS-2", "WS-5", "WBE;PR", "SF-1", "WD-21"),
    "P6.3": ("WS-10", "", "Evaluation", "SF-6", "WD-31;WD-36"),
    "P6.4": ("WS-3", "", "BP;WBE;DMA", "SF-4", "WD-22"),
    "P6.5": ("WS-4", "WS-3", "PR;BP", "SF-3", "WD-05;WD-06"),
    "P6.6": ("WS-3", "WS-2", "BP;WBE;DMA", "SF-4", "WD-01;WD-02;WD-03;WD-41"),
    "P6.7": ("WS-2", "WS-3", "WBE;PR", "SF-1", "WD-07;WD-08;WD-09"),
    "P6.8": ("WS-2", "WS-3", "WBE;PR", "SF-1", "WD-42;WD-10;WD-11;WD-13"),
    "P6.11": ("WS-2", "WS-3", "WBE;PR", "SF-1", "WD-42;WD-10;WD-11;WD-13"),
    "P6.9": ("WS-5", "WS-3;WS-4", "Web;BP;PR", "SF-5", "WD-18;WD-19"),
    "P6.10": ("WS-10", "", "Evaluation", "SF-6", "WD-31;WD-32"),
}
HEADER = [
    "item",
    "requirement",
    "kind",
    "title",
    "primary_workstream",
    "contributing_workstreams",
    "components",
    "shared_foundations",
    "decisions",
    "acceptance_test_count",
    "acceptance_test_ids_sample",
    "evidence_path",
    "qualification_result",
    "final_disposition",
]


def story_rows() -> list[tuple[str, str, str]]:
    text = CONTRACT.read_text(encoding="utf-8")
    return [
        (m.group(1), m.group(3), m.group(2).strip()) for m in re.finditer(r"^\| (P\d\.\d+) ([^|]*)\| (WC229-R\d+) ", text, re.M)
    ]


def ledger_ids() -> list[str]:
    return re.findall(r"id: (WC229-R\d+)", LEDGER.read_text(encoding="utf-8"))


def tests_by_story() -> dict[str, list[str]]:
    out: dict[str, list[str]] = {}
    with TRACE.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            for s in row["stories"].split(";"):
                out.setdefault(s.strip(), []).append(row["test_id"])
    return out


def build() -> tuple[list[list[str]], list[str]]:
    problems: list[str] = []
    stories = story_rows()
    ids = [s for s, _, _ in stories]
    if len(ids) != len(set(ids)):
        problems.append("duplicate story in contract")
    for s in ids:
        if s not in M:
            problems.append(f"{s} has no workstream")
    for s in M:
        if s not in ids:
            problems.append(f"{s} is mapped but not in the contract")
    tests = tests_by_story()
    rows: list[list[str]] = []
    for s, req, title in stories:
        prim, contrib, comps, sf, dec = M.get(s, ("", "", "", "", ""))
        t = tests.get(s, [])
        rows.append(
            [
                s,
                req,
                "STORY",
                title,
                prim,
                contrib,
                comps,
                sf,
                dec,
                str(len(t)),
                ";".join(t[:3]),
                f"test-results/wc229/{s}/",
                "NOT_RUN",
                "NOT_STARTED",
            ]
        )
    in_stories = {r for _, r, _ in stories}
    for rid in ledger_ids():
        if rid not in in_stories:
            rows.append(
                [
                    rid,
                    rid,
                    "RULE",
                    "Governance requirement that applies to every workstream",
                    "WS-X",
                    "",
                    "",
                    "",
                    "",
                    "0",
                    "",
                    "review gate in the author review",
                    "NOT_APPLICABLE",
                    "NOT_STARTED",
                ]
            )
    reqs = [r[1] for r in rows]
    for rid in ledger_ids():
        if rid not in reqs:
            problems.append(f"{rid} missing from the map")
    if len(rows) != len(ledger_ids()):
        problems.append(f"{len(rows)} rows against {len(ledger_ids())} ledger requirements")
    used = {r[4] for r in rows}
    for w in WORKSTREAMS:
        if w not in used:
            problems.append(f"{w} has no story")
    return rows, problems


def render(rows: list[list[str]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows(rows)
    return buffer.getvalue()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    rows, problems = build()
    if problems:
        print("\n".join(problems))
        return 1
    text = render(rows)
    if args.write:
        OUT.write_text(text, encoding="utf-8")
        counts: dict[str, int] = {}
        for r in rows:
            counts[r[4]] = counts.get(r[4], 0) + 1
        print(f"wrote {len(rows)} rows; per workstream {dict(sorted(counts.items()))}")
        return 0
    if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
        print("STALE")
        return 1
    print(f"current: {len(rows)} rows, every story and requirement assigned once")
    return 0


if __name__ == "__main__":
    sys.exit(main())
