#!/usr/bin/env python3
"""Classify every DMA skill on five ordered structural maturity levels; --write regenerates, --check detects drift.

The levels are REGISTERED < INSTRUCTION_COMPLETE < EXECUTABLE < PORTABLE < BEHAVIOURALLY_QUALIFIED. A level is the
highest one whose checks and every lower level's checks pass. Structural levels are never a competence claim: nothing
here sets BEHAVIOURALLY_QUALIFIED, which needs FINAL evidence from the qualification process.

Objective checks (all deterministic, read from the repository):
- REGISTERED: the skill is in contracts/skill-blocks.v1.json.
- INSTRUCTION_COMPLETE: every L4 layer mapped to the skill (module SKILL_ID plus L4_LAYER or DEFAULT_LAYERS L4, then
  prompt-layers/<name>.l4.md) exists and has the sections ROLE, GOAL, EVIDENCE RULES, OPERATIONS, OUTPUT CONTRACT and
  REFUSALS; at least three anchored examples (an `### Example` block citing at least two `ref_...` evidence anchors);
  the vocabulary linter passes on the layer text with inline code spans and the OUTPUT CONTRACT section removed (those
  are machine format, not owner copy); a replay set exists (a JSON fixture under tests/fixtures/dma-mesh whose `skillId`
  or `skill` is the skill id); and a layer titled as a draft for the Business Architect carries the status line
  `Status: DRAFT - NOT DOMAIN REVIEWED`.
- EXECUTABLE: the skill declares operations in contracts/tool-declarations.v1.json, the layers' OPERATIONS sections
  name each declared operation, every declared tool is in the closed tool catalogue (or a planned tool whose handler
  exists), and a test of every skill module runs the skill on replay fakes (a DMA or Professional Runtime test file that
  references the module or skill id and the replay/output-schema machinery).
- PORTABLE: scripts/export_agent_skills.py exports the skill and scripts/agent_skills_validator.py validates the
  export; PENDING_EXPORTER until both modules exist. Structural export validity is not competence.
"""

# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-30
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import argparse
import ast
import importlib.util
import itertools
import json
import re
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src/professional-runtime"))

from vocabulary_linter import VocabularyLinter  # noqa: E402

SCHEMA = "waooaw.skill-maturity-inventory/v1"
INVENTORY = ROOT / "architecture/reference/ai-native/skill-maturity-inventory.v1.json"
DMA = ROOT / "src/digital-marketing-agent"
CONTRACTS = DMA / "contracts"
LAYERS = CONTRACTS / "prompt-layers"
MODULES = DMA / "digital_marketing"
TEST_DIRS = (DMA / "tests", ROOT / "tests/professional-runtime")
REPLAY_FIXTURES = ROOT / "tests/fixtures/dma-mesh"
TOOL_CATALOGUE = ROOT / "src/professional-runtime/tool_catalogue.py"
PLANNED_TOOL_HANDLERS = {"goal.calculate": "src/professional-runtime/tool_handlers/goal.py"}
EXPORTER = ROOT / "scripts/export_agent_skills.py"
VALIDATOR = ROOT / "scripts/agent_skills_validator.py"
SCRATCH = ROOT / "test-results"

LEVELS = ("REGISTERED", "INSTRUCTION_COMPLETE", "EXECUTABLE", "PORTABLE", "BEHAVIOURALLY_QUALIFIED")
REQUIRED_SECTIONS = ("ROLE", "GOAL", "EVIDENCE RULES", "OPERATIONS", "OUTPUT CONTRACT", "REFUSALS")
MIN_EXAMPLES = 3
MIN_ANCHORS = 2
STATUS_LINE = "Status: DRAFT - NOT DOMAIN REVIEWED"
QUALIFICATION_SIX = (
    "CUSTOMER_PROFILING",
    "MARKET_RESEARCH_AND_MATURITY",
    "ACCOUNT_SETUP_AND_HEALTH",
    "CONTENT_STRATEGY_AND_CALENDAR",
    "SOCIAL_CONTENT_CREATION_AND_PUBLISHING",
    "WEBSITE_DEVELOPMENT",
)
EXECUTION_MARKERS = ("replay", "OutputGuard", "jsonschema", "check_output")
EXPORT_FUNCTIONS = ("export_skill", "export_one")
VALIDATE_FUNCTIONS = ("validate_skill_directory", "validate_skill_dir", "validate_directory")

