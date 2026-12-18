"""The deterministic goal calculator: a funnel of input ranges in, a range with its basis and horizon out. No model, no network, no clock."""

# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.1 to §6.5 (WC220-R026, WC220-R027, WC220-R024)
# Implements: adr/ADR-072-ai-native-trial-evaluation-profile-planner-calculator-hire-order-and-budget.md decision 3 and the pack 5 §5 fallback host
# Constitutional basis: C-001, C-059, C-101
#
# Hosting (ADR-072 decision 3 names a tenth tool, `goal.calculate`, handled in Professional Runtime). This module is the one
# implementation of that tool's request and response and it imports nothing from the agent (the data it needs arrives in the request),
# so the tool handler lifts it unchanged. Until the tenth tool is in the catalogue the agent calls it in process, as the operation-level
# fallback of pack 5 section 5: deterministic code in the adapter, the same request and the same response, trial-safe because it has no
# tool, no network and no write.

from __future__ import annotations

import hashlib
import json
import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

SCHEMA_VERSION = "1.0"
TOOL = "goal.calculate"
METHOD_VERSION = "funnel-ranges@1"
EVIDENCE_CLASSES = ("OBSERVED", "OWNER_CONFIRMED", "BENCHMARK", "ASSUMED")
STRONG_CLASSES = frozenset({"OBSERVED", "OWNER_CONFIRMED", "BENCHMARK"})
FACT_CLASSES = frozenset({"OBSERVED", "OWNER_CONFIRMED"})
WEIGHT_WORDS = {"OBSERVED": "strong", "OWNER_CONFIRMED": "strong", "BENCHMARK": "fair", "ASSUMED": "weak"}
LIKELIHOOD_WORDS = ("FAIRLY_SURE", "POSSIBLE", "A_STRETCH", "NOT_REALISTIC_YET", "NOT_SURE_YET")
MONTHLY_CADENCES = ("MONTHLY", "PER_BILLING_PERIOD")
THIN_EVIDENCE_RULES = ("STRICT", "WIDE_LABELLED")
MAXIMUM_INPUTS = 40
MAXIMUM_PACKAGES = 12
MAXIMUM_UNITS = 24
_ID = re.compile(r"^[a-z][a-z0-9_]{1,40}$")
_COMPONENT = re.compile(r"^[A-Z][A-Z0-9_]{2,63}$")
_UPPER = re.compile(r"^[A-Z][A-Z0-9_]{1,31}$")
_PRIOR_REF = re.compile(r"^pack:[a-z][a-z_]{2,39}@[0-9]+#[A-Za-z0-9_.]{1,64}$")
_MONTH = re.compile(r"^[0-9]{4}-(0[1-9]|1[0-2])$")
_EPSILON = 1e-9


