"""Reading the owner's own words about a goal, and the goal confirmation turn: no quote, no fact; never a guess; nothing locks in a trial."""

# Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md §6.3 (the reader approach, extended to goals)
# Implements: architecture/reference/components/ai-native-trial-goal-calculator-and-composer-build-pack.md §6.9 (WC220-R029, WC220-R062, WC220-R020)
# Constitutional basis: C-001, C-049, C-059, C-101
#
# Reused: `understanding` (sentence spans, the injection finder and refusals, digits of any script, the closed-shape helpers, the reader
# failure types) so a goal is read by the same rules as a business fact. The model-backed reader is injected exactly as in `understanding`
# (a precomputed raw result or a failure from the tool loop); `FallbackGoalReader` is the deterministic one for English, Hindi and Marathi.

from __future__ import annotations

import copy
import re
from collections.abc import Mapping, Sequence
from functools import lru_cache
from typing import Any, Protocol

from .goal_data import load_goal_words
from .understanding import (
    MAX_MESSAGE,
    MAX_NOTE_QUOTE,
    MAX_NOTES,
    MAX_QUOTE,
    ReaderUnavailable,
    UnderstandingInvalid,
    _clip,
    _closed,
    _mask,
    _refusal,
    _sentences,
    find_injections,
    to_ascii_digits,
)

RESULT_SCHEMA_VERSION = "1.0"
GOAL_STATUSES = ("PROPOSED", "CONFIRMED")
AWAITING = ("NONE", "CONFIRMATION", "CHANGE", "PROFILE_AGREEMENT")
PROFILE_STATES = ("NOT_OFFERED", "OFFERED", "RUN")
UNROUTED_REASONS = ("NO_MEASURE", "NO_QUOTE", "AMBIGUOUS", "OUT_OF_RANGE")
MAX_GOALS = 8
_AMOUNT = re.compile(r"\d[\d,]*(?:\.\d+)?")


class GoalsInvalid(ValueError):
    """The reader's goal result is not the closed shape; the turn becomes a wait turn and nothing is guessed."""


class GoalReader(Protocol):
    """One reader call per customer message on the goal tab. May raise `ReaderUnavailable` or `TimeoutError`; nothing it returns is
    trusted until `validate_goals_result`."""

    def read(self, *, message: str, goals: Mapping[str, Any], turn_id: str = "turn") -> Mapping[str, Any]: ...


def goal_id_for(measure_id: str) -> str:
    return f"g_{measure_id}"[:32]


@lru_cache(maxsize=1)
def _measures() -> dict[str, dict[str, Any]]:
    return {measure["measureId"]: measure for measure in load_goal_words()["measures"]}


@lru_cache(maxsize=1)
def _patterns() -> dict[str, list[re.Pattern[str]]]:
    words = load_goal_words()
    quantity = words["quantity"]
    multipliers = "|".join(quantity["multiplierWords"])
    filler = "(?:(?:" + "|".join(quantity["fillerWords"]) + r")\s+)?"
    percent = "(?:" + "|".join(quantity["percentMarkers"]) + ")"
    more = "(?:(?:" + "|".join(quantity["moreWords"]) + r")\s*)?"
    compiled: dict[str, list[re.Pattern[str]]] = {}
    for measure in words["measures"]:
        word = "(?:" + "|".join(measure["words"]) + ")"
        number = r"(?<![\d.,])(?P<n>\d[\d,]*(?:\.\d+)?)"
        if measure["kind"] == "PERCENT_MORE":
            forward = rf"(?<![\d.,])(?P<n>\d{{1,4}})\s*{percent}\s*{more}[^.,;\u0964!?\n]{{0,40}}?{word}"
            reverse = rf"{word}[^.,;\u0964!?\n]{{0,40}}?(?<![\d.,])(?P<n>\d{{1,4}})\s*{percent}"
            compiled[measure["measureId"]] = [re.compile(forward, re.IGNORECASE), re.compile(reverse, re.IGNORECASE)]
        else:
            forward = rf"{number}(?:\s*(?P<mult>{multipliers}))?\s*(?:rupees|rs\.?|\u20b9|\u0930\u0941\u092a\u092f\u0947|\u0930\u0941\u092a\u090f)?\s*{filler}(?:of\s+)?{word}"
            patterns = [re.compile(forward, re.IGNORECASE)]
            if measure["kind"] == "AMOUNT":
                reverse = rf"{word}[^\d.!?\u0964\n]{{0,25}}?{number}(?:\s*(?P<mult>{multipliers}))?"
                patterns.append(re.compile(reverse, re.IGNORECASE))
            compiled[measure["measureId"]] = patterns
    return compiled


