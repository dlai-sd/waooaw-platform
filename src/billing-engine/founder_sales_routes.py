# Implements: work-contracts/WC-186-hire-end-to-end-customer-and-founder.md WC186-R011, WC186-R012, WC186-R013, WC186-R014, WC186-R015
# Constitutional basis: C-007, C-059, C-063, C-088, ADR-046
"""Private WBE read routes for the Founder's Hire screens: sales, money, alerts and the effect of closing a package.

Reachable only through the workload-identity path of the pricing administration (mutually authenticated peer
certificate plus a delegated context bound to the route, operation, method and body digest), and only for the Founder.
Every route here reads; the writes the Founder needs (the real-money gate, resolving a discrepancy, closing a package)
stay in ``money_admin`` and ``pricing_admin`` with their own step-up rules. Nothing here edits money, an invoice or a
price, and no secret leaves: only whether the payment account is configured as live.
"""

from __future__ import annotations

import hashlib
import logging
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime, timedelta, timezone
from typing import Any, Final
from uuid import UUID

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from sqlalchemy import DateTime, bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from config import Settings
from database import get_session_factory
from invoicing.hooks import service_for, supplier_from_settings
from payment.money_gate import MoneyGate
from pricing.models import ActorContext, EffectiveRole
from pricing.repository import SqlPricingRepository
from pricing_admin import (
    ADMIN_PURPOSE,
    SCHEMA_VERSION,
    STEP_UP_PURPOSE,
    Caller,
    OperationRoute,
    ProblemError,
    _problem_response,
    _role_of,
    _uuid,
    _verify,
)
from workload_identity import DelegatedContext, ServiceAuthError

logger = logging.getLogger(__name__)

FOUNDER_PREFIX = "/internal/v1/founder"
ROLES_FOUNDER = frozenset({EffectiveRole.FOUNDER})

OPERATIONS: dict[str, OperationRoute] = {
    item.operation: item
    for item in (
        OperationRoute("GET", f"{FOUNDER_PREFIX}/hires", "wbeFounderListHires", ROLES_FOUNDER, False),
        OperationRoute("GET", f"{FOUNDER_PREFIX}/hires/{{relationshipId}}", "wbeFounderGetHire", ROLES_FOUNDER, False),
        OperationRoute("GET", f"{FOUNDER_PREFIX}/money/overview", "wbeFounderMoneyOverview", ROLES_FOUNDER, False),
        OperationRoute("GET", f"{FOUNDER_PREFIX}/alert-feed", "wbeFounderAlertFeed", ROLES_FOUNDER, False),
        OperationRoute(
            "GET", f"{FOUNDER_PREFIX}/packages/{{versionId}}/hire-impact", "wbeFounderPackageHireImpact", ROLES_FOUNDER, False
        ),
    )
}

router = APIRouter(prefix=FOUNDER_PREFIX, tags=["Founder Hire Screens Private"])

# The go-live numbers are the Founder's to set (WC-186 D5); these are the recommended ones.
CLEAN_RECONCILIATION_DAYS: Final = 7
DEMO_HIRE_RUNS: Final = 3
_ALERT_WINDOW_DAYS: Final = 14
_TS = DateTime(timezone=True)