class CalculatorRequestInvalid(ValueError):
    """The request breaks a rule of section 6.1; nothing is calculated and nothing is guessed. `code` is the stable reason."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def _fail(code: str) -> None:
    raise CalculatorRequestInvalid(code)


def _closed(value: Any, where: str, required: Sequence[str], optional: Sequence[str] = ()) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        _fail(f"CALC_{where}_NOT_AN_OBJECT")
    keys = set(value)
    if not set(required) <= keys or not keys <= {*required, *optional}:
        _fail(f"CALC_{where}_NOT_CLOSED")
    return value


def _number(value: Any, code: str, *, nullable: bool = False) -> float | int | None:
    if value is None and nullable:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value or value < 0 or value == math.inf:
        _fail(code)
    return value


def _text(value: Any, code: str, maximum: int = 128) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or "\x00" in value:
        _fail(code)
    return value


def _validate_inputs(raw: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAXIMUM_INPUTS:
        _fail("CALC_INPUTS_INVALID")
    inputs: dict[str, dict[str, Any]] = {}
    for entry in raw:
        if not isinstance(entry, Mapping) or entry.get("evidenceClass") not in EVIDENCE_CLASSES:
            _fail("CALC_EVIDENCE_CLASS_REQUIRED")
        entry = _closed(entry, "INPUT", ("inputId", "low", "high", "evidenceClass"), ("evidenceRef", "priorRef", "asOf", "benchmark"))
        input_id = entry["inputId"]
        if not isinstance(input_id, str) or not _ID.fullmatch(input_id) or input_id in inputs:
            _fail("CALC_INPUT_ID_INVALID")
        low = _number(entry["low"], "CALC_INPUT_NUMBER_INVALID", nullable=True)
        high = _number(entry["high"], "CALC_INPUT_NUMBER_INVALID", nullable=True)
        if (low is None) != (high is None) or (low is not None and low > high):  # type: ignore[operator]
            _fail("CALC_INPUT_NUMBER_INVALID")
        evidence_class = entry["evidenceClass"]
        if evidence_class == "ASSUMED" and (not isinstance(entry.get("priorRef"), str) or not _PRIOR_REF.fullmatch(entry["priorRef"])):
            _fail("CALC_PRIOR_REF_REQUIRED")
        if evidence_class in FACT_CLASSES and low is not None:
            _text(entry.get("evidenceRef"), "CALC_EVIDENCE_REF_REQUIRED", 64)
        if evidence_class in ("ASSUMED", "BENCHMARK") and low is not None and low == high:
            _fail("CALC_RANGE_REQUIRED")
        if evidence_class == "BENCHMARK":
            benchmark = entry.get("benchmark")
            if not isinstance(benchmark, Mapping) or not all(
                isinstance(benchmark.get(name), str) and benchmark[name].strip() for name in ("source", "sourceDate", "licence")
            ):
                _fail("CALC_BENCHMARK_SOURCE_REFUSED")
            if benchmark.get("needsConsent") is not False:
                _fail("CALC_BENCHMARK_NEEDS_CONSENT")
        if entry.get("asOf") is not None:
            _text(entry["asOf"], "CALC_AS_OF_INVALID", 32)
        inputs[input_id] = {
            "inputId": input_id,
            "low": low,
            "high": high,
            "evidenceClass": evidence_class,
            "evidenceRef": entry.get("evidenceRef") or entry.get("priorRef"),
            "asOf": entry.get("asOf"),
        }
    return inputs


def _validate_funnel(raw: Any, inputs: Mapping[str, Any]) -> dict[str, Any]:
    funnel = _closed(raw, "FUNNEL", ("funnelRef", "stages", "criticalStages", "terms"), ("capacityModel", "thinEvidenceRule"))
    _text(funnel["funnelRef"], "CALC_FUNNEL_REF_INVALID", 128)
    stages: dict[str, list[str]] = {}
    for stage in funnel["stages"] if isinstance(funnel["stages"], list) else _fail("CALC_STAGES_INVALID"):
        stage = _closed(stage, "STAGE", ("stageId", "inputIds"))
        if not isinstance(stage["stageId"], str) or not _UPPER.fullmatch(stage["stageId"]) or stage["stageId"] in stages:
            _fail("CALC_STAGES_INVALID")
        ids = stage["inputIds"]
        if not isinstance(ids, list) or not ids or any(i not in inputs for i in ids):
            _fail("CALC_STAGE_INPUT_UNKNOWN")
        stages[stage["stageId"]] = list(ids)
    critical = funnel["criticalStages"]
    if not isinstance(critical, list) or not critical or any(c not in stages for c in critical):
        _fail("CALC_CRITICAL_STAGE_UNKNOWN")
    terms = funnel["terms"]
    if not isinstance(terms, list) or not terms or any(not isinstance(t, list) or not t or any(i not in inputs for i in t) for t in terms):
        _fail("CALC_TERMS_INVALID")
    staged = {i for ids in stages.values() for i in ids}
    if any(i not in staged for term in terms for i in term):
        _fail("CALC_TERMS_INVALID")
    rule = funnel.get("thinEvidenceRule", "STRICT")
    if rule not in THIN_EVIDENCE_RULES:
        _fail("CALC_THIN_EVIDENCE_RULE_INVALID")
    model = funnel.get("capacityModel")
    components: list[dict[str, Any]] = []
    if model is not None:
        model = _closed(model, "CAPACITY_MODEL", ("components",))
        for component in model["components"] if isinstance(model["components"], list) else _fail("CALC_CAPACITY_MODEL_INVALID"):
            component = _closed(component, "CAPACITY_COMPONENT", ("componentId", "unitsForFull"), ("weight",))
            if not isinstance(component["componentId"], str) or not _COMPONENT.fullmatch(component["componentId"]):
                _fail("CALC_CAPACITY_MODEL_INVALID")
            full = _number(component["unitsForFull"], "CALC_CAPACITY_MODEL_INVALID", nullable=True)
            weight = _number(component.get("weight", 1), "CALC_CAPACITY_MODEL_INVALID")
            if (full is not None and full <= 0) or not weight:
                _fail("CALC_CAPACITY_MODEL_INVALID")
            components.append({"componentId": component["componentId"], "unitsForFull": full, "weight": weight})
    return {
        "funnelRef": funnel["funnelRef"],
        "stages": stages,
        "critical": list(critical),
        "terms": [list(t) for t in terms],
        "rule": rule,
        "components": components,
    }


def _validate_capacity(raw: Any) -> dict[str, Any]:
    capacity = _closed(raw, "CAPACITY", ("packageCode", "source", "units"))
    _text(capacity["packageCode"], "CALC_CAPACITY_INVALID", 40)
    _text(capacity["source"], "CALC_CAPACITY_INVALID", 40)
    units = capacity["units"]
    if not isinstance(units, list) or len(units) > MAXIMUM_UNITS:
        _fail("CALC_CAPACITY_INVALID")
    counted: dict[str, int | float] = {}
    uncounted: list[str] = []
    for unit in units:
        unit = _closed(unit, "UNIT", ("componentId", "quantity", "cadence"))
        if not isinstance(unit["componentId"], str) or not _COMPONENT.fullmatch(unit["componentId"]):
            _fail("CALC_CAPACITY_INVALID")
        quantity = _number(unit["quantity"], "CALC_CAPACITY_INVALID")
        if unit["cadence"] in MONTHLY_CADENCES:
            counted[unit["componentId"]] = counted.get(unit["componentId"], 0) + quantity  # type: ignore[operator]
        else:
            # A unit counted on another cadence is never converted by a guess: it can only lower, never lift, the capacity.
            uncounted.append(unit["componentId"])
    return {"packageCode": capacity["packageCode"], "source": capacity["source"], "quantities": counted, "uncounted": sorted(set(uncounted))}


def _validate_season(raw: Any) -> list[dict[str, Any]]:
    if not isinstance(raw, list) or len(raw) > 12:
        _fail("CALC_SEASON_INVALID")
    season: list[dict[str, Any]] = []
    for entry in raw:
        entry = _closed(entry, "SEASON", ("month", "low", "high", "sourceRef"))
        if not isinstance(entry["month"], str) or not _MONTH.fullmatch(entry["month"]):
            _fail("CALC_SEASON_INVALID")
        low = _number(entry["low"], "CALC_SEASON_INVALID", nullable=True)
        high = _number(entry["high"], "CALC_SEASON_INVALID", nullable=True)
        if (low is None) != (high is None) or (low is not None and (low > high or low <= 0)):  # type: ignore[operator]
            _fail("CALC_SEASON_INVALID")
        _text(entry["sourceRef"], "CALC_SEASON_INVALID", 128)
        season.append({"month": entry["month"], "low": low, "high": high})
    return season


def validate_request(request: Any) -> dict[str, Any]:
    """The closed request of section 6.1 as a normalised copy. A number with no evidence class, an assumed input with no pack prior, a
    benchmark with no source, date or licence or that needs consent, an input range that is a single guess: each is refused with its code."""
    top = _closed(
        request,
        "REQUEST",
        ("schemaVersion", "requestId", "tool", "rung", "horizonDays", "metric", "inputs", "funnel", "capacity"),
        ("seasonFactors", "levers", "seed", "target", "bands"),
    )
    if top["schemaVersion"] != SCHEMA_VERSION or top["tool"] != TOOL:
        _fail("CALC_REQUEST_KIND_INVALID")
    _text(top["requestId"], "CALC_REQUEST_ID_INVALID", 64)
    if not isinstance(top["rung"], str) or not _UPPER.fullmatch(top["rung"]):
        _fail("CALC_RUNG_INVALID")
    horizon = top["horizonDays"]
    if isinstance(horizon, bool) or not isinstance(horizon, int) or not 1 <= horizon <= 365:
        _fail("CALC_HORIZON_INVALID")
    metric = _closed(top["metric"], "METRIC", ("metricId", "unit"))
    if not isinstance(metric["metricId"], str) or not _ID.fullmatch(metric["metricId"]) or metric["unit"] not in ("count", "money"):
        _fail("CALC_METRIC_INVALID")
    inputs = _validate_inputs(top["inputs"])
    funnel = _validate_funnel(top["funnel"], inputs)
    capacity = _validate_capacity(top["capacity"])
    season = _validate_season(top.get("seasonFactors", []))
    target = _number(top.get("target"), "CALC_TARGET_INVALID", nullable=True)
    bands = top.get("bands")
    ratio: float | None = None
    if bands is not None:
        bands = _closed(bands, "BANDS", ("stretchRatio",))
        ratio = _number(bands["stretchRatio"], "CALC_BANDS_INVALID")  # type: ignore[assignment]
        if ratio is None or ratio <= 1:
            _fail("CALC_BANDS_INVALID")
    if target is not None and ratio is None:
        _fail("CALC_BANDS_REQUIRED")
    levers: list[dict[str, Any]] = []
    for lever in top.get("levers", []) if isinstance(top.get("levers", []), list) else _fail("CALC_LEVERS_INVALID"):
        lever = _closed(lever, "LEVER", ("leverId", "componentId", "to"))
        if not isinstance(lever["leverId"], str) or not _ID.fullmatch(lever["leverId"]) or lever["componentId"] not in {
            c["componentId"] for c in funnel["components"]
        }:
            _fail("CALC_LEVERS_INVALID")
        levers.append({"leverId": lever["leverId"], "componentId": lever["componentId"], "to": _number(lever["to"], "CALC_LEVERS_INVALID")})
    return {
        "request": top,
        "rung": top["rung"],
        "horizonDays": horizon,
        "metric": dict(metric),
        "inputs": inputs,
        "funnel": funnel,
        "capacity": capacity,
        "season": season,
        "target": target,
        "stretchRatio": ratio,
        "levers": levers,
    }


def _floor(value: float) -> int:
    return int(math.floor(value + _EPSILON))


def _ceil(value: float) -> int:
    return int(math.ceil(value - _EPSILON))


def _relative_width(low: float, high: float) -> float:
    return 0.0 if high + low <= 0 else (high - low) / (high + low)


def _capacity_share(components: Sequence[Mapping[str, Any]], quantities: Mapping[str, float]) -> tuple[float, Mapping[str, Any]] | None:
    """The share of the unconstrained range that the counted units can serve, or None while any unit yield is unknown (never guessed)."""
    if not components or any(c["unitsForFull"] is None for c in components):
        return None
    ratios = {c["componentId"]: min(1.0, quantities.get(c["componentId"], 0) / c["unitsForFull"]) for c in components}
    share = sum(c["weight"] * ratios[c["componentId"]] for c in components) / sum(c["weight"] for c in components)
    limiting = min(components, key=lambda c: (ratios[c["componentId"]], c["componentId"]))
    return share, limiting


def _compute(normal: Mapping[str, Any], quantities: Mapping[str, float]) -> dict[str, Any]:
    inputs, funnel = normal["inputs"], normal["funnel"]
    low = sum(math.prod(inputs[i]["low"] for i in term) for term in funnel["terms"])
    high = sum(math.prod(inputs[i]["high"] for i in term) for term in funnel["terms"])
    season = normal["season"]
    season_applied = bool(season) and all(entry["low"] is not None for entry in season)
    if season_applied:
        low *= sum(entry["low"] for entry in season) / len(season)
        high *= sum(entry["high"] for entry in season) / len(season)
    capacity = _capacity_share(funnel["components"], quantities)
    if capacity is not None:
        low, high = low * capacity[0], high * capacity[0]
    return {"low": _floor(low), "high": _ceil(high), "seasonApplied": season_applied, "capacity": capacity}


def _fit(target: float, low: int, high: int, ratio: float, strong: bool) -> tuple[str, float]:
    """The word a goal gets against a range, and the internal fit score (a position, not a probability: never serialised to a client)."""
    if target <= low:
        word, score = ("FAIRLY_SURE" if strong else "POSSIBLE"), 1.0
    elif target <= high:
        word, score = "POSSIBLE", 1.0 - 0.5 * (target - low) / max(high - low, _EPSILON)
    elif target <= high * ratio:
        word, score = "A_STRETCH", 0.5 - 0.5 * (target - high) / max(high * (ratio - 1), _EPSILON)
    else:
        word, score = "NOT_REALISTIC_YET", 0.0
    return word, round(max(0.0, min(1.0, score)), 3)


def _missing(normal: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Why the evidence is thin: a formula input with no bounds, or a critical stage whose only inputs are assumed (strict rule)."""
    inputs, funnel = normal["inputs"], normal["funnel"]
    missing: list[dict[str, Any]] = []
    ordered_stages = list(funnel["stages"].items())
    used = {i for term in funnel["terms"] for i in term}
    for stage_id, ids in ordered_stages:
        for input_id in ids:
            if input_id in used and inputs[input_id]["low"] is None:
                missing.append({"inputId": input_id, "stageId": stage_id, "reason": "UNKNOWN", "evidenceClass": inputs[input_id]["evidenceClass"]})
    for stage_id in funnel["critical"]:
        ids = funnel["stages"][stage_id]
        if any(inputs[i]["low"] is not None and inputs[i]["evidenceClass"] in STRONG_CLASSES for i in ids):
            continue
        if funnel["rule"] == "WIDE_LABELLED" and all(inputs[i]["low"] is not None for i in ids):
            continue
        for input_id in ids:
            if not any(entry["inputId"] == input_id for entry in missing):
                missing.append({"inputId": input_id, "stageId": stage_id, "reason": "ONLY_ASSUMED", "evidenceClass": inputs[input_id]["evidenceClass"]})
    return missing


