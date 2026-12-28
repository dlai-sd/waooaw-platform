# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.6 and P4.7 (WC229-R046, WC229-R047; CT-L06, CT-L07, CT-F28, AC120 to AC130)
# Constitutional basis: C-049, C-059, C-063
"""What a lesson is worth, and whether applying it helped.

Two questions kept apart and both answered from data, never from a citation.

1. STANDING: may this lesson be applied now? A lesson is usable only when it is linked to a reconciled, platform-derived outcome, is not stated to be an owner
   preference (a preference is never performance evidence; a kind the ledger does not record is disclosed as KIND_NOT_RECORDED, not asserted), is backed by
   established independent evidence for the strength of what it claims (independence comes from structured records, never from wording; where it cannot be
   established it is unknown, not counted), has not expired, been erased, contradicted or superseded, and its attribution is known. Anything else is withheld with a closed reason, and a
   contradicted lesson is marked for a retest or a successor rather than silently kept.
2. IMPROVEMENT: did the work that applied it do better? An application record is written when the proposal is made (the lesson, the work, the baseline and the
   goal revision and context it was made under). Improvement is assessed only from LATER independent outcomes of the same metric, unit and population against
   that baseline, and only when the goal revision and context match and the change is larger than the baseline's own spread. A citation alone is never an
   improvement, and an association is never called a cause.

Five things are kept distinct and none is assumed from another: a lesson was RETRIEVED (served with the request), APPLIED to a proposal (an application record exists),
EXECUTED (the proposed work was carried out), had an OUTCOME OBSERVED (later independent results of the same thing), and IMPROVEMENT was DEMONSTRATED (the assessment
says so). `learning_stage` reads which of these the facts support; each is derived from its own fact, so they are connected through data and not through a
prescribed sequence: an outcome with no application record stays an outcome, and an application with no execution never demonstrates anything.

The numbers and the method are not defined here: they are the proposed, UNAPPROVED assumptions in `learning-assessment-rules.v1.json`, read through `LearningRules`
and replaceable per call. Nothing here names a profession, a metric or a channel, and nothing here deletes or rewrites a lesson.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any

from intelligence.measurement import Measurement, compare

# Lesson standing
USABLE = "USABLE"
WITHHELD = "WITHHELD"
KIND_PERFORMANCE = "PERFORMANCE_HYPOTHESIS"
KIND_PREFERENCE = "OWNER_PREFERENCE"

NOT_RECONCILED = "NOT_RECONCILED"
NOT_PERFORMANCE_EVIDENCE = "OWNER_PREFERENCE_NOT_PERFORMANCE_EVIDENCE"
CAUSAL_CLAIM_NEEDS_MORE_EVIDENCE = "CAUSAL_CLAIM_NEEDS_MORE_EVIDENCE"
CONTRADICTED_RETEST = "CONTRADICTED_RETEST_OR_SUPERSEDE"
SUPERSEDED = "SUPERSEDED"
EXPIRED = "EXPIRED"
ERASED = "ERASED"
ATTRIBUTION_MISSING = "ATTRIBUTION_MISSING_INVESTIGATE"
KIND_UNKNOWN = "KIND_UNKNOWN"

CAUSAL_BASIS_MISSING = "CAUSAL_CLAIM_BASIS_MISSING"
EVIDENCE_INDEPENDENCE_UNKNOWN = "EVIDENCE_INDEPENDENCE_UNKNOWN"
KIND_NOT_RECORDED = "KIND_NOT_RECORDED"

RULES_PATH = Path(__file__).with_name("learning-assessment-rules.v1.json")


@dataclass(frozen=True)
class LearningRules:
    """The rules, as data. The defaults of this class are not a second copy of the file: `load_rules` reads the file, and a file that is missing or malformed is an
    error, because an unreadable rule must not quietly become a different one."""

    min_association: int
    min_causal: int
    causal_basis: str
    method: str
    min_later_outcomes: int
    min_baseline_history: int
    context_required: bool
    execution_required: bool
    status: str
    context_definitions: tuple[ContextDefinition, ...] = ()


@dataclass(frozen=True)
class ContextDefinition:
    """What makes two applications of one kind of assessment comparable (G-33): the governed facts that must be known, in which provenance, and how fresh. Declared as data by the rule
    owner; the platform names no fact of its own."""

    definition_id: str
    version: int
    fact_keys: tuple[str, ...]
    governed_provenance: frozenset[str]
    max_age_days: int


def _definition(raw: Any) -> ContextDefinition:
    try:
        keys = tuple(str(key) for key in raw["factKeys"])
        provenance = frozenset(str(item) for item in raw["governedProvenance"])
        found = ContextDefinition(str(raw["definitionId"]), int(raw["version"]), keys, provenance, int(raw["maxAgeDays"]))
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("CONTEXT_DEFINITION_INVALID") from error
    if (
        not found.definition_id
        or found.version < 1
        or not keys
        or not provenance
        or found.max_age_days < 1
        or len(set(keys)) != len(keys)
    ):
        raise ValueError("CONTEXT_DEFINITION_INVALID")
    return found


def load_rules(path: Path | None = None) -> LearningRules:
    raw = json.loads((path or RULES_PATH).read_text(encoding="utf-8"))
    standing, improvement = raw["standing"], raw["improvement"]
    rules = LearningRules(
        int(standing["minIndependentOutcomesForAssociation"]),
        int(standing["minIndependentOutcomesForCausalClaim"]),
        str(standing["causalClaimAlsoRequiresBasis"]),
        str(improvement["method"]),
        int(improvement["minLaterOutcomes"]),
        int(improvement["minBaselineHistory"]),
        bool(improvement["contextRequired"]),
        bool(improvement["executionRequired"]),
        str(raw["status"]),
        tuple(_definition(item) for item in raw.get("contextDefinitions", [])),
    )
    if min(rules.min_association, rules.min_causal, rules.min_later_outcomes, rules.min_baseline_history) < 1:
        raise ValueError("RULE_OUT_OF_RANGE")
    return rules


def context_identity(rules: LearningRules, definition_id: str, facts: Sequence[Mapping[str, Any]], now: datetime) -> str | None:
    """The context identity of one application or outcome under a declared definition, or None when it cannot be known. Every required fact must be present, in a governed
    provenance, within the definition's age, and not contradicted by another governed value; otherwise the context is unknown, and an unknown context never compares equal (the
    assessment is then INCONCLUSIVE). The definition's id and version are part of the identity, so a changed definition never matches an older one."""
    definition = next((item for item in rules.context_definitions if item.definition_id == definition_id), None)
    if definition is None:
        return None
    parts: list[str] = []
    for key in definition.fact_keys:
        values: set[str] = set()
        for fact in facts:
            if fact.get("key") != key or fact.get("provenance") not in definition.governed_provenance:
                continue
            observed = _moment(fact.get("observedAt"))
            if observed is None or (now - observed).days > definition.max_age_days or observed > now:
                continue
            values.add(json.dumps(fact.get("value"), sort_keys=True, separators=(",", ":")))
        if len(values) != 1:
            return None
        parts.append(f"{key}={next(iter(values))}")
    digest = hashlib.sha256(f"{definition.definition_id}@{definition.version}|{'|'.join(parts)}".encode()).hexdigest()
    return f"ctx:{definition.definition_id}@{definition.version}:{digest[:32]}"


