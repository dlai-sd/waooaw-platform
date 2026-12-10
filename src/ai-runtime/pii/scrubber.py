# Implements: architecture/reference/components/dma-group-d-inference-build-pack.md §4 D6 and D10 (PII scrubbing before dispatch)
# Implements: adr/ADR-065-skill-completion-second-inference-operation-kind.md decision 5
# Constitutional basis: C-063, C-078, C-062
"""Deterministic personal-data scrub of text sent to an external model (C-078).

It replaces what it can recognize with a class marker and returns which classes it replaced. It is a floor, not a promise of
completeness: the two new inference kinds stay disabled until the Founder confirms the scrub, and a failure here refuses the
call (there is no unscrubbed fallback).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Order matters: the most specific patterns first so a card number is not read as a phone number.
_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("EMAIL", re.compile(r"(?i)\b[a-z0-9._%+-]+@[a-z0-9-]+(?:\.[a-z0-9-]+)+\b")),
    ("UPI_ID", re.compile(r"(?i)\b[a-z0-9._-]{2,}@(?:ok[a-z]+|ybl|ibl|axl|paytm|upi|apl|sbi|hdfcbank|icici)\b")),
    ("PAN", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b")),
    ("CARD", re.compile(r"\b(?:[0-9][ -]?){13,19}\b")),
    # Not part of a longer run of digits, so a failed-Luhn card number is not cut into an Aadhaar number and a remainder.
    ("AADHAAR", re.compile(r"(?<![0-9])(?<![0-9][ -])[2-9][0-9]{3}[ -]?[0-9]{4}[ -]?[0-9]{4}(?![0-9])(?![ -][0-9])")),
    ("PHONE", re.compile(r"(?<![\w])(?:\+?91[ -]?)?[6-9][0-9]{4}[ -]?[0-9]{5}(?![\w])")),
    ("IP_ADDRESS", re.compile(r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b")),
)


class ScrubFailedError(RuntimeError):
    """The scrub step could not run; the caller must refuse the call."""


@dataclass(frozen=True)
class ScrubResult:
    text: str
    classes: tuple[str, ...]


def _luhn(digits: str) -> bool:
    total, parity = 0, len(digits) % 2
    for index, char in enumerate(digits):
        value = int(char)
        if index % 2 == parity:
            value *= 2
            value -= 9 if value > 9 else 0
        total += value
    return total % 10 == 0


def scrub(text: str) -> ScrubResult:
    """Replace recognized personal data with ``[CLASS]`` and report the classes replaced."""
    if not isinstance(text, str):
        raise ScrubFailedError("SCRUB_INPUT_INVALID")
    found: list[str] = []
    for name, pattern in _PATTERNS:

        def replace(match: re.Match[str], class_name: str = name) -> str:
            if class_name == "CARD" and not _luhn(re.sub(r"\D", "", match.group(0))):
                return match.group(0)
            found.append(class_name)
            return f"[{class_name}]"

        text = pattern.sub(replace, text)
    return ScrubResult(text, tuple(dict.fromkeys(found)))
