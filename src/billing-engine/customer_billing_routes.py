# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R004, WC186-R005, WC186-R006
# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R007, WC186-R008, WC186-R014
# Constitutional basis: C-023, C-038, C-059, C-063, C-088, C-090
"""What a paying customer sees of one hire, and what a lifecycle change would do, over the private workload path.

The Business Platform asks for the commercial state of one relationship (plan, locked price, period, renewal, grace,
credit, termination and export window) and for the consequence of a pause, resume, terminate, upgrade or downgrade
before the customer confirms it. Both routes are read-only: the consequence is computed with the same policy functions
and stored period the lifecycle commands use (``payment.lifecycle_policy``), and nothing is written. A request names its
tenant only through the signed delegated context, and every query filters on that tenant and relationship, so one
customer can never read another customer's hire.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Annotated, Any, Literal

from config import settings
from database import get_session_factory
from fastapi import APIRouter, HTTPException, Request
from markup.package_engine import SqlPackageReferenceData
from payment.lifecycle import (
    COMPONENT_NOT_IN_PACKAGE,
    NO_ACTIVE_PERIOD,
    NOT_A_DOWNGRADE,
    NOT_AN_UPGRADE,
    PACKAGE_UNCHANGED,
    PACKAGE_UNKNOWN,
    POLICY_ABSENT,
    BillingAdjustments,
    LifecycleError,
    LifecycleService,
    PackageResolver,
    PeriodMarks,
    PeriodStore,
    RelationshipPeriod,
    ResolvedPackage,
    effective_policy,
)
from payment.lifecycle_policy import (
    EXPORT_WINDOW_DAYS,
    PAUSE_MAX_DAYS,
    PRICE_CHANGE_NOTICE_DAYS,
    export_available_until,
    pause_window_end,
    paused_fee_credit_paise,
    service_ends_at,
)
from payment.prorata import refund_fee_paise, upgrade_fee_difference_paise
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, bindparam, text
from wallet import private_routes as _private
from wallet.entity_models import as_utc
from workload_identity import ServiceAuthError

logger = logging.getLogger(__name__)

SUMMARY_ROUTE = "/internal/v1/customer-billing/relationships/{relationshipId}"
SUMMARY_OPERATION = "wbeGetCustomerBilling"
CONSEQUENCE_ROUTE = "/internal/v1/customer-billing/relationships/{relationshipId}/consequence"
CONSEQUENCE_OPERATION = "wbePreviewCustomerLifecycle"

RENEWAL_ALERT_DAYS = 3
_TS = DateTime(timezone=True)

router = APIRouter(prefix="/internal/v1/customer-billing", tags=["Customer Billing Private"])


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class ConsequenceRequest(_Strict):
    command_kind: Literal[
        "PAUSE_RELATIONSHIP", "RESUME_RELATIONSHIP", "TERMINATE_RELATIONSHIP", "UPGRADE_PACKAGE", "DOWNGRADE_PACKAGE"
    ] = Field(alias="commandKind")
    target_package_code: str | None = Field(
        default=None, alias="targetPackageCode", pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$"
    )
    component_ids: list[Annotated[str, Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,99}$")]] | None = Field(
        default=None, alias="componentIds", max_length=64
    )


def _stmt(sql: str, *datetime_params: str):
    statement = text(sql)
    if datetime_params:
        statement = statement.bindparams(*[bindparam(name, type_=_TS) for name in datetime_params])
    return statement


def _iso(value: datetime | None) -> str | None:
    return None if value is None else as_utc(value).isoformat().replace("+00:00", "Z")


def _plan(package: ResolvedPackage) -> dict[str, Any]:
    body = package.body
    return {
        "packageCode": body.package_code,
        "displayName": body.display_name,
        "priceInclGstPaise": body.price_incl_gst_paise,
        "gstRatePercent": body.gst_rate_percent,
        "billingPeriodDays": body.billing_period_days,
    }


def policy_rules() -> dict[str, Any]:
    """The Founder's rules as numbers the screens quote, so no screen hard-codes a day count."""
    return {
        "pauseMaxDays": PAUSE_MAX_DAYS,
        "exportWindowDays": EXPORT_WINDOW_DAYS,
        "priceChangeNoticeDays": PRICE_CHANGE_NOTICE_DAYS,
        "terminationRefund": "NONE_MID_PERIOD",
        "pauseCredit": "NEXT_INVOICE_NEVER_CARD",
    }


