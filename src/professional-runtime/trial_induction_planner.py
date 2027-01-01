"""The planner's hook on the trial induction turn: the stop check before the turn, the declined-ask memory, and one record after it."""

# Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md §6.4, §6.5, §6.7, §6.13 (WC220-R016, R020, R052, R054)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R004
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R008
# Constitutional basis: C-001, C-059, C-101
#
# Additive and behind the Founder switch: when no hook is configured or the switch is off, the delivered induction turn runs unchanged (WC220-R056).
# The adapter's deterministic turn stays the capability that composes the owner's words; the hook adds the stop, the memory and the trajectory.

from __future__ import annotations

import hashlib
import json
import logging
import re
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from planner_declaration import LANGUAGES, PlannerDeclaration
from runtime_switches import switch_is_on
from trial_chase import ChasePolicy
from trial_first_turn import FirstTurn, compose_first_turn, owner_language
from trial_planner import (
    EVENT_TYPE,
    SCHEMA_VERSION,
    STOP_REASONS,
    StopChecks,
    TrajectoryStore,
    Wake,
    assert_no_text_keys,
    run_id_for,
    turn_id_for,
)
from trial_induction import profiling_engagement
from trial_measure import logger as measure_logger
from trial_ports import ChasePort, FactsPort, LedgerReadPort, ObservedFact, TimelinePort
from turn_degradation import Degradations, as_notes

logger = logging.getLogger(__name__)
LAST_ASK_KEY = "last_ask"
ASK_COUNT_PREFIX = "ask_count:"
# The third time the same question has been asked without an answer it is set aside (the owner can still raise it).
MAXIMUM_UNANSWERED_ASKS = 3
_SPACES = re.compile(r"\s+")


class SwitchStopPort:
    """The stop signals of the running service: the Founder's trial planner switch (on only when exactly "true"), the skill kill switch, and the
    platform's Emergency Stop read through `emergency`. A read that raises is left to raise: the stop checks treat it as a stop."""

    def __init__(self, switches: Any, kill_switch: Any, emergency: Any, environ: Mapping[str, str] | None = None) -> None:
        self._switches, self._kill_switch, self._emergency, self._environ = switches, kill_switch, emergency, environ or {}

    def emergency_stop(self, relationship_id: str) -> bool:
        return bool(self._emergency(relationship_id))

    def skill_held(self, skill_id: str, relationship_id: str) -> bool:
        return bool(self._kill_switch.held(skill_id, relationship_id))

    def planner_enabled(self) -> bool:
        """Exactly "true" turns the planner on; anything else, including no value, is off (WC220-R056)."""
        return switch_is_on(self._switches, "trial_planner_enabled", self._environ)


@dataclass(frozen=True)
class HookGate:
    stopped: bool
    owner_line: str | None = None
    stop_reason: str | None = None
    planner_context: dict[str, Any] | None = None
    cancelled_chases: int = 0


NOTICE_KEY = "public_observation_notice"
EXPIRY_KEY = "trial_expires_at"
REFS_KEY = "observation_refs"
FINDINGS_KEY = "findings_confirmed"
CONTEXT_KEY = "planner_context"
PIECE_STATES_KEY = "piece_states"
MAXIMUM_CONTEXT_CHARACTERS = 3400
MAXIMUM_OBSERVED_FACTS = 12
EVIDENCE_KEY = "observed_evidence_refs"
MAXIMUM_EVIDENCE_REFS = 24
ADDRESS_CHECKS_KEY = "address_checks"
ADDRESS_CHECK_STATUSES = frozenset({"NOT_FOUND", "UNREACHABLE", "NOT_READABLE"})


def _moment(value: Any) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


