# Architecture-Asset: as-implemented-reference-architecture.md#12.1 | findings F4, F5 | story S2 | shared harness of the profiling tests (desired behaviour, WC236-R001/R020/R022)
"""WC-236 profiling path (customer profiling, ten consecutive messages): the shared harness and its self-checks. The diagnostic batch 4 characterised the
defects; the tests of this batch now assert the DESIRED behaviour (R001, R010, R020, R022, R012) on the same harness.

Each test in the batch asserts the ACTUAL behaviour of the UNCHANGED implementation and carries its PREDICTION (reference architecture section 12.1 and the
S46 / trial-route records of WC-235) and the INVARIANT it relates to. Select with: pytest -k wc236_diag (the repository runs --strict-markers, so the
selector is the file name).

What is REAL here (nothing paid, no provider, no network):
  * the router function `_dispatch_trial_induction` (routers/conversation_execution.py) called with a real StartExecutionRequestV1, a real mandate digest and a
    recording workflow handle;
  * the real PR stack the build function assembles: GatedPlannerHook -> InductionPlannerHook -> TurnPlanner (AdmissionGate, StopChecks, score_default) ->
    ToolHandlerModel (planner, reader, composer: the declared layers and reserves 540 / 540 / 70), BpFactsPort, BpTrajectoryStore, BpTimelinePort,
    BpStopPort, StateContextPort, TrialEvents, BpLedgerRead, TrialPassSource, GatedSpend, TrialSpendPort, TrialSpend (real rates file, real tranche function);
  * the real AdapterTrialInductionClient building the real adapter request, over an in-process transport that runs the real DMA operation table entry the
    adapter dispatches through (`digital_marketing.adapter.OPERATIONS[("CUSTOMER_PROFILING", "INDUCTION_TURN")]`), with the real reader (`split_reading`),
    `render_reply`, `checked_composed_reply` and `violates_declared_guards`.
What is SUBSTITUTED: the Business Platform planner-state route (an in-memory fake of the FACT / TURN / SKILL ops, counting every call), the Billing trial-spend
routes (an in-memory fake of trial/spend_cap.py: idempotent reserve, cumulative tranche release, settle, release, remaining), the BP pass-mint route, the
`llm.complete` handler (scripted, deterministic), the fetch worker (none, or an in-memory observation port), and the BP round trip that turns the agent's
declared piece states into the next message's induction context. Time is a virtual clock, or a scaled real sleep where a test needs to prove serial order.
"""

from __future__ import annotations

import asyncio
import copy
import json
import re
import sys
import threading
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from collections.abc import Callable
from uuid import NAMESPACE_URL, UUID, uuid5

sys.path.insert(0, str(Path(__file__).parent))

import httpx
import pytest

import test_conversation_execution as tce
from digital_marketing import adapter as dma_adapter
from routers.conversation_execution import BPServiceContext, _dispatch_trial_induction
from routers.conversation_models import StartExecutionRequestV1
from trial_induction import AdapterTrialInductionClient, canonical_digest, declared_piece_states
from trial_induction_planner import EXPIRY_KEY, NOTICE_KEY, REFS_KEY, InductionPlannerHook
from trial_model_pass import MINTED, TrialPassSource
from trial_planner import StopChecks, TurnPlanner, Wake
from trial_planner_runtime import (
    BpFactsPort,
    BpLedgerRead,
    BpStopPort,
    BpTimelinePort,
    BpTrajectoryStore,
    BpTurnLease,
    GatedPlannerHook,
    GatedSpend,
    StateContextPort,
    TenantScope,
    ToolHandlerModel,
    TrialEvents,
    composer_settings,
    first_observe_capability,
    load_agent_data,
    reader_settings,
    spend_rates,
)
from trial_spend import (
    RELEASE_ROUTE,
    REMAINING_ROUTE,
    RESERVE_ROUTE,
    SETTLE_ROUTE,
    TrialSpend,
    TrialSpendPort,
    open_tranche,
    turn_key,
)

ROOT = Path(__file__).resolve().parents[2]
CONTRACTS = ROOT / "src" / "digital-marketing-agent" / "contracts"
TENANT = "7d0c1b6e-0000-4000-8000-0000000000b4"
RELATIONSHIP = "b1f0c9a2-0000-4000-8000-0000000000b4"
ENV = {
    "TRIAL_PLANNER_ENABLED": "true",
    "TRIAL_SPEND_ENABLED": "true",
    "TRIAL_MODEL_PASS_ENABLED": "true",
    "TRIAL_OBSERVATION_ENABLED": "true",
}
PLANNER_LAYER, READER_LAYER, COMPOSER_LAYER = "skill_trial_planner@1", "skill_trial_reader@2", "skill_trial_composer@1"

# The ten scripted owner messages: one-word yes/no, a question, statements, a long paragraph, Hindi, special characters, a blank message, a skip word.
LONG_PARAGRAPH = (
    "We started the bakery six years ago after my mother retired from teaching and wanted to share her recipes. Most of our orders are birthday cakes, "
    "anniversary cakes and the festival sweets for Diwali and Ganesh Chaturthi, and we also do fresh bread every morning for the families who live "
    "within two kilometres of the shop. Our best customers are young parents, college students from the hostel nearby and a few offices that order "
    "snack boxes for meetings. We do not have a big budget, so most of what we do is word of mouth and a small Instagram page that my nephew updates "
    "when he has time. I would like more regular customers on weekdays, because weekends are busy but Tuesday to Thursday is very quiet for us."
)
MESSAGES: list[tuple[str, str]] = [
    ("yes", "en"),
    ("What do you need from me?", "en"),
    ("We sell cakes and bread to families in Viman Nagar, Pune.", "en"),
    (LONG_PARAGRAPH, "en"),
    ("नमस्ते, हमारी दुकान पुणे में है और हम केक बेचते हैं।", "hi"),
    ("   ", "en"),
    ("no", "en"),
    ("Cakes 🎂 & pastries — ₹500/order; call 98765-43210 ok?!", "en"),
    ("Mostly college students and office workers.", "en"),
    ("skip", "en"),
]

