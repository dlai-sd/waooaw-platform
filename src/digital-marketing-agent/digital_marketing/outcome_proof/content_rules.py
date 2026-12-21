"""Content rules checked in code, each with its cited source. No unsourced rule exists; no Google description rule is encoded."""

# Implements: architecture/reference/components/dma-first-proof-outcome-verification-spec.md §10 (deterministic content validation)
# Implements: work-contracts/WC-224-first-dma-skill-outcome-proof.md WC224-R014
# Constitutional basis: C-049, C-059

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from .evidence import EvidenceError, require_text


class ContentRuleError(EvidenceError):
    """A rule has no cited source, or text breaks a rule."""


@dataclass(frozen=True)
class ContentRule:
    rule_id: str
    channel: str
    source_citation: str
    check: Callable[[str], bool]
    description: str

    def __post_init__(self) -> None:
        for name in ("rule_id", "channel", "source_citation", "description"):
            require_text(getattr(self, name), name)
        if not callable(self.check):
            raise ContentRuleError("a rule needs a check")
        if not self.source_citation.lower().startswith(("http://", "https://")):
            raise ContentRuleError("a rule's source must be cited as the URL of the page that states it")


class ContentRules:
    """The rules of each channel. A rule without a cited source is refused, so nothing unsourced can be encoded."""

    def __init__(self) -> None:
        self._rules: list[ContentRule] = []

    def register(self, rule: ContentRule) -> None:
        self._rules.append(rule)

    @property
    def rules(self) -> tuple[ContentRule, ...]:
        return tuple(self._rules)

    def violations(self, channel: str, text: str) -> tuple[str, ...]:
        return tuple(rule.rule_id for rule in self._rules if rule.channel == channel and not rule.check(text))


# Empty on purpose. The 750-character, no-URL, no-HTML and no-promotional-pricing rules for Google descriptions were reported
# but not verified against Google's own help pages, so they are not encoded; a rule is added only with its source.
DEFAULT_RULES = ContentRules()
