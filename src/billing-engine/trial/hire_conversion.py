# Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.4, §6.5, §6.10 (WC220-R033, WC220-R051, WC220-R065)
# Constitutional basis: C-001, C-059, C-101
"""The hire start and the conversion of a trial, on the payment provider's confirmation time.

Used only while the Founder switch trial_end_hire_enabled is on. Reuses the delivered trial_allocations table and the delivered
paid activation (the conversion runs in the activation's own transaction). Rules:

* a payment confirmed on or before the trial end converts the trial, active or already expired, however late the call arrives;
* a payment confirmed after the trial end is a normal hire: no trial link, no offer;
* the hire start is the provider's confirmation time; a missing time is recorded as SERVER_FALLBACK, never hidden;
* a simulated confirmation (Demo and UAT only, WC220-R065) is labelled SIMULATED with its own time, and the hire records its confirmation mode;
* the payment reference is the key of every path, so a replay returns the first answer and changes nothing.
"""

from __future__ import annotations

import math
import os
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import DateTime, String, bindparam, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.ext.asyncio import AsyncSession

from payment.confirmation_mode import (
    MODE_PROVIDER,
    MODE_SIMULATED,
    SOURCE_SIMULATED,
    ConfirmationRefused,
    environment_from_environment,
    mode_of,
    require_simulation_allowed,
)
from wallet.entity_models import as_utc

SOURCE_PROVIDER = "PROVIDER"
SOURCE_SERVER_FALLBACK = "SERVER_FALLBACK"
BASIS_EVENT_TIME = "PROVIDER_EVENT_TIME"
BASIS_PAYMENT_CREATED = "PROVIDER_PAYMENT_CREATED"
OFFER_RULE_KEY = "offer.trial_conversion_price"
OFFER_APPLIES_IF = "the payment is confirmed on or before the trial end"
INDIA = ZoneInfo("Asia/Kolkata")
_UUID = String(36).with_variant(postgresql.UUID(as_uuid=False), "postgresql")
_TS = DateTime(timezone=True)


def end_hire_enabled(settings: object) -> bool:
    """True only when the setting is exactly True, so an unset or mocked setting keeps the delivered behaviour."""
    return getattr(settings, "TRIAL_END_HIRE_ENABLED", False) is True


def end_hire_enabled_from_environment() -> bool:
    """The same setting read straight from the environment, for code that holds no Settings object."""
    return os.environ.get("TRIAL_END_HIRE_ENABLED", "").strip().lower() == "true"


def hire_start(provider_confirmed_at: datetime | None, now: datetime, mode: str = MODE_PROVIDER) -> tuple[datetime, str]:
    """The provider's confirmation time, or the server time recorded as a fallback; a simulated confirmation is labelled as one."""
    if mode == MODE_SIMULATED:
        return as_utc(provider_confirmed_at or now), SOURCE_SIMULATED
    if provider_confirmed_at is not None:
        return as_utc(provider_confirmed_at), SOURCE_PROVIDER
    return as_utc(now), SOURCE_SERVER_FALLBACK


def offer_applies(confirmed_at: datetime, trial_ends_at: datetime) -> bool:
    """FR-4 (accepted 2026-12-17): the offer applies when the payment is confirmed on or before the trial end."""
    return as_utc(confirmed_at) <= as_utc(trial_ends_at)


def offer_disclosure(started_at: datetime, trial_ends_at: datetime, confirmed_at: datetime) -> dict[str, object]:
    """The offer as data, computed with the same rule that decides the conversion; the copy is never free text."""
    return {
        "ruleKey": OFFER_RULE_KEY,
        "appliesIf": OFFER_APPLIES_IF,
        "computedFrom": {
            "startedAt": as_utc(started_at).isoformat(),
            "trialEndsAt": as_utc(trial_ends_at).isoformat(),
            "paymentConfirmedAt": as_utc(confirmed_at).isoformat(),
        },
        "applies": offer_applies(confirmed_at, trial_ends_at),
    }


def days_left(trial_ends_at: datetime, now: datetime) -> int:
    """Whole days left, rounded up, never below zero."""
    seconds = (as_utc(trial_ends_at) - as_utc(now)).total_seconds()
    return max(0, math.ceil(seconds / 86400))


def india_date(moment: datetime) -> date:
    return as_utc(moment).astimezone(INDIA).date()


@dataclass(frozen=True)
class HireConversion:
    payment_reference: str
    hire_started_at: datetime
    hire_started_at_source: str
    trial_id: uuid.UUID | None
    offer: dict[str, object] | None
    replayed: bool
    subscription_id: uuid.UUID | None = None
    confirmation_mode: str = MODE_PROVIDER
    provider_time_basis: str | None = None

    @property
    def trial_converted(self) -> bool:
        return self.trial_id is not None

    @property
    def offer_applies(self) -> bool:
        return bool(self.offer and self.offer.get("applies"))


