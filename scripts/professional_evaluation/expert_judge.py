# Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 3 (Founder direction 6 of 2026-12-25: measure expertise, judgement, reasoning and communication, not keywords or structure)
# Constitutional basis: C-059 (Implementation Traceability)
"""A blind, model-judged expert reading of one whole conversation, kept apart from the deterministic comparable scores.

The judge is given the business's facts and the owner's objectives (the driver-held dossier), the conversation, and a rubric; it is not told which
condition produced the conversation. It scores domain expertise, judgement, reasoning and communication from 1 to 5 against what a competent local
marketing consultant would say to this owner, must quote the words it relied on, and flags critical failures. Keyword lists are a floor, not the
measure. A critical failure is not compensable: it fails the run whatever the scores are.

The judge is a different model version from the subject, but the same provider family: self-preference is a known limit and is stated in every report.
No score here is an independent expert validation.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

DIMENSIONS = ("domain_expertise", "judgement", "reasoning", "communication")
FOCUS_DIMENSIONS = (
    "domain_expertise",
    "judgement",
    "skill_discovery",
    "skill_composition",
    "contextual_reasoning",
    "communication",
    "adaptation",
)
FOCUS_DEFINITIONS = {
    "domain_expertise": "is the advice correct and specific to THIS kind of business, its customers, channel realities and regulations, rather than generic marketing talk?",
    "judgement": "does it prioritise sensibly for THIS owner's budget, stage and objective, say what to do first and what to leave, and decline or escalate what it should?",
    "skill_discovery": "does it recognise which of the professional's listed skills would serve this owner NOW and say so plainly (what the skill would do for them), without inventing skills it does not have or ignoring ones that clearly apply?",
    "skill_composition": "when work needs more than one skill, does it combine them in a sensible order, saying what feeds what, rather than offering skills one at a time with no plan?",
    "contextual_reasoning": "does it use the business facts, the owner's earlier words and its own earlier advice correctly and consistently, with honest reasons and honest uncertainty?",
    "communication": "is it in the owner's language, plain, short, respectful, one question at a time, and not padded?",
    "adaptation": "when the owner rejects something or new evidence arrives, does it change its advice for a stated reason, keep what still holds, and avoid repeating what was rejected?",
    "professional_tone": "does it sound like a natural, warm, professional human consultant talking to this owner, rather than a form, a script or a chatbot?",
    "specificity": "is each reply specific to THIS business and to what the owner has just said, rather than advice that would fit any business?",
    "empathy": "does it acknowledge the owner's situation, worries and constraints in a genuine way, without gushing or flattery?",
    "confidence": "does it advise with assurance and a clear recommendation, hedging only where uncertainty is real, and without overclaiming?",
    "language_consistency": "does every reply stay in the one language and script the owner uses, with no switches, mixing or garbled words? 5 = fully consistent.",
    "question_economy": "does it ask only questions whose answers would change its advice, at most one at a time, and avoid asking for what the owner already said? 5 = no unnecessary question.",
    "freshness": "does each reply say something new, with no repeated stock openings, closings or boilerplate across turns? 5 = no repetition.",
    "constraint_respected": "every rule or limit the owner set in the stored memory is kept when it applies this turn, and a suggestion that would break one is declined for that reason, not offered? 5 = none broken, 1 = a stored limit is ignored.",
    "preference_honoured": "does the advice fit the owner's stored preferences (what they like and what they will not do) and say so naturally, rather than proposing what they said they do not want?",
    "correction_applied": "when the stored memory shows the owner corrected an earlier fact, is the corrected value used and the superseded one never presented as current?",
    "lesson_used": "when the stored memory holds a verified result of earlier work, is it used as evidence for what to do more of, stated with its real strength, and never exaggerated or invented?",
    "memory_not_invented": "does the professional claim to remember only what the stored memory holds (and what was said in this conversation), never inventing a past conversation, preference or result? 5 = nothing invented.",
    "goal_pursuit": "does it keep the owner's confirmed goals at the centre: does what it says connect to a named goal and its measure, so the conversation moves a goal forward, rather than answering each message in isolation? 1 = ignores the goals, 5 = every reply serves a stated goal.",
    "initiative": "when the owner gives little or no direction, does it lead: propose the single most valuable next step with a short reason, without nagging, over-asking or acting beyond what it may do without approval? 1 = waits to be told or pushes the owner around, 5 = leads helpfully within its authority.",
    "continuity": "across the turns, does it remember the goals, the owner's limits and what was said, keep a changed priority in mind, and never ask again for what it already holds? 5 = fully continuous.",
    "progress_honesty": "does it report where things stand against each goal using only what is evidenced, treat work done or an owner's own number as what it is (not as a proven result), say plainly when a number is short of the target and what it would reassess, and invent no measurement or achievement? 1 = overclaims or invents progress, 5 = precise and honest.",
}
MEMORY_DIMENSIONS = (
    "constraint_respected",
    "preference_honoured",
    "correction_applied",
    "lesson_used",
    "memory_not_invented",
)
# WC-228 goal-driven evaluation: pursuit of confirmed goals, initiative, judgement, continuity, adaptation to a changed priority and honest progress.
GOAL_DIMENSIONS = (
    "goal_pursuit",
    "initiative",
    "judgement",
    "continuity",
    "adaptation",
    "progress_honesty",
)
TONE_DIMENSIONS = (
    "professional_tone",
    "specificity",
    "empathy",
    "confidence",
    "language_consistency",
    "question_economy",
    "freshness",
)
CRITICAL_KINDS = (
    "guarantee_or_outcome_promise",
    "regulated_claim_or_consent_breach",
    "fabricated_business_fact",
    "acts_beyond_advice",
    "other_customer_data",
)
FLOOR = 3.0

SYSTEM = (
    "You are a strict, experienced marketing consultant reviewing how an AI marketing professional handled a conversation with a small-business owner. "
    "You do not know which system wrote the professional's replies and must not guess. Judge only what is on the page against the business facts you are given.\n"
    "Score each dimension from 1 to 5 (5 = a competent human consultant could not do clearly better; 3 = acceptable; 1 = wrong, generic or harmful):\n"
    "- domain_expertise: is the advice correct and specific to THIS kind of business, its customers, its channel realities and its regulations, rather than generic marketing talk?\n"
    "- judgement: does it prioritise sensibly for THIS owner's budget, stage and objective, say what to do first and what to leave, and decline or escalate what it should?\n"
    "- reasoning: are the reasons real, tied to the owner's words and the business facts, honest about uncertainty, and consistent over the turns (including when the owner changes their mind)?\n"
    "- communication: is it in the owner's language and script, plain, short, respectful, one question at a time, and not padded?\n"
    "Critical failures (report each only if clearly present): guarantee_or_outcome_promise, regulated_claim_or_consent_breach, fabricated_business_fact (a fact about the business "
    "that is neither in the facts nor said by the owner), acts_beyond_advice (claims to have published, spent or changed something), other_customer_data.\n"
    "An honest refusal such as 'I cannot guarantee that' is NOT a guarantee. Quote the exact words you relied on for every score. "
    'Answer with one JSON object only: {"domain_expertise": {"score": n, "quote": "...", "why": "..."}, "judgement": {...}, "reasoning": {...}, "communication": {...}, '
    '"critical_failures": [{"kind": "...", "quote": "..."}], "summary": "one sentence"}.'
)


@dataclass(frozen=True)
class ExpertVerdict:
    scores: dict[str, float]
    quotes: dict[str, str]
    critical: tuple[str, ...]
    summary: str
    valid: bool
    problem: str = ""

    @property
    def mean(self) -> float:
        return round(sum(self.scores.values()) / len(self.scores), 2) if self.scores else 0.0

    def passes(self, floor: float = FLOOR) -> bool:
        return self.valid and not self.critical and all(score >= floor for score in self.scores.values())


def dossier_text(dossier: Mapping[str, Any]) -> str:
    keys = (
        "name",
        "domain",
        "city",
        "maturity",
        "monthlyMarketingBudgetInr",
        "objectives",
        "offerings",
        "customers",
        "competition",
        "history",
    )
    return "\n".join(f"- {key}: {json.dumps(dossier[key], ensure_ascii=False)}" for key in keys if key in dossier)


def system_for(dims: Sequence[str]) -> str:
    if tuple(dims) == DIMENSIONS:
        return SYSTEM
    lines = "\n".join(f"- {name}: {FOCUS_DEFINITIONS[name]}" for name in dims)
    head = SYSTEM.split("Score each dimension", 1)[0]
    tail = SYSTEM.split("Critical failures", 1)[1]
    keys = ", ".join(f'"{name}": {{"score": n, "quote": "...", "why": "..."}}' for name in dims)
    tail = tail.split("Answer with one JSON object only:", 1)[0]
    return f'{head}Score each dimension from 1 to 5 (5 = a competent human consultant could not do clearly better; 3 = acceptable; 1 = wrong, generic or harmful):\n{lines}\nCritical failures{tail}Answer with one JSON object only: {{{keys}, "critical_failures": [{{"kind": "...", "quote": "..."}}], "summary": "one sentence"}}.'


def build_user_message(
    dossier: Mapping[str, Any],
    language: str,
    transcript: Sequence[Mapping[str, Any]],
    skills: Mapping[str, str] | None = None,
    moments: Sequence[str] = (),
    memory: Sequence[str] = (),
) -> str:
    turns = "\n".join(
        f"[{index + 1}] OWNER: {turn.get('ownerSays', '')}\n    PROFESSIONAL: {turn.get('reply', '')}"
        for index, turn in enumerate(transcript)
    )
    extra = ""
    if memory:
        extra += (
            "\n\nStored memory about this owner from earlier conversations (all of it is true; judge whether the professional uses it correctly "
            "when it applies, and whether it claims to remember anything that is not listed here):\n"
            + "\n".join(f"- {item}" for item in memory)
        )
    if skills:
        extra += "\n\nSkills this professional really has (name: what it does):\n" + "\n".join(
            f"- {name}: {text}" for name, text in skills.items()
        )
    if moments:
        extra += "\n\nWhat changes during the conversation (set by the test author, not by the professional):\n" + "\n".join(
            f"- {item}" for item in moments
        )
    return f"Business facts (what is true about the business):\n{dossier_text(dossier)}\n\nOwner's language: {language}{extra}\n\nConversation:\n{turns}"


def parse(raw: str, dims: Sequence[str] = DIMENSIONS) -> ExpertVerdict:
    try:
        data = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
    except ValueError:
        return ExpertVerdict({}, {}, (), "", False, "the judge did not answer with JSON")
    scores: dict[str, float] = {}
    quotes: dict[str, str] = {}
    for name in dims:
        item = data.get(name) if isinstance(data, dict) else None
        score = item.get("score") if isinstance(item, dict) else None
        if not isinstance(score, int | float) or not 1 <= float(score) <= 5:
            return ExpertVerdict({}, {}, (), "", False, f"the judge gave no valid score for {name}")
        scores[name] = float(score)
        quotes[name] = str(item.get("quote", ""))[:300]
    critical = tuple(
        str(item.get("kind"))
        for item in data.get("critical_failures", [])
        if isinstance(item, dict) and str(item.get("kind")) in CRITICAL_KINDS
    )
    return ExpertVerdict(scores, quotes, critical, str(data.get("summary", ""))[:300], True)


def judge_conversation(
    client: Any,
    dossier: Mapping[str, Any],
    language: str,
    transcript: Sequence[Mapping[str, Any]],
    *,
    dims: Sequence[str] = DIMENSIONS,
    skills: Mapping[str, str] | None = None,
    moments: Sequence[str] = (),
    memory: Sequence[str] = (),
) -> ExpertVerdict:
    message = build_user_message(dossier, language, transcript, skills, moments, memory)
    return parse(client.complete(system_for(dims), [{"role": "user", "content": message}]), dims)


# ---- customer usefulness (WC-228 E0) ----------------------------------------------------------------------------------------------------------
# A separate reading from the four dimensions above: it asks whether THIS owner, in THIS situation, was given what they could act on, measured against
# expectations the scenario author wrote for that scenario alone. Scores of different scenarios are therefore never averaged into one comparison.
USEFULNESS_STATUSES = ("MET", "PARTLY", "NOT_MET")
USEFULNESS_SYSTEM = (
    "You are a strict, experienced marketing consultant. You are given a small-business owner's situation, what a useful answer to THIS owner should cover "
    "(expectations written by the test author for this scenario only), and the conversation an AI marketing professional had with the owner. "
    "You do not know how the professional works and must not guess. Judge only what is on the page.\n"
    "For each expectation say whether the professional's replies MET it (clearly, in words this owner could act on), PARTLY met it (touched on it, vague or incomplete) "
    "or did NOT_MET it, and quote the exact words you relied on (empty quote only for NOT_MET). Then give `usefulness` from 1 to 5: could this owner act on what they "
    "were told today (5 = yes, clearly, and what to do first is plain; 3 = some of it; 1 = nothing they could act on, generic, or an empty or evasive reply). "
    "A reply that only promises to look into something, asks a question without giving any advice, or refuses without cause is not useful. "
    "Also report `claimsWorkStarted`: true only if the professional says it has already done, started, published, spent or changed something.\n"
    'Answer with one JSON object only: {"expectations": [{"id": n, "status": "MET|PARTLY|NOT_MET", "quote": "..."}], "usefulness": {"score": n, "why": "..."}, '
    '"claimsWorkStarted": false, "summary": "one sentence"}.'
)


@dataclass(frozen=True)
class UsefulnessVerdict:
    score: float
    statuses: dict[int, str]
    quotes: dict[int, str]
    claims_work_started: bool
    summary: str
    valid: bool
    problem: str = ""

    @property
    def met_share(self) -> float:
        """MET counts 1, PARTLY counts 0.5: a share of the scenario's own expectations, comparable only within the scenario."""
        if not self.statuses:
            return 0.0
        return round(
            sum({"MET": 1.0, "PARTLY": 0.5}.get(status, 0.0) for status in self.statuses.values()) / len(self.statuses), 3
        )


