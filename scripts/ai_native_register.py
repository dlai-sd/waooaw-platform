#!/usr/bin/env python3
"""The register of delivered capabilities: stale-register and reuse-citation checks, read from the code and never typed from memory."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.3 (WC220-R045)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import argparse
import ast
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
REGISTER = ROOT / "architecture/reference/ai-native/capability-register.v1.yaml"
SCHEMA = "waooaw.capability-register/v1"
KINDS = ("SKILL", "TOOL", "COMPONENT", "POLICY")
STATUSES = ("DELIVERED", "PLANNED")
REQUIRED_FIELDS = ("capabilityId", "kind", "owner", "path", "use")
OUTPUT_SCHEMAS = (
    "architecture/reference/api-specs/schemas/experience-output.v1.schema.json",
    "architecture/reference/api-specs/schemas/experience-output.v1.json",
)
OUTPUT_PREFIX = "COMPONENT.output."


def load_register(path: Path = REGISTER) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def entries(register: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(entry["capabilityId"]): entry for entry in register.get("capabilities", []) if "capabilityId" in entry}


def has_citation(entry: dict[str, Any]) -> bool:
    return bool(str(entry.get("extends") or "").strip() or str(entry.get("whyNothingFits") or "").strip())


def validate_register(register: dict[str, Any], root: Path = ROOT) -> list[str]:
    problems: list[str] = []
    if register.get("schema") != SCHEMA:
        problems.append(f"SCHEMA_WRONG:{register.get('schema')}")
    seen: set[str] = set()
    listed = register.get("capabilities", [])
    known = {str(item.get("capabilityId")) for item in listed}
    for entry in listed:
        capability = str(entry.get("capabilityId"))
        missing = [name for name in REQUIRED_FIELDS if not str(entry.get(name) or "").strip()]
        if missing:
            problems.append(f"FIELD_MISSING:{capability}:{','.join(missing)}")
            continue
        if capability in seen:
            problems.append(f"CAPABILITY_DUPLICATE:{capability}")
        seen.add(capability)
        if entry["kind"] not in KINDS:
            problems.append(f"KIND_INVALID:{capability}:{entry['kind']}")
        elif not capability.startswith(f"{entry['kind']}."):
            problems.append(f"ID_PREFIX_MISMATCH:{capability}")
        status = entry.get("status", "DELIVERED")
        if status not in STATUSES:
            problems.append(f"STATUS_INVALID:{capability}:{status}")
        if status == "DELIVERED" and not (root / str(entry["path"])).exists():
            problems.append(f"PATH_MISSING:{capability}:{entry['path']}")
        if status == "PLANNED" and not has_citation(entry):
            problems.append(f"CITATION_MISSING:{capability}")
        parent = entry.get("extends")
        if parent and str(parent) not in known:
            problems.append(f"EXTENDS_UNKNOWN:{capability}:{parent}")
    for item in register.get("policyIndex", []):
        if not (root / str(item.get("path", ""))).exists():
            problems.append(f"POLICY_INDEX_PATH_MISSING:{item.get('capabilityId')}:{item.get('path')}")
    return problems


def _catalogue_tools(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(isinstance(target, ast.Name) and target.id == "TOOLS" for target in targets) and node.value is not None:
            return sorted(ast.literal_eval(node.value))
    raise ValueError(f"TOOLS not found in {path}")


def find_kind_enum(value: Any) -> list[str] | None:
    if isinstance(value, dict):
        kind = value.get("componentKind")
        if isinstance(kind, dict) and isinstance(kind.get("enum"), list):
            return [str(item) for item in kind["enum"]]
        for item in value.values():
            found = find_kind_enum(item)
            if found:
                return found
    elif isinstance(value, list):
        for item in value:
            found = find_kind_enum(item)
            if found:
                return found
    return None


def output_kinds(root: Path = ROOT) -> list[str]:
    """Output component kinds in the `experience-output.v1` schema, or none while the schema is not yet built."""
    for candidate in OUTPUT_SCHEMAS:
        path = root / candidate
        if path.is_file():
            return sorted(find_kind_enum(json.loads(path.read_text(encoding="utf-8"))) or [])
    return []


def code_capability_ids(register: dict[str, Any], root: Path = ROOT) -> dict[str, str]:
    """Every capability id the code defines, with where it was found. The register must hold all of them."""
    found: dict[str, str] = {}
    declarations = root / "src/digital-marketing-agent/contracts/tool-declarations.v1.json"
    for declaration in json.loads(declarations.read_text(encoding="utf-8"))["declarations"]:
        found[f"SKILL.{declaration['skillId']}"] = str(declarations.relative_to(root))
    catalogue = root / "src/professional-runtime/tool_catalogue.py"
    for tool in _catalogue_tools(catalogue):
        found[f"TOOL.{tool}"] = str(catalogue.relative_to(root))
    for kind in output_kinds(root):
        found[f"{OUTPUT_PREFIX}{kind}"] = "experience-output.v1 schema"
    for item in register.get("policyIndex", []):
        found[str(item["capabilityId"])] = str(item["path"])
    return found


def stale_entries(register: dict[str, Any], root: Path = ROOT) -> list[str]:
    """Capabilities in the code that the register does not list. A stale register fails the pull request that made it so."""
    listed = entries(register)
    return sorted(
        f"{capability} ({source})"
        for capability, source in code_capability_ids(register, root).items()
        if capability not in listed
    )


def uncited_new_entries(base: dict[str, Any], head: dict[str, Any]) -> list[str]:
    """Entries added since the base that neither extend an entry nor say why none fits."""
    before = set(entries(base))
    return sorted(
        capability for capability, entry in entries(head).items() if capability not in before and not has_citation(entry)
    )


def removed_entries(base: dict[str, Any], head: dict[str, Any]) -> list[str]:
    return sorted(set(entries(base)) - set(entries(head)))


def register_at(ref: str, root: Path = ROOT) -> dict[str, Any] | None:
    result = subprocess.run(  # noqa: S603 - a fixed git command with a closed argument list
        ["git", "-c", "safe.directory=*", "show", f"{ref}:{REGISTER.relative_to(ROOT)}"],  # noqa: S607 - git is resolved from the runner's PATH
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    return yaml.safe_load(result.stdout) if result.returncode == 0 else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", type=Path, default=REGISTER)
    parser.add_argument("--base", help="git ref whose register the new entries are compared with, for example origin/main")
    args = parser.parse_args(argv)
    register = load_register(args.register)
    problems = [*validate_register(register), *(f"STALE:{item}" for item in stale_entries(register))]
    if args.base:
        base = register_at(args.base)
        if base is None:
            problems.append(f"BASE_REGISTER_UNAVAILABLE:{args.base}")
        else:
            problems += [f"CITATION_MISSING:{item}" for item in uncited_new_entries(base, register)]
    for problem in problems:
        print(problem)
    print(f"capability register: {len(register.get('capabilities', []))} entries, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