# Improvement
IMPROVED = "IMPROVED"
WORSE = "WORSE"
NO_CLEAR_CHANGE = "NO_CLEAR_CHANGE"
INCONCLUSIVE = "INCONCLUSIVE"
NO_OUTCOME_YET = "NO_OUTCOME_YET"

GOAL_REVISION_DIFFERS = "GOAL_REVISION_DIFFERS"
CONTEXT_DIFFERS = "CONTEXT_DIFFERS"
CONTEXT_UNKNOWN = "CONTEXT_UNKNOWN"
NOT_EXECUTED = "WORK_NOT_KNOWN_TO_BE_EXECUTED"
METHOD_UNKNOWN = "ASSESSMENT_METHOD_UNKNOWN"
NO_BASELINE = "NO_BASELINE"
NO_UNCERTAINTY_BASIS = "NO_UNCERTAINTY_BASIS"
NOT_INDEPENDENT = "OUTCOME_NOT_INDEPENDENT"
NOT_LATER = "OUTCOME_NOT_LATER_THAN_APPLICATION"

# Acting on a lesson
BLOCKED_CAPACITY = "BLOCKED_CAPACITY"
BLOCKED_CONSENT = "BLOCKED_CONSENT"
BLOCKED_ENTITLEMENT = "BLOCKED_ENTITLEMENT"
BLOCKED_MARGIN = "BLOCKED_MARGIN"
LESSON_NOT_USABLE = "LESSON_NOT_USABLE"


