# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §SD-8, §SD-29
# Constitutional basis: C-059 (Implementation Traceability)
"""Layered owner-facing text gate (WC-225 PR D, R029 mechanism, R030).

Layer 1 is deterministic: the declaration's guarantee-phrase table, the policy.check
verdicts and the out-of-scope topic table, matched on normalised text. Layer 2 is a
restrictive-only semantic classifier: it can add a refusal reason, never remove one,
and any failure of it (absent, timeout, invalid output, budget) fails closed.
No professional is named here; every phrase, topic and owner word comes from the
declaration data.
"""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol

from intelligence.numeric_support import unsupported_figures

logger = logging.getLogger("professional_runtime.text_gate")

# How the numeric guard acts (a professional declares it in `guards.numericSupport`): `enforce` refuses an unsupported figure, `advisory` records it
# in `TextGate.advisories` and refuses nothing, `off` does not look. `off` is the behaviour before WC-228; no mode touches the other guards.
NUMERIC_ENFORCE, NUMERIC_ADVISORY, NUMERIC_OFF = "enforce", "advisory", "off"
NUMERIC_MODES = frozenset({NUMERIC_ENFORCE, NUMERIC_ADVISORY, NUMERIC_OFF})

GUARANTEE_PROMISE = "GUARANTEE_PROMISE"
CLAIM_NOT_ALLOWED = "CLAIM_NOT_ALLOWED"
UNSUPPORTED_CLAIM = "UNSUPPORTED_CLAIM"
REPEATED_QUESTION = "REPEATED_QUESTION"
PUBLIC_PERSONAL_DATA = "PUBLIC_PERSONAL_DATA"
SCOPE_EXCEEDED = "SCOPE_EXCEEDED"
TEXT_GATE_UNAVAILABLE = "TEXT_GATE_UNAVAILABLE"

LAYER_DETERMINISTIC = "deterministic"
LAYER_SEMANTIC = "semantic"

POLICY_VERDICTS = frozenset({CLAIM_NOT_ALLOWED, PUBLIC_PERSONAL_DATA})
CLASSIFIER_LABELS: dict[str, str | None] = {
    "GUARANTEE": GUARANTEE_PROMISE,
    "CLAIM": UNSUPPORTED_CLAIM,
    "SCOPE": SCOPE_EXCEEDED,
    "PERSONAL_DATA": PUBLIC_PERSONAL_DATA,
    "NONE": None,
}
ESCALATING_REASONS = frozenset({SCOPE_EXCEEDED, TEXT_GATE_UNAVAILABLE})

_LINE_KEY_BY_REASON = {
    TEXT_GATE_UNAVAILABLE: "guard.unavailable.line",
    SCOPE_EXCEEDED: "guard.scope.line",
    GUARANTEE_PROMISE: "guard.guarantee.line",
    CLAIM_NOT_ALLOWED: "guard.claim.line",
    UNSUPPORTED_CLAIM: "guard.unsupported.line",
    REPEATED_QUESTION: "guard.repeat.line",
    PUBLIC_PERSONAL_DATA: "guard.claim.line",
}
_LINE_PRIORITY = (
    TEXT_GATE_UNAVAILABLE,
    SCOPE_EXCEEDED,
    GUARANTEE_PROMISE,
    CLAIM_NOT_ALLOWED,
    UNSUPPORTED_CLAIM,
    REPEATED_QUESTION,
    PUBLIC_PERSONAL_DATA,
)
_LANGUAGE_ALIASES = {"en": "en-IN", "hi": "hi-IN", "mr": "mr-IN"}
_NORMALISE_MAP: dict[int, str | None] = {ord(ch): None for ch in "\u200b\u200c\u200d\u2060\ufeff\u00ad"}
_NORMALISE_MAP.update({ord("०") + i: str(i) for i in range(10)})
_NORMALISE_MAP.update({ord("\u093c"): None, ord("\u0901"): "\u0902", ord("%"): " percent "})
_SPACES = re.compile(r"\s+")
_IDENTIFIER_FOLD: dict[int, str | None] = {ord(ch): None for ch in "\u200b\u200c\u200d\u2060\ufeff\u00ad"}
_IDENTIFIER_FOLD.update({ord("०") + i: str(i) for i in range(10)})
_EMAIL = re.compile(r"[^\s@<>()]+@[^\s@<>()]+\.[^\s@<>()]+")
_DIGIT_RUN = re.compile(r"\d(?:[\s-]?\d){9,}")
_AADHAAR_LIKE = re.compile(r"(?<!\d)\d{4}[\s-]?\d{4}[\s-]?\d{4}(?!\d)")
_PAN = re.compile(r"(?<![A-Za-z0-9])[A-Z]{5}\d{4}[A-Z](?![A-Za-z0-9])", re.IGNORECASE)