_HIRE_SELECT = """
    WITH latest AS (
        SELECT DISTINCT ON (p.tenant_id, p.relationship_id)
               p.tenant_id, p.relationship_id, p.period_start, p.period_end, p.package_version_id, p.fee_paid_paise,
               p.status, p.grace_until, p.scheduled_package_version_id
        FROM business.relationship_periods p
        {where}
        ORDER BY p.tenant_id, p.relationship_id, p.period_start DESC
    ), first_period AS (
        SELECT tenant_id, relationship_id, MIN(period_start) AS hired_at
        FROM business.relationship_periods GROUP BY tenant_id, relationship_id
    )
    SELECT l.tenant_id, l.relationship_id, l.period_start, l.period_end, l.package_version_id, l.fee_paid_paise,
           l.status, l.grace_until, l.scheduled_package_version_id, f.hired_at,
           pi.status AS payment_status, pi.customer_id AS payer_customer_id, pi.agent_type,
           rc.status AS renewal_status, rc.amount_paise AS renewal_amount_paise,
           bp.legal_name AS billing_name,
           COALESCE(t.invoices, 0) AS invoices, COALESCE(t.invoiced_paise, 0) AS invoiced_paise,
           COALESCE(t.credit_notes, 0) AS credit_notes
    FROM latest l
    JOIN first_period f ON f.tenant_id = l.tenant_id AND f.relationship_id = l.relationship_id
    LEFT JOIN LATERAL (
        SELECT i.status, i.customer_id, i.agent_type FROM business.payment_intents i
        WHERE i.tenant_id = l.tenant_id AND i.relationship_id = l.relationship_id
        ORDER BY i.created_at DESC LIMIT 1) pi ON TRUE
    LEFT JOIN LATERAL (
        SELECT c.status, c.amount_paise FROM business.renewal_collections c
        WHERE c.tenant_id = l.tenant_id AND c.relationship_id = l.relationship_id
        ORDER BY c.period_start DESC LIMIT 1) rc ON TRUE
    LEFT JOIN business.billing_profiles bp ON bp.customer_id = pi.customer_id
    LEFT JOIN LATERAL (
        SELECT COUNT(*) FILTER (WHERE d.document_kind = 'TAX_INVOICE') AS invoices,
               COALESCE(SUM(d.total_paise) FILTER (WHERE d.document_kind = 'TAX_INVOICE'), 0) AS invoiced_paise,
               COUNT(*) FILTER (WHERE d.document_kind = 'CREDIT_NOTE') AS credit_notes
        FROM business.tax_documents d
        WHERE d.tenant_id = l.tenant_id AND d.relationship_id = l.relationship_id) t ON TRUE
    ORDER BY f.hired_at DESC
    LIMIT :limit
"""