async def provider_confirmed_at_of(session: AsyncSession, payment_reference: str) -> datetime | None:
    """The provider's own timestamp recorded with the captured payment, if it sent one."""
    row = (
        await session.execute(
            text("SELECT provider_confirmed_at FROM razorpay_captures WHERE payment_id = :payment_id").bindparams(
                payment_id=payment_reference
            )
        )
    ).fetchone()
    return None if row is None or row[0] is None else as_utc(row[0])


async def provider_time_basis_of(session: AsyncSession, payment_reference: str) -> str | None:
    """What the recorded provider time is: the webhook event time, or the payment's own created_at (never its capture time)."""
    row = (
        await session.execute(
            text("SELECT provider_time_basis FROM razorpay_captures WHERE payment_id = :payment_id").bindparams(
                payment_id=payment_reference
            )
        )
    ).fetchone()
    return None if row is None or row[0] is None else str(row[0])


async def recorded_hire_start(session: AsyncSession, payment_reference: str) -> HireConversion | None:
    row = (
        await session.execute(
            text(
                "SELECT trial_id, hire_started_at, hire_started_at_source, trial_started_at, trial_ends_at, subscription_id, "
                "confirmation_mode, provider_time_basis FROM hire_starts WHERE payment_reference = :payment_reference"
            ).bindparams(payment_reference=payment_reference)
        )
    ).fetchone()
    if row is None:
        return None
    started_at = as_utc(row[1])
    trial_id = None if row[0] is None else uuid.UUID(str(row[0]))
    offer = None if trial_id is None else offer_disclosure(as_utc(row[3]), as_utc(row[4]), started_at)
    subscription = None if row[5] is None else uuid.UUID(str(row[5]))
    return HireConversion(
        payment_reference,
        started_at,
        str(row[2]),
        trial_id,
        offer,
        True,
        subscription,
        str(row[6]),
        None if row[7] is None else str(row[7]),
    )


async def _find_trial(session: AsyncSession, customer_id: uuid.UUID, agent_type: str, trial_id: uuid.UUID | None) -> object:
    # The row lock makes two payments that name the same trial take turns, so one trial converts once.
    lock = " FOR UPDATE" if session.bind is not None and session.bind.dialect.name == "postgresql" else ""
    if trial_id is not None:
        # The validated trial, exactly: it must belong to this customer and this professional.
        query = text(  # noqa: S608 (only the fixed " FOR UPDATE" suffix is concatenated; every value is a bound parameter)
            "SELECT trial_id, started_at, expires_at, status FROM trial_allocations "
            "WHERE trial_id = :trial_id AND customer_id = :customer_id AND agent_type = :agent_type" + lock
        ).bindparams(bindparam("trial_id", type_=_UUID), bindparam("customer_id", type_=_UUID))
        parameters: dict[str, object] = {
            "trial_id": str(trial_id),
            "customer_id": str(customer_id),
            "agent_type": agent_type,
        }
    else:
        query = text(  # noqa: S608 (only the fixed " FOR UPDATE" suffix is concatenated; every value is a bound parameter)
            "SELECT trial_id, started_at, expires_at, status FROM trial_allocations "
            "WHERE customer_id = :customer_id AND agent_type = :agent_type AND status IN ('ACTIVE', 'EXPIRED') "
            "ORDER BY started_at DESC LIMIT 1" + lock
        ).bindparams(bindparam("customer_id", type_=_UUID))
        parameters = {"customer_id": str(customer_id), "agent_type": agent_type}
    return (await session.execute(query, parameters)).fetchone()


