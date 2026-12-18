#!/usr/bin/env python3
"""The AI-native ratchet: five conditions that fail a pull request when it lowers the AI-native baseline. Run it with run_ai_native_ratchet.sh."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.2 (WC220-R042)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src/professional-runtime"))

import ai_native_coverage as coverage  # noqa: E402
import ai_native_register as register_mod  # noqa: E402
from vocabulary_linter import VocabularyLinter, VocabularyRules, is_copy_key  # noqa: E402

RESULT_SCHEMA = "waooaw.ai-native-ratchet-result/v1"
RESULT = ROOT / "test-results/ai-native/ratchet-result.json"
EXEMPTIONS = ROOT / "architecture/reference/ai-native/exemptions.v1.yaml"
TOOL_CATALOGUE = ROOT / "src/professional-runtime/tool_catalogue.py"
DECLARATIONS_PATH = "src/digital-marketing-agent/contracts/tool-declarations.v1.json"
BASELINE_PATH = "architecture/reference/ai-native/coverage-baseline.v1.json"

CONDITIONS = {
    1: "A skill operation declares only tools in the allowed set",
    2: "The coverage proxy is not below its recorded baseline",
    3: "Added customer-facing strings pass the vocabulary linter",
    4: "Output kinds stay in the catalogue and output components have no command element",
    5: "A new skill declares observe, ledger and policy tools or has an exemption",
}
REQUIRED_NEW_SKILL_TOOLS = ("observe.read", "ledger.read", "policy.check")
# A tool outside tool_catalogue.TOOLS is allowed only once its handler exists (goal.calculate, pack 5).
PLANNED_TOOL_HANDLERS = {"goal.calculate": "src/professional-runtime/tool_handlers/goal.py"}
EXEMPTION_FIELDS = ("exemptionId", "rule", "scope", "reason", "recordedBy", "date")

# Where owner-facing strings live. Widen this list when a new catalogue of copy is added.
OWNER_FACING_GLOBS = (
    "web/**/locales/**/*.json",
    "web/**/messages/**/*.json",
    "web/**/copy/**/*.json",
    "src/*/contracts/copy/**/*.json",
    "src/*/copy/**/*.json",
    "tests/fixtures/**/owner-facing/**",
)
OUTPUT_COMPONENT_GLOBS = (
    "web/components/outputs/**/*.tsx",
    "web/components/output-renderer/**/*.tsx",
    "web/components/workspace/outputs/**/*.tsx",
    "web/components/workspace/output-renderer/**/*.tsx",
)
CATALOGUE_GLOBS = ("src/*/contracts/**/*.json", "src/agent-adapters/*/contracts/**/*.json")
CATALOGUE_NAME_PARTS = ("output-catalogue", "manifest")

_MARKERS = ("data-point-target", "data-direct-move")
_TAG = re.compile(r"<(?P<tag>[A-Za-z][\w.]*)(?P<attrs>(?:\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}|\"[^\"]*\"|'[^']*'|[^>\"'{}])*)>")
_HANDLER = re.compile(r"\bon[A-Z]\w*\s*=")
_KEY_VALUE = re.compile(r'^\s*"([^"]+)"\s*:\s*"((?:[^"\\]|\\.)*)"')
_STRING_ONLY = re.compile(r'^\s*"((?:[^"\\]|\\.)*)"\s*,?\s*$')
_LANGUAGE_DIR = re.compile(r"(?:^|[/._-])(hi|mr)(?:[/._-]|$)")


class RatchetUnavailable(RuntimeError):  # noqa: N818 - a domain condition name shared with the ratchet tests
    """The ratchet cannot be evaluated (for example the base is unknown); it fails closed rather than pass."""


@dataclass(frozen=True)
class AddedLine:
    path: str
    text: str


@dataclass
class Inputs:
    declarations: list[dict[str, Any]]
    base_declarations: list[dict[str, Any]]
    allowed_tools: frozenset[str]
    baseline: dict[str, Any]
    base_baseline: dict[str, Any] | None
    exemptions: list[dict[str, Any]]
    added_lines: list[AddedLine] = field(default_factory=list)
    linter_for: Callable[[str], VocabularyLinter | None] = lambda path: None
    catalogue_kinds: dict[str, list[str]] = field(default_factory=dict)
    allowed_kinds: frozenset[str] = frozenset()
    schema_kinds: frozenset[str] = frozenset()
    base_schema_kinds: frozenset[str] = frozenset()
    registered_kinds: frozenset[str] = frozenset()
    component_sources: dict[str, str] = field(default_factory=dict)


@dataclass
class Condition:
    number: int
    name: str
    findings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.findings


def split_exemptions(rows: Iterable[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """An exemption is honoured only when every field is filled and the rule is 1 to 5; the others are reported and ignored."""
    honoured: list[dict[str, Any]] = []
    ignored: list[str] = []
    for row in rows:
        blank = [name for name in EXEMPTION_FIELDS if not str(row.get(name) or "").strip()]
        if blank:
            ignored.append(f"{row.get('exemptionId', '?')}: empty {', '.join(blank)}")
        elif row["rule"] not in CONDITIONS:
            ignored.append(f"{row['exemptionId']}: rule {row['rule']} is not a ratchet condition")
        else:
            honoured.append(row)
    return honoured, ignored


def _scopes(exemptions: list[dict[str, Any]], rule: int) -> frozenset[str]:
    return frozenset(str(row["scope"]) for row in exemptions if row["rule"] == rule)


def tools_in_catalogue(path: Path = TOOL_CATALOGUE) -> frozenset[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(target, ast.Name) and target.id == "TOOLS" for target in targets) and node.value is not None:
            return frozenset(ast.literal_eval(node.value))
    raise RatchetUnavailable(f"TOOLS not found in {path}")


def condition_1(inputs: Inputs, exemptions: list[dict[str, Any]]) -> Condition:
    result = Condition(1, CONDITIONS[1])
    exempt = _scopes(exemptions, 1)
    for declaration in inputs.declarations:
        for entry in declaration["tools"]:
            tool = entry["tool"]
            if tool not in inputs.allowed_tools and tool not in exempt:
                result.findings.append(f"{declaration['skillId']}/{declaration['operation']} declares {tool}")
    return result


def condition_2(inputs: Inputs, exemptions: list[dict[str, Any]]) -> Condition:
    result = Condition(2, CONDITIONS[2])
    exempt = _scopes(exemptions, 2)
    measured = coverage.measure_proxy(inputs.declarations)
    now = coverage.shares(measured)
    before = coverage.shares(inputs.baseline)
    for name in coverage.below_baseline(measured, inputs.baseline, exempt):
        result.findings.append(f"{name} share {now[name]} is below the baseline {before[name]}")
    if inputs.base_baseline is not None:
        previous = coverage.shares(inputs.base_baseline)
        for name in coverage.baseline_lowered(inputs.baseline, inputs.base_baseline, exempt):
            result.findings.append(f"baseline file lowers {name} from {previous[name]} to {before.get(name, 0)}")
    return result


def owner_strings(path: str, line: str) -> list[str]:
    """The owner-facing strings an added line carries. JSON keys and id-like keys are not copy; other files are plain text."""
    if path.endswith(".json"):
        pair = _KEY_VALUE.match(line)
        raw = pair.group(2) if pair and is_copy_key(pair.group(1)) else None
        if pair is None:
            element = _STRING_ONLY.match(line)
            raw = element.group(1) if element else None
        if raw is None:
            return []
        try:
            return [json.loads(f'"{raw}"')]
        except ValueError:
            return [raw]
    return [line.strip()] if line.strip() else []


def language_of(path: str) -> str:
    match = _LANGUAGE_DIR.search(path.lower())
    return {"hi": "hi-IN", "mr": "mr-IN"}.get(match.group(1) if match else "", "en-IN")


def condition_3(inputs: Inputs, exemptions: list[dict[str, Any]]) -> Condition:
    result = Condition(3, CONDITIONS[3])
    exempt = _scopes(exemptions, 3)
    for added in inputs.added_lines:
        if added.path in exempt:
            continue
        linter = inputs.linter_for(added.path)
        if linter is None:
            result.findings.append(f"{added.path}: no vocabulary rules found to lint with")
            break
        for text in owner_strings(added.path, added.text):
            for violation in linter.lint(text, language=language_of(added.path)).violations:
                result.findings.append(f"{added.path}: {violation.rule_id} '{violation.term}' in '{text[:60]}'")
    return result


def command_elements(path: str, text: str) -> list[str]:
    """Static scan of an output component: only a pointing target and a direct-move control may carry a handler or be interactive."""
    found: list[str] = []
    for hit in _TAG.finditer(text):
        tag, attrs = hit.group("tag"), hit.group("attrs")
        marked = any(marker in attrs for marker in _MARKERS)
        if tag == "form" or 'type="submit"' in attrs:
            found.append(f"{path}: form or submit control")
        elif tag == "button" and not marked:
            found.append(f"{path}: button that is not a pointing target")
        elif tag in ("a", "Link") and "workbench:" not in attrs:
            found.append(f"{path}: link other than a workbench: reference")
        elif tag in ("input", "select", "textarea") and not marked and 'type="range"' not in attrs:
            found.append(f"{path}: {tag} control")
        elif _HANDLER.search(attrs) and not marked:
            found.append(f"{path}: handler on <{tag}> that is not a pointing target or direct move")
    return found


def condition_4(inputs: Inputs, exemptions: list[dict[str, Any]]) -> Condition:
    result = Condition(4, CONDITIONS[4])
    exempt = _scopes(exemptions, 4)
    for path, kinds in sorted(inputs.catalogue_kinds.items()):
        for kind in kinds:
            if kind not in inputs.allowed_kinds and kind not in exempt:
                result.findings.append(f"{path}: output kind {kind} is not in the catalogue")
    for kind in sorted(inputs.schema_kinds - inputs.base_schema_kinds - inputs.registered_kinds - exempt):
        result.findings.append(f"experience-output.v1 adds kind {kind} with no capability register entry")
    for path, text in sorted(inputs.component_sources.items()):
        if path not in exempt:
            result.findings.extend(command_elements(path, text))
    return result


def condition_5(inputs: Inputs, exemptions: list[dict[str, Any]]) -> Condition:
    result = Condition(5, CONDITIONS[5])
    exempt = _scopes(exemptions, 5)
    base_skills = set(coverage.skill_tools(inputs.base_declarations))
    for skill, tools in sorted(coverage.skill_tools(inputs.declarations).items()):
        if skill in base_skills or skill in exempt:
            continue
        missing = [tool for tool in REQUIRED_NEW_SKILL_TOOLS if tool not in tools]
        if missing:
            result.findings.append(f"new skill {skill} lacks {', '.join(missing)}")
    return result


def evaluate(inputs: Inputs) -> tuple[list[Condition], list[dict[str, Any]], list[str]]:
    honoured, ignored = split_exemptions(inputs.exemptions)
    steps = (condition_1, condition_2, condition_3, condition_4, condition_5)
    return [step(inputs, honoured) for step in steps], honoured, ignored


def git(args: list[str], root: Path = ROOT) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - a fixed git command with a closed argument list
        ["git", "-c", "safe.directory=*", *args],  # noqa: S607 - git is resolved from the runner's PATH
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )


def git_show(ref: str, path: str, root: Path = ROOT) -> str | None:
    result = git(["show", f"{ref}:{path}"], root)
    return result.stdout if result.returncode == 0 else None


def glob_regex(pattern: str) -> re.Pattern[str]:
    """A path glob where `**/` spans folders and `*` stays inside one."""
    out = ""
    index = 0
    while index < len(pattern):
        if pattern.startswith("**/", index):
            out += "(?:.*/)?"
            index += 3
        elif pattern.startswith("**", index):
            out += ".*"
            index += 2
        elif pattern[index] == "*":
            out += "[^/]*"
            index += 1
        else:
            out += re.escape(pattern[index])
            index += 1
    return re.compile(f"^{out}$")


def added_lines(root: Path, merge_base: str, globs: Iterable[str]) -> list[AddedLine]:
    """Lines added since the merge base in the owner-facing files: committed, uncommitted and untracked."""
    patterns = [glob_regex(pattern) for pattern in globs]

    def wanted(path: str) -> bool:
        return any(pattern.match(path) for pattern in patterns)

    found: list[AddedLine] = []
    current = ""
    for line in git(["diff", "--unified=0", "--no-color", merge_base, "--"], root).stdout.splitlines():
        if line.startswith("+++ "):
            current = line[6:] if line.startswith("+++ b/") else ""
        elif line.startswith("+") and current and wanted(current):
            found.append(AddedLine(current, line[1:]))
    untracked = git(["ls-files", "--others", "--exclude-standard"], root).stdout.splitlines()
    for path in untracked:
        if wanted(path) and (root / path).is_file():
            found.extend(AddedLine(path, text) for text in (root / path).read_text(encoding="utf-8").splitlines())
    return found


def _find_kinds(value: Any) -> list[str]:
    kinds: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "outputCatalogue" and isinstance(item, list):
                kinds.extend(
                    str(entry["componentKind"]) for entry in item if isinstance(entry, dict) and "componentKind" in entry
                )
            else:
                kinds.extend(_find_kinds(item))
    elif isinstance(value, list):
        for item in value:
            kinds.extend(_find_kinds(item))
    return kinds


def catalogue_kinds(root: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for pattern in CATALOGUE_GLOBS:
        for path in sorted(root.glob(pattern)):
            if not any(part in path.name for part in CATALOGUE_NAME_PARTS):
                continue
            kinds = _find_kinds(json.loads(path.read_text(encoding="utf-8")))
            if kinds:
                found[str(path.relative_to(root))] = kinds
    return found


def component_sources(root: Path) -> dict[str, str]:
    sources: dict[str, str] = {}
    for pattern in OUTPUT_COMPONENT_GLOBS:
        for path in sorted(root.glob(pattern)):
            if ".test." not in path.name and "__tests__" not in path.parts:
                sources[str(path.relative_to(root))] = path.read_text(encoding="utf-8")
    return sources


def linter_factory(root: Path) -> Callable[[str], VocabularyLinter | None]:
    """The agent's own rules for a file under its src folder; otherwise every agent's banned terms together."""
    by_agent: dict[str, VocabularyLinter] = {}
    rules_by_agent: dict[str, VocabularyRules] = {}
    for path in sorted(root.glob("src/*/contracts/vocabulary-rules.v1.json")):
        rules = replace(VocabularyRules.from_path(path), reject_unresolved_tokens=False)
        rules_by_agent[path.parts[-3]] = rules
        by_agent[path.parts[-3]] = VocabularyLinter(rules)
    if not rules_by_agent:
        return lambda path: None
    first = next(iter(rules_by_agent.values()))
    seen: dict[str, Any] = {}
    for rules in rules_by_agent.values():
        for banned in rules.banned:
            seen.setdefault(banned.term.casefold(), banned)
    union = VocabularyLinter(replace(first, banned=tuple(seen.values())))

    def pick(path: str) -> VocabularyLinter | None:
        parts = path.split("/")
        if len(parts) > 2 and parts[0] == "src" and parts[1] in by_agent:
            return by_agent[parts[1]]
        return union

    return pick


def build_inputs(root: Path, base_ref: str) -> tuple[Inputs, str, str, bool]:
    base = git(["merge-base", base_ref, "HEAD"], root)
    if base.returncode != 0 or not base.stdout.strip():
        raise RatchetUnavailable(f"BASE_UNRESOLVED: {base_ref} is not known here; fetch it (git fetch origin main) and run again")
    merge_base = base.stdout.strip()
    head = git(["rev-parse", "HEAD"], root).stdout.strip()
    dirty = bool(git(["status", "--porcelain"], root).stdout.strip())
    base_declarations = git_show(merge_base, DECLARATIONS_PATH, root)
    base_baseline = git_show(merge_base, BASELINE_PATH, root)
    exemptions = yaml.safe_load(EXEMPTIONS.read_text(encoding="utf-8")).get("exemptions") or []
    register = register_mod.load_register()
    registered = frozenset(
        capability.removeprefix(register_mod.OUTPUT_PREFIX)
        for capability in register_mod.entries(register)
        if capability.startswith(register_mod.OUTPUT_PREFIX)
    )
    schema_kinds = frozenset(register_mod.output_kinds(root))
    base_schema_kinds: frozenset[str] = frozenset()
    for candidate in register_mod.OUTPUT_SCHEMAS:
        text = git_show(merge_base, candidate, root)
        if text:
            base_schema_kinds = frozenset(register_mod.find_kind_enum(json.loads(text)) or [])
            break
    allowed = frozenset(tools_in_catalogue()) | frozenset(
        tool for tool, handler in PLANNED_TOOL_HANDLERS.items() if (root / handler).is_file()
    )
    inputs = Inputs(
        declarations=coverage.load_declarations(root / DECLARATIONS_PATH),
        base_declarations=json.loads(base_declarations)["declarations"] if base_declarations else [],
        allowed_tools=allowed,
        baseline=coverage.load_baseline(root / BASELINE_PATH),
        base_baseline=json.loads(base_baseline) if base_baseline else None,
        exemptions=exemptions,
        added_lines=added_lines(root, merge_base, OWNER_FACING_GLOBS),
        linter_for=linter_factory(root),
        catalogue_kinds=catalogue_kinds(root),
        allowed_kinds=schema_kinds or registered,
        schema_kinds=schema_kinds,
        base_schema_kinds=base_schema_kinds,
        registered_kinds=registered,
        component_sources=component_sources(root),
    )
    return inputs, head, merge_base, dirty


def result_document(
    conditions: list[Condition],
    honoured: list[dict[str, Any]],
    ignored: list[str],
    head: str,
    merge_base: str,
    base_ref: str,
    dirty: bool,
) -> dict[str, Any]:
    return {
        "schema": RESULT_SCHEMA,
        "head": head,
        "base": merge_base,
        "baseRef": base_ref,
        "dirty": dirty,
        "ok": all(condition.ok for condition in conditions),
        "conditions": [
            {"number": item.number, "name": item.name, "ok": item.ok, "findings": item.findings} for item in conditions
        ],
        "exemptionsHonoured": [row["exemptionId"] for row in honoured],
        "exemptionsIgnored": ignored,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", default="origin/main", help="the base the head is compared with")
    parser.add_argument("--result", type=Path, default=RESULT, help="where ratchet-result.json is written")
    args = parser.parse_args(argv)
    try:
        inputs, head, merge_base, dirty = build_inputs(ROOT, args.base)
    except RatchetUnavailable as error:
        print(f"ratchet cannot be evaluated: {error}")
        return 2
    conditions, honoured, ignored = evaluate(inputs)
    print(f"AI-native ratchet at {head}{' (uncommitted changes included)' if dirty else ''} against {args.base}")
    for item in conditions:
        print(f"  {item.number}  {'PASS' if item.ok else 'FAIL'}  {item.name}")
        for finding in item.findings:
            print(f"        - {finding}")
    for note in ignored:
        print(f"  exemption ignored: {note}")
    document = result_document(conditions, honoured, ignored, head, merge_base, args.base, dirty)
    args.result.parent.mkdir(parents=True, exist_ok=True)
    args.result.write_text(json.dumps(document, indent=2) + "\n", encoding="utf-8")
    return 0 if document["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