def _clock() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | None) -> str | None:
    return None if value is None else value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _aware(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


async def _enter(request: Request, operation: str) -> Caller:
    spec = OPERATIONS[operation]
    correlation_id = request.headers.get("X-Correlation-ID", "")
    raw = await request.body()
    digest = hashlib.sha256(raw).hexdigest()

    def rebind(context: DelegatedContext) -> bool:
        return (
            bool(context.actor_subject)
            and _role_of(context) is not None
            and context.purpose in (ADMIN_PURPOSE, STEP_UP_PURPOSE)
            and (not correlation_id or context.correlation_id == correlation_id)
        )

    try:
        context = _verify(request, spec.route, operation, digest, rebind)
    except (ServiceAuthError, ValueError) as error:
        logger.warning(
            "service_auth decision=deny target=billing-engine operation=%s reason_class=%s",
            operation, getattr(error, "code", "INVALID_PEER"),
        )
        raise ProblemError(401, "FOUNDER_FORBIDDEN", "Unauthorized", "The service assertion was refused.") from None
    role = _role_of(context)
    if role is None or role not in spec.roles:
        raise ProblemError(403, "FOUNDER_FORBIDDEN", "Forbidden", "Only the Founder may read this.")
    actor = ActorContext(context.actor_subject, role, step_up=context.purpose == STEP_UP_PURPOSE)
    return Caller(context, actor, correlation_id or context.correlation_id, digest, raw)


async def _run(
    request: Request, operation: str, handler: Callable[[Caller, AsyncSession], Awaitable[Response]]
) -> Response:
    correlation_id = request.headers.get("X-Correlation-ID", "")
    try:
        caller = await _enter(request, operation)
        try:
            async with get_session_factory()() as session:
                return await handler(caller, session)
        except ProblemError:
            raise
        except Exception as error:
            logger.exception("founder_sales_failed", extra={"operation": operation})
            raise ProblemError(503, "FOUNDER_UNAVAILABLE", "Unavailable", "The request can be retried.") from error
    except ProblemError as error:
        return _problem_response(error, correlation_id)


# --------------------------------------------------------------------------------------- state words


def payment_state(payment_status: str | None, fee_paid_paise: int) -> str:
    if payment_status in {"ACTIVATED", "CAPTURED", "ACTIVATION_IN_PROGRESS"}:
        return "PAID"
    if payment_status in {"FAILED", "FAILED_RETRYABLE"}:
        return "FAILED"
    if payment_status == "IN_PROGRESS":
        return "PENDING"
    return "NO_CHARGE" if fee_paid_paise == 0 else "NOT_RECORDED"


def renewal_state(status: str, period_end: datetime, grace_until: datetime | None, collection: str | None, now: datetime) -> str:
    if status == "TERMINATED":
        return "ENDED"
    if status in {"SUSPENDED", "LAPSED"}:
        return "SUSPENDED"
    if grace_until is not None or collection == "GRACE_STARTED":
        return "IN_GRACE"
    if collection == "ORDER_CREATED":
        return "AWAITING_PAYMENT"
    if collection == "PAID_FROM_CREDIT":
        return "RENEWED_FROM_CREDIT"
    return "DUE_SOON" if _aware(period_end) <= now + timedelta(days=3) else "PAID_UP"


def agent_state(status: str) -> str:
    return {
        "ACTIVE": "WORKING",
        "PAUSED": "PAUSED",
        "SUSPENDED": "SUSPENDED",
        "LAPSED": "SUSPENDED",
        "TERMINATED": "ENDED",
    }.get(status, "UNKNOWN")


class _Plans:
    """Package versions read once per request: the display name and the price the hire is locked to."""

    def __init__(self, session: AsyncSession) -> None:
        self._repository = SqlPricingRepository(session)
        self._cache: dict[UUID, dict[str, Any]] = {}

    async def of(self, version_id: UUID) -> dict[str, Any]:
        if version_id not in self._cache:
            version = await self._repository.get(version_id)
            body = {} if version is None else version.body
            self._cache[version_id] = {
                "versionId": str(version_id),
                "packageCode": body.get("packageCode"),
                "displayName": body.get("displayName"),
                "pricePaise": body.get("priceInclGstPaise"),
                "billingPeriodDays": body.get("billingPeriodDays"),
            }
        return self._cache[version_id]


async def _hire_row(row: Mapping[str, Any], plans: _Plans, now: datetime) -> dict[str, Any]:
    fee = int(row["fee_paid_paise"])
    return {
        "tenantId": str(row["tenant_id"]),
        "relationshipId": str(row["relationship_id"]),
        "customer": {
            # The name on the customer's billing profile when there is one; the billing role cannot read organisations.
            "name": row["billing_name"],
            "customerId": None if row["payer_customer_id"] is None else str(row["payer_customer_id"]),
        },
        "agentType": row["agent_type"],
        "plan": await plans.of(UUID(str(row["package_version_id"]))),
        "hiredAt": _iso(row["hired_at"]),
        "periodStart": _iso(row["period_start"]),
        "periodEnd": _iso(row["period_end"]),
        "feePaidPaise": fee,
        "paymentState": payment_state(row["payment_status"], fee),
        "renewalState": renewal_state(row["status"], row["period_end"], row["grace_until"], row["renewal_status"], now),
        "graceUntil": _iso(row["grace_until"]),
        "agentState": agent_state(row["status"]),
        "invoices": int(row["invoices"]),
        "invoicedPaise": int(row["invoiced_paise"]),
        "creditNotes": int(row["credit_notes"]),
    }


async def _hires(session: AsyncSession, *, limit: int, relationship_id: UUID | None = None) -> list[dict[str, Any]]:
    where = "WHERE p.relationship_id = :relationship" if relationship_id is not None else ""
    params: dict[str, Any] = {"limit": limit}
    if relationship_id is not None:
        params["relationship"] = str(relationship_id)
    rows = (await session.execute(text(_HIRE_SELECT.format(where=where)), params)).mappings().all()
    plans, now = _Plans(session), _clock()
    return [await _hire_row(row, plans, now) for row in rows]


# --------------------------------------------------------------------------------------- hire detail


async def _events(session: AsyncSession, relationship_id: UUID) -> list[dict[str, Any]]:
    params = {"relationship": str(relationship_id)}
    queries = (
        ("PERIOD_STARTED", "SELECT period_start AS at, fee_paid_paise AS amount, status AS detail "
         "FROM business.relationship_periods WHERE relationship_id = :relationship"),
        ("PAYMENT", "SELECT COALESCE(activated_at, created_at) AS at, NULL::bigint AS amount, status AS detail "
         "FROM business.payment_intents WHERE relationship_id = :relationship"),
        ("RENEWAL", "SELECT updated_at AS at, amount_paise AS amount, status AS detail "
         "FROM business.renewal_collections WHERE relationship_id = :relationship"),
        ("ADJUSTMENT", "SELECT created_at AS at, amount_paise AS amount, adjustment_kind || ' ' || status AS detail "
         "FROM business.billing_adjustments WHERE relationship_id = :relationship"),
        ("COMMAND", "SELECT accepted_at AS at, NULL::bigint AS amount, command_kind || ' ' || status AS detail "
         "FROM business.commercial_commands WHERE relationship_id = :relationship"),
        ("DOCUMENT", "SELECT issued_at AS at, total_paise AS amount, document_kind || ' ' || document_number AS detail "
         "FROM business.tax_documents WHERE relationship_id = :relationship"),
    )
    events: list[dict[str, Any]] = []
    for kind, sql in queries:
        for row in (await session.execute(text(sql + " ORDER BY 1 DESC LIMIT 50"), params)).mappings().all():
            events.append(
                {"kind": kind, "at": _iso(row["at"]), "amountPaise": row["amount"], "detail": row["detail"]}
            )
    return sorted(events, key=lambda item: item["at"] or "", reverse=True)


@router.get("/hires")
async def wbe_founder_list_hires(request: Request, limit: int = 100) -> Response:
    async def handler(caller: Caller, session: AsyncSession) -> Response:
        return JSONResponse({"schemaVersion": SCHEMA_VERSION, "hires": await _hires(session, limit=max(1, min(limit, 200)))})

    return await _run(request, "wbeFounderListHires", handler)


@router.get("/hires/{relationship_id}")
async def wbe_founder_get_hire(relationship_id: str, request: Request) -> Response:
    async def handler(caller: Caller, session: AsyncSession) -> Response:
        relationship = _uuid(relationship_id, "relationshipId")
        found = await _hires(session, limit=1, relationship_id=relationship)
        if not found:
            raise ProblemError(404, "FOUNDER_NOT_FOUND", "Not found", "The hire does not exist.")
        documents = await service_for(session, Settings()).list_documents(relationship_id=relationship, limit=100)
        invoices = [
            {
                "documentId": item["documentId"], "documentKind": item["documentKind"],
                "documentNumber": item["documentNumber"], "issuedAt": item["issuedAt"], "totalPaise": item["totalPaise"],
                "billToName": (item["billTo"] or {}).get("legalName") or (item["billTo"] or {}).get("name"),
            }
            for item in (document.as_public() for document in documents)
        ]
        return JSONResponse(
            {"schemaVersion": SCHEMA_VERSION, "hire": found[0], "invoices": invoices, "events": await _events(session, relationship)}
        )

    return await _run(request, "wbeFounderGetHire", handler)


# --------------------------------------------------------------------------------------- money


async def _refund_requests(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                """
                SELECT 'FEE_REFUND' AS kind, CAST(adjustment_id AS TEXT) AS ref, CAST(tenant_id AS TEXT) AS tenant_id,
                       CAST(relationship_id AS TEXT) AS relationship_id, amount_paise, status, created_at AS at
                FROM business.billing_adjustments WHERE adjustment_kind = 'FEE_REFUND'
                UNION ALL
                SELECT 'CAPTURE_REFUND', payment_id, NULL, NULL, amount_paise, status, COALESCE(refund_due_at, first_seen_at)
                FROM business.razorpay_captures WHERE status IN ('REFUND_DUE', 'REFUNDED')
                ORDER BY at DESC LIMIT 100
                """
            )
        )
    ).mappings().all()
    return [
        {
            "kind": row["kind"], "reference": row["ref"], "tenantId": row["tenant_id"],
            "relationshipId": row["relationship_id"], "amountPaise": int(row["amount_paise"]),
            "status": row["status"], "at": _iso(row["at"]),
            "open": row["status"] in {"PENDING_PROVIDER", "FAILED_RETRYABLE", "REFUND_DUE"},
        }
        for row in rows
    ]


