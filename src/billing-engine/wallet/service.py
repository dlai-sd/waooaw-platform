# Implements: <spec-path> §<section>
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C4-10
# constitutional_basis: C-059 (Implementation Traceability)
from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import date, datetime, timezone
from uuid import UUID

import redis.asyncio as aioredis
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config import Settings
from pricing.declarations import BILLING_PROFILE_REGISTRY_IDS
from reconciliation.authority import BillingAuthority, BillingIntegrityHaltedError
from wallet.models import (
    BucketBalance,
    BucketNotFoundError,
    BucketReservation,
    DuplicateReservationError,
    InsufficientBalanceError,
    RenewalResult,
    SubscriptionActivationResult,
)

logger = logging.getLogger(__name__)

settings: Settings = Settings()


async def _billing_profile_status(db: AsyncSession, agent_type: str) -> str | None:
    """The agent's billing-profile status (C-088), read through the registry id that authorizes its manifest type.

    The billing role's search path lists ``business`` before ``institutional``, and ``business.billing_profiles`` is the
    customers' tax profile, so the unqualified name found the wrong table on a real database.
    """
    is_postgres = db.bind is not None and db.bind.dialect.name == "postgresql"
    table = "institutional.billing_profiles" if is_postgres else "billing_profiles"
    row = (
        await db.execute(
            text(f"SELECT status FROM {table} WHERE agent_type = :agent_type LIMIT 1").bindparams(
                agent_type=BILLING_PROFILE_REGISTRY_IDS.get(agent_type, agent_type)
            )
        )
    ).fetchone()
    return None if row is None else str(row[0])


