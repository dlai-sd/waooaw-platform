"""The goal ladder step, the track composer and the package comparison: deterministic, data-driven, counted units only, and every result in words."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.5, §6.7, §6.8, §6.9 (WC220-R027, WC220-R028, WC220-R029)
# Constitutional basis: C-001, C-049, C-059, C-101
#
# Reused: `goal_data` (ladder, tracks and pack data), `goal_guard` (the fit ceiling the counted units allow and the monotone rule),
# `experience-components.v1.json` (which counted units exist and which are still UNAVAILABLE, such as AD_BOOST). No price, no capacity and no
# outcome number enters here: a package is read only by the units it counts each month.

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from functools import lru_cache
from typing import Any

from .employment import _load_json
from .goal_data import NOT_ENOUGH, RUNG_IDS, GoalDataInvalid, load_tracks
from .goal_guard import cap_fit, monotone_fits

MAXIMUM_PACKAGES = 12
MONTHLY_CADENCES = ("MONTHLY", "PER_BILLING_PERIOD")


@lru_cache(maxsize=1)
def component_availability() -> dict[str, str]:
    """Every counted unit of the agent and whether it is offered today (AD_BOOST is UNAVAILABLE in the delivered catalogue)."""
    return {entry["componentId"]: entry["availability"] for entry in _load_json("experience-components.v1.json")["components"]}


def package_units(package: Mapping[str, Any]) -> dict[str, int | float]:
    """The units one package counts each month: only what the package data says, on a monthly cadence; nothing is assumed."""
    units: dict[str, int | float] = {}
    for component in package.get("components", []) if isinstance(package, Mapping) else []:
        if (
            isinstance(component, Mapping)
            and component.get("cadence") in MONTHLY_CADENCES
            and isinstance(component.get("quantity"), (int, float))
            and not isinstance(component["quantity"], bool)
            and component["quantity"] >= 0
        ):
            units[component["componentId"]] = units.get(component["componentId"], 0) + component["quantity"]
    return units


def valid_packages(packages: Any) -> list[dict[str, Any]]:
    """The packages the caller read from the pricing source, bounded and shaped; a price or any extra field is dropped, never carried."""
    if not isinstance(packages, Sequence) or isinstance(packages, (str, bytes)):
        return []
    kept: list[dict[str, Any]] = []
    for package in packages[:MAXIMUM_PACKAGES]:
        if (
            isinstance(package, Mapping)
            and isinstance(package.get("packageCode"), str)
            and re.fullmatch(r"[A-Za-z0-9_-]{1,32}", package["packageCode"])
            and isinstance(package.get("components"), list)
        ):
            name = package.get("name")
            kept.append(
                {
                    "packageCode": package["packageCode"],
                    "name": name.strip()[:40] if isinstance(name, str) and name.strip() else package["packageCode"],
                    "components": [
                        {key: component.get(key) for key in ("componentId", "quantity", "cadence")}
                        for component in package["components"]
                        if isinstance(component, Mapping)
                    ],
                }
            )
    return kept


def ladder_step(requested_rung: str, current_stage: str, reframed: Sequence[str] = (), *, goal_id: str = "") -> dict[str, Any]:
    """Is the stage the owner asked for within one step of the stage the business shows today? If it is further, reframe once into the stages
    on the way, and never again for that goal."""
    if requested_rung not in RUNG_IDS or current_stage not in RUNG_IDS:
        raise GoalDataInvalid("GOAL_RUNG_UNKNOWN")
    asked, given = RUNG_IDS.index(requested_rung), RUNG_IDS.index(current_stage)
    if asked - given <= 1:
        return {"requestedRung": requested_rung, "currentStage": current_stage, "supported": True, "reframe": None}
    stages = list(RUNG_IDS[given : asked + 1])
    return {
        "requestedRung": requested_rung,
        "currentStage": current_stage,
        "supported": False,
        "reframe": None if goal_id in reframed else {"stages": stages, "reason": "EVIDENCE"},
    }


def compose_tracks(
    units: Mapping[str, int | float],
    *,
    entitlement_known: bool = True,
    said_once: Sequence[str] = (),
    tracks: Mapping[str, Any] | None = None,
    availability: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Each track is Acting, Watching or Off from the counted units of one package this month (section 6.8).

    Acting: every unit of the minimum viable set is offered and counted. Watching: the agent can observe and advise (its watching units are
    counted) but not act. Off: neither. With the entitlement unreadable every track is Watching and none is Acting (fail closed). What is
    outside the plan is marked `say` once; the caller keeps `saidOnce` so it is never repeated."""
    data = tracks or load_tracks()
    offered = availability if availability is not None else component_availability()

    def has(component_id: str, quantity: int) -> bool:
        return offered.get(component_id) == "AVAILABLE" and units.get(component_id, 0) >= quantity

    composition: list[dict[str, Any]] = []
    said = list(said_once)
    for track in data["tracks"]:
        needed = track["minimumViableSet"]
        reason: str | None = None
        if not entitlement_known:
            level, reason = "WATCHING", "ENTITLEMENT_UNKNOWN"
        elif all(has(unit["componentId"], unit["quantity"]) for unit in needed):
            level = "ACTING"
        elif track["watchingNeeds"] and all(has(component_id, 1) for component_id in track["watchingNeeds"]):
            unavailable = any(offered.get(unit["componentId"]) != "AVAILABLE" for unit in needed)
            level, reason = "WATCHING", "NOT_AVAILABLE_YET" if unavailable else "UNITS_NOT_IN_PACKAGE"
        else:
            level, reason = "OFF", "NOTHING_TO_WATCH"
        say = level != "ACTING" and track["trackRef"] not in said
        if say:
            said.append(track["trackRef"])
        composition.append(
            {
                "trackRef": track["trackRef"],
                "dimensionId": track["dimensionId"],
                "rungs": list(track["rungs"]),
                "level": level,
                "reason": reason,
                "say": say,
                "unitsNeeded": [
                    {"componentId": unit["componentId"], "needed": unit["quantity"], "available": units.get(unit["componentId"], 0)}
                    for unit in needed
                ],
            }
        )
    return {"composition": composition, "saidOnce": said, "entitlementKnown": entitlement_known}