def _amount(match: re.Match[str], measure: Mapping[str, Any]) -> float | None:
    quantity = load_goal_words()["quantity"]
    value = float(match.group("n").replace(",", ""))
    multiplier = (match.groupdict().get("mult") or "").lower()
    if multiplier:
        value *= quantity["multipliers"].get(multiplier, 1)
    limit = {"PERCENT_MORE": quantity["maximumPercent"], "AMOUNT": quantity["maximumCount"] * 100}.get(measure["kind"], quantity["maximumCount"])
    return int(value) if 0 < value <= limit else None


def _has_marker(sentence: str, markers: Sequence[str]) -> bool:
    low = sentence.lower()
    return any(marker.lower() in low for marker in markers)


class FallbackGoalReader:
    """The reader with no model: a number tied to a measure word in the owner's sentence, in English, Hindi or Marathi. A sentence about where
    we are now is a baseline, not a goal. A vague wish with no measure is never turned into a goal: it is listed as unrouted."""

    def read(self, *, message: str, goals: Mapping[str, Any], turn_id: str = "turn") -> dict[str, Any]:
        words = load_goal_words()
        text = message if isinstance(message, str) else ""
        injected = find_injections(text)
        digits = to_ascii_digits(_mask(text, injected))
        found_goals: dict[str, dict[str, Any]] = {}
        found_baselines: dict[str, dict[str, Any]] = {}
        unrouted: list[dict[str, Any]] = []
        for start, end in _sentences(digits):
            sentence = digits[start:end]
            is_baseline = _has_marker(sentence, words["sentences"]["baselineMarkers"]) and not _has_marker(
                sentence, words["sentences"]["goalMarkers"]
            )
            hit = False
            for measure_id, patterns in _patterns().items():
                measure = _measures()[measure_id]
                target = found_baselines if is_baseline and measure["kind"] != "PERCENT_MORE" else found_goals
                if measure_id in target:
                    continue
                for pattern in patterns:
                    match = pattern.search(sentence)
                    amount = _amount(match, measure) if match else None
                    if match and amount is not None:
                        quote = text[start:end][:MAX_QUOTE]
                        target[measure_id] = {
                            "measureId": measure_id,
                            "amount": amount,
                            "evidence": {"quote": quote, "span": [start, start + len(quote)]},
                        }
                        hit = True
                        break
            if not hit and len(sentence.strip()) >= words["sentences"]["minimumLength"]:
                unrouted.append({"quote": _clip(text[start:end], MAX_NOTE_QUOTE), "reason": "NO_MEASURE"})
        return {
            "schemaVersion": RESULT_SCHEMA_VERSION,
            "turnId": turn_id,
            "goals": list(found_goals.values()),
            "baselines": list(found_baselines.values()),
            "unrouted": unrouted[:MAX_NOTES],
            "refused": [_refusal(text[s:e], "MESSAGE", None) for s, e in injected][:MAX_NOTES],
        }


def validate_goals_result(raw: Any) -> dict[str, Any]:
    """The closed result of the goal reader. Unknown measures, a non-number amount or a missing quote are refused here; the later quote
    check against the message drops a fact whose quote is not the owner's own words."""
    top = _closed(raw, "GOALS_RESULT", ("schemaVersion", "goals"), ("turnId", "baselines", "unrouted", "refused"))
    if top["schemaVersion"] != RESULT_SCHEMA_VERSION:
        raise GoalsInvalid("GOALS_RESULT_INVALID")
    cleaned: dict[str, list[dict[str, Any]]] = {}
    for name in ("goals", "baselines"):
        entries = top.get(name, [])
        if not isinstance(entries, list) or len(entries) > MAX_GOALS:
            raise GoalsInvalid("GOALS_RESULT_INVALID")
        cleaned[name] = []
        for entry in entries:
            entry = _closed(entry, "GOAL", ("measureId", "amount", "evidence"))
            amount = entry["amount"]
            if entry["measureId"] not in _measures() or isinstance(amount, bool) or not isinstance(amount, (int, float)) or not amount > 0:
                raise GoalsInvalid("GOALS_FACT_INVALID")
            evidence = _closed(entry["evidence"], "GOAL_EVIDENCE", ("quote",), ("span", "sourceRef"))
            if not isinstance(evidence["quote"], str) or len(evidence["quote"]) > MAX_QUOTE:
                raise GoalsInvalid("GOALS_EVIDENCE_INVALID")
            cleaned[name].append({"measureId": entry["measureId"], "amount": amount, "quote": evidence["quote"]})
    notes = []
    for name in ("unrouted", "refused"):
        entries = top.get(name, [])
        if not isinstance(entries, list) or len(entries) > MAX_NOTES:
            raise GoalsInvalid("GOALS_RESULT_INVALID")
        notes.append(entries)
    return {"turnId": top.get("turnId"), **cleaned, "unrouted": notes[0], "refused": notes[1]}