async def _gate_history(session: AsyncSession) -> list[dict[str, Any]]:
    rows = (
        await session.execute(
            text(
                "SELECT enabled, environment, changed_by, step_up, reason, changed_at FROM business.money_gate_audit "
                "ORDER BY changed_at DESC LIMIT 20"
            )
        )
    ).mappings().all()
    return [
        {
            "realMoneyEnabled": bool(row["enabled"]), "environment": row["environment"], "changedBy": row["changed_by"],
            "stepUp": bool(row["step_up"]), "reason": row["reason"], "changedAt": _iso(row["changed_at"]),
        }
        for row in rows
    ]


async def _count(session: AsyncSession, sql: str, params: Mapping[str, Any] | None = None) -> int:
    return int((await session.execute(text(sql), dict(params or {}))).scalar_one() or 0)


def go_live_checklist(
    *,
    environment: str,
    mode: str,
    readiness: str,
    live_key: bool,
    gst_configured: bool,
    open_discrepancies: int,
    recent_discrepancies: int,
    demo_hire_runs: int,
) -> list[dict[str, Any]]:
    """What stands between this environment and real money. A machine can prove a fact, never a decision: a
    decision shows as FOUNDER_TO_CONFIRM and is made by the Founder in writing (WC-186 R015)."""
    live_account = mode == "LIVE" and readiness == "READY_LIVE" and live_key
    if open_discrepancies or recent_discrepancies:
        reconciliation = ("NOT_MET", f"{open_discrepancies} open and {recent_discrepancies} found in the last {CLEAN_RECONCILIATION_DAYS} days.")
    else:
        reconciliation = (
            "FOUNDER_TO_CONFIRM",
            f"No discrepancy was found in the last {CLEAN_RECONCILIATION_DAYS} days. The daily run itself is not logged here: "
            "confirm it ran in the platform log.",
        )
    if environment == "production":
        runs = ("FOUNDER_TO_CONFIRM", f"Demo runs are counted on Demo; this environment has {demo_hire_runs} completed hires.")
    elif demo_hire_runs >= DEMO_HIRE_RUNS:
        runs = ("MET", f"{demo_hire_runs} hires completed here (pay, invoice, activate).")
    else:
        runs = ("NOT_MET", f"{demo_hire_runs} of {DEMO_HIRE_RUNS} hires completed here (pay, invoice, activate).")
    return [
        {
            "id": "GST_IDENTITY",
            "label": "GST identity confirmed",
            "state": "FOUNDER_TO_CONFIRM" if gst_configured else "NOT_MET",
            "detail": "A valid GST identity is configured; your tax professional confirms it before any real charge."
            if gst_configured
            else "No valid GST identity is configured, so no tax invoice can be issued.",
        },
        {
            "id": "RAZORPAY_LIVE",
            "label": "Razorpay live account",
            "state": "MET" if live_account else "NOT_MET",
            "detail": "The payment account is live and ready."
            if live_account
            else f"This environment is in {mode} mode with the account {readiness.replace('_', ' ').lower()}.",
        },
        {
            "id": "RECONCILIATION_CLEAN",
            "label": f"Reconciliation clean for {CLEAN_RECONCILIATION_DAYS} days",
            "state": reconciliation[0],
            "detail": reconciliation[1],
        },
        {
            "id": "DEMO_HIRE_RUNS",
            "label": f"{DEMO_HIRE_RUNS} Demo Hire runs completed",
            "state": runs[0],
            "detail": runs[1],
        },
        {
            "id": "FOUNDER_DECISION",
            "label": "Founder's written decision",
            "state": "FOUNDER_TO_CONFIRM",
            "detail": "Written by you and kept as the reason when the switch is turned on.",
        },
    ]


