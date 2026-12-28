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
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from intelligence.text_gate import TextGate, normalise

logger = logging.getLogger("professional_runtime.work_product_checks")

SCHEMA = "waooaw.work-product-checks/v1"
REFUSE, HOLD, NOTE = "REFUSE", "HOLD", "NOTE"
OUTCOMES = (REFUSE, HOLD, NOTE)
CLAIM_NOT_ALLOWED = "CLAIM_NOT_ALLOWED"
_SKIPPED_KEYS = frozenset(
    {"type", "evidence", "evidenceIds", "proposalKey", "sourceRef", "provenance", "observedAt", "id", "ref", "key"}
)
_OPERATORS: dict[str, Callable[[float, float], bool]] = {
    "<=": lambda a, b: a <= b,
    "<": lambda a, b: a < b,
    ">=": lambda a, b: a >= b,
    ">": lambda a, b: a > b,
    "==": lambda a, b: a == b,
}
_CODE = re.compile(r"^[a-z][a-z0-9_]{2,60}$")
_CLAIM_REASONS = ("MISSING", "EXPIRED", "WEAK")
_LOCALISATION_REASONS = ("CONTRADICTS", "UNTRANSLATED", "UNASSESSED")
_LATIN_WORD = re.compile(r"[A-Za-z]{3,}")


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


_FIGURE_PROVENANCE = ("SAID", "OWNER_SAID", "CONFIRMED", "OWNER")


def _field(item: Any, name: str) -> Any:
    return item.get(name) if isinstance(item, Mapping) else getattr(item, name, None)


def _figure(facts: Sequence[Any], key: str, unit: str | None = None) -> float | None:
    """The owner's figure under `key`, or None (unknown). Only what the owner said or confirmed counts, never an inference; the latest statement wins and two
    different figures stated at the same moment are unknown; when a unit is required the figure must carry exactly that unit (a bare number is unknown).
    A figure is held as {"value": n, "unit": u} (the custody form) or, for the older keys, as a bare number."""
    seen: list[tuple[str, float, str | None]] = []
    for item in facts or ():
        if _field(item, "key") != key or str(_field(item, "kind") or "SAID") not in _FIGURE_PROVENANCE:
            continue
        if str(_field(item, "freshness") or "CURRENT") != "CURRENT":
            continue  # a stale figure is no longer what the owner holds true: unknown until they say it again
        raw = _field(item, "value")
        value = _number(raw.get("value")) if isinstance(raw, Mapping) else _number(raw)
        if value is None or value < 0:
            continue
        seen.append(
            (
                str(_field(item, "observedAt") or ""),
                value,
                str(raw.get("unit")) if isinstance(raw, Mapping) and raw.get("unit") else None,
            )
        )
    if not seen:
        return None
    latest = max(stamp for stamp, _, _ in seen)
    current = {(value, found_unit) for stamp, value, found_unit in seen if stamp == latest}
    if len(current) != 1:
        return None
    value, found_unit = next(iter(current))
    if unit is not None and found_unit != unit:
        return None
    return value


def _fact(facts: Sequence[Any], key: str) -> float | None:
    return _figure(facts, key)


def _unit_of(facts: Sequence[Any], key: str) -> str | None:
    units = {
        str(_field(item, "value").get("unit"))
        for item in facts or ()
        if _field(item, "key") == key and isinstance(_field(item, "value"), Mapping) and _field(item, "value").get("unit")
    }
    return next(iter(units)) if len(units) == 1 else None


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


def _primary(language: Any) -> str | None:
    """The primary subtag of a language tag (`hi-IN` and `hi` are Hindi), or None when none was given."""
    if not isinstance(language, str) or not language.strip():
        return None
    return language.strip().replace("_", "-").split("-")[0].lower()


def _body_key(proposal: Mapping[str, Any]) -> str | None:
    """Where a proposal carries its structured content: `payload` (the skill's own form) or `content` (the form the approval path takes)."""
    for key in ("payload", "content"):
        if isinstance(proposal.get(key), Mapping):
            return key
    return None


def _body(proposal: Mapping[str, Any]) -> Mapping[str, Any]:
    key = _body_key(proposal)
    return proposal[key] if key else {}


def _payload_type(proposal: Mapping[str, Any]) -> str | None:
    body = _body(proposal)
    found = body.get("type") or body.get("payloadType") or proposal.get("payloadType")
    return found if isinstance(found, str) else None


