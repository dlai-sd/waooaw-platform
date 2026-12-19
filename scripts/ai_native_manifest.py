#!/usr/bin/env python3
"""The AI-native fitness manifest: every architecture fitness check and the test that enforces it, resolved without running anything."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.1 (WC220-R044)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "architecture/reference/ai-native/fitness-manifest.v1.yaml"
SCHEMA = "waooaw.ai-native-fitness/v1"
STATUSES = ("ACTIVE", "PLANNED")
REQUIRED_FIELDS = ("fitnessId", "rule", "requirements", "statement", "enforcedBy", "story", "status")
_REQUIREMENT = re.compile(r"^WC\d{3}-R\d{3}$")
_FITNESS_ID = re.compile(r"^FIT-[A-Z0-9-]+$")
_TEXT_SUFFIXES = (".cs", ".ts", ".tsx", ".js", ".jsx", ".mjs")


def load_manifest(path: Path = MANIFEST) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def contract_requirement_ids(contract_text: str) -> set[str]:
    return set(re.findall(r"\|\s*(WC\d{3}-R\d{3})\s*\|", contract_text))


def validate_manifest(manifest: dict[str, Any], known_requirements: set[str] | None = None) -> list[str]:
    problems: list[str] = []
    if manifest.get("schema") != SCHEMA:
        problems.append(f"SCHEMA_WRONG:{manifest.get('schema')}")
    seen: set[str] = set()
    for check in manifest.get("checks", []):
        fitness_id = str(check.get("fitnessId"))
        missing = [name for name in REQUIRED_FIELDS if check.get(name) in (None, "", [])]
        if missing:
            problems.append(f"FIELD_MISSING:{fitness_id}:{','.join(missing)}")
            continue
        if not _FITNESS_ID.match(fitness_id):
            problems.append(f"FITNESS_ID_INVALID:{fitness_id}")
        if fitness_id in seen:
            problems.append(f"FITNESS_ID_DUPLICATE:{fitness_id}")
        seen.add(fitness_id)
        if check["status"] not in STATUSES:
            problems.append(f"STATUS_INVALID:{fitness_id}:{check['status']}")
        if check["rule"] not in range(1, 11):
            problems.append(f"RULE_INVALID:{fitness_id}:{check['rule']}")
        for requirement in check["requirements"]:
            if not _REQUIREMENT.match(str(requirement)):
                problems.append(f"REQUIREMENT_INVALID:{fitness_id}:{requirement}")
            elif known_requirements is not None and requirement not in known_requirements:
                problems.append(f"REQUIREMENT_UNKNOWN:{fitness_id}:{requirement}")
    if not manifest.get("checks"):
        problems.append("CHECKS_EMPTY")
    return problems


def resolve_enforced_by(root: Path, enforced_by: str) -> str | None:
    """Return None when `path` or `path::test_name` names an existing test, else the reason it does not."""
    path_text, _, name = enforced_by.partition("::")
    relative = Path(path_text)
    if relative.is_absolute() or ".." in relative.parts:
        return "PATH_OUTSIDE_REPOSITORY"
    path = root / relative
    if not path.is_file():
        return "FILE_MISSING"
    if not name:
        return None
    leaf = name.split("::")[-1]
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".py":
        tree = ast.parse(text)
        names = {node.name for node in ast.walk(tree) if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef)}
        return None if leaf in names else "TEST_MISSING"
    if path.suffix in _TEXT_SUFFIXES:
        return None if leaf in text else "TEST_MISSING"
    return "TEST_NAME_NOT_SUPPORTED_FOR_FILE_TYPE"


def unresolved_active(manifest: dict[str, Any], root: Path = ROOT) -> list[str]:
    found = []
    for check in manifest.get("checks", []):
        if check.get("status") == "ACTIVE":
            reason = resolve_enforced_by(root, str(check["enforcedBy"]))
            if reason:
                found.append(f"{check['fitnessId']}:{reason}:{check['enforcedBy']}")
    return found


def planned_that_now_resolve(manifest: dict[str, Any], root: Path = ROOT) -> list[str]:
    """A PLANNED entry whose test already exists must be flipped to ACTIVE so it is enforced."""
    return [
        str(check["fitnessId"])
        for check in manifest.get("checks", [])
        if check.get("status") == "PLANNED" and resolve_enforced_by(root, str(check["enforcedBy"])) is None
    ]


def planned_open_for_story(manifest: dict[str, Any], closing_story: str) -> list[str]:
    """A story that closes its requirements with an entry of its own still PLANNED fails."""
    return [
        str(check["fitnessId"])
        for check in manifest.get("checks", [])
        if check.get("status") == "PLANNED" and str(check.get("story")) == str(closing_story)
    ]


def uncovered_requirements(manifest: dict[str, Any], story_requirements: set[str]) -> list[str]:
    """Requirements of a story that carry a fitness rule but have no entry in the manifest."""
    covered = {requirement for check in manifest.get("checks", []) for requirement in check.get("requirements", [])}
    return sorted(story_requirements - covered)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    parser.add_argument("--closing-story", help="fail when this story still has a PLANNED entry")
    args = parser.parse_args(argv)
    manifest = load_manifest(args.manifest)
    problems = [*validate_manifest(manifest), *unresolved_active(manifest)]
    problems += [f"PLANNED_NOW_EXISTS:{item}" for item in planned_that_now_resolve(manifest)]
    if args.closing_story:
        problems += [f"PLANNED_OPEN:{item}" for item in planned_open_for_story(manifest, args.closing_story)]
    for problem in problems:
        print(problem)
    print(f"fitness manifest: {len(manifest.get('checks', []))} checks, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
