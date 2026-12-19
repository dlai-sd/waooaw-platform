#!/usr/bin/env python3
"""AI-native coverage proxy v1 and the monthly scorecard. Reads declarations only; it proves nothing about behaviour."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.4 and §6.2 (WC220-R037, R042)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from fractions import Fraction
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
AI_NATIVE_DIR = ROOT / "architecture/reference/ai-native"
DECLARATIONS = ROOT / "src/digital-marketing-agent/contracts/tool-declarations.v1.json"
BASELINE = AI_NATIVE_DIR / "coverage-baseline.v1.json"
SCORECARD = AI_NATIVE_DIR / "scorecard.v1.jsonl"

SCORECARD_SCHEMA = "waooaw.ai-native-scorecard/v1"
SIX_TESTS = ("observe", "infer", "explain", "simulate", "act", "improve")
PROXY_TOOLS = {"observe": "observe.read", "infer": "llm.complete", "improve": "ledger.read"}
FLOOR_TOOLS = {"guard": "policy.check"}
NOT_MEASURED_UNTIL = {
    "explain": "a replay shows the skill's output carries source and a why-fits line",
    "simulate": "the goal calculator is called by a skill in a replay",
    "act": "the planner's trajectory shows the skill chosen by the planner",
}
PROXY_NOTE = "A declared tool is a proxy, not proof of behaviour; it is never mixed with the customer-facing goal range."
_MONTH = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


class ScorecardError(ValueError):
    """The scorecard may only grow by one line per later month."""


def load_declarations(path: Path = DECLARATIONS) -> list[dict[str, Any]]:
    return list(json.loads(path.read_text(encoding="utf-8"))["declarations"])


def load_baseline(path: Path = BASELINE) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def skill_tools(declarations: list[dict[str, Any]]) -> dict[str, set[str]]:
    tools: dict[str, set[str]] = {}
    for declaration in declarations:
        tools.setdefault(declaration["skillId"], set()).update(item["tool"] for item in declaration["tools"])
    return tools


def measure_proxy(declarations: list[dict[str, Any]]) -> dict[str, Any]:
    """Count skills and operations that declare each proxy tool. The floor (policy.check) is reported apart from the six tests."""
    by_skill = skill_tools(declarations)

    def count(tool: str) -> dict[str, Any]:
        return {
            "tool": tool,
            "skills": sum(1 for tools in by_skill.values() if tool in tools),
            "operations": sum(1 for item in declarations if tool in {entry["tool"] for entry in item["tools"]}),
        }

    return {
        "skills": len(by_skill),
        "operations": len(declarations),
        "proxy": {name: count(tool) for name, tool in PROXY_TOOLS.items()},
        "floor": {name: count(tool) for name, tool in FLOOR_TOOLS.items()},
    }


def _entries(block: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {**block["proxy"], **block["floor"]}


def shares(block: dict[str, Any]) -> dict[str, Fraction]:
    """Skills with the tool divided by skills, for each proxy key and the floor. The ratchet compares shares, not counts."""
    total = block["skills"]
    return {name: Fraction(entry["skills"], total) if total else Fraction(0) for name, entry in _entries(block).items()}


def below_baseline(measured: dict[str, Any], baseline: dict[str, Any], exempt: frozenset[str] = frozenset()) -> list[str]:
    """Proxy keys whose share is lower than the recorded baseline, less the keys an exemption row names."""
    now = shares(measured)
    before = shares(baseline)
    return sorted(name for name, share in before.items() if name not in exempt and now.get(name, Fraction(0)) < share)


def baseline_lowered(head: dict[str, Any], base: dict[str, Any], exempt: frozenset[str] = frozenset()) -> list[str]:
    """Baselines only move up: a head baseline file with a lower share than the base file needs an exemption."""
    return below_baseline(head, base, exempt)


def per_skill(declarations: list[dict[str, Any]]) -> dict[str, dict[str, bool]]:
    result: dict[str, dict[str, bool]] = {}
    for skill, tools in sorted(skill_tools(declarations).items()):
        row = {name: tool in tools for name, tool in PROXY_TOOLS.items()}
        row.update({name: tool in tools for name, tool in FLOOR_TOOLS.items()})
        result[skill] = row
    return result


def _share_text(entry: dict[str, Any], total: int) -> float:
    return round(entry["skills"] / total, 4) if total else 0.0


def scorecard_line(month: str, measured_on: str, declarations: list[dict[str, Any]], baseline: dict[str, Any]) -> dict[str, Any]:
    if not _MONTH.match(month):
        raise ScorecardError(f"month must look like 2026-12, got {month!r}")
    measured = measure_proxy(declarations)
    total = measured["skills"]
    tests: dict[str, Any] = {}
    for name in SIX_TESTS:
        if name in PROXY_TOOLS:
            entry = measured["proxy"][name]
            tests[name] = {
                "status": "MEASURED",
                "proxy": {**entry, "share": _share_text(entry, total)},
                "behaviour": {"status": "NO_REPLAY_EVIDENCE_YET"},
            }
        else:
            tests[name] = {"status": "NOT_MEASURED", "proxy": None, "until": NOT_MEASURED_UNTIL[name]}
    return {
        "schema": SCORECARD_SCHEMA,
        "month": month,
        "measuredOn": measured_on,
        "source": str(DECLARATIONS.relative_to(ROOT)),
        "skills": total,
        "operations": measured["operations"],
        "tests": tests,
        "floor": {name: {**entry, "share": _share_text(entry, total)} for name, entry in measured["floor"].items()},
        "baseline": {
            "measuredOn": baseline["measuredOn"],
            "skills": baseline["skills"],
            "proxy": {name: entry["skills"] for name, entry in _entries(baseline).items()},
        },
        "perSkill": per_skill(declarations),
        "note": PROXY_NOTE,
    }


def read_scorecard(path: Path = SCORECARD) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_scorecard(path: Path, line: dict[str, Any]) -> None:
    """Append one line for a month later than every month already recorded; a month is never rewritten."""
    existing = read_scorecard(path)
    if existing and line["month"] <= existing[-1]["month"]:
        raise ScorecardError(f"{line['month']} is not later than the last recorded month {existing[-1]['month']}")
    prefix = path.read_text(encoding="utf-8") if path.is_file() else ""
    if prefix and not prefix.endswith("\n"):
        prefix += "\n"
    path.write_text(prefix + json.dumps(line, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def render(measured: dict[str, Any], baseline: dict[str, Any]) -> str:
    rows = ["test      proxy tool     skills  operations  baseline skills"]
    base = _entries(baseline)
    for name, entry in _entries(measured).items():
        rows.append(
            f"{name:<9} {entry['tool']:<14} {entry['skills']:>3}/{measured['skills']:<3} {entry['operations']:>10}  {base[name]['skills']:>8}"
        )
    rows.append("not measured: " + ", ".join(NOT_MEASURED_UNTIL))
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--declarations", type=Path, default=DECLARATIONS)
    parser.add_argument("--baseline", type=Path, default=BASELINE)
    parser.add_argument("--scorecard", type=Path, default=SCORECARD)
    parser.add_argument("--append", metavar="YYYY-MM", help="append the scorecard line for this month")
    parser.add_argument("--measured-on", default=date.today().isoformat())  # noqa: DTZ011 - the operator's own calendar day
    parser.add_argument("--check", action="store_true", help="exit 1 when a proxy share is below its baseline")
    args = parser.parse_args(argv)
    declarations = load_declarations(args.declarations)
    baseline = load_baseline(args.baseline)
    measured = measure_proxy(declarations)
    print(render(measured, baseline))
    if args.append:
        append_scorecard(args.scorecard, scorecard_line(args.append, args.measured_on, declarations, baseline))
        print(f"scorecard line appended for {args.append}")
    lowered = below_baseline(measured, baseline)
    if lowered:
        print(f"below baseline: {', '.join(lowered)}")
    return 1 if args.check and lowered else 0


if __name__ == "__main__":
    sys.exit(main())
