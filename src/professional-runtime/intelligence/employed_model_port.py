"""The model port of an employed turn: the planner's ModelPort over the existing mint route, inside the one allowance the dispatch reserved."""

# Implements: architecture/reference/components/professional-intelligence-4-reasoning-contract-and-loop-build-pack.md §4 SD-7 and SD-10, §7
# Constitutional basis: C-059 (Implementation Traceability)
#
# The Business Platform reserved a turn reasoning allowance at dispatch and put its reference in the envelope (`reasoningReservation`). This port
# spends inside that one reservation: it tracks the remainder locally, stops the turn with BUDGET_SPENT when an estimate exceeds it or with
# ESTIMATE_UNAVAILABLE when none can be made, and asks the existing trial-model-pass mint route for a pass with `engagementKind` EMPLOYED and the
# reservation's `executionRef`. Business Platform settles or releases the offering-usage allowance when the turn completes (this runtime holds no
# wallet grant for it), so the settler here only records what the turn spent. No route and no grant is added. The model's text is untrusted
# data; a closed schema comes back or nothing does.

from __future__ import annotations

import json
import logging
import re
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any, Protocol
from uuid import UUID, uuid5

from intelligence.owner_points import validate_owner_points
from intelligence.reasoning_contract import ReasoningRequestBuilder, TurnInputs, canonical_digest
from trial_model_pass import MAXIMUM_STEP, MINTED, SCHEMA_VERSION, PassGrant
from trial_ports import ModelStopped

logger = logging.getLogger(__name__)

ENGAGEMENT_KIND = "EMPLOYED"
PURPOSE = "PROFESSIONAL_REASONING"
LAYER = "professional_reasoner@1"
BUDGET_SPENT = "BUDGET_SPENT"
ESTIMATE_UNAVAILABLE = "ESTIMATE_UNAVAILABLE"
MAXIMUM_EXPERTISE_REQUESTS = (
    6  # how many skills the reasoner may name in one request for expertise; the loader applies the professional's own bound
)
_FENCE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def _skills_in_work(proposal: Mapping[str, Any]) -> list[str]:
    """The skills a proposed piece of work names (`candidateSkills`) when it is work that runs or proposes (PROPOSE, OBSERVE), not a wait, a question or a
    plan: their expertise is consulted before the work is settled, so doing is informed by the same guidance as advising. A proposal that names no skill
    asks for nothing, so a turn that needs no skill costs nothing more; whether an id is consultable and not yet loaded is still the loader's decision."""
    if str(proposal.get("action", "")) not in ("PROPOSE", "OBSERVE"):
        return []
    return requested_expertise(proposal.get("candidateSkills"))


def requested_expertise(raw: Any) -> list[str]:
    """The skill ids the reasoner asked for in `needsExpertise`. A list of ids is the form; a single id written as a bare string is the same request and is
    read as a one-item list (the one unambiguous format slip). Anything else (a number, an object, an empty or blank string, items that are not text) names
    nothing. Whether an id is on the catalogue, consultable and not yet loaded is decided later by the loader, exactly as before."""
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    named = [item.strip() for item in raw if isinstance(item, str) and item.strip()]
    return list(dict.fromkeys(named))[:MAXIMUM_EXPERTISE_REQUESTS]


RESERVATION_MODES = frozenset({"ACTIVE_BOUNDED", "CONTINUITY_BOUNDED"})


@dataclass(frozen=True)
class ReasoningReservation:
    """`reasoningReservation` of the dispatch envelope: the allowance Business Platform reserved for this turn."""

    reservation_id: UUID
    paise: int
    expires_at: datetime
    execution_ref: UUID | None = None
    mode: str = "ACTIVE_BOUNDED"  # CONTINUITY_BOUNDED when Business Platform reserved it from the continuity component (ADR-074 Amendment 1)

    @classmethod
    def from_envelope(cls, raw: Any) -> ReasoningReservation | None:
        """The reservation, or None when the envelope carries none or a malformed one: the loop is then off for the turn."""
        if not isinstance(raw, Mapping):
            return None
        try:
            paise = raw["paise"]
            expires = datetime.fromisoformat(str(raw["expiresAt"]).replace("Z", "+00:00"))
            identifier = UUID(str(raw["id"]))
            reference = raw.get("executionRef")
            execution_ref = None if reference is None else UUID(str(reference))
            mode = raw.get("mode", "ACTIVE_BOUNDED")
        except (KeyError, ValueError):
            return None
        if mode not in RESERVATION_MODES:
            return None  # an unknown mode is never read as the unbounded one
        if type(paise) is not int or paise <= 0 or identifier.int == 0:
            return None
        return cls(identifier, paise, expires if expires.tzinfo else expires.replace(tzinfo=timezone.utc), execution_ref, mode)


