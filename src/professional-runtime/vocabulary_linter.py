"""VocabularyLinter: the generic engine that keeps jargon out of owner-facing words. The rules are agent data, never code."""

# Implements: architecture/reference/components/ai-native-trial-workspace-and-output-renderer-build-pack.md §6.7 (WC220-R014)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

RULES_SCHEMA_VERSION = "1.0"
DEFAULT_LANGUAGE = "en-IN"
MATCH_KINDS = ("WORD", "PHRASE")
EXCEPTIONS = ("OWNER_USED_TERM",)
ECHO_MODES = ("ALL_BANNED_TERMS", "LISTED_TERMS_ONLY")

RULE_BANNED_TERM = "VOCAB.BANNED_TERM"
RULE_LIKELIHOOD_NUMBER = "VOCAB.LIKELIHOOD_NUMBER"
RULE_DOMAIN_WORD = "VOCAB.DOMAIN_WORD"
RULE_UNRESOLVED_TOKEN = "VOCAB.UNRESOLVED_TOKEN"  # noqa: S105 - a lint rule name, not a credential
RULE_LANGUAGE_NOT_DECLARED = "VOCAB.LANGUAGE_NOT_DECLARED"

# The small generic base list shared by every agent. Agent-specific jargon lives in the agent's `vocabulary-rules.v1.json`.
BASE_BANNED: tuple[dict[str, str], ...] = (
    {"term": "API", "match": "WORD"},
    {"term": "JSON", "match": "WORD"},
    {"term": "webhook", "match": "WORD"},
    {"term": "stack trace", "match": "PHRASE"},
)

_ASCII_EDGE = (r"(?<![A-Za-z0-9_])", r"(?![A-Za-z0-9_])")
# A Latin-script term inside Indic text still ends at the Indic letters next to it, so only ASCII letters and digits join it.
_OTHER_EDGE = (r"(?<![\w\u0900-\u097F])", r"(?![\w\u0900-\u097F])")
_DVE_TOKEN = re.compile(r"\{DVE\.[A-Z][A-Z0-9_]*\}")
_QUOTED = re.compile(r"\"([^\"]+)\"|\u201c([^\u201d]+)\u201d")
_NUMBER = r"(?:\d+(?:[.,]\d+)?|[\u0966-\u096F]+(?:[.,][\u0966-\u096F]+)?)"
_NUMBER_WORDS = (
    r"(?:zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|twenty|thirty|forty|fifty|sixty|"
    r"seventy|eighty|ninety|hundred)"
)
# Sentence punctuation stops a likelihood pairing so a number in one sentence never meets a word in the next.
_GAP = r"[^\w.!?\u0964]+"
_NON_COPY_KEY = re.compile(
    r"(Key|Id|Ref|Version|Digest|Kind|Type|State|Url|Path)$|^(key|id|ref|type|kind|state|source|path|schema|description|comment)$"
)


def is_copy_key(key: str) -> bool:
    """False for keys that hold ids, references or authoring notes, which an owner never reads."""
    return not _NON_COPY_KEY.search(key)


class RulesError(ValueError):
    """The vocabulary rules document is not valid; the linter never runs on a rules file it cannot trust."""


@dataclass(frozen=True)
class Violation:
    rule_id: str
    term: str
    span: tuple[int, int]
    detail: str = ""

    @property
    def rule(self) -> str:
        return self.rule_id


@dataclass(frozen=True)
class LintResult:
    """Same shape as `VoiceConductLinter`'s result: `ok`, `violations` and `rules`."""

    violations: list[Violation] = field(default_factory=list)
    language_review: str = "REVIEWED"

    @property
    def ok(self) -> bool:
        return not self.violations

    @property
    def rules(self) -> list[str]:
        return [violation.rule_id for violation in self.violations]


@dataclass(frozen=True)
class BannedTerm:
    term: str
    match: str
    hint_key: str | None = None
    except_when: tuple[str, ...] = ()


@dataclass(frozen=True)
class NeutralWord:
    word: str
    token: str


