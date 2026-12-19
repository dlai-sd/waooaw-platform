"""The first turn: the agent speaks first about something it already observed, in the owner's language, and the live strip follows its action."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.8 (WC220-R011)
# Constitutional basis: C-001, C-059, C-101

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from conversation_layer.language import LanguageService
from planner_declaration import LANGUAGES, PlannerDeclaration
from trial_ports import ObservedFact


@dataclass(frozen=True)
class FirstTurn:
    text: str
    language: str
    fact_key: str | None
    honest_line: str | None
    started_by: str = "AGENT"
    counted_against_allowance: bool = False


def owner_language(
    registration_locale: str | None, facts: Mapping[str, Any] | None, declaration: PlannerDeclaration
) -> str | None:
    """Her own stated language first (an OWNER_SAID fact), then the registration locale."""
    key = str(declaration.section("facts").get("ownerLanguage", "owner_language"))
    stated = (facts or {}).get(key)
    if isinstance(stated, Mapping):
        stated = stated.get("value")
    return stated if isinstance(stated, str) and stated in LANGUAGES else registration_locale


def compose_first_turn(
    declaration: PlannerDeclaration,
    observed: Sequence[ObservedFact],
    *,
    preference: str | None,
    business: str = "",
    languages: Sequence[str] = LANGUAGES,
) -> FirstTurn:
    """The first sentence is about something already seen, chosen by the declared priority; with nothing readable it says so plainly. A turn
    the agent starts is flagged AGENT and is not counted against the chat allowance."""
    choice = LanguageService(languages).choose(preference)
    section = declaration.section("firstTurn")
    by_key = {fact.key: fact for fact in observed}
    by_source = section.get("textKeyBySource", {})
    for key in section.get("factPriority", ()):
        fact = by_key.get(key)
        # A fact that is False or absent says nothing worth greeting about ("no opening hours" is not a thing seen).
        if fact is None or fact.value is None or fact.value is False or fact.value == "":
            continue
        template_key = by_source.get(fact.source, {}).get(key) or section.get("textKeyByFact", {}).get(key)
        if template_key is not None:
            return FirstTurn(
                declaration.text(template_key, choice.language, value=fact.value, business=business),
                choice.language,
                key,
                choice.honest_line,
            )
    return FirstTurn(
        declaration.text(str(section.get("nothingKey", "first.nothing")), choice.language),
        choice.language,
        None,
        choice.honest_line,
    )


def live_strip(declaration: PlannerDeclaration, action: str) -> str:
    """The strip state shown while the planner does this action: looking, asking, waiting or preparing."""
    return str(declaration.section("liveStrip").get(action, "waiting"))


__all__ = ["FirstTurn", "compose_first_turn", "live_strip", "owner_language"]
