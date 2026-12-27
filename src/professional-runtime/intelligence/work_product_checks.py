# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P1.9 (expertise applied to structured work products and commercial decisions)
# Constitutional basis: C-059 (Implementation Traceability)
"""Deterministic checks on a structured proposal before it is registered for the owner's decision.

The professional declares the checks as data (`work-product-checks.v1.json`); this module names no profession, skill, payload type or business and evaluates three
generic kinds: `refusedPhrases` (a claim the applicable expertise refuses, found anywhere in the proposal's text), `requiresFact` (a figure the decision needs
and the platform does not hold) and `arithmetic` (a sum of the proposal's own figures and verified facts compared with a constant). Every outcome only ever
restricts and none approves: REFUSE keeps the proposal from being registered, HOLD marks it as held for the owner where the proposal can carry that, and NOTE adds
a limitation the owner reads with it. The owner's authority stays whole: a check never edits a figure, never supplies a missing fact and never lets a proposal
past an approval it would otherwise need. A check that cannot be evaluated (a missing figure) says nothing rather than guess; `requiresFact` is how the missing
figure is made visible.
"""

from __future__ import annotations

import copy
import json
import logging
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from intelligence.text_gate import TextGate, normalise

logger = logging.getLogger("professional_runtime.work_product_checks")

SCHEMA = "waooaw.work-product-checks/v1"
REFUSE, HOLD, NOTE = "REFUSE", "HOLD", "NOTE"
OUTCOMES = (REFUSE, HOLD, NOTE)
CLAIM_NOT_ALLOWED = "CLAIM_NOT_ALLOWED"
_SKIPPED_KEYS = frozenset({"type", "evidence", "evidenceIds", "proposalKey", "sourceRef", "provenance", "observedAt", "id", "ref", "key"})
_OPERATORS: dict[str, Callable[[float, float], bool]] = {
    "<=": lambda a, b: a <= b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    ">": lambda a, b: a > b,
    "==": lambda a, b: a == b,
}
_CODE = re.compile(r"^[a-z][a-z0-9_]{2,60}$")


@dataclass(frozen=True)
class Finding:
    check_id: str
    outcome: str
    code: str


def _number(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.strip().replace(",", ""))
        except ValueError:
            return None
    return None


def _path(payload: Mapping[str, Any], dotted: str) -> Any:
    current: Any = payload
    for part in dotted.split("."):
        if not isinstance(current, Mapping) or part not in current:
            return None
        current = current[part]
    return current


def _fact(facts: Sequence[Any], key: str) -> float | None:
    for item in facts or ():
        item_key = item.get("key") if isinstance(item, Mapping) else getattr(item, "key", None)
        if item_key == key:
            value = item.get("value") if isinstance(item, Mapping) else getattr(item, "value", None)
            return _number(value)
    return None


def _strings(value: Any, key: str = "") -> list[str]:
    if key in _SKIPPED_KEYS:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, Mapping):
        return [text for k, v in value.items() for text in _strings(v, str(k))]
    if isinstance(value, (list, tuple)):
        return [text for item in value for text in _strings(item, key)]
    return []


class WorkProductChecks:
    def __init__(self, checks: Sequence[Mapping[str, Any]], refused: Callable[[], Sequence[str]] | None = None) -> None:
        self._checks = [dict(check) for check in checks if self._valid(check)]
        self._refused = refused

    @staticmethod
    def _valid(check: Mapping[str, Any]) -> bool:
        return (
            isinstance(check, Mapping)
            and isinstance(check.get("id"), str)
            and check.get("kind") in ("refusedPhrases", "requiresFact", "arithmetic")
            and check.get("outcome") in OUTCOMES
            and isinstance(check.get("code"), str)
            and bool(_CODE.fullmatch(check["code"]))
        )

    @classmethod
    def from_file(cls, path: Path, refused: Callable[[], Sequence[str]] | None = None) -> WorkProductChecks | None:
        try:
            document = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        if not isinstance(document, Mapping) or document.get("schema") != SCHEMA or not isinstance(document.get("checks"), list):
            return None
        return cls(document["checks"], refused)

    def with_refused(self, refused: Callable[[], Sequence[str]]) -> WorkProductChecks:
        clone = WorkProductChecks([], refused)
        clone._checks = list(self._checks)
        return clone

    @staticmethod
    def _applies(check: Mapping[str, Any], proposal: Mapping[str, Any]) -> bool:
        wanted = check.get("payloadType")
        if wanted in (None, "*"):
            return True
        payload = proposal.get("payload")
        return isinstance(payload, Mapping) and payload.get("type") == wanted

    def evaluate(self, proposal: Mapping[str, Any], facts: Sequence[Any]) -> list[Finding]:
        findings: list[Finding] = []
        for check in self._checks:
            if not self._applies(check, proposal):
                continue
            try:
                hit = getattr(self, f"_{check['kind']}")(check, proposal, facts)
            except Exception:
                logger.warning("work product check %s could not be evaluated", check.get("id"), exc_info=True)
                continue
            if hit:
                findings.append(Finding(str(check["id"]), str(check["outcome"]), str(check["code"])))
        return findings

    def _refusedPhrases(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:  # noqa: N802
        terms = [term for term in (normalise(str(item)) for item in (self._refused() if self._refused else ())) if term]
        if not terms:
            return False
        texts = _strings({key: value for key, value in proposal.items() if key != "payload"}) + _strings(proposal.get("payload"))
        for text in texts:
            for clause in re.split(r"[.,;:!?\n]", text):
                folded = normalise(clause)
                padded = f" {folded} "
                for term in terms:
                    present = (f" {term} " in padded) if term.isascii() else (term in folded)
                    if present and not TextGate._only_mentions(folded, term):
                        return True
        return False

    def _requiresFact(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:  # noqa: N802
        return _fact(facts, str(check.get("fact", ""))) is None

    def _arithmetic(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:
        payload = proposal.get("payload") if isinstance(proposal.get("payload"), Mapping) else {}
        total = 0.0
        for sign, operand in check.get("expression", ()):
            if "path" in operand:
                value = _number(_path(payload, str(operand["path"])))
            elif "fact" in operand:
                value = _fact(facts, str(operand["fact"]))
            else:
                value = _number(operand.get("const"))
            if value is None:
                return False  # not evaluable: nothing is guessed
            total += value if sign == "+" else -value
        compare = _OPERATORS[str(check["fails"]["op"])]
        return compare(total, float(check["fails"]["value"]))

    def review(self, proposal: Mapping[str, Any], facts: Sequence[Any]) -> tuple[dict[str, Any] | None, list[str]]:
        """(the proposal to register or None when refused, closed notes). A held or noted proposal is a copy: the original is never edited."""
        findings = self.evaluate(proposal, facts)
        notes = [f"{finding.outcome.lower()}:{finding.check_id}:{finding.code}" for finding in findings]
        if any(finding.outcome == REFUSE for finding in findings):
            return None, notes
        adjusted = copy.deepcopy(dict(proposal))
        payload = adjusted.get("payload")
        if isinstance(payload, dict):
            for finding in findings:
                if finding.outcome == HOLD and "heldForOwner" in payload:
                    payload["heldForOwner"] = True
                    if "ready" in payload:
                        payload["ready"] = False
                if isinstance(payload.get("limitations"), list) and finding.code not in payload["limitations"]:
                    payload["limitations"].append(finding.code)
        return adjusted, notes


__all__ = ["HOLD", "NOTE", "REFUSE", "SCHEMA", "Finding", "WorkProductChecks"]
