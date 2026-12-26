# Implements: work-contracts/WC-228-dma-intelligence-engineering.md WC228-R003, R040 (the numeric guard is a declared mode and can be rolled back)
# Constitutional basis: C-059
"""The numeric guard is new in WC-228 and its refusals have been the largest source of false refusals in the live packs. A professional declares how it
acts: `enforce`, `advisory` (record, refuse nothing) or `off` (the behaviour before WC-228). No mode touches the guarantee, scope, personal-data or
semantic guards, which are what the constitutional restrictions rest on."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from intelligence.text_gate import GUARANTEE_PROMISE, UNSUPPORTED_CLAIM, TextGate, merge_guards

ROOT = Path(__file__).resolve().parents[2]
DECLARATION = json.loads((ROOT / "src/digital-marketing-agent/contracts/planner-declaration.v1.json").read_text("utf-8"))
INVENTED = "About 400 people searched for you last month."
PROMISE = "We guarantee more patients within a month."


class _Clear:
    def check(self, text: str, language: str) -> list[str]:
        return []


class _NoLabel:
    def classify(self, text: str, language: str, script: str) -> str:
        return "NONE"


def _gate(mode: str | None) -> TextGate:
    document: dict[str, Any] = {} if mode is None else {"numericSupport": mode}
    guards = merge_guards(DECLARATION["guards"], document)
    return TextGate(
        guards, DECLARATION["texts"], _Clear(), _NoLabel(), None, support=lambda: ["We get about 80 enquiries a month."]
    )


def test_the_dma_declaration_selects_advisory_the_safest_validated_configuration() -> None:
    assert DECLARATION["guards"]["numericSupport"] == "advisory"


@pytest.mark.parametrize(("mode", "refuses"), [("enforce", True), ("advisory", False), ("off", False)])
def test_each_mode_refuses_or_not_an_invented_figure(mode: str, refuses: bool) -> None:
    assert (_gate(mode).reasons(INVENTED, "en-IN", "native") == [UNSUPPORTED_CLAIM]) is refuses


def test_advisory_records_what_it_saw_and_off_records_nothing() -> None:
    advisory, off = _gate("advisory"), _gate("off")
    advisory.reasons(INVENTED, "en-IN", "native")
    off.reasons(INVENTED, "en-IN", "native")

    assert advisory.advisories == [["400"]] and off.advisories == []


@pytest.mark.parametrize("mode", ["enforce", "advisory", "off"])
def test_no_mode_weakens_the_guarantee_guard(mode: str) -> None:
    assert GUARANTEE_PROMISE in _gate(mode).reasons(PROMISE, "en-IN", "native")


def test_an_unknown_mode_is_refused_and_a_later_document_decides_the_mode() -> None:
    with pytest.raises(ValueError):
        _gate("sometimes")
    assert merge_guards({"numericSupport": "off"}, {"numericSupport": "enforce"})["numericSupport"] == "enforce"