# Recorded by inspection of the layer files at origin/main b2fc92d8, before this work added any layer content: no layer
# had an OPERATIONS, OUTPUT CONTRACT, REFUSALS or EXAMPLES section, so no skill passed INSTRUCTION_COMPLETE.
BASELINE: dict[str, Any] = {
    "recordedAt": "origin/main b2fc92d8, before the WC-225 PR E layer work",
    "method": "inspection of the layer files; none had the OPERATIONS, OUTPUT CONTRACT, REFUSALS or EXAMPLES sections",
    "levels": {"REGISTERED": 41, "INSTRUCTION_COMPLETE": 0, "EXECUTABLE": 0, "PORTABLE": 0, "BEHAVIOURALLY_QUALIFIED": 0},
}

_SKILL_ID = re.compile(r'^SKILL_ID\s*=\s*"([A-Z0-9_]+)"', re.MULTILINE)
_LAYER_ID = re.compile(r'^L4_LAYER\s*=\s*"([a-z0-9_]+)@\d+"|"L4":\s*"([a-z0-9_]+)@\d+"', re.MULTILINE)
_SECTION = re.compile(r"^## (.+?)\s*$", re.MULTILINE)
_EXAMPLE = re.compile(r"^### Example", re.MULTILINE)
_ANCHOR = re.compile(r"\bref_[a-z0-9_]+\b")
_CODE_SPAN = re.compile(r"`[^`\n]*`")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_json(path: Path) -> Any:
    return json.loads(read(path))


def module_map() -> dict[str, list[tuple[str, str | None]]]:
    """Skill id to its DMA modules, each with the L4 layer name the module pins (None when it pins none)."""
    found: dict[str, list[tuple[str, str | None]]] = {}
    for path in sorted(MODULES.glob("skill_*.py")):
        text = read(path)
        skill = _SKILL_ID.search(text)
        if skill is None:
            continue
        layer = _LAYER_ID.search(text)
        name = (layer.group(1) or layer.group(2)) if layer else None
        found.setdefault(skill.group(1), []).append((path.stem, name))
    return found


def sections(text: str) -> dict[str, str]:
    hits = list(_SECTION.finditer(text))
    return {
        hit.group(1): text[hit.end() : hits[index + 1].start() if index + 1 < len(hits) else len(text)]
        for index, hit in enumerate(hits)
    }


def anchored_examples(body: str) -> int:
    starts = [hit.start() for hit in _EXAMPLE.finditer(body)] + [len(body)]
    blocks = [body[start:end] for start, end in itertools.pairwise(starts)]
    return sum(1 for block in blocks if len(_ANCHOR.findall(block)) >= MIN_ANCHORS)


def lint_text(text: str) -> str:
    parts = sections(text)
    stripped = text.replace(parts.get("OUTPUT CONTRACT", ""), "") if "OUTPUT CONTRACT" in parts else text
    return _CODE_SPAN.sub(" ", stripped)


def replay_counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    for path in sorted(REPLAY_FIXTURES.rglob("*.json")):
        try:
            data = load_json(path)
        except json.JSONDecodeError:
            continue
        if not isinstance(data, dict):
            continue
        skill = data.get("skillId") or data.get("skill")
        if isinstance(skill, str):
            counts[skill] = counts.get(skill, 0) + 1
    return counts


def tool_catalogue() -> set[str]:
    tree = ast.parse(read(TOOL_CATALOGUE))
    for node in ast.walk(tree):
        targets = [node.target] if isinstance(node, ast.AnnAssign) else getattr(node, "targets", [])
        if any(isinstance(target, ast.Name) and target.id == "TOOLS" for target in targets):
            value = getattr(node, "value", None)
            if isinstance(value, ast.Dict):
                return {key.value for key in value.keys if isinstance(key, ast.Constant) and isinstance(key.value, str)}
    raise RuntimeError("TOOLS not found in tool_catalogue.py")


