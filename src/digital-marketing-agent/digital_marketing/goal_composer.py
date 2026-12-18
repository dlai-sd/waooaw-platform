"""The goal ladder, the track composer and the package comparison: deterministic, data-driven, counted units only."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.5, §6.7, §6.8, §6.9 (WC220-R027, WC220-R028, WC220-R029)
# Constitutional basis: C-001, C-049, C-059, C-101
#
# Reused: `goal_calculator` (the one calculator, run once per package for the per-package ranges), `goal_data` (ladder, tracks and pack data),
# `experience-components.v1.json` (which counted units exist and which are still UNAVAILABLE, such as AD_BOOST), `understanding.to_ascii_digits`.

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from datetime import date
from functools import lru_cache
from typing import Any

from .employment import _load_json
from .goal_calculator import calculate, package_ranges
from .goal_data import GoalDataInvalid, RUNG_IDS, load_ladder, load_tracks
from .understanding import to_ascii_digits

MAXIMUM_PACKAGES = 12
_NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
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


def offered_rung(known_inputs: set[str]) -> str:
    """The highest rung whose critical inputs are all observed or confirmed; the first rung is always offered (selection rule of 6.7)."""
    chosen = "FOUND"
    for rung in load_ladder()["rungs"]:
        if all(input_id in known_inputs for input_id in rung["criticalInputs"]):
            chosen = rung["rungId"]
    return chosen


def ladder_step(requested_rung: str, known_inputs: set[str], reframed: Sequence[str] = (), *, goal_id: str = "") -> dict[str, Any]:
    """Is the rung the owner asked for one the evidence supports? If not, reframe once into stages and never again for that goal."""
    if requested_rung not in RUNG_IDS:
        raise GoalDataInvalid("GOAL_RUNG_UNKNOWN")
    offered = offered_rung(known_inputs)
    asked, given = RUNG_IDS.index(requested_rung), RUNG_IDS.index(offered)
    if asked <= given:
        return {"requestedRung": requested_rung, "offeredRung": offered, "supported": True, "reframe": None}
    stages = list(RUNG_IDS[given : asked + 1])
    return {
        "requestedRung": requested_rung,
        "offeredRung": offered,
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
    ranges: Mapping[str, Mapping[str, Any]] | None = None,
    entitlement_known: bool = True,
    said_once: Sequence[str] = (),
) -> dict[str, Any]:
    """Section 6.5 and the wireframe package fit: each package composed from its own counted units, the fit word from the same-method range
    where one exists, and the smallest package that gives the most acting tracks for the goal. Words come later; no price enters here."""
    fits: list[dict[str, Any]] = []
    for package in packages:
        composed = compose_tracks(package_units(package), entitlement_known=entitlement_known, said_once=said_once)
        path = needed_tracks(composed["composition"], goal_rung)
        response = (ranges or {}).get(package["packageCode"]) or {}
        word = response.get("likelihoodWord") or "NOT_SURE_YET"
        fits.append(
            {
                "packageCode": package["packageCode"],
                "name": package["name"],
                "composition": composed["composition"],
                "acting": [t["trackRef"] for t in path if t["level"] == "ACTING"],
                "watching": [t["trackRef"] for t in path if t["level"] == "WATCHING"],
                "off": [t["trackRef"] for t in path if t["level"] == "OFF"],
                "coverageWord": coverage_word(path),
                "fitWord": word,
                "totalUnits": sum(package_units(package).values()),
            }
        )
    recommended: str | None = None
    too_small = False
    if fits:
        best = max(len(fit["acting"]) for fit in fits)
        candidates = [fit for fit in fits if len(fit["acting"]) == best]
        acceptable = [fit for fit in candidates if fit["fitWord"] not in ("A_STRETCH", "NOT_REALISTIC_YET")]
        if acceptable:
            recommended = min(acceptable, key=lambda fit: (fit["totalUnits"], fit["packageCode"]))["packageCode"]
        else:
            too_small = True
            recommended = max(candidates, key=lambda fit: (fit["totalUnits"], fit["packageCode"]))["packageCode"]
    return {"fits": fits, "recommended": recommended, "tooSmall": too_small}


def _amount(value: Any) -> int | None:
    """The first amount in a confirmed owner value such as 'about 800 rupees', digits of any script; None when there is none."""
    found = _NUMBER.search(to_ascii_digits(str(value or "")))
    return int(float(found.group().replace(",", ""))) if found else None


def owner_inputs_from_pieces(pack: Mapping[str, Any], piece_states: Mapping[str, Any] | None) -> dict[str, dict[str, Any]]:
    """Funnel inputs the owner already confirmed on the puzzle (a piece in place), as owner-confirmed single facts with their evidence."""
    found: dict[str, dict[str, Any]] = {}
    for spec in pack["goals"]["funnel"]["inputs"]:
        state = (piece_states or {}).get(spec.get("pieceId") or "")
        if isinstance(state, Mapping) and state.get("state") == "CONFIRMED" and state.get("evidenceRef"):
            amount = _amount(state.get("value"))
            if amount is not None:
                found[spec["inputId"]] = {"low": amount, "high": amount, "evidenceRef": str(state["evidenceRef"])[:64], "asOf": None}
    return found


def source_rule(pack: Mapping[str, Any], source_id: str | None) -> str:
    """How a source's content may be kept (R058): store, derive only or live only. An unknown source is live only."""
    rules = pack["goals"]["benchmarkSources"]
    for source in rules["sources"]:
        if source["sourceId"] == source_id:
            return str(source["rule"])
    return str(rules["default"])


