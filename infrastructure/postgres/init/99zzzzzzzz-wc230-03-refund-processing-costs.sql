-- wc177-apply: update
-- Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R007 (the processing cost the platform bears on a refund is recorded, append-only)
-- Constitutional basis: C-034, C-038, C-059, C-088
-- WC-230 (additive): one row per refund adjustment for the processing cost the platform bears when it returns money to a customer. The amount and where it comes from (a provider
-- statement, or a configured rate) are the finance decision of the counsel-gated credit mechanism; this table only keeps the record, once per adjustment, and it cannot be changed
-- or deleted. It never reduces what the customer is refunded and issues no tax document. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.refund_processing_costs (
    adjustment_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    cost_paise BIGINT NOT NULL CHECK (cost_paise >= 0),
    cost_source TEXT NOT NULL CHECK (length(btrim(cost_source)) BETWEEN 1 AND 200),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION business.reject_refund_processing_cost_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'A refund processing cost is append-only' USING ERRCODE = '55000';
END
$$;
CREATE OR REPLACE TRIGGER trg_refund_processing_costs_append_only
    BEFORE UPDATE OR DELETE ON business.refund_processing_costs
    FOR EACH ROW EXECUTE FUNCTION business.reject_refund_processing_cost_mutation();

REVOKE ALL ON business.refund_processing_costs FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.refund_processing_costs TO wbe_app;
