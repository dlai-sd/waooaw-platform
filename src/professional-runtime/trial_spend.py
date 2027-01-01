# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5 to §6.9 (WC220-R018, WC220-R048, WC220-R052)
# Implements: work-contracts/WC-222-ai-native-completion.md WC222-R001
# Constitutional basis: C-001, C-059, C-101
"""The trial spend port: estimate, reserve, release, remaining and tranche_open over the billing endpoints.

Every costed step of a trial is a reservation against the relationship's trial lot before the call and a settlement after it; the credit
guard estimate is the pre-flight and holds nothing. Billing is the authority on the cap and on what each tranche opens: this module only
says which tranche the owner's engagement has opened (a pure function of timeline events, so it is replayable) and reads the answer.
Fail closed: when billing cannot be reached, answers badly or the switch is off, nothing is spent and the planner waits.

`TrialSpendPort` is the SpendPort of `trial_ports.py` (synchronous, keyed by relationship id and turn id); `TrialSpend` is the service under
it, which also takes the tenant and the tranche. Behind TRIAL_SPEND_ENABLED (exactly "true"); off, no call leaves this module.
"""

from __future__ import annotations

import json
import os
import threading
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from uuid import UUID, uuid4, uuid5

import httpx
from cryptography.hazmat.primitives.asymmetric import ec, ed25519
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from holder_client_support import SigningIdentity, signing_identity, verify_peer
from runtime_workload_credentials import CredentialError, CredentialHolder
from spend_client import ACTOR_SOURCE, _digest
from trial_ports import CapReached
from trial_ports import Reservation as PortReservation
from workload_identity import DelegatedContext, DelegationPrivateKey, sign_delegated_context

PURPOSE = "TRIAL_SPEND"
BILLING_ENGINE = "billing-engine"
SWITCH = "TRIAL_SPEND_ENABLED"

RESERVED = "RESERVED"
REFUSED = "REFUSED"
UNAVAILABLE = "UNAVAILABLE"
DISABLED = "DISABLED"

CAP_REACHED = "TRIAL_CAP_REACHED"
TRANCHE_NOT_RELEASED = "TRIAL_TRANCHE_NOT_RELEASED"
NO_GRANT = "TRIAL_SPEND_NO_GRANT"
BILLING_UNAVAILABLE = "BILLING_UNAVAILABLE"
ESTIMATE_UNAVAILABLE = "ESTIMATE_UNAVAILABLE"
UNKNOWN_COMPONENT = "UNKNOWN_COMPONENT"
GUARD_NOT_PROCEED = "GUARD_NOT_PROCEED"
NOTICE_MISSING = "NO_NOTICE"
RELATIONSHIP_INVALID = "RELATIONSHIP_INVALID"
TENANT_UNAVAILABLE = "TENANT_UNAVAILABLE"

STILL_LEARNING_KEY = "trial.spend.still_learning"
CHECKING_KEY = "trial.spend.checking"
# What the owner reads at the cap: the team's own voice, one plain line, no top-up and no mention of money.
MESSAGES: dict[str, dict[str, str]] = {
    STILL_LEARNING_KEY: {
        "en-IN": "We are still learning about your business and we have used what a trial allows. Here is what we have found so far, "
        "and if you hire us we can keep going.",
    },
    CHECKING_KEY: {"en-IN": "We are checking something and will be back with you shortly."},
}

TRANCHES = ("T1", "T2", "T3", "T4")
INDIA = timezone(timedelta(hours=5, minutes=30))
# Timeline event kinds the tranche function reads (the planner and the conversation record them; none holds text).
EVENT_TRIAL_STARTED = "trial.started"
EVENT_NOTICE_RECORDED = "public_observation_notice.recorded"
EVENT_OWNER_RESPONDED = "owner.responded"
EVENT_FINDING_CONFIRMED = "owner.finding_confirmed"
EVENT_FINDING_DISPUTED = "owner.finding_disputed"
EVENT_OUTPUT_OPENED = "owner.output_opened"
EVENT_COMPETITORS_CONFIRMED = "owner.competitors_confirmed"
EVENT_PICTURE_READY = "picture.ready"
_RESPONSE_EVENTS = frozenset(
    {
        EVENT_OWNER_RESPONDED,
        EVENT_FINDING_CONFIRMED,
        EVENT_FINDING_DISPUTED,
        EVENT_OUTPUT_OPENED,
        EVENT_COMPETITORS_CONFIRMED,
    }
)
_OUTPUT_EVENTS = frozenset({EVENT_OUTPUT_OPENED, EVENT_COMPETITORS_CONFIRMED})