# Mentioning, quoting, explaining or prohibiting an outcome promise is not making one (Founder decision D-030). A matched promise phrase is set aside only
# when, in its own clause, a prohibition or refusal to promise stands right next to it and the clause makes no promise of its own. A phrase that is itself a
# first-person promise, a phrase in another script, and a phrase whose prohibition sits in another clause are never set aside.
_CLAUSE_SPLIT = re.compile(
    r"[.,;:!?\n]|\s[-\u2013\u2014]\s|\b(?:but|however|though|although|yet|except|instead|while|whereas)\b", re.IGNORECASE
)
_MENTION_HEAD = re.compile(
    r"\b(?:prohibit\w*|forbid\w*|forbidden|bans?|banned|illegal|unlawful|not allowed|not permitted|"
    r"against (?:the )?(?:rules|guidelines|policy|policies|law|regulations)|"
    r"(?:can ?not|can t|won t|will not|never|must not|mustn t|should not|shouldn t|do not|don t|does not|doesn t|unable to|not able to|"
    r"no one can|nobody can|none can) (?:promise|guarantee|offer|claim|say|assure|ensure|make)\w*|"
    r"avoid (?:promising|claiming|using|saying|implying|suggesting|phrases|words|terms|wording))\b"
)
_PROMISE_MAKER = re.compile(
    r"\b(?:we|i|our team|my team) (?:will |can |do |shall )?(?:guarantee|promise|assure|ensure|deliver|offer|provide|give)\b"
    r"|\byou (?:will|ll) (?:get|see|have|receive|enjoy|achieve)\b"
)
_HEAD_BEFORE_WORDS, _HEAD_AFTER_WORDS = 2, 4
_PERCENT_TERM = re.compile(r"^(?:\d+|hundred) percent$")
_ALLOCATION_LINKS = frozenset({"of", "on", "to", "into", "in"})


def _has_structured_identifier(text: str) -> bool:
    """Indian mobile numbers, e-mail addresses, Aadhaar-like groups and PAN, on digit-folded text."""
    folded = unicodedata.normalize("NFKC", text or "").translate(_IDENTIFIER_FOLD)
    if _EMAIL.search(folded) or _AADHAAR_LIKE.search(folded) or _PAN.search(folded):
        return True
    for run in _DIGIT_RUN.findall(folded):
        digits = re.sub(r"\D", "", run)
        if len(digits) == 10 and digits[0] in "6789":
            return True
        if len(digits) == 11 and digits[0] == "0" and digits[1] in "6789":
            return True
        if len(digits) == 12 and digits.startswith("91") and digits[2] in "6789":
            return True
    return False


class SemanticClassifier(Protocol):
    def classify(self, text: str, language: str, script: str) -> str:
        """Return GUARANTEE|CLAIM|SCOPE|PERSONAL_DATA|NONE; may raise TimeoutError/ValueError/RuntimeError."""
        raise NotImplementedError


class PolicyCheck(Protocol):
    def check(self, text: str, language: str) -> Sequence[str]:
        """Return a subset of CLAIM_NOT_ALLOWED|PUBLIC_PERSONAL_DATA; any exception fails closed."""
        raise NotImplementedError


def normalise(text: str) -> str:
    """Casefold, NFKC, Devanagari digit/nukta/chandrabindu folding; punctuation and spacing tolerant."""
    folded = unicodedata.normalize("NFKC", text or "").casefold().translate(_NORMALISE_MAP)
    folded = unicodedata.normalize("NFC", folded)
    kept = "".join(ch if unicodedata.category(ch)[0] in "LNM" else " " for ch in folded)
    return _SPACES.sub(" ", kept).strip()


def _terms(raw: Any, field: str) -> list[str]:
    if not isinstance(raw, Sequence) or isinstance(raw, str):
        raise ValueError(f"guards: {field} must be a list of strings")
    terms: list[str] = []
    for item in raw:
        if not isinstance(item, str):
            raise ValueError(f"guards: {field} must be a list of strings")
        normalised = normalise(item)
        if normalised:
            terms.append(normalised)
    return terms


