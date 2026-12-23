# Implements: architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md §SD-15
# Constitutional basis: C-059 (Implementation Traceability)
"""WC-225 R040: a portable skill definition names no model provider or model, in its sources or in its export."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import export_agent_skills as exporter  # noqa: E402


@pytest.mark.parametrize(
    "text",
    ["Use OpenAI here", "claude-3 answers", "a GPT-4 prompt", "Gemini 1.5", "llama 3", "Anthropic", "azure openai", "mistral"],
)
def test_the_lint_catches_provider_and_model_names(text: str) -> None:
    assert exporter.provider_hits(text)


@pytest.mark.parametrize("text", ["The owner confirms the plan.", "A model of the weekly calendar.", "Gemstone shop"])
def test_the_lint_leaves_plain_words_alone(text: str) -> None:
    assert exporter.provider_hits(text) == []


def test_the_manifests_tool_declarations_and_domain_packs_name_no_provider() -> None:
    assert exporter.lint_sources(ROOT) == {}


def test_the_export_names_no_provider() -> None:
    assert exporter.output_lint(exporter.build_export(ROOT)) == {}