def _question(missing: Sequence[Mapping[str, Any]], inputs: Mapping[str, Any]) -> dict[str, Any] | None:
    """The one input that would narrow the most: an unknown one first (its width is unbounded), then the widest assumed one."""
    if not missing:
        return None
    unknown = [entry for entry in missing if inputs[entry["inputId"]]["low"] is None]
    if unknown:
        chosen = unknown[0]
    else:
        chosen = max(missing, key=lambda e: (_relative_width(inputs[e["inputId"]]["low"], inputs[e["inputId"]]["high"]), e["inputId"]))
    return {"inputId": chosen["inputId"], "stageId": chosen["stageId"], "reason": chosen["reason"]}


def calculate(request: Any) -> dict[str, Any]:
    """The response of section 6.2. A range with basis and horizon, never a single number; the same request returns the same response;
    thin evidence returns NOT_ENOUGH_INFORMATION with the missing inputs and the one question that would narrow most."""
    normal = validate_request(request)
    inputs, funnel = normal["inputs"], normal["funnel"]
    digest = "sha256:" + hashlib.sha256(json.dumps(normal["request"], sort_keys=True, ensure_ascii=True, default=str).encode("utf-8")).hexdigest()
    used = [i for i in dict.fromkeys(i for term in funnel["terms"] for i in term)]
    mix = {name: sum(1 for i in used if inputs[i]["evidenceClass"] == name) for name in EVIDENCE_CLASSES}
    basis = [
        {
            "inputId": i,
            "evidenceClass": inputs[i]["evidenceClass"],
            "weightWords": WEIGHT_WORDS[inputs[i]["evidenceClass"]],
            "evidenceRef": inputs[i]["evidenceRef"],
            "asOf": inputs[i]["asOf"],
        }
        for i in used
    ]
    common = {
        "schemaVersion": SCHEMA_VERSION,
        "methodVersion": METHOD_VERSION,
        "metricId": normal["metric"]["metricId"],
        "rung": normal["rung"],
        "evidenceMix": mix,
        "basis": basis,
        "calibration": "STILL_LEARNING",
        "inputsDigest": digest,
    }
    missing = _missing(normal)
    if missing:
        return {
            **common,
            "status": "NOT_ENOUGH_INFORMATION",
            "range": None,
            "likelihoodWord": "NOT_SURE_YET",
            "internal": {"likelihood": None, "renderToOwner": False},
            "missing": missing,
            "nextQuestion": _question(missing, inputs),
            "capacityBound": None,
            "whatIf": [],
            "smallestChange": None,
            "widthDrivers": [],
        }
    quantities = normal["capacity"]["quantities"]
    computed = _compute(normal, quantities)
    low, high = computed["low"], computed["high"]
    if low == high and high != 0 and not all(inputs[i]["evidenceClass"] in FACT_CLASSES for i in used):
        _fail("CALC_RANGE_REQUIRED")
    strong = any(inputs[i]["evidenceClass"] in STRONG_CLASSES for i in used)
    target = normal["target"]
    likelihood: str | None = None
    score: float | None = None
    if target is not None:
        likelihood, score = _fit(target, low, high, normal["stretchRatio"], strong)
    shares = [(_relative_width(inputs[i]["low"], inputs[i]["high"]), i) for i in used]
    drivers = [
        {"inputId": i, "evidenceClass": inputs[i]["evidenceClass"]}
        for width, i in sorted(shares, key=lambda pair: (-pair[0], pair[1]))
        if width > 0
    ][:3]
    if normal["season"] and not computed["seasonApplied"]:
        drivers.append({"inputId": "season", "evidenceClass": "ASSUMED"})
    capacity = computed["capacity"]
    bound: dict[str, Any]
    if capacity is None:
        bound = {"state": "UNKNOWN", "limitedBy": None, "quantityAvailable": None, "uncounted": normal["capacity"]["uncounted"]}
    else:
        limiting = capacity[1]["componentId"]
        bound = {
            "state": "CAPPED" if capacity[0] < 1 else "NOT_BINDING",
            "limitedBy": limiting,
            "quantityAvailable": quantities.get(limiting, 0),
            "uncounted": normal["capacity"]["uncounted"],
        }
    what_if: list[dict[str, Any]] = []
    reaching: list[tuple[float, dict[str, Any]]] = []
    for lever in normal["levers"]:
        after = _compute(normal, {**quantities, lever["componentId"]: lever["to"]})
        current = quantities.get(lever["componentId"], 0)
        what_if.append(
            {
                "leverId": lever["leverId"],
                "change": f"{current} to {lever['to']}",
                "rangeAfter": {"low": after["low"], "high": after["high"]},
            }
        )
        if target is not None and target > high and target <= after["high"]:
            reaching.append((lever["to"] - current, {"leverId": lever["leverId"], "componentId": lever["componentId"], "to": lever["to"]}))
    smallest = min(reaching, key=lambda pair: (pair[0], pair[1]["leverId"]))[1] if reaching else None
    return {
        **common,
        "status": "OK",
        "range": {"metricId": normal["metric"]["metricId"], "low": low, "high": high, "unit": normal["metric"]["unit"], "horizonDays": normal["horizonDays"]},
        "likelihoodWord": likelihood,
        "internal": {"likelihood": score, "renderToOwner": False},
        "missing": [],
        "nextQuestion": None,
        "capacityBound": bound,
        "whatIf": what_if,
        "smallestChange": smallest,
        "widthDrivers": drivers,
        "seasonApplied": computed["seasonApplied"],
    }


