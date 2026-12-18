"""Loaders and checks for the goal data of the agent: the ladder, the tracks, the words and the domain goals pack. Data, never code."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.7, §6.8 (WC220-R028, WC220-R047)
# Constitutional basis: C-001, C-059, C-101
#
# Reused: `employment._load_json` (packaged contract loading), `puzzle.localized` and `puzzle.plain_text` (the language fallback and the
# inert plain text every owner-facing string passes through).

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from functools import lru_cache
from typing import Any

from .employment import _load_json
from .puzzle import PuzzleDeclarationInvalid, localized, plain_text

DEFAULT_DOMAIN = "dental_clinic"
RUNG_IDS = ("FOUND", "TRUSTED", "ENQUIRIES", "BOOKINGS", "REVENUE")
TRACK_LEVELS = ("ACTING", "WATCHING", "OFF")
_DOMAIN = re.compile(r"^[a-z][a-z_]{2,39}$")
_OPTIONAL_GROUP = re.compile(r"\[([^\[\]]*)\]")
_PLACEHOLDER = re.compile(r"\{([a-zA-Z_]+)\}")


class GoalDataInvalid(ValueError):
    """A goal data file breaks its own rules; nothing is composed from it."""


@lru_cache(maxsize=8)
def _packaged(name: str) -> str:
    return json.dumps(_load_json(name))


def _data(name: str) -> dict[str, Any]:
    return json.loads(_packaged(name))


def load_ladder() -> dict[str, Any]:
    return validate_ladder(_data("goal-ladder.v1.json"))


def load_tracks() -> dict[str, Any]:
    return validate_tracks(_data("tracks.v1.json"))


def load_goal_words() -> dict[str, Any]:
    return _data("goal-words.v1.json")


def load_goal_pack(domain: str = DEFAULT_DOMAIN) -> dict[str, Any]:
    if not isinstance(domain, str) or not _DOMAIN.fullmatch(domain):
        raise GoalDataInvalid("GOAL_PACK_DOMAIN_INVALID")
    try:
        pack = json.loads(_packaged(f"domain-packs/{domain}.goals.v1.json"))
    except FileNotFoundError as error:
        raise GoalDataInvalid("GOAL_PACK_UNKNOWN") from error
    return validate_goal_pack(pack)


def validate_ladder(ladder: Mapping[str, Any]) -> dict[str, Any]:
    rungs = ladder.get("rungs")
    if not isinstance(rungs, list) or [r.get("rungId") for r in rungs] != list(RUNG_IDS):
        raise GoalDataInvalid("GOAL_LADDER_RUNGS_INVALID")
    if ladder.get("thinEvidenceRule") not in ("STRICT", "WIDE_LABELLED"):
        raise GoalDataInvalid("GOAL_LADDER_THIN_EVIDENCE_INVALID")
    bands = ladder.get("fitBands")
    if not isinstance(bands, Mapping) or not isinstance(bands.get("stretchRatio"), (int, float)) or bands["stretchRatio"] <= 1:
        raise GoalDataInvalid("GOAL_LADDER_BANDS_INVALID")
    return dict(ladder)


def validate_tracks(tracks: Mapping[str, Any], skill_ids: set[str] | None = None) -> dict[str, Any]:
    entries = tracks.get("tracks")
    if not isinstance(entries, list) or not 3 <= len(entries) <= 4:
        raise GoalDataInvalid("GOAL_TRACKS_COUNT_INVALID")
    refs = [entry.get("trackRef") for entry in entries]
    if len(set(refs)) != len(refs):
        raise GoalDataInvalid("GOAL_TRACKS_NOT_UNIQUE")
    for entry in entries:
        if not entry.get("minimumViableSet") or not all(
            isinstance(u.get("quantity"), int) and u["quantity"] >= 1 for u in entry["minimumViableSet"]
        ):
            raise GoalDataInvalid("GOAL_TRACKS_MINIMUM_SET_INVALID")
        if any(rung not in RUNG_IDS for rung in entry.get("rungs", [])):
            raise GoalDataInvalid("GOAL_TRACKS_RUNG_UNKNOWN")
        if skill_ids is not None and not set(entry.get("skills", [])) <= skill_ids:
            raise GoalDataInvalid("GOAL_TRACKS_SKILL_UNKNOWN")
    return dict(tracks)


def validate_goal_pack(pack: Mapping[str, Any]) -> dict[str, Any]:
    """Every funnel stage input is declared, every formula input sits in a stage, and an unknown value is null with its reason."""
    goals = pack.get("goals")
    profile = pack.get("profile")
    if not isinstance(goals, Mapping) or not isinstance(profile, Mapping):
        raise GoalDataInvalid("GOAL_PACK_INVALID")
    funnel = goals.get("funnel", {})
    declared = {entry["inputId"] for entry in funnel.get("inputs", [])}
    priors = {entry["priorId"]: entry for entry in goals.get("priors", {}).get("items", [])}
    for entry in funnel.get("inputs", []):
        if entry.get("priorId") and entry["priorId"] not in priors:
            raise GoalDataInvalid("GOAL_PACK_PRIOR_UNKNOWN")
    for rung, spec in funnel.get("rungs", {}).items():
        staged = {i for stage in spec["stages"] for i in stage["inputIds"]}
        if rung not in RUNG_IDS or not staged <= declared or any(i not in staged for term in spec["terms"] for i in term):
            raise GoalDataInvalid("GOAL_PACK_FUNNEL_INVALID")
    for prior in priors.values():
        if prior["status"] == "UNKNOWN" and (prior.get("value") is not None or not prior.get("unknownReason")):
            raise GoalDataInvalid("GOAL_PACK_UNKNOWN_NOT_MARKED")
        if prior["status"] in ("KNOWN", "DRAFT") and not (prior.get("source") or {}).get("ref"):
            raise GoalDataInvalid("GOAL_PACK_SOURCE_MISSING")
    months = [entry["month"] for entry in goals.get("seasonCalendar", {}).get("months", [])]
    if months != list(range(1, 13)):
        raise GoalDataInvalid("GOAL_PACK_SEASON_INVALID")
    dimension_ids = [dimension["dimensionId"] for dimension in profile.get("dimensions", [])]
    if len(dimension_ids) != 4 or len(set(dimension_ids)) != 4:
        raise GoalDataInvalid("GOAL_PACK_DIMENSIONS_INVALID")
    if len(profile.get("ratingWords", [])) != int(profile.get("scaleMax", 0)) + 1:
        raise GoalDataInvalid("GOAL_PACK_RATING_WORDS_INVALID")
    return dict(pack)


def text(entry: Any, language: str = "en", maximum: int = 240) -> str:
    """The owner-facing string of a data entry in a language (English while a translation is unreviewed), as inert plain text."""
    try:
        return plain_text(localized(entry, language), maximum)
    except PuzzleDeclarationInvalid as error:
        raise GoalDataInvalid("GOAL_DATA_TEXT_MISSING") from error


def fill(template: str, values: Mapping[str, Any]) -> str:
    """Fill {placeholders}; a [group in square brackets] stays only when every placeholder inside it has a value."""

    def group(match: re.Match[str]) -> str:
        names = _PLACEHOLDER.findall(match.group(1))
        return match.group(1) if all(values.get(name) not in (None, "") for name in names) else ""

    kept = _OPTIONAL_GROUP.sub(group, template)
    return re.sub(r"\s+", " ", _PLACEHOLDER.sub(lambda m: str(values.get(m.group(1), "")), kept)).strip()


__all__ = [
    "DEFAULT_DOMAIN",
    "GoalDataInvalid",
    "fill",
    "load_goal_pack",
    "load_goal_words",
    "load_ladder",
    "load_tracks",
    "text",
    "validate_goal_pack",
    "validate_ladder",
    "validate_tracks",
]