def _moment(raw: Any) -> datetime | None:
    if isinstance(raw, datetime):
        return raw if raw.tzinfo is not None else None
    if not isinstance(raw, str):
        return None
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else None


def independent_evidence(rows: Sequence[Mapping[str, Any]]) -> dict[str, int]:
    """How many outcomes are ESTABLISHED as independent from the structured records, and how many cannot be established. Each row is one reconciled outcome with
    its `reconciliationId`, `independent` (platform-derived), `goalRef`, `goalRevision`, `metric`, `unit`, `population` and observation window (`windowStart`,
    `windowEnd`). Identity is the reconciliation, never wording. Outcomes of the same goal revision, metric, unit and population whose windows overlap observe the
    same thing and count once; a row that lacks the structure to tell (no reconciliation, no window, not platform-derived) is `unknown` and is never counted as
    independent."""
    counted: list[tuple[tuple[Any, ...], datetime, datetime]] = []
    seen: set[str] = set()
    unknown = 0
    for row in rows:
        reconciliation = row.get("reconciliationId")
        start, end = _moment(row.get("windowStart")), _moment(row.get("windowEnd"))
        key = tuple(row.get(name) for name in ("goalRef", "goalRevision", "metric", "unit", "population"))
        if (
            row.get("independent") is not True
            or not reconciliation
            or start is None
            or end is None
            or not end > start
            or None in key
        ):
            unknown += 1
            continue
        if str(reconciliation) in seen:
            continue
        seen.add(str(reconciliation))
        if any(prior == key and start < other_end and other_start < end for prior, other_start, other_end in counted):
            continue
        counted.append((key, start, end))
    return {"independent": len(counted), "unknown": unknown}


def lesson_standing(
    lesson: Mapping[str, Any],
    now: datetime,
    rules: LearningRules | None = None,
) -> dict[str, Any]:
    """Whether a lesson may be applied now, with every closed reason it may not. Reads only what the ledger serves: `kind`, `reconciliationId`,
    `independentEvidenceCount`, `claimsCause`, `validUntil`, `erased`, `supersededBy`, `contradictedBy`, `attribution`."""
    rules = rules or load_rules()
    reasons: list[str] = []
    kind = lesson.get("kind")
    notes: list[str] = []
    if kind == KIND_PREFERENCE:
        reasons.append(NOT_PERFORMANCE_EVIDENCE)
    elif kind is None:
        # The ledger does not record what kind of lesson this is (a lesson is an approved, agent-written note linked to a reconciled outcome); it is not called a
        # performance finding, and the reasoner is told the kind is not recorded.
        notes.append(KIND_NOT_RECORDED)
    elif kind != KIND_PERFORMANCE:
        reasons.append(KIND_UNKNOWN)
    if lesson.get("erased"):
        reasons.append(ERASED)
    valid_until = _moment(lesson.get("validUntil"))
    if lesson.get("validUntil") is not None and (valid_until is None or valid_until <= now):
        reasons.append(EXPIRED)
    if lesson.get("supersededBy"):
        reasons.append(SUPERSEDED)
    if lesson.get("contradictedBy"):
        reasons.append(CONTRADICTED_RETEST)
    if kind != KIND_PREFERENCE:
        if not lesson.get("reconciliationId"):
            reasons.append(NOT_RECONCILED)
        count = lesson.get("independentEvidenceCount")
        if lesson.get("claimsCause"):
            # A cause is claimed only with established independent outcomes AND a stated causal basis; an unknown independence is not a count.
            if not isinstance(count, int) or isinstance(count, bool):
                reasons.append(EVIDENCE_INDEPENDENCE_UNKNOWN)
            elif count < rules.min_causal:
                reasons.append(CAUSAL_CLAIM_NEEDS_MORE_EVIDENCE)
            if lesson.get("causalBasis") != rules.causal_basis:
                reasons.append(CAUSAL_BASIS_MISSING)
        elif isinstance(count, int) and not isinstance(count, bool) and count < rules.min_association:
            reasons.append(NOT_RECONCILED)
        if not lesson.get("attribution"):
            reasons.append(ATTRIBUTION_MISSING)
    ordered = list(dict.fromkeys(reasons))
    return {
        "lessonId": lesson.get("lessonId"),
        "state": WITHHELD if ordered else USABLE,
        "reasons": ordered,
        "notes": notes,
        "retest": CONTRADICTED_RETEST in ordered,
        "investigate": ATTRIBUTION_MISSING in ordered,
    }