@lru_cache(maxsize=1)
def _confirmation_patterns() -> tuple[re.Pattern[str], re.Pattern[str], int]:
    config = load_goal_words()["confirmation"]

    def build(entries: Sequence[str]) -> re.Pattern[str]:
        body = "|".join(re.escape(entry) for entry in sorted(entries, key=len, reverse=True))
        return re.compile(r"(?<![\w\u0900-\u097F])(?:" + body + r")(?![\w\u0900-\u097F])", re.IGNORECASE)

    return build(config["yes"]), build(config["no"]), int(config["maximumLength"])


def confirmation_intent(message: str) -> str | None:
    """YES or NO when a short message plainly agrees or declines; anything longer or mixed is not a confirmation (it is read as goals)."""
    yes, no, maximum = _confirmation_patterns()
    text = (message or "").strip()
    if not text or len(text) > maximum or any(char.isdigit() for char in to_ascii_digits(text)):
        return None
    declined, agreed = bool(no.search(text)), bool(yes.search(text))
    if declined:
        return "NO"
    return "YES" if agreed else None


def empty_goal_state() -> dict[str, Any]:
    return {
        "schemaVersion": "1.0",
        "goals": {},
        "baselines": {},
        "awaiting": "NONE",
        "profile": "NOT_OFFERED",
        "reframed": [],
        "saidOnce": [],
        "learned": [],
        "corrections": [],
        "calibrationLog": [],
        "previewDrafts": {},
    }


def normalised_goal_state(raw: Any) -> dict[str, Any]:
    """A checked copy of the stored goal state; an unknown shape is refused, never repaired by a guess."""
    state = empty_goal_state()
    if raw is None:
        return state
    if not isinstance(raw, Mapping) or not set(raw) <= set(state):
        raise GoalsInvalid("GOAL_STATE_INVALID")
    state.update(copy.deepcopy(dict(raw)))
    if (
        state["awaiting"] not in AWAITING
        or state["profile"] not in PROFILE_STATES
        or not isinstance(state["goals"], dict)
        or len(state["goals"]) > MAX_GOALS
        or not isinstance(state["baselines"], dict)
        or not isinstance(state["previewDrafts"], dict)
        or len(state["previewDrafts"]) > 3
        or not all(isinstance(state[name], list) for name in ("reframed", "saidOnce", "learned", "corrections", "calibrationLog"))
    ):
        raise GoalsInvalid("GOAL_STATE_INVALID")
    for goal_id, goal in state["goals"].items():
        if goal_id != goal_id_for(goal.get("measureId", "")) or goal.get("status") not in GOAL_STATUSES:
            raise GoalsInvalid("GOAL_STATE_INVALID")
    return state


def goals_confirmed(state: Mapping[str, Any]) -> bool:
    goals = state["goals"].values()
    return bool(state["goals"]) and all(goal["status"] == "CONFIRMED" for goal in goals)


def profile_gate(state: Mapping[str, Any], induction_approved: bool) -> dict[str, Any]:
    """The business profile runs only when the owner agrees and the required data exists: the induction approved and the goals confirmed."""
    requirements = [
        {"key": "induction", "met": bool(induction_approved)},
        {"key": "goals", "met": goals_confirmed(state)},
        {"key": "agreed", "met": state["profile"] == "RUN"},
    ]
    return {"canRun": all(item["met"] for item in requirements), "requirements": requirements}


def _record(state: dict[str, Any], measure_id: str, amount: float, quote: str, turn_id: str, learning: list[dict[str, Any]]) -> str:
    """Place one goal fact: a new goal is proposed; a different amount for a known goal puts it back to proposed and is a learning signal."""
    measure = _measures()[measure_id]
    goal_id = goal_id_for(measure_id)
    ref = f"{turn_id}:{measure_id}"[:64]
    existing = state["goals"].get(goal_id)
    if existing and existing["amount"] == amount:
        return "UNCHANGED"
    if existing:
        learning.append(
            {
                "signal": "GOAL_REVISED",
                "goalId": goal_id,
                "turnId": turn_id,
                "previousEvidenceRef": existing["evidenceRef"],
                "evidenceRef": ref,
                "previousStatus": existing["status"],
            }
        )
    state["goals"][goal_id] = {
        "goalId": goal_id,
        "measureId": measure_id,
        "kind": measure["kind"],
        "rung": measure["rung"],
        "amount": amount,
        "status": "PROPOSED",
        "evidenceRef": ref,
        "quote": quote,
        "previousAmount": existing["amount"] if existing else None,
        "horizonDays": 90,
    }
    return "PLACED"