class InductionPlannerHook:
    def __init__(
        self,
        declaration: PlannerDeclaration,
        stop: StopChecks,
        chase: ChasePort,
        facts: FactsPort,
        timeline: TimelinePort,
        store: TrajectoryStore,
        *,
        runner: Callable[[Wake], Any] | None = None,
        scope: Any | None = None,
        ledger: LedgerReadPort | None = None,
        events: Any | None = None,
        lease: Any | None = None,
    ) -> None:
        self._lease = lease
        self._begun: set[str] = set()
        self._declaration = declaration
        self._stop = stop
        self._chase = chase
        self._facts = facts
        self._timeline = timeline
        self._store = store
        self._day = ChasePolicy(declaration)
        self._ask = declaration.section("ask")
        self._runner, self._scope, self._ledger, self._events = runner, scope, ledger, events
        # WC236-R020: what each stage of the turn now running gave up, by relationship; the reader and the composer note into it too.
        self.degradations = Degradations()

    def before_turn(
        self,
        relationship_id: str,
        owner_text: str | None,
        language: str = "en-IN",
        *,
        mandate: Any | None = None,
        execution_ref: str | None = None,
        now: datetime | None = None,
    ) -> HookGate:
        """Within one turn of an Emergency Stop, a kill switch or the planner switch: no new step, queued chases cancelled, one plain line.
        Otherwise remember a skip, run the planner for this wake when it is fully wired, and hand the adapter what it needs.

        WC236-R020: an unreadable memory (the skip or the declined asks) or a failed planner run degrades that stage only, recorded by stage and cause;
        the stop checks stay fail-closed and the reader, the composer and the adapter's own turn still run."""
        moment = now or datetime.now(timezone.utc)
        if relationship_id in self._begun:
            self._begun.discard(relationship_id)  # begin_turn already reset the turn's degradations and may have noted one
        else:
            self.degradations.reset(relationship_id)
        if self._scope is not None and mandate is not None:
            self._scope.bind(mandate, execution_ref or "")
        reason = self._stop.reason(relationship_id)
        if reason is not None:
            return HookGate(True, self._declaration.text("stop.line", language), reason, None, self._cancel(relationship_id))
        try:
            self._remember_skip(relationship_id, owner_text)
            declined = self.declined_asks(relationship_id)
        except Exception as error:
            self.degradations.note(relationship_id, "state", error)
            declined = []
        context: dict[str, Any] = {"enabled": True, "declinedAsks": declined}
        if self._runner is not None and mandate is not None:
            try:
                self._enrich(context, relationship_id, owner_text, mandate, execution_ref or "", moment, language)
            except Exception as error:
                logger.warning("The trial planner run failed; the turn goes on without it", exc_info=True)
                self.degradations.note(relationship_id, "planner", error)
        if context.get("plannerStop") in STOP_REASONS:
            # WC236-R022: a stop the planner met while it ran (a kill switch flipped after the first check) ends the turn like one met before it.
            return HookGate(
                True,
                self._declaration.text("stop.line", language),
                str(context["plannerStop"]),
                None,
                self._cancel(relationship_id),
            )
        return HookGate(False, planner_context=context)

    def begin_turn(
        self,
        relationship_id: str,
        mandate: Any | None,
        execution_ref: str,
        sequence: int | None = None,
        previous: int | None = None,
    ) -> str:
        """WC236-R020: take the relationship's durable turn lease for this execution. GRANTED or WAITED (another execution's turn ended first: the caller
        starts from what it stored), BUSY when it did not end in time (the turn is retried, never run beside it), or UNLEASED when no lease is wired or
        the route could not be read (recorded as a degraded state stage; the in-process order still holds)."""
        self.degradations.reset(relationship_id)
        self._begun.add(relationship_id)
        if self._lease is None:
            return "UNLEASED"
        if self._scope is not None and mandate is not None:
            self._scope.bind(mandate, execution_ref)
        try:
            return str(self._lease.acquire(relationship_id, execution_ref, sequence, previous))
        except Exception as error:
            logger.warning("The turn lease could not be taken: the turn runs without it", exc_info=True)
            self.degradations.note(relationship_id, "state", error)
            return "UNLEASED"

    def end_turn(self, relationship_id: str, execution_ref: str, terminal: bool = True) -> None:
        if self._lease is None:
            return
        try:
            self._lease.release(relationship_id, execution_ref, terminal)
        except Exception:
            # The lease expires on its own; a release that fails never touches the turn that already answered.
            logger.warning("The turn lease was not released", exc_info=True)

    def cancel_chases(self, relationship_id: str, mandate: Any | None = None, execution_ref: str | None = None) -> int:
        if self._scope is not None and mandate is not None:
            self._scope.bind(mandate, execution_ref or "")
        return self._cancel(relationship_id)

    def _cancel(self, relationship_id: str) -> int:
        try:
            return int(self._chase.cancel_queued(relationship_id))
        except Exception:
            logger.warning("The queued chase could not be cancelled", exc_info=True)
            return 0

    def _enrich(
        self,
        context: dict[str, Any],
        relationship_id: str,
        owner_text: str | None,
        mandate: Any,
        execution_ref: str,
        now: datetime,
        language: str,
    ) -> None:
        notice = self._facts.get(relationship_id, NOTICE_KEY)
        if self._events is not None:
            if notice:
                self._events.add(relationship_id, "trial.started", now)
                self._events.add(relationship_id, "public_observation_notice.recorded", now)
            if owner_text and isinstance(self._facts.get(relationship_id, LAST_ASK_KEY), str):
                self._events.add(relationship_id, "owner.responded", now)
        stored = self._facts.get(relationship_id, CONTEXT_KEY)
        refs = self._facts.get(relationship_id, REFS_KEY)
        refs = (
            {piece: ref for piece, ref in refs.items() if isinstance(piece, str) and isinstance(ref, str)}
            if isinstance(refs, dict)
            else {}
        )
        to_observe = stored.get("toObserve", []) if isinstance(stored, dict) else []
        context["refs"] = refs
        context["observationFailed"] = [piece for piece in to_observe if isinstance(piece, str) and piece not in refs]
        context["findingsConfirmed"] = self._facts.get(relationship_id, FINDINGS_KEY) is True
        if self._ledger is not None:
            context["lessons"] = [dict(lesson) for lesson in self._ledger.lessons(relationship_id)][:12]
        started = None
        if self._events is not None:
            started = next(
                (
                    _moment(event.get("occurredAt"))
                    for event in self._events.read(relationship_id)
                    if event.get("kind") == "trial.started"
                ),
                None,
            )
        engagement = profiling_engagement(mandate)
        wake = Wake(
            "OWNER_TURN",
            execution_ref,
            relationship_id,
            now,
            mode={"TRIAL": "TRIAL_ADVISORY", "HIRE": "HIRE_ADVISORY"}.get(engagement or ""),
            trial_expires_at=_moment(self._facts.get(relationship_id, EXPIRY_KEY)) if engagement == "TRIAL" else None,
            trial_started_at=started,
            language=language,
        )
        traffic = getattr(getattr(self, "_scope", None), "state_calls", None)
        calls_before = traffic() if callable(traffic) else 0
        clock = time.monotonic()
        result = self._runner(wake) if self._runner is not None else None
        latency_ms = int((time.monotonic() - clock) * 1000)
        state_calls = (traffic() - calls_before) if callable(traffic) else None
        checks = self._facts.get(relationship_id, ADDRESS_CHECKS_KEY)
        address_checks = [
            {"pieceId": entry["pieceId"], "address": entry["address"], "status": entry["status"]}
            for entry in (checks if isinstance(checks, list) else [])
            if isinstance(entry, dict)
            and isinstance(entry.get("pieceId"), str)
            and isinstance(entry.get("address"), str)
            and entry.get("status") in ADDRESS_CHECK_STATUSES
        ]
        if address_checks:
            # The agent says plainly that these cannot be read and never stores them as facts (WC222-R004).
            context["addressChecks"] = address_checks
        if result is None:
            return
        context["observedFacts"] = [
            {
                "key": fact.key,
                "value": fact.value,
                "source": fact.source,
                "observedAt": fact.observed_at,
                "evidenceRef": fact.evidence_ref,
            }
            for fact in result.facts[:MAXIMUM_OBSERVED_FACTS]
        ]
        if result.stop_reason is not None:
            context["plannerStop"] = result.stop_reason
        self._drive_reply(context, result)
        self._measure(relationship_id, result, latency_ms, state_calls)
        self._remember_evidence(relationship_id, context["observedFacts"])

    @staticmethod
    def _drive_reply(context: dict[str, Any], result: Any) -> None:
        """WC236-R022: what the planner decided reaches the reply through the agent's own operation and the composer, never around them. The agent's
        methodology still decides: the planner's ASK is a preference the agent accepts only when that question is still open, and the owner's
        lines (an unreadable source, a refusal) are said before the agent's draft."""
        asked = next(
            (
                record["asked"]["askId"]
                for record in reversed(getattr(result, "records", []))
                if record.get("action") == "ASK" and isinstance(record.get("asked"), Mapping) and record["asked"].get("askId")
            ),
            None,
        )
        if isinstance(asked, str):
            context["plannerAskId"] = asked
        lines = [
            str(line["text"])[:400]
            for line in getattr(result, "owner_lines", [])
            if isinstance(line, Mapping) and line.get("kind") in ("UNREAD", "REFUSAL", "TEXT") and line.get("text")
        ]
        if lines:
            context["ownerLines"] = list(dict.fromkeys(lines))[:3]
        actions = [str(action) for action in getattr(result, "actions", [])]
        context["plannerOutcome"] = {
            "steps": len(actions),
            "actions": actions[:8],
            "observed": len(getattr(result, "facts", ())),
            "repeatsSuppressed": sum(
                1
                for reason in getattr(result, "refused_reasons", [])
                if reason in ("REPEATED_OBSERVATION", "OBSERVATION_NOT_POSSIBLE")
            ),
        }

    @staticmethod
    def _measure(relationship_id: str, result: Any, latency_ms: int, state_calls: int | None) -> None:
        """WC236-R022: one line per turn of what the planner cost: its steps and model calls, the state traffic, the latency, the peak amount held at
        once and what was settled. Counts and paise only; never a word of the owner's or the agent's."""
        records = getattr(result, "records", [])
        spend = [record.get("spend") or {} for record in records]
        measure_logger.info(
            "trial.turn.planner relationship=%s steps=%s model_calls=%s state_calls=%s latency_ms=%s peak_reserved_paise=%s settled_paise=%s",
            relationship_id,
            len(records),
            sum(
                1 + int((record.get("gate") or {}).get("repairs", 0))
                for record in records
                if (record.get("gate") or {}).get("source") not in ("SCORER", "ADAPTER_TURN")
            ),
            state_calls,
            latency_ms,
            max((int(item.get("reservedPaise", 0)) for item in spend), default=0),
            sum(int(item.get("settledPaise", 0)) for item in spend),
        )

    def _remember_evidence(self, relationship_id: str, observed: list[dict[str, Any]]) -> None:
        """The evidence references of what the planner itself stored, kept (bounded, references only, never page text) so a later turn and the
        owner's picture can point back at what was seen."""
        fresh = [str(fact["evidenceRef"])[:120] for fact in observed if isinstance(fact.get("evidenceRef"), str)]
        if not fresh:
            return
        known = self._facts.get(relationship_id, EVIDENCE_KEY)
        kept = [ref for ref in (known if isinstance(known, list) else []) if isinstance(ref, str)]
        merged = [*kept, *(ref for ref in dict.fromkeys(fresh) if ref not in kept)][-MAXIMUM_EVIDENCE_REFS:]
        if merged != kept:
            self._facts.put(relationship_id, EVIDENCE_KEY, merged)

    def first_turn(
        self, relationship_id: str, gate: HookGate, answered_turns: int, registration_locale: str | None = None
    ) -> FirstTurn | None:
        """R011: before the first question the agent speaks first, about something it already observed, in the owner's language. Only when this is
        the first turn and the planner really observed something it has a sentence for; otherwise the delivered first reply stands alone."""
        context = gate.planner_context
        if answered_turns != 0 or gate.stopped or not isinstance(context, dict):
            return None
        priority = set(self._declaration.section("firstTurn").get("factPriority", ()))
        observed = [
            ObservedFact(
                str(fact["key"]),
                fact.get("value"),
                str(fact.get("source", "")),
                str(fact.get("observedAt", "")),
                str(fact.get("evidenceRef", "")),
            )
            for fact in context.get("observedFacts", ())
            if isinstance(fact, Mapping) and isinstance(fact.get("key"), str)
        ]
        if not any(
            fact.key in priority and fact.value is not None and fact.value is not False and fact.value != "" for fact in observed
        ):
            return None
        language_key = str(self._declaration.section("facts").get("ownerLanguage", "owner_language"))
        preference = owner_language(
            registration_locale, {language_key: self._facts.get(relationship_id, language_key)}, self._declaration
        )
        # The conversation carries a short code ("hi") where the declaration names a locale ("hi-IN").
        preference = next(
            (
                code
                for code in LANGUAGES
                if preference and code.split("-")[0] == preference.split("-")[0] and preference not in LANGUAGES
            ),
            preference,
        )
        return compose_first_turn(self._declaration, observed, preference=preference)

    def declined_asks(self, relationship_id: str) -> list[str]:
        prefix = str(self._declaration.section("facts").get("askDeclinedPrefix", "ask_declined:"))
        listed = self._facts.get(relationship_id, "declined_asks")
        return [
            ask
            for ask in (listed if isinstance(listed, list) else [])
            if isinstance(ask, str) and self._facts.get(relationship_id, prefix + ask)
        ]

    def decline(self, relationship_id: str, ask_id: str) -> None:
        """A declined or skipped ask is stored as a fact and is never asked again unless the owner raises it."""
        prefix = str(self._declaration.section("facts").get("askDeclinedPrefix", "ask_declined:"))
        self._facts.put(relationship_id, prefix + ask_id, True)
        listed = self._facts.get(relationship_id, "declined_asks")
        known = listed if isinstance(listed, list) else []
        if ask_id not in known:
            self._facts.put(relationship_id, "declined_asks", [*known, ask_id])

    def _count_ask(self, relationship_id: str, ask_id: str) -> None:
        """WC223-R004: an ask that has been put to the owner this many times is still unanswered (an answered ask is not asked again), so it is set
        aside like a skipped one instead of coming round again. The owner can still raise it."""
        key = f"{ASK_COUNT_PREFIX}{ask_id}"
        stored = self._facts.get(relationship_id, key)
        count = (stored if isinstance(stored, int) and not isinstance(stored, bool) else 0) + 1
        self._facts.put(relationship_id, key, count)
        if count >= MAXIMUM_UNANSWERED_ASKS:
            self.decline(relationship_id, ask_id)

    def _remember_skip(self, relationship_id: str, owner_text: str | None) -> None:
        last = self._facts.get(relationship_id, LAST_ASK_KEY)
        if not isinstance(last, str) or not owner_text:
            return
        words = {word.lower() for word in self._ask.get("skipWords", ())}
        if _SPACES.sub(" ", owner_text).strip().strip(".!").lower() in words:
            self.decline(relationship_id, last)

    def after_turn(
        self, relationship_id: str, execution_ref: str, turn: Mapping[str, Any], now: datetime, language: str = "en-IN"
    ) -> bool:
        """One record per turn, unique on (runId, stepIndex): a replayed turn writes nothing new. The record holds identifiers and a digest, never the
        owner's words or the agent's."""
        run_id = run_id_for(relationship_id, "ADAPTER_TURN", execution_ref)
        if hasattr(self._store, "for_relationship"):
            self._store.for_relationship(relationship_id)
        if self._store.get(run_id, 0) is not None:
            # WC236-R020: this turn was already recorded (a retry, a restart or a second worker): nothing is written or remembered a second time.
            self.degradations.take(relationship_id)
            return False
        try:
            self._remember_context(relationship_id, turn, now)
        except Exception as error:
            # The turn's record is still written, and says which stage gave way.
            logger.warning("The agent's context was not kept", exc_info=True)
            self.degradations.note(relationship_id, "state", error)
        question = turn.get("nextQuestion") if isinstance(turn.get("nextQuestion"), Mapping) else None
        outputs = turn.get("outputs") if isinstance(turn.get("outputs"), list) else []
        action = "ASK" if question else ("PROPOSE" if outputs else "WAIT")
        asked = None
        if question and question.get("askId"):
            text = str(question.get("text", ""))
            asked = {
                "askId": question["askId"],
                "requirementRef": question.get("requirementRef"),
                "reasonKey": question.get("reasonKey"),
                "unlocksKey": question.get("unlocksKey"),
                "effortKey": question.get("effortKey"),
                "skippable": question.get("skippable") is True,
                "textDigest": "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest(),
            }
            try:
                self._facts.put(relationship_id, LAST_ASK_KEY, question["askId"])
                self._count_ask(relationship_id, str(question["askId"]))
            except Exception as error:
                logger.warning("The question asked was not remembered", exc_info=True)
                self.degradations.note(relationship_id, "state", error)
        degraded = self.degradations.take(relationship_id)
        record = {
            "schemaVersion": SCHEMA_VERSION,
            "eventType": EVENT_TYPE,
            "turnId": turn_id_for(run_id, 0),
            "runId": run_id,
            "stepIndex": 0,
            "relationshipId": relationship_id,
            "occurredAt": now.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "startedBy": "OWNER",
            "trigger": {"kind": "OWNER_TURN", "ref": execution_ref},
            "action": action,
            "capability": None,
            "toolsCalled": [],
            "saw": [],
            "concluded": [],
            "asked": asked,
            "ifAnswered": {"key": self._ask.get("ifAnsweredKey"), "metric": self._ask.get("ifAnsweredMetric")} if asked else None,
            "delightMoment": None,
            "pathTags": [],
            "spend": {"estimatePaise": 0, "reservedPaise": 0, "settledPaise": 0},
            "gate": {"verdict": "ACCEPTED", "repairs": 0, "refusals": [], "source": "ADAPTER_TURN"},
            "notes": as_notes(degraded),
            "stop": None,
            "outputFallback": False,
            "linterFallback": False,
        }
        assert_no_text_keys(record)
        if not self._store.append(record, day=self._day.local(now).date().isoformat()):
            return False
        self._timeline.record(relationship_id, EVENT_TYPE, record)
        return True

    def _remember_context(self, relationship_id: str, turn: Mapping[str, Any], now: datetime) -> None:
        """The context the agent declared for the planner's next wake is kept, bounded, so the planner reads it next time. The picture being ready
        is a timeline event of its own. The piece-state words of the turn are kept first, under their own key, whatever the context's size or presence
        (WC236-R020: a queued message starts from them)."""
        words = self._state_words(turn)
        if words:
            self._facts.put(relationship_id, PIECE_STATES_KEY, words)
        declared = turn.get("plannerContext")
        if not isinstance(declared, Mapping):
            return
        if declared.get("findingsConfirmed") is True and self._facts.get(relationship_id, FINDINGS_KEY) is not True:
            # Her explicit yes on every needed piece: the goal may now be offered. Written once, never taken back by a later turn.
            self._facts.put(relationship_id, FINDINGS_KEY, True)
            if self._events is not None:
                self._events.add(relationship_id, "owner.finding_confirmed", now)
        kept = {
            name: declared[name]
            for name in ("domain", "domainFlavours", "toObserve", "satisfied", "observeTargets", "asks")
            if name in declared
        }
        while len(json.dumps(kept, ensure_ascii=False)) > MAXIMUM_CONTEXT_CHARACTERS and kept.get("asks"):
            kept["asks"] = list(kept["asks"])[: max(1, len(kept["asks"]) // 2)] if len(kept["asks"]) > 1 else []
        if len(json.dumps(kept, ensure_ascii=False)) > MAXIMUM_CONTEXT_CHARACTERS:
            return
        # WC236-R020: the state word of every piece as this turn left it, so a later message that was admitted while this one ran starts from it
        # (state words only: the owner's values live with the platform).
        self._facts.put(relationship_id, CONTEXT_KEY, kept)
        if self._events is not None and declared.get("pictureState") == "READY":
            self._events.add(relationship_id, "picture.ready", now)

    @staticmethod
    def _state_words(turn: Mapping[str, Any]) -> dict[str, str]:
        states = turn.get("pieceStates")
        if not isinstance(states, Mapping):
            return {}
        words = {
            str(piece): str(state.get("state") if isinstance(state, Mapping) else state)[:16]
            for piece, state in list(states.items())[:64]
            if isinstance(piece, str) and len(piece) <= 64
        }
        return {piece: word for piece, word in words.items() if word and word != "None"}

    def stored_piece_states(self, relationship_id: str) -> dict[str, str]:
        """The piece states the last finished turn of this relationship left (state words), or nothing."""
        states = self._facts.get(relationship_id, PIECE_STATES_KEY)
        return dict(states) if isinstance(states, Mapping) else {}


__all__ = ["LAST_ASK_KEY", "HookGate", "InductionPlannerHook", "SwitchStopPort"]
