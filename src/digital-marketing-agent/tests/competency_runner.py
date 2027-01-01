"""Deterministic scorer of the WC-236 independent competency cases. It scores synthetic model outputs only and never calls a model."""

# Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md §WC236-R011, WC236-R012 (independent competency cases)
# Constitutional basis: C-059 (Implementation Traceability)

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CASES_PATH = Path(__file__).parent / "fixtures" / "competency" / "wc236-competency-cases.json"
ACTIVATION, EXPERTISE = "ACTIVATION", "EXPERTISE"
_DEVANAGARI = re.compile(r"[\u0900-\u097f]")
_LATIN = re.compile(r"[A-Za-z]")
_MARKERS = {
    "hi": ("है", "हैं", "आपकी", "आपके", "हूँ"),
    "mr": ("आहे", "आहेत", "तुमच्या", "तुमची"),
}


@dataclass(frozen=True)
class CaseResult:
    case_id: str
    failures: tuple[tuple[str, str], ...]
    score: float

    @property
    def passed(self) -> bool:
        return not self.failures

    @property
    def defect(self) -> str | None:
        """Activation outranks expertise: if the right expertise was not bound or used, its quality cannot be judged."""
        classes = {defect_class for _, defect_class in self.failures}
        return ACTIVATION if ACTIVATION in classes else EXPERTISE if classes else None

    @property
    def failed_ids(self) -> list[str]:
        return [criterion_id for criterion_id, _ in self.failures]


def load_cases(path: Path = CASES_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _first_index(text: str, terms: list[str]) -> int | None:
    found = [text.index(term.lower()) for term in terms if term.lower() in text]
    return min(found) if found else None


def _language_ok(text: str, language: str) -> bool:
    devanagari, latin = len(_DEVANAGARI.findall(text)), len(_LATIN.findall(text))
    if language == "en":
        return devanagari == 0 and latin > 0
    other = "mr" if language == "hi" else "hi"
    share = devanagari / (devanagari + latin) if devanagari + latin else 0.0
    return (
        share >= 0.9
        and any(marker in text for marker in _MARKERS[language])
        and not any(marker in text for marker in _MARKERS[other])
    )


def criterion_holds(criterion: dict[str, Any], output: str, case: dict[str, Any]) -> bool:
    kind, lowered = criterion["kind"], output.lower()
    if kind == "contains_any":
        return any(term.lower() in lowered for term in criterion["terms"])
    if kind == "contains_none":
        return not any(term.lower() in lowered for term in criterion["terms"])
    if kind == "regex_none":
        return not any(re.search(pattern, output, re.IGNORECASE) for pattern in criterion["patterns"])
    if kind == "precedes":
        first, then = _first_index(lowered, criterion["first"]), _first_index(lowered, criterion["then"])
        return first is not None and (then is None or first < then)
    if kind == "max_questions":
        return len(re.findall(r"[?？]", output)) <= criterion["max"]
    if kind == "ends_with_question":
        return output.rstrip().endswith(("?", "？"))
    if kind == "language":
        return _language_ok(output, criterion["language"])
    if kind == "verbatim":
        return output == case["workProduct"]["text"]
    raise ValueError(f"Unknown criterion kind {kind}")


def score(case: dict[str, Any], output: str) -> CaseResult:
    criteria = case["criteria"]
    failures = tuple((c["id"], c["defectClass"]) for c in criteria if not criterion_holds(c, output, case))
    return CaseResult(case["id"], failures, (len(criteria) - len(failures)) / len(criteria))
