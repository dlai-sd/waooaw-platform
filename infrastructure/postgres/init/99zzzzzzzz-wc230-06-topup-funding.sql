-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11, G-30 Reading B: top-up funded reservations settle by period)
-- Constitutional basis: C-034, C-059, C-089
-- A reservation funded by a top-up lot records, once, which lot and how many funded units it earmarked and the cap period that holds the earmark. Every attempt to settle or release the earmark
-- is an append-only step (APPLIED, REPLAY, HELD_EXPOSURE for unresolved exposure that may still resolve, GATED_CROSS_PERIOD for the accounting conflict that waits for the Founder). The held step keeps
-- the consumed units and settlement identity, so a retry repeats exactly the same step. Nothing here releases exposure or changes a ceiling. One transaction with the update job: no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.offering_reservation_topup_funding (
    reservation_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    lot_id UUID NOT NULL REFERENCES business.topup_lots (lot_id),
    reserved_units BIGINT NOT NULL CHECK (reserved_units > 0),
    reserved_period_start TIMESTAMPTZ NOT NULL,
    reserved_period_end TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_topup_funding_lot ON business.offering_reservation_topup_funding (lot_id);
CREATE TABLE IF NOT EXISTS business.offering_topup_cap_steps (
    reservation_id UUID NOT NULL REFERENCES business.offering_reservation_topup_funding (reservation_id),
    attempt INTEGER NOT NULL CHECK (attempt >= 1),
    outcome TEXT NOT NULL CHECK (outcome IN ('APPLIED', 'REPLAY', 'HELD_EXPOSURE', 'GATED_CROSS_PERIOD', 'NO_EARMARK')),
    settlement_event_id TEXT NOT NULL CHECK (length(btrim(settlement_event_id)) BETWEEN 1 AND 200),
    consumed_units BIGINT NOT NULL CHECK (consumed_units >= 0),
    settled_period_start TIMESTAMPTZ NOT NULL,
    settled_period_end TIMESTAMPTZ NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (reservation_id, attempt)
);

CREATE OR REPLACE FUNCTION business.reject_topup_funding_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'A top-up funding record is append-only' USING ERRCODE = '55000';
END
$$;
CREATE OR REPLACE TRIGGER trg_topup_funding_append_only BEFORE UPDATE OR DELETE ON business.offering_reservation_topup_funding
    FOR EACH ROW EXECUTE FUNCTION business.reject_topup_funding_mutation();
CREATE OR REPLACE TRIGGER trg_topup_cap_steps_append_only BEFORE UPDATE OR DELETE ON business.offering_topup_cap_steps
    FOR EACH ROW EXECUTE FUNCTION business.reject_topup_funding_mutation();

REVOKE ALL ON business.offering_reservation_topup_funding, business.offering_topup_cap_steps FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.offering_reservation_topup_funding, business.offering_topup_cap_steps TO wbe_app;

-- Operational view (P6.9): what is held right now, so operations can see it without reading the step history. Read-only; it decides nothing.
CREATE OR REPLACE VIEW business.v_topup_cap_held_steps AS
SELECT f.tenant_id, f.relationship_id, f.reservation_id, f.lot_id, f.reserved_units,
       s.outcome, s.attempt, s.consumed_units, s.recorded_at AS last_attempt_at
FROM business.offering_reservation_topup_funding f
JOIN LATERAL (
    SELECT * FROM business.offering_topup_cap_steps WHERE reservation_id = f.reservation_id ORDER BY attempt DESC LIMIT 1
) s ON TRUE
WHERE s.outcome IN ('HELD_EXPOSURE', 'GATED_CROSS_PERIOD');
REVOKE ALL ON business.v_topup_cap_held_steps FROM PUBLIC, business_app;
GRANT SELECT ON business.v_topup_cap_held_steps TO wbe_app;