# The S46 turn shapes (s46-interrupted-run-diagnosis.md section 2) as scripted planner steps: (proposal, repair). OBS is an OBSERVE of FIRST_PICTURE with
# no target, GHOST names a capability the declaration does not list, ASK picks an offered ask, WAIT is a wait; the repair is used only when the gate
# refused the proposal. Turn 10 is the mean shape (4 OBSERVE, one CAPABILITY_NOT_DECLARED repair, then ASK).
_O = ("OBS", None)
OBSERVED_PLANS: list[list[tuple[str, str | None]]] = [
    [_O] * 5 + [("OBS", "WAIT")],  # T1: 5 OBSERVE then WAIT, STEP_CAP repair: 7 calls
    [_O] * 3 + [("ASK", None)],  # T2: 3 OBSERVE then ASK: 4 calls
    [_O, _O, ("GHOST", "OBS"), _O, _O, ("WAIT", None)],  # T3: 5 OBSERVE then WAIT, CAPABILITY_NOT_DECLARED repair: 7 calls
    [_O] * 4 + [("ASK", None)],  # T4: 4 OBSERVE then ASK: 5 calls
    [_O, ("GHOST", "OBS"), _O, _O, ("ASK", None)],  # T5: 4 OBSERVE then ASK, one repair: 6 calls
    [_O, _O, ("GHOST", "WAIT")],  # T6: 2 OBSERVE then WAIT, CAPABILITY_NOT_DECLARED repair: 4 calls
    [_O, ("GHOST", "OBS"), _O, _O, _O, ("OBS", "WAIT")],  # T7: 5 OBSERVE then WAIT, two repairs: 8 calls
    [_O] * 3 + [("ASK", None)],  # T8: 3 OBSERVE then ASK: 4 calls
    [_O, ("GHOST", "OBS"), _O, ("ASK", None)],  # T9: 3 OBSERVE then ASK, one repair: 5 calls
    [_O, ("GHOST", "OBS"), _O, _O, ("ASK", None)],  # T10: 4 OBSERVE then ASK, one repair: 6 calls
]
# The worst case of the bound (12 planner calls: 6 steps, each refused once then repaired, the last refused twice) plus reader and composer = 14 calls.
WORST_PLAN: list[tuple[str, str | None]] = [("GHOST", "OBS")] * 5 + [("OBS", "OBS")]
# The measured-actual stand-ins (paise): planner 5, reader 13 to 19, composer 6 to 7 (S46: reader 139 of 9 calls, composer 55, planner 261 of 50 calls).
READER_ACTUALS = [16, 14, 13, 15, 15, 15, 14, 18, 19, 15]
COMPOSER_ACTUALS = [6, 6, 6, 6, 6, 6, 6, 6, 7, 6]


class Clock:
    """Virtual time by default (each fake call adds its fixed delay, so the total is the serial critical path by construction); with `real_scale` each call
    really sleeps delay x scale and records its wall-clock interval, so a test can show that no two calls of a turn overlapped."""

    def __init__(self, real_scale: float | None = None) -> None:
        self.real_scale = real_scale
        self.t = 0.0
        self.calls: Counter[str] = Counter()
        self.seconds: Counter[str] = Counter()
        self.events: list[tuple[str, float, float, str]] = []
        self._lock = threading.Lock()

    def wait(self, kind: str, seconds: float) -> None:
        with self._lock:
            self.calls[kind] += 1
        if seconds <= 0:
            return
        if self.real_scale is not None:
            start = time.monotonic()
            time.sleep(seconds * self.real_scale)
            end = time.monotonic()
            with self._lock:
                self.events.append((kind, start, end, threading.current_thread().name))
                self.seconds[kind] += seconds
                self.t += seconds
            return
        with self._lock:
            start = self.t
            self.t += seconds
            self.seconds[kind] += seconds
            self.events.append((kind, start, self.t, threading.current_thread().name))


