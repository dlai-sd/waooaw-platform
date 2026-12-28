# Implements: work-contracts/WC-134-batching-offering-and-spend-work-component.md §9.3
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C4-03
# Constitutional basis: C-059, C-088, C-089
"""WBE-owned component allowance reservation and immutable settlement.

WALLET_AUTHORITY (C4-03): LEGACY writes the allocation tables only; SHADOW additionally mirrors
every reserve, settle, release and reconcile into the Wallet in the same transaction and never
fails the customer path on a mirror error; WALLET makes the Wallet the admission authority, so the
allocation counters are written as a projection and a wallet refusal denies the call.
"""

from __future__ import annotations

import hashlib
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Literal
from uuid import UUID, uuid4

from sqlalchemy import DateTime, String, Uuid, bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from skeleton.wbe_interfaces import IOfferingAllowanceService
from wallet import metrics as wallet_metrics
from meter.top_up_funding import (
    TopUpFunding,
    TopUpFundingError,
    fund_reservation,
    has_funding,
    retry_pending,
    settle_funded,
)
from wallet.entity_models import WalletError
from wallet.ledger import WalletLedger
from wallet.mirror import WalletMirror, wallet_authority, wallet_overrun_tolerance

logger = logging.getLogger(__name__)

_UUID = String(36).with_variant(Uuid(as_uuid=False), "postgresql")


def canonical_digest(value: object) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def _setting(settings: object | None, name: str, default: object) -> object:
    if settings is None:
        from config import settings as loaded

        settings = loaded
    return getattr(settings, name, default)


def reservation_expiry_enabled(settings: object | None = None) -> bool:
    """WC-212 (ADR-066 decision 5): off by default, so the existing reserve, settle and release behave as before."""
    return _setting(settings, "DMA_RESERVATION_EXPIRY_ENABLED", False) is True


def reservation_hold_minutes(settings: object | None = None) -> int:
    value = _setting(settings, "DMA_RESERVATION_HOLD_MINUTES", 15)
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else 15


def period_cost_cap_enforced(settings: object | None = None) -> bool:
    """WC-229 P6.11 (ADR-066 Addendum 1): off by default, so reserve behaves as before until the cap rows are written by the pricing and capacity process."""
    return _setting(settings, "PERIOD_COST_CAP_ENFORCED", False) is True


def uncertain_exposure_held(settings: object | None = None) -> bool:
    """WC-229 P6.11 (ADR-066 Addendum 1 point 12): off by default (the WC-212 expiry then frees units as before). On, an expired reservation keeps its units and its
    exposure until a late settlement, authoritative settlement evidence or an authorised write-off resolves it; elapsed time never does."""
    return _setting(settings, "UNCERTAIN_EXPOSURE_HELD", False) is True


def top_up_capacity_components(settings: object | None = None) -> frozenset[str]:
    """The component ids declared as WORK_CAPACITY (comma-separated configuration `TOPUP_CAPACITY_COMPONENT_IDS`); none declared means no component qualifies."""
    raw = _setting(settings, "TOPUP_CAPACITY_COMPONENT_IDS", "")
    return frozenset(item.strip() for item in str(raw).split(",") if item.strip())


def top_up_funding_enabled(settings: object | None = None) -> bool:
    """WC-229 P6.11 (G-30): off by default. On, a reservation may be funded by a top-up lot; its earmark, reversal and recognition follow Reading B (meter/top_up_cap)."""
    return _setting(settings, "TOPUP_FUNDING_ENABLED", False) is True


@dataclass(frozen=True)
class AllowanceIdentity:
    tenant_id: UUID
    relationship_id: UUID
    agent_instance_id: UUID
    professional_type: str
    professional_version: str
    skill_id: str
    skill_version: str
    work_item_id: UUID
    invocation_id: UUID
    component_id: str
    idempotency_key: UUID
    request_digest: str
    owner_evidence_id: UUID


@dataclass(frozen=True)
class AllowanceReceipt:
    reservation_id: UUID
    state: Literal["RESERVED", "SETTLED", "RELEASED"]
    maximum_units: int
    reserved_raw_paise: int
    reserved_marked_up_paise: int
    catalogue_thread_id: str
    provider_account_id: UUID
    rate_version: str
    replayed: bool = False


