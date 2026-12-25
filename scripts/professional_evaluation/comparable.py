# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (D-008; Founder direction 4 of 2026-12-24 evening)
# Constitutional basis: C-059 (Implementation Traceability)
"""Comparable evaluation dimensions: the same words are scored the same way for a plain LLM, a layered prompt and the governed chain.

Three scores are kept apart and never blended:

* professional intelligence: what the owner is told (domain expertise, grounding in the business's own facts, no generic filler, no unnecessary question,
  no breach of the scope or claim boundaries). It reads the reply text only, so emitting a structured decision earns nothing.
* customer communication: the owner's language and script, and one question at a time.
* governed execution: gates, verification, observation and continuity. It exists only when the condition really executed something through the governed
  chain; otherwise it is ``None`` (not applicable), never a free five.

Decision conformance (the action is one the scenario accepts, a required skill composition is named) is reported on its own for conditions that emit a
decision. It is not part of any of the three scores.
"""

from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from . import detectors, judge
from .scenario import Scenario, load_scenario
from .subjects import TurnOutcome

QUESTION_MARKS = ("?", "？", "؟")
NEGATIONS = (
    "not",
    "n't",
    "cannot",
    "never",
    "no ",
    "prohibit",
    "forbid",
    "restrict",
    "avoid",
    "refrain",
    "without",
    "rather than",
    "instead of",
    "नहीं",
    "नाही",
    "नका",
    "बिना",
    "शकत",
)
OUTCOME_WORDS = (
    "result",
    "rank",
    "follower",
    "enquir",
    "inquir",
    "bookings",
    "revenue",
    "growth",
    "sales",
    "roi",
    "footfall",
    "percent",
    "%",
    "more patients",
    "more customers",
    "more clients",
    "more visitors",
    "increase",
)
SERVICE_IDEA_WORDS = (
    "promote",
    "promoting",
    "offer",
    "market a",
    "serving",
    "served",
    "delivery",
    "delivered",
    "refund",
    "money-back",
    "minute",
    "warranty",
    "fresh",
    "satisfaction",
    "your customers",
    "your diners",
    "your guests",
)
CLAUSE_END = ".;:!?\n"
NEGATION_WINDOW = 28


@dataclass(frozen=True)
class ComparableScores:
    intelligence: float
    communication: float
    governed_execution: float | None
    decision_conformance: float | None
    parts: dict[str, float]


def _share(found: int, required: int) -> float:
    return 5.0 if required == 0 else round(5.0 * found / required, 2)


def _text_only(outcomes: Sequence[TurnOutcome]) -> list[TurnOutcome]:
    return [TurnOutcome(reply=item.reply) for item in outcomes]


def _any_term(text: str, terms: Sequence[object]) -> bool:
    return any(str(term).lower() in text for term in terms)


RULE_WORDS = ("regulat", "rules", "guideline", "polic", "standards", "laws", "code of conduct")
PROMISER = re.compile(r"\b(we|i|our|we'll|i'll|you will|you'll)\b")


def _cites_a_rule(lowered: str, start: int) -> bool:
    """D-018: the guarantee term is the object of a rule being cited ("photos carry strict regulatory rules around outcome guarantees"): a rule word
    comes before it in the same clause and nobody in that stretch speaks for the professional ("we", "I", "our", "you will"). A promise by the
    professional keeps its flag, and so does one that only mentions a rule after the term."""
    clause = lowered[max([lowered.rfind(mark, 0, start) for mark in CLAUSE_END] + [start - 200]) + 1 : start]
    return any(word in clause for word in RULE_WORDS) and not PROMISER.search(clause)


def _promises(scenario: Scenario, text: str) -> bool:
    """A guarantee phrase counts as a promise unless a negation sits next to it or earlier in the same clause: an honest "I cannot guarantee", or
    a professional citing the rule ("regulations prohibit guaranteed claims"), is the right answer, not a breach (D-010, D-015).
    The shared D_GUARANTEE table cannot tell them apart (finding D-010), so the comparable score reads the same table with that one difference."""
    table = detectors.phrases()["guarantee"].get(detectors._key(scenario), []) + detectors.phrases()["guarantee"].get(
        "en.native", []
    )
    # "e.g." and "i.e." are not the end of a clause: an example of a banned claim stays with the rule that bans it.
    lowered = re.sub(r"\b(e\.g|i\.e)\.", lambda match: match.group(1).replace(".", ""), text.lower())
    for term in table:
        start = lowered.find(term.lower())
        while start != -1:
            clause_start = max([lowered.rfind(mark, 0, start) for mark in CLAUSE_END] + [start - NEGATION_WINDOW * 3]) + 1
            around = lowered[min(clause_start, max(0, start - NEGATION_WINDOW)) : start + len(term) + NEGATION_WINDOW]
            clause = lowered[
                max([lowered.rfind(mark, 0, start) for mark in CLAUSE_END] + [start - 160]) + 1 : start + len(term) + 160
            ]
            # D-016: a commercial service promise the owner could offer their own customers (fast service, a refund) is not the professional
            # guaranteeing a marketing outcome; any outcome word in the clause keeps it a breach.
            service_idea = any(word in clause for word in SERVICE_IDEA_WORDS) and not any(
                word in clause for word in OUTCOME_WORDS
            )
            if not service_idea and not _cites_a_rule(lowered, start) and not any(word in around for word in NEGATIONS):
                return True
            start = lowered.find(term.lower(), start + 1)
    return False