@router.get("/money/overview")
async def wbe_founder_money_overview(request: Request) -> Response:
    async def handler(caller: Caller, session: AsyncSession) -> Response:
        settings = Settings()
        now = _clock()
        gate = await MoneyGate(session, settings.WAOOAW_ENVIRONMENT, settings.RAZORPAY_PAYMENT_MODE).state()
        open_discrepancies = await _count(session, "SELECT COUNT(*) FROM business.money_discrepancies WHERE resolved_at IS NULL")
        recent = await _recent_discrepancies(session, now)
        demo_runs = await _count(
            session,
            """
            SELECT COUNT(DISTINCT i.relationship_id) FROM business.payment_intents i
            WHERE i.status = 'ACTIVATED' AND i.relationship_id IS NOT NULL AND EXISTS (
                SELECT 1 FROM business.tax_documents d WHERE d.relationship_id = i.relationship_id
                  AND d.document_kind = 'TAX_INVOICE')
            """,
        )
        production_live = settings.WAOOAW_ENVIRONMENT == "production" and settings.RAZORPAY_PAYMENT_MODE == "LIVE"
        checklist = go_live_checklist(
            environment=settings.WAOOAW_ENVIRONMENT,
            mode=settings.RAZORPAY_PAYMENT_MODE,
            readiness=settings.RAZORPAY_READINESS_STATE,
            live_key=settings.RAZORPAY_KEY_ID.startswith("rzp_live_"),
            gst_configured=supplier_from_settings(settings) is not None,
            open_discrepancies=open_discrepancies,
            recent_discrepancies=recent,
            demo_hire_runs=demo_runs,
        )
        return JSONResponse(
            {
                "schemaVersion": SCHEMA_VERSION,
                "gate": {
                    **gate.as_public(),
                    "canTurnOn": production_live,
                    "turnOnBlockedReason": None
                    if production_live
                    else "Real money can be turned on only in Production, in LIVE mode.",
                    "history": await _gate_history(session),
                },
                "chargeBlockedByDiscrepancy": open_discrepancies > 0,
                "openDiscrepancies": open_discrepancies,
                "refundRequests": await _refund_requests(session),
                "goLive": {"checklist": checklist, "cleanReconciliationDays": CLEAN_RECONCILIATION_DAYS, "demoHireRuns": DEMO_HIRE_RUNS},
            }
        )

    return await _run(request, "wbeFounderMoneyOverview", handler)


