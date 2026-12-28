-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P3.3 (WC229-R016)
-- Constitutional basis: C-023, C-049, C-059, C-063
-- WC-229 (additive, after 99zzzzzzzz-wc229-03): the append-only record of what a campaign promised, delivered, cost and contributed, and of each item's lifecycle (WC229-R046). Every entry is content-light
-- (identifiers, counts, paise and receipt references; no customer text), unique per idempotency key, and row-secured by relationship. The update job wraps this file in
-- one transaction.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.campaign_events (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    campaign_id TEXT NOT NULL CHECK (campaign_id ~ '^[A-Za-z0-9][A-Za-z0-9_.:-]{2,63}$'),
    seq BIGINT GENERATED ALWAYS AS IDENTITY,
    event_type TEXT NOT NULL CHECK (event_type IN ('OPENED', 'DELIVERED', 'COST', 'CONTRIBUTION', 'ITEM', 'DISPATCH_CONTROL')),
    payload JSONB NOT NULL,
    idempotency_key TEXT NOT NULL CHECK (length(idempotency_key) BETWEEN 1 AND 100),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, seq),
    UNIQUE (tenant_id, relationship_id, campaign_id, idempotency_key)
);
CREATE UNIQUE INDEX IF NOT EXISTS uidx_campaign_events_one_opening
    ON business.campaign_events (tenant_id, relationship_id, campaign_id) WHERE event_type = 'OPENED';

CREATE OR REPLACE TRIGGER trg_campaign_events_append_only
    BEFORE UPDATE OR DELETE ON business.campaign_events
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

ALTER TABLE business.campaign_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.campaign_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS campaign_events_relationship_isolation ON business.campaign_events;
CREATE POLICY campaign_events_relationship_isolation ON business.campaign_events TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS campaign_events_owner ON business.campaign_events;
CREATE POLICY campaign_events_owner ON business.campaign_events TO bp_owner USING (true) WITH CHECK (true);

GRANT SELECT, INSERT ON business.campaign_events TO business_app;

RESET ROLE;
