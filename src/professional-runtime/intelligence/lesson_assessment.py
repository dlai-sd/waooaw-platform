# Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.6 and P4.7 (WC229-R046, WC229-R047; CT-L06, CT-L07, CT-F28, AC120 to AC130)
# Constitutional basis: C-049, C-059, C-063
"""What a lesson is worth, and whether applying it helped.

Two questions kept apart and both answered from data, never from a citation.

1. STANDING: may this lesson be applied now? A lesson is usable only when it was confirmed by a reconciled, independent outcome, is of the kind that carries
   performance evidence (an owner preference is a preference, never a performance finding), is backed by enough independent evidence for the strength of what it
   claims, has not expired, been erased, contradicted or superseded, and its attribution is known. Anything else is withheld with a closed reason, and a
   contradicted lesson is marked for a retest or a successor rather than silently kept.
2. IMPROVEMENT: did the work that applied it do better? An application record is written when the proposal is made (the lesson, the work, the baseline and the
   goal revision and context it was made under). Improvement is assessed only from LATER independent outcomes of the same metric, unit and population against
   that baseline, and only when the goal revision and context match and the change is larger than the baseline's own spread. A citation alone is never an
   improvement, and an association is never called a cause.

Nothing here names a profession, a metric or a channel, and nothing here deletes or rewrites a lesson.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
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

# A lesson that states a cause needs more independent outcomes than one that states an association. Proposed assumptions, tunable through the arguments.
MIN_EVIDENCE_ASSOCIATION = 1
MIN_EVIDENCE_CAUSAL = 3

# Improvement
IMPROVED = "IMPROVED"
WORSE = "WORSE"
NO_CLEAR_CHANGE = "NO_CLEAR_CHANGE"
INCONCLUSIVE = "INCONCLUSIVE"
NO_OUTCOME_YET = "NO_OUTCOME_YET"

GOAL_REVISION_DIFFERS = "GOAL_REVISION_DIFFERS"
CONTEXT_DIFFERS = "CONTEXT_DIFFERS"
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


def independent_evidence_count(rows: Sequence[Mapping[str, Any]]) -> int:
    """How many distinct independent outcomes support a lesson. A replay or a corrected re-delivery of one outcome shares its reconciliation or event and counts
    once (AC120); an agent-stated or unreconciled row counts for nothing."""
    seen: set[str] = set()
    for row in rows:
        key = row.get("reconciliationId") or row.get("eventId")
        if row.get("independent") is True and key:
            seen.add(str(key))
    return len(seen)


def lesson_standing(
    lesson: Mapping[str, Any],
    now: datetime,
    *,
    min_causal_evidence: int = MIN_EVIDENCE_CAUSAL,
    min_association_evidence: int = MIN_EVIDENCE_ASSOCIATION,
) -> dict[str, Any]:
    """Whether a lesson may be applied now, with every closed reason it may not. Reads only what the ledger serves: `kind`, `reconciliationId`,
    `independentEvidenceCount`, `claimsCause`, `validUntil`, `erased`, `supersededBy`, `contradictedBy`, `attribution`."""
    reasons: list[str] = []
    kind = lesson.get("kind")
    if kind == KIND_PREFERENCE:
        reasons.append(NOT_PERFORMANCE_EVIDENCE)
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
    if kind == KIND_PERFORMANCE:
        if not lesson.get("reconciliationId"):
            reasons.append(NOT_RECONCILED)
        count = lesson.get("independentEvidenceCount")
        needed = min_causal_evidence if lesson.get("claimsCause") else min_association_evidence
        if not isinstance(count, int) or isinstance(count, bool) or count < needed:
            reasons.append(CAUSAL_CLAIM_NEEDS_MORE_EVIDENCE if lesson.get("claimsCause") else NOT_RECONCILED)
        if not lesson.get("attribution"):
            reasons.append(ATTRIBUTION_MISSING)
    ordered = list(dict.fromkeys(reasons))
    return {
        "lessonId": lesson.get("lessonId"),
        "state": WITHHELD if ordered else USABLE,
        "reasons": ordered,
        "retest": CONTRADICTED_RETEST in ordered,
        "investigate": ATTRIBUTION_MISSING in ordered,
    }


def usable_lessons(
    lessons: Sequence[Mapping[str, Any]], now: datetime, **limits: int
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The lessons that may be applied and the withheld ones with their reasons (so a withheld lesson is explained, never silently dropped)."""
    usable: list[dict[str, Any]] = []
    withheld: list[dict[str, Any]] = []
    for lesson in lessons:
        verdict = lesson_standing(lesson, now, **limits)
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
    context: str
    baseline_history: tuple[Measurement, ...] = field(default=())
    direction: str = "HIGHER_IS_BETTER"