class FakeBp:
    """The Business Platform planner-state route: FACT_GET / FACT_PUT / TURN_GET / TURN_APPEND / LARGE_COUNT / SKILL_HELD, in memory, counting every call."""

    def __init__(self, clock: Clock, delay: float = 0.0) -> None:
        self.clock, self.delay = clock, delay
        self.facts: dict[str, dict[str, Any]] = {}
        self.turns: dict[tuple[str, int], dict[str, Any]] = {}
        self.calls: Counter[str] = Counter()
        self.ledger_calls = 0
        self.cancel_calls = 0
        self.log: list[tuple[str, str]] = []
        self.fail: dict[str, Any] = {}
        self.held_after_skill_calls: int | None = None
        self.leases: dict[str, str] = {}
        self.lease_seq: dict[str, int] = {}
        self.order: dict[str, dict[int, tuple[str, str]]] = {}
        self.first_seen: dict[tuple[str, int], float] = {}
        self.now = 0.0
        self.lease_expired = False
        self.scope: Any = None

    def state(self, op: str, relationship_id: str, **fields: Any) -> dict[str, Any]:
        if self.scope is not None:
            self.scope.note_state_call()  # what BpPlannerClient.state does, so a turn's state traffic is measured
        self.clock.wait("bp_state", self.delay)
        self.calls[op] += 1
        self.log.append((op, str(fields.get("key") or fields.get("runId") or "")))
        if op in self.fail:
            raise self.fail[op]
        store = self.facts.setdefault(relationship_id, {})
        if op == "FACT_GET":
            found = fields["key"] in store
            return {"found": found, "value": copy.deepcopy(store.get(fields["key"]))}
        if op == "FACT_PUT":
            store[fields["key"]] = json.loads(json.dumps(fields["value"]))
            return {"ok": True}
        if op == "TURN_GET":
            record = self.turns.get((fields["runId"], int(fields["stepIndex"])))
            return {"found": record is not None, "record": copy.deepcopy(record)}
        if op == "TURN_APPEND":
            key = (fields["runId"], int(fields["stepIndex"]))
            if key in self.turns:
                return {"appended": False}
            self.turns[key] = json.loads(json.dumps(fields["record"]))
            return {"appended": True}
        if op == "LARGE_COUNT":
            return {"count": 0}
        if op == "SKILL_HELD":
            held = self.held_after_skill_calls is not None and self.calls[op] > self.held_after_skill_calls
            return {"held": held}
        if op == "STOP_STATE":
            return {"stopped": False}
        if op == "TURN_LEASE":
            return self._turn_lease(relationship_id, fields)
        raise AssertionError(f"unexpected planner-state op {op}")

    def _turn_lease(self, relationship_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        """The durable turn order as Business Platform keeps it (TurnOrderState): one lease, each message RUN / DONE / ABANDONED by its acceptance sequence, a later
        message held behind the one accepted before it until that one is terminal or the grace passed."""
        holder = fields["holder"]
        entries = self.order.setdefault(relationship_id, {})
        current = self.leases.get(relationship_id)
        if fields.get("release") is True:
            if current == holder:
                seq = self.lease_seq.pop(relationship_id, None)
                if fields.get("terminal", True) and seq:
                    entries[seq] = ("DONE", holder)
                del self.leases[relationship_id]
            return {"released": True}
        if current is not None and current != holder:
            if not self.lease_expired:
                return {"granted": False, "reason": "BusyHolder"}
            seq = self.lease_seq.pop(relationship_id, None)
            if seq and entries.get(seq, ("", ""))[0] not in ("DONE", "ABANDONED"):
                entries[seq] = ("ABANDONED", current)
            del self.leases[relationship_id]
            current = None
        if current == holder:
            return {"granted": True, "reason": "Granted"}
        sequence, previous = fields.get("sequence"), fields.get("previousSequence")
        if sequence is not None:
            own = entries.get(sequence)
            if own is None or (own[1] != holder and own[0] == "RUN"):
                if previous is not None and entries.get(previous, ("", ""))[0] not in ("DONE", "ABANDONED"):
                    first = self.first_seen.setdefault((relationship_id, sequence), self.now)
                    if self.now - first < fields.get("graceSeconds", 120):
                        return {"granted": False, "reason": "BusyEarlier"}
                    entries[previous] = ("ABANDONED", "")
                entries[sequence] = ("RUN", holder)
            self.lease_seq[relationship_id] = sequence
        self.leases[relationship_id] = holder
        return {"granted": True, "reason": "Granted"}

    def cancel_nudges(self, relationship_id: str) -> int:
        self.cancel_calls += 1
        return 0

    def ledger_context(self, relationship_id: str, skill: str) -> dict[str, Any]:
        self.clock.wait("bp_state", self.delay)
        self.ledger_calls += 1
        return {"lessons": []}

    def total(self) -> int:
        return sum(self.calls.values()) + self.ledger_calls


class FakeBilling:
    """The Billing trial-spend routes behind `TrialSpendClient.post_json`: a model of trial/spend_cap.py (idempotent reserve, cumulative tranche release)."""

    def __init__(self, clock: Clock, delay: float = 0.0, lot: int = 20_000, shares: tuple[int, ...] = (40, 20, 20, 20)) -> None:
        self.clock, self.delay, self.lot, self.shares = clock, delay, lot, shares
        self.wallet: dict[UUID, dict[str, Any]] = {}
        self.log: list[dict[str, Any]] = []
        self.counts: Counter[str] = Counter()
        self.peak_exposure = 0
        self.peak_held = 0

    def released(self, tranche: str) -> int:
        order = ("T1", "T2", "T3", "T4")
        shares = sum(self.shares[: order.index(tranche) + 1])
        return self.lot if shares >= 100 else self.lot * shares // 100

    def reserved(self) -> int:
        return sum(row["paise"] for row in self.wallet.values() if row["state"] == "RESERVED")

    def settled(self) -> int:
        return sum(row["actual"] for row in self.wallet.values() if row["state"] == "SETTLED")

    def exposure(self) -> int:
        return self.reserved() + self.settled()

    def post_json(
        self,
        route: str,
        path: str,
        operation: str,
        tenant_id: UUID,
        relationship_id: UUID,
        body: dict[str, Any],
        key: UUID,
        subject_reference: str | None = None,
    ) -> httpx.Response:
        self.clock.wait("billing", self.delay)
        if route == RESERVE_ROUTE:
            self.counts["reserve"] += 1
            entry = {
                "op": "reserve",
                "turn": body["turnId"],
                "component": body["componentId"],
                "paise": body["paise"],
                "tranche": body["tranche"],
            }
            wallet_key = turn_key(relationship_id, body["turnId"])
            if wallet_key in self.wallet:
                row = self.wallet[wallet_key]
                self.log.append({**entry, "status": "RESERVED", "replayed": True})
                return httpx.Response(
                    200,
                    json={"status": "RESERVED", "reservationId": str(row["id"]), "reservedPaise": row["paise"], "replayed": True},
                )
            paise = int(body["paise"])
            if self.exposure() + paise > self.lot:
                self.log.append({**entry, "status": "REFUSED", "code": "TRIAL_CAP_REACHED"})
                return httpx.Response(200, json={"status": "REFUSED", "code": "TRIAL_CAP_REACHED", "spend": {"atCap": True}})
            if self.exposure() + paise > self.released(body["tranche"]):
                self.log.append({**entry, "status": "REFUSED", "code": "TRIAL_TRANCHE_NOT_RELEASED"})
                return httpx.Response(
                    200, json={"status": "REFUSED", "code": "TRIAL_TRANCHE_NOT_RELEASED", "spend": {"atCap": False}}
                )
            identity = uuid5(wallet_key, "reservation")
            self.wallet[wallet_key] = {
                "id": identity,
                "paise": paise,
                "state": "RESERVED",
                "actual": 0,
                "component": body["componentId"],
                "turn": body["turnId"],
            }
            self.log.append({**entry, "status": "RESERVED", "replayed": False})
            self.peak_exposure = max(self.peak_exposure, self.exposure())
            self.peak_held = max(self.peak_held, self.reserved())
            return httpx.Response(
                200, json={"status": "RESERVED", "reservationId": str(identity), "reservedPaise": paise, "replayed": False}
            )
        if route in (SETTLE_ROUTE, RELEASE_ROUTE):
            row = next(row for row in self.wallet.values() if str(row["id"]) == body["reservationId"])
            if route == SETTLE_ROUTE:
                self.counts["settle"] += 1
                actual = min(int(body["actualPaise"]), row["paise"])
                row.update(state="SETTLED", actual=actual)
                self.log.append(
                    {
                        "op": "settle",
                        "turn": row["turn"],
                        "actual": actual,
                        "reserved": row["paise"],
                        "component": row["component"],
                    }
                )
            else:
                self.counts["release"] += 1
                row.update(state="RELEASED", actual=0)
                self.log.append(
                    {"op": "release", "turn": row["turn"], "actual": 0, "reserved": row["paise"], "component": row["component"]}
                )
            return httpx.Response(200, json={"ok": True})
        if route == REMAINING_ROUTE:
            self.counts["remaining"] += 1
            tranche = body["tranche"]
            released = self.released(tranche)
            self.log.append({"op": "remaining", "tranche": tranche})
            return httpx.Response(
                200,
                json={
                    "capPaise": self.lot,
                    "releasedPaise": released,
                    "reservedPaise": self.reserved(),
                    "settledPaise": self.settled(),
                    "remainingToCapPaise": max(0, self.lot - self.exposure()),
                    "remainingReleasedPaise": max(0, min(released, self.lot) - self.exposure()),
                    "tranche": tranche,
                    "atCap": self.lot - self.exposure() <= 0,
                    "messageKey": None,
                },
            )
        raise AssertionError(f"unexpected billing route {route}")


@dataclass
class ModelCall:
    stage: str
    kind: str
    step_index: int
    text: str
    answer: Any
    paise: int
    invocation_id: str
    turn: int
    thread: str
    started: float
    wall: tuple[float, float] = (0.0, 0.0)


class ScriptedLlm:
    """The `llm.complete` tool handler: deterministic answers per stage, a fixed latency, a measured-actual stand-in in rupees. Every request is recorded."""

    def __init__(self, clock: Clock, delay: float = 0.0) -> None:
        self.clock, self.delay = clock, delay
        self.calls: list[ModelCall] = []
        self.planner: Callable[[dict[str, Any], list[str]], Any] = lambda context, refused: {"action": "WAIT"}
        self.reader: Callable[[dict[str, Any]], Any] = self.competent_reader
        self.composer: Callable[[dict[str, Any]], Any] = lambda payload: {"reply": payload["draftReply"]}
        self.planner_actual: Callable[[int], int] = lambda turn: 5
        self.reader_actual: Callable[[int], int] = lambda turn: READER_ACTUALS[turn % len(READER_ACTUALS)]
        self.composer_actual: Callable[[int], int] = lambda turn: COMPOSER_ACTUALS[turn % len(COMPOSER_ACTUALS)]
        self.turn = 0
        self.raise_on: dict[str, Exception] = {}
        self._lock = threading.Lock()

    @staticmethod
    def quiet_reader(payload: dict[str, Any]) -> Any:
        """A reader that finds nothing in any message (for a message of more than three words the code then trusts this verdict over the agent's own rules)."""
        return {"schemaVersion": "1.0", "facts": []}

    @staticmethod
    def competent_reader(payload: dict[str, Any]) -> Any:
        """A deterministic stand-in for a capable reading model: a place after 'in', what is sold, who the customers are; quotes are always found in the message."""
        message = payload["message"]
        facts: list[dict[str, Any]] = []
        for piece, pattern in (
            ("where", r"\bin ([A-Z][A-Za-z]+)"),
            ("serv", r"\bsell ([a-z]+(?: and [a-z]+)?)"),
            ("who", r"\b(families|students|workers|parents)\b"),
        ):
            found = re.search(pattern, message)
            if found:
                facts.append(
                    {"pieceId": piece, "status": "STATED", "value": found.group(1), "evidence": {"quote": found.group(1)}}
                )
        return {"schemaVersion": "1.0", "facts": facts}

    def handle(self, context: Any, request: dict[str, Any]) -> Any:
        layer = request["args"]["promptLayers"]["L4"]
        text = request["args"]["input"]["text"]
        stage = {PLANNER_LAYER: "planner", READER_LAYER: "reader", COMPOSER_LAYER: "composer"}[layer]
        started = self.clock.t
        wall_start = time.monotonic()
        self.clock.wait("model", self.delay)
        kind, step = "call", 0
        if stage == "planner":
            payload = json.loads(text)
            kind = "repair" if payload["refused"] else "propose"
            step = int(payload["context"]["stepIndex"])
            answer = self.planner(payload["context"], payload["refused"])
            paise = self.planner_actual(self.turn)
        elif stage == "reader":
            answer = self.reader(json.loads(text))
            paise = self.reader_actual(self.turn)
        else:
            answer = self.composer(json.loads(text))
            paise = self.composer_actual(self.turn)
        call = ModelCall(
            stage,
            kind,
            step,
            text,
            answer,
            paise,
            str(context.invocation_id),
            self.turn,
            threading.current_thread().name,
            started,
            (wall_start, time.monotonic()),
        )
        with self._lock:
            self.calls.append(call)
        if stage in self.raise_on:
            raise self.raise_on[stage]
        body = json.dumps(answer, ensure_ascii=False) if answer is not None else "not a json object"
        return SimpleNamespace(
            status="OK", data={"text": body, "tokens": {"input": 4000, "output": 200}}, cost_rupees=paise / 100, error_code=None
        )

    def by_turn(self, turn: int, stage: str | None = None) -> list[ModelCall]:
        return [call for call in self.calls if call.turn == turn and (stage is None or call.stage == stage)]


class PlannerScript:
    """The scripted planner model: for the step index it is asked about it proposes `plan[step][0]`, and `plan[step][1]` when the gate refused and this is the
    repair call. It sees only the context the code gave it, exactly as a real model would."""

    def __init__(self, ask_pick: str = "ask_why", plan: list[tuple[str, str | None]] | None = None) -> None:
        self.ask_pick, self.plan = ask_pick, plan or []

    def proposal(self, kind: str | None, context: dict[str, Any]) -> dict[str, Any]:
        if kind is None or kind == "WAIT":
            return {"action": "WAIT"}
        if kind == "OBS":
            return {"action": "OBSERVE", "capabilityId": "FIRST_PICTURE"}
        if kind == "GHOST":
            return {"action": "OBSERVE", "capabilityId": "GHOST_CAPABILITY"}
        if kind == "ASK":
            offered = context["asks"]
            pick = self.ask_pick if self.ask_pick in offered else (offered[-1] if offered else "ask_not_offered")
            return {"action": "ASK", "askId": pick}
        if kind.startswith("TARGET:"):
            return {
                "action": "OBSERVE",
                "capabilityId": "FIRST_PICTURE",
                "target": kind.split(":", 1)[1],
                "purpose": "customer_profiling",
            }
        raise AssertionError(kind)

    def __call__(self, context: dict[str, Any], refused: list[str]) -> dict[str, Any]:
        step = int(context["stepIndex"])
        pair = self.plan[step] if step < len(self.plan) else ("WAIT", None)
        return self.proposal(pair[1] if refused else pair[0], context)


def well_behaved(context: dict[str, Any], refused: list[str]) -> dict[str, Any]:
    """A planner that asks one offered question straight away (or waits when nothing is offered): one call per turn."""
    return {"action": "ASK", "askId": context["asks"][0]} if context["asks"] else {"action": "WAIT"}


class RecordingHandle:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, Any]]] = []

    async def signal(self, name: str, payload: Any = None) -> None:
        if name == "AppendConversationExecutionEvent":
            self.events.append((payload.event_type, payload.data))

    def reply(self) -> str | None:
        return next((data["appendText"] for kind, data in self.events if kind == "response.delta"), None)

    def kinds(self) -> list[str]:
        return [kind for kind, _ in self.events]