def _major(pack: Mapping[str, Any]) -> str:
    match = re.match(r"\d+", str(pack.get("packVersion", "0")))
    return match.group() if match else "0"


def season_factors(pack: Mapping[str, Any], as_of: date | None, horizon_days: int) -> list[dict[str, Any]]:
    """One season entry per month of the horizon from the pack calendar; an unknown factor stays unknown (null), never a default."""
    if as_of is None:
        return []
    calendar = {entry["month"]: entry for entry in pack["goals"]["seasonCalendar"]["months"]}
    months = max(1, round(horizon_days / 30))
    entries: list[dict[str, Any]] = []
    for offset in range(months):
        index = as_of.month - 1 + offset
        year, month = as_of.year + index // 12, index % 12 + 1
        factor = calendar[month].get("factor")
        entries.append(
            {
                "month": f"{year:04d}-{month:02d}",
                "low": factor["low"] if isinstance(factor, Mapping) else None,
                "high": factor["high"] if isinstance(factor, Mapping) else None,
                "sourceRef": f"pack:{pack['domain']}@{_major(pack)}#season.{month}",
            }
        )
    return entries


def assemble_request(
    pack: Mapping[str, Any],
    *,
    rung: str,
    request_id: str,
    owner_inputs: Mapping[str, Mapping[str, Any]],
    observed_inputs: Mapping[str, Mapping[str, Any]],
    units: Mapping[str, int | float],
    target: float | None,
    as_of: date | None = None,
    package_code: str = "NONE",
    levers: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """The calculator request of section 6.1 from the pack's funnel and the evidence in hand. For each funnel input the best evidence wins:
    observed, then owner-confirmed, then the pack prior; a prior the pack does not know has null bounds and is never replaced by a default."""
    funnel = pack["goals"]["funnel"]
    spec = funnel["rungs"][rung]
    wanted = [i for stage in spec["stages"] for i in stage["inputIds"]]
    declared = {entry["inputId"]: entry for entry in funnel["inputs"]}
    priors = {entry["priorId"]: entry for entry in pack["goals"]["priors"]["items"]}
    inputs: list[dict[str, Any]] = []
    for input_id in dict.fromkeys(wanted):
        if input_id in observed_inputs:
            item, klass = observed_inputs[input_id], "OBSERVED"
        elif input_id in owner_inputs:
            item, klass = owner_inputs[input_id], "OWNER_CONFIRMED"
        else:
            prior = priors.get(declared[input_id].get("priorId") or "")
            value = prior.get("value") if prior and prior["status"] in ("KNOWN", "DRAFT") else None
            ref_id = f"priors.{prior['priorId']}" if prior else f"inputs.{input_id}"
            inputs.append(
                {
                    "inputId": input_id,
                    "low": value["low"] if isinstance(value, Mapping) else None,
                    "high": value["high"] if isinstance(value, Mapping) else None,
                    "evidenceClass": "ASSUMED",
                    "priorRef": f"pack:{pack['domain']}@{_major(pack)}#{ref_id}",
                    "asOf": (prior or {}).get("source", {}).get("date"),
                }
            )
            continue
        inputs.append(
            {
                "inputId": input_id,
                "low": item["low"],
                "high": item["high"],
                "evidenceClass": klass,
                "evidenceRef": item["evidenceRef"],
                "asOf": item.get("asOf"),
            }
        )
    horizon = int(pack["goals"]["horizonDays"])
    request: dict[str, Any] = {
        "schemaVersion": "1.0",
        "requestId": request_id[:64],
        "tool": "goal.calculate",
        "rung": rung,
        "horizonDays": horizon,
        "metric": {"metricId": spec["metricId"], "unit": spec["unit"]},
        "inputs": inputs,
        "funnel": {
            "funnelRef": f"pack:{pack['domain']}@{_major(pack)}#funnel",
            "stages": spec["stages"],
            "criticalStages": spec["criticalStages"],
            "terms": spec["terms"],
            "capacityModel": spec["capacityModel"],
            "thinEvidenceRule": funnel.get("thinEvidenceRule", "STRICT"),
        },
        "capacity": {
            "packageCode": package_code,
            "source": "marketplace_package",
            "units": [{"componentId": c, "quantity": q, "cadence": "MONTHLY"} for c, q in sorted(units.items())],
        },
        "seasonFactors": season_factors(pack, as_of, horizon),
        "levers": [dict(lever) for lever in levers],
    }
    if target is not None:
        request["target"] = target
        request["bands"] = {"stretchRatio": load_ladder()["fitBands"]["stretchRatio"]}
    return request


__all__ = [
    "assemble_request",
    "calculate",
    "compare_packages",
    "compose_tracks",
    "component_availability",
    "coverage_word",
    "ladder_step",
    "needed_tracks",
    "offered_rung",
    "owner_inputs_from_pieces",
    "package_ranges",
    "package_units",
    "season_factors",
    "source_rule",
    "valid_packages",
]
