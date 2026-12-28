-- wc177-apply: update
-- Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R005 (top-up lots persist across renewals; closed out at termination)
-- Constitutional basis: C-034, C-038, C-059, C-089
-- WC-230 (additive): a top-up lot's terms are written once (what was paid, how many units, the GST rate) and everything that later happens to it is an append-only event (consume, partial
-- refund, close-out), each once by event id. The lot's state is the replay of its events, so it cannot be edited and a repeat changes nothing. It refunds and issues nothing: the net
-- amounts it computes wait for the credit mechanism (WC230-S07). The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.topup_lots (
    lot_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    gross_paid_paise BIGINT NOT NULL CHECK (gross_paid_paise > 0),
    units BIGINT NOT NULL CHECK (units > 0),
    rate_basis_points INTEGER NOT NULL CHECK (rate_basis_points >= 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_topup_lots_relationship ON business.topup_lots (tenant_id, relationship_id);
CREATE TABLE IF NOT EXISTS business.topup_lot_events (
    lot_id UUID NOT NULL REFERENCES business.topup_lots (lot_id),
    event_id TEXT NOT NULL CHECK (length(btrim(event_id)) BETWEEN 1 AND 200),
    kind TEXT NOT NULL CHECK (kind IN ('CONSUME', 'PARTIAL_REFUND', 'CLOSE_OUT')),
    units BIGINT NOT NULL DEFAULT 0 CHECK (units >= 0),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (lot_id, event_id)
);

CREATE OR REPLACE FUNCTION business.reject_topup_lot_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'A top-up lot record is append-only' USING ERRCODE = '55000';
END
$$;
CREATE OR REPLACE TRIGGER trg_topup_lots_append_only BEFORE UPDATE OR DELETE ON business.topup_lots
    FOR EACH ROW EXECUTE FUNCTION business.reject_topup_lot_mutation();
CREATE OR REPLACE TRIGGER trg_topup_lot_events_append_only BEFORE UPDATE OR DELETE ON business.topup_lot_events
    FOR EACH ROW EXECUTE FUNCTION business.reject_topup_lot_mutation();

REVOKE ALL ON business.topup_lots, business.topup_lot_events FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.topup_lots, business.topup_lot_events TO wbe_app;
