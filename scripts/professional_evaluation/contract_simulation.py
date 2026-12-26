# Implements: work-contracts/WC-228-dma-intelligence-engineering.md (Author Review and simulation of the contract itself)
# Constitutional basis: C-059 (Implementation Traceability)
"""A scripted, deterministic dry run of the WC-228 contract: no model, no network, no spend.

It reads the contract and its requirement ledger and checks what an implementation would depend on: the story count, that every story maps to
exactly one requirement, that dependencies exist and form no cycle, that gate order is consistent, that the spend arithmetic is stated, that every
WC-227 transfer is listed OPEN, that the source policy a story relies on is defined, and that no exclusion contradicts a story.

Run: python -m professional_evaluation.contract_simulation [--write]. The committed result is validation/evidence/wave1/wc228-contract-simulation.json
and a test asserts it equals a fresh run.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "work-contracts/WC-228-dma-intelligence-engineering.md"
RESULT = ROOT / "validation/evidence/wave1/wc228-contract-simulation.json"
EXPECTED_COUNTS = {"A": 13, "B": 8, "C": 7, "D": 5}
STORY_ROW = re.compile(
    r"^\|\s*(?P<id>[ABCD]\d+) (?P<title>[^|]*)\|\s*(?P<req>WC228-R\d{3})\s*\|(?P<accept>[^|]*)\|\s*(?P<needs>[^|]*)\|\s*$",
    re.MULTILINE,
)
RANGE = re.compile(r"([ABCD])(\d+) to ([ABCD])?(\d+)")
SINGLE = re.compile(r"\b([ABCD]\d+)\b")
OPEN_ITEMS = (
    "Publication of candidate layers",
    "D-035",
    "D-023",
    "Owner-memory interface gap",
    "Skill-to-execution linkage",
    "21 unexecuted",
    "AG-1",
    "Token and cost targets",
    "Independent expert validation",
)


def stories(text: str) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {}
    for match in STORY_ROW.finditer(text):
        out[match["id"]] = {
            "requirement": match["req"],
            "acceptance": match["accept"].strip(),
            "needs": needs(match["needs"]),
        }
    return out


def needs(cell: str) -> list[str]:
    found: list[str] = []
    for letter, start, _end_letter, end in RANGE.findall(cell):
        found += [f"{letter}{n}" for n in range(int(start), int(end) + 1)]
    cleaned = RANGE.sub("", cell)
    found += SINGLE.findall(cleaned)
    return list(dict.fromkeys(found))


def has_cycle(graph: dict[str, list[str]]) -> bool:
    state: dict[str, int] = {}

    def visit(node: str) -> bool:
        if state.get(node) == 1:
            return True
        if state.get(node) == 2:
            return False
        state[node] = 1
        if any(visit(dep) for dep in graph.get(node, ()) if dep in graph):
            return True
        state[node] = 2
        return False

    return any(visit(node) for node in graph)


def case(name: str, expected: str, actual: str, passed: bool) -> dict[str, Any]:
    return {"case": name, "expected": expected, "actual": actual, "passed": passed}


def simulate(text: str | None = None) -> dict[str, Any]:
    text = CONTRACT.read_text(encoding="utf-8") if text is None else text
    found = stories(text)
    counts = {letter: sum(1 for key in found if key.startswith(letter)) for letter in "ABCD"}
    cases = [
        case("story counts", str(EXPECTED_COUNTS), str(counts), counts == EXPECTED_COUNTS and len(found) == 33),
    ]
    requirements = [story["requirement"] for story in found.values()]
    cases.append(
        case(
            "one requirement per story",
            "33 distinct",
            f"{len(set(requirements))} distinct",
            len(set(requirements)) == len(requirements) == 33,
        )
    )
    unknown = sorted({dep for story in found.values() for dep in story["needs"] if dep not in found})
    cases.append(case("every dependency is a defined story", "none unknown", str(unknown or "none unknown"), not unknown))
    graph = {key: story["needs"] for key, story in found.items()}
    cases.append(
        case("dependency graph is acyclic", "no cycle", "cycle" if has_cycle(graph) else "no cycle", not has_cycle(graph))
    )
    order = {"A": 0, "B": 1, "C": 1, "D": 2}
    backward = sorted(f"{key}->{dep}" for key, deps in graph.items() for dep in deps if order[dep[0]] > order[key[0]])
    cases.append(case("no story depends on a later increment", "none", str(backward or "none"), not backward))
    empty = sorted(key for key, story in found.items() if len(story["acceptance"]) < 40)
    cases.append(case("every story has a substantive acceptance", "none thin", str(empty or "none thin"), not empty))
    index_ids = set(re.findall(r"^\|\s*(WC228-R\d{3})\s*\|", text, re.MULTILINE))
    obligations = {f"WC228-R{n:03d}" for n in range(34, 49)}
    cases.append(
        case(
            "index holds 33 story, 7 obligation and 8 goal-driven requirements",
            "48",
            str(len(index_ids)),
            len(index_ids) == 48 and obligations <= index_ids,
        )
    )
    cases.append(
        case(
            "spend arithmetic is stated",
            "45 + 135 + 55 + 40 = 275 against 132.03",
            "stated"
            if all(
                token in text
                for token in ("| A | 45 |", "| B | 135 |", "| C | 55 |", "| D | 40 |", "| **Total** | **275** |", "132.03")
            )
            else "missing",
            all(
                token in text
                for token in ("| A | 45 |", "| B | 135 |", "| C | 55 |", "| D | 40 |", "| **Total** | **275** |", "132.03")
            ),
        )
    )
    missing = [
        item
        for item in OPEN_ITEMS
        if item not in text.split("## Transfer of WC-227 obligations", 1)[-1].split("## Canonical Requirement Index", 1)[0]
    ]
    cases.append(case("every WC-227 transfer is listed", "none missing", str(missing or "none missing"), not missing))
    transfers = text.split("## Transfer of WC-227 obligations", 1)[-1].split("## Canonical Requirement Index", 1)[0]
    early = [
        line
        for line in transfers.splitlines()
        if line.startswith("|")
        and "OPEN" not in line
        and "NOT MET" not in line
        and "NOT EVALUATED" not in line
        and "---" not in line
        and "WC-227 item" not in line
    ]
    cases.append(
        case("no transfer is reported complete", "all OPEN, NOT MET or NOT EVALUATED", str(early or "all open"), not early)
    )
    cases.append(
        case(
            "the source policy B2 relies on is defined",
            "a Source policy section",
            "defined" if "## Source policy" in text else "undefined",
            "## Source policy" in text,
        )
    )
    separation = (
        text.split("## Architectural separation", 1)[-1].split("## Expenditure", 1)[0]
        if "## Architectural separation" in text
        else ""
    )
    rules = len(re.findall(r"^\d\. \*\*", separation, re.MULTILINE))
    cases.append(
        case(
            "architectural separation is mandatory, non-compensable and has eight rules",
            "8 rules, non-compensable, R040",
            f"{rules} rules",
            rules == 8 and "cannot be offset" in separation and "WC228-R040" in separation,
        )
    )
    classified = {
        "A1 to A3",
        "A4, A5, A6, A11",
        "A7, A10",
        "A8, A9",
        "A12, A13",
        "B1 to B7",
        "B8, C7",
        "C1 to C4, C6",
        "C5",
        "D1, D3, D4",
        "D2",
        "D5",
    }
    covered = {name for name in classified if f"| {name} |" in separation}
    cases.append(
        case(
            "every story is classified reusable or DMA-specific",
            "all 33 stories in the declared classification",
            f"{len(covered)} of {len(classified)} groups",
            covered == classified,
        )
    )
    enforced = all(
        point in text for point in ("contract Author Review", "simulation", "each increment gate", "final pull request")
    )
    cases.append(case("separation is enforced at all four checkpoints", "stated", "stated" if enforced else "missing", enforced))
    cases.append(
        case(
            "Demo acceptance is pending, not closed",
            "D5 states pending",
            "pending" if "Demo acceptance stays PENDING" in text else "silent",
            "Demo acceptance stays PENDING" in text,
        )
    )
    gate_text = "WC228-R034" in text and "B and C may run in parallel" in text
    cases.append(
        case(
            "internal gates and parallelism are stated", "R034 with parallelism", "stated" if gate_text else "missing", gate_text
        )
    )
    cases.append(
        case(
            "exclusions keep publication and Demo deployment out",
            "stated",
            "stated"
            if "publication of any prompt layer" in text and "Demo deployment or Demo database migration" in text
            else "missing",
            "publication of any prompt layer" in text and "Demo deployment or Demo database migration" in text,
        )
    )
    conformance = (
        re.search(r"Touches a customer touchpoint or an agent skill:\*\*\s*YES", text) is not None
        and len(
            re.findall(
                r"^\|\s*(?:[1-9]|10)\s*\|",
                text.split("## AI-Native Conformance", 1)[-1].split("## Definition", 1)[0],
                re.MULTILINE,
            )
        )
        == 10
    )
    cases.append(case("AI-native conformance has ten rows", "10", "10" if conformance else "incomplete", conformance))
    return {
        "schema": "waooaw.wc228-contract-simulation/v1",
        "contractDigest": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "cases": cases,
        "failed": [item["case"] for item in cases if not item["passed"]],
        "result": "PASS" if all(item["passed"] for item in cases) else "FAIL",
    }


def main(argv: Sequence[str] | None = None) -> int:
    result = simulate()
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if "--write" in (argv if argv is not None else sys.argv[1:]):
        RESULT.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0 if result["result"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
