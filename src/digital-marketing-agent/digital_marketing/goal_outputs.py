"""The GOALS, PROFILE, PLAN and PREVIEW output components: closed declarations built from data and counted facts, and the validators that refuse the rest."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.7 (WC220-R024, R026 to R030, R061 pattern)
# Implements: architecture/reference/components/ai-native-trial-workspace-and-output-renderer-build-pack.md §6.2 (OutputDeclaration)
# Constitutional basis: C-001, C-059, C-101
#
# The same additive pattern as the PUZZLE kind: a closed schema (experience-output.v1), an entry in the output catalogue data, a builder and a
# validator. The web draws these declarations; it never receives model-written code. Words come from the agent's data files, and a goal's fit is
# only ever a closed word with reasons (no number about how likely a goal is exists: D14). No price, no capacity and no enquiry number is
# promised: the package recommendation is words, and the package names arrive from the pricing source through the caller.

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from typing import Any

from .goal_data import FITS, fill, load_goal_words, load_ladder, load_tracks, text
from .goal_profile import rating_words
from .puzzle import (
    OUTPUT_STATES,
    SCHEMA_VERSION,
    PuzzleDeclarationInvalid,
    _catalogue_entries,
    _text,
    plain_text,
)

KIND_VERSION = 1
KINDS = {
    "GOALS": "OUR_GOALS",
    "PROFILE": "OUR_BUSINESS_PROFILE",
    "PLAN": "OUR_90_DAYS",
    "PREVIEW": "OUR_FIRST_WEEK",
}
KIND_STATES = {
    "GOALS": ("DRAFT",),
    "PROFILE": ("DRAFT", "WAITING_ON_YOU"),
    "PLAN": ("DRAFT",),
    "PREVIEW": ("PREVIEW",),
}
FIT_ENUM = FITS
CONFIDENCE_ENUM = ("FAIRLY_SURE", "POSSIBLE", "A_STRETCH", "NOT_REALISTIC_YET", "NOT_SURE_YET")
LEVER_ENUM = ("PACKAGE_UNITS", "TIME", "CONNECTION", "FACT")
COVERAGE_ENUM = ("ALL", "MOST", "SOME", "FEW")
TRACK_LEVEL_ENUM = ("ACTING", "WATCHING", "OFF")
MEASURE_KIND_ENUM = ("COUNT", "PERCENT_MORE", "AMOUNT")
_OUTPUT_ID = re.compile(r"^[A-Za-z0-9_.-]{3,64}$")
_CODE = re.compile(r"^[a-z][a-z0-9_.]{2,63}$")
_ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_DATE = re.compile(r"^[0-9]{4}-[0-9]{2}(-[0-9]{2})?$")
_URL = re.compile(r"^https://[^\s<>]{1,200}$")
_PACKAGE = re.compile(r"^[A-Za-z0-9_-]{1,32}$")


class GoalOutputInvalid(PuzzleDeclarationInvalid):
    """A GOALS, PROFILE, PLAN or PREVIEW declaration is not the closed shape; nothing is stored or drawn from it."""


# ---- the closed shapes (the JSON schema experience-output.v1 carries the same shapes) ----


def _t(maximum: int = 240, nullable: bool = False) -> tuple[Any, ...]:
    return ("text", maximum, nullable)


def _i(low: int, high: int, nullable: bool = False) -> tuple[Any, ...]:
    return ("int", low, high, nullable)


def _e(values: Sequence[Any], nullable: bool = False) -> tuple[Any, ...]:
    return ("enum", tuple(values), nullable)


def _l(item: Any, low: int, high: int) -> tuple[Any, ...]:
    return ("list", item, low, high)


def _o(required: Mapping[str, Any], optional: Mapping[str, Any] | None = None, nullable: bool = False) -> tuple[Any, ...]:
    return ("obj", dict(required), dict(optional or {}), nullable)


TEXT, NTEXT, LONG = _t(), _t(240, True), _t(600)
CODE, ID, NID, DATE = ("code",), ("id",), ("id", True), ("date",)
NDATE = ("date", True)
FALSE, TRUE = ("const", False), ("const", True)
BOOL = ("bool",)

RATING = _o({"low": _i(0, 5), "high": _i(0, 5), "scaleMax": _i(5, 5), "words": TEXT})
URL = ("url",)
RECOMMENDATION = _o(
    {
        "recommendedCode": _t(40, True),
        "pickText": TEXT,
        "fits": _l(
            _o(
                {
                    "packageCode": _t(40),
                    "name": _t(40),
                    "fitWord": _e(FIT_ENUM),
                    "fitText": TEXT,
                    "coverageWord": _e(COVERAGE_ENUM),
                    "coverageText": TEXT,
                    "isPick": BOOL,
                }
            ),
            0,
            12,
        ),
        "why": _l(TEXT, 0, 6),
        "tooSmall": BOOL,
        "tooSmallText": NTEXT,
        "disclaimer": TEXT,
    },
    nullable=True,
)
BENCHMARK_NOTE = _o(
    {
        "key": CODE,
        "text": TEXT,
        "context": _l(_o({"itemId": ID, "text": TEXT, "source": TEXT, "url": URL, "retrievedOn": DATE, "licence": TEXT}), 0, 3),
    }
)
GOAL_ITEM = _o(
    {
        "goalId": ID,
        "measureId": ID,
        "text": TEXT,
        "status": _e(("PROPOSED", "CONFIRMED")),
        "statusText": TEXT,
        "target": _o({"amount": _i(1, 10**9), "kind": _e(MEASURE_KIND_ENUM), "text": TEXT}),
        "byWhen": _o({"horizonDays": _i(1, 365), "text": TEXT}),
        "whereNow": _o({"state": _e(("OBSERVED", "OWNER_CONFIRMED", "UNKNOWN")), "text": TEXT}),
        "fit": _e(FIT_ENUM),
        "fitWord": _t(80),
        "basis": ("const", "JUDGEMENT"),
        "reasons": _l(_o({"text": TEXT, "evidenceRef": _t(80)}), 1, 6),
        "assumptions": _l(_o({"id": ID, "text": TEXT, "pieceId": NID}), 0, 4),
        "whatWouldChange": _l(_o({"lever": _e(LEVER_ENUM), "text": TEXT}), 0, 4),
        "firstSteps": _l(_o({"text": TEXT}), 1, 3),
        "needs": _l(TEXT, 0, 6),
        "evidence": _o({"quote": TEXT, "source": _e(("OWNER_WORDS",))}),
        "reframe": _o(
            {
                "text": TEXT,
                "stages": _l(_o({"rungId": _e(("FOUND", "TRUSTED", "ENQUIRIES", "BOOKINGS", "REVENUE")), "label": TEXT}), 1, 5),
            },
            nullable=True,
        ),
        "locked": FALSE,
    },
    {
        "question": _o({"pieceId": NID, "text": TEXT, "reasonKey": CODE, "skippable": BOOL}),
        "benchmarkNote": BENCHMARK_NOTE,
    },
)
GOALS_DATA = _o(
    {
        "stage": _e(("EMPTY", "PROPOSED", "CONFIRMED")),
        "goals": _l(GOAL_ITEM, 0, 8),
        "confirmation": _o({"state": _e(("NOT_ASKED", "ASKED", "CONFIRMED")), "text": TEXT}),
        "nextQuestion": _o({"key": CODE, "text": TEXT}, nullable=True),
    },
    {"empty": _o({"title": TEXT, "hint": LONG, "examples": _l(TEXT, 0, 5)})},
)
SIGNAL = _o(
    {
        "signalId": ID,
        "label": TEXT,
        "mode": _e(("OUTSIDE", "INSIDE")),
        "rating": _o({"low": _i(0, 5), "high": _i(0, 5), "words": TEXT}, nullable=True),
        "readText": TEXT,
        "evidence": NTEXT,
        "source": _t(80, True),
        "asOf": _t(32, True),
        "lift": TEXT,
    }
)
DIMENSION = _o(
    {
        "dimensionId": ID,
        "name": TEXT,
        "trackRef": _t(40),
        "rating": _o({"low": _i(0, 5), "high": _i(0, 5), "scaleMax": _i(5, 5), "words": TEXT}, nullable=True),
        "ratingText": TEXT,
        "evidenceCounts": _o(
            {"outside": _i(0, 20), "inside": _i(0, 20), "connected": _i(0, 20), "outsideText": TEXT, "insideText": TEXT}
        ),
        "signals": _l(SIGNAL, 0, 8),
        "isLeak": BOOL,
    }
)
PROFILE_DATA = _o(
    {
        "state": _e(("NOT_READY", "READY_TO_RUN", "READY")),
        "intro": LONG,
        "requirements": _l(_o({"key": CODE, "text": TEXT, "met": BOOL}), 0, 6),
        "level": _o(
            {
                "low": _i(0, 5),
                "high": _i(0, 5),
                "scaleMax": _i(5, 5),
                "words": TEXT,
                "confidenceWord": _e(CONFIDENCE_ENUM),
                "confidenceText": TEXT,
            },
            nullable=True,
        ),
        "dimensions": _l(DIMENSION, 0, 4),
        "leak": _o(
            {"dimensionId": ID, "text": TEXT, "confidenceWord": _e(CONFIDENCE_ENUM), "confidenceText": TEXT}, nullable=True
        ),
        "recommendation": RECOMMENDATION,
        "calibrationText": TEXT,
    },
    {"benchmarkNote": BENCHMARK_NOTE},
)
PLAN_DATA = _o(
    {
        "label": _e(("PROPOSAL",)),
        "labelText": TEXT,
        "locked": FALSE,
        "goalLine": TEXT,
        "horizon": _o({"days": _i(1, 365), "text": TEXT}),
        "tracks": _l(
            _o(
                {
                    "trackRef": _t(40),
                    "dimensionId": ID,
                    "label": TEXT,
                    "level": _e(TRACK_LEVEL_ENUM),
                    "levelText": TEXT,
                    "reasonText": NTEXT,
                    "needs": _l(TEXT, 0, 4),
                }
            ),
            0,
            4,
        ),
        "calibrationText": TEXT,
        "needsFromUs": _l(TEXT, 0, 8),
        "recommendation": RECOMMENDATION,
    },
    {"benchmarkNote": BENCHMARK_NOTE},
)
PREVIEW_DATA = _o(
    {
        "label": _e(("PREVIEW",)),
        "labelText": TEXT,
        "published": FALSE,
        "consumesUnit": FALSE,
        "week": _l(
            _o({"day": _i(1, 7), "date": NDATE, "channel": _t(40), "channelLabel": TEXT, "themeText": TEXT, "itemId": NID}),
            0,
            7,
        ),
        "drafts": _l(
            _o(
                {
                    "itemId": ID,
                    "day": _i(1, 7),
                    "channel": _t(40),
                    "channelLabel": TEXT,
                    "title": TEXT,
                    "text": LONG,
                    "claimsCheck": _e(("PASSED",)),
                    "fitCheck": _e(("PASSED",)),
                    "learnedFromUs": _l(TEXT, 0, 3),
                }
            ),
            0,
            3,
        ),
        "learned": _l(TEXT, 0, 8),
    }
)
DATA_SHAPES = {"GOALS": GOALS_DATA, "PROFILE": PROFILE_DATA, "PLAN": PLAN_DATA, "PREVIEW": PREVIEW_DATA}


def _check(value: Any, spec: tuple[Any, ...], where: str) -> None:
    kind = spec[0]
    nullable = {"text": 2, "int": 3, "enum": 2, "id": 1, "date": 1, "obj": 3}.get(kind)
    if value is None and nullable is not None and len(spec) > nullable and spec[nullable]:
        return
    if kind == "text":
        try:
            _text(value, where, spec[1])
        except GoalOutputInvalid:
            raise
        except PuzzleDeclarationInvalid as error:
            raise GoalOutputInvalid(str(error)) from error
    elif kind == "int":
        if isinstance(value, bool) or not isinstance(value, int) or not spec[1] <= value <= spec[2]:
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_NUMBER_INVALID")
    elif kind == "bool":
        if not isinstance(value, bool):
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_BOOL_INVALID")
    elif kind == "const":
        if value != spec[1] or type(value) is not type(spec[1]):
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_CONSTANT_BROKEN")
    elif kind == "url":
        if not isinstance(value, str) or not _URL.fullmatch(value):
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_URL_INVALID")
    elif kind == "enum":
        if value not in spec[1]:
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_VALUE_INVALID")
    elif kind == "code":
        if not isinstance(value, str) or not _CODE.fullmatch(value):
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_CODE_INVALID")
    elif kind == "id":
        if not isinstance(value, str) or not _ID.fullmatch(value):
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_ID_INVALID")
    elif kind == "date":
        if not isinstance(value, str) or not _DATE.fullmatch(value):
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_DATE_INVALID")
    elif kind == "list":
        if not isinstance(value, list) or not spec[2] <= len(value) <= spec[3]:
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_LIST_INVALID")
        for item in value:
            _check(item, spec[1], where)
    elif kind == "obj":
        required, optional = spec[1], spec[2]
        if not isinstance(value, Mapping) or not set(required) <= set(value) or not set(value) <= {*required, *optional}:
            raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_NOT_CLOSED")
        for name, child in value.items():
            _check(child, required.get(name) or optional[name], f"{where}_{name.upper()}")
    else:  # pragma: no cover - the shapes above are the only ones
        raise GoalOutputInvalid(f"GOAL_OUTPUT_{where}_SHAPE_UNKNOWN")


def _point_ids(kind: str, data: Mapping[str, Any]) -> set[str]:
    if kind == "GOALS":
        return {goal["goalId"] for goal in data["goals"]} | {a["id"] for goal in data["goals"] for a in goal["assumptions"]}
    if kind == "PROFILE":
        return {d["dimensionId"] for d in data["dimensions"]} | {
            package_point_id(f["packageCode"]) for f in (data["recommendation"] or {}).get("fits", [])
        }
    if kind == "PLAN":
        return {track["dimensionId"] for track in data["tracks"]}
    return {draft["itemId"] for draft in data["drafts"]}


def package_point_id(package_code: str) -> str:
    """The pointing target id of a package card: lower-case and bounded so it is a valid target id for every code the pricing source holds."""
    return ("pk_" + re.sub(r"[^a-z0-9]+", "_", package_code.lower()))[:32]


def validate_goal_declaration(declaration: Any) -> dict[str, Any]:
    """Refuse anything but the closed shape of one of the four kinds: another kind, an undeclared component, an extra key (an action, a script),
    a locked goal in a trial, a preview that claims to be published or to use a unit, markup, or a likelihood that is not one of the closed words."""
    required = (
        "schemaVersion",
        "outputId",
        "componentId",
        "componentKind",
        "kindVersion",
        "state",
        "title",
        "data",
        "pointTargets",
        "fallback",
    )
    if not isinstance(declaration, Mapping) or set(declaration) != set(required):
        raise GoalOutputInvalid("GOAL_OUTPUT_NOT_CLOSED")
    kind = declaration["componentKind"]
    if (
        declaration["schemaVersion"] != SCHEMA_VERSION
        or kind not in KINDS
        or declaration["kindVersion"] != KIND_VERSION
        or declaration["componentId"] != KINDS[kind]
    ):
        raise GoalOutputInvalid("GOAL_OUTPUT_KIND_NOT_DECLARED")
    if (declaration["componentId"], kind, KIND_VERSION) not in _catalogue_entries():
        raise GoalOutputInvalid("GOAL_OUTPUT_COMPONENT_NOT_IN_CATALOGUE")
    if (
        not isinstance(declaration["outputId"], str)
        or not _OUTPUT_ID.fullmatch(declaration["outputId"])
        or declaration["state"] not in OUTPUT_STATES
        or declaration["state"] not in KIND_STATES[kind]
    ):
        raise GoalOutputInvalid("GOAL_OUTPUT_OUTPUT_INVALID")
    _check(declaration["title"], _o({"key": CODE, "text": TEXT}), "TITLE")
    _check(declaration["data"], DATA_SHAPES[kind], "DATA")
    ids = _point_ids(kind, declaration["data"])
    _check(declaration["pointTargets"], _l(_o({"targetId": ID, "label": TEXT}), 0, 64), "POINT_TARGETS")
    if any(target["targetId"] not in ids for target in declaration["pointTargets"]):
        raise GoalOutputInvalid("GOAL_OUTPUT_POINT_TARGET_UNKNOWN")
    _check(declaration["fallback"], _l(_o({"type": _e(("TEXT",)), "data": _o({"text": TEXT})}), 1, 3), "FALLBACK")
    return dict(declaration)


# ---- the builders ----


def _digest(data: Mapping[str, Any]) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=True).encode("utf-8")).hexdigest()[:12]


def _declare(
    kind: str,
    state: str,
    title: Mapping[str, Any],
    data: dict[str, Any],
    targets: list[tuple[str, str]],
    fallback: str,
    language: str,
) -> dict[str, Any]:
    declaration = {
        "schemaVersion": SCHEMA_VERSION,
        "outputId": f"out_{kind.lower()}_{_digest(data)}",
        "componentId": KINDS[kind],
        "componentKind": kind,
        "kindVersion": KIND_VERSION,
        "state": state,
        "title": {"key": title["key"], "text": text(title, language)},
        "data": data,
        "pointTargets": [{"targetId": identifier, "label": plain_text(label)} for identifier, label in targets],
        "fallback": [{"type": "TEXT", "data": {"text": plain_text(fallback)}}],
    }
    return validate_goal_declaration(declaration)


def fit_text(word: str, language: str = "en") -> str:
    """The closed fit word of a goal judgement as the owner reads it."""
    return text(load_ladder()["fitWords"][word], language, 80)


def confidence_text(word: str, language: str = "en") -> str:
    """The closed confidence word of the business profile reading (never a goal's fit)."""
    return text(load_ladder()["confidenceWords"][word], language, 80)


def coverage_text(word: str, language: str = "en") -> str:
    return text(load_ladder()["coverageWords"][word], language, 80)


def goal_target_text(goal: Mapping[str, Any], measure: Mapping[str, Any], language: str = "en") -> str:
    words = load_goal_words()["texts"]
    amount = f"{int(goal['amount']):,}" if goal["kind"] == "AMOUNT" else str(int(goal["amount"]))
    return fill(
        text(words[f"target.{goal['kind']}"], language),
        {"n": amount, "short": text(measure["short"], language, 60), "perMonth": text(measure["perMonth"], language, 60)},
    )


def build_goals_declaration(
    views: Sequence[Mapping[str, Any]],
    *,
    awaiting: str,
    next_question: Mapping[str, Any] | None,
    language: str = "en",
) -> dict[str, Any]:
    """The GOALS component (section 6.7 of pack 9): the owner's goals parsed from their words, each judged in words (a fit, reasons tied to
    evidence, assumptions the owner can correct, what would change the fit, first steps and, where needed, the one question), what it needs,
    and its status. A goal is PROPOSED until a confirmation turn; in a trial nothing locks (locked is always false). The judgement is a
    word and reasons: no number about how likely a goal is exists in the declaration (D14)."""
    words = load_goal_words()["texts"]
    items: list[dict[str, Any]] = []
    for view in views:
        goal, measure, judgement = view["goal"], view["measure"], view["judgement"]
        status = goal["status"]
        where = view["whereNow"]
        reframe = view.get("reframe")
        optional: dict[str, Any] = {}
        if judgement.get("question"):
            question = judgement["question"]
            optional["question"] = {
                "pieceId": question["pieceId"],
                "text": plain_text(question["text"]),
                "reasonKey": question["reasonKey"],
                "skippable": bool(question["skippable"]),
            }
        if view.get("benchmark"):
            optional["benchmarkNote"] = dict(view["benchmark"])
        items.append(
            {
                **optional,
                "goalId": goal["goalId"],
                "measureId": goal["measureId"],
                "text": goal_target_text(goal, measure, language),
                "status": status,
                "statusText": text(words[f"status.{status}"], language),
                "target": {
                    "amount": int(goal["amount"]),
                    "kind": goal["kind"],
                    "text": goal_target_text(goal, measure, language),
                },
                "byWhen": {"horizonDays": int(goal["horizonDays"]), "text": text(words["byWhen"], language)},
                "whereNow": {
                    "state": where["class"] or "UNKNOWN",
                    "text": fill(
                        text(words[f"whereNow.{where['class'] or 'UNKNOWN'}"], language),
                        {"n": where.get("amount"), "short": text(measure["short"], language, 60)},
                    ),
                },
                "fit": judgement["fit"],
                "fitWord": fit_text(judgement["fit"], language),
                "basis": "JUDGEMENT",
                "reasons": [
                    {"text": plain_text(reason["text"]), "evidenceRef": plain_text(reason["evidenceRefs"][0], 80)}
                    for reason in judgement["reasons"]
                ],
                "assumptions": [
                    {"id": item["id"], "text": plain_text(item["text"]), "pieceId": item["pieceId"]}
                    for item in judgement["assumptions"]
                ],
                "whatWouldChange": [
                    {"lever": change["lever"], "text": plain_text(change["text"])} for change in judgement["whatWouldChange"]
                ],
                "firstSteps": [{"text": plain_text(step["text"])} for step in judgement["firstSteps"]],
                "needs": view["needs"],
                "evidence": {"quote": plain_text(goal["quote"], 240), "source": "OWNER_WORDS"},
                "reframe": reframe,
                "locked": False,
            }
        )
    stage = "EMPTY" if not items else ("CONFIRMED" if all(item["status"] == "CONFIRMED" for item in items) else "PROPOSED")
    confirmation = {
        "EMPTY": "NOT_ASKED",
        "PROPOSED": "ASKED" if awaiting == "CONFIRMATION" else "NOT_ASKED",
        "CONFIRMED": "CONFIRMED",
    }[stage]
    data: dict[str, Any] = {
        "stage": stage,
        "goals": items,
        "confirmation": {"state": confirmation, "text": text(words[f"confirmation.{confirmation}"], language)},
        "nextQuestion": {"key": next_question["key"], "text": plain_text(next_question["text"])} if next_question else None,
    }
    if stage == "EMPTY":
        data["empty"] = {
            "title": text(words["empty.title"], language),
            "hint": text(words["empty.hint"], language, 600),
            "examples": [text(example, language) for example in words["empty.examples"]],
        }
    fallback_key = {"EMPTY": "fallback.empty", "PROPOSED": "fallback.goals", "CONFIRMED": "fallback.confirmed"}[stage]
    return _declare(
        "GOALS",
        "DRAFT",
        words["title"],
        data,
        [
            *[(item["goalId"], item["text"]) for item in items],
            *[(a["id"], a["text"]) for item in items for a in item["assumptions"]],
        ],
        fill(text(words[fallback_key], language), {"count": len(items)}),
        language,
    )


def build_recommendation(comparison: Mapping[str, Any], pack: Mapping[str, Any], language: str = "en") -> dict[str, Any] | None:
    """The package fit in words only (R064): a fit word and a coverage word per package, the pick, and why. No price, no capacity, no number."""
    fits = comparison["fits"]
    texts = pack["profile"]["texts"]
    tracks = {t["trackRef"]: t for t in load_tracks()["tracks"]}
    if not fits:
        return None
    pick = next((fit for fit in fits if fit["packageCode"] == comparison["recommended"]), None)

    def names(refs: Sequence[str]) -> str:
        return ", ".join(text(tracks[ref]["label"], language, 60) for ref in refs)

    why: list[str] = []
    if pick:
        for key, refs in (("why.acting", pick["acting"]), ("why.watching", pick["watching"]), ("why.off", pick["off"])):
            if refs:
                why.append(fill(text(texts[key], language), {"tracks": names(refs)}))
    else:
        why.append(text(texts["why.none"], language))
    too_small = bool(comparison["tooSmall"])
    return {
        "recommendedCode": comparison["recommended"],
        "pickText": text(texts["recommendation.pick"], language, 60),
        "fits": [
            {
                "packageCode": fit["packageCode"],
                "name": fit["name"],
                "fitWord": fit["fitWord"],
                "fitText": fit_text(fit["fitWord"], language),
                "coverageWord": fit["coverageWord"],
                "coverageText": coverage_text(fit["coverageWord"], language),
                "isPick": fit["packageCode"] == comparison["recommended"],
            }
            for fit in fits
        ],
        "why": why[:6],
        "tooSmall": too_small,
        "tooSmallText": text(texts["tooSmall"], language) if too_small else None,
        "disclaimer": text(texts["recommendation.disclaimer"], language),
    }


def build_profile_declaration(
    pack: Mapping[str, Any],
    gate: Mapping[str, Any],
    computed: Mapping[str, Any] | None,
    recommendation: Mapping[str, Any] | None,
    *,
    language: str = "en",
    benchmark: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """The PROFILE component: four dimensions rated as ranges in words on a 0 to 5 scale, how much was read from outside and how much needs a
    connection, the leak and the confidence. Until the owner agrees and the data exists it is a WAITING_ON_YOU list of what is needed.
    A benchmarkNote is present only where a benchmark-class figure is used (R066)."""
    texts = pack["profile"]["texts"]
    scale = int(pack["profile"]["scaleMax"])
    requirement_keys = {"induction": "requirement.induction", "goals": "requirement.goals", "agreed": "requirement.agreed"}
    requirements = [
        {"key": f"profile.req.{item['key']}", "text": text(texts[requirement_keys[item["key"]]], language), "met": item["met"]}
        for item in gate["requirements"]
    ]
    base: dict[str, Any] = {
        "requirements": requirements,
        "calibrationText": text(texts["calibration"], language),
        "level": None,
        "dimensions": [],
        "leak": None,
        # WC236-R012: the diagnosis (level, dimensions, leak and their reasons) is always stated before the package fit, in the data's own order too.
        "recommendation": None,
    }
    if not gate["canRun"] or computed is None:
        ready_to_run = all(item["met"] for item in gate["requirements"][:2])
        data = {
            **base,
            "state": "READY_TO_RUN" if ready_to_run else "NOT_READY",
            "intro": text(texts["ready" if ready_to_run else "notReady"], language, 600),
        }
        return _declare("PROFILE", "WAITING_ON_YOU", pack["profile"]["texts"]["title"], data, [], str(data["intro"]), language)
    dimensions: list[dict[str, Any]] = []
    for entry in computed["dimensions"]:
        dimension = entry["dimension"]
        rating = None
        if entry["low"] is not None:
            rating = {
                "low": entry["low"],
                "high": entry["high"],
                "scaleMax": scale,
                "words": rating_words(pack, entry["low"], entry["high"]),
            }
        signals = []
        for pair in entry["signals"]:
            signal, reading = pair["signal"], pair["reading"]
            signals.append(
                {
                    "signalId": signal["signalId"],
                    "label": text(signal["label"], language, 80),
                    "mode": signal["mode"],
                    "rating": {
                        "low": reading["rating"],
                        "high": reading["rating"],
                        "words": rating_words(pack, reading["rating"], reading["rating"]),
                    }
                    if reading
                    else None,
                    "readText": plain_text(reading["evidence"])
                    if reading and reading["evidence"]
                    else text(texts["signalNeedsConnection" if signal["mode"] == "INSIDE" else "signalNotRead"], language),
                    "evidence": reading["evidence"] if reading else None,
                    "source": reading["source"] if reading else None,
                    "asOf": reading["asOf"] if reading else None,
                    "lift": text(signal["lift"], language),
                }
            )
        counts = entry["counts"]
        dimensions.append(
            {
                "dimensionId": dimension["dimensionId"],
                "name": text(dimension["name"], language, 60),
                "trackRef": dimension["trackRef"],
                "rating": rating,
                "ratingText": rating["words"] if rating else text(texts["signalNotRead"], language),
                "evidenceCounts": {
                    **counts,
                    "outsideText": text(texts["outside"], language, 60),
                    "insideText": text(texts["inside"], language, 60),
                },
                "signals": signals,
                "isLeak": dimension["dimensionId"] == computed["leak"],
            }
        )
    level = computed["level"]
    confidence = computed["confidence"]
    leak_dimension = next((d for d in dimensions if d["isLeak"]), None)
    data = {
        **base,
        "state": "READY",
        "intro": text(texts["ready"], language, 600),
        "level": None
        if level is None
        else {
            "low": level["low"],
            "high": level["high"],
            "scaleMax": scale,
            "words": rating_words(pack, level["low"], level["high"]),
            "confidenceWord": confidence,
            "confidenceText": confidence_text(confidence, language),
        },
        "dimensions": dimensions,
        "leak": None
        if leak_dimension is None
        else {
            "dimensionId": leak_dimension["dimensionId"],
            "text": fill(text(texts["leak"], language), {"dimension": leak_dimension["name"]}),
            "confidenceWord": confidence,
            "confidenceText": confidence_text(confidence, language),
        },
        # Only a diagnosis that was made (a level or a leak, with its reasons above) may be followed by a statement about the package.
        "recommendation": dict(recommendation) if recommendation and (level is not None or leak_dimension is not None) else None,
    }
    if benchmark:
        data["benchmarkNote"] = dict(benchmark)
    targets = [(d["dimensionId"], f"{d['name']}: {d['ratingText']}") for d in dimensions]
    if data["recommendation"]:
        targets += [
            (package_point_id(f["packageCode"]), f"{f['name']} package, {f['fitText']} for our goal")
            for f in recommendation["fits"]
        ]
    fallback = data["leak"]["text"] if data["leak"] else text(texts["leakNone"], language)
    return _declare("PROFILE", "DRAFT", texts["title"], data, targets, fallback, language)


def build_plan_declaration(
    pack: Mapping[str, Any],
    *,
    goal_lines: Sequence[str],
    composition: Sequence[Mapping[str, Any]],
    recommendation: Mapping[str, Any] | None,
    needs_from_us: Sequence[str],
    language: str = "en",
    benchmark: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """The PLAN component, "Our 90 days": the goal in one line, three or four tracks (Acting, Watching or Off from the counted units), what we
    need and the package view in words. It is labelled a proposal and nothing in it locks (R029). The tracks show stage names, never skill ids.
    There is no range, curve or likelihood here (D14): the judgement lives on each goal. A benchmarkNote (the one customer line and the dated
    context items) is present only where a reason cites a contextual benchmark (R066)."""
    tracks_data = load_tracks()
    tracks = {t["trackRef"]: t for t in tracks_data["tracks"]}
    texts = tracks_data["texts"]
    ladder = load_ladder()
    proposal = text(texts["proposalLabel"], language)
    items: list[dict[str, Any]] = []
    for entry in composition:
        track = tracks[entry["trackRef"]]
        items.append(
            {
                "trackRef": entry["trackRef"],
                "dimensionId": entry["dimensionId"],
                "label": text(track["label"], language, 60),
                "level": entry["level"],
                "levelText": text(texts[f"level.{entry['level']}"], language, 80),
                "reasonText": text(texts[f"reason.{entry['reason']}"], language) if entry["say"] and entry["reason"] else None,
                "needs": [text(need, language) for need in track["needs"]] if entry["level"] != "OFF" else [],
            }
        )
    data = {
        "label": "PROPOSAL",
        "labelText": text(texts["proposalLabel"], language),
        "locked": False,
        "goalLine": " and ".join(goal_lines[:2]) if goal_lines else text(texts["planGoalNone"], language),
        "horizon": {"days": int(pack["goals"]["horizonDays"]), "text": text(texts["horizon"], language, 40)},
        "tracks": items,
        "calibrationText": text(ladder["texts"]["calibration"], language),
        "needsFromUs": [plain_text(need) for need in needs_from_us][:8],
        "recommendation": dict(recommendation) if recommendation else None,
    }
    if benchmark:
        data["benchmarkNote"] = dict(benchmark)
    return _declare(
        "PLAN",
        "DRAFT",
        texts["planTitle"],
        data,
        [(item["dimensionId"], item["label"]) for item in items],
        f"{data['goalLine']}. {proposal}.",
        language,
    )


def build_preview_declaration(
    pack: Mapping[str, Any],
    preview: Mapping[str, Any],
    lessons: Sequence[Mapping[str, Any]],
    *,
    language: str = "en",
) -> dict[str, Any]:
    """The PREVIEW component: the first week's calendar and two or three drafts, state PREVIEW. A preview is never published and uses no
    package unit; both are fixed false in the closed shape, and a draft that failed its claims or fit check is never in it."""
    texts = pack["preview"]["texts"]
    data = {
        "label": "PREVIEW",
        "labelText": text(texts["label"], language),
        "published": False,
        "consumesUnit": False,
        "week": preview["week"],
        "drafts": [
            {
                "itemId": draft["itemId"],
                "day": draft["day"],
                "channel": draft["channel"],
                "channelLabel": draft["channelLabel"],
                "title": plain_text(draft["title"]),
                "text": plain_text_keep_lines(draft["text"]),
                "claimsCheck": draft["claimsCheck"],
                "fitCheck": draft["fitCheck"],
                "learnedFromUs": [plain_text(line) for line in draft["learnedFromUs"]][:3],
            }
            for draft in preview["drafts"]
        ],
        "learned": [plain_text(str(lesson["text"])) for lesson in lessons][:8],
    }
    return _declare(
        "PREVIEW",
        "PREVIEW",
        texts["title"],
        data,
        [(draft["itemId"], draft["title"]) for draft in data["drafts"]],
        text(texts["fallback"], language),
        language,
    )


def plain_text_keep_lines(value: str, maximum: int = 600) -> str:
    """Inert text for a draft: no markup or link syntax (as `plain_text`), keeping the line break before the hashtags."""
    lines = [plain_text(line, maximum) for line in str(value).split("\n")]
    return "\n".join(line for line in lines if line)[:maximum]


__all__ = [
    "KINDS",
    "GoalOutputInvalid",
    "build_goals_declaration",
    "build_plan_declaration",
    "build_preview_declaration",
    "build_profile_declaration",
    "build_recommendation",
    "confidence_text",
    "fit_text",
    "goal_target_text",
    "package_point_id",
    "validate_goal_declaration",
]