def package_ranges(request: Mapping[str, Any], packages: Any) -> dict[str, Any]:
    """Section 6.5: the same inputs and the same method for each published package, changing only the counted units. No factor depends on
    the package; a package can only cap. The units come from the packages the caller read, never from this code."""
    if not isinstance(packages, Sequence) or isinstance(packages, (str, bytes)) or not 0 <= len(packages) <= MAXIMUM_PACKAGES:
        _fail("CALC_PACKAGES_INVALID")
    results = []
    for package in packages:
        components = package.get("components") if isinstance(package, Mapping) else None
        if not isinstance(components, list) or not isinstance(package.get("packageCode"), str):
            _fail("CALC_PACKAGES_INVALID")
        variant = {
            **request,
            "levers": [],
            "capacity": {
                "packageCode": package["packageCode"],
                "source": "marketplace_package",
                "units": [
                    {"componentId": c.get("componentId"), "quantity": c.get("quantity"), "cadence": c.get("cadence")}
                    for c in components
                    if isinstance(c, Mapping)
                ],
            },
        }
        results.append({"packageCode": package["packageCode"], "response": calculate(variant)})
    return {"methodVersion": METHOD_VERSION, "sameMethod": True, "calibration": "STILL_LEARNING", "packages": results}


__all__ = [
    "CalculatorRequestInvalid",
    "EVIDENCE_CLASSES",
    "LIKELIHOOD_WORDS",
    "METHOD_VERSION",
    "calculate",
    "package_ranges",
    "validate_request",
]