class WalletService:
    """
    One wallet, multiple bucket architecture per customer.
    Constitutional: C-091 (Thread Catalog), C-088 (Billing Profile gate).
    SLA: get_bucket_balance <=50ms p99 (Redis cache - ADR-034).
    """

    def __init__(
        self,
        db: AsyncSession,
        redis_client: aioredis.Redis,
    ) -> None:
        self._db: AsyncSession = db
        self._redis: aioredis.Redis = redis_client

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    async def _check_billing_halted(self) -> None:
        """Preserve the unchanged Production Redis authority path."""
        try:
            halted = await self._redis.get("wbe:billing_halted")
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.error("Billing halt authority unavailable", exc_info=True)
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "BILLING_AUTHORITY_UNAVAILABLE",
                    "message": "Billing authority is unavailable",
                },
            ) from exc
        if halted:
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "BILLING_INTEGRITY_HALT",
                    "message": "Billing suspended pending reconciliation audit",
                },
            )

    async def _assert_billing_writes_allowed(
        self,
        *,
        tenant_id: UUID,
        accounting_scope_id: UUID,
    ) -> None:
        environment = settings.WAOOAW_ENVIRONMENT
        if environment not in {"demo", "uat"}:
            await self._check_billing_halted()
            return
        try:
            authority = BillingAuthority(self._db, environment)
            await authority.assert_writes_allowed(
                tenant_id=tenant_id,
                accounting_scope_id=accounting_scope_id,
            )
        except asyncio.CancelledError:
            raise
        except BillingIntegrityHaltedError as exc:
            logger.error(
                "Authoritative Billing integrity state denied a consequential write",
                extra={"context": "check_billing_authority"},
            )
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "BILLING_INTEGRITY_HALT",
                    "message": "Billing suspended pending reconciliation audit",
                },
            ) from exc
        except Exception as exc:
            logger.error(
                "Billing authority lookup failed - denying consequential write",
                exc_info=True,
                extra={"context": "check_billing_authority"},
            )
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "BILLING_AUTHORITY_UNAVAILABLE",
                    "message": "Billing authority is unavailable",
                },
            ) from exc

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def get_bucket_balance(
        self,
        customer_id: UUID,
        thread_type: str,
    ) -> BucketBalance:
        """Return the balance for a specific bucket. SLA: <=50ms p99."""
        result = await self._db.execute(
            text(
                """
                SELECT wb.id, wb.balance_paise, wb.thread_type,
                       wb.employment_contract_id
                FROM wallet_buckets wb
                JOIN employment_contracts ec ON ec.id = wb.employment_contract_id
                WHERE ec.customer_id = :customer_id
                  AND wb.thread_type = :thread_type
                  AND wb.is_active = TRUE
                LIMIT 1
                """
            ).bindparams(
                customer_id=str(customer_id),
                thread_type=thread_type,
            )
        )
        row = result.fetchone()
        if row is None:
            raise BucketNotFoundError(
                f"Bucket not found: customer={customer_id} thread_type={thread_type}"
            )
        return BucketBalance(
            bucket_id=row.id,
            customer_id=customer_id,
            thread_type=row.thread_type,
            balance_paise=row.balance_paise,
        )

    async def reserve(
        self,
        customer_id: UUID,
        thread_type: str,
        amount_paise: int,
        idempotency_key: UUID,
        redis_client: aioredis.Redis | None = None,
    ) -> BucketReservation:
        """
        Reserve funds from a wallet bucket.

        Checks wbe:billing_halted before any DB write (C-004).
        Raises InsufficientBalanceError -> HTTP 402.
        Raises DuplicateReservationError -> HTTP 409.

        Args:
            customer_id: UUID of the customer.
            thread_type: Type of thread (e.g., 'DMA', 'INFERENCE').
            amount_paise: Amount to reserve in paise.
            idempotency_key: UUID for idempotent reservation tracking.
            redis_client: Optional injected Redis client; defaults to self._redis.

        Returns:
            BucketReservation with reservation details.

        Raises:
            HTTPException(503): If billing_halted flag is set in Redis.
            DuplicateReservationError: If reservation already exists for this key.
            BucketNotFoundError: If bucket does not exist.
            InsufficientBalanceError: If balance < amount_paise.
        """
        durable_authority = settings.WAOOAW_ENVIRONMENT in {"demo", "uat"}
        if not durable_authority:
            await self._check_billing_halted()

        # Idempotency: check for existing reservation with this key
        existing = await self._db.execute(
            text(
                """
                SELECT br.id, br.reserved_paise, br.bucket_id, br.created_at
                FROM bucket_reservations br
                WHERE br.idempotency_key = :idem_key
                LIMIT 1
                """
            ).bindparams(idem_key=str(idempotency_key))
        )
        existing_row = existing.fetchone()
        if existing_row is not None:
            raise DuplicateReservationError(
                f"Reservation already exists for idempotency_key={idempotency_key}"
            )

        # Fetch the bucket with balance check
        bucket_result = await self._db.execute(
            text(
                """
                SELECT wb.id, wb.balance_paise, wb.employment_contract_id
                FROM wallet_buckets wb
                JOIN employment_contracts ec ON ec.id = wb.employment_contract_id
                WHERE ec.customer_id = :customer_id
                  AND wb.thread_type = :thread_type
                  AND wb.is_active = TRUE
                LIMIT 1
                """
            ).bindparams(
                customer_id=str(customer_id),
                thread_type=thread_type,
            )
        )
        bucket_row = bucket_result.fetchone()
        if bucket_row is None:
            raise BucketNotFoundError(
                f"Bucket not found: customer={customer_id} thread_type={thread_type}"
            )

        if durable_authority:
            await self._assert_billing_writes_allowed(
                tenant_id=customer_id,
                accounting_scope_id=UUID(str(bucket_row.id)),
            )

        if bucket_row.balance_paise < amount_paise:
            raise InsufficientBalanceError(
                f"Insufficient balance: available={bucket_row.balance_paise} "
                f"requested={amount_paise}"
            )

        reservation_id: UUID = uuid.uuid4()
        now_utc: datetime = datetime.now(timezone.utc)

        # Deduct balance and insert reservation atomically
        await self._db.execute(
            text(
                """
                UPDATE wallet_buckets
                SET balance_paise = balance_paise - :amount
                WHERE id = :bucket_id
                """
            ).bindparams(amount=amount_paise, bucket_id=str(bucket_row.id))
        )

        await self._db.execute(
            text(
                """
                INSERT INTO bucket_reservations
                    (id, bucket_id, reserved_paise, idempotency_key,
                     consumed, created_at)
                VALUES
                    (:res_id, :bucket_id, :amount, :idem_key,
                     FALSE, :created_at)
                """
            ).bindparams(
                res_id=str(reservation_id),
                bucket_id=str(bucket_row.id),
                amount=amount_paise,
                idem_key=str(idempotency_key),
                created_at=now_utc,
            )
        )

        await self._db.commit()

        logger.info(
            "Reservation created: reservation_id=%s bucket_id=%s amount_paise=%s",
            reservation_id,
            bucket_row.id,
            amount_paise,
        )

        return BucketReservation(
            reservation_id=reservation_id,
            bucket_id=bucket_row.id,
            customer_id=customer_id,
            thread_type=thread_type,
            reserved_paise=amount_paise,
            idempotency_key=idempotency_key,
            created_at=now_utc,
        )

    async def release(
        self,
        reservation_id: UUID,
        consumed: bool,
    ) -> None:
        """
        Release a reservation. If consumed=False, refund the balance.
        If consumed=True, mark as consumed and record consumed_at.

        Args:
            reservation_id: UUID of the reservation to release.
            consumed: If True, mark consumed; if False, refund balance.

        Raises:
            ValueError: If reservation not found.
        """
        res_result = await self._db.execute(
            text(
                """
                SELECT br.id, br.reserved_paise, br.bucket_id, br.consumed,
                       ec.customer_id
                FROM bucket_reservations br
                JOIN wallet_buckets wb ON wb.id = br.bucket_id
                JOIN employment_contracts ec ON ec.id = wb.employment_contract_id
                WHERE br.id = :res_id
                LIMIT 1
                """
            ).bindparams(res_id=str(reservation_id))
        )
        res_row = res_result.fetchone()
        if res_row is None:
            raise ValueError(f"Reservation not found: {reservation_id}")

        await self._assert_billing_writes_allowed(
            tenant_id=UUID(str(res_row.customer_id)),
            accounting_scope_id=UUID(str(res_row.bucket_id)),
        )

        now_utc: datetime = datetime.now(timezone.utc)

        if consumed:
            await self._db.execute(
                text(
                    """
                    UPDATE bucket_reservations
                    SET consumed = TRUE, consumed_at = :now
                    WHERE id = :res_id
                    """
                ).bindparams(now=now_utc, res_id=str(reservation_id))
            )
        else:
            # Refund the balance
            await self._db.execute(
                text(
                    """
                    UPDATE wallet_buckets
                    SET balance_paise = balance_paise + :amount
                    WHERE id = :bucket_id
                    """
                ).bindparams(
                    amount=res_row.reserved_paise,
                    bucket_id=str(res_row.bucket_id),
                )
            )
            await self._db.execute(
                text(
                    """
                    DELETE FROM bucket_reservations
                    WHERE id = :res_id
                    """
                ).bindparams(res_id=str(reservation_id))
            )

        await self._db.commit()

        logger.info(
            "Reservation released: reservation_id=%s consumed=%s",
            reservation_id,
            consumed,
        )

    async def activate_subscription(
        self,
        customer_id: UUID,
        agent_type: str,
        bundle_tier: str,
        razorpay_order_id: str,
        razorpay_payment_id: str,
        commit: bool = True,
    ) -> SubscriptionActivationResult:
        """
        Activate a subscription for a customer.
        MUST check billing_profiles.status == FOUNDER_AUTHORIZED (C-088).
        MUST flip customer mode before subscription object creation.

        Args:
            customer_id: UUID of the customer.
            agent_type: Type of agent being subscribed to.
            bundle_tier: Subscription bundle tier.
            razorpay_order_id: Order ID from Razorpay.
            razorpay_payment_id: Payment ID from Razorpay.

        Returns:
            SubscriptionActivationResult with subscription details.

        Raises:
            HTTPException(403): If billing profile not founder-authorized.
        """
        existing = await self._db.execute(
            text(
                "SELECT subscription_id AS id, activated_at FROM paid_subscriptions "
                "WHERE razorpay_payment_id = :payment_id LIMIT 1"
            ).bindparams(payment_id=razorpay_payment_id)
        )
        existing_row = existing.fetchone()
        if existing_row is not None:
            return SubscriptionActivationResult(
                subscription_id=UUID(str(existing_row.id)), customer_id=customer_id,
                agent_type=agent_type, bundle_tier=bundle_tier,
                activated_at=datetime.fromisoformat(str(existing_row.activated_at).replace("Z", "+00:00")),
            )

        # Check billing profile authorization
        if await _billing_profile_status(self._db, agent_type) != "FOUNDER_AUTHORIZED":
            raise HTTPException(
                status_code=403,
                detail={
                    "code": "BILLING_PROFILE_NOT_AUTHORIZED",
                    "message": "Billing profile not founder-authorized",
                },
            )

        subscription_id: UUID = uuid.uuid4()
        now_utc: datetime = datetime.now(timezone.utc)
        is_postgres = self._db.bind is not None and self._db.bind.dialect.name == "postgresql"
        database_uuid = (lambda value: value) if is_postgres else (lambda value: str(value))

        await self._db.execute(
            text(
                """
                INSERT INTO paid_subscriptions
                    (subscription_id, organisation_id, agent_type, bundle_tier,
                     razorpay_order_id, razorpay_payment_id, activated_at)
                VALUES
                    (:sub_id, :customer_id, :agent_type, :bundle_tier,
                     :order_id, :payment_id, :activated_at)
                """
            ).bindparams(
                sub_id=database_uuid(subscription_id),
                customer_id=database_uuid(customer_id),
                agent_type=agent_type,
                bundle_tier=bundle_tier,
                order_id=razorpay_order_id,
                payment_id=razorpay_payment_id,
                activated_at=now_utc,
            )
        )

        if commit:
            await self._db.commit()

        logger.info(
            "Subscription activated: subscription_id=%s customer_id=%s agent_type=%s",
            subscription_id,
            customer_id,
            agent_type,
        )

        return SubscriptionActivationResult(
            subscription_id=subscription_id,
            customer_id=customer_id,
            agent_type=agent_type,
            bundle_tier=bundle_tier,
            activated_at=now_utc,
        )

    async def activate_zero_price_subscription(
        self,
        customer_id: UUID,
        agent_type: str,
        bundle_tier: str,
        commercial_outcome_reference: str,
        commit: bool = True,
    ) -> SubscriptionActivationResult:
        existing = (await self._db.execute(text("""
            SELECT subscription_id AS id, activated_at
            FROM paid_subscriptions
            WHERE commercial_outcome_reference = :outcome_reference
            LIMIT 1
        """).bindparams(outcome_reference=commercial_outcome_reference))).fetchone()
        if existing is not None:
            return SubscriptionActivationResult(
                subscription_id=UUID(str(existing.id)), customer_id=customer_id,
                agent_type=agent_type, bundle_tier=bundle_tier,
                activated_at=datetime.fromisoformat(str(existing.activated_at).replace("Z", "+00:00")),
            )
        if await _billing_profile_status(self._db, agent_type) != "FOUNDER_AUTHORIZED":
            raise HTTPException(status_code=403, detail={"code": "BILLING_PROFILE_NOT_AUTHORIZED"})
        subscription_id = uuid.uuid4()
        now_utc = datetime.now(timezone.utc)
        is_postgres = self._db.bind is not None and self._db.bind.dialect.name == "postgresql"
        database_uuid = (lambda value: value) if is_postgres else (lambda value: str(value))
        await self._db.execute(text("""
            INSERT INTO paid_subscriptions (
                subscription_id, organisation_id, agent_type, bundle_tier,
                commercial_outcome_kind, commercial_outcome_reference, activated_at)
            VALUES (
                :subscription_id, :customer_id, :agent_type, :bundle_tier,
                'ZERO_PRICE_SATISFIED', :outcome_reference, :activated_at)
        """).bindparams(
            subscription_id=database_uuid(subscription_id),
            customer_id=database_uuid(customer_id),
            agent_type=agent_type,
            bundle_tier=bundle_tier,
            outcome_reference=commercial_outcome_reference,
            activated_at=now_utc,
        ))
        if commit:
            await self._db.commit()
        return SubscriptionActivationResult(
            subscription_id=subscription_id, customer_id=customer_id,
            agent_type=agent_type, bundle_tier=bundle_tier, activated_at=now_utc,
        )

    async def renew(
        self,
        customer_id: UUID,
        contract_id: UUID,
        new_period_start: date,
        renewal_payment: dict[str, object] | None = None,
    ) -> RenewalResult:
        """
        Renew a subscription contract.
        MUST reject if plan price > agreed price without C-090 notice.

        Args:
            customer_id: UUID of the customer.
            contract_id: UUID of the employment contract to renew.
            new_period_start: Start date of the new renewal period.
            renewal_payment: Captured renewal payment (``tenant_id``, ``relationship_id``, ``payment_reference``,
                ``fee_paid_paise``, optional ``coupon_code``); when given, the paid
                period credits the wallet allowance lot in the same transaction (see ``_start_renewal_period``).

        Returns:
            RenewalResult with renewal details.

        Raises:
            ValueError: If contract not found.
            HTTPException(422): If plan price > agreed price.
        """
        contract_result = await self._db.execute(
            text(
                """
                SELECT ec.id, ec.agreed_price_paise, ec.plan_price_paise,
                       ec.customer_id, ec.thread_type
                FROM employment_contracts ec
                WHERE ec.id = :contract_id
                  AND ec.customer_id = :customer_id
                LIMIT 1
                """
            ).bindparams(
                contract_id=str(contract_id),
                customer_id=str(customer_id),
            )
        )
        contract_row = contract_result.fetchone()
        if contract_row is None:
            raise ValueError(
                f"Contract not found: contract_id={contract_id} customer_id={customer_id}"
            )

        if contract_row.plan_price_paise > contract_row.agreed_price_paise:
            # C-090: price increase only allowed with an acknowledged price_change_notice
            notice_result = await self._db.execute(
                text(
                    """
                    SELECT id FROM business.price_change_notices
                    WHERE employment_contract_id = :contract_id
                      AND new_price_paise = :new_price
                      AND acknowledged_at IS NOT NULL
                    LIMIT 1
                    """
                ).bindparams(
                    contract_id=str(contract_id),
                    new_price=contract_row.plan_price_paise,
                )
            )
            if notice_result.fetchone() is None:
                raise HTTPException(
                    status_code=422,
                    detail={
                        "code": "PRICE_INCREASE_WITHOUT_NOTICE",
                        "message": (
                            "Plan price exceeds agreed price — "
                            "C-090 requires an acknowledged price_change_notice before renewal"
                        ),
                    },
                )

        now_utc: datetime = datetime.now(timezone.utc)

        await self._db.execute(
            text(
                """
                UPDATE employment_contracts
                SET period_start = :period_start,
                    renewed_at = :renewed_at
                WHERE id = :contract_id
                """
            ).bindparams(
                period_start=new_period_start,
                renewed_at=now_utc,
                contract_id=str(contract_id),
            )
        )

        await self._start_renewal_period(customer_id, new_period_start, renewal_payment)

        await self._db.commit()

        logger.info(
            "Contract renewed: contract_id=%s customer_id=%s new_period_start=%s",
            contract_id,
            customer_id,
            new_period_start,
        )

        return RenewalResult(
            contract_id=contract_id,
            customer_id=customer_id,
            new_period_start=new_period_start,
            renewed_at=now_utc,
        )

    async def _start_renewal_period(
        self,
        customer_id: UUID,
        new_period_start: date,
        renewal_payment: dict[str, object] | None,
    ) -> None:
        """Credit the renewal's wallet allowance lot in the renewal's own transaction (C4-10).

        ``renewal_payment`` carries ``tenant_id``, ``relationship_id``, ``payment_reference``, ``fee_paid_paise``
        and optionally ``coupon_code``. Without it the contract-only renewal credits nothing: the wallet is
        credited only by a captured payment.
        """
        if renewal_payment is None:
            return
        # Local imports: the lifecycle module depends on the wallet ledger this module is part of.
        from markup.package_engine import SqlPackageReferenceData
        from payment.lifecycle import LifecycleService
        from wallet import mirror

        payment_reference = str(renewal_payment["payment_reference"])
        await LifecycleService(self._db, rates=SqlPackageReferenceData(self._db)).renew_paid(
            UUID(str(renewal_payment["tenant_id"])),
            UUID(str(renewal_payment["relationship_id"])),
            customer_id,
            payment_reference=payment_reference,
            fee_paid_paise=int(renewal_payment["fee_paid_paise"]),  # type: ignore[call-overload]
            evidence_id=uuid.uuid5(uuid.NAMESPACE_URL, f"waooaw:payment:{payment_reference}"),
            authority=mirror.wallet_authority(),
            coupon_code=(str(renewal_payment["coupon_code"]) if renewal_payment.get("coupon_code") else None),
        )