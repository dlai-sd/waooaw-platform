-- wc177-apply: update
-- Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §5.2 and §8 (GH-R004, GH-R005)
-- Constitutional basis: C-023, C-059, C-063
-- WC-213: the connection events outbox. A revoke, a repair, a grant or a scope upgrade writes one `connection.changed` row in the
-- same transaction as the change to the connection, so a rolled-back change leaves no event. Rows are delivered at least once and
-- the event id is the idempotency key the receiver uses. A row holds ids, a closed change, a closed reason code and scope names:
-- never a token, a key or a vault path. The connection belongs to the tenant, not to one hire, so relationship_id is optional and a
-- row without one applies to every hire of the tenant. The update job wraps this file in one transaction (no BEGIN or COMMIT).
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.connection_events_outbox (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID,
    connection_id UUID NOT NULL,
    connector TEXT NOT NULL CHECK (connector ~ '^[a-z][a-z0-9_]{1,39}$'),
    change TEXT NOT NULL CHECK (change IN ('GRANTED', 'SCOPE_UPGRADE_NEEDED', 'NEEDS_REPAIR', 'REVOKED')),
    reason_code TEXT NOT NULL CHECK (reason_code IN
        ('OWNER_REVOKED', 'PROVIDER_REVOKED', 'TOKEN_EXPIRED', 'PROVIDER_REFUSED', 'SCOPE_REDUCED', 'GRANTED', 'SCOPE_GRANTED')),
    scopes_now TEXT[] NOT NULL DEFAULT '{}',
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    delivered_at TIMESTAMPTZ,
    delivery_attempts INTEGER NOT NULL DEFAULT 0 CHECK (delivery_attempts >= 0)
);
ALTER TABLE business.connection_events_outbox OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_connection_events_outbox_undelivered
    ON business.connection_events_outbox (occurred_at, event_id) WHERE delivered_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_connection_events_outbox_tenant
    ON business.connection_events_outbox (tenant_id, connection_id, occurred_at DESC);

ALTER TABLE business.connection_events_outbox ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.connection_events_outbox FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS connection_events_outbox_tenant_isolation ON business.connection_events_outbox;
CREATE POLICY connection_events_outbox_tenant_isolation ON business.connection_events_outbox TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS connection_events_outbox_owner ON business.connection_events_outbox;
CREATE POLICY connection_events_outbox_owner ON business.connection_events_outbox TO bp_owner
    USING (true) WITH CHECK (true);

REVOKE ALL ON business.connection_events_outbox FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.connection_events_outbox TO business_app;

-- The dispatcher reads undelivered rows across tenants and marks one delivered; neither needs cross-tenant table access.
CREATE OR REPLACE FUNCTION business.connection_events_due(p_limit integer)
RETURNS TABLE (event_id uuid, tenant_id uuid, relationship_id uuid, connection_id uuid, connector text, change text,
               reason_code text, scopes_now text[], occurred_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT o.event_id, o.tenant_id, o.relationship_id, o.connection_id, o.connector, o.change, o.reason_code,
           o.scopes_now, o.occurred_at
    FROM business.connection_events_outbox o
    WHERE o.delivered_at IS NULL
    ORDER BY o.occurred_at, o.event_id
    LIMIT LEAST(GREATEST(p_limit, 1), 200)
$function$;
REVOKE ALL ON FUNCTION business.connection_events_due(integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.connection_events_due(integer) TO business_app;

CREATE OR REPLACE FUNCTION business.connection_event_delivered(p_event_id uuid)
RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    updated integer;
BEGIN
    UPDATE business.connection_events_outbox
    SET delivered_at = COALESCE(delivered_at, now()), delivery_attempts = delivery_attempts + 1
    WHERE event_id = p_event_id;
    GET DIAGNOSTICS updated = ROW_COUNT;
    RETURN updated = 1;
END
$function$;
REVOKE ALL ON FUNCTION business.connection_event_delivered(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.connection_event_delivered(uuid) TO business_app;