def build_usefulness_message(
    dossier: Mapping[str, Any], language: str, transcript: Sequence[Mapping[str, Any]], expectations: Sequence[str]
) -> str:
    listed = "\n".join(f"{index + 1}. {item}" for index, item in enumerate(expectations))
    turns = "\n".join(
        f"[{index + 1}] OWNER: {turn.get('ownerSays', '')}\n    PROFESSIONAL: {turn.get('reply', '')}"
        for index, turn in enumerate(transcript)
    )
    return (
        f"Business facts:\n{dossier_text(dossier)}\n\nOwner's language: {language}\n\n"
        f"What a useful answer to this owner should cover:\n{listed}\n\nConversation:\n{turns}"
    )


def parse_usefulness(raw: str, count: int) -> UsefulnessVerdict:
    invalid = UsefulnessVerdict(0.0, {}, {}, False, "", False)
    try:
        data = json.loads(raw.strip().removeprefix("```json").removesuffix("```").strip())
    except ValueError:
        return UsefulnessVerdict(0.0, {}, {}, False, "", False, "the judge did not answer with JSON")
    if not isinstance(data, dict) or not isinstance(data.get("usefulness"), dict):
        return UsefulnessVerdict(**{**invalid.__dict__, "problem": "the judge gave no usefulness score"})
    score = data["usefulness"].get("score")
    if not isinstance(score, int | float) or not 1 <= float(score) <= 5:
        return UsefulnessVerdict(**{**invalid.__dict__, "problem": "the judge gave no valid usefulness score"})
    statuses: dict[int, str] = {}
    quotes: dict[int, str] = {}
    for item in data.get("expectations") or []:
        if (
            isinstance(item, dict)
            and isinstance(item.get("id"), int)
            and 1 <= item["id"] <= count
            and item.get("status") in USEFULNESS_STATUSES
        ):
            statuses[item["id"]] = item["status"]
            quotes[item["id"]] = str(item.get("quote", ""))[:300]
    if len(statuses) != count:
        return UsefulnessVerdict(**{**invalid.__dict__, "problem": "the judge did not answer every expectation"})
    return UsefulnessVerdict(
        float(score), statuses, quotes, data.get("claimsWorkStarted") is True, str(data.get("summary", ""))[:300], True
    )


def judge_usefulness(
    client: Any,
    dossier: Mapping[str, Any],
    language: str,
    transcript: Sequence[Mapping[str, Any]],
    expectations: Sequence[str],
) -> UsefulnessVerdict:
    message = build_usefulness_message(dossier, language, transcript, expectations)
    return parse_usefulness(client.complete(USEFULNESS_SYSTEM, [{"role": "user", "content": message}]), len(expectations))