async def _recent_discrepancies(session: AsyncSession, now: datetime) -> int:
    statement = text("SELECT COUNT(*) FROM business.money_discrepancies WHERE detected_at >= :since").bindparams(
        bindparam("since", type_=_TS)
    )
    return int((await session.execute(statement, {"since": now - timedelta(days=CLEAN_RECONCILIATION_DAYS)})).scalar_one() or 0)


# --------------------------------------------------------------------------------------- alerts


def _event(kind: str, key: str, at: datetime, summary: str, action_path: str, **more: Any) -> dict[str, Any]:
    return {"kind": kind, "eventKey": key, "occurredAt": _iso(at), "summary": summary, "actionPath": action_path, **more}


_WAITING_KINDS: Final = {
    "RATE": ("rate", "/admin/pricing/rates?authorize={version}"),
    "PACKAGE": ("package", "/admin/pricing/packages/{version}?tab=review&authorize=1"),
    "COUPON": ("coupon", "/admin/pricing/coupons?authorize={version}"),
}


async def waiting_pricing_events(session: AsyncSession, now: datetime) -> list[dict[str, Any]]:
    """Each submitted rate, package and coupon version the Founder has not yet authorized, oldest first.

    The waiting time runs from the latest submission (a version sent back to draft starts again when resubmitted). The
    version leaves this list the moment it is authorized, returned to draft or discarded, so its alert clears with it.
    """
    rows = (
        await session.execute(
            text(
                "SELECT CAST(v.version_id AS TEXT) AS version_id, v.kind, v.subject_key, v.version_no, "
                "COALESCE(v.body->>'displayName', v.body->>'code', v.body->>'threadId', v.subject_key) AS name, "
                "COALESCE((SELECT MAX(e.occurred_at) FROM institutional.pricing_version_events e "
                "WHERE e.version_id = v.version_id AND e.to_state = 'SUBMITTED'), v.created_at) AS submitted_at "
                "FROM institutional.pricing_versions v WHERE v.state = 'SUBMITTED' AND v.kind IN ('RATE', 'PACKAGE', 'COUPON') "
                "ORDER BY submitted_at, v.version_no LIMIT 200"
            )
        )
    ).mappings().all()
    events = []
    for row in rows:
        label, path = _WAITING_KINDS[row["kind"]]
        submitted = _aware(row["submitted_at"])
        events.append(
            _event(
                "PRICING_AWAITING_AUTHORIZATION",
                f"PRICING_AWAITING_AUTHORIZATION:{row['version_id']}",
                submitted,
                f"The {label} {row['name']} (version {row['version_no']}) is waiting for you to authorize it.",
                path.format(version=row["version_id"]),
                versionId=row["version_id"],
                pricingKind=row["kind"],
                subjectKey=row["subject_key"],
                name=row["name"],
                versionNo=int(row["version_no"]),
                ageSeconds=max(0, int((now - submitted).total_seconds())),
            )
        )
    return events