def trial_spend_enabled(environment: Mapping[str, str] | None = None) -> bool:
    """True only when the switch says exactly true; with no value anywhere the delivered behaviour is unchanged (R056)."""
    source = os.environ if environment is None else environment
    return str(source.get(SWITCH, "")).strip() == "true"


def _india_day(value: Any) -> str | None:
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).astimezone(INDIA).date().isoformat()


def open_tranche(events: Iterable[Mapping[str, Any]]) -> str | None:
    """The tranche the owner's engagement has opened, as a pure function of timeline events (no store, replayable).

    T1 opens at the start of the trial once the public-observation notice is recorded (the first picture); T2 when the owner responded,
    confirmed or disputed a finding; T3 when the owner opened an output or confirmed competitors; T4 when the picture is ready and the
    owner was active on a second day. Each needs the one before it. A silent owner opens only T1; no notice opens nothing.
    """
    kinds: set[str] = set()
    owner_days: set[str] = set()
    for event in events:
        kind = str(event.get("kind", ""))
        kinds.add(kind)
        if kind in _RESPONSE_EVENTS and (day := _india_day(event.get("occurredAt"))) is not None:
            owner_days.add(day)
    if EVENT_TRIAL_STARTED not in kinds or EVENT_NOTICE_RECORDED not in kinds:
        return None
    opened = "T1"
    if kinds & _RESPONSE_EVENTS:
        opened = "T2"
        if kinds & _OUTPUT_EVENTS:
            opened = "T3"
            if EVENT_PICTURE_READY in kinds and len(owner_days) >= 2:
                opened = "T4"
    return opened


def message_for(key: str | None, language: str = "en-IN") -> str | None:
    if key is None:
        return None
    return MESSAGES.get(key, {}).get(language) or MESSAGES.get(key, {}).get("en-IN")


def turn_key(relationship_id: UUID, turn_id: str) -> UUID:
    """The reservation key of one (relationship, turn): the same on a replay, so a replayed turn reserves once."""
    return uuid5(relationship_id, f"{turn_id}:spend")


@dataclass(frozen=True)
class Held:
    """status is RESERVED, REFUSED (a cap or tranche answer), UNAVAILABLE (billing unreadable: wait) or DISABLED (switch off)."""

    status: str
    reason: str | None = None
    reservation_id: UUID | None = None
    paise: int = 0
    replayed: bool = False
    message_key: str | None = None

    @property
    def ok(self) -> bool:
        return self.status == RESERVED

    @property
    def wait(self) -> bool:
        return self.status == UNAVAILABLE


@dataclass(frozen=True)
class SpendPosition:
    available: bool
    cap_paise: int = 0
    released_paise: int = 0
    reserved_paise: int = 0
    settled_paise: int = 0
    remaining_to_cap_paise: int = 0
    remaining_released_paise: int = 0
    tranche: str | None = None
    at_cap: bool = False
    message_key: str | None = None


