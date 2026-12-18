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
from .puzzle import DEFAULT_DOMAIN, PuzzleDeclarationInvalid, load_pack_file, localized, merge_overlay, plain_text

RUNG_IDS = ("FOUND", "TRUSTED", "ENQUIRIES", "BOOKINGS", "REVENUE")
TRACK_LEVELS = ("ACTING", "WATCHING", "OFF")
FIT_ORDER = ("NOT_REALISTIC_YET", "A_STRETCH", "POSSIBLE", "FAIRLY_SURE")
NOT_ENOUGH = "NOT_ENOUGH_TO_SAY"
FITS = (*FIT_ORDER, NOT_ENOUGH)
LEVERS = ("PACKAGE_UNITS", "TIME", "CONNECTION", "FACT")
REQUIRED_JUDGEMENT_TEXTS = (
    "reason.goal", "reason.stage", "reason.stage_none", "reason.piece.SEEN", "reason.piece.TOLD", "reason.piece.CONFIRMED", "reason.owner_count",
    "reason.owner_count_above", "reason.owner_count_reached", "reason.package_units", "reason.package_acting", "reason.package_watching",
    "reason.package_off", "reason.package_unknown", "reason.competitor", "reason.observation", "reason.corrected", "assumption.stage",
    "assumption.package", "assumption.owner_count", "change.units", "change.unavailable", "change.time", "change.connection", "change.fact",
    "change.pages", "firstStep.FOUND", "firstStep.TRUSTED", "firstStep.ENQUIRIES", "firstStep.BOOKINGS", "firstStep.REVENUE", "firstStep.thin",
    "thin.seen", "thin.need", "question.page", "question.enquiries", "question.bookings", "question.revenue", "question.traffic",
    "question.reviews",
)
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
    """A domain's goals pack, with the general pack's judgement words laid under the domain's own (a pack names only the words that differ)."""
    if not isinstance(domain, str) or not _DOMAIN.fullmatch(domain):
        raise GoalDataInvalid("GOAL_PACK_DOMAIN_INVALID")
    try:
        pack = load_pack_file("goals", domain)
        if domain != DEFAULT_DOMAIN:
            base = load_pack_file("goals", DEFAULT_DOMAIN)["goals"]["judgement"]
            pack["goals"]["judgement"] = merge_overlay(base, pack.get("goals", {}).get("judgement") or {})
    except PuzzleDeclarationInvalid as error:
        raise GoalDataInvalid("GOAL_PACK_UNKNOWN") from error
    return validate_goal_pack(pack)


def validate_ladder(ladder: Mapping[str, Any]) -> dict[str, Any]:
    rungs = ladder.get("rungs")
    if not isinstance(rungs, list) or [r.get("rungId") for r in rungs] != list(RUNG_IDS):
        raise GoalDataInvalid("GOAL_LADDER_RUNGS_INVALID")
    rule = ladder.get("fitRule")
    steps = rule.get("fitByStagesAhead") if isinstance(rule, Mapping) else None
    order = rule.get("order") if isinstance(rule, Mapping) else None
    if (
        not isinstance(steps, list)
        or len(steps) != len(RUNG_IDS) - 1
        or not isinstance(order, list)
        or any(word not in order for word in steps)
        or rule.get("ceilingWithoutTrackUnits") not in order
        or set(ladder.get("fitWords", {})) != {*FIT_ORDER, NOT_ENOUGH}
    ):
        raise GoalDataInvalid("GOAL_LADDER_FIT_RULE_INVALID")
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
    """The judgement section carries every text the judgement says (as data), the stage evidence names the pieces that show each stage, and the
    benchmark source rules are declared. Nothing numeric about outcomes exists in a pack (D14)."""
    goals = pack.get("goals")
    profile = pack.get("profile")
    if not isinstance(goals, Mapping) or not isinstance(profile, Mapping):
        raise GoalDataInvalid("GOAL_PACK_INVALID")
    judgement = goals.get("judgement")
    if not isinstance(judgement, Mapping) or set(judgement.get("stageEvidence", {})) != set(RUNG_IDS):
        raise GoalDataInvalid("GOAL_PACK_JUDGEMENT_INVALID")
    texts = judgement.get("texts")
    if not isinstance(texts, Mapping) or any(key not in texts for key in REQUIRED_JUDGEMENT_TEXTS):
        raise GoalDataInvalid("GOAL_PACK_JUDGEMENT_TEXT_MISSING")
    for spec in judgement["stageEvidence"].values():
        if not spec.get("pieceIds") or not 1 <= int(spec.get("need", 0)) <= len(spec["pieceIds"]):
            raise GoalDataInvalid("GOAL_PACK_STAGE_EVIDENCE_INVALID")
    if not isinstance(judgement.get("unitWords"), Mapping) or not isinstance(judgement.get("words"), Mapping):
        raise GoalDataInvalid("GOAL_PACK_JUDGEMENT_WORDS_MISSING")
    if not isinstance(goals.get("benchmarkSources"), Mapping) or not isinstance(goals.get("horizonDays"), int):
        raise GoalDataInvalid("GOAL_PACK_INVALID")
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
    "FITS",
    "FIT_ORDER",
    "GoalDataInvalid",
    "LEVERS",
    "NOT_ENOUGH",
    "RUNG_IDS",
    "TRACK_LEVELS",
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