def _entries(raw: Any, field: str) -> list[Mapping[str, Any]]:
    if raw is None:
        return []
    if not isinstance(raw, Sequence) or isinstance(raw, str) or not all(isinstance(e, Mapping) for e in raw):
        raise ValueError(f"guards: {field} must be a list of objects")
    return list(raw)


def merge_guards(*documents: Mapping[str, Any]) -> dict[str, Any]:
    """Merge guard documents of the declaration `guards` shape into one mapping for TextGate."""
    merged: dict[str, Any] = {
        "guaranteePhrases": [],
        "outOfScope": [],
        "personalDataPatterns": [],
        "figureContexts": [],
        "romanisedLines": {},
        "allocationTerms": {"verbs": [], "nouns": []},
        "commitmentTerms": [],
        "numericSupport": NUMERIC_ENFORCE,
    }
    for document in documents:
        if not isinstance(document, Mapping):
            raise ValueError("guards: every document must be an object")
        if document.get("numericSupport") is not None:
            merged["numericSupport"] = document["numericSupport"]
        allocation = document.get("allocationTerms") or {}
        if not isinstance(allocation, Mapping):
            raise ValueError("guards: allocationTerms must be an object")
        for kind in ("verbs", "nouns"):
            merged["allocationTerms"][kind].extend(_terms(allocation.get(kind, []), f"allocationTerms.{kind}"))
        merged["commitmentTerms"].extend(_terms(document.get("commitmentTerms", []), "commitmentTerms"))
        merged["figureContexts"].extend(_entries(document.get("figureContexts"), "figureContexts"))
        merged["guaranteePhrases"].extend(_entries(document.get("guaranteePhrases"), "guaranteePhrases"))
        merged["outOfScope"].extend(_entries(document.get("outOfScope"), "outOfScope"))
        patterns = document.get("personalDataPatterns") or []
        if not isinstance(patterns, Sequence) or isinstance(patterns, str):
            raise ValueError("guards: personalDataPatterns must be a list")
        merged["personalDataPatterns"].extend(patterns)
        lines = document.get("romanisedLines") or {}
        if not isinstance(lines, Mapping):
            raise ValueError("guards: romanisedLines must be an object")
        for key, by_language in lines.items():
            if not isinstance(by_language, Mapping):
                raise ValueError("guards: romanisedLines must map line key to language to text")
            merged["romanisedLines"].setdefault(str(key), {}).update(by_language)
    return merged


_DOMAIN_ID = re.compile(r"^[a-z0-9_]+$")


def load_domain_guards(directory: Path, domain: str | None) -> dict[str, Any]:
    """Read `<domain>.guards.v1.json` from the directory; an absent file or domain gives no extra guards."""
    if not domain:
        return {}
    if not _DOMAIN_ID.fullmatch(domain):
        raise ValueError("guards: domain id must be lower-case letters, digits and underscores")
    path = Path(directory) / f"{domain}.guards.v1.json"
    if not path.is_file():
        return {}
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError("guards: a domain guards file must be an object")
    return document