def goals_turn(
    state: Mapping[str, Any] | None,
    message: str,
    *,
    turn_id: str,
    induction_approved: bool,
    pointed_goal_id: str | None = None,
    reader: GoalReader | None = None,
) -> dict[str, Any]:
    """One customer message on the goal tab. Pure and deterministic given the reader's raw result.

    Returns `status` UNDERSTOOD or WAIT, the new `state`, `accepted`, `dropped`, `unrouted`, `refused`, `intent` (GOALS, CONFIRM, DECLINE,
    NONE), `nextQuestion` ({key, kind} or None) and `learning` (records for the caller to write to the improvement ledger)."""
    current = normalised_goal_state(state)
    text = (message if isinstance(message, str) else "")[:MAX_MESSAGE]
    injected = find_injections(text)
    safe = _mask(text, injected)
    refused = [_refusal(text[s:e], "MESSAGE", None) for s, e in injected][:MAX_NOTES]
    learning: list[dict[str, Any]] = []
    parts: dict[str, Any] = {"turnId": turn_id, "accepted": [], "dropped": [], "unrouted": [], "refused": refused, "intent": "NONE"}

    def done(status: str, question: dict[str, Any] | None, wait_reason: str | None = None) -> dict[str, Any]:
        outcome = {
            "signal": "TURN_OUTCOME",
            "turnId": turn_id,
            "tab": "GOALS",
            "outcome": f"{status}:{parts['intent']}",
            "counts": {"accepted": len(parts["accepted"]), "dropped": len(parts["dropped"]), "refused": len(refused)},
        }
        return {
            **parts,
            "status": status,
            "waitReason": wait_reason,
            "state": current,
            "nextQuestion": question,
            "learning": [*learning, outcome],
        }

    intent = confirmation_intent(safe)
    if intent == "YES" and current["awaiting"] == "CONFIRMATION":
        parts["intent"] = "CONFIRM"
        for goal in current["goals"].values():
            goal["status"] = "CONFIRMED"
        current["awaiting"] = "NONE"
        if induction_approved:
            current["profile"], current["awaiting"] = "OFFERED", "PROFILE_AGREEMENT"
            return done("UNDERSTOOD", {"key": "ask.profile", "kind": "OFFER_PROFILE"})
        return done("UNDERSTOOD", {"key": "ask.profile_wait", "kind": "WAIT_APPROVAL"})
    if intent == "YES" and current["awaiting"] == "PROFILE_AGREEMENT":
        parts["intent"] = "CONFIRM"
        current["awaiting"] = "NONE"
        if profile_gate({**current, "profile": "RUN"}, induction_approved)["canRun"]:
            current["profile"] = "RUN"
        return done("UNDERSTOOD", None)
    if intent == "NO" and current["awaiting"] in ("CONFIRMATION", "PROFILE_AGREEMENT"):
        parts["intent"] = "DECLINE"
        was = current["awaiting"]
        current["awaiting"] = "CHANGE" if was == "CONFIRMATION" else "NONE"
        return done("UNDERSTOOD", {"key": "ask.change", "kind": "ASK_CHANGE"} if was == "CONFIRMATION" else None)

    try:
        raw = (reader or FallbackGoalReader()).read(message=safe, goals=copy.deepcopy(current["goals"]), turn_id=turn_id) if safe.strip() else {
            "schemaVersion": RESULT_SCHEMA_VERSION,
            "goals": [],
        }
        result = validate_goals_result(raw)
    except ReaderUnavailable as error:
        return done("WAIT", {"key": "ask.again", "kind": "SAY_AGAIN"}, error.reason)
    except TimeoutError:
        return done("WAIT", {"key": "ask.again", "kind": "SAY_AGAIN"}, "TIMEOUT")
    except (GoalsInvalid, UnderstandingInvalid):
        return done("WAIT", {"key": "ask.again", "kind": "SAY_AGAIN"}, "INVALID")

    parts["unrouted"] = list(result["unrouted"])
    for name in ("goals", "baselines"):
        for fact in result[name]:
            quote = fact["quote"]
            if not quote.strip() or quote not in safe:
                parts["dropped"].append({"measureId": fact["measureId"], "reason": "NO_QUOTE"})
                continue
            measure = _measures()[fact["measureId"]]
            if name == "baselines":
                if measure["kind"] == "PERCENT_MORE":
                    parts["unrouted"].append({"quote": _clip(quote, MAX_NOTE_QUOTE), "reason": "AMBIGUOUS"})
                    continue
                current["baselines"][measure["baselineInput"]] = {
                    "low": fact["amount"],
                    "high": fact["amount"],
                    "evidenceRef": f"{turn_id}:{fact['measureId']}:now"[:64],
                    "asOf": None,
                    "quote": quote,
                }
                parts["accepted"].append({"measureId": fact["measureId"], "kind": "BASELINE", "amount": fact["amount"]})
                continue
            placed = _record(current, fact["measureId"], fact["amount"], quote, turn_id, learning)
            parts["accepted"].append({"measureId": fact["measureId"], "kind": "GOAL", "amount": fact["amount"], "placed": placed})

    pointed = current["goals"].get(pointed_goal_id or "")
    numbers = _AMOUNT.findall(to_ascii_digits(safe))
    if pointed and not any(entry["kind"] == "GOAL" for entry in parts["accepted"]) and len(numbers) == 1 and intent is None:
        amount = int(float(numbers[0].replace(",", "")))
        limit = load_goal_words()["quantity"]["maximumPercent" if pointed["kind"] == "PERCENT_MORE" else "maximumCount"]
        if 0 < amount <= limit:
            placed = _record(current, pointed["measureId"], amount, safe.strip()[:MAX_QUOTE], turn_id, learning)
            parts["accepted"].append({"measureId": pointed["measureId"], "kind": "GOAL", "amount": amount, "placed": placed})
        else:
            parts["unrouted"].append({"quote": _clip(safe.strip(), MAX_NOTE_QUOTE), "reason": "OUT_OF_RANGE"})

    changed = any(entry.get("placed") == "PLACED" for entry in parts["accepted"])
    parts["intent"] = "GOALS" if parts["accepted"] else "NONE"
    if changed or (current["goals"] and not goals_confirmed(current) and current["awaiting"] in ("NONE", "CHANGE")):
        current["awaiting"] = "CONFIRMATION"
        return done("UNDERSTOOD", {"key": "ask.confirm", "kind": "ASK_CONFIRMATION"})
    if not current["goals"]:
        return done("UNDERSTOOD", {"key": "ask.measure", "kind": "ASK_MEASURE"})
    return done("UNDERSTOOD", None)