@dataclass
class TurnResult:
    index: int
    text: str
    handle: RecordingHandle
    turn: dict[str, Any] | None
    execution_id: UUID
    model: dict[str, int]
    counters: dict[str, Any]
    adapter_payload: dict[str, Any] | None
    seconds: float

    @property
    def reply(self) -> str | None:
        return self.handle.reply()


class Rig:
    """One trial relationship on the real PR planner stack, with everything external substituted (see the module docstring)."""

    def __init__(
        self,
        *,
        clock: Clock | None = None,
        model_delay: float = 0.0,
        bp_delay: float = 0.0,
        billing_delay: float = 0.0,
        mint_delay: float = 0.0,
        adapter_delay: float = 0.0,
        lot: int = 20_000,
        observation: Any | None = None,
        registered: dict[str, str] | None = None,
        composer: bool = True,
        reader: bool = True,
        environ: dict[str, str] | None = None,
        engagement: str = "TRIAL",
        lease: bool = False,
        lease_wait: float = 0.0,
    ) -> None:
        self.clock = clock or Clock()
        self.engagement = engagement
        self.adapter_delay = adapter_delay
        self.environ = {**ENV, **(environ or {})}
        self.declaration, self.tools = load_agent_data(CONTRACTS)
        self.skills = sorted({capability.skill_id for capability in self.declaration.capabilities.values()})
        self.bp = FakeBp(self.clock, bp_delay)
        self.billing = FakeBilling(self.clock, billing_delay, lot)
        self.llm = ScriptedLlm(self.clock, model_delay)
        self.mints: list[dict[str, Any]] = []
        self.mint_delay = mint_delay
        self.scope = TenantScope()
        self.bp.scope = self.scope
        facts = BpFactsPort(self.bp)  # type: ignore[arg-type]
        self.facts, self.events = facts, TrialEvents(facts)
        self.store = BpTrajectoryStore(self.bp)  # type: ignore[arg-type]
        self.timeline = BpTimelinePort(self.store)
        self.stop = BpStopPort(self.bp, self.scope, None, self.environ)  # type: ignore[arg-type]
        self.chase = SimpleNamespace(cancel_queued=lambda relationship_id: 0, declare_ask_digest=lambda *args: False)
        inner = TrialSpendPort(
            TrialSpend(self.billing, spend_rates(self.environ, CONTRACTS), enabled=True),  # type: ignore[arg-type]
            self.scope.tenant_for,
            lambda relationship_id: open_tranche(self.events.read(relationship_id)),
        )
        self.spend = GatedSpend(inner, None, self.environ)
        self.observation = observation
        section = self.declaration.section("model")
        self.model = ToolHandlerModel(
            self.llm,
            self.spend,
            self.scope,
            "demo",
            layer=section["promptLayer"],
            tier=section["tier"],
            reserve_paise=section["reservePaise"],
            passes=self._passes(section["promptLayer"]),
        )
        reader_layer, reader_tier, reader_reserve = reader_settings(self.declaration, self.environ)  # type: ignore[misc]
        composer_layer, composer_tier, composer_reserve = composer_settings(self.declaration, self.environ)  # type: ignore[misc]
        self.reserves = {"planner": section["reservePaise"], "reader": reader_reserve, "composer": composer_reserve}
        self.reader_model = ToolHandlerModel(
            self.llm,
            self.spend,
            self.scope,
            "demo",
            layer=reader_layer,
            tier=reader_tier,
            reserve_paise=reader_reserve,
            passes=self._passes(reader_layer),
        )
        self.composer_model = ToolHandlerModel(
            self.llm,
            self.spend,
            self.scope,
            "demo",
            layer=composer_layer,
            tier=composer_tier,
            reserve_paise=composer_reserve,
            passes=self._passes(composer_layer),
        )
        self.planner = TurnPlanner(
            self.declaration,
            self.tools,
            observation=observation or SimpleNamespace(observe=self._blocked),
            spend=self.spend,
            timeline=self.timeline,
            facts=self.facts,
            stop=self.stop,
            chase=self.chase,
            contexts=StateContextPort(self.facts, first_observe_capability(self.declaration)),
            store=self.store,
            model=self.model,
            suppress_noop=True,
        )
        self.gate_checks: list[dict[str, Any]] = []
        self._instrument_gate()

        self.planner_spans: list[tuple[int, int]] = []

        def run(wake: Wake) -> Any:
            self.store.for_relationship(wake.relationship_id)
            start = len(self.bp.log)
            try:
                return asyncio.run(self.planner.run(wake))
            finally:
                self.planner_spans.append((start, len(self.bp.log)))

        self.hook = InductionPlannerHook(
            self.declaration,
            StopChecks(self.stop, self.skills),
            self.chase,
            self.facts,
            self.timeline,
            self.store,
            runner=run,
            scope=self.scope,
            ledger=BpLedgerRead(self.bp, self.skills),  # type: ignore[arg-type]
            events=self.events,
            lease=BpTurnLease(self.bp, wait_seconds=lease_wait, poll_seconds=0.0) if lease else None,  # type: ignore[arg-type]
        )
        self.gated = GatedPlannerHook(
            self.hook,
            None,
            self.environ,
            self.declaration,
            reader=self.reader_model if reader else None,
            data_directory=CONTRACTS,
            composer=self.composer_model if composer else None,
        )
        self.adapter_calls: list[dict[str, Any]] = []
        self.client = AdapterTrialInductionClient(
            "http://dma.test", "bearer", "spiffe://test/pr", httpx.AsyncClient(transport=httpx.MockTransport(self._adapter))
        )
        self.registered = registered if registered is not None else {"name": "Asha Bakery", "type": "Bakery"}
        self.piece_states: dict[str, Any] | None = None
        self.answered = 0
        self.turns: list[TurnResult] = []
        self.seed()

    # ---- wiring helpers
    def _blocked(self, url_or_ref: str, purpose: str, *, relationship_id: str, turn_id: str) -> Any:
        from trial_ports import ObservationResult

        return ObservationResult(refused="BLOCKED")

    def _passes(self, layer: str) -> TrialPassSource:
        def call(relationship_id: str, body: dict[str, Any]) -> dict[str, Any]:
            self.clock.wait("bp_mint", self.mint_delay)
            self.mints.append(body)
            return {"status": MINTED, "mandate": {"mandateId": "pass-1"}, "ceilingPaise": body["reservedPaise"]}

        return TrialPassSource(call, self.scope.turn, None, self.environ, layer=layer)

    def _instrument_gate(self) -> None:
        gate = self.planner.gate
        original = gate.check

        def wrapped(step: Any, **kwargs: Any) -> Any:
            before = dict(self.billing.counts)
            verdict = original(step, **kwargs)
            after = self.billing.counts
            self.gate_checks.append(
                {
                    "action": step.action,
                    "index": kwargs["step_index"],
                    "accepted": verdict.accepted,
                    "costed": verdict.costed,
                    "reasons": tuple(verdict.reasons),
                    "billing": {name: after[name] - before.get(name, 0) for name in after if after[name] != before.get(name, 0)},
                }
            )
            return verdict

        gate.check = wrapped  # type: ignore[method-assign]

    def _adapter(self, request: httpx.Request) -> httpx.Response:
        if request.method == "POST":
            sent = json.loads(request.content)
            self.adapter_calls.append(sent["payload"])
            self._last_adapter = sent
            return httpx.Response(202, json={"state": "SUCCEEDED"})
        self.clock.wait("adapter", self.adapter_delay)
        sent = self._last_adapter
        output = dma_adapter.OPERATIONS[("CUSTOMER_PROFILING", "INDUCTION_TURN")](copy.deepcopy(sent["payload"]))
        return httpx.Response(
            200,
            json={
                "state": "SUCCEEDED",
                "invocationId": sent["envelope"]["invocationId"],
                "output": output,
                "outputPayloadDigest": canonical_digest(output),
            },
        )

    def seed(self, refs: dict[str, str] | None = None) -> None:
        """The facts Business Platform holds before the first message: the public-observation notice, the trial expiry and (optionally) the registered references."""
        self.facts.put(RELATIONSHIP, NOTICE_KEY, {"recordedAt": "2027-01-01T00:00:00Z"})
        self.facts.put(RELATIONSHIP, EXPIRY_KEY, "2099-01-08T00:00:00Z")
        if refs:
            self.facts.put(RELATIONSHIP, REFS_KEY, refs)
        self.bp.calls.clear()
        self.bp.log.clear()
        self.bp.ledger_calls = 0
        self.clock.calls.clear()
        self.clock.seconds.clear()
        self.clock.events.clear()
        self.clock.t = 0.0

    # ---- the turn driver
    def body(self, text: str, language: str, key: UUID, context: dict[str, Any]) -> StartExecutionRequestV1:
        return StartExecutionRequestV1.model_validate(self.raw_body(text, language, key, context))

    def raw_body(self, text: str, language: str, key: UUID, context: dict[str, Any]) -> dict[str, Any]:
        raw = tce._body(conversationOperation=None, idempotencyIdentity=key)
        mandate = raw["operationalMandate"]
        mandate.update(
            relationshipLifecycle="ACTIVE" if self.engagement == "HIRE" else "TRIAL_ACTIVE",
            engagementMode="LIVE" if self.engagement == "HIRE" else "TRIAL",
            tenantId=TENANT,
            relationshipId=RELATIONSHIP,
            deadline="2099-01-01T00:00:00Z",
        )
        if self.engagement == "HIRE":
            mandate["budgetAllowanceRef"] = f"profile:HIRE_ADVISORY:{RELATIONSHIP}:setup-grant"
        raw["content"].update(text=text, language=language)
        raw["inductionContext"] = context
        mandate["mandateDigest"] = ""
        canonical = json.dumps(
            {k: v for k, v in mandate.items() if k != "mandateDigest"}, separators=(",", ":"), sort_keys=True
        ).encode()
        import hashlib

        mandate["mandateDigest"] = f"sha256:{hashlib.sha256(canonical).hexdigest()}"
        return raw

    def induction_context(self, **extra: Any) -> dict[str, Any]:
        context: dict[str, Any] = {
            "answeredTurns": self.answered,
            "businessName": self.registered.get("name"),
            "businessType": self.registered.get("type"),
        }
        context = {k: v for k, v in context.items() if v is not None}
        if self.piece_states is not None:
            context["pieceStates"] = self.piece_states
        context.update(extra)
        return context

    def snapshot(self) -> dict[str, Any]:
        model = Counter()
        for call in self.llm.calls:
            model[f"{call.stage}_{call.kind}" if call.stage == "planner" else call.stage] += 1
        return {
            "model": dict(model),
            "bp": dict(self.bp.calls),
            "bp_ledger": self.bp.ledger_calls,
            "billing": dict(self.billing.counts),
            "mint": len(self.mints),
            "billing_log": len(self.billing.log),
            "turn_records": len(self.bp.turns),
            "clock": dict(self.clock.seconds),
            "clock_calls": dict(self.clock.calls),
            "t": self.clock.t,
            "gate": len(self.gate_checks),
        }

    async def turn(
        self,
        text: str,
        language: str = "en",
        *,
        context_extra: dict[str, Any] | None = None,
        advance: bool = True,
        key: UUID | None = None,
        hook: Any = "default",
    ) -> TurnResult:
        index = len(self.turns)
        self.llm.turn = index
        key = key or uuid5(NAMESPACE_URL, f"wc236-diag-profiling:{RELATIONSHIP}:{index}")
        execution_id = uuid5(key, "execution")
        body = self.body(text, language, key, self.induction_context(**(context_extra or {})))
        context = BPServiceContext("contract-a", TENANT, RELATIONSHIP, "participant-a", "CUSTOMER", str(body.message_id))
        handle = RecordingHandle()
        before, calls_before = self.snapshot(), len(self.adapter_calls)
        started = self.clock.t
        turn_holder: dict[str, Any] = {}
        original = self.client.induction_turn

        async def recording(**call: Any) -> dict[str, Any]:
            turn_holder["turn"] = await original(**call)
            return turn_holder["turn"]

        self.client.induction_turn = recording  # type: ignore[method-assign]
        try:
            await _dispatch_trial_induction(
                self.client,  # type: ignore[arg-type]
                handle,  # type: ignore[arg-type]
                body,
                context,
                key,
                execution_id,
                uuid5(key, "correlation"),
                ai_native_trial_ui=True,
                planner_hook=self.gated if hook == "default" else hook,
                engagement=self.engagement,
            )
        finally:
            self.client.induction_turn = original  # type: ignore[method-assign]
        after = self.snapshot()
        turn = turn_holder.get("turn")
        if advance and turn is not None:
            states = declared_piece_states(turn)
            if states is not None:
                self.piece_states = states
            self.answered += 1
        result = TurnResult(
            index,
            text,
            handle,
            turn,
            execution_id,
            {
                name: after["model"].get(name, 0) - before["model"].get(name, 0)
                for name in set(after["model"]) | set(before["model"])
            },
            {"before": before, "after": after},
            self.adapter_calls[calls_before] if len(self.adapter_calls) > calls_before else None,
            self.clock.t - started,
        )
        self.turns.append(result)
        return result

    # ---- reads
    def run_id(self, result: TurnResult) -> str:
        from trial_planner import run_id_for

        return run_id_for(RELATIONSHIP, "OWNER_TURN", str(result.execution_id))

    def records(self, result: TurnResult) -> list[dict[str, Any]]:
        run = self.run_id(result)
        return [
            record
            for (run_id, _), record in sorted(self.bp.turns.items(), key=lambda item: (item[0][0], item[0][1]))
            if run_id == run
        ]

    def adapter_record(self, result: TurnResult) -> dict[str, Any] | None:
        from trial_planner import run_id_for

        return self.bp.turns.get((run_id_for(RELATIONSHIP, "ADAPTER_TURN", str(result.execution_id)), 0))

    def noop_observes(self, result: TurnResult) -> int:
        return sum(1 for r in self.records(result) if r["action"] == "OBSERVE" and not r["toolsCalled"] and not r["saw"])

    def billing_entries(self, result: TurnResult) -> list[dict[str, Any]]:
        start, end = result.counters["before"]["billing_log"], result.counters["after"]["billing_log"]
        return [entry for entry in self.billing.log[start:end]]


