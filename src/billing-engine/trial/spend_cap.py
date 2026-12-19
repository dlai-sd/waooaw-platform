# Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md §6.5, §6.6, §6.7, §6.9 (WC220-R018)
# Constitutional basis: C-001, C-059, C-101
"""The 200-rupee trial cap: reservations against the trial's own grant lot, released in tranches that follow engagement.

The bound is the lot: a trial's TRIAL wallet account holds one TRIAL_GRANT lot (20,000 paise unless the Founder's grant version or
setting says otherwise) and every model or observation cost is a reservation against it before the call and a settlement after. There
is no second ledger. The credit guard estimate stays the caller's pre-flight and holds nothing. Tranches only limit how much of the
cap is open to reserve now: the caller names the tranche that the owner's engagement has opened, and the shares are settings.

Everything here is behind TRIAL_SPEND_CAP_ENABLED (off unless exactly True); with it off no grant is changed and no route answers.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from wallet import metrics
from wallet.entity_models import ReservationIdentity, WalletError, WalletReservationReceipt
from wallet.ledger import WalletLedger
from wallet.platform_accounts import PlatformGrant

TRANCHES = ("T1", "T2", "T3", "T4")
DEFAULT_CAP_PAISE = 20_000
# A starting split for the settings, to be replaced by Founder-approved data after the first measured trials (R039, FR-13).
DEFAULT_TRANCHE_SHARES = {"T1": 40, "T2": 20, "T3": 20, "T4": 20}
HOLD_SECONDS = 900
STILL_LEARNING_KEY = "trial.spend.still_learning"

NO_GRANT = "TRIAL_SPEND_NO_GRANT"
CAP_REACHED = "TRIAL_CAP_REACHED"
TRANCHE_NOT_RELEASED = "TRIAL_TRANCHE_NOT_RELEASED"
TRANCHE_UNKNOWN = "TRIAL_TRANCHE_UNKNOWN"
POLICY_INVALID = "TRIAL_TRANCHE_POLICY_INVALID"

_CAP_GRANT_NAMESPACE = uuid5(NAMESPACE_URL, "waooaw:trial-spend-cap:settings")


def spend_cap_enabled(settings: object) -> bool:
    """True only when the setting is exactly True, so an unset or mocked setting keeps the delivered behaviour."""
    return getattr(settings, "TRIAL_SPEND_CAP_ENABLED", False) is True


def cap_paise_from(settings: object) -> int:
    value = getattr(settings, "TRIAL_SPEND_CAP_PAISE", DEFAULT_CAP_PAISE)
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else DEFAULT_CAP_PAISE


def cap_grant(settings: object, grant: PlatformGrant | None, agent_type: str, agent_version: str) -> PlatformGrant | None:
    """The trial grant the lot is credited from. A Founder-governed GRANT version wins; without one the cap setting is the lot.

    With the switch off the grant is returned unchanged, so the delivered fallback applies.
    """
    if not spend_cap_enabled(settings) or grant is not None:
        return grant
    return PlatformGrant(
        version_id=_CAP_GRANT_NAMESPACE,
        grant_kind="TRIAL",
        agent_type=agent_type,
        agent_version=agent_version,
        paise=cap_paise_from(settings),
        duration_days=None,
        disabled=False,
    )


@dataclass(frozen=True)
class TranchePolicy:
    """Shares of the cap opened by each tranche. They sum to 100; the open amount never exceeds the cap."""

    shares: Mapping[str, int]

    def __post_init__(self) -> None:
        if set(self.shares) != set(TRANCHES) or any(
            isinstance(share, bool) or not isinstance(share, int) or share < 0 for share in self.shares.values()
        ):
            raise WalletError(POLICY_INVALID, "tranches")
        if sum(self.shares.values()) != 100:
            raise WalletError(POLICY_INVALID, "sum")

    @classmethod
    def from_settings(cls, settings: object) -> TranchePolicy:
        raw = getattr(settings, "TRIAL_TRANCHE_SHARES", None)
        return cls(raw if isinstance(raw, Mapping) and raw else DEFAULT_TRANCHE_SHARES)

    def released_paise(self, cap_paise: int, tranche: str) -> int:
        """The cap opened once this tranche is open: the cumulative share, whole paise, rounded down; T4 is the whole cap."""
        if tranche not in TRANCHES:
            raise WalletError(TRANCHE_UNKNOWN, tranche)
        shares = sum(self.shares[item] for item in TRANCHES[: TRANCHES.index(tranche) + 1])
        return cap_paise if shares >= 100 else cap_paise * shares // 100


@dataclass(frozen=True)
class TrialSpendSnapshot:
    cap_paise: int
    released_paise: int
    reserved_paise: int
    settled_paise: int
    tranche: str

    @property
    def exposure_paise(self) -> int:
        return self.reserved_paise + self.settled_paise

    @property
    def remaining_to_cap_paise(self) -> int:
        return max(0, self.cap_paise - self.exposure_paise)

    @property
    def remaining_released_paise(self) -> int:
        return max(0, min(self.released_paise, self.cap_paise) - self.exposure_paise)

    def as_payload(self) -> dict[str, object]:
        at_cap = self.remaining_to_cap_paise == 0
        return {
            "capPaise": self.cap_paise,
            "releasedPaise": self.released_paise,
            "reservedPaise": self.reserved_paise,
            "settledPaise": self.settled_paise,
            "remainingToCapPaise": self.remaining_to_cap_paise,
            "remainingReleasedPaise": self.remaining_released_paise,
            "tranche": self.tranche,
            "atCap": at_cap,
            "messageKey": STILL_LEARNING_KEY if at_cap else None,
        }


def turn_key(relationship_id: UUID, turn_id: str) -> UUID:
    """One reservation key per (relationship, turn): a replayed turn finds its own reservation and holds nothing twice."""
    return uuid5(relationship_id, f"{turn_id}:spend")


class TrialSpend:
    """Reserve, read and tranche logic over one session; the caller owns the transaction."""

    def __init__(self, session: AsyncSession, policy: TranchePolicy, *, ledger: WalletLedger | None = None, now=None) -> None:
        self._session = session
        self._policy = policy
        self._now = now or (lambda: datetime.now(timezone.utc))
        self._ledger = ledger or WalletLedger(session, now=self._now)

    async def snapshot(self, tenant_id: UUID, relationship_id: UUID, tranche: str) -> TrialSpendSnapshot:
        account = await self._ledger.find_account(tenant_id, "TRIAL", relationship_id=relationship_id)
        if account is None:
            raise WalletError(NO_GRANT, "no trial account")
        cap = int(
            (
                await self._session.execute(
                    text(
                        "SELECT COALESCE(SUM(credited_paise), 0) FROM business.wallet_lots "
                        "WHERE tenant_id = :tenant AND account_id = :account AND source_kind = 'TRIAL_GRANT'"
                    ),
                    {"tenant": str(tenant_id), "account": str(account.account_id)},
                )
            ).scalar_one()
        )
        if cap <= 0:
            raise WalletError(NO_GRANT, "no grant lot")
        row = (
            await self._session.execute(
                text(
                    "SELECT COALESCE(SUM(CASE WHEN state IN ('RESERVED', 'UNKNOWN') THEN reserved_paise ELSE 0 END), 0), "
                    "COALESCE(SUM(CASE WHEN state = 'SETTLED' THEN actual_paise ELSE 0 END), 0) "
                    "FROM business.wallet_reservations WHERE tenant_id = :tenant AND account_id = :account"
                ),
                {"tenant": str(tenant_id), "account": str(account.account_id)},
            )
        ).one()
        return TrialSpendSnapshot(cap, self._policy.released_paise(cap, tranche), int(row[0]), int(row[1]), tranche)

    async def reserve(
        self,
        tenant_id: UUID,
        relationship_id: UUID,
        turn_id: str,
        component_id: str,
        paise: int,
        tranche: str,
        evidence_id: UUID,
    ) -> WalletReservationReceipt:
        """Hold paise against the trial lot: refused beyond the cap, beyond the open tranche, or when the lot cannot cover it."""
        if paise <= 0 or not component_id:
            raise WalletError("WALLET_AMOUNT_INVALID")
        key = turn_key(relationship_id, turn_id)
        existing = await self._ledger.get_reservation(tenant_id, key)
        if existing is not None:
            if existing.component_id != component_id or existing.reserved_paise != paise:
                raise WalletError("WALLET_IDEMPOTENCY_CONFLICT")
            return _replayed(existing)
        await self._serialize(f"trial-spend:{tenant_id}:{relationship_id}")
        # Read after the lock: a concurrent turn of the same relationship is counted.
        snapshot = await self.snapshot(tenant_id, relationship_id, tranche)
        if snapshot.exposure_paise + paise > snapshot.cap_paise:
            self._refused(CAP_REACHED, paise, tranche)
        if snapshot.exposure_paise + paise > snapshot.released_paise:
            self._refused(TRANCHE_NOT_RELEASED, paise, tranche)
        account = await self._ledger.find_account(tenant_id, "TRIAL", relationship_id=relationship_id)
        assert account is not None
        expires_at = self._now() + timedelta(seconds=HOLD_SECONDS)
        try:
            receipt = await self._ledger.reserve(
                account,
                component_id,
                paise,
                expires_at,
                ReservationIdentity(
                    pinned_versions={"tranche": tranche, "turn": turn_id}, evidence_id=evidence_id
                ),
                key,
            )
        except WalletError as error:
            if error.code == "WALLET_INSUFFICIENT":
                # The lot itself refuses: the bound holds even if the policy was misconfigured.
                self._refused(CAP_REACHED, paise, tranche)
            raise
        metrics.count("trial.spend.reserved_paise", tranche=tranche)
        return receipt

    async def _serialize(self, key: str) -> None:
        if self._session.get_bind().dialect.name == "postgresql":
            await self._session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": key})

    @staticmethod
    def _refused(code: str, paise: int, tranche: str) -> None:
        metrics.count("trial.cap.reached" if code == CAP_REACHED else "trial.tranche.refused", tranche=tranche)
        raise WalletError(code, tranche)


def _replayed(receipt: WalletReservationReceipt) -> WalletReservationReceipt:
    return replace(receipt, replayed=True)