class LoopOff(RuntimeError):  # noqa: N818 - a domain condition: the loop is off for this turn and the delivered journey planner runs
    """Business Platform does not publish the employed prompt layers (or the loop's own reservation is unusable): no loop this turn."""


class LocalSettler:
    """The employed path's settler. Business Platform settles or releases the offering-usage allowance when the turn completes (this runtime holds
    no wallet grant for it), so nothing is sent here: it only records what the turn settled at, for the turn record."""

    def __init__(self) -> None:
        self.settled: dict[UUID, int] = {}

    def release(self, tenant_id: UUID, relationship_id: UUID, reservation_id: UUID, actual_paise: int) -> bool:
        self.settled[reservation_id] = actual_paise
        return True


class ReservationSettler(Protocol):  # pragma: no cover
    def release(self, tenant_id: UUID, relationship_id: UUID, reservation_id: UUID, actual_paise: int) -> bool:
        """Settle what was spent (returns the unused part of the hold) or, with nothing spent, release the whole hold."""


class ReasoningGeneration(Protocol):  # pragma: no cover
    def generate(self, grant: PassGrant, text: str, language: str) -> Mapping[str, Any]:
        """One governed model call under the pass: {"text": ..., "costPaise"?: int} or {"state": "UNRESOLVED", ...}."""


PassMint = Callable[[str, dict[str, Any]], Mapping[str, Any]]
Estimator = Callable[[str], int]