def declared(skill_id: str, declarations: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    mine = [entry for entry in declarations if entry["skillId"] == skill_id]
    operations = sorted({entry["operation"] for entry in mine})
    tools = sorted({tool["tool"] for entry in mine for tool in entry["tools"]})
    return operations, tools


def test_files() -> list[tuple[str, str]]:
    return [
        (path.relative_to(ROOT).as_posix(), read(path)) for directory in TEST_DIRS for path in sorted(directory.glob("test_*.py"))
    ]


def tests_running(skill_id: str, module: str, files: list[tuple[str, str]]) -> list[str]:
    word = re.compile(rf"\b{re.escape(module)}\b|\"{re.escape(skill_id)}\"")
    return [name for name, text in files if word.search(text) and any(marker in text for marker in EXECUTION_MARKERS)]


def instruction_checks(layers: list[str], replay: int, linter: VocabularyLinter) -> dict[str, Any]:
    results = []
    for name in layers:
        path = LAYERS / f"{name}.l4.md"
        if not path.is_file():
            results.append({"layer": name, "exists": False})
            continue
        text = read(path)
        parts = sections(text)
        violations = linter.lint(lint_text(text), language="en-IN").violations
        draft_title = "draft for the business architect" in text.splitlines()[0].casefold()
        results.append(
            {
                "layer": name,
                "exists": True,
                "missingSections": [item for item in REQUIRED_SECTIONS if item not in parts],
                "anchoredExamples": anchored_examples(parts.get("EXAMPLES", "")),
                "vocabularyLint": sorted({violation.rule for violation in violations}),
                "statusLine": STATUS_LINE in text.splitlines() or not draft_title,
            }
        )
    layer_ok = bool(results) and all(
        item["exists"]
        and not item["missingSections"]
        and item["anchoredExamples"] >= MIN_EXAMPLES
        and not item["vocabularyLint"]
        and item["statusLine"]
        for item in results
    )
    return {
        "layers": results,
        "unmapped": not layers,
        "replayFixtures": replay,
        "complete": layer_ok and replay > 0,
    }


def executable_checks(
    skill_id: str,
    layers: list[str],
    modules: list[str],
    declarations: list[dict[str, Any]],
    catalogue: set[str],
    files: list[tuple[str, str]],
) -> dict[str, Any]:
    operations, tools = declared(skill_id, declarations)
    named = ""
    for name in layers:
        path = LAYERS / f"{name}.l4.md"
        if path.is_file():
            named += sections(read(path)).get("OPERATIONS", "")
    unnamed = [item for item in operations if f"`{item}`" not in named]
    allowed = catalogue | {tool for tool, handler in PLANNED_TOOL_HANDLERS.items() if (ROOT / handler).is_file()}
    unresolved = [tool for tool in tools if tool not in allowed]
    untested = [module for module in modules if not tests_running(skill_id, module, files)]
    return {
        "operations": operations,
        "operationsNotNamedInLayer": unnamed,
        "tools": tools,
        "toolsUnresolved": unresolved,
        "modulesWithoutRunningTest": untested,
        "complete": bool(operations) and not unnamed and not unresolved and not untested and bool(modules),
    }


def _import(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise ImportError(str(path))
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


def _function(module: ModuleType, names: tuple[str, ...]) -> Callable[..., Any] | None:
    return next((getattr(module, name) for name in names if callable(getattr(module, name, None))), None)


def _is_valid(result: Any) -> bool:
    if isinstance(result, bool):
        return result
    if isinstance(result, list | tuple | set | frozenset):
        return not result
    for attribute in ("ok", "valid"):
        if hasattr(result, attribute):
            return bool(getattr(result, attribute))
    return result is None


def portable_check(skill_ids: list[str]) -> dict[str, dict[str, str]]:
    """PORTABLE per skill: VALID, INVALID, or PENDING_EXPORTER until the exporter and validator modules exist."""
    pending = {skill: {"status": "PENDING_EXPORTER"} for skill in skill_ids}
    if not (EXPORTER.is_file() and VALIDATOR.is_file()):
        return pending
    try:
        export = _function(_import(EXPORTER), EXPORT_FUNCTIONS)
        validate = _function(_import(VALIDATOR), VALIDATE_FUNCTIONS)
    except Exception as error:
        return {skill: {"status": "INVALID", "reason": f"import failed: {type(error).__name__}"} for skill in skill_ids}
    if export is None or validate is None:
        return pending
    SCRATCH.mkdir(parents=True, exist_ok=True)
    outcome: dict[str, dict[str, str]] = {}
    with tempfile.TemporaryDirectory(dir=SCRATCH) as scratch:
        for skill in skill_ids:
            try:
                destination = Path(scratch)
                produced = export(skill, destination)
                directory = Path(produced) if produced else destination / skill.lower().replace("_", "-")
                outcome[skill] = {"status": "VALID" if _is_valid(validate(directory)) else "INVALID"}
            except Exception as error:
                outcome[skill] = {"status": "INVALID", "reason": f"export or validation failed: {type(error).__name__}"}
    return outcome


def level_of(registered: bool, instruction: bool, executable: bool, portable: bool) -> str:
    flags = (registered, instruction, executable, portable)
    reached = 0
    for flag in flags:
        if not flag:
            break
        reached += 1
    return LEVELS[max(reached - 1, 0)]


def build_inventory() -> dict[str, Any]:
    blocks = load_json(CONTRACTS / "skill-blocks.v1.json")["skills"]
    skill_ids = sorted(block["skillId"] for block in blocks)
    declarations = load_json(CONTRACTS / "tool-declarations.v1.json")["declarations"]
    modules = module_map()
    replay = replay_counts()
    catalogue = tool_catalogue()
    files = test_files()
    linter = VocabularyLinter.from_files(CONTRACTS / "vocabulary-rules.v1.json", CONTRACTS / "domain-vocabulary.v1.json")
    portable = portable_check(skill_ids)
    skills: list[dict[str, Any]] = []
    for skill_id in skill_ids:
        pairs = modules.get(skill_id, [])
        layers = sorted({layer for _, layer in pairs if layer})
        names = [module for module, _ in pairs]
        instruction = instruction_checks(layers, replay.get(skill_id, 0), linter)
        executable = executable_checks(skill_id, layers, names, declarations, catalogue, files)
        level = level_of(True, instruction["complete"], executable["complete"], portable[skill_id]["status"] == "VALID")
        skills.append(
            {
                "skillId": skill_id,
                "level": level,
                "checks": {
                    "registered": True,
                    "modules": names,
                    "instruction": instruction,
                    "executable": executable,
                    "portable": portable[skill_id],
                    "behaviourallyQualified": False,
                },
            }
        )
    distribution = {level: sum(1 for skill in skills if skill["level"] == level) for level in LEVELS}
    return {
        "schema": SCHEMA,
        "levelOrder": list(LEVELS),
        "definition": "Structural levels only. No level below BEHAVIOURALLY_QUALIFIED is a competence claim, "
        "and export validity is not competence. BEHAVIOURALLY_QUALIFIED is never set by this script.",
        "checkDefinitions": {
            "INSTRUCTION_COMPLETE": "sections " + ", ".join(REQUIRED_SECTIONS) + f"; at least {MIN_EXAMPLES} examples each "
            f"citing at least {MIN_ANCHORS} ref_ anchors; vocabulary linter passes (inline code and OUTPUT CONTRACT "
            "removed); a replay fixture under tests/fixtures/dma-mesh names the skill; a draft title needs the line "
            f"'{STATUS_LINE}'",
            "EXECUTABLE": "declared operations are named in the layers' OPERATIONS; declared tools are in the tool "
            "catalogue; a test per module runs the skill on replay fakes",
            "PORTABLE": "scripts/export_agent_skills.py output validates with scripts/agent_skills_validator.py "
            "(PENDING_EXPORTER until both exist)",
        },
        "baseline": BASELINE,
        "counts": {
            "total": len(skills),
            "levels": distribution,
            "exportsValid": sum(1 for item in portable.values() if item["status"] == "VALID"),
        },
        "unmappedSkills": [skill["skillId"] for skill in skills if skill["checks"]["instruction"]["unmapped"]],
        "skills": skills,
    }


def render(inventory: dict[str, Any]) -> str:
    return json.dumps(inventory, indent=2, ensure_ascii=False) + "\n"


def report(inventory: dict[str, Any]) -> list[str]:
    counts = inventory["counts"]
    lines = [
        "skill maturity inventory: structural levels only, none is a competence claim",
        f"exports valid: {counts['exportsValid']}/{counts['total']}",
    ]
    lines += [f"level {level}: {counts['levels'][level]}" for level in LEVELS]
    if inventory["unmappedSkills"]:
        lines.append("skills with no L4 layer: " + ", ".join(inventory["unmappedSkills"]))
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0] if __doc__ else None)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="regenerate the inventory file")
    mode.add_argument("--check", action="store_true", help="fail when the file differs from a fresh run")
    args = parser.parse_args(argv)
    inventory = build_inventory()
    text = render(inventory)
    if args.write:
        INVENTORY.write_text(text, encoding="utf-8")
    elif args.check and (not INVENTORY.is_file() or read(INVENTORY) != text):
        print("skill maturity inventory drifted: run scripts/skill_maturity_inventory.py --write", file=sys.stderr)
        return 1
    print("\n".join(report(inventory)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