@dataclass(frozen=True)
class VocabularyRules:
    rules_version: str
    banned: tuple[BannedTerm, ...]
    likelihood_words: tuple[str, ...]
    likelihood_symbols: tuple[str, ...]
    echo_enabled: bool
    echo_applies: str
    echo_quoted_owner_sentences: bool
    neutral_words: tuple[NeutralWord, ...]
    reject_unresolved_tokens: bool
    languages: tuple[str, ...]
    indic_review_status: str

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> VocabularyRules:
        if data.get("schemaVersion") != RULES_SCHEMA_VERSION:
            raise RulesError(f"schemaVersion must be {RULES_SCHEMA_VERSION}")
        banned = [_banned_term(entry) for entry in data.get("banned", [])]
        indic = data.get("indic", {})
        banned.extend(_banned_term(entry) for entry in indic.get("banned", []))
        likelihood = data.get("likelihoodNumbers", {})
        words = [*likelihood.get("words", []), *likelihood.get("indicWords", [])]
        if likelihood and not words:
            raise RulesError("likelihoodNumbers needs at least one word")
        echo = data.get("ownerEcho", {})
        mode = echo.get("applies", "ALL_BANNED_TERMS")
        if mode not in ECHO_MODES:
            raise RulesError(f"ownerEcho.applies must be one of {ECHO_MODES}")
        domain = data.get("domainAdaptation", {})
        neutral = tuple(NeutralWord(str(item["word"]), str(item["token"])) for item in domain.get("neutralWords", []))
        languages = tuple(data.get("languages", ()))
        if not languages:
            raise RulesError("languages must name at least one language")
        return cls(
            rules_version=str(data.get("rulesVersion", "")),
            banned=tuple(banned),
            likelihood_words=tuple(words),
            likelihood_symbols=tuple(likelihood.get("symbols", ())),
            echo_enabled=bool(echo.get("enabled", False)),
            echo_applies=mode,
            echo_quoted_owner_sentences=bool(echo.get("quotedOwnerSentences", False)),
            neutral_words=neutral,
            reject_unresolved_tokens=bool(domain.get("rejectUnresolvedTokens", True)),
            languages=languages,
            indic_review_status=str(indic.get("reviewStatus", "NOT_REVIEWED")),
        )

    @classmethod
    def from_path(cls, path: Path) -> VocabularyRules:
        return cls.from_mapping(json.loads(path.read_text(encoding="utf-8")))


def _banned_term(entry: Mapping[str, Any]) -> BannedTerm:
    term = str(entry.get("term", "")).strip()
    match = entry.get("match")
    if not term or match not in MATCH_KINDS:
        raise RulesError(f"banned entry needs a term and a match of {MATCH_KINDS}: {entry!r}")
    except_when = tuple(entry.get("exceptWhen", ()))
    if any(item not in EXCEPTIONS for item in except_when):
        raise RulesError(f"exceptWhen must be within {EXCEPTIONS}: {entry!r}")
    return BannedTerm(term, str(match), entry.get("hintKey"), except_when)


