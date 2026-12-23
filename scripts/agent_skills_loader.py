# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""Progressive disclosure of exported Agent Skills: metadata of all skills first, then one body, then one reference file.

Each stage reads only what it needs and records the read, so a test can show that loading the metadata of every skill opened no body and
loading one body opened no reference. Token counts are estimates (one token for four characters), enough to hold the format's budgets:
about 100 tokens of metadata per skill (a hard ceiling is set by the 1024-character description limit) and a body under 5000 tokens
and 500 lines.
"""

from __future__ import annotations

import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import agent_skills_validator as validator

METADATA_TOKEN_TARGET = 100
METADATA_TOKEN_CEILING = math.ceil((validator.NAME_MAX + validator.DESCRIPTION_MAX) / 4)
BODY_TOKEN_BUDGET = 5000
BODY_LINE_BUDGET = validator.BODY_MAX_LINES


class DisclosureError(ValueError):
    """A stage was asked for something outside its budget or outside the skill directory."""


def estimate_tokens(text: str) -> int:
    return math.ceil(len(text) / 4)


@dataclass(frozen=True)
class SkillMetadata:
    name: str
    description: str
    tokens: int


@dataclass
class ProgressiveLoader:
    """Loads one stage at a time from an export directory. `reads` is the ordered log of (stage, path) of every file opened."""

    root: Path
    reads: list[tuple[str, str]] = field(default_factory=list)

    def _open(self, stage: str, path: Path) -> str:
        self.reads.append((stage, str(path.relative_to(self.root))))
        return path.read_text(encoding="utf-8")

    def load_metadata(self) -> list[SkillMetadata]:
        """Stage 1: the name and description of every skill (the frontmatter only is kept)."""
        found: list[SkillMetadata] = []
        for directory in sorted(p for p in self.root.iterdir() if p.is_dir()):
            data, _body = validator.split_frontmatter(self._open("metadata", directory / "SKILL.md"))
            name, description = str(data["name"]), str(data["description"])
            tokens = estimate_tokens(f"{name} {description}")
            if tokens > METADATA_TOKEN_CEILING:
                raise DisclosureError(f"METADATA_OVER_BUDGET:{name}")
            found.append(SkillMetadata(name, description, tokens))
        return found

    def load_body(self, name: str) -> str:
        """Stage 2: the body of one skill, refused when it is over the line or token budget."""
        _data, body = validator.split_frontmatter(self._open("body", self._skill(name) / "SKILL.md"))
        if len(body.rstrip("\n").split("\n")) > BODY_LINE_BUDGET or estimate_tokens(body) > BODY_TOKEN_BUDGET:
            raise DisclosureError(f"BODY_OVER_BUDGET:{name}")
        return body

    def reference_files(self, name: str) -> list[str]:
        """The reference files a skill offers, by relative path (a listing only; no file is opened)."""
        base = self._skill(name) / "references"
        return sorted(str(p.relative_to(self._skill(name))) for p in base.rglob("*") if p.is_file())

    def load_reference(self, name: str, relative: str) -> str:
        """Stage 3: one reference file of one skill; a path outside references/ is refused."""
        base = (self._skill(name) / "references").resolve()
        target = (self._skill(name) / relative).resolve()
        if base not in target.parents or not target.is_file():
            raise DisclosureError(f"REFERENCE_NOT_ALLOWED:{relative}")
        return self._open("reference", target)

    def _skill(self, name: str) -> Path:
        if validator.name_errors(name):
            raise DisclosureError(f"NAME_INVALID:{name}")
        path = self.root / name
        if not path.is_dir():
            raise DisclosureError(f"SKILL_UNKNOWN:{name}")
        return path