def category(turn_id: str) -> str:
    return (
        "planner"
        if turn_id.startswith("model:")
        else "reader"
        if turn_id.startswith("reader:")
        else "composer"
        if turn_id.startswith("composer:")
        else "step"
    )


def observed_rig(**kwargs: Any) -> Rig:
    """A rig whose planner replays the S46 behaviour, turn by turn, from OBSERVED_PLANS."""
    rig = Rig(**kwargs)
    script = PlannerScript()
    rig.llm.planner = script
    rig.script = script  # type: ignore[attr-defined]
    return rig


async def run_observed_ten(rig: Rig) -> list[TurnResult]:
    results = []
    for number, (text, language) in enumerate(MESSAGES):
        rig.script.plan = OBSERVED_PLANS[number]  # type: ignore[attr-defined]
        results.append(await rig.turn(text, language))
    return results


# ---- harness self-checks (the harness must itself be faithful before its numbers mean anything)
async def test_wc236_diag_profiling_harness_runs_the_real_route_function_and_the_real_adapter() -> None:
    """PREDICTION: the harness turn is the router's trial turn: planner hook, reader, real DMA operation, composer, after_turn, reply event, completion.
    INVARIANT: a characterisation is only as good as its harness; the substitutions are listed in the module docstring and nothing else stands in."""
    rig = Rig()
    assert dma_adapter.OPERATIONS[("CUSTOMER_PROFILING", "INDUCTION_TURN")].__name__ == "induction_turn_one_question"
    result = await rig.turn("yes")
    assert result.handle.kinds() == ["response.delta", "output.declared", "execution.completed"]
    assert result.reply and result.reply.startswith("This is your Trial.")
    assert rig.adapter_calls and rig.adapter_calls[0]["planner"]["enabled"] is True
    assert rig.reserves == {
        "planner": 540,
        "reader": 540,
        "composer": 70,
    }  # the declared reserves, read from the declaration by the real settings functions
    assert rig.adapter_record(result) is not None  # after_turn wrote its ADAPTER_TURN record through the real BpTrajectoryStore


async def test_wc236_diag_profiling_the_empty_request_message_is_refused_by_the_model_before_any_stage() -> None:
    """PREDICTION: a blank message is a space (the request model refuses a zero-length text); a whitespace-only message gets through to the stages.
    INVARIANT: the three model stages are each guarded by `text.strip()` (reader, composer) and the planner is not."""
    from pydantic import ValidationError

    rig = Rig()
    with pytest.raises(ValidationError):
        rig.body("", "en", uuid5(NAMESPACE_URL, "x"), rig.induction_context())