def track_for_rung(rung: str | None, tracks: Mapping[str, Any] | None = None) -> dict[str, Any] | None:
    """The one track that serves a stage of the goal ladder (the track whose rungs include it)."""
    data = tracks or load_tracks()
    return next((track for track in data["tracks"] if rung in track["rungs"]), None)


def level_for_rung(composition: Sequence[Mapping[str, Any]], rung: str | None) -> str | None:
    """Acting, Watching or Off for the track that serves the goal's stage; None while there is no goal or no composition."""
    return next((entry["level"] for entry in composition if rung in entry["rungs"]), None)


def needed_tracks(composition: Sequence[Mapping[str, Any]], goal_rung: str | None) -> list[Mapping[str, Any]]:
    """The tracks on the way to a goal: those serving the rungs from the first up to the goal's rung (all of them with no goal)."""
    if goal_rung not in RUNG_IDS:
        return list(composition)
    path = set(RUNG_IDS[: RUNG_IDS.index(goal_rung) + 1])
    chosen = [track for track in composition if path & set(track["rungs"])]
    return chosen or list(composition)


def coverage_word(composition: Sequence[Mapping[str, Any]]) -> str:
    if not composition:
        return "FEW"
    acting = sum(1 for track in composition if track["level"] == "ACTING")
    if acting == len(composition):
        return "ALL"
    return "MOST" if acting * 2 >= len(composition) and acting else ("SOME" if acting else "FEW")


def compare_packages(
    packages: Sequence[Mapping[str, Any]],
    *,
    goal_rung: str | None,
    base_fit: str | None = None,
    entitlement_known: bool = True,
    said_once: Sequence[str] = (),
) -> dict[str, Any]:
    """Section 6.5 and the wireframe package fit, in words. Each package is composed from its own counted units. Its fit word is the goal's
    fit from the evidence (`base_fit`) capped by what the package's units allow for the goal's own track: a package that does not act on the
    track never reads above the ladder's ceiling, and more units never read lower (the monotone rule). The pick is the smallest package that
    gives the most acting tracks on the way to the goal. No price and no number enters."""
    fits: list[dict[str, Any]] = []
    for package in packages:
        units = package_units(package)
        composed = compose_tracks(units, entitlement_known=entitlement_known, said_once=said_once)
        path = needed_tracks(composed["composition"], goal_rung)
        goal_level = level_for_rung(composed["composition"], goal_rung)
        fits.append(
            {
                "packageCode": package["packageCode"],
                "name": package["name"],
                "composition": composed["composition"],
                "acting": [t["trackRef"] for t in path if t["level"] == "ACTING"],
                "watching": [t["trackRef"] for t in path if t["level"] == "WATCHING"],
                "off": [t["trackRef"] for t in path if t["level"] == "OFF"],
                "coverageWord": coverage_word(path),
                "goalTrackLevel": goal_level,
                "fitWord": cap_fit(base_fit, goal_level) if base_fit else NOT_ENOUGH,
                "units": units,
                "totalUnits": sum(units.values()),
            }
        )
    rows, _ = monotone_fits([{"packageCode": f["packageCode"], "units": f["units"], "fit": f["fitWord"]} for f in fits])
    for fit, row in zip(fits, rows):
        fit["fitWord"] = row["fit"]
    recommended: str | None = None
    too_small = False
    if fits:
        best = max(len(fit["acting"]) for fit in fits)
        candidates = [fit for fit in fits if len(fit["acting"]) == best]
        acting_goal = [fit for fit in candidates if fit["goalTrackLevel"] == "ACTING" or goal_rung is None]
        if acting_goal:
            recommended = min(acting_goal, key=lambda fit: (fit["totalUnits"], fit["packageCode"]))["packageCode"]
        else:
            too_small = goal_rung is not None
            recommended = max(candidates, key=lambda fit: (fit["totalUnits"], fit["packageCode"]))["packageCode"]
    return {"fits": fits, "recommended": recommended, "tooSmall": too_small}


def source_rule(pack: Mapping[str, Any], source_id: str | None) -> str:
    """How a source's content may be kept (R058): store, derive only or live only. An unknown source is live only."""
    rules = pack["goals"]["benchmarkSources"]
    for source in rules["sources"]:
        if source["sourceId"] == source_id:
            return str(source["rule"])
    return str(rules["default"])


__all__ = [
    "compare_packages",
    "compose_tracks",
    "component_availability",
    "coverage_word",
    "ladder_step",
    "level_for_rung",
    "needed_tracks",
    "package_units",
    "source_rule",
    "track_for_rung",
    "valid_packages",
]
