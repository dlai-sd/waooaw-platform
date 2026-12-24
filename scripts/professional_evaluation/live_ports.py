# Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §7.2 (CS-QUAL-09); work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.3 (WC227-R010, R025, R028)
# Constitutional basis: C-059 (Implementation Traceability)
"""Real ports for the governed live chain over the existing authorised routes. No database access, no privileged route.

* ``CustomerConversationDriver``: the synthetic customer sends a message with ``POST /api/v1/employment/relationships/{id}/conversation/messages``
  (customer session, ``Idempotency-Key``) and reads the reply with ``GET .../conversation/messages``. The turn reference of the professional's
  turn is the ``executionId`` of the submission (the runtime records ``turnRef`` as the execution id).
* ``FounderTraceReader``: ``GET /api/v1/founder/professional-turns/{turnRef}?tenantId=&relationshipId=`` (Founder role).
* ``TraceBackedSettlement``: the governed cost is the ``wbeReservationAndMetering`` block of that trace.

No authorised read route exists for the authoritative reservation lifecycle events (RESERVE, SETTLE, RELEASE), so no ``LifecyclePort`` is
provided here: the live chain then reports the reservation proof as UNPROVEN, which blocks FINAL by design. That gap is carried to the Founder
as an escalation in the Increment 1 approval package; it is never filled with an invented event.

Credentials come only from an injected ``headers`` callable and are never logged or placed in an outcome. The transport is injectable so tests
need no network.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
import uuid
from collections.abc import Callable, Mapping
from typing import Any, Protocol

from .live_chain import PROVENANCE, DriverReply, LifecycleEvent, Settlement
from .subjects import Session

Headers = Callable[[], Mapping[str, str]]


class TransportError(RuntimeError):
    """The route could not be reached or answered with a status that is not usable.

    ``execution_id`` is set once the platform accepted the message: from then on the turn may have been paid for, so the live chain
    records an unsettled estimate against that execution (R04) and the reconciliation can find it later.
    """

    def __init__(self, message: str, execution_id: str | None = None) -> None:
        super().__init__(message)
        self.execution_id = execution_id


class ExecutionFailed(TransportError):  # noqa: N818
    """The platform reports the execution FAILED or CANCELLED; there is no reply to correlate."""


class AmbiguousReply(TransportError):  # noqa: N818
    """More than one professional message could answer this execution; the harness never guesses between them."""


class Transport(Protocol):
    def request(self, method: str, url: str, headers: Mapping[str, str], body: Mapping[str, Any] | None) -> tuple[int, Any]:
        """Return the HTTP status and the decoded JSON body (None when empty)."""


class UrllibTransport:
    """The default transport. It sends exactly what it is given and never prints a header."""

    def __init__(self, timeout_s: float = 60.0) -> None:
        self._timeout = timeout_s

    def request(self, method: str, url: str, headers: Mapping[str, str], body: Mapping[str, Any] | None) -> tuple[int, Any]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(url, data=data, method=method, headers={"Accept": "application/json", **headers})  # noqa: S310
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=self._timeout) as response:  # noqa: S310
                raw = response.read()
                return response.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as error:
            raw = error.read()
            try:
                return error.code, json.loads(raw) if raw else None
            except ValueError:
                return error.code, None
        except (urllib.error.URLError, TimeoutError) as error:
            raise TransportError(f"{method} {url.split('?')[0]} failed: {type(error).__name__}") from error


class CustomerConversationDriver:
    """DriverPort over the customer conversation routes for one synthetic customer and one relationship."""

    PROVENANCE = PROVENANCE
    scripted = False

    def __init__(
        self,
        base_url: str,
        tenant_id: str,
        relationship_id: str,
        headers: Headers,
        *,
        skill_id: str,
        transport: Transport | None = None,
        poll_interval_s: float = 1.0,
        max_wait_s: float = 90.0,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._base = base_url.rstrip("/")
        self._tenant = tenant_id
        self._relationship = relationship_id
        self._headers = headers
        self._skill = skill_id
        self._transport = transport or UrllibTransport()
        self._interval = poll_interval_s
        self._max_wait = max_wait_s
        self._sleep = sleep
        self._clock = clock
        self.correlations: list[dict[str, Any]] = []

    @property
    def _messages(self) -> str:
        return f"{self._base}/api/v1/employment/relationships/{self._relationship}/conversation/messages"

    def send(self, session: Session, owner_says: str) -> DriverReply:
        started = self._clock()
        language = getattr(session.scenario, "language", None) or "en"
        body = {
            "schemaVersion": "1",
            "clientMessageId": str(uuid.uuid4()),
            "skillId": self._skill,
            "content": [{"schemaVersion": "1", "blockType": "text", "text": owner_says, "language": language}],
            "locale": language,
            "channel": "WEB",
        }
        headers = {**self._headers(), "Idempotency-Key": str(uuid.uuid4())}
        status, submission = self._transport.request("POST", self._messages, headers, body)
        if status not in (200, 202) or not isinstance(submission, Mapping):
            raise TransportError(f"the message was not accepted (HTTP {status})")
        sent = submission.get("message") or {}
        execution_id = submission.get("executionId")
        message_id = sent.get("messageId") if isinstance(sent, Mapping) else None
        if not execution_id or not message_id or not isinstance(sent, Mapping):
            raise TransportError("the submission carries no executionId and messageId, so the turn cannot be correlated")
        execution_id = str(execution_id)
        try:
            self._await_execution(str(message_id), execution_id)
            reply_message = self._reply_to(int(sent.get("sequence", 0)), str(sent.get("actor", "")))
        except TransportError as error:
            if error.execution_id is None:
                error.execution_id = execution_id
            raise
        self.correlations.append(
            {
                "messageId": str(message_id),
                "executionId": execution_id,
                "replyMessageId": str(reply_message.get("messageId")),
                "replySequence": int(reply_message.get("sequence", 0)),
            }
        )
        return DriverReply(
            reply=_message_text(reply_message),
            turn_ref=execution_id,
            tenant_id=self._tenant,
            relationship_id=self._relationship,
            latency_ms=(self._clock() - started) * 1000.0,
        )

    def _await_execution(self, message_id: str, execution_id: str) -> None:
        """Wait until the execution bound to this very message is terminal, and refuse any other execution id."""
        deadline = self._clock() + self._max_wait
        while True:
            status, body = self._transport.request("GET", f"{self._messages}/{message_id}/execution", self._headers(), None)
            if status == 200 and isinstance(body, Mapping):
                if str(body.get("executionId", "")).lower() != execution_id.lower():
                    raise TransportError(
                        "correlation mismatch: the execution bound to the message is not the one the submission named"
                    )
                state = str(body.get("state", "")).upper()
                if state == "COMPLETED" and not body.get("partial"):
                    return
                if state in ("FAILED", "CANCELLED"):
                    raise ExecutionFailed(f"the execution ended {state}; there is no reply to correlate")
            if self._clock() >= deadline:
                raise TransportError("the execution did not finish within the wait limit; the call may have been chargeable")
            self._sleep(self._interval)

    def _reply_to(self, after_sequence: int, sent_actor: str) -> Mapping[str, Any]:
        """The one complete professional message after the owner message. Zero is awaited; more than one is refused, never guessed."""
        deadline = self._clock() + self._max_wait
        while True:
            status, page = self._transport.request("GET", f"{self._messages}?limit=50", self._headers(), None)
            candidates = []
            if status == 200 and isinstance(page, Mapping):
                for item in page.get("items") or ():
                    if not isinstance(item, Mapping) or int(item.get("sequence", 0)) <= after_sequence:
                        continue
                    if str(item.get("actor", "")) == sent_actor or item.get("partial") or not _message_text(item):
                        continue
                    candidates.append(item)
            if len(candidates) > 1:
                raise AmbiguousReply(f"{len(candidates)} professional messages follow the owner message; the reply is not unique")
            if candidates:
                return candidates[0]
            if self._clock() >= deadline:
                raise TransportError("no reply message appeared within the wait limit; the call may have been chargeable")
            self._sleep(self._interval)


def _message_text(message: Mapping[str, Any]) -> str:
    return "".join(str(b.get("text", "")) for b in message.get("content") or () if isinstance(b, Mapping)).strip()


class FounderTraceReader:
    """TracePort over the Founder operator-trace route; the Founder token is supplied by the caller and never stored."""

    PROVENANCE = PROVENANCE

    def __init__(self, base_url: str, headers: Headers, *, transport: Transport | None = None) -> None:
        self._base = base_url.rstrip("/")
        self._headers = headers
        self._transport = transport or UrllibTransport()
        self.last: dict[str, Mapping[str, Any]] = {}

    def read(self, turn_ref: str, tenant_id: str, relationship_id: str) -> Mapping[str, Any] | None:
        url = f"{self._base}/api/v1/founder/professional-turns/{turn_ref}?tenantId={tenant_id}&relationshipId={relationship_id}"
        status, body = self._transport.request("GET", url, self._headers(), None)
        if status == 404:
            return None
        if status != 200 or not isinstance(body, Mapping):
            raise TransportError(f"the trace could not be read (HTTP {status})")
        trace = body.get("trace", body)
        traced_ref = trace.get("turnRef") if isinstance(trace, Mapping) else None
        if traced_ref is not None and str(traced_ref).lower() != str(turn_ref).lower():
            raise TransportError("correlation mismatch: the trace names a different turn than the one requested")
        reservation = trace.get("wbeReservationAndMetering") if isinstance(trace, Mapping) else None
        if isinstance(reservation, Mapping) and reservation.get("id"):
            self.last[str(reservation["id"])] = trace
        return body


class TraceBackedSettlement:
    """SettlementPort: the governed cost as the Business Platform recorded it in the trace of the turn (``wbeReservationAndMetering``)."""

    PROVENANCE = PROVENANCE

    def __init__(self, reader: FounderTraceReader) -> None:
        self._reader = reader

    def settlement(self, reservation_id: str) -> Settlement | None:
        trace = self._reader.last.get(reservation_id)
        reservation = trace.get("wbeReservationAndMetering") if trace else None
        if not isinstance(reservation, Mapping) or str(reservation.get("id")) != reservation_id:
            return None
        settled = reservation.get("settledPaise")
        if isinstance(settled, bool) or not isinstance(settled, int | float):
            return None
        return Settlement(reservation_id=reservation_id, settled_paise=float(settled), released=False)


class FounderLifecycleReader:
    """LifecyclePort over the read-only Founder reservation lifecycle route (architecture/reference/components/wc227-reservation-lifecycle-evidence-route.md).

    The route is built under WC-227 PR-2 on a read-only projection of the billing owner's reservation row; without the Founder-approved read grant the
    route answers 500 and the live chain reports the reservation proof UNPROVEN. It returns exactly the events the billing authority's reservation row supports and never an invented one.
    """

    PROVENANCE = PROVENANCE
    SCHEMA = "waooaw.reservation-lifecycle/v1"
    EVENTS = ("RESERVE", "SETTLE", "RELEASE")

    def __init__(
        self, base_url: str, tenant_id: str, relationship_id: str, headers: Headers, *, transport: Transport | None = None
    ) -> None:
        self._base = base_url.rstrip("/")
        self._tenant, self._relationship = tenant_id, relationship_id
        self._headers = headers
        self._transport = transport or UrllibTransport()

    def events(self, reservation_id: str) -> list[LifecycleEvent] | None:
        url = f"{self._base}/api/v1/founder/reservations/{reservation_id}/lifecycle?tenantId={self._tenant}&relationshipId={self._relationship}"
        status, body = self._transport.request("GET", url, self._headers(), None)
        if status == 404:
            return None
        if status != 200 or not isinstance(body, Mapping) or body.get("schemaVersion") != self.SCHEMA:
            raise TransportError(f"the reservation lifecycle could not be read (HTTP {status})")
        if str(body.get("reservationId", "")).lower() != reservation_id.lower():
            raise TransportError("correlation mismatch: the lifecycle names a different reservation than the one requested")
        found = body.get("events")
        if not isinstance(found, list) or any(
            not isinstance(item, Mapping) or item.get("event") not in self.EVENTS for item in found
        ):
            raise TransportError("the reservation lifecycle carries an event outside RESERVE, SETTLE and RELEASE")
        return [LifecycleEvent(reservation_id, str(item["event"])) for item in found]
