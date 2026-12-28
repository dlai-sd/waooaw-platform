-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R028 (P6.1: a shared cost counts once)
-- Constitutional basis: C-034, C-059, C-088
-- WC-229 (additive): a cost shared by several relationships is one event with its total and stated basis, and one share per relationship. Both are append-only, so an attribution
-- cannot be edited or counted twice; the shares are checked against the total by the writer. Nothing here changes a cap, a reservation or a refund. The update job wraps this file in
-- one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.shared_cost_events (
    event_id TEXT PRIMARY KEY CHECK (length(btrim(event_id)) BETWEEN 1 AND 200),
    total_paise BIGINT NOT NULL CHECK (total_paise >= 0),
    basis TEXT NOT NULL CHECK (length(btrim(basis)) BETWEEN 1 AND 200),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS business.shared_cost_allocations (
    event_id TEXT NOT NULL REFERENCES business.shared_cost_events (event_id),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    share_paise BIGINT NOT NULL CHECK (share_paise >= 0),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (event_id, tenant_id, relationship_id)
);

CREATE OR REPLACE FUNCTION business.reject_shared_cost_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'A shared cost attribution is append-only' USING ERRCODE = '55000';
END
$$;
CREATE OR REPLACE TRIGGER trg_shared_cost_events_append_only
    BEFORE UPDATE OR DELETE ON business.shared_cost_events
    FOR EACH ROW EXECUTE FUNCTION business.reject_shared_cost_mutation();
CREATE OR REPLACE TRIGGER trg_shared_cost_allocations_append_only
    BEFORE UPDATE OR DELETE ON business.shared_cost_allocations
    FOR EACH ROW EXECUTE FUNCTION business.reject_shared_cost_mutation();

REVOKE ALL ON business.shared_cost_events, business.shared_cost_allocations FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.shared_cost_events, business.shared_cost_allocations TO wbe_app;