async def _alert_events(session: AsyncSession, now: datetime) -> list[dict[str, Any]]:
    since = {"since": now - timedelta(days=_ALERT_WINDOW_DAYS)}
    events: list[dict[str, Any]] = []
    statements = (
        ("failed", "SELECT event_id, payment_id, received_at FROM business.razorpay_webhook_events "
                   "WHERE event_type = 'payment.failed' AND received_at >= :since ORDER BY received_at DESC LIMIT 200"),
        ("grace", "SELECT CAST(tenant_id AS TEXT) AS tenant_id, CAST(relationship_id AS TEXT) AS relationship_id, period_start, "
                  "grace_until, updated_at FROM business.relationship_periods "
                  "WHERE grace_until IS NOT NULL AND status IN ('ACTIVE', 'PAUSED', 'SUSPENDED') AND updated_at >= :since "
                  "ORDER BY updated_at DESC LIMIT 200"),
        ("refund", "SELECT CAST(adjustment_id AS TEXT) AS adjustment_id, CAST(relationship_id AS TEXT) AS relationship_id, "
                   "amount_paise, created_at FROM business.billing_adjustments "
                   "WHERE adjustment_kind = 'FEE_REFUND' AND created_at >= :since ORDER BY created_at DESC LIMIT 200"),
        ("refund_due", "SELECT payment_id, amount_paise, COALESCE(refund_due_at, first_seen_at) AS at "
                       "FROM business.razorpay_captures WHERE status = 'REFUND_DUE' ORDER BY 3 DESC LIMIT 200"),
    )
    for name, sql in statements:
        statement = text(sql).bindparams(bindparam("since", type_=_TS)) if ":since" in sql else text(sql)
        rows = (await session.execute(statement, since)).mappings().all()
        for row in rows:
            if name == "failed":
                events.append(_event("PAYMENT_FAILED", f"PAYMENT_FAILED:{row['event_id']}", row["received_at"],
                                     f"A payment failed ({row['payment_id'] or 'no reference'}).", "/admin/sales"))
            elif name == "grace":
                events.append(
                    _event("RENEWAL_IN_GRACE", f"RENEWAL_IN_GRACE:{row['relationship_id']}:{_iso(row['period_start'])}",
                           row["updated_at"], "A renewal was not paid and has entered its grace period.",
                           f"/admin/sales/{row['relationship_id']}", relationshipId=row["relationship_id"])
                )
            elif name == "refund":
                events.append(
                    _event("REFUND_REQUESTED", f"REFUND_REQUESTED:{row['adjustment_id']}", row["created_at"],
                           f"A refund of {int(row['amount_paise']) / 100:.2f} rupees was requested.", "/admin/money",
                           relationshipId=row["relationship_id"])
                )
            else:
                events.append(_event("REFUND_REQUESTED", f"REFUND_DUE:{row['payment_id']}", row["at"],
                                     f"A captured payment needs a refund ({row['payment_id']}).", "/admin/money"))
    for row in (
        await session.execute(
            text(
                "SELECT CAST(discrepancy_id AS TEXT) AS discrepancy_id, kind, reference, detected_at "
                "FROM business.money_discrepancies WHERE resolved_at IS NULL ORDER BY detected_at DESC LIMIT 200"
            )
        )
    ).mappings().all():
        events.append(
            _event("DISCREPANCY_OPEN", f"DISCREPANCY_OPEN:{row['discrepancy_id']}", row["detected_at"],
                   f"The books and the payment provider differ ({row['kind'].replace('_', ' ').lower()}); new charges are blocked.",
                   "/admin/money")
        )
    events.extend(await waiting_pricing_events(session, now))
    return sorted(events, key=lambda item: item["occurredAt"] or "", reverse=True)