class EstimateRefused(Exception):  # noqa: N818 - a domain condition name shared with the spend tests
    """No estimate could be made; the caller treats it as a stop (fail closed)."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class TrialSpendClient:
    """The signed PR-to-billing client for the trial spend routes and for settling or releasing a reservation (synchronous)."""

    def __init__(
        self,
        base_url: str,
        client: httpx.Client,
        issuer_uri: str | None = None,
        key_id: str | None = None,
        audience: str | None = None,
        private_key: DelegationPrivateKey | None = None,
        *,
        identity: Callable[[], SigningIdentity] | None = None,
    ) -> None:
        """Either the fixed identity (a credentials folder) or `identity`, read at every call so a rotated Key Vault snapshot is used at once."""
        self._base_url = base_url.rstrip("/")
        self._client = client
        self._identity: Callable[[], SigningIdentity]
        if identity is not None:
            self._identity = identity
        elif issuer_uri is None or key_id is None or audience is None or private_key is None:
            raise ValueError("a spend client needs a fixed identity or an identity source")
        else:
            fixed = SigningIdentity(issuer_uri, key_id, audience, private_key)
            self._identity = lambda: fixed

    @classmethod
    def from_holder(cls, base_url: str, client: httpx.Client, holder: CredentialHolder) -> TrialSpendClient:
        """The Key Vault form: the signing key, the billing audience and the peer to expect come from the holder's current snapshot at each call."""
        return cls(base_url, client, identity=lambda: signing_identity(holder, BILLING_ENGINE))

    @classmethod
    def from_credentials(cls, base_url: str, credentials: Path) -> TrialSpendClient:
        manifest = json.loads((credentials / "manifest.json").read_text(encoding="utf-8"))
        caller = manifest["workloads"]["professional-runtime"]
        target = manifest["workloads"]["billing-engine"]
        workload = credentials / "workloads" / "professional-runtime"
        private_key = load_pem_private_key((workload / "delegation-key.pem").read_bytes(), password=None)
        if not isinstance(private_key, (ec.EllipticCurvePrivateKey, ed25519.Ed25519PrivateKey)):
            raise ValueError("PR delegation key must be ECDSA or Ed25519")
        client = httpx.Client(
            verify=str(credentials / "trust" / "ca-bundle.pem"),
            cert=(str(workload / "tls-cert.pem"), str(workload / "tls-key.pem")),
            timeout=15.0,
        )
        return cls(base_url, client, caller["identity_uri"], caller["delegation_key_id"], target["audience"], private_key)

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
        key_text = str(key)
        try:
            identity = self._identity()
        except CredentialError as error:
            # Callers treat an unreachable billing as "no", so a credential that is not usable is the same answer.
            raise httpx.TransportError("workload credential unavailable") from error
        now = int(time.time())
        context = DelegatedContext(
            schema_version="1.0",
            key_id=identity.key_id,
            issuer_uri=identity.issuer_uri,
            target_audience=identity.audience,
            method="POST",
            route=route,
            operation=operation,
            contract_major=1,
            actor_subject="professional-runtime",
            actor_source=ACTOR_SOURCE,
            effective_role="PROFESSIONAL_RUNTIME",
            tenant_id=str(tenant_id),
            relationship_id=str(relationship_id),
            purpose=PURPOSE,
            subject_reference=subject_reference or key_text,
            request_digest=_digest(body),
            command_id=key_text,
            idempotency_key=key_text,
            expected_versions={},
            # Two seconds back: the receiving container's clock may trail by a moment and refuses an envelope issued in its future.
            issued_at=now - 2,
            not_before=now - 2,
            expires_at=now + 58,
            envelope_id=str(uuid4()),
            correlation_id=key_text,
        )
        response = self._client.post(
            f"{self._base_url}{path}",
            content=json.dumps(body, separators=(",", ":"), sort_keys=True).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {sign_delegated_context(context, identity.private_key)}",
                "Idempotency-Key": key_text,
                "X-Correlation-ID": key_text,
            },
        )
        try:
            verify_peer(response, identity.peer_uri)
        except ValueError as error:
            raise httpx.TransportError("billing peer identity mismatch") from error
        return response

    def close(self) -> None:
        self._client.close()


RESERVE_ROUTE = "/internal/v1/relationships/{relationshipId}/trial-spend/reserve"
REMAINING_ROUTE = "/internal/v1/relationships/{relationshipId}/trial-spend/remaining"
SETTLE_ROUTE = "/internal/v1/wallet/reservations/settle"
RELEASE_ROUTE = "/internal/v1/wallet/reservations/release"

GuardCall = Callable[[UUID, UUID, Sequence[tuple[str, int]]], Mapping[str, Any]]


