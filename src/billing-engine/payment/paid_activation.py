# Implements: work-contracts/WC-059-goal005-ae01-contract-payment-activation.md §WC059-06
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C4-10
# Implements: work-contracts/WC-136-common-agent-workbench-spend-accounts-and-pricing-engine.md C5-07
# constitutional_basis: C-002, C-023, C-059, C-088
# Constitutional basis: C-059, C-038, C-088
# Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md §6.10 (WC220-R065)
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from markup.package_engine import SqlPackageReferenceData
from payment.confirmation_mode import (
    MODE_PROVIDER,
    MODE_SIMULATED,
    ConfirmationRefused,
    environment_from_environment,
    is_simulated_reference,
    require_simulation_allowed,
    simulated_confirmed_at_of,
)
from payment.lifecycle import credit_paid_period
from payment.models import PaidActivationRequest, PaidActivationResult
from payment.package_pin import pin_hire_package
from trial.hire_conversion import (
    close_trial_entitlement,
    convert_for_payment,
    end_hire_enabled_from_environment,
    hire_start,
    provider_confirmed_at_of,
    provider_time_basis_of,
)
from wallet import mirror
from wallet.service import WalletService


class PaidActivationService:
    def __init__(self, db: AsyncSession, wallet: WalletService) -> None:
        self._db = db
        self._wallet = wallet

    async def activate(self, request: PaidActivationRequest) -> PaidActivationResult:
        is_postgres = self._db.bind is not None and self._db.bind.dialect.name == "postgresql"
        lock = " FOR UPDATE" if is_postgres else ""
        database_uuid = (lambda value: value) if is_postgres else (lambda value: str(value))
        row = (
            await self._db.execute(
                text(
                    "SELECT razorpay_order_id, customer_id, status, tenant_id, relationship_id, accepted_contract_id, contract_version, "
                    "contract_acceptance_id, payment_evidence_id, agent_type, bundle_tier, "
                    "activation_intent_id, activation_correlation_id, outcome_subscription_id "
                    "FROM payment_intents WHERE razorpay_payment_id = :payment_reference" + lock
                ).bindparams(payment_reference=request.payment_reference)
            )
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail={"code": "PAYMENT_CAPTURE_NOT_FOUND"})
        supplied = (
            str(request.tenant_id),
            str(request.relationship_id),
            str(request.accepted_contract_id),
            request.contract_version,
            str(request.contract_acceptance_id),
            str(request.payment_evidence_id),
        )
        stored = (
            str(row.tenant_id),
            str(row.relationship_id),
            str(row.accepted_contract_id),
            row.contract_version,
            str(row.contract_acceptance_id),
            str(row.payment_evidence_id),
        )
        if stored != supplied:
            raise HTTPException(status_code=409, detail={"code": "ACTIVATION_MATERIAL_CONFLICT"})
        if row.status == "ACTIVATED":
            if (str(row.activation_intent_id), str(row.activation_correlation_id)) != (
                str(request.activation_intent_id),
                str(request.correlation_id),
            ):
                raise HTTPException(status_code=409, detail={"code": "ACTIVATION_REPLAY_CONFLICT"})
            return PaidActivationResult(subscription_id=UUID(str(row.outcome_subscription_id)))
        if row.status not in {"CAPTURED", "FAILED_RETRYABLE"}:
            raise HTTPException(status_code=409, detail={"code": "PAYMENT_NOT_ACTIVATION_ELIGIBLE"})
        # WC-220 R065: a simulated confirmation is activated only where it is allowed and only from its own record, before anything changes.
        simulated = is_simulated_reference(request.payment_reference)
        simulated_at: datetime | None = None
        if simulated:
            try:
                require_simulation_allowed(environment_from_environment())
            except ConfirmationRefused as refusal:
                raise HTTPException(status_code=403, detail={"code": refusal.code}) from None
            simulated_at = await simulated_confirmed_at_of(self._db, request.payment_reference)
            if simulated_at is None:
                raise HTTPException(status_code=409, detail={"code": "SIMULATED_CONFIRMATION_NOT_FOUND"})

        # The row lock holds the capture until the commit below, so no interim status is ever visible; the column
        # (VARCHAR(20)) could not hold one, and 'ACTIVATION_IN_PROGRESS' made every paid activation fail on real tables.
        await self._db.execute(
            text(
                "UPDATE payment_intents SET activation_intent_id = :intent_id, activation_correlation_id = :correlation_id "
                "WHERE razorpay_payment_id = :payment_reference"
            ).bindparams(
                intent_id=database_uuid(request.activation_intent_id),
                correlation_id=database_uuid(request.correlation_id),
                payment_reference=request.payment_reference,
            )
        )
        # Billing files subscriptions and trials under the customer organisation, whose id is the tenant id; the row's
        # customer is the person who paid, which is a different id and not an organisation.
        organisation_id = UUID(str(row.tenant_id))
        try:
            outcome = await self._wallet.activate_subscription(
                customer_id=organisation_id,
                agent_type=row.agent_type,
                bundle_tier=row.bundle_tier,
                razorpay_order_id=row.razorpay_order_id,
                razorpay_payment_id=request.payment_reference,
                commit=False,
            )
            now = datetime.now(timezone.utc)
            database_time = now if is_postgres else now.isoformat()
            if end_hire_enabled_from_environment() or simulated:
                # WC-220 R033, R051: the hire starts when the provider confirmed the payment, a payment confirmed on or before
                # the trial end converts the trial even when it has already expired, and a later one is a normal hire. A simulated
                # confirmation always takes this path (R065), so every simulated hire carries its record and the board can tell it apart.
                provider_time = None if simulated else await provider_confirmed_at_of(self._db, request.payment_reference)
                mode = MODE_SIMULATED if simulated else MODE_PROVIDER
                confirmed_at, source = hire_start(simulated_at if simulated else provider_time, now, mode)
                conversion = await convert_for_payment(
                    self._db,
                    customer_id=organisation_id,
                    agent_type=row.agent_type,
                    payment_reference=request.payment_reference,
                    subscription_id=outcome.subscription_id,
                    confirmed_at=confirmed_at,
                    source=source,
                    trial_id=request.from_trial_id,
                    confirmation_mode=mode,
                    provider_time_basis=(
                        None
                        if simulated or provider_time is None
                        else await provider_time_basis_of(self._db, request.payment_reference)
                    ),
                )
                if conversion.trial_id is not None and mirror.wallet_authority() != "LEGACY":
                    # The trial is closed in the same transaction: its unspent grant stops being spendable and the hire's own lot is the one allowance.
                    await close_trial_entitlement(self._db, organisation_id, conversion.trial_id)
            else:
                # Only the professional's own trial (the validated one when BP names it) is converted by this payment.
                legacy = (
                    "UPDATE trial_allocations SET status = 'CONVERTED', converted_at = :now, "
                    "new_subscription_id = :subscription_id WHERE customer_id = :customer_id AND status = 'ACTIVE' "
                    "AND agent_type = :agent_type"
                )
                parameters = {
                    "now": database_time,
                    "subscription_id": database_uuid(outcome.subscription_id),
                    "customer_id": database_uuid(organisation_id),
                    "agent_type": row.agent_type,
                }
                if request.from_trial_id is not None:
                    legacy += " AND trial_id = :trial_id"
                    parameters["trial_id"] = database_uuid(request.from_trial_id)
                await self._db.execute(text(legacy).bindparams(**parameters))
            await self._db.execute(
                text(
                    "UPDATE payment_intents SET status = 'ACTIVATED', activated_at = :now, "
                    "outcome_subscription_id = :subscription_id WHERE razorpay_payment_id = :payment_reference"
                ).bindparams(
                    now=database_time,
                    subscription_id=database_uuid(outcome.subscription_id),
                    payment_reference=request.payment_reference,
                )
            )
            authority = mirror.wallet_authority()
            if authority != "LEGACY":
                await pin_hire_package(
                    self._db,
                    tenant_id=organisation_id,
                    relationship_id=UUID(str(row.relationship_id)),
                    contract_id=UUID(str(row.accepted_contract_id)),
                    contract_version=int(row.contract_version),
                    evidence_id=request.payment_evidence_id,
                    agent_type=row.agent_type,
                    bundle_tier=row.bundle_tier,
                    now=now,
                )
            await credit_paid_period(
                self._db,
                rates=SqlPackageReferenceData(self._db),
                tenant_id=UUID(str(row.tenant_id)),
                relationship_id=UUID(str(row.relationship_id)),
                customer_id=UUID(str(row.customer_id)),
                period_start=now,
                evidence_id=request.payment_evidence_id,
                authority=authority,
                coupon_code=await self._checkout_coupon(request.payment_reference) if authority != "LEGACY" else None,
            )
            await self._db.commit()
            return PaidActivationResult(subscription_id=outcome.subscription_id)
        except Exception:
            await self._db.rollback()
            await self._db.execute(
                text(
                    "UPDATE payment_intents SET status = 'FAILED_RETRYABLE' "
                    "WHERE razorpay_payment_id = :payment_reference AND status = 'CAPTURED'"
                ).bindparams(payment_reference=request.payment_reference)
            )
            await self._db.commit()
            raise

    async def _checkout_coupon(self, payment_reference: str) -> str | None:
        """The coupon code the customer checked out with, if any, for its redemption at hire (C5-07)."""
        row = (
            await self._db.execute(
                text(
                    "SELECT o.coupon_code FROM pre_hire_checkout_orders o "
                    "JOIN payment_intents p ON p.checkout_intent_id IN (o.checkout_intent_id, o.contract_checkout_intent_id) "
                    "OR p.razorpay_payment_id = o.razorpay_payment_id "
                    "WHERE p.razorpay_payment_id = :payment_reference"
                ).bindparams(payment_reference=payment_reference)
            )
        ).fetchone()
        return None if row is None or not row.coupon_code else str(row.coupon_code)