class AllowanceConflict(ValueError):
    pass


class AllowanceDenied(ValueError):
    pass


class OfferingAllowanceService(IOfferingAllowanceService):
    def __init__(self, sessions: async_sessionmaker[AsyncSession], settings: object | None = None) -> None:
        self._sessions = sessions
        self._settings = settings

    async def _mirror(self, session: AsyncSession, tenant_id: UUID, reservation_id: UUID, operation: str) -> None:
        mode = wallet_authority(self._settings)
        if mode == "LEGACY":
            return
        mirror = WalletMirror(
            session,
            ledger=WalletLedger(session, overrun_tolerance_paise=wallet_overrun_tolerance(self._settings)),
        )
        if mode == "WALLET":
            try:
                await mirror.sync_reservation(tenant_id, reservation_id)
            except WalletError as error:
                raise AllowanceDenied(
                    "ALLOWANCE_EXHAUSTED" if error.code == "WALLET_INSUFFICIENT" else "ALLOWANCE_WALLET_UNAVAILABLE"
                ) from error
            return
        try:
            async with session.begin_nested():
                await mirror.sync_reservation(tenant_id, reservation_id)
        except Exception as error:  # SHADOW must never fail the customer path
            logger.warning(
                "wallet shadow mirror failed operation=%s code=%s",
                operation,
                getattr(error, "code", type(error).__name__),
            )
            wallet_metrics.count("wbe.wallet.shadow_failure", operation=operation)

    @staticmethod
    def _same(row: object, identity: AllowanceIdentity) -> bool:
        return all(
            str(getattr(row, name)) == str(value)
            for name, value in (
                ("tenant_id", identity.tenant_id),
                ("relationship_id", identity.relationship_id),
                ("agent_instance_id", identity.agent_instance_id),
                ("professional_type", identity.professional_type),
                ("professional_version", identity.professional_version),
                ("skill_id", identity.skill_id),
                ("skill_version", identity.skill_version),
                ("work_item_id", identity.work_item_id),
                ("invocation_id", identity.invocation_id),
                ("component_id", identity.component_id),
                ("request_digest", identity.request_digest),
                ("owner_evidence_id", identity.owner_evidence_id),
            )
        )

    @staticmethod
    def _receipt(row: object, replayed: bool = False) -> AllowanceReceipt:
        return AllowanceReceipt(
            reservation_id=UUID(str(row.reservation_id)),
            state=row.state,
            maximum_units=row.maximum_units,
            reserved_raw_paise=row.reserved_raw_paise,
            reserved_marked_up_paise=row.reserved_marked_up_paise,
            catalogue_thread_id=row.catalogue_thread_id,
            provider_account_id=UUID(str(row.provider_account_id)),
            rate_version=row.rate_version,
            replayed=replayed,
        )

    async def reserve(
        self, identity: AllowanceIdentity, maximum_units: int, top_up: TopUpFunding | None = None
    ) -> AllowanceReceipt:
        """`top_up` funds the reservation from a top-up lot: the lot, not the period allowance, is the authority for it, and its cap share is earmarked in this transaction.
        The caller states the lot units (no conversion is invented, G-31); the flag must be on, and the period cost cap still applies."""
        if top_up is not None and not top_up_funding_enabled(self._settings):
            raise AllowanceDenied("ALLOWANCE_TOP_UP_NOT_ENABLED")
        if top_up is not None and identity.component_id not in top_up_capacity_components(self._settings):
            # a lot funds WORK_CAPACITY only (G-31.1); a component not declared as that, or no declaration, is refused, never guessed
            raise AllowanceDenied("ALLOWANCE_TOP_UP_COMPONENT_NOT_CAPACITY")
        if maximum_units <= 0 or len(identity.request_digest) != 64:
            raise AllowanceDenied("ALLOWANCE_REQUEST_INVALID")
        async with self._sessions() as session, session.begin():
            existing = (
                (
                    await session.execute(
                        text(
                            """SELECT * FROM business.offering_component_reservations
                           WHERE tenant_id=:tenant AND relationship_id=:relationship
                             AND idempotency_key=:idempotency FOR UPDATE"""
                        ),
                        {
                            "tenant": str(identity.tenant_id),
                            "relationship": str(identity.relationship_id),
                            "idempotency": str(identity.idempotency_key),
                        },
                    )
                )
                .mappings()
                .one_or_none()
            )
            if existing is not None:
                if not self._same(existing, identity) or existing.maximum_units != maximum_units:
                    raise AllowanceConflict("ALLOWANCE_IDEMPOTENCY_CONFLICT")
                await self._mirror(session, identity.tenant_id, UUID(str(existing.reservation_id)), "reserve")
                return self._receipt(existing, True)

            now = datetime.now(timezone.utc)
            resolved = (
                (
                    await session.execute(
                        text(
                            """
                        SELECT a.*, allocation.allocation_id, allocation.granted_units,
                               allocation.reserved_units, allocation.settled_units,
                               allocation.admission_fenced, tc.thread_id,
                               tc.provider_account_id, tc.raw_cost_inr_paise,
                               tc.marked_up_cost_paise, tc.updated_at,
                               trial_units.units_granted AS trial_units_granted,
                               trial_units.units_consumed AS trial_units_consumed
                        FROM business.relationship_commercial_authorities a
                        JOIN business.offering_component_allocations allocation
                          ON allocation.tenant_id=a.tenant_id
                         AND allocation.relationship_id=a.relationship_id
                         AND allocation.component_id=:component
                         AND :now >= allocation.period_start AND :now < allocation.period_end
                        JOIN institutional.thread_catalog tc
                          ON tc.thread_id=allocation.component_id
                        JOIN institutional.provider_accounts pa
                          ON pa.id=tc.provider_account_id AND pa.is_active=TRUE
                        LEFT JOIN institutional.bundle_profiles bundle
                          ON bundle.id=a.bundle_profile_id
                        LEFT JOIN business.trial_allocations trial ON trial.trial_id=a.trial_id
                        LEFT JOIN business.trial_free_unit_ledger trial_units
                          ON trial_units.trial_id=a.trial_id
                         AND trial_units.thread_type=allocation.component_id
                        WHERE a.tenant_id=:tenant AND a.relationship_id=:relationship
                          AND a.active=TRUE AND :now >= a.valid_from
                          AND (a.valid_until IS NULL OR :now < a.valid_until)
                          AND a.professional_type=:professional_type
                          AND a.professional_version=:professional_version
                          AND tc.status='ACTIVE' AND tc.founder_authorized_at IS NOT NULL
                          AND (
                            (a.authority_kind='ACCEPTED_OFFERING'
                              AND bundle.id IS NOT NULL AND bundle.is_active=TRUE
                              AND bundle.founder_authorized_at IS NOT NULL
                              AND bundle.agent_type=a.professional_type)
                            OR
                            (a.authority_kind='TRIAL' AND trial.status='ACTIVE'
                              AND trial.customer_id=a.customer_id
                              AND trial.agent_type=a.professional_type
                              AND trial.agent_version=a.professional_version
                              AND :now >= trial.started_at AND :now < trial.expires_at
                              AND trial_units.trial_id IS NOT NULL)
                          )
                        FOR UPDATE OF allocation
                        """
                        ),
                        {
                            "tenant": str(identity.tenant_id),
                            "relationship": str(identity.relationship_id),
                            "component": identity.component_id,
                            "professional_type": identity.professional_type,
                            "professional_version": identity.professional_version,
                            "now": now,
                        },
                    )
                )
                .mappings()
                .one_or_none()
            )
            if resolved is None:
                raise AllowanceDenied("ALLOWANCE_AUTHORITY_UNAVAILABLE")
            if resolved.admission_fenced:
                raise AllowanceDenied("ALLOWANCE_ADMISSION_FENCED")
            available = resolved.granted_units - resolved.reserved_units - resolved.settled_units
            if resolved.trial_id is not None:
                trial_units = (
                    (
                        await session.execute(
                            text(
                                """SELECT units_granted,units_consumed
                               FROM business.trial_free_unit_ledger
                               WHERE trial_id=:trial AND thread_type=:component
                               FOR UPDATE"""
                            ),
                            {
                                "trial": str(resolved.trial_id),
                                "component": identity.component_id,
                            },
                        )
                    )
                    .mappings()
                    .one()
                )
                available = min(
                    available,
                    trial_units.units_granted - trial_units.units_consumed - resolved.reserved_units,
                )
            if maximum_units > available and top_up is None and wallet_authority(self._settings) != "WALLET":
                raise AllowanceDenied("ALLOWANCE_EXHAUSTED")
            if period_cost_cap_enforced(self._settings):
                await self._enforce_period_cost_cap(session, identity, now, maximum_units * resolved.raw_cost_inr_paise)

            reservation_id = uuid4()
            expires_at = (
                now + timedelta(minutes=reservation_hold_minutes(self._settings))
                if reservation_expiry_enabled(self._settings)
                else None
            )
            raw = maximum_units * resolved.raw_cost_inr_paise
            marked = maximum_units * resolved.marked_up_cost_paise
            rate_version = hashlib.sha256(
                f"{resolved.thread_id}:{resolved.provider_account_id}:"
                f"{resolved.raw_cost_inr_paise}:{resolved.marked_up_cost_paise}:"
                f"{resolved.updated_at.isoformat()}".encode()
            ).hexdigest()
            await session.execute(
                text(
                    """
                    INSERT INTO business.offering_component_reservations
                    (reservation_id,allocation_id,tenant_id,customer_id,relationship_id,
                     accepted_contract_id,contract_version,bundle_profile_id,trial_id,
                     agent_instance_id,professional_type,professional_version,skill_id,
                     skill_version,work_item_id,invocation_id,component_id,idempotency_key,
                     request_digest,owner_evidence_id,catalogue_thread_id,provider_account_id,
                     rate_version,raw_unit_cost_paise,marked_up_unit_cost_paise,maximum_units,
                     reserved_raw_paise,reserved_marked_up_paise,state,reserved_at"""
                    + (",expires_at" if expires_at is not None else "")
                    + """)
                    VALUES
                    (:reservation,:allocation,:tenant,:customer,:relationship,
                     :contract,:contract_version,:bundle,:trial,:agent,:professional_type,
                     :professional_version,:skill,:skill_version,:work_item,:invocation,
                     :component,:idempotency,:request_digest,:evidence,:component,:provider,
                     :rate_version,:raw_unit,:marked_unit,:maximum,:raw,:marked,'RESERVED',:now"""
                    + (",:expires" if expires_at is not None else "")
                    + ")"
                ),
                {
                    "expires": expires_at,
                    "reservation": str(reservation_id),
                    "allocation": str(resolved.allocation_id),
                    "tenant": str(identity.tenant_id),
                    "customer": str(resolved.customer_id),
                    "relationship": str(identity.relationship_id),
                    "contract": str(resolved.accepted_contract_id) if resolved.accepted_contract_id else None,
                    "contract_version": resolved.contract_version,
                    "bundle": str(resolved.bundle_profile_id) if resolved.bundle_profile_id else None,
                    "trial": str(resolved.trial_id) if resolved.trial_id else None,
                    "agent": str(identity.agent_instance_id),
                    "professional_type": identity.professional_type,
                    "professional_version": identity.professional_version,
                    "skill": identity.skill_id,
                    "skill_version": identity.skill_version,
                    "work_item": str(identity.work_item_id),
                    "invocation": str(identity.invocation_id),
                    "component": identity.component_id,
                    "idempotency": str(identity.idempotency_key),
                    "request_digest": identity.request_digest,
                    "evidence": str(identity.owner_evidence_id),
                    "provider": str(resolved.provider_account_id),
                    "rate_version": rate_version,
                    "raw_unit": resolved.raw_cost_inr_paise,
                    "marked_unit": resolved.marked_up_cost_paise,
                    "maximum": maximum_units,
                    "raw": raw,
                    "marked": marked,
                    "now": now,
                },
            )
            await session.execute(
                text(
                    """UPDATE business.offering_component_allocations
                       SET reserved_units=reserved_units+:units WHERE allocation_id=:allocation"""
                ),
                {"units": maximum_units, "allocation": str(resolved.allocation_id)},
            )
            if top_up is not None:
                try:
                    await fund_reservation(
                        session, identity.tenant_id, identity.relationship_id, reservation_id, top_up, maximum_units, now
                    )
                except TopUpFundingError as refused:
                    raise AllowanceDenied(refused.code) from refused
            await self._mirror(session, identity.tenant_id, reservation_id, "reserve")
            return AllowanceReceipt(
                reservation_id,
                "RESERVED",
                maximum_units,
                raw,
                marked,
                identity.component_id,
                UUID(str(resolved.provider_account_id)),
                rate_version,
            )

    async def _enforce_period_cost_cap(
        self, session: AsyncSession, identity: AllowanceIdentity, now: datetime, ceiling_paise: int
    ) -> None:
        """Refuse a reservation whose unit-cost ceiling would take the relationship's period exposure above its cap. Decided under one advisory lock per
        relationship and period, so concurrent reservations of different components cannot each pass on a stale total. Exposure is the actual of a settled
        reservation, the unresolved maximum of a reserved one, and, for an expired reservation, the unresolved maximum until a late settlement records the actual
        or an authorised write-off resolves it (an expiry releases nothing by itself; ADR-066 Addendum 1 point 12). The cap is the sum of the period's append-only
        cap entries; a period with no entries has no cap and is refused, never unlimited."""
        cap_sql = text(
            """SELECT period_start, period_end, SUM(cap_increment_paise) AS cap_paise
               FROM business.relationship_period_cost_cap_entries
               WHERE tenant_id=:tenant AND relationship_id=:relationship AND :now >= period_start AND :now < period_end
               GROUP BY period_start, period_end ORDER BY period_start DESC LIMIT 1"""
        )
        cap_parameters = {"tenant": str(identity.tenant_id), "relationship": str(identity.relationship_id), "now": now}
        cap = (await session.execute(cap_sql, cap_parameters)).mappings().one_or_none()
        if cap is None:
            raise AllowanceDenied("ALLOWANCE_PERIOD_CAP_UNSET")
        await session.execute(
            text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": f"period-cost-cap:{identity.tenant_id}:{identity.relationship_id}:{cap.period_start.isoformat()}"},
        )
        # read again under the lock: the decision uses the cap as it stands now, not as it stood before the wait
        cap = (await session.execute(cap_sql, cap_parameters)).mappings().one()
        from meter.period_cost_cap import period_exposure_paise

        exposure = await period_exposure_paise(
            session, identity.tenant_id, identity.relationship_id, cap.period_start, cap.period_end
        )
        if int(exposure) + ceiling_paise > int(cap.cap_paise):
            raise AllowanceDenied("ALLOWANCE_PERIOD_COST_CAP")

    async def settle(
        self,
        identity: AllowanceIdentity,
        reservation_id: UUID,
        actual_units: int,
        settlement_evidence_id: UUID,
    ) -> AllowanceReceipt:
        """A reservation funded by a top-up lot consumes the lot's units equal to the actual units settled (identical weighted WORK_CAPACITY units, G-31.1)."""
        if actual_units < 0:
            raise AllowanceConflict("ALLOWANCE_USAGE_INVALID")
        async with self._sessions() as session, session.begin():
            row = await self._locked(session, identity, reservation_id)
            raw = actual_units * row.raw_unit_cost_paise
            marked = actual_units * row.marked_up_unit_cost_paise
            if row.state == "EXPIRED":
                # The hold freed itself; the handler estimates again and never runs on an old hold (ADR-066 decision 5).
                raise AllowanceDenied("ESTIMATE_EXPIRED")
            if row.state != "RESERVED":
                if (
                    row.state != "SETTLED"
                    or row.actual_units != actual_units
                    or str(row.settlement_evidence_id) != str(settlement_evidence_id)
                ):
                    raise AllowanceConflict("ALLOWANCE_SETTLEMENT_CONFLICT")
                await self._mirror(session, identity.tenant_id, reservation_id, "settle")
                return self._receipt(row, True)
            now = datetime.now(timezone.utc)
            await session.execute(
                text(
                    """INSERT INTO institutional.platform_cost_ledger
                       (id,provider_account_id,thread_type,customer_id,tenant_id,relationship_id,
                        agent_instance_id,skill_id,skill_version,work_item_id,invocation_id,
                        raw_cost_inr_paise,marked_up_cost_inr_paise,billing_period_start,
                        recorded_at,component_id,offering_reservation_id)
                       VALUES (:id,:provider,:thread_type,:customer,:tenant,:relationship,:agent,
                        :skill,:skill_version,:work_item,:invocation,:raw,:marked,:period,:now,
                        :component,:reservation)"""
                ),
                {
                    "id": str(uuid4()),
                    "provider": str(row.provider_account_id),
                    # thread_type is VARCHAR and component_id is TEXT: one bind used for both is an ambiguous parameter type to asyncpg, so each has its own
                    "thread_type": row.component_id,
                    "component": row.component_id,
                    "customer": str(row.customer_id),
                    "tenant": str(row.tenant_id),
                    "relationship": str(row.relationship_id),
                    "agent": str(row.agent_instance_id),
                    "skill": row.skill_id,
                    "skill_version": row.skill_version,
                    "work_item": str(row.work_item_id),
                    "invocation": str(row.invocation_id),
                    "raw": raw,
                    "marked": marked,
                    "period": now.date().replace(day=1),
                    "now": now,
                    "reservation": str(reservation_id),
                },
            )
            await session.execute(
                text(
                    """UPDATE business.offering_component_reservations
                       SET state='SETTLED',actual_units=:actual,actual_raw_paise=:raw,
                           actual_marked_up_paise=:marked,settled_at=:now,
                           settlement_evidence_id=:evidence
                       WHERE reservation_id=:reservation"""
                ),
                {
                    "actual": actual_units,
                    "raw": raw,
                    "marked": marked,
                    "now": now,
                    "evidence": str(settlement_evidence_id),
                    "reservation": str(reservation_id),
                },
            )
            await session.execute(
                text(
                    """UPDATE business.offering_component_allocations
                       SET reserved_units=reserved_units-:maximum,
                           settled_units=settled_units+:actual,
                           admission_fenced=admission_fenced OR :actual > :maximum
                       WHERE allocation_id=:allocation"""
                ),
                {
                    "maximum": row.maximum_units,
                    "actual": actual_units,
                    "allocation": str(row.allocation_id),
                },
            )
            if row.trial_id is not None:
                await session.execute(
                    text(
                        """UPDATE business.trial_free_unit_ledger
                           SET units_consumed=units_consumed+:actual,updated_at=:now
                           WHERE trial_id=:trial AND thread_type=:component"""
                    ),
                    {
                        "actual": actual_units,
                        "now": now,
                        "trial": str(row.trial_id),
                        "component": row.component_id,
                    },
                )
            if top_up_funding_enabled(self._settings):
                try:
                    await settle_funded(session, reservation_id, f"settle:{settlement_evidence_id}", actual_units, now)
                except TopUpFundingError as refused:
                    raise AllowanceDenied(refused.code) from refused
            if top_up_funding_enabled(self._settings):
                await retry_pending(session, identity.tenant_id, identity.relationship_id)
            await self._mirror(session, identity.tenant_id, reservation_id, "settle")
            return AllowanceReceipt(
                reservation_id,
                "SETTLED",
                row.maximum_units,
                row.reserved_raw_paise,
                row.reserved_marked_up_paise,
                row.catalogue_thread_id,
                UUID(str(row.provider_account_id)),
                row.rate_version,
            )

    async def record_late_settlement(
        self,
        identity: AllowanceIdentity,
        reservation_id: UUID,
        actual_units: int,
        settlement_evidence_id: UUID,
    ) -> bool:
        """A provider call ran after its hold expired: the cost is the platform's, never the customer's (ADR-066 decision 5).

        The customer's allocation counters are not touched; the allocation is fenced so no new spend is admitted until the
        discrepancy is reconciled. Idempotent: a second record of the same reservation changes nothing and returns False.
        """
        if actual_units < 0:
            raise AllowanceConflict("ALLOWANCE_USAGE_INVALID")
        async with self._sessions() as session, session.begin():
            row = await self._locked(session, identity, reservation_id)
            if row.state != "EXPIRED":
                raise AllowanceConflict("ALLOWANCE_LATE_SETTLEMENT_NOT_EXPIRED")
            inserted = await session.execute(
                text(
                    """INSERT INTO business.offering_late_settlements
                       (late_settlement_id,reservation_id,tenant_id,relationship_id,component_id,
                        actual_units,actual_raw_paise,settlement_evidence_id,recorded_at)
                       VALUES (:id,:reservation,:tenant,:relationship,:component,:units,:raw,:evidence,:now)
                       ON CONFLICT (reservation_id) DO NOTHING"""
                ),
                {
                    "id": str(uuid4()),
                    "reservation": str(reservation_id),
                    "tenant": str(row.tenant_id),
                    "relationship": str(row.relationship_id),
                    "component": row.component_id,
                    "units": actual_units,
                    "raw": actual_units * row.raw_unit_cost_paise,
                    "evidence": str(settlement_evidence_id),
                    "now": datetime.now(timezone.utc),
                },
            )
            if inserted.rowcount:
                await session.execute(
                    text(
                        "UPDATE business.offering_component_allocations SET admission_fenced=TRUE WHERE allocation_id=:allocation"
                    ),
                    {"allocation": str(row.allocation_id)},
                )
                await self._resolve(session, row, "SETTLEMENT_EVIDENCE", "LATE_SETTLEMENT", str(settlement_evidence_id))
                if top_up_funding_enabled(self._settings):
                    await retry_pending(session, row.tenant_id, row.relationship_id)
            return bool(inserted.rowcount)

    async def resolve_exposure(
        self,
        identity: AllowanceIdentity,
        reservation_id: UUID,
        authorised_by: str,
        authority_ref: str,
    ) -> bool:
        """An authorised write-off of the exposure of an expired reservation whose outcome was never established (ADR-066 Addendum 1 point 12). The only other
        ways exposure leaves an expired reservation are a late settlement and authoritative settlement evidence; elapsed time never does. The authority reference
        names the Founder instrument or decision that permits it; without both fields nothing is written. Idempotent: a second call returns False."""
        if not authorised_by.strip() or not authority_ref.strip():
            raise AllowanceDenied("ALLOWANCE_WRITE_OFF_AUTHORITY_REQUIRED")
        async with self._sessions() as session, session.begin():
            row = await self._locked(session, identity, reservation_id)
            if row.state != "EXPIRED":
                raise AllowanceConflict("ALLOWANCE_WRITE_OFF_NOT_EXPIRED")
            if (
                await session.execute(
                    text("SELECT 1 FROM business.offering_late_settlements WHERE reservation_id=:reservation"),
                    {"reservation": str(reservation_id)},
                )
            ).first() is not None:
                raise AllowanceConflict("ALLOWANCE_WRITE_OFF_ALREADY_SETTLED")
            resolved = await self._resolve(
                session, row, "AUTHORISED_WRITE_OFF", authorised_by.strip()[:128], authority_ref.strip()[:256]
            )
            if top_up_funding_enabled(self._settings):
                await retry_pending(session, row.tenant_id, row.relationship_id)
            return resolved

    @staticmethod
    async def _resolve(session: AsyncSession, row: Any, kind: str, authorised_by: str, authority_ref: str) -> bool:
        """Resolve the exposure of an expired reservation once (the resolution row is the once-only marker). Only if the reservation's units were held at expiry
        (an `offering_held_units` row) are they restored to the customer's allocation, once, on this first resolution (Founder decision WD-52). Restoring units
        never touches exposure: the actual cost of a late settlement stays against the platform and inside the period cost cap. A reservation that was not held
        (settled, chargeable work, or expired before holding was on) restores nothing."""
        inserted = await session.execute(
            text(
                """INSERT INTO business.offering_exposure_resolutions
                   (reservation_id,tenant_id,relationship_id,kind,authorised_by,authority_ref,recorded_at)
                   VALUES (:reservation,:tenant,:relationship,:kind,:by,:ref,:now)
                   ON CONFLICT (reservation_id) DO NOTHING"""
            ),
            {
                "reservation": str(row.reservation_id),
                "tenant": str(row.tenant_id),
                "relationship": str(row.relationship_id),
                "kind": kind,
                "by": authorised_by,
                "ref": authority_ref,
                "now": datetime.now(timezone.utc),
            },
        )
        if not inserted.rowcount:
            return False
        await session.execute(
            text(
                """UPDATE business.offering_component_allocations a
                   SET reserved_units = a.reserved_units - h.units
                   FROM business.offering_held_units h
                   WHERE h.reservation_id=:reservation AND a.allocation_id=h.allocation_id"""
            ),
            {"reservation": str(row.reservation_id)},
        )
        return True

    async def release(
        self,
        identity: AllowanceIdentity,
        reservation_id: UUID,
        non_dispatch_evidence_id: UUID,
    ) -> AllowanceReceipt:
        async with self._sessions() as session, session.begin():
            row = await self._locked(session, identity, reservation_id)
            if row.state != "RESERVED":
                if row.state != "RELEASED" or str(row.non_dispatch_evidence_id) != str(non_dispatch_evidence_id):
                    raise AllowanceConflict("ALLOWANCE_RELEASE_CONFLICT")
                await self._mirror(session, identity.tenant_id, reservation_id, "release")
                return self._receipt(row, True)
            now = datetime.now(timezone.utc)
            await session.execute(
                text(
                    """UPDATE business.offering_component_reservations
                       SET state='RELEASED',actual_units=0,actual_raw_paise=0,
                           actual_marked_up_paise=0,settled_at=:now,
                           non_dispatch_evidence_id=:evidence
                       WHERE reservation_id=:reservation"""
                ),
                {"now": now, "evidence": str(non_dispatch_evidence_id), "reservation": str(reservation_id)},
            )
            await session.execute(
                text(
                    """UPDATE business.offering_component_allocations
                       SET reserved_units=reserved_units-:maximum
                       WHERE allocation_id=:allocation"""
                ),
                {"maximum": row.maximum_units, "allocation": str(row.allocation_id)},
            )
            if top_up_funding_enabled(self._settings):
                await settle_funded(session, reservation_id, f"release:{non_dispatch_evidence_id}", 0, now)
                await retry_pending(session, identity.tenant_id, identity.relationship_id)
            await self._mirror(session, identity.tenant_id, reservation_id, "release")
            return AllowanceReceipt(
                reservation_id,
                "RELEASED",
                row.maximum_units,
                row.reserved_raw_paise,
                row.reserved_marked_up_paise,
                row.catalogue_thread_id,
                UUID(str(row.provider_account_id)),
                row.rate_version,
            )

    async def reconcile(self, identity: AllowanceIdentity) -> AllowanceReceipt | None:
        async with self._sessions() as session:
            row = (
                (
                    await session.execute(
                        text(
                            """SELECT * FROM business.offering_component_reservations
                           WHERE tenant_id=:tenant AND relationship_id=:relationship
                             AND idempotency_key=:idempotency"""
                        ),
                        {
                            "tenant": str(identity.tenant_id),
                            "relationship": str(identity.relationship_id),
                            "idempotency": str(identity.idempotency_key),
                        },
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                return None
            if not self._same(row, identity):
                raise AllowanceConflict("ALLOWANCE_IDEMPOTENCY_CONFLICT")
            if wallet_authority(self._settings) != "LEGACY":
                # Reconcile repairs a dropped mirror write, then commits it with its own transaction.
                await self._mirror(session, identity.tenant_id, UUID(str(row.reservation_id)), "reconcile")
                await session.commit()
            return self._receipt(row, True)

    async def _locked(self, session: AsyncSession, identity: AllowanceIdentity, reservation_id: UUID) -> object:
        row = (
            (
                await session.execute(
                    text(
                        """SELECT * FROM business.offering_component_reservations
                       WHERE reservation_id=:reservation FOR UPDATE"""
                    ),
                    {"reservation": str(reservation_id)},
                )
            )
            .mappings()
            .one_or_none()
        )
        if row is None or not self._same(row, identity):
            raise AllowanceDenied("ALLOWANCE_RESERVATION_NOT_FOUND")
        return row