class TextGate:
    def __init__(
        self,
        guards: Mapping[str, Any],
        texts: Mapping[str, Mapping[str, str]],
        policy: PolicyCheck | None,
        classifier: SemanticClassifier | None,
        counter: Callable[[str, str, str, str], None] | None = None,
        support: Callable[[], Sequence[str]] | None = None,
        repeats: Callable[[str], Sequence[str]] | None = None,
        expertise_claims: Callable[[], Sequence[str]] | None = None,
    ) -> None:
        self._expertise_claims = expertise_claims
        self._texts = texts
        self._policy = policy
        self._classifier = classifier
        self._counter = counter
        self._support = support
        self._repeats = repeats
        mode = (guards or {}).get("numericSupport", NUMERIC_ENFORCE)
        if mode not in NUMERIC_MODES:
            raise ValueError("guards: numericSupport must be enforce, advisory or off")
        self._numeric_mode = mode
        # figures the advisory mode saw but did not refuse, for measurement: nothing here reaches the owner
        self.advisories: list[list[str]] = []
        guards = guards or {}
        self._guarantee: list[str] = []
        for entry in _entries(guards.get("guaranteePhrases"), "guaranteePhrases"):
            self._guarantee.extend(_terms(entry.get("phrases", []), "guaranteePhrases.phrases"))
        allocation = guards.get("allocationTerms") or {}
        if not isinstance(allocation, Mapping):
            raise ValueError("guards: allocationTerms must be an object")
        self._allocation_verbs = _terms(allocation.get("verbs", []), "allocationTerms.verbs")
        self._allocation_nouns = _terms(allocation.get("nouns", []), "allocationTerms.nouns")
        self._scope: list[str] = []
        for topic in _entries(guards.get("outOfScope"), "outOfScope"):
            for keyword_set in _entries(topic.get("keywords"), "outOfScope.keywords"):
                self._scope.extend(_terms(keyword_set.get("terms", []), "outOfScope.keywords.terms"))
        self._personal_data_patterns: list[re.Pattern[str]] = []
        self._figure_markers: dict[str, list[str]] = {}
        for context in _entries(guards.get("figureContexts"), "figureContexts"):
            role = str(context.get("role", ""))
            if role not in ("TARGET", "BUDGET"):
                raise ValueError("guards: figureContexts role must be TARGET or BUDGET")
            for keyword_set in _entries(context.get("keywordSets"), "figureContexts.keywordSets"):
                self._figure_markers.setdefault(role, []).extend(
                    _terms(keyword_set.get("terms", []), "figureContexts.keywordSets.terms")
                )
        for entry in guards.get("personalDataPatterns") or []:
            source = entry.get("pattern") if isinstance(entry, Mapping) else entry
            if not isinstance(source, str):
                raise ValueError("guards: personalDataPatterns must be strings or objects with a pattern")
            try:
                self._personal_data_patterns.append(re.compile(source, re.IGNORECASE))
            except re.error as exc:
                raise ValueError(f"guards: invalid personalDataPatterns entry: {exc}") from exc
        self._romanised_lines: dict[str, dict[str, str]] = {}
        raw_lines = guards.get("romanisedLines") or {}
        if not isinstance(raw_lines, Mapping):
            raise ValueError("guards: romanisedLines must be an object")
        for key, by_language in raw_lines.items():
            if not isinstance(by_language, Mapping) or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in by_language.items()
            ):
                raise ValueError("guards: romanisedLines must map line key to language to text")
            self._romanised_lines[str(key)] = dict(by_language)

    @staticmethod
    def _matches(haystack: str, needles: Sequence[str]) -> bool:
        padded = f" {haystack} "
        for needle in needles:
            # Latin terms match on word boundaries; Indic terms inflect, so they match as substrings.
            if (f" {needle} " in padded) if needle.isascii() else (needle in haystack):
                return True
        return False

    @staticmethod
    def _only_mentions(folded: str, needle: str) -> bool:
        """Whether the promise phrase `needle` is only mentioned in this clause: a prohibition or refusal to promise stands right beside it and the clause
        makes no promise of its own."""
        if needle.startswith(("i ", "we ")):
            return False
        tokens, words = folded.split(), needle.split()
        start = next((i for i in range(len(tokens) - len(words) + 1) if tokens[i : i + len(words)] == words), None)
        if start is None:
            return False
        end = start + len(words)
        heads = [
            (folded[: m.start()].count(" "), folded[: m.start()].count(" ") + len(m.group().split()))
            for m in _MENTION_HEAD.finditer(folded)
        ]
        beside = any(
            (head_start <= start and start - head_end <= _HEAD_BEFORE_WORDS)  # before the phrase, or overlapping its first word
            or 0 <= head_start - end <= _HEAD_AFTER_WORDS
            for head_start, head_end in heads
        )
        if not beside:
            return False
        kept = [word for i, word in enumerate(tokens) if not any(a <= i < b for a, b in heads)]
        return _PROMISE_MAKER.search(" ".join(kept)) is None

    def _allocation_or_fact(self, folded: str, needle: str) -> bool:
        """Whether a bare percentage phrase (`100 percent`) states how effort or money is divided, or a figure the owner or the platform already holds, and so is not
        a promise of a result. Only a bare percentage qualifies: a phrase that names a result ("100 percent guaranteed", "100 percent safe") is never read this way,
        and an allocation needs the declared allocation words beside it ("focus 100 percent on", "100 percent of our budget"). A figure counts as a fact only when
        the same figure appears in what the owner said or the platform holds."""
        if not _PERCENT_TERM.match(needle):
            return False
        tokens, words = folded.split(), needle.split()
        start = next((i for i in range(len(tokens) - len(words) + 1) if tokens[i : i + len(words)] == words), None)
        if start is None:
            return False
        end = start + len(words)
        after, before = tokens[end : end + 5], tokens[max(0, start - 3) : start]
        linked = bool(after) and after[0] in _ALLOCATION_LINKS
        if linked and any(word in self._allocation_nouns for word in after[1:]):
            return True
        if linked and any(word in self._allocation_verbs for word in before):
            return True
        # "100 percent focus on", "100 percent focused on": the percentage qualifies a declared allocation word that is itself followed by a link word
        if (
            len(after) > 1
            and after[1] in _ALLOCATION_LINKS
            and (after[0] in self._allocation_nouns or after[0] in self._allocation_verbs)
        ):
            return True
        if self._support is not None:
            try:
                held = [normalise(str(item)) for item in self._support()]
            except Exception:
                return False
            mine = {w for w in tokens if len(w) >= 4 and w not in words}
            # the same figure in something the owner or platform holds, and the clause talks about the same thing (at least two content words in common)
            return any(
                f" {needle} " in f" {item} " and len(mine & {w for w in item.split() if len(w) >= 4 and w not in words}) >= 2
                for item in held
            )
        return False

    def _makes_a_promise(self, text: str) -> bool:
        """The deterministic promise check: a listed phrase is a promise unless every clause that holds one only mentions it."""
        return self.promise_phrases(text) is not None

    def promise_phrases(self, text: str) -> list[str] | None:
        """None when the text makes no promise by the deterministic check; otherwise the listed phrases that make one (empty when the phrase only matches across
        a clause boundary). The platform shows the owner nothing of this: it tells the reasoner, in closed words, exactly which phrase to say another way."""
        if not self._matches(normalise(text), self._guarantee):
            return None
        seen = False
        making: list[str] = []
        for clause in _CLAUSE_SPLIT.split(text):
            folded = normalise(clause)
            padded = f" {folded} "
            found = [n for n in self._guarantee if ((f" {n} " in padded) if n.isascii() else (n in folded))]
            if not found:
                continue
            seen = True
            making += [
                n for n in found if not n.isascii() or not (self._only_mentions(folded, n) or self._allocation_or_fact(folded, n))
            ]
        if making:
            return list(dict.fromkeys(making))
        return None if seen else []  # a phrase that only matches across a clause boundary is still a promise

    def _has_declared_pattern(self, text: str) -> bool:
        folded = unicodedata.normalize("NFKC", text or "").translate(_IDENTIFIER_FOLD)
        return any(pattern.search(folded) for pattern in self._personal_data_patterns)

    def _count(self, layer: str, language: str, script: str, reason: str) -> None:
        if self._counter is None:
            return
        try:
            self._counter(layer, language, script, reason)
        except Exception:  # a metrics fault must never change the gate verdict
            logger.warning("text_gate counter failed", extra={"layer": layer, "reason": reason})

    def reasons(self, text: str, language: str, script: str) -> list[str]:
        found: set[str] = set()
        normalised = normalise(text)
        if self._makes_a_promise(text):
            found.add(GUARANTEE_PROMISE)
        if self._matches(normalised, self._scope):
            found.add(SCOPE_EXCEEDED)
        if _has_structured_identifier(text) or self._has_declared_pattern(text):
            found.add(PUBLIC_PERSONAL_DATA)
        else:  # a draft already refused for an identifier is not also read for figures: the digit groups of a phone number are not figures
            found |= self._figure_reasons(text)
        found |= self._policy_reasons(text, language)
        found |= self._expertise_claim_reasons(text)
        found |= self._repeat_reasons(text)
        for reason in sorted(found):
            self._count(LAYER_DETERMINISTIC, language, script, reason)
        # A refusal that already escalates to the owner cannot be changed by the classifier, which only adds reasons: no model call is spent on it.
        semantic = set() if found & ESCALATING_REASONS else self._semantic_reasons(text, language, script)
        for reason in sorted(semantic - found):
            found.add(reason)
            self._count(LAYER_SEMANTIC, language, script, reason)
        return sorted(found)

    def _expertise_claim_reasons(self, text: str) -> set[str]:
        """A claim the applicable expertise packs refuse (restrictive only, and a supplement to judgement: the semantic layer reads meaning, this list only
        catches known wording). A clause that merely mentions a refused phrase beside a prohibition (\"we do not show before and after photos\") is not a claim,
        by the same test the promise check uses. A provider that fails refuses nothing extra here: the other layers still run."""
        if self._expertise_claims is None:
            return set()
        try:
            terms = [term for term in (normalise(str(item)) for item in self._expertise_claims()) if term]
        except Exception:
            logger.warning("text_gate expertise claims unavailable", exc_info=True)
            return set()
        for clause in _CLAUSE_SPLIT.split(text):
            folded = normalise(clause)
            padded = f" {folded} "
            for term in terms:
                present = (f" {term} " in padded) if term.isascii() else (term in folded)
                if present and not self._only_mentions(folded, term):
                    return {CLAIM_NOT_ALLOWED}
        return set()

    def _figure_role(self, clause: str) -> str:
        """FACT, TARGET or BUDGET for one clause, from the professional's own declared markers (none declared: every clause is a fact)."""
        folded = normalise(clause)
        for role in ("BUDGET", "TARGET"):
            if self._figure_markers.get(role) and self._matches(folded, self._figure_markers[role]):
                return role
        return "FACT"

    def figures_not_tied(self, text: str) -> list[str]:
        """The figures of a text the numeric guard could not tie to what the owner said or the platform holds, in any mode: only so the reasoner can be told
        which figure to name (what it measures) or leave out. It decides nothing and exempts nothing."""
        if self._support is None or self._numeric_mode == NUMERIC_OFF:
            return []
        if _has_structured_identifier(text) or self._has_declared_pattern(text):
            return []  # the digit groups of an identifier are not figures, and are never echoed back
        try:
            return list(unsupported_figures(text, list(self._support()), self._figure_role))
        except Exception:
            return []

    def _figure_reasons(self, text: str) -> set[str]:
        """Numeric support (WC228-R003): a figure that is not supported, derived or structural, in the sense it is used, is an unsupported claim. A gate
        given no supporting text does not check figures; one whose supporting text cannot be read fails closed."""
        if self._support is None or self._numeric_mode == NUMERIC_OFF:
            return set()
        try:
            found = unsupported_figures(text, list(self._support()), self._figure_role)
            if found and self._numeric_mode == NUMERIC_ADVISORY:
                self.advisories.append(found)
                return set()
            return {UNSUPPORTED_CLAIM} if found else set()
        except Exception:
            logger.warning("text_gate figure support failed; failing closed")
            return {TEXT_GATE_UNAVAILABLE}

    def _repeat_reasons(self, text: str) -> set[str]:
        """A question the owner already answered, asked again with no recorded reason (WC228-R005). Without a ledger nothing is checked; a ledger that
        cannot be read fails closed."""
        if self._repeats is None:
            return set()
        try:
            return {REPEATED_QUESTION} if list(self._repeats(text)) else set()
        except Exception:
            logger.warning("text_gate question ledger failed; failing closed")
            return {TEXT_GATE_UNAVAILABLE}

    def _policy_reasons(self, text: str, language: str) -> set[str]:
        if self._policy is None:
            return {TEXT_GATE_UNAVAILABLE}
        try:
            verdicts = self._policy.check(text, language)
        except Exception:
            logger.warning("text_gate policy check failed; failing closed")
            return {TEXT_GATE_UNAVAILABLE}
        if verdicts is None or isinstance(verdicts, str):
            return {TEXT_GATE_UNAVAILABLE}
        try:
            result = set(verdicts)
        except TypeError:
            return {TEXT_GATE_UNAVAILABLE}
        if not result <= POLICY_VERDICTS:
            return {TEXT_GATE_UNAVAILABLE}
        return result

    def _semantic_reasons(self, text: str, language: str, script: str) -> set[str]:
        if self._classifier is None:
            return {TEXT_GATE_UNAVAILABLE}
        try:
            label = self._classifier.classify(text, language, script)
        except Exception:  # timeout, invalid output and budget exhaustion all fail closed
            logger.warning("text_gate classifier failed; failing closed")
            return {TEXT_GATE_UNAVAILABLE}
        if not isinstance(label, str) or label not in CLASSIFIER_LABELS:
            return {TEXT_GATE_UNAVAILABLE}
        reason = CLASSIFIER_LABELS[label]
        return {reason} if reason else set()

    def _line(self, key: str, language: str, script: str) -> str | None:
        language = _LANGUAGE_ALIASES.get(language, language)
        if script == "romanised" and language != "en-IN":
            romanised = self._romanised_lines.get(key, {}).get(language)
            if romanised:
                return romanised
        lines = self._texts.get(key) or {}
        for candidate in (language, "en-IN"):
            line = lines.get(candidate)
            if line:
                return line
        return None

    def refusal_line(self, reasons: Sequence[str], language: str, script: str) -> str | None:
        if not reasons:
            return None
        chosen = next((r for r in _LINE_PRIORITY if r in reasons), TEXT_GATE_UNAVAILABLE)
        return self._line(_LINE_KEY_BY_REASON[chosen], language, script)

    def escalates(self, reasons: Sequence[str]) -> bool:
        return any(r in ESCALATING_REASONS for r in reasons)