class CustomerBilling:
    """The customer-facing commercial reads of one tenant's relationship; every method reads and never commits."""

    def __init__(
        self,
        open_session: Callable[[], Any],
        *,
        now: Callable[[], datetime] | None = None,
        checkout_key: Callable[[], str] | None = None,
    ) -> None:
        self._open = open_session
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._checkout_key = checkout_key or (lambda: "")

    async def summary(self, tenant_id: uuid.UUID, relationship_id: uuid.UUID) -> dict[str, Any]:
        at = self._now()
        async with self._open() as session:
            periods = PeriodStore(session)
            period = await periods.current(tenant_id, relationship_id, at)
            base = {"schemaVersion": "1.0", "relationshipId": str(relationship_id), "producedAt": _iso(at)}
            if period is None:
                return {**base, "state": "NOT_STARTED", "rules": policy_rules()}
            resolver = PackageResolver(session)
            package = await resolver.by_version(period.package_version_id)
            marks = await PeriodMarks(session).get(period)
            ends_at = marks.get("terminates_at")
            ends_at = None if ends_at is None else as_utc(ends_at)
            successor = await periods.starting_at(tenant_id, relationship_id, period.period_end)
            credit = await BillingAdjustments(session, now=self._now).available_credit_paise(tenant_id, relationship_id)
            policy = await effective_policy(session, at)
            grace_days = None if policy is None else policy.payment_grace_days
            collection = await self._collection(session, tenant_id, relationship_id, period)
            quote = await self._quote(session, tenant_id, relationship_id)
            on_sale = await self._on_sale(session, period.package_version_id)
            notice = await self._notice(session, tenant_id, relationship_id)
            scheduled = (
                None
                if period.scheduled_package_version_id is None
                else await resolver.by_version(period.scheduled_package_version_id)
            )
        status = "TERMINATING" if ends_at is not None and period.status != "TERMINATED" else period.status
        renewal = self._renewal(period, successor, collection, quote, ends_at, grace_days, at)
        return {
            **base,
            "state": status,
            "plan": None if package is None else _plan(package),
            "feePaidPaise": period.fee_paid_paise,
            "periodStart": _iso(period.period_start),
            "periodEnd": _iso(period.period_end),
            "nextRenewalAt": None if ends_at is not None else _iso(period.period_end),
            "pausedComponentIds": list(period.paused_component_ids),
            "pauseEndsAt": _iso(marks.get("pause_ends_at")),
            "creditAvailablePaise": credit,
            "lockedPrice": {
                "priceInclGstPaise": None if package is None else package.body.price_incl_gst_paise,
                "renewalPriceInclGstPaise": None if quote is None else quote["pricePaise"],
                "packageOnSale": on_sale,
                "notice": notice,
            },
            "scheduledChange": None
            if scheduled is None
            else {**_plan(scheduled), "effectiveAt": _iso(period.period_end)},
            "termination": None
            if ends_at is None
            else {"endsAt": _iso(ends_at), "exportAvailableUntil": _iso(export_available_until(ends_at))},
            "exportWindow": self._export_window(ends_at, at),
            "renewal": renewal,
            "rules": policy_rules(),
        }

    @staticmethod
    def _export_window(ends_at: datetime | None, at: datetime) -> dict[str, Any]:
        if ends_at is None:
            return {"state": "NOT_APPLICABLE", "availableUntil": None}
        until = export_available_until(ends_at)
        return {"state": "OPEN" if as_utc(at) <= until else "CLOSED", "availableUntil": _iso(until)}

    async def _collection(
        self, session: Any, tenant_id: uuid.UUID, relationship_id: uuid.UUID, period: RelationshipPeriod
    ) -> dict[str, Any] | None:
        row = (
            (
                await session.execute(
                    _stmt(
                        "SELECT order_id, amount_paise, status FROM business.renewal_collections "
                        "WHERE tenant_id = :tenant AND relationship_id = :relationship AND period_start = :start",
                        "start",
                    ),
                    {"tenant": str(tenant_id), "relationship": str(relationship_id), "start": period.period_start},
                )
            )
            .mappings()
            .first()
        )
        return None if row is None else dict(row)

    async def _quote(self, session: Any, tenant_id: uuid.UUID, relationship_id: uuid.UUID) -> dict[str, Any] | None:
        try:
            quote = await LifecycleService(
                session, rates=SqlPackageReferenceData(session), now=self._now
            ).renewal_quote(tenant_id, relationship_id)
        except LifecycleError:
            return None
        return {
            "pricePaise": quote.price_paise,
            "creditPaise": quote.credit_paise,
            "amountDuePaise": quote.amount_due_paise,
            "startsAt": quote.starts_at,
        }

    async def _on_sale(self, session: Any, package_version_id: uuid.UUID) -> bool:
        row = (
            await session.execute(
                text(
                    "SELECT COALESCE(BOOL_OR(is_active), FALSE) FROM institutional.bundle_profiles "
                    "WHERE package_version_id = :version"
                ),
                {"version": str(package_version_id)},
            )
        ).first()
        return bool(row and row[0])

    async def _notice(self, session: Any, tenant_id: uuid.UUID, relationship_id: uuid.UUID) -> dict[str, Any] | None:
        row = (
            (
                await session.execute(
                    text(
                        "SELECT status, current_price_paise, new_price_paise, notified_at, effective_from "
                        "FROM business.relationship_price_notices "
                        "WHERE tenant_id = :tenant AND relationship_id = :relationship AND status <> 'WITHDRAWN' "
                        "ORDER BY notified_at DESC LIMIT 1"
                    ),
                    {"tenant": str(tenant_id), "relationship": str(relationship_id)},
                )
            )
            .mappings()
            .first()
        )
        if row is None:
            return None
        return {
            "status": row["status"],
            "currentPricePaise": int(row["current_price_paise"]),
            "newPricePaise": int(row["new_price_paise"]),
            "notifiedAt": _iso(row["notified_at"]),
            "effectiveFrom": _iso(row["effective_from"]),
        }

    def _renewal(
        self,
        period: RelationshipPeriod,
        successor: RelationshipPeriod | None,
        collection: dict[str, Any] | None,
        quote: dict[str, Any] | None,
        ends_at: datetime | None,
        grace_days: int | None,
        at: datetime,
    ) -> dict[str, Any]:
        end = as_utc(period.period_end)
        if period.status == "TERMINATED" or ends_at is not None:
            return {"state": "ENDING", "endsAt": _iso(ends_at or end)}
        if successor is not None:
            from_credit = (successor.payment_reference or "").startswith("credit:")
            return {
                "state": "PAID_FROM_CREDIT" if from_credit else "PAID",
                "nextPeriodStart": _iso(successor.period_start),
                "feePaidPaise": successor.fee_paid_paise,
            }
        order = None
        if collection is not None and collection["status"] in {"ORDER_CREATED", "GRACE_STARTED"} and collection["order_id"]:
            order = {
                "orderId": str(collection["order_id"]),
                "amountPaise": int(collection["amount_paise"]),
                "currency": "INR",
                "checkoutKey": self._checkout_key(),
            }
        if period.status == "SUSPENDED":
            return {"state": "SUSPENDED", "graceEndedAt": _iso(period.grace_until), "order": order}
        if period.grace_until is not None or (collection is not None and collection["status"] == "GRACE_STARTED"):
            return {
                "state": "GRACE",
                "graceEndsAt": _iso(period.grace_until),
                "stopsOn": "SUSPENSION_AND_CREDIT_LAPSES",
                "order": order,
            }
        if order is not None:
            expected_grace = None if grace_days is None else end + timedelta(days=grace_days)
            return {
                "state": "PAYMENT_DUE",
                "dueBy": _iso(end),
                "graceDays": grace_days,
                "graceEndsAtIfUnpaid": _iso(expected_grace),
                "order": order,
                "overdue": as_utc(at) > end,
            }
        within = end - as_utc(at) <= timedelta(days=RENEWAL_ALERT_DAYS)
        from_credit = quote is not None and quote["amountDuePaise"] == 0
        return {
            "state": "FROM_CREDIT" if from_credit and within else "UPCOMING",
            "renewsAt": _iso(end),
            "pricePaise": None if quote is None else quote["pricePaise"],
            "creditPaise": None if quote is None else quote["creditPaise"],
            "amountDuePaise": None if quote is None else quote["amountDuePaise"],
        }

    async def consequence(
        self, tenant_id: uuid.UUID, relationship_id: uuid.UUID, request: ConsequenceRequest
    ) -> dict[str, Any]:
        """What the command would do now, by the lifecycle policy; nothing is written (the command itself does that)."""
        at = self._now()
        async with self._open() as session:
            policy = await effective_policy(session, at)
            kind = request.command_kind
            base = {
                "schemaVersion": "1.0",
                "relationshipId": str(relationship_id),
                "commandKind": kind,
                "computedAt": _iso(at),
                "rules": policy_rules(),
            }
            if kind in {"TERMINATE_RELATIONSHIP"} and policy is None:
                return {**base, "status": "BLOCKED", "blockedReason": POLICY_ABSENT}
            period = await PeriodStore(session).current(tenant_id, relationship_id, at)
            if period is None:
                return {**base, "status": "UNAVAILABLE", "blockedReason": NO_ACTIVE_PERIOD}
            resolver = PackageResolver(session)
            try:
                if kind == "PAUSE_RELATIONSHIP":
                    figures = await self._pause(session, resolver, period, request.component_ids, at)
                elif kind == "RESUME_RELATIONSHIP":
                    figures = await self._resume(session, period, at)
                elif kind == "TERMINATE_RELATIONSHIP":
                    figures = await self._terminate(session, period, at, resolver)
                else:
                    if policy is None:
                        return {**base, "status": "BLOCKED", "blockedReason": POLICY_ABSENT}
                    figures = await self._change(resolver, period, kind, request.target_package_code, policy, at)
            except LifecycleError as error:
                return {**base, "status": "REJECTED", "blockedReason": error.code}
        return {**base, **figures}

    async def _pause(
        self, session: Any, resolver: PackageResolver, period: RelationshipPeriod, component_ids: list[str] | None,
        at: datetime,
    ) -> dict[str, Any]:
        if period.status != "ACTIVE":
            raise LifecycleError(NO_ACTIVE_PERIOD)
        package = await self._package(resolver, period)
        every = {component.component_id for component in package.body.components}
        chosen = set(every) if not component_ids else set(component_ids)
        if chosen - every:
            raise LifecycleError(COMPONENT_NOT_IN_PACKAGE)
        fresh = chosen - set(period.paused_component_ids)
        credit = 0
        if fresh:
            credit = min(
                paused_fee_credit_paise(
                    package.body, period.fee_paid_paise, fresh, period.period_start, period.period_end, at
                ),
                period.fee_paid_paise - period.refunded_fee_paise,
            )
        return {
            "status": "COMPLETED",
            "effectiveAt": _iso(at),
            "creditFeePaise": credit,
            "pauseEndsAt": _iso(pause_window_end(period.period_end, at)),
            "plan": _plan(package),
        }

    async def _resume(self, session: Any, period: RelationshipPeriod, at: datetime) -> dict[str, Any]:
        if not period.paused_component_ids and period.status != "PAUSED":
            return {"status": "COMPLETED", "effectiveAt": _iso(at)}
        marked = (await PeriodMarks(session).get(period)).get("pause_ends_at")
        return {"status": "PENDING", "effectiveAt": _iso(as_utc(marked) if marked else period.period_end)}

    async def _terminate(
        self, session: Any, period: RelationshipPeriod, at: datetime, resolver: PackageResolver | None = None
    ) -> dict[str, Any]:
        if period.status == "TERMINATED":
            return {"status": "COMPLETED", "effectiveAt": _iso(at), "refundFeePaise": 0}
        if getattr(settings, "WC230_LIFECYCLE_CONFORMANCE", False) is True and resolver is not None:
            package = await self._package(resolver, period)
            owed = refund_fee_paise(package.body, period.fee_paid_paise, None, period.period_start, period.period_end, at)
            refund = max(0, min(owed - period.refunded_fee_paise, period.fee_paid_paise - period.refunded_fee_paise))
            return {
                "status": "COMPLETED",
                "effectiveAt": _iso(at),
                "refundFeePaise": refund,
                "exportAvailableUntil": _iso(export_available_until(at)),
                "alreadyScheduled": False,
            }
        marked = await PeriodMarks(session).terminates_at(period)
        ends_at = service_ends_at(period.period_end)
        return {
            "status": "PENDING",
            "effectiveAt": _iso(ends_at),
            "refundFeePaise": 0,
            "exportAvailableUntil": _iso(export_available_until(ends_at)),
            "alreadyScheduled": marked is not None,
        }

    async def _change(
        self, resolver: PackageResolver, period: RelationshipPeriod, kind: str, target_code: str | None, policy: Any,
        at: datetime,
    ) -> dict[str, Any]:
        if period.status != "ACTIVE":
            raise LifecycleError(NO_ACTIVE_PERIOD)
        current = await self._package(resolver, period)
        if not target_code:
            raise LifecycleError(PACKAGE_UNKNOWN)
        target = await resolver.by_code(current.body.agent_type, current.body.agent_version, target_code, at)
        if target is None:
            raise LifecycleError(PACKAGE_UNKNOWN)
        if target.version_id == current.version_id:
            raise LifecycleError(PACKAGE_UNCHANGED)
        upgrade = kind == "UPGRADE_PACKAGE"
        dearer = target.body.price_incl_gst_paise > current.body.price_incl_gst_paise
        if upgrade and not dearer:
            raise LifecycleError(NOT_AN_UPGRADE)
        if not upgrade and dearer:
            raise LifecycleError(NOT_A_DOWNGRADE)
        timing = policy.upgrade_timing if upgrade else policy.downgrade_timing
        figures: dict[str, Any] = {"currentPlan": _plan(current), "targetPlan": _plan(target)}
        if timing == "AT_RENEWAL":
            return {**figures, "status": "PENDING", "effectiveAt": _iso(period.period_end)}
        difference = (
            upgrade_fee_difference_paise(
                current.body.price_incl_gst_paise, target.body.price_incl_gst_paise,
                period.period_start, period.period_end, at,
            )
            if upgrade
            else 0
        )
        return {
            **figures,
            "status": "COMPLETED",
            "effectiveAt": _iso(at),
            "proratedFeeDifferencePaise": difference if upgrade else None,
        }

    @staticmethod
    async def _package(resolver: PackageResolver, period: RelationshipPeriod) -> ResolvedPackage:
        package = await resolver.by_version(period.package_version_id)
        if package is None:
            raise LifecycleError(PACKAGE_UNKNOWN)
        return package


