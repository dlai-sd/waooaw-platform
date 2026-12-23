# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""In-repo validator for the Agent Skills open format rules, so the export is checked without a network or a third-party tool.

The rules checked (the published format): `name` is 1-64 characters, lower-case letters, digits and single hyphens, no leading or trailing hyphen,
and equals the directory name; `description` is 1-1024 characters; `compatibility` is at most 500 characters; `metadata` is a string-to-string
map; the body is at most 500 lines. This repository also never emits `allowed-tools`, so its presence is an error here.

A `skills-ref` run is optional: when that command is on the path it is run as well, and the report says which validator ran. Structural validity
is not skill competence; it says nothing about how well a skill behaves.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

NAME_MAX = 64
DESCRIPTION_MAX = 1024
COMPATIBILITY_MAX = 500
BODY_MAX_LINES = 500
ALLOWED_KEYS = ("name", "description", "license", "compatibility", "metadata", "allowed-tools")
NAME_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
IN_REPO = "in-repo"
SKILLS_REF = "skills-ref"


class FrontmatterError(ValueError):
    """The SKILL.md frontmatter is not in the form this repository writes and reads."""


def name_errors(name: object) -> list[str]:
    """The rule breaks of a skill name; empty when it is valid."""
    if not isinstance(name, str) or not name:
        return ["NAME_EMPTY"]
    errors: list[str] = []
    if len(name) > NAME_MAX:
        errors.append("NAME_TOO_LONG")
    if name.startswith("-") or name.endswith("-"):
        errors.append("NAME_EDGE_HYPHEN")
    if "--" in name:
        errors.append("NAME_DOUBLE_HYPHEN")
    if not NAME_PATTERN.fullmatch(name) and not errors:
        errors.append("NAME_CHARACTERS")
    return errors


def _scalar(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith('"'):
        try:
            value = json.loads(raw)
        except json.JSONDecodeError as error:
            raise FrontmatterError("FRONTMATTER_BAD_STRING") from error
        if not isinstance(value, str):
            raise FrontmatterError("FRONTMATTER_BAD_STRING")
        return value
    return raw


def split_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """The frontmatter mapping and the body of a SKILL.md. Raises FrontmatterError when the block is missing or malformed."""
    lines = text.split("\n")
    if not lines or lines[0].rstrip() != "---":
        raise FrontmatterError("FRONTMATTER_MISSING")
    try:
        end = next(index for index in range(1, len(lines)) if lines[index].rstrip() == "---")
    except StopIteration as error:
        raise FrontmatterError("FRONTMATTER_UNCLOSED") from error
    data: dict[str, object] = {}
    current: dict[str, str] | None = None
    for line in lines[1:end]:
        if not line.strip():
            continue
        if line.startswith((" ", "\t")):
            if current is None or ":" not in line:
                raise FrontmatterError("FRONTMATTER_BAD_LINE")
            key, _, value = line.strip().partition(":")
            current[key.strip()] = _scalar(value)
            continue
        if ":" not in line:
            raise FrontmatterError("FRONTMATTER_BAD_LINE")
        key, _, value = line.partition(":")
        key = key.strip()
        if key in data:
            raise FrontmatterError("FRONTMATTER_DUPLICATE_KEY")
        if key == "metadata" and not value.strip():
            current = {}
            data[key] = current
        else:
            current = None
            data[key] = _scalar(value)
    return data, "\n".join(lines[end + 1 :])


def check_text(text: str, directory_name: str) -> list[str]:
    """The rule breaks of one SKILL.md given the name of the directory that holds it."""
    try:
        data, body = split_frontmatter(text)
    except FrontmatterError as error:
        return [str(error)]
    errors = [f"KEY_UNKNOWN:{key}" for key in data if key not in ALLOWED_KEYS]
    if "allowed-tools" in data:
        errors.append("ALLOWED_TOOLS_PRESENT")
    name = data.get("name")
    errors.extend(name_errors(name))
    if isinstance(name, str) and name != directory_name:
        errors.append("NAME_DIRECTORY_MISMATCH")
    description = data.get("description")
    if not isinstance(description, str) or not 1 <= len(description) <= DESCRIPTION_MAX:
        errors.append("DESCRIPTION_LENGTH")
    compatibility = data.get("compatibility")
    if compatibility is not None and (not isinstance(compatibility, str) or len(compatibility) > COMPATIBILITY_MAX):
        errors.append("COMPATIBILITY_LENGTH")
    metadata = data.get("metadata")
    if metadata is not None and (
        not isinstance(metadata, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in metadata.items())
    ):
        errors.append("METADATA_NOT_STRING_MAP")
    if len(body.rstrip("\n").split("\n")) > BODY_MAX_LINES:
        errors.append("BODY_TOO_LONG")
    return errors


def check_directory(path: Path) -> list[str]:
    """The rule breaks of one skill directory (a SKILL.md at its top)."""
    skill_file = path / "SKILL.md"
    if not skill_file.is_file():
        return ["SKILL_MD_MISSING"]
    return check_text(skill_file.read_text(encoding="utf-8"), path.name)


def validate_skill_directory(path: Path) -> list[str]:
    """The problems of one skill directory (the in-repo rules, plus `skills-ref` when installed); empty when valid."""
    found = check_directory(Path(path))
    extra = run_skills_ref(Path(path))
    return [*found, *(extra or [])]


@dataclass
class ValidationReport:
    """What ran and what it found. `validator` names the checker(s) that ran; errors are keyed by skill directory name."""

    validator: str = IN_REPO
    checked: int = 0
    errors: dict[str, list[str]] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors


def run_skills_ref(path: Path) -> list[str] | None:
    """Errors from the `skills-ref` command for one skill directory, or None when that command is not installed."""
    command = shutil.which(SKILLS_REF)
    if command is None:
        return None
    # Fixed argv, no shell: the executable is the resolved `skills-ref` and the path is a local skill directory.
    done = subprocess.run(  # noqa: S603
        [command, "validate", str(path)], capture_output=True, text=True, check=False, timeout=60
    )
    return [] if done.returncode == 0 else [f"SKILLS_REF:{(done.stdout + done.stderr).strip()[:200]}"]


def validate_tree(root: Path, names: Sequence[str] | None = None) -> ValidationReport:
    """Validate every skill directory under `root` (or only `names`), adding the `skills-ref` run when it is installed."""
    report = ValidationReport()
    directories = sorted(p for p in root.iterdir() if p.is_dir()) if names is None else [root / n for n in names]
    for directory in directories:
        report.checked += 1
        found = check_directory(directory)
        extra = run_skills_ref(directory)
        if extra is not None:
            report.validator = f"{IN_REPO}+{SKILLS_REF}"
            found = [*found, *extra]
        if found:
            report.errors[directory.name] = found
    return report