def usable_lessons(
    lessons: Sequence[Mapping[str, Any]], now: datetime, rules: LearningRules | None = None
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The lessons that may be applied and the withheld ones with their reasons (so a withheld lesson is explained, never silently dropped)."""
    usable: list[dict[str, Any]] = []
    withheld: list[dict[str, Any]] = []
    for lesson in lessons:
        verdict = lesson_standing(lesson, now, rules)
        (usable if verdict["state"] == USABLE else withheld).append(
            {**dict(lesson), "standing": verdict} if verdict["state"] == USABLE else verdict
        )
    return usable, withheld


def action_gate(standing: Mapping[str, Any], constraints: Mapping[str, Any]) -> dict[str, Any]:
    """Whether a promising action based on a lesson may go ahead. A usable lesson never overrides capacity, consent, an approved entitlement or the margin
    floor: each is a fact about the relationship, stated by the platform, and each blocks on its own. A fact that is absent blocks (it is not assumed)."""
    blocks: list[str] = []
    if standing.get("state") != USABLE:
        blocks.append(LESSON_NOT_USABLE)
    for key, code in (
        ("capacityAvailable", BLOCKED_CAPACITY),
        ("consentGranted", BLOCKED_CONSENT),
        ("withinEntitlement", BLOCKED_ENTITLEMENT),
        ("marginPreserved", BLOCKED_MARGIN),
    ):
        if constraints.get(key) is not True:
            blocks.append(code)
    return {"allowed": not blocks, "blocks": blocks}


@dataclass(frozen=True)
class LessonApplication:
    """Written at proposal time, before any outcome exists. Immutable: the baseline and the conditions are what the later comparison is made against."""

    application_id: str
    lesson_id: str
    work_ref: str
    applied_at: datetime
    baseline: Measurement
    goal_ref: str
    goal_revision: int | None
    context: str | None
    baseline_history: tuple[Measurement, ...] = field(default=())
    direction: str = "HIGHER_IS_BETTER"
    executed: bool | None = None


def application_record(
    *,
    application_id: str,
    lesson_id: str,
    work_ref: str,
    applied_at: datetime,
    baseline: Measurement,
    goal_ref: str,
    goal_revision: int | None,
    context: str | None,
    citable: Sequence[str],
    baseline_history: Sequence[Measurement] = (),
    direction: str = "HIGHER_IS_BETTER",
    executed: bool | None = None,
) -> LessonApplication:
    """The record of a lesson applied to a work item. A lesson that was not in the request cannot be applied (CT-L07)."""
    if lesson_id not in set(citable):
        raise ValueError("LESSON_NOT_IN_REQUEST")
    if direction not in ("HIGHER_IS_BETTER", "LOWER_IS_BETTER"):
        raise ValueError("DIRECTION_UNKNOWN")
    return LessonApplication(
        application_id,
        lesson_id,
        work_ref,
        applied_at,
        baseline,
        goal_ref,
        goal_revision,
        context,
        tuple(baseline_history),
        direction,
        executed,
    )


Method = Callable[[LessonApplication, Sequence[Measurement], LearningRules], dict[str, Any]]


def _baseline_spread(application: LessonApplication, later: Sequence[Measurement], rules: LearningRules) -> dict[str, Any]:
    """The provisional method: the later mean must differ from the baseline by more than the baseline's own largest deviation over its comparable history. It is a
    heuristic for "larger than the noise we have seen", not a definition of improvement, and it is one method among those the rules may name."""
    assert application.baseline.value is not None
    history = [
        m.value for m in application.baseline_history if m.value is not None and compare(application.baseline, m).comparable
    ]
    if len(history) < rules.min_baseline_history:
        return {"verdict": INCONCLUSIVE, "reasons": [NO_UNCERTAINTY_BASIS]}
    baseline_value = float(application.baseline.value)
    spread = max(abs(h - baseline_value) for h in history)
    change = mean(float(m.value) for m in later if m.value is not None) - baseline_value
    if application.direction == "LOWER_IS_BETTER":
        change = -change
    word = IMPROVED if change > spread else WORSE if change < -spread else NO_CLEAR_CHANGE
    return {"verdict": word, "reasons": [], "change": change, "spread": spread}


METHODS: dict[str, Method] = {"BASELINE_SPREAD": _baseline_spread}


def assess_improvement(
    application: LessonApplication,
    outcomes: Sequence[Mapping[str, Any]],
    rules: LearningRules | None = None,
) -> dict[str, Any]:
    """Improvement from LATER independent outcomes of the same thing against the baseline, or why there is no verdict. Each outcome carries `measurement`
    (a Measurement), `independent`, `goalRevision` and `context`. A verdict other than INCONCLUSIVE or NO_OUTCOME_YET needs: work known to have been executed (when the
    rules require it), every outcome comparable, the same goal revision, a known and equal context where the rules require one (an unknown context is never taken
    as equal), enough outcomes, and then the named method. The result is always an association (`causal` is False)."""
    rules = rules or load_rules()
    base = {"applicationId": application.application_id, "lessonId": application.lesson_id, "causal": False}
    if application.baseline.value is None:
        return {**base, "verdict": INCONCLUSIVE, "reasons": [NO_BASELINE]}
    if rules.execution_required and application.executed is not True:
        return {**base, "verdict": INCONCLUSIVE, "reasons": [NOT_EXECUTED]}
    reasons: list[str] = []
    usable: list[Measurement] = []
    for row in outcomes:
        measurement = row.get("measurement")
        if not isinstance(measurement, Measurement):
            continue
        if row.get("independent") is not True:
            reasons.append(NOT_INDEPENDENT)
            continue
        if measurement.start < application.applied_at:
            reasons.append(NOT_LATER)
            continue
        if row.get("goalRevision") != application.goal_revision:
            reasons.append(GOAL_REVISION_DIFFERS)
            continue
        context = row.get("context")
        if rules.context_required and (application.context is None or context is None):
            reasons.append(CONTEXT_UNKNOWN)
            continue
        if context != application.context:
            reasons.append(CONTEXT_DIFFERS)
            continue
        verdict = compare(application.baseline, measurement)
        if not verdict.comparable:
            reasons.extend(verdict.reasons)
            continue
        usable.append(measurement)
    if not usable:
        return {**base, "verdict": INCONCLUSIVE if reasons else NO_OUTCOME_YET, "reasons": list(dict.fromkeys(reasons))}
    if reasons:
        # A mix of comparable and not comparable outcomes is not a clean comparison: the verdict says so and states why.
        return {**base, "verdict": INCONCLUSIVE, "reasons": list(dict.fromkeys(reasons)), "comparableOutcomes": len(usable)}
    if len(usable) < rules.min_later_outcomes:
        return {**base, "verdict": NO_OUTCOME_YET, "reasons": ["TOO_FEW_OUTCOMES"], "comparableOutcomes": len(usable)}
    method = METHODS.get(rules.method)
    if method is None:
        return {**base, "verdict": INCONCLUSIVE, "reasons": [METHOD_UNKNOWN], "comparableOutcomes": len(usable)}
    return {**base, "comparableOutcomes": len(usable), **method(application, usable, rules)}


def _served_measurement(raw: Any, fallback: Mapping[str, Any]) -> Measurement | None:
    if not isinstance(raw, Mapping):
        return None
    start, end = _moment(raw.get("start")), _moment(raw.get("end"))
    value = raw.get("value")
    population = raw.get("population", fallback.get("population"))
    metric, unit = raw.get("metric", fallback.get("metric")), raw.get("unit", fallback.get("unit"))
    if (
        start is None
        or end is None
        or not end > start
        or not all(isinstance(item, str) and item for item in (metric, unit, population))
    ):
        return None
    number = float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    return Measurement(str(metric), str(unit), str(population), start, end, number, source="ledger")


# What a lesson has been through, each stage derived from its own fact (see the module note: no stage implies another).
RETRIEVED = "RETRIEVED"
APPLIED_TO_PROPOSAL = "APPLIED_TO_PROPOSAL"
EXECUTED = "EXECUTED"
OUTCOME_OBSERVED = "OUTCOME_OBSERVED"
IMPROVEMENT_DEMONSTRATED = "IMPROVEMENT_DEMONSTRATED"
STAGES = (RETRIEVED, APPLIED_TO_PROPOSAL, EXECUTED, OUTCOME_OBSERVED, IMPROVEMENT_DEMONSTRATED)


def _served_application(
    lesson: Mapping[str, Any], row: Mapping[str, Any]
) -> tuple[LessonApplication, list[dict[str, Any]]] | None:
    applied = _moment(row.get("appliedAt"))
    baseline = _served_measurement(row.get("baseline"), {})
    if applied is None or baseline is None:
        return None
    fallback = {"metric": baseline.metric, "unit": baseline.unit, "population": baseline.population}
    history = tuple(m for item in row.get("history", ()) if (m := _served_measurement(item, fallback)) is not None)
    outcomes = []
    for item in row.get("later", ()):
        measurement = _served_measurement(item, fallback)
        if measurement is not None and isinstance(item, Mapping):
            context = item.get("context")
            outcomes.append(
                {
                    "measurement": measurement,
                    "independent": True,
                    "goalRevision": item.get("goalRevision"),
                    "context": context if isinstance(context, str) and context else None,
                }
            )
    revision, context, executed = row.get("goalRevision"), row.get("context"), row.get("executed")
    return (
        LessonApplication(
            str(row.get("workRef") or ""),
            str(lesson.get("lessonId") or ""),
            str(row.get("workRef") or ""),
            applied,
            baseline,
            str(row.get("goalRef") or ""),
            revision if isinstance(revision, int) and not isinstance(revision, bool) else None,
            context if isinstance(context, str) and context else None,
            history,
            "LOWER_IS_BETTER" if row.get("direction") == "LOWER_IS_BETTER" else "HIGHER_IS_BETTER",
            executed if isinstance(executed, bool) else None,
        ),
        outcomes,
    )


def served_learning(lesson: Mapping[str, Any], rules: LearningRules | None = None) -> dict[str, Any]:
    """What a served lesson has been through and what applying it did, from the application facts the platform served with it. `stage` is the furthest stage its
    facts support, `stages` every stage they support (each from its own fact, in no required order), and `verdict` the word for the latest application that has
    one: IMPROVEMENT_DEMONSTRATED only when that verdict is IMPROVED. A lesson never applied, or an application whose facts are not whole, adds no stage. Always an
    association."""
    rules = rules or load_rules()
    stages = [RETRIEVED]
    decided: list[tuple[datetime, str]] = []
    pending: list[tuple[datetime, str]] = []
    rows = lesson.get("applications")
    for row in rows if isinstance(rows, Sequence) and not isinstance(rows, (str, bytes)) else ():
        parsed = _served_application(lesson, row) if isinstance(row, Mapping) else None
        if parsed is None:
            continue
        application, outcomes = parsed
        if APPLIED_TO_PROPOSAL not in stages:
            stages.append(APPLIED_TO_PROPOSAL)
        if application.executed is True and EXECUTED not in stages:
            stages.append(EXECUTED)
        if outcomes and OUTCOME_OBSERVED not in stages:
            stages.append(OUTCOME_OBSERVED)
        word = str(assess_improvement(application, outcomes, rules)["verdict"])
        (pending if word == NO_OUTCOME_YET else decided).append((application.applied_at, word))
    chosen = decided or pending
    verdict = max(chosen, key=lambda item: item[0])[1] if chosen else None
    if verdict == IMPROVED:
        stages.append(IMPROVEMENT_DEMONSTRATED)
    ordered = [stage for stage in STAGES if stage in stages]
    return {"stage": ordered[-1], "stages": ordered, "verdict": verdict}


def served_assessment(lesson: Mapping[str, Any], rules: LearningRules | None = None) -> str | None:
    """The verdict word of `served_learning`, or None when the lesson was never applied."""
    verdict = served_learning(lesson, rules)["verdict"]
    return str(verdict) if verdict is not None else None


__all__ = [
    "APPLIED_TO_PROPOSAL",
    "BLOCKED_CAPACITY",
    "BLOCKED_CONSENT",
    "BLOCKED_ENTITLEMENT",
    "BLOCKED_MARGIN",
    "CONTRADICTED_RETEST",
    "EXECUTED",
    "IMPROVED",
    "IMPROVEMENT_DEMONSTRATED",
    "INCONCLUSIVE",
    "KIND_PERFORMANCE",
    "KIND_PREFERENCE",
    "METHODS",
    "NO_CLEAR_CHANGE",
    "NO_OUTCOME_YET",
    "OUTCOME_OBSERVED",
    "RETRIEVED",
    "STAGES",
    "USABLE",
    "WITHHELD",
    "WORSE",
    "LearningRules",
    "LessonApplication",
    "action_gate",
    "application_record",
    "assess_improvement",
    "independent_evidence",
    "lesson_standing",
    "load_rules",
    "served_assessment",
    "served_learning",
    "usable_lessons",
]
