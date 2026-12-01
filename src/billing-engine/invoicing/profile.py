# Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R003
# Constitutional basis: C-023, C-059, C-088
"""The billing profile a tax invoice is issued to: legal name, optional GSTIN, optional address and state.

TaxDocumentService reads business.billing_profiles to name the buyer and to choose the place of supply; before this
module nothing wrote it, so every invoice said "Customer" with the supplier's own state. A tax document cannot be
changed after it is issued, so the profile has to exist before the payment. The profile is written for one tenant's
customer and read back only inside that tenant: the transaction sets app.current_tenant_id, which the row-security
policies in 99zzzzzzzz-wc188-01-billing-profile-row-security.sql check.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Final
from uuid import UUID

from sqlalchemy import DateTime, bindparam, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from invoicing.identity import is_valid_gstin

# The GST state and union territory codes in use (the retired 25 and 28 are not accepted).
GST_STATE_CODES: Final = frozenset(
    f"{code:02d}" for code in [*range(1, 25), 26, 27, *range(29, 39), 97]
)
LEGAL_NAME_REQUIRED: Final = "LEGAL_NAME_REQUIRED"
LEGAL_NAME_INVALID: Final = "LEGAL_NAME_INVALID"
STATE_INVALID: Final = "STATE_INVALID"
GSTIN_INVALID: Final = "GSTIN_INVALID"
GSTIN_STATE_MISMATCH: Final = "GSTIN_STATE_MISMATCH"
ADDRESS_INVALID: Final = "ADDRESS_INVALID"
PROFILE_NOT_OWNED: Final = "PROFILE_NOT_OWNED"

_CONTROL: Final = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
_TS: Final = DateTime(timezone=True)


class BillingProfileError(ValueError):
    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class BillingProfile:
    customer_id: UUID
    tenant_id: UUID
    legal_name: str
    gstin: str | None
    state_code: str
    address: str | None
    updated_at: datetime

    def as_public(self) -> dict[str, Any]:
        return {
            "customerId": str(self.customer_id),
            "legalName": self.legal_name,
            "gstin": self.gstin,
            "address": self.address,
            "stateCode": self.state_code,
            "updatedAt": self.updated_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        }


def validated(legal_name: str, gstin: str | None, address: str | None, state_code: str) -> tuple[str, str | None, str | None, str]:
    """The profile's values, trimmed and checked, or the one code that says what is wrong."""
    name = " ".join(legal_name.split())
    if not name:
        raise BillingProfileError(LEGAL_NAME_REQUIRED)
    if len(name) > 200 or _CONTROL.search(legal_name):
        raise BillingProfileError(LEGAL_NAME_INVALID)
    state = state_code.strip()
    if state not in GST_STATE_CODES:
        raise BillingProfileError(STATE_INVALID)
    number = (gstin or "").strip().upper() or None
    if number is not None:
        if not is_valid_gstin(number):
            raise BillingProfileError(GSTIN_INVALID)
        if number[:2] != state:
            raise BillingProfileError(GSTIN_STATE_MISMATCH)
    place = (address or "").strip() or None
    if place is not None and (len(place) > 500 or _CONTROL.search(place)):
        raise BillingProfileError(ADDRESS_INVALID)
    return name, number, place, state


def _is_postgres(session: AsyncSession) -> bool:
    return session.get_bind().dialect.name == "postgresql"


class BillingProfileStore:
    """Writes and reads one customer's profile inside one tenant; the caller owns the transaction."""

    def __init__(self, session: AsyncSession, *, now: Any = None) -> None:
        self._session = session
        self._now = now or (lambda: datetime.now(timezone.utc))

    async def _scope(self, tenant_id: UUID) -> None:
        if _is_postgres(self._session):
            await self._session.execute(
                text("SELECT set_config('app.current_tenant_id', :tenant, true)"), {"tenant": str(tenant_id)}
            )

    @staticmethod
    def _load(row: Mapping[str, Any]) -> BillingProfile:
        updated = row["updated_at"]
        if isinstance(updated, str):
            updated = datetime.fromisoformat(updated)
        return BillingProfile(
            customer_id=UUID(str(row["customer_id"])),
            tenant_id=UUID(str(row["tenant_id"])),
            legal_name=str(row["legal_name"]),
            gstin=row["gstin"],
            state_code=str(row["state_code"]),
            address=row["address"],
            updated_at=updated if updated.tzinfo else updated.replace(tzinfo=timezone.utc),
        )

    async def get(self, tenant_id: UUID, customer_id: UUID) -> BillingProfile | None:
        await self._scope(tenant_id)
        row = (
            await self._session.execute(
                text(
                    "SELECT customer_id, tenant_id, legal_name, gstin, state_code, address, updated_at "
                    "FROM business.billing_profiles WHERE customer_id = :customer AND tenant_id = :tenant"
                ),
                {"customer": str(customer_id), "tenant": str(tenant_id)},
            )
        ).mappings().first()
        return None if row is None else self._load(row)

    async def put(
        self, tenant_id: UUID, customer_id: UUID, *, legal_name: str, gstin: str | None, address: str | None, state_code: str
    ) -> BillingProfile:
        name, number, place, state = validated(legal_name, gstin, address, state_code)
        await self._scope(tenant_id)
        statement = text(
            """
            INSERT INTO business.billing_profiles AS profile
                (customer_id, tenant_id, legal_name, gstin, state_code, address, updated_at)
            VALUES (:customer, :tenant, :name, :gstin, :state, :address, :at)
            ON CONFLICT (customer_id) DO UPDATE
                SET legal_name = EXCLUDED.legal_name, gstin = EXCLUDED.gstin, state_code = EXCLUDED.state_code,
                    address = EXCLUDED.address, updated_at = EXCLUDED.updated_at
                WHERE profile.tenant_id = EXCLUDED.tenant_id
            RETURNING customer_id, tenant_id, legal_name, gstin, state_code, address, updated_at
            """
        ).bindparams(bindparam("at", type_=_TS))
        try:
            row = (
                await self._session.execute(
                    statement,
                    {
                        "customer": str(customer_id),
                        "tenant": str(tenant_id),
                        "name": name,
                        "gstin": number,
                        "state": state,
                        "address": place,
                        "at": self._now(),
                    },
                )
            ).mappings().first()
        except DBAPIError as error:
            # Row security refuses a write that would touch another tenant's profile.
            if "row-level security" in str(error.orig):
                raise BillingProfileError(PROFILE_NOT_OWNED) from None
            raise
        if row is None:
            raise BillingProfileError(PROFILE_NOT_OWNED)
        return self._load(row)