def get_customer_billing(request: Request) -> CustomerBilling:
    return request.app.state.customer_billing


def configure_customer_billing(application: Any) -> None:
    from config import Settings

    application.state.customer_billing = CustomerBilling(
        lambda: get_session_factory()(), checkout_key=lambda: Settings().RAZORPAY_KEY_ID
    )


def _bound(request: Request, relationship_id: uuid.UUID, route: str, operation: str, body: object | None) -> Any:
    correlation_id = request.headers.get("X-Correlation-ID", "")
    try:
        return _private._verify(
            request,
            route,
            operation,
            body,
            lambda context: context.relationship_id == str(relationship_id)
            and bool(context.tenant_id)
            and bool(context.actor_subject)
            and context.correlation_id == correlation_id,
        )
    except ServiceAuthError as error:
        raise _private._unauthorized(operation, error) from None


def _tenant(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError:
        raise HTTPException(status_code=401, detail="WBE_WALLET_UNAUTHORIZED") from None


@router.get("/relationships/{relationship_id}")
async def get_customer_billing_summary(relationship_id: uuid.UUID, request: Request) -> dict[str, Any]:
    context = _bound(request, relationship_id, SUMMARY_ROUTE, SUMMARY_OPERATION, None)
    return await get_customer_billing(request).summary(_tenant(context.tenant_id), relationship_id)


@router.post("/relationships/{relationship_id}/consequence")
async def preview_customer_lifecycle(
    relationship_id: uuid.UUID, body: ConsequenceRequest, request: Request
) -> dict[str, Any]:
    context = _bound(
        request, relationship_id, CONSEQUENCE_ROUTE, CONSEQUENCE_OPERATION, body.model_dump(by_alias=True, mode="json")
    )
    return await get_customer_billing(request).consequence(_tenant(context.tenant_id), relationship_id, body)