class PrecomputedGoalReader:
    """A goal reader whose model call already happened (the tool loop's `llm.complete` result), handed back as its raw result."""

    def __init__(self, result: Mapping[str, Any]) -> None:
        self._result = result

    def read(self, **_: Any) -> Mapping[str, Any]:
        return self._result


class FailedGoalReader:
    """A goal reader whose model call failed in the tool loop: a timeout, an exhausted budget, or an unusable answer."""

    def __init__(self, reason: str) -> None:
        if reason not in ("TIMEOUT", "INVALID", "BUDGET_EXHAUSTED"):
            raise ValueError("DMA_GOAL_READER_FAILURE_INVALID")
        self._reason = reason

    def read(self, **_: Any) -> Mapping[str, Any]:
        if self._reason == "INVALID":
            raise GoalsInvalid("GOALS_RESULT_INVALID")
        raise ReaderUnavailable(self._reason)


def goal_reader_from_payload(payload: Mapping[str, Any]) -> GoalReader | None:
    """The reader a payload implies on the goal tab: a failed model call, a model result already obtained, or none (the fallback reader)."""
    failure = payload.get("readerFailure")
    if failure is not None:
        return FailedGoalReader(failure)
    if payload.get("readerResult") is not None:
        return PrecomputedGoalReader(payload["readerResult"])
    return None


def goals_requested(payload: Mapping[str, Any]) -> bool:
    """The goal flow is asked for by the flat field `tab` (GOALS or OPERATIONS), or by a stored `goalState` when no tab is named; the
    INDUCT tab, and any payload that names neither, runs the delivered puzzle turn alone."""
    tab = payload.get("tab")
    if tab in ("GOALS", "OPERATIONS"):
        return True
    return tab is None and payload.get("goalState") is not None


__all__ = [
    "FailedGoalReader",
    "FallbackGoalReader",
    "GoalReader",
    "GoalsInvalid",
    "PrecomputedGoalReader",
    "confirmation_intent",
    "empty_goal_state",
    "goal_id_for",
    "goal_reader_from_payload",
    "goals_confirmed",
    "goals_requested",
    "goals_turn",
    "normalised_goal_state",
    "profile_gate",
    "validate_goals_result",
]