class WorkProductChecks:
    def __init__(
        self,
        checks: Sequence[Mapping[str, Any]],
        refused: Callable[[], Sequence[str]] | None = None,
        figures: Mapping[str, Sequence[str]] | None = None,
        unclear: Callable[[], Sequence[str]] | None = None,
        today: Callable[[], date] | None = None,
    ) -> None:
        self._unclear = unclear
        self._today = today or (lambda: datetime.now(timezone.utc).date())
        self._checks = [dict(check) for check in checks if self._valid(check)]
        # A restriction that is not well formed is never dropped quietly (that would be a weaker rule set than the one published): while any is malformed,
        # nothing is registered, and the notes say why.
        self.malformed = len(self._checks) != len(checks)
        self._refused = refused
        # The figures this professional needs from the owner, key -> the units each allows (what an owner point may carry; see owner_points)
        self.figures: dict[str, list[str]] = {key: list(units) for key, units in (figures or {}).items()}

    @staticmethod
    def _valid(check: Mapping[str, Any]) -> bool:
        """A check names its kind, an outcome and a closed code. A restriction is never advisory: only a disclosure (`requiresFact`) may be a NOTE, so a
        refused-claim, arithmetic or field check can only REFUSE or HOLD; a check file that says otherwise loses that check rather than weakening it."""
        return (
            isinstance(check, Mapping)
            and isinstance(check.get("id"), str)
            and check.get("kind")
            in (
                "refusedPhrases",
                "requiresFact",
                "requiresField",
                "arithmetic",
                "unresolvedContext",
                "claimsNeedEvidence",
                "localisation",
            )
            # A localisation check says which of three questions it asks; only the "not assessed" disclosure may be a NOTE, the other two restrict.
            and (
                check.get("kind") != "localisation"
                or (
                    check.get("reason") in _LOCALISATION_REASONS
                    and (check.get("outcome") == NOTE) == (check.get("reason") == "UNASSESSED")
                )
            )
            # A claim check only restricts, and says which of the three gaps it covers.
            and (
                check.get("kind") != "claimsNeedEvidence"
                or (check.get("reason") in _CLAIM_REASONS and check.get("outcome") in (REFUSE, HOLD))
            )
            # A needed fact is either a prerequisite of the work (MANDATORY: missing or unknown holds or refuses) or merely useful (OPTIONAL: disclosed); a
            # file must say which, and an optional one can only disclose, a mandatory one can only restrict.
            and (
                check.get("kind") != "requiresFact"
                or (check.get("necessity") == "OPTIONAL" and check.get("outcome") == NOTE)
                or (check.get("necessity") == "MANDATORY" and check.get("outcome") != NOTE)
            )
            and check.get("outcome") in OUTCOMES
            and (check.get("outcome") != NOTE or check.get("kind") in ("requiresFact", "localisation"))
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
        raw_figures = document.get("figures")
        figures = {
            str(key): [str(unit) for unit in spec.get("units", ()) if isinstance(unit, str)]
            for key, spec in (raw_figures.items() if isinstance(raw_figures, Mapping) else ())
            if isinstance(spec, Mapping)
        }
        return cls(document["checks"], refused, figures)

    def with_refused(
        self, refused: Callable[[], Sequence[str]], unclear: Callable[[], Sequence[str]] | None = None
    ) -> WorkProductChecks:
        clone = WorkProductChecks([], refused, self.figures, unclear, self._today)
        clone._checks = list(self._checks)
        clone.malformed = self.malformed
        return clone

    def _unresolvedContext(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:  # noqa: N802
        """Outward work of the listed proposal kinds waits while the business could be one of several kinds that carry regulated guidance and the owner has not
        said which: the restrictions of every candidate apply meanwhile, but safe work needs the right one, so the owner is asked first."""
        kinds = check.get("proposalKinds")
        if isinstance(kinds, list) and proposal.get("kind") not in kinds:
            return False
        return bool(self._unclear and self._unclear())

    @staticmethod
    def _applies(check: Mapping[str, Any], proposal: Mapping[str, Any]) -> bool:
        wanted = check.get("payloadType")
        if wanted in (None, "*"):
            return True
        return bool(_payload_type(proposal) == wanted)

    @staticmethod
    def _when(check: Mapping[str, Any], proposal: Mapping[str, Any]) -> bool:
        """Optional condition on the proposal's own fields: `{"path": p, "exists": true}` or `{"path": p, "in": [...]}`; a check without one always applies."""
        condition = check.get("when")
        if not isinstance(condition, Mapping):
            return True
        payload: Mapping[str, Any] = _body(proposal)
        value = _path(payload, str(condition.get("path", "")))
        if "in" in condition:
            return value in condition["in"]
        return (value not in (None, "", [], {})) == bool(condition.get("exists", True))

    def evaluate(self, proposal: Mapping[str, Any], facts: Sequence[Any]) -> list[Finding]:
        findings: list[Finding] = []
        for check in self._checks:
            if not self._applies(check, proposal) or not self._when(check, proposal):
                continue
            try:
                hit = getattr(self, f"_{check['kind']}")(check, proposal, facts)
            except Exception:
                logger.warning("work product check %s could not be evaluated", check.get("id"), exc_info=True)
                if check["outcome"] != NOTE:
                    # A restriction that cannot be evaluated is not waved through: the proposal is not registered.
                    findings.append(Finding(str(check["id"]), REFUSE, "check_unavailable"))
                continue
            if hit:
                findings.append(Finding(str(check["id"]), str(check["outcome"]), str(check["code"])))
        return findings

    def _claimsNeedEvidence(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:  # noqa: N802
        """A claim of a kind the check lists (a certification, a right to use something, a result, a comparison) is accepted only with evidence of a basis that
        can support that kind, still in date. `MISSING`: no evidence at all. `EXPIRED`: evidence exists but none is still in date (an unreadable date counts as
        expired). `WEAK`: in-date evidence exists but none has a strong basis for the kind (the owner's word alone does not support a certification or a right).
        The check reads the claim's own fields only; it never decides a claim is true, it decides it is not yet shown to be."""
        payload: Mapping[str, Any] = _body(proposal)
        claims = _path(payload, str(check.get("path", "claims")))
        if not isinstance(claims, list):
            return False
        declared = check.get("strongBasis")
        strong: Mapping[str, Any] = declared if isinstance(declared, Mapping) else {}
        today = self._today()
        for claim in claims:
            if not isinstance(claim, Mapping):
                return True
            kind = str(claim.get("kind", ""))
            if kind not in strong:
                continue
            evidence = [item for item in (claim.get("evidence") or []) if isinstance(item, Mapping)]
            live = [item for item in evidence if self._in_date(item.get("validUntil"), today)]
            reason = (
                "MISSING"
                if not evidence
                else "EXPIRED"
                if not live
                else "WEAK"
                if not any(item.get("basis") in strong[kind] for item in live)
                else None
            )
            if reason == check.get("reason"):
                return True
        return False

    @staticmethod
    def _in_date(valid_until: Any, today: date) -> bool:
        if valid_until in (None, ""):
            return True
        try:
            return date.fromisoformat(str(valid_until)) >= today
        except ValueError:
            return False

    def _localisation(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:
        """Whether wording is in the language it was asked for, from the reasoner's OWN assessment made in the same turn as the draft (no extra inference is asked
        for) cross-checked against the one deterministic signal that exists, the script (the Devanagari share of the letters). CONTRADICTS: the assessment names a
        different language, says the meaning was not preserved, or names a script the text does not have. UNTRANSLATED: the assessment lists untranslated segments or
        calls the text mixed, or the Latin words are a larger share of wording in a native-script language than the check allows. UNASSESSED: a language the check
        names was asked and the draft carries no assessment, which is disclosed, never passed as verified. Script is a signal, not a language detector: it cannot tell
        Hindi from Marathi, so language identity rests on the assessment alone and is a judgement to be qualified, not a fact."""
        from intelligence.reasoning_contract import detect_script

        payload: Mapping[str, Any] = _body(proposal)
        asked = _primary(payload.get("language"))
        languages = [str(item) for item in check.get("languages", ()) if isinstance(item, str)]
        if asked is None or (languages and asked not in languages):
            return False
        wording = [
            text
            for key in check.get("textPaths", ("text", "sentences"))
            for text in _strings(_path(payload, str(key)), str(key))
            if " " in text.strip() or any(ord(char) > 127 and char.isalpha() for char in text)
        ]
        joined = " ".join(wording)
        assessment = payload.get("localisation")
        reason = check.get("reason")
        if reason == "UNASSESSED":
            return not isinstance(assessment, Mapping)
        script = detect_script(joined, f"{asked}-IN") if joined else "native"
        if reason == "CONTRADICTS":
            if not isinstance(assessment, Mapping):
                return False
            detected = _primary(assessment.get("detectedLanguage"))
            return bool(
                (detected is not None and detected not in (asked, "mixed"))
                or assessment.get("meaningPreserved") is False
                or (joined and assessment.get("script") in ("native", "romanised") and assessment.get("script") != script)
            )
        if reason == "UNTRANSLATED":
            if isinstance(assessment, Mapping) and (
                assessment.get("untranslated") or _primary(assessment.get("detectedLanguage")) == "mixed"
            ):
                return True
            tokens = [token.strip(".,;:!?\"'()[]") for token in joined.split()]
            tokens = [token for token in tokens if token]
            native = [token for token in tokens if any(0x0900 <= ord(char) <= 0x097F for char in token)]
            share = sum(1 for token in tokens if _LATIN_WORD.fullmatch(token)) / len(tokens) if tokens else 0.0
            # Latin words among native-script words; wording that is entirely Latin is a romanised draft, which is a different question (the script cross-check).
            return bool(native and share > float(check.get("latinTokenShare", 1.0)))
        return False

    def _requiresField(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:  # noqa: N802
        payload: Mapping[str, Any] = _body(proposal)
        return _path(payload, str(check.get("path", ""))) in (None, "", [], {})

    def _refusedPhrases(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:  # noqa: N802
        own = check.get("phrases")
        listed = [str(item) for item in own] if isinstance(own, list) else []
        terms = [
            term for term in (normalise(str(item)) for item in [*(self._refused() if self._refused else ()), *listed]) if term
        ]
        if not terms:
            return False
        texts = _strings(dict(proposal))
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
        key = str(check.get("fact", ""))
        if check.get("anyUnit"):
            return _figure(facts, key) is None or _unit_of(facts, key) is None
        return _figure(facts, key, check.get("unit")) is None

    @staticmethod
    def _operand(operand: Mapping[str, Any], payload: Mapping[str, Any], facts: Sequence[Any]) -> float | None:
        """One figure of an expression, or None (unknown): a field of the proposal, an owner figure (with the unit the check requires), a constant, or the
        effective price after a discount, which needs the discount's unit from the owner's own figure and is unknown without it."""
        if "path" in operand:
            return _number(_path(payload, str(operand["path"])))
        if "fact" in operand:
            return _figure(facts, str(operand["fact"]), operand.get("unit"))
        if "effectivePrice" in operand:
            spec = operand["effectivePrice"]
            price = WorkProductChecks._operand(spec["price"], payload, facts)
            discount_spec = spec.get("discount")
            if discount_spec is None or _path(payload, str(discount_spec.get("path", ""))) in (None, ""):
                return price  # no discount is offered: the price stands
            discount = WorkProductChecks._operand(discount_spec, payload, facts)
            unit = _unit_of(facts, str(spec.get("unitFact", "")))
            if price is None or discount is None or unit not in ("AMOUNT_INR", "INR", "PERCENT"):
                return None
            return price * (1 - discount / 100) if unit == "PERCENT" else price - discount
        return _number(operand.get("const"))

    def _arithmetic(self, check: Mapping[str, Any], proposal: Mapping[str, Any], facts: Sequence[Any]) -> bool:
        payload: Mapping[str, Any] = _body(proposal)
        total = 0.0
        for sign, operand in check.get("expression", ()):
            value = self._operand(operand, payload, facts)
            if value is None:
                return False  # not evaluable: nothing is guessed, and the matching requiresFact check makes the gap visible
            total += value if sign == "+" else -value
        compare = _OPERATORS[str(check["fails"]["op"])]
        return compare(total, float(check["fails"]["value"]))

    def review(self, proposal: Mapping[str, Any], facts: Sequence[Any]) -> tuple[dict[str, Any] | None, list[str]]:
        """(the proposal to register or None when refused, closed notes). A held or noted proposal is a copy: the original is never edited. One meaning for
        every restriction: REFUSE means the proposal is never registered, so nothing can be approved or executed from it; HOLD means it is registered only with
        `heldForOwner` set in the content the owner approves, and a proposal that cannot carry that flag cannot be held, so it is refused instead of being
        let through with a note."""
        findings = self.evaluate(proposal, facts)
        if self.malformed:
            findings.append(Finding("RESTRICTIONS_FILE", REFUSE, "restrictions_malformed"))
        payload = _body(proposal)
        if any(f.outcome == HOLD for f in findings) and "heldForOwner" not in payload:
            findings = [Finding(f.check_id, REFUSE, "hold_not_expressible") if f.outcome == HOLD else f for f in findings]
        notes = [f"{finding.outcome.lower()}:{finding.check_id}:{finding.code}" for finding in findings]
        if any(finding.outcome == REFUSE for finding in findings):
            return None, notes
        adjusted = copy.deepcopy(dict(proposal))
        key = _body_key(adjusted)
        body = adjusted.get(key) if key else None
        if isinstance(body, dict):
            for finding in findings:
                if finding.outcome == HOLD:
                    body["heldForOwner"] = True
                    if "ready" in body:
                        body["ready"] = False
                if isinstance(body.get("limitations"), list) and finding.code not in body["limitations"]:
                    body["limitations"].append(finding.code)
        return adjusted, notes


__all__ = ["HOLD", "NOTE", "REFUSE", "SCHEMA", "Finding", "WorkProductChecks"]