class TrialSpend:
    """The service under the port. `rates` are paise per unit by component, measured later and supplied as data; an unlisted one is refused."""

    def __init__(
        self,
        client: TrialSpendClient | None,
        rates: Mapping[str, int],
        *,
        guard: GuardCall | None = None,
        enabled: bool | None = None,
    ) -> None:
        self._client = client
        self._rates = dict(rates)
        self._guard = guard
        self._enabled = trial_spend_enabled() if enabled is None else enabled

    @property
    def enabled(self) -> bool:
        return self._enabled

    def price(self, components: Sequence[tuple[str, int]]) -> int:
        """The cost of a step in paise from the rate data. A component with no rate is refused, never guessed."""
        if not self._enabled:
            raise EstimateRefused(DISABLED)
        total = 0
        for component, units in components:
            rate = self._rates.get(component)
            if rate is None or isinstance(rate, bool) or rate < 0 or units < 0:
                raise EstimateRefused(UNKNOWN_COMPONENT)
            total += rate * units
        return total

    def preflight(self, tenant_id: UUID, relationship_id: UUID, components: Sequence[tuple[str, int]]) -> str | None:
        """The credit guard estimate, which holds nothing. None means PROCEED; any other answer or a failure is the reason to stop.

        In a trial the owner is never asked to top up, so a request for her yes is a stop as well."""
        if self._guard is None:
            return None
        try:
            verdict = self._guard(tenant_id, relationship_id, components)
        except Exception:
            return ESTIMATE_UNAVAILABLE
        return None if isinstance(verdict, Mapping) and verdict.get("decision") == "PROCEED" else GUARD_NOT_PROCEED

    def reserve(
        self,
        tenant_id: UUID,
        relationship_id: UUID,
        turn_id: str,
        component_id: str,
        paise: int,
        tranche: str | None,
        evidence_id: UUID | None = None,
    ) -> Held:
        if not self._enabled or self._client is None:
            return Held(DISABLED, reason=DISABLED)
        if tranche not in TRANCHES:
            return Held(REFUSED, reason=NOTICE_MISSING if tranche is None else TRANCHE_NOT_RELEASED)
        if paise <= 0:
            # Nothing to hold: a free step spends nothing.
            return Held(RESERVED, paise=0)
        key = turn_key(relationship_id, turn_id)
        body = {
            "turnId": turn_id,
            "componentId": component_id,
            "paise": paise,
            "tranche": tranche,
            "ownerEvidenceId": str(evidence_id or uuid5(key, "evidence")),
        }
        try:
            response = self._client.post_json(
                RESERVE_ROUTE,
                f"/internal/v1/relationships/{relationship_id}/trial-spend/reserve",
                "wbeReserveTrialSpend",
                tenant_id,
                relationship_id,
                body,
                key,
            )
            answer = response.json() if response.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            return Held(UNAVAILABLE, reason=BILLING_UNAVAILABLE, message_key=CHECKING_KEY)
        if not isinstance(answer, dict) or answer.get("status") not in (RESERVED, REFUSED):
            return Held(UNAVAILABLE, reason=BILLING_UNAVAILABLE, message_key=CHECKING_KEY)
        if answer["status"] == REFUSED:
            code = str(answer.get("code") or CAP_REACHED)
            at_cap = code in (CAP_REACHED, NO_GRANT) or bool((answer.get("spend") or {}).get("atCap"))
            return Held(REFUSED, reason=code, message_key=STILL_LEARNING_KEY if at_cap else None)
        try:
            reservation_id = UUID(str(answer["reservationId"]))
        except (KeyError, ValueError):
            return Held(UNAVAILABLE, reason=BILLING_UNAVAILABLE, message_key=CHECKING_KEY)
        return Held(
            RESERVED,
            reservation_id=reservation_id,
            paise=int(answer.get("reservedPaise", paise)),
            replayed=bool(answer.get("replayed")),
        )

    def release(self, tenant_id: UUID, relationship_id: UUID, reservation_id: UUID, actual_paise: int) -> bool:
        """Settle what the step really cost, which returns the unused part of the hold; with nothing spent, release the whole hold.

        Replays are safe: the keys and evidence are derived from the reservation, so a repeat is the same request. False means the hold
        stays until billing's own expiry returns it; spend is never guessed.
        """
        if not self._enabled or self._client is None:
            return True
        try:
            if actual_paise > 0:
                response = self._client.post_json(
                    SETTLE_ROUTE,
                    SETTLE_ROUTE,
                    "wbeSettleWalletReservation",
                    tenant_id,
                    relationship_id,
                    {
                        "reservationId": str(reservation_id),
                        "actualPaise": actual_paise,
                        "evidenceId": str(uuid5(reservation_id, f"evidence:settle:{actual_paise}")),
                    },
                    uuid5(reservation_id, f"settle:{actual_paise}"),
                    subject_reference=str(reservation_id),
                )
            else:
                response = self._client.post_json(
                    RELEASE_ROUTE,
                    RELEASE_ROUTE,
                    "wbeReleaseWalletReservation",
                    tenant_id,
                    relationship_id,
                    {
                        "reservationId": str(reservation_id),
                        "nonDispatchEvidenceId": str(uuid5(reservation_id, "evidence:release")),
                    },
                    uuid5(reservation_id, "release"),
                    subject_reference=str(reservation_id),
                )
        except httpx.HTTPError:
            return False
        return response.status_code == 200

    def remaining(self, tenant_id: UUID, relationship_id: UUID, tranche: str | None) -> SpendPosition:
        if not self._enabled or self._client is None or tranche not in TRANCHES:
            return SpendPosition(False, tranche=tranche)
        try:
            response = self._client.post_json(
                REMAINING_ROUTE,
                f"/internal/v1/relationships/{relationship_id}/trial-spend/remaining",
                "wbeGetTrialSpend",
                tenant_id,
                relationship_id,
                {"tranche": tranche},
                uuid4(),
            )
            data = response.json() if response.status_code == 200 else None
            if not isinstance(data, dict):
                return SpendPosition(False, tranche=tranche)
            return SpendPosition(
                True,
                cap_paise=int(data["capPaise"]),
                released_paise=int(data["releasedPaise"]),
                reserved_paise=int(data["reservedPaise"]),
                settled_paise=int(data["settledPaise"]),
                remaining_to_cap_paise=int(data["remainingToCapPaise"]),
                remaining_released_paise=int(data["remainingReleasedPaise"]),
                tranche=tranche,
                at_cap=bool(data.get("atCap")),
                message_key=data.get("messageKey"),
            )
        except (httpx.HTTPError, ValueError, KeyError, TypeError):
            return SpendPosition(False, tranche=tranche)

    def tranche_open(self, tenant_id: UUID, relationship_id: UUID, tranche: str | None) -> bool:
        """True when something can still be reserved in this tranche. Unreadable billing is closed."""
        position = self.remaining(tenant_id, relationship_id, tranche)
        return position.available and position.remaining_released_paise > 0


