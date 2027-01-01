# Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
# Constitutional basis: C-001, C-059, C-063
"""Whether a trial spend reservation really exists for a tenant and relationship, and how many paise it still holds.

The Business Platform asks this before it mints a trial model pass, so a pass never rests on the caller's word. A reservation counts as held
only while it is RESERVED and not past its expiry; settled, released, unknown-outcome and expired reservations hold nothing for a new call.
The reservation must sit on the relationship's own TRIAL account, so another tenant's or relationship's reservation is never found.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from wallet.entity_models import as_utc

HELD = "RESERVED"


async def reservation_proof(
    session: AsyncSession,
    tenant_id: uuid.UUID,
    relationship_id: uuid.UUID,
    reservation_id: uuid.UUID,
    now: datetime | None = None,
    account_class: str = "TRIAL",
) -> dict[str, object] | None:
    """None when no such reservation exists on this relationship's TRIAL (or, for a hire's pass, SETUP_GRANT) account; otherwise its state and what it holds."""
    if account_class not in ("TRIAL", "SETUP_GRANT"):
        return None
    row = (
        await session.execute(
            text(
                "SELECT r.state, r.reserved_paise, r.expires_at FROM business.wallet_reservations r "
                "JOIN business.wallet_accounts a ON a.tenant_id = r.tenant_id AND a.account_id = r.account_id "
                "WHERE r.tenant_id = :tenant AND r.reservation_id = :reservation "
                "AND a.account_class = :account_class AND a.relationship_id = :relationship"
            ),
            {
                "tenant": str(tenant_id),
                "reservation": str(reservation_id),
                "relationship": str(relationship_id),
                "account_class": account_class,
            },
        )
    ).one_or_none()
    if row is None:
        return None
    state, reserved, expires_at = str(row[0]), int(row[1]), as_utc(row[2])
    held = state == HELD and expires_at > (now or datetime.now(timezone.utc))
    return {
        "reservationId": str(reservation_id),
        "tenantId": str(tenant_id),
        "relationshipId": str(relationship_id),
        "state": state,
        "held": held,
        "heldPaise": reserved if held else 0,
        # Exposure is what the ledger still counts against the lot: an expired or unknown hold is still exposure until it is settled or released.
        "exposurePaise": reserved if state in ("RESERVED", "UNKNOWN") else 0,
        "expiresAt": expires_at.isoformat(),
    }
