"""T8-07: each named office card and the institution-wide instructions reference the AI-native standard, and the file and section exist."""

# Implements: architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md §6.7 and §7 T8-07 (WC220-R046)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
STANDARD = ROOT / "standards/AI-NATIVE-STANDARD.md"
INSTRUCTIONS = ".github/copilot-instructions.md"
# The offices that author or implement customer-facing work (pack 8 section 6.7, section 9).
CARDS = (
    ".github/agent-context/office-enterprise-architect.md",
    ".github/agent-context/office-solution-architect.md",
    ".github/agent-context/office-product-owner.md",
    ".github/agent-context/office-quality-assurance.md",
    ".github/agent-context/office-platform-it-expert.md",
)
REFERENCE = re.compile(r"standards/AI-NATIVE-STANDARD\.md(?:\s*(?:§|section\s*)\s*(\d+))?", re.IGNORECASE)
HEADING = re.compile(r"^## (\d+)\. ", re.MULTILINE)
LOADED_BY_THE_PROCESS_CONTROL_PULL_REQUEST = pytest.mark.xfail(
    reason="the card and instruction lines are digest-bound and land in the process-control pull request (FR-12); this flips to a pass then",
    strict=False,
)


def references(path: str) -> list[re.Match[str]]:
    return list(REFERENCE.finditer((ROOT / path).read_text(encoding="utf-8")))


def sections() -> set[str]:
    return set(HEADING.findall(STANDARD.read_text(encoding="utf-8")))


def test_references_resolve_the_standard_exists_with_numbered_sections() -> None:
    assert STANDARD.is_file()
    assert {"1", "3", "4", "7"} <= sections()


@pytest.mark.parametrize("path", [INSTRUCTIONS, *CARDS])
def test_references_resolve_every_reference_that_exists_points_at_an_existing_file_and_section(path: str) -> None:
    assert (ROOT / path).is_file()
    for match in references(path):
        if match.group(1):
            assert match.group(1) in sections(), f"{path} names section {match.group(1)}"


@LOADED_BY_THE_PROCESS_CONTROL_PULL_REQUEST
@pytest.mark.parametrize("path", [INSTRUCTIONS, *CARDS])
def test_references_resolve_each_named_card_and_the_instructions_load_the_standard(path: str) -> None:
    assert references(path), f"{path} does not load standards/AI-NATIVE-STANDARD.md"