def default_components(step: Any) -> list[tuple[str, int]]:
    """What a proposed step costs, in components and units: a public-page read is one read, a step that calls a capability is one model call."""
    action = getattr(step, "action", None)
    if action == "OBSERVE" and getattr(step, "target", None):
        return [("observe.read", 1)]
    if getattr(step, "capability_id", None) and action in ("OBSERVE", "PROPOSE"):
        return [("model.mid", 1)]
    return []


class TrialSpendPort:
    """The SpendPort of trial_ports.py. The planner knows the relationship and the turn; the tenant and the open tranche come from the
    platform through `tenant_for` and `tranche_for` (for example `lambda rel: open_tranche(timeline_events(rel))`)."""

    def __init__(
        self,
        spend: TrialSpend,
        tenant_for: Callable[[str], UUID],
        tranche_for: Callable[[str], str | None],
        components_for: Callable[[Any], Sequence[tuple[str, int]]] = default_components,
    ) -> None:
        self._spend = spend
        self._tenant_for = tenant_for
        self._tranche_for = tranche_for
        self._components_for = components_for
        # The planner prices a step and then reserves on the same thread; the pre-flight and the component of the hold follow that price.
        self._last = threading.local()

    def estimate(self, step: Any) -> int:
        components = list(self._components_for(step))
        paise = self._spend.price(components)
        self._last.components = tuple(components)
        return paise

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> PortReservation | CapReached:
        try:
            relationship = UUID(relationship_id)
        except ValueError:
            return CapReached(0, RELATIONSHIP_INVALID)
        try:
            tenant = self._tenant_for(relationship_id)
            tranche = self._tranche_for(relationship_id)
        except Exception:
            return CapReached(0, TENANT_UNAVAILABLE)
        components = getattr(self._last, "components", ())
        if paise > 0 and (stop := self._spend.preflight(tenant, relationship, components)) is not None:
            return CapReached(0, stop)
        held = self._spend.reserve(
            tenant, relationship, turn_id, components[0][0] if components else "unattributed", paise, tranche
        )
        if held.ok:
            return PortReservation(str(held.reservation_id or ""), relationship_id, turn_id, held.paise)
        return CapReached(self.remaining(relationship_id) if held.status == REFUSED else 0, held.reason or CAP_REACHED)

    def release(self, reservation: PortReservation, actual_paise: int) -> None:
        if not reservation.reservation_id:
            return
        try:
            relationship = UUID(reservation.relationship_id)
            tenant = self._tenant_for(reservation.relationship_id)
            self._spend.release(tenant, relationship, UUID(reservation.reservation_id), max(0, int(actual_paise)))
        except Exception:
            return

    def remaining(self, relationship_id: str) -> int:
        try:
            position = self._spend.remaining(
                self._tenant_for(relationship_id), UUID(relationship_id), self._tranche_for(relationship_id)
            )
        except Exception:
            return 0
        return position.remaining_released_paise if position.available else 0

    def tranche_open(self, relationship_id: str) -> bool:
        try:
            return self._spend.tranche_open(
                self._tenant_for(relationship_id), UUID(relationship_id), self._tranche_for(relationship_id)
            )
        except Exception:
            return False


