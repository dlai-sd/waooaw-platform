"""LanguageService: her language as an OWNER_SAID fact, and the honest English fallback for a language that is not enabled."""

# Implements: architecture/reference/components/dma-group-o-conversation-layer-build-pack.md §3 (LanguageService, GO-R011)
# Implements: adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md decision 6
# Constitutional basis: C-049, C-062
from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

SUPPORTED = ("en-IN", "hi-IN", "mr-IN")
FALLBACK = "en-IN"
LANGUAGE_FACT_KEY = "owner_language"
OWNER_SAID = "OWNER_SAID"
LANGUAGE_NAMES = {"hi-IN": "Hindi", "mr-IN": "Marathi", "en-IN": "English"}


@dataclass(frozen=True)
class LanguageChoice:
    language: str
    honest_line: str | None = None


class LanguageService:
    def __init__(self, enabled: Iterable[str]) -> None:
        self._enabled = frozenset(enabled) & frozenset(SUPPORTED) | {FALLBACK}

    @staticmethod
    def preference_fact(value: str) -> dict[str, str]:
        """Her stated preference is her own word: it is stored as an OWNER_SAID fact and never inferred."""
        if value not in SUPPORTED:
            raise ValueError("unsupported language")
        return {"key": LANGUAGE_FACT_KEY, "value": value, "source": OWNER_SAID}

    @staticmethod
    def preference_from(facts: Iterable[Mapping[str, Any]]) -> str | None:
        for fact in facts:
            if fact.get("key") == LANGUAGE_FACT_KEY and fact.get("source") == OWNER_SAID and fact.get("value") in SUPPORTED:
                return str(fact["value"])
        return None

    def choose(self, preference: str | None) -> LanguageChoice:
        if preference is None or preference == FALLBACK:
            return LanguageChoice(FALLBACK)
        if preference in self._enabled:
            return LanguageChoice(preference)
        return self.english_only(preference)

    @staticmethod
    def english_only(preference: str | None) -> LanguageChoice:
        """For a renderer that can only write English: any other preference gets the one honest line."""
        if preference is None or preference == FALLBACK:
            return LanguageChoice(FALLBACK)
        name = LANGUAGE_NAMES.get(preference, "that language")
        return LanguageChoice(FALLBACK, f"I will write in English for now, because {name} is not available yet.")