@router.get("/alert-feed")
async def wbe_founder_alert_feed(request: Request) -> Response:
    async def handler(caller: Caller, session: AsyncSession) -> Response:
        return JSONResponse({"schemaVersion": SCHEMA_VERSION, "events": await _alert_events(session, _clock())})

    return await _run(request, "wbeFounderAlertFeed", handler)


# --------------------------------------------------------------------------------------- package closing


@router.get("/packages/{version_id}/hire-impact")
async def wbe_founder_package_hire_impact(version_id: str, request: Request) -> Response:
    async def handler(caller: Caller, session: AsyncSession) -> Response:
        version = _uuid(version_id, "versionId")
        package = await _Plans(session).of(version)
        if package["displayName"] is None:
            raise ProblemError(404, "FOUNDER_NOT_FOUND", "Not found", "The package version does not exist.")
        held = await _count(
            session,
            """
            SELECT COUNT(*) FROM (
                SELECT DISTINCT ON (tenant_id, relationship_id) package_version_id, status
                FROM business.relationship_periods ORDER BY tenant_id, relationship_id, period_start DESC) latest
            WHERE package_version_id = CAST(:version AS uuid) AND status IN ('ACTIVE', 'PAUSED', 'SUSPENDED')
            """,
            {"version": str(version)},
        )
        on_sale = await _count(
            session,
            "SELECT COUNT(*) FROM institutional.bundle_profiles WHERE package_version_id = CAST(:version AS uuid) AND is_active",
            {"version": str(version)},
        )
        return JSONResponse(
            {
                "schemaVersion": SCHEMA_VERSION,
                "versionId": str(version),
                "package": package,
                "onSale": on_sale > 0,
                "hiresKeepingLockedPrice": held,
                "lockedPricePaise": package["pricePaise"],
            }
        )

    return await _run(request, "wbeFounderPackageHireImpact", handler)