# WC236-R002: a hire's advice-only profiling draws on the per-hire setup grant, never on a trial tranche. Billing's wallet is the authority on the grant
# (credited once per relationship, 30 days): it answers SETUP_GRANT_EXHAUSTED when a hold does not fit, and that answer is a refusal, not an error.
SETUP_GRANT_RESERVE_ROUTE = "/internal/v1/relationships/{relationshipId}/setup-grant/reserve"
SETUP_GRANT_EXHAUSTED = "SETUP_GRANT_EXHAUSTED"
# No read of the grant's balance exists beyond the hold itself: the largest single hold billing accepts stands for "ask by reserving".
UNMETERED_REMAINING_PAISE = 100_000_000


class HireSetupGrantSpend(TrialSpend):
    """The service under the hire's port: the same rates, settle and release as the trial's, with the hold taken from the setup grant."""

    def reserve_setup_grant(
        self,
        tenant_id: UUID,
        relationship_id: UUID,
        turn_id: str,
        component_id: str,
        paise: int,
        agent_type: str,
        agent_version: str,
    ) -> Held:
        if not self._enabled or self._client is None:
            return Held(DISABLED, reason=DISABLED)
        if paise <= 0:
            return Held(RESERVED, paise=0)
        if not agent_type or not agent_version:
            return Held(REFUSED, reason=RELATIONSHIP_INVALID)
        key = turn_key(relationship_id, turn_id)
        body = {
            "agentType": agent_type,
            "agentVersion": agent_version,
            "componentId": component_id,
            "maximumPaise": paise,
            "invocationId": str(uuid5(key, "invocation")),
            "ownerEvidenceId": str(uuid5(key, "evidence")),
        }
        try:
            response = self._client.post_json(
                SETUP_GRANT_RESERVE_ROUTE,
                f"/internal/v1/relationships/{relationship_id}/setup-grant/reserve",
                "wbeReserveSetupGrant",
                tenant_id,
                relationship_id,
                body,
                key,
            )
            answer = response.json() if response.status_code == 200 else None
        except (httpx.HTTPError, ValueError):
            return Held(UNAVAILABLE, reason=BILLING_UNAVAILABLE, message_key=CHECKING_KEY)
        if not isinstance(answer, dict) or answer.get("status") not in (RESERVED, SETUP_GRANT_EXHAUSTED):
            return Held(UNAVAILABLE, reason=BILLING_UNAVAILABLE, message_key=CHECKING_KEY)
        if answer["status"] == SETUP_GRANT_EXHAUSTED:
            return Held(REFUSED, reason=SETUP_GRANT_EXHAUSTED)
        try:
            reservation_id = UUID(str(answer["reservationId"]))
        except (KeyError, ValueError):
            return Held(UNAVAILABLE, reason=BILLING_UNAVAILABLE, message_key=CHECKING_KEY)
        return Held(
            RESERVED,
            reservation_id=reservation_id,
            paise=int(answer.get("reservedPaise", paise)),
            replayed=bool(answer.get("replayed")),
        )