def load_domain_tokens(path: Path) -> tuple[str, dict[str, dict[str, str]]]:
    """Read a `domain-vocabulary.v1.json`: the default domain and the `{token: {domain: word}}` map."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return str(data.get("defaultDomain", "default")), {name: dict(by_domain) for name, by_domain in data["tokens"].items()}


def _term_pattern(term: str, match: str) -> re.Pattern[str]:
    words = re.split(r"\s+", term.strip())
    body = r"\s+".join(re.escape(word) for word in words) if match == "PHRASE" else re.escape(term.strip())
    before, after = _ASCII_EDGE if term.isascii() else _OTHER_EDGE
    return re.compile(before + body + after, re.IGNORECASE)


def _normal(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


class VocabularyLinter:
    """Deterministic and case-insensitive. Whole words and whole phrases only, so `scope` never fires inside `telescope`."""

    def __init__(
        self,
        rules: VocabularyRules,
        *,
        domain_tokens: Mapping[str, Mapping[str, str]] | None = None,
        default_domain: str = "default",
        base_banned: Iterable[Mapping[str, str]] = BASE_BANNED,
    ) -> None:
        self._rules = rules
        self._tokens = domain_tokens or {}
        self._default_domain = default_domain
        base = [_banned_term(entry) for entry in base_banned]
        known = {item.term.casefold() for item in rules.banned}
        self._banned = [
            (item, _term_pattern(item.term, item.match))
            for item in (*rules.banned, *(b for b in base if b.term.casefold() not in known))
        ]
        self._likelihood = self._likelihood_patterns(rules)

    @classmethod
    def from_files(cls, rules_path: Path, domain_vocabulary_path: Path | None = None) -> VocabularyLinter:
        rules = VocabularyRules.from_path(rules_path)
        if domain_vocabulary_path is None:
            return cls(rules)
        default_domain, tokens = load_domain_tokens(domain_vocabulary_path)
        return cls(rules, domain_tokens=tokens, default_domain=default_domain)

    @property
    def rules(self) -> VocabularyRules:
        return self._rules

    @staticmethod
    def _likelihood_patterns(rules: VocabularyRules) -> list[re.Pattern[str]]:
        if not rules.likelihood_words and not rules.likelihood_symbols:
            return []
        word = "(?:" + "|".join(r"\s+".join(re.escape(part) for part in w.split()) for w in rules.likelihood_words) + ")"
        edges = (r"(?<![\w\u0900-\u097F])", r"(?![\w\u0900-\u097F])")
        patterns = [
            # number, at most one filler word, likelihood word ("62 percent", "a 70 per cent chance")
            re.compile(rf"{_NUMBER}\s*{word}{edges[1]}|{_NUMBER}{_GAP}\w+{_GAP}{edges[0]}{word}{edges[1]}", re.IGNORECASE),
            # likelihood word, at most one filler word, number ("chance of 70", "likely 8")
            re.compile(rf"{edges[0]}{word}{edges[1]}(?:{_GAP}\w+)?{_GAP}{_NUMBER}", re.IGNORECASE),
        ]
        if rules.likelihood_symbols:
            symbols = "|".join(re.escape(symbol) for symbol in rules.likelihood_symbols)
            patterns.append(re.compile(rf"{_NUMBER}\s*(?:{symbols})"))
        patterns.append(
            re.compile(rf"\b{_NUMBER_WORDS}(?:[\s-]+\w+)?\s+per\s?cent\b|\b{_NUMBER_WORDS}\s+percent\b", re.IGNORECASE)
        )
        return patterns

    def lint(
        self,
        text: str,
        *,
        language: str = DEFAULT_LANGUAGE,
        domain: str | None = None,
        owner_text: Sequence[str] = (),
    ) -> LintResult:
        found: list[Violation] = []
        review = "REVIEWED"
        if language not in self._rules.languages:
            found.append(Violation(RULE_LANGUAGE_NOT_DECLARED, language, (0, 0)))
        elif language != DEFAULT_LANGUAGE:
            review = self._rules.indic_review_status
        owner_norm = [_normal(item) for item in owner_text]
        found.extend(self._banned_violations(text, owner_norm))
        found.extend(self._likelihood_violations(text))
        found.extend(self._domain_violations(text, domain))
        if self._rules.reject_unresolved_tokens:
            found.extend(Violation(RULE_UNRESOLVED_TOKEN, hit.group(0), hit.span()) for hit in _DVE_TOKEN.finditer(text))
        found.sort(key=lambda item: (item.span, item.rule_id))
        return LintResult(found, review)

    def _banned_violations(self, text: str, owner_norm: Sequence[str]) -> list[Violation]:
        quotes = [(hit.span(), _normal(hit.group(1) or hit.group(2) or "")) for hit in _QUOTED.finditer(text)]
        found: list[Violation] = []
        for banned, pattern in self._banned:
            echo_allowed = self._rules.echo_enabled and (
                self._rules.echo_applies == "ALL_BANNED_TERMS" or "OWNER_USED_TERM" in banned.except_when
            )
            if echo_allowed and any(pattern.search(item) for item in owner_norm):
                continue
            for hit in pattern.finditer(text):
                if self._rules.echo_quoted_owner_sentences and self._in_owner_quote(hit.span(), quotes, owner_norm):
                    continue
                found.append(Violation(RULE_BANNED_TERM, banned.term, hit.span(), banned.hint_key or ""))
        return found

    @staticmethod
    def _in_owner_quote(span: tuple[int, int], quotes: Sequence[tuple[tuple[int, int], str]], owner_norm: Sequence[str]) -> bool:
        return any(
            start <= span[0] and span[1] <= end and content and any(content in item for item in owner_norm)
            for (start, end), content in quotes
        )

    def _likelihood_violations(self, text: str) -> list[Violation]:
        spans: list[tuple[int, int]] = []
        for pattern in self._likelihood:
            for hit in pattern.finditer(text):
                if not any(start <= hit.start() and hit.end() <= end for start, end in spans):
                    spans.append(hit.span())
        return [Violation(RULE_LIKELIHOOD_NUMBER, text[start:end], (start, end)) for start, end in spans]

    def _domain_violations(self, text: str, domain: str | None) -> list[Violation]:
        if not domain or domain == self._default_domain:
            return []
        found: list[Violation] = []
        for neutral in self._rules.neutral_words:
            by_domain = self._tokens.get(neutral.token, {})
            wanted = by_domain.get(domain)
            if not wanted or wanted.casefold() == neutral.word.casefold():
                continue
            pattern = _term_pattern(neutral.word, "WORD")
            found.extend(Violation(RULE_DOMAIN_WORD, neutral.word, hit.span(), wanted) for hit in pattern.finditer(text))
        return found

    def lint_document(
        self,
        value: Any,
        *,
        language: str = DEFAULT_LANGUAGE,
        domain: str | None = None,
        owner_text: Sequence[str] = (),
        path: str = "$",
    ) -> list[tuple[str, Violation]]:
        """Lint every owner-facing string in a JSON-like value; keys that name ids, keys or references are not copy."""
        found: list[tuple[str, Violation]] = []
        if isinstance(value, str):
            result = self.lint(value, language=language, domain=domain, owner_text=owner_text)
            found.extend((path, violation) for violation in result.violations)
        elif isinstance(value, Mapping):
            for key, item in value.items():
                if isinstance(item, str) and not is_copy_key(str(key)):
                    continue
                found.extend(
                    self.lint_document(item, language=language, domain=domain, owner_text=owner_text, path=f"{path}.{key}")
                )
        elif isinstance(value, Sequence) and not isinstance(value, bytes | bytearray):
            for index, item in enumerate(value):
                found.extend(
                    self.lint_document(item, language=language, domain=domain, owner_text=owner_text, path=f"{path}[{index}]")
                )
        return found


@dataclass(frozen=True)
class GuardedText:
    text: str
    rewritten: bool
    fell_back: bool
    result: LintResult


def guard(
    linter: VocabularyLinter,
    text: str,
    *,
    fallback: str,
    rewrite: Callable[[str, LintResult], str] | None = None,
    language: str = DEFAULT_LANGUAGE,
    domain: str | None = None,
    owner_text: Sequence[str] = (),
) -> GuardedText:
    """Run-time rule: a failing text is rewritten once, then replaced by the neutral phrase. Banned text is never returned."""
    result = linter.lint(text, language=language, domain=domain, owner_text=owner_text)
    if result.ok:
        return GuardedText(text, False, False, result)
    if rewrite is not None:
        candidate = rewrite(text, result)
        again = linter.lint(candidate, language=language, domain=domain, owner_text=owner_text)
        if again.ok:
            return GuardedText(candidate, True, False, again)
    return GuardedText(
        fallback, rewrite is not None, True, linter.lint(fallback, language=language, domain=domain, owner_text=owner_text)
    )
