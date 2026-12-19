# Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.10 (WC220-R065)
# Constitutional basis: C-001, C-059, C-101
"""Who confirms the payment that starts a hire, as a per-environment setting (WC220-R065).

PROVIDER is the payment provider's confirmation. SIMULATED runs the same workflow (order, capture record, conversion, activation, hire start,
funnel event) with a labelled simulated confirmation that carries its own time and a ``sim_`` payment reference, and calls no provider that
moves money. A simulated confirmation is allowed only in Demo and UAT; any other or unknown environment refuses it, so the check fails closed.
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Final

from sqlalchemy import DateTime, String, bindparam, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from wallet.entity_models import as_utc

MODE_PROVIDER: Final = "PROVIDER"
MODE_SIMULATED: Final = "SIMULATED"
SOURCE_SIMULATED: Final = "SIMULATED"
SIMULATED_PREFIX: Final = "sim_"
SIMULATION_ENVIRONMENTS: Final = frozenset({"demo", "uat"})
REFUSED_CODE: Final = "SIMULATED_CONFIRMATION_REFUSED"
_UUID = String(36).with_variant(postgresql.UUID(as_uuid=False), "postgresql")
_TS = DateTime(timezone=True)


class ConfirmationRefused(RuntimeError):
    """A simulated confirmation was asked for where it is not allowed, or its record does not exist."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


def mode_of(value: object) -> str:
    """The configured mode; anything but the two known values is refused rather than guessed."""
    if value == MODE_PROVIDER or value == MODE_SIMULATED:
        return str(value)
    raise ConfirmationRefused("PAYMENT_CONFIRMATION_MODE_UNKNOWN")


def simulation_allowed(environment: object) -> bool:
    return isinstance(environment, str) and environment.strip().lower() in SIMULATION_ENVIRONMENTS


def require_simulation_allowed(environment: object) -> None:
    if not simulation_allowed(environment):
        raise ConfirmationRefused(REFUSED_CODE)


def environment_from_environment() -> str | None:
    """The environment identity read straight from the environment, for code that holds no Settings object; unset reads as unknown."""
    value = os.environ.get("WAOOAW_ENVIRONMENT", "").strip()
    return value or None


def is_simulated_reference(payment_reference: str) -> bool:
    return payment_reference.startswith(SIMULATED_PREFIX)


def simulated_references(checkout_intent_id: uuid.UUID) -> tuple[str, str]:
    """The simulated order and payment references of one checkout; the same checkout always yields the same pair (idempotent)."""
    digest = uuid.uuid5(uuid.NAMESPACE_URL, f"waooaw:simulated-payment:{checkout_intent_id}").hex
    return f"{SIMULATED_PREFIX}order_{digest}", f"{SIMULATED_PREFIX}pay_{digest}"


@dataclass(frozen=True)
class SimulatedConfirmation:
    payment_reference: str
    order_reference: str
    amount_paise: int
    confirmed_at: datetime
    source: str = SOURCE_SIMULATED


async def record_simulated_confirmation(
    session: AsyncSession,
    *,
    checkout_intent_id: uuid.UUID,
    amount_paise: int,
    environment: object,
    now: datetime | None = None,
) -> SimulatedConfirmation:
    """Record the simulated confirmation of one checkout, once. The caller owns the transaction and commits.

    No provider is called. A replay returns the first record unchanged, so the payment reference and its time never move.
    """
    require_simulation_allowed(environment)
    order_reference, payment_reference = simulated_references(checkout_intent_id)
    moment = as_utc(now or datetime.now(tz=timezone.utc))
    await session.execute(
        text(
            "INSERT INTO simulated_payment_confirmations (payment_reference, order_reference, checkout_intent_id, amount_paise, "
            "confirmed_at, environment, recorded_at) VALUES (:payment_reference, :order_reference, :checkout_intent_id, "
            ":amount_paise, :confirmed_at, :environment, :recorded_at) ON CONFLICT (payment_reference) DO NOTHING"
        ).bindparams(
            bindparam("checkout_intent_id", str(checkout_intent_id), type_=_UUID),
            bindparam("confirmed_at", moment, type_=_TS),
            bindparam("recorded_at", moment, type_=_TS),
            payment_reference=payment_reference,
            order_reference=order_reference,
            amount_paise=amount_paise,
            environment=str(environment).strip().lower(),
        )
    )
    stored = await simulated_confirmed_at_of(session, payment_reference)
    return SimulatedConfirmation(payment_reference, order_reference, amount_paise, stored or moment)


async def simulated_confirmed_at_of(session: AsyncSession, payment_reference: str) -> datetime | None:
    row = (
        await session.execute(
            text(
                "SELECT confirmed_at FROM simulated_payment_confirmations WHERE payment_reference = :payment_reference"
            ).bindparams(payment_reference=payment_reference)
        )
    ).fetchone()
    return None if row is None or row[0] is None else as_utc(row[0])