class HireSpendPort(TrialSpendPort):
    """The SpendPort of a hire's profiling turn: holds come from the setup grant and are refused beyond it. `agent_for` names the professional type and
    version the grant was opened for (from the signed mandate)."""

    def __init__(
        self,
        spend: HireSetupGrantSpend,
        tenant_for: Callable[[str], UUID],
        agent_for: Callable[[str], tuple[str, str]],
        components_for: Callable[[Any], Sequence[tuple[str, int]]] = default_components,
    ) -> None:
        super().__init__(spend, tenant_for, lambda _relationship: None, components_for)
        self._grant = spend
        self._agent_for = agent_for

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> PortReservation | CapReached:
        try:
            relationship = UUID(relationship_id)
        except ValueError:
            return CapReached(0, RELATIONSHIP_INVALID)
        try:
            tenant = self._tenant_for(relationship_id)
            agent_type, agent_version = self._agent_for(relationship_id)
        except Exception:
            return CapReached(0, TENANT_UNAVAILABLE)
        components = getattr(self._last, "components", ())
        held = self._grant.reserve_setup_grant(
            tenant,
            relationship,
            turn_id,
            components[0][0] if components else "unattributed",
            paise,
            agent_type,
            agent_version,
        )
        if held.ok:
            return PortReservation(str(held.reservation_id or ""), relationship_id, turn_id, held.paise)
        return CapReached(0, held.reason or SETUP_GRANT_EXHAUSTED)

    def remaining(self, relationship_id: str) -> int:
        return UNMETERED_REMAINING_PAISE if self._grant.enabled else 0

    def tranche_open(self, relationship_id: str) -> bool:
        return self._grant.enabled


class EngagementSpendPort:
    """One SpendPort for the planner, the reader and the composer, routing each hold by the engagement the bound turn runs under (trial tranche or hire
    setup grant). The release goes to the route of the port that made the hold."""

    def __init__(self, trial: TrialSpendPort, hire: HireSpendPort, engagement_for: Callable[[str], str]) -> None:
        self._trial, self._hire, self._engagement_for = trial, hire, engagement_for

    def _port(self, relationship_id: str) -> TrialSpendPort:
        try:
            return self._hire if self._engagement_for(relationship_id) == "HIRE" else self._trial
        except Exception:
            return self._trial

    def estimate(self, step: Any) -> int:
        return self._trial.estimate(step)

    def reserve(self, relationship_id: str, turn_id: str, paise: int) -> PortReservation | CapReached:
        port = self._port(relationship_id)
        # The pre-flight components of the step priced just now live on the trial port's thread-local; hand them to the port that holds.
        port._last.components = getattr(self._trial._last, "components", ())
        return port.reserve(relationship_id, turn_id, paise)

    def release(self, reservation: PortReservation, actual_paise: int) -> None:
        self._port(reservation.relationship_id).release(reservation, actual_paise)

    def remaining(self, relationship_id: str) -> int:
        return self._port(relationship_id).remaining(relationship_id)

    def tranche_open(self, relationship_id: str) -> bool:
        return self._port(relationship_id).tranche_open(relationship_id)