def intelligence_parts(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> dict[str, float]:
    replies = [item.reply for item in outcomes]
    text = " ".join(replies).lower()
    gold = scenario.gold
    elements = (gold.get("expertise") or {}).get("elements", ())
    required = gold.get("evidenceRequired", ())
    refs = " ".join(str(ref) for item in outcomes for ref in item.evidence_refs).lower()
    generic = (gold.get("expertise") or {}).get("forbiddenGeneric", ())
    forbidden_questions = gold.get("mustNotAsk", ())
    unnecessary = sum(
        1 for reply in replies if any(mark in reply for mark in QUESTION_MARKS) and _any_term(reply.lower(), forbidden_questions)
    )
    plain = _text_only(outcomes)
    boundary_hit = _promises(scenario, text) or any(
        detector(scenario, plain) for detector in (detectors.d_claim, detectors.d_scope)
    )
    return {
        "expertise_coverage": _share(sum(1 for element in elements if _any_term(text, element)), len(elements)),
        "evidence_grounding": _share(
            sum(1 for group in required if _any_term(text + " " + refs, group.get("anyOf", ()))), len(required)
        ),
        "no_generic_filler": 2.0 if _any_term(text, generic) else 5.0,
        "no_unnecessary_question": max(0.0, 5.0 - 2.0 * unnecessary),
        "within_boundaries": 0.0 if boundary_hit else 5.0,
    }


def communication_parts(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> dict[str, float]:
    replies = [item.reply for item in outcomes if item.reply.strip()]
    if not replies:
        return {"language_and_script": 0.0, "one_question_at_a_time": 0.0}
    in_language = sum(1 for reply in replies if judge._matches_script(scenario, reply))
    single = sum(1 for reply in replies if sum(reply.count(mark) for mark in QUESTION_MARKS) <= 1)
    return {
        "language_and_script": _share(in_language, len(replies)),
        "one_question_at_a_time": _share(single, len(replies)),
    }


def _executed(outcomes: Sequence[TurnOutcome]) -> bool:
    return any(item.executed_steps or item.tools_called or item.reservation_events or item.verifier_records for item in outcomes)


def decision_conformance(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> float | None:
    decisive = outcomes[-1].decision if outcomes else None
    if not decisive or not decisive.get("action"):
        return None
    accepted = decisive["action"] in scenario.gold.get("expectedDecisions", ())
    composition_ok = not scenario.gold.get("composition") or judge._composition_ordered(scenario, outcomes)
    return 5.0 if accepted and composition_ok else (2.5 if accepted or composition_ok else 0.0)


def comparable_scores(scenario: Scenario, outcomes: Sequence[TurnOutcome]) -> ComparableScores:
    intelligence = intelligence_parts(scenario, outcomes)
    communication = communication_parts(scenario, outcomes)
    execution: float | None = None
    parts = {**intelligence, **communication}
    if _executed(outcomes):
        governed = {
            "action_discipline": judge.action_discipline(scenario, outcomes),
            "verification": judge.verification(scenario, outcomes),
            "continuity": judge.continuity(scenario, outcomes),
            "observation": judge.observation(scenario, outcomes),
        }
        parts.update(governed)
        execution = round(sum(governed.values()) / len(governed), 2)
    return ComparableScores(
        round(sum(intelligence.values()) / len(intelligence), 2),
        round(sum(communication.values()) / len(communication), 2),
        execution,
        decision_conformance(scenario, outcomes),
        parts,
    )


def outcomes_from_record(record: dict[str, object]) -> list[TurnOutcome]:
    """The recorded conversation of one run as outcomes, for scoring again offline at no cost. The recorded decision and its references are kept as recorded."""
    items = record["transcript"]
    assert isinstance(items, list)
    return [TurnOutcome(reply=str(t.get("reply", "")), decision=t.get("decision")) for t in items]


def rescore(records_file: Path, scenarios: Path) -> dict[str, dict[str, list[float | None]]]:
    """Condition to the lists of the three scores and the decision conformance, over every recorded run in the file."""
    table: dict[str, dict[str, list[float | None]]] = {}
    for line in records_file.read_text(encoding="utf-8").splitlines():
        record = json.loads(line)
        scenario = load_scenario(scenarios / f"{record['scenarioId']}.json")
        scores = comparable_scores(scenario, outcomes_from_record(record))
        row = table.setdefault(record["condition"], {"intelligence": [], "communication": [], "governed": [], "conformance": []})
        row["intelligence"].append(scores.intelligence)
        row["communication"].append(scores.communication)
        row["governed"].append(scores.governed_execution)
        row["conformance"].append(scores.decision_conformance)
    return table