def json_object(text: str) -> Mapping[str, Any] | None:
    """The JSON object a model answered with (a code fence is tolerated), or None."""
    try:
        parsed = json.loads(_FENCE.sub("", text.strip()))
    except (TypeError, ValueError):
        return None
    return parsed if isinstance(parsed, dict) else None


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EmployedModelPort:
    """ModelPort for one employed turn. One instance serves one turn; `finish` settles the reservation once."""

    def __init__(
        self,
        *,
        reservation: ReasoningReservation,
        identity: Mapping[str, Any],
        mint: PassMint,
        generation: ReasoningGeneration,
        settler: ReservationSettler,
        estimator: Estimator,
        builder: ReasoningRequestBuilder,
        inputs: TurnInputs,
        eligible: Callable[[], Sequence[str]],
        actions: Sequence[str],
        now: Callable[[], datetime] = _utc_now,
        layer: str = LAYER,
    ) -> None:
        self._reservation, self._identity = reservation, dict(identity)
        self._mint, self._generation, self._settler, self._estimator = mint, generation, settler, estimator
        self._builder, self._inputs, self._eligible, self._actions = builder, inputs, eligible, tuple(actions)
        self._now, self._layer = now, layer
        self._spent = 0
        self._held = 0
        self._finished = False
        self._lock = threading.Lock()
        self.calls = 0
        self.current: tuple[str, str, int] | None = None
        self.request_digests: dict[int, str] = {}
        self.owner_points: list[dict[str, Any]] = []
        self._expertise_loader: Callable[[Sequence[str]], Sequence[Mapping[str, Any]]] | None = None
        self._expertise_asked = False

    @property
    def spent_paise(self) -> int:
        return self._spent

    def use_inputs(self, inputs: TurnInputs) -> None:
        """The turn inputs the next requests are built from (verified knowledge acquired this turn joins them)."""
        self._inputs = inputs

    @property
    def remaining_paise(self) -> int:
        return max(0, self._reservation.paise - self._spent - self._held)

    def hold_tool(self, paise: int) -> bool:
        """Hold part of the turn's one allowance for a costed tool step; False (nothing held) when it does not fit, is spent or the turn ended."""
        with self._lock:
            if self._finished or type(paise) is not int or paise <= 0 or paise > self.remaining_paise:
                return False
            self._held += paise
            return True

    def settle_tool(self, held_paise: int, actual_paise: int) -> None:
        """Free a hold and charge what the step really cost, never more than the hold."""
        with self._lock:
            freed = min(self._held, max(0, held_paise))
            self._held -= freed
            self._spent = min(self._reservation.paise, self._spent + min(freed, max(0, actual_paise)))

    def propose(self, context: Mapping[str, Any]) -> Mapping[str, Any] | None:
        return self._ask(context, [])

    def repair(self, context: Mapping[str, Any], reasons: Sequence[str]) -> Mapping[str, Any] | None:
        return self._ask(context, list(reasons))

    def use_expertise(self, loader: Callable[[Sequence[str]], Sequence[Mapping[str, Any]]] | None) -> None:
        """How the reasoner's own request for expertise is answered within the turn: the loader returns the guidance (request form) for the skill ids it
        names that are consultable and not yet consulted. None means the reasoner cannot ask."""
        self._expertise_loader = loader

    def _ask(self, context: Mapping[str, Any], reasons: list[str]) -> Mapping[str, Any] | None:
        """One governed reasoning call; when the reasoner answers that it first needs the expertise of listed skills (`needsExpertise`), that guidance is
        added to the inputs and the reasoner is asked again, once, in the same turn and under the same reservation (the second call is estimated and
        charged like any other, and is skipped when the allowance does not cover it). The request travels beside the step, never through it."""
        proposal, requested = self._ask_once(context, reasons)
        if proposal is not None and not requested:
            requested = _skills_in_work(proposal)
        loader = getattr(self, "_expertise_loader", None)
        if proposal is None or not requested or loader is None or getattr(self, "_expertise_asked", False):
            return proposal
        self._expertise_asked = True
        try:
            guidance = list(loader(requested))
        except Exception:
            logger.warning("Expertise request could not be answered: the reasoner's answer stands", exc_info=True)
            return proposal
        if not guidance:
            return proposal
        loaded = {str(item.get("skillId")) for item in guidance}
        self._inputs = replace(
            self._inputs,
            expertise=(*self._inputs.expertise, *guidance),
            expertise_available=tuple(
                item for item in self._inputs.expertise_available if str(item.get("skillId")) not in loaded
            ),
        )
        try:
            again, _ignored = self._ask_once(context, reasons)
        except ModelStopped:
            return proposal
        return again if again is not None else proposal

    def _ask_once(self, context: Mapping[str, Any], reasons: list[str]) -> tuple[Mapping[str, Any] | None, list[str]]:
        if self._finished or self._now() >= self._reservation.expires_at:
            raise ModelStopped(BUDGET_SPENT)
        relationship_id = str(context.get("relationshipId", ""))
        step_index = int(context.get("stepIndex", 0))
        run_id = str(context.get("runId", ""))
        language = str(context.get("language", "en-IN"))
        request = self._builder.build(
            inputs=self._inputs,
            relationship_ref=relationship_id,
            turn_ref=run_id,
            run_id=run_id,
            step_index=step_index,
            language=language,
            script=str(context.get("script", "native")),
            observed_at=self._now().strftime("%Y-%m-%dT%H:%M:%SZ"),
            actions=self._actions,
            eligible=list(self._eligible()),
            steps_left=int(context.get("stepsLeft", 0)),
            allowance_left_paise=self.remaining_paise,
            refused=reasons,
            trigger=context.get("trigger") if isinstance(context.get("trigger"), Mapping) else None,
        )
        self.request_digests[step_index] = canonical_digest(request)
        self.current = (relationship_id, run_id, step_index)
        text = json.dumps(request, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        answer_text = self.complete(text, language, relationship_id, run_id, step_index, len(reasons))
        proposal = None if answer_text is None else json_object(answer_text)
        if answer_text is not None and proposal is None:
            # The model answered, but not in the closed form (not a JSON object): that is a refused proposal the planner repairs once, not "no answer".
            proposal = {}
        if proposal is not None and "ownerPoints" in proposal:
            # A proposal to remember what the owner said travels beside the step, never through it: the planner's closed schema does not see it.
            proposal = dict(proposal)
            self._collect_owner_points(proposal.pop("ownerPoints"))
        requested: list[str] = []
        if proposal is not None and "needsExpertise" in proposal:
            proposal = dict(proposal)
            requested = requested_expertise(proposal.pop("needsExpertise"))
        return proposal, requested

    def _collect_owner_points(self, raw: Any) -> None:
        known = {str(fact.get("key")) for fact in self._inputs.facts if isinstance(fact, Mapping) and fact.get("key")}
        known |= {str(item.get("key")) for item in self._inputs.corrections if isinstance(item, Mapping) and item.get("key")}
        for point in validate_owner_points(
            raw, owner_said=self._inputs.owner_said, known_keys=known, figures=getattr(self, "_figures", None)
        ):
            if all((point["kind"], point["quote"]) != (seen["kind"], seen["quote"]) for seen in self.owner_points):
                self.owner_points.append(point)

    def use_figures(self, figures: Mapping[str, Sequence[str]] | None) -> None:
        """The figure keys, and the units each allows, that the professional declares it needs from the owner (see work_product_checks): the only figures an
        owner point may carry. Without any, a FIGURE point is dropped like any other point that is not what the owner said."""
        self._figures = dict(figures or {})

    def complete(
        self,
        text: str,
        language: str,
        relationship_id: str,
        run_id: str,
        step_index: int,
        repairs: int,
        *,
        layer: str | None = None,
        prefix: str = "reason",
    ) -> str | None:
        """One governed model call inside the turn reservation under the pass for `layer` (the reasoner's by default); the one call path the loop and
        the guard classifier share. None when Business Platform issues no pass; raises LoopOff when the layer is not published."""
        if self._finished or self._now() >= self._reservation.expires_at:
            raise ModelStopped(BUDGET_SPENT)
        estimate = self._estimate(text)
        grant = self._grant(relationship_id, run_id, step_index, repairs, estimate, layer or self._layer, prefix)
        if grant is None:
            logger.warning("Employed model call skipped: Business Platform issued no pass")
            return None
        self.calls += 1
        # Until the call reports what it cost, the estimate is what it cost: a measured amount only ever lowers the charge.
        actual = estimate
        try:
            answer = self._generation.generate(grant, text, language)
            if not isinstance(answer, Mapping) or answer.get("state") == "UNRESOLVED" or not isinstance(answer.get("text"), str):
                raise TimeoutError
            cost = answer.get("costPaise")
            if type(cost) is int and 0 <= cost <= estimate:
                actual = cost
        except TimeoutError:
            raise
        except Exception as error:
            logger.warning("Employed model call failed: %s", type(error).__name__)
            raise TimeoutError from error
        finally:
            self._charge(actual)
        return str(answer["text"])

    def _estimate(self, text: str) -> int:
        try:
            estimate = self._estimator(text)
        except Exception as error:
            raise ModelStopped(ESTIMATE_UNAVAILABLE) from error
        if type(estimate) is not int or estimate <= 0:
            raise ModelStopped(ESTIMATE_UNAVAILABLE)
        if estimate > self.remaining_paise:
            raise ModelStopped(BUDGET_SPENT)
        return estimate

    def _charge(self, paise: int) -> None:
        with self._lock:
            self._spent = min(self._reservation.paise, self._spent + paise)

    def _grant(
        self,
        relationship_id: str,
        run_id: str,
        step_index: int,
        repairs: int,
        estimate: int,
        layer: str,
        prefix: str = "reason",
    ) -> PassGrant | None:
        """The pass for one call, over the existing mint route with `engagementKind` EMPLOYED; None when Business Platform does not issue one."""
        try:
            step = max(1, min(MAXIMUM_STEP, step_index + 1))
            tool_request_id = f"tr_{prefix}{max(0, min(repairs, 99))}"
            turn_id = f"model:{run_id}:{step_index}:{'' if prefix == 'reason' else prefix}{repairs}"
            invocation = str(uuid5(UUID(relationship_id), f"{run_id}:invocation"))
            body: dict[str, Any] = {
                **self._identity,
                "schemaVersion": SCHEMA_VERSION,
                "relationshipId": relationship_id,
                "turnId": turn_id,
                "invocationId": invocation,
                "stepNumber": step,
                "toolRequestId": tool_request_id,
                "reservationId": str(self._reservation.reservation_id),
                "reservedPaise": estimate,
                "layer": layer,
                "engagementKind": ENGAGEMENT_KIND,
            }
            if self._reservation.execution_ref is not None:
                body["executionRef"] = str(self._reservation.execution_ref)
            answer = self._mint(relationship_id, body)
            mandate = answer.get("mandate")
            if answer.get("status") != MINTED or not isinstance(mandate, Mapping):
                return None
            ceiling = int(answer["ceilingPaise"])
        except LoopOff:
            raise
        except Exception:
            return None
        if ceiling <= 0 or ceiling > estimate:
            return None
        return PassGrant(
            relationship_id,
            turn_id,
            str(self._reservation.reservation_id),
            estimate,
            step,
            tool_request_id,
            invocation,
            mandate,
            ceiling,
            PURPOSE,
        )

    def finish(self, tenant_id: UUID, relationship_id: UUID) -> bool:
        """Settle what was spent, or release the whole hold when nothing was, exactly once through the existing billing grants."""
        with self._lock:
            if self._finished:
                return True
            self._finished = True
            spent = self._spent
        try:
            return bool(self._settler.release(tenant_id, relationship_id, self._reservation.reservation_id, spent))
        except Exception:
            logger.warning("Reasoning reservation not settled: billing's own expiry returns the hold", exc_info=True)
            return False


__all__ = [
    "ENGAGEMENT_KIND",
    "LAYER",
    "PURPOSE",
    "EmployedModelPort",
    "LocalSettler",
    "LoopOff",
    "ReasoningGeneration",
    "ReasoningReservation",
    "ReservationSettler",
    "json_object",
]