async def convert_for_payment(
    session: AsyncSession,
    *,
    customer_id: uuid.UUID,
    agent_type: str,
    payment_reference: str,
    subscription_id: uuid.UUID | None,
    confirmed_at: datetime,
    source: str,
    trial_id: uuid.UUID | None = None,
    confirmation_mode: str = MODE_PROVIDER,
    provider_time_basis: str | None = None,
    environment: str | None = None,
) -> HireConversion:
    """Record the hire start and convert the trial the payment belongs to. The caller owns the transaction and commits.

    A replay of the same payment reference returns the first answer. A trial that is not ACTIVE or EXPIRED (already converted, or
    absent) leaves a normal hire. A SIMULATED confirmation (WC220-R065) is refused unless the environment (the argument, else
    WAOOAW_ENVIRONMENT) is Demo or UAT, so an unknown environment refuses it too; it must carry the SIMULATED source and its sim_ reference.
    """
    mode = mode_of(confirmation_mode)
    if mode == MODE_SIMULATED:
        require_simulation_allowed(environment if environment is not None else environment_from_environment())
        if source != SOURCE_SIMULATED or not payment_reference.startswith("sim_"):
            raise ConfirmationRefused("SIMULATED_CONFIRMATION_NOT_LABELLED")
    elif source == SOURCE_SIMULATED:
        raise ConfirmationRefused("SIMULATED_CONFIRMATION_NOT_LABELLED")
    earlier = await recorded_hire_start(session, payment_reference)
    if earlier is not None:
        return earlier
    confirmed_at = as_utc(confirmed_at)
    trial = await _find_trial(session, customer_id, agent_type, trial_id)
    linked_trial: uuid.UUID | None = None
    offer: dict[str, object] | None = None
    started_at = ends_at = None
    if trial is not None and str(trial[3]) in {"ACTIVE", "EXPIRED"}:
        started_at, ends_at = as_utc(trial[1]), as_utc(trial[2])
        if offer_applies(confirmed_at, ends_at):
            linked_trial = uuid.UUID(str(trial[0]))
            offer = offer_disclosure(started_at, ends_at, confirmed_at)
            await session.execute(
                text(
                    "UPDATE trial_allocations SET status = 'CONVERTED', converted_at = :converted_at, "
                    "new_subscription_id = :subscription_id WHERE trial_id = :trial_id AND status IN ('ACTIVE', 'EXPIRED')"
                ).bindparams(
                    bindparam("converted_at", confirmed_at, type_=_TS),
                    bindparam("subscription_id", None if subscription_id is None else str(subscription_id), type_=_UUID),
                    bindparam("trial_id", str(linked_trial), type_=_UUID),
                )
            )
        elif str(trial[3]) == "ACTIVE":
            await session.execute(
                text(
                    "UPDATE trial_allocations SET status = 'EXPIRED' WHERE trial_id = :trial_id AND status = 'ACTIVE'"
                ).bindparams(bindparam("trial_id", str(trial[0]), type_=_UUID))
            )
    await session.execute(
        text(
            "INSERT INTO hire_starts (payment_reference, customer_id, agent_type, subscription_id, trial_id, hire_started_at, "
            "hire_started_at_source, trial_started_at, trial_ends_at, offer_applies, recorded_at, confirmation_mode, "
            "provider_time_basis) VALUES "
            "(:payment_reference, :customer_id, :agent_type, :subscription_id, :trial_id, :hire_started_at, :source, "
            ":trial_started_at, :trial_ends_at, :offer_applies, :recorded_at, :confirmation_mode, :provider_time_basis) "
            "ON CONFLICT (payment_reference) DO NOTHING"
        ).bindparams(
            bindparam("customer_id", str(customer_id), type_=_UUID),
            bindparam("subscription_id", None if subscription_id is None else str(subscription_id), type_=_UUID),
            bindparam("trial_id", None if linked_trial is None else str(linked_trial), type_=_UUID),
            bindparam("hire_started_at", confirmed_at, type_=_TS),
            bindparam("trial_started_at", started_at if linked_trial else None, type_=_TS),
            bindparam("trial_ends_at", ends_at if linked_trial else None, type_=_TS),
            bindparam("recorded_at", datetime.now(tz=timezone.utc), type_=_TS),
            payment_reference=payment_reference,
            agent_type=agent_type,
            source=source,
            offer_applies=None if offer is None else True,
            confirmation_mode=mode,
            provider_time_basis=provider_time_basis if source == SOURCE_PROVIDER else None,
        )
    )
    return HireConversion(
        payment_reference,
        confirmed_at,
        source,
        linked_trial,
        offer,
        False,
        subscription_id,
        mode,
        provider_time_basis if source == SOURCE_PROVIDER else None,
    )


async def hire_modes_for_trials(session: AsyncSession, started_from: datetime, started_to: datetime) -> list[dict[str, str]]:
    """Which confirmation mode started the hire of each trial that started in the window, so the board never mixes simulated hires into
    real ones. A hire belongs to the trial of the same customer and professional that started in the window, whether or not the hire
    linked it. No customer, payment reference or amount is returned."""
    rows = (
        await session.execute(
            text(
                "SELECT DISTINCT t.trial_id, h.confirmation_mode, t.started_at FROM hire_starts h JOIN trial_allocations t "
                "ON t.customer_id = h.customer_id AND t.agent_type = h.agent_type "
                "WHERE t.started_at >= :started_from AND t.started_at < :started_to AND h.hire_started_at >= t.started_at "
                "ORDER BY t.started_at LIMIT 5000"
            ).bindparams(
                bindparam("started_from", as_utc(started_from), type_=_TS),
                bindparam("started_to", as_utc(started_to), type_=_TS),
            )
        )
    ).fetchall()
    return [{"trialId": str(row[0]), "confirmationMode": str(row[1])} for row in rows]


async def close_trial_entitlement(session: AsyncSession, customer_id: uuid.UUID, trial_id: uuid.UUID) -> int:
    """Close the grant lot of a converted trial: its unspent, unreserved value is written off as an EXPIRE entry in the caller's transaction.

    Returns the paise written off. A replay writes nothing, and a reservation already held settles or releases against the lot as before.
    """
    from wallet.ledger import WalletLedger

    closed = await WalletLedger(session).close_lots_by_source(customer_id, "TRIAL_GRANT", f"trial:{trial_id}")
    return sum(receipt.expired_paise for receipt in closed)
