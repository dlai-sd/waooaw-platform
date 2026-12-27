-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11 period cost cap enforcement), WC229-R050 (P6.8 feasibility)
-- Constitutional basis: C-059, C-088, C-089, ADR-066 Addendum 1 (accepted by the Founder 2026-12-27)
-- WC-229 (additive): the period cost cap of one relationship is the SUM of append-only cap entries, each the 40 percent of one recognised or attributed net
-- (GST-exclusive) revenue amount, written by the pricing and capacity process through meter/period_cost_cap.py (never a literal in the reserve statement). An
-- entry carries an event id, so replaying a payment, a consumption or a refund adds nothing a second time, and a refund is a negative entry. The reserve
-- statement reads the sum under one transaction advisory lock per relationship and period (no table privilege beyond SELECT is needed for that lock), and only
-- when the default-off setting PERIOD_COST_CAP_ENFORCED is on. Nothing is written to existing rows. The update job wraps this file in one transaction, so it
-- carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.relationship_period_cost_cap_entries (
    event_id TEXT PRIMARY KEY CHECK (length(event_id) BETWEEN 1 AND 200),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    cap_increment_paise BIGINT NOT NULL,
    source TEXT NOT NULL CHECK (source IN ('SUBSCRIPTION_PERIOD', 'TOP_UP_RECOGNITION', 'TOP_UP_EARMARK', 'REFUND')),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (period_end > period_start)
);
CREATE INDEX IF NOT EXISTS idx_period_cost_cap_entries_relationship
    ON business.relationship_period_cost_cap_entries (tenant_id, relationship_id, period_start);

CREATE OR REPLACE FUNCTION business.reject_cost_cap_entry_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Cost cap entries are append-only' USING ERRCODE = '55000';
END
$$;
CREATE OR REPLACE TRIGGER trg_period_cost_cap_entries_append_only
    BEFORE UPDATE OR DELETE ON business.relationship_period_cost_cap_entries
    FOR EACH ROW EXECUTE FUNCTION business.reject_cost_cap_entry_mutation();

REVOKE ALL ON business.relationship_period_cost_cap_entries FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.relationship_period_cost_cap_entries TO wbe_app;
