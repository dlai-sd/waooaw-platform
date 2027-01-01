-- wc177-apply: update
-- Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R007
-- Constitutional basis: C-001, C-059, C-101
-- WC-236: a wallet hold whose outcome is uncertain (trial, setup grant) carries one identifiable reconciliation obligation keyed by its original reservation.
-- The obligation is closed when the reservation is settled or released; time alone never closes it. Idempotent. The update job wraps this file in one
-- transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.wallet_reconciliation_obligations (
    reservation_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    account_id UUID NOT NULL,
    account_class TEXT NOT NULL,
    held_paise BIGINT NOT NULL CHECK (held_paise > 0),
    reason TEXT NOT NULL CHECK (length(reason) BETWEEN 1 AND 100),
    opened_at TIMESTAMPTZ NOT NULL,
    resolved_at TIMESTAMPTZ,
    resolution TEXT CHECK (resolution IS NULL OR resolution IN ('SETTLED', 'RELEASED')),
    CHECK ((resolved_at IS NULL) = (resolution IS NULL))
);

CREATE INDEX IF NOT EXISTS wallet_reconciliation_obligations_open
    ON business.wallet_reconciliation_obligations (tenant_id, account_id) WHERE resolved_at IS NULL;

GRANT SELECT, INSERT ON business.wallet_reconciliation_obligations TO wbe_app;
GRANT UPDATE (resolved_at, resolution) ON business.wallet_reconciliation_obligations TO wbe_app;

RESET ROLE;