def application_record(
    *,
    application_id: str,
    lesson_id: str,
    work_ref: str,
    applied_at: datetime,
    baseline: Measurement,
    goal_ref: str,
    goal_revision: int | None,
    context: str,
    citable: Sequence[str],
    baseline_history: Sequence[Measurement] = (),
    direction: str = "HIGHER_IS_BETTER",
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
    )


def assess_improvement(
    application: LessonApplication,
    outcomes: Sequence[Mapping[str, Any]],
    *,
    min_outcomes: int = 2,
) -> dict[str, Any]:
    """Improvement from LATER independent outcomes of the same thing against the baseline, or why there is no verdict. Each outcome carries `measurement`
    (a Measurement), `independent`, `goalRevision` and `context`. The verdict is IMPROVED only when every usable outcome is comparable, the goal revision and
    context match, there are at least `min_outcomes` of them, and the later mean beats the baseline by more than the baseline's own spread. The result is
    always an association (`causal` is False)."""
    base = {"applicationId": application.application_id, "lessonId": application.lesson_id, "causal": False}
    if application.baseline.value is None:
        return {**base, "verdict": INCONCLUSIVE, "reasons": [NO_BASELINE]}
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
        if str(row.get("context") or "") != application.context:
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
    if len(usable) < min_outcomes:
        return {**base, "verdict": NO_OUTCOME_YET, "reasons": ["TOO_FEW_OUTCOMES"], "comparableOutcomes": len(usable)}
    history = [
        m.value for m in application.baseline_history if m.value is not None and compare(application.baseline, m).comparable
    ]
    values = [float(m.value) for m in usable if m.value is not None]
    baseline_value = float(application.baseline.value)
    if len(history) < 2:
        return {**base, "verdict": INCONCLUSIVE, "reasons": [NO_UNCERTAINTY_BASIS], "comparableOutcomes": len(usable)}
    spread = max(abs(h - baseline_value) for h in history)
    change = mean(values) - baseline_value
    if application.direction == "LOWER_IS_BETTER":
        change = -change
    verdict_word = IMPROVED if change > spread else WORSE if change < -spread else NO_CLEAR_CHANGE
    return {**base, "verdict": verdict_word, "reasons": [], "change": change, "spread": spread, "comparableOutcomes": len(usable)}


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


def served_assessment(lesson: Mapping[str, Any]) -> str | None:
    """The word for what happened when this lesson was applied before, from the application facts the platform served with it (`applications`: when it was
    applied, the baseline it was applied against, the earlier results that show the baseline's spread, and the later independent results). The latest application
    that has a verdict stands; one with no later outcome yet says so; a lesson never applied, or whose facts are not whole, says nothing. Always an association."""
    rows = lesson.get("applications")
    if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)):
        return None
    words: list[tuple[datetime, str]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        applied = _moment(row.get("appliedAt"))
        baseline_raw = row.get("baseline")
        baseline = _served_measurement(baseline_raw, {})
        if applied is None or baseline is None or not isinstance(baseline_raw, Mapping):
            continue
        fallback = {"metric": baseline.metric, "unit": baseline.unit, "population": baseline.population}
        history = tuple(m for item in row.get("history", ()) if (m := _served_measurement(item, fallback)) is not None)
        outcomes = []
        for item in row.get("later", ()):
            measurement = _served_measurement(item, fallback)
            if measurement is not None and isinstance(item, Mapping):
                outcomes.append(
                    {"measurement": measurement, "independent": True, "goalRevision": item.get("goalRevision"), "context": ""}
                )
        revision = row.get("goalRevision")
        application = LessonApplication(
            str(row.get("workRef") or ""),
            str(lesson.get("lessonId") or ""),
            str(row.get("workRef") or ""),
            applied,
            baseline,
            str(row.get("goalRef") or ""),
            revision if isinstance(revision, int) and not isinstance(revision, bool) else None,
            "",
            history,
            "LOWER_IS_BETTER" if row.get("direction") == "LOWER_IS_BETTER" else "HIGHER_IS_BETTER",
        )
        words.append((applied, str(assess_improvement(application, outcomes)["verdict"])))
    if not words:
        return None
    decided = [item for item in words if item[1] != NO_OUTCOME_YET]
    return max(decided or words, key=lambda item: item[0])[1]


__all__ = [
    "BLOCKED_CAPACITY",
    "BLOCKED_CONSENT",
    "BLOCKED_ENTITLEMENT",
    "BLOCKED_MARGIN",
    "CONTRADICTED_RETEST",
    "IMPROVED",
    "INCONCLUSIVE",
    "KIND_PERFORMANCE",
    "KIND_PREFERENCE",
    "NO_CLEAR_CHANGE",
    "NO_OUTCOME_YET",
    "USABLE",
    "WITHHELD",
    "WORSE",
    "LessonApplication",
    "action_gate",
    "application_record",
    "assess_improvement",
    "independent_evidence_count",
    "lesson_standing",
    "served_assessment",
    "usable_lessons",
]
