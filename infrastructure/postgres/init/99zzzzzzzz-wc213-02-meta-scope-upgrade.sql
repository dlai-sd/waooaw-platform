-- wc177-apply: update
-- Implements: architecture/reference/components/dma-group-g-executors-build-pack.md §1a U1 (GG-R021)
-- Implements: architecture/reference/components/dma-group-h-connections-build-pack.md §1a U1 (GH-R020)
-- Constitutional basis: C-023, C-059, C-063
-- WC-213: the Meta connection can ask for its Instagram scopes only through an explicit owner re-consent step. A pending connection
-- attempt records which scope set the owner agreed to ask for: BASE (the three Page scopes, as before) or INSTAGRAM (BASE plus the
-- Instagram scopes). Existing attempts and every attempt that does not name a set stay BASE. The update job wraps this file in one
-- transaction (no BEGIN or COMMIT). It also carries the definer function that removes one tenant's connection rows when a hire ends.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.provider_connection_states
    ADD COLUMN IF NOT EXISTS scope_set TEXT NOT NULL DEFAULT 'BASE';

DO $meta_scope_upgrade_check$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.provider_connection_states'::regclass
        AND conname = 'provider_connection_states_scope_set_wc213') THEN
        ALTER TABLE business.provider_connection_states ADD CONSTRAINT provider_connection_states_scope_set_wc213
            CHECK (scope_set IN ('BASE', 'INSTAGRAM'));
    END IF;
END
$meta_scope_upgrade_check$;

-- WC213-R011: ending a hire removes the customer's connection rows (their secrets are deleted from the vault first). The application
-- role still cannot DELETE rows itself: this definer function removes the rows of the one tenant the transaction is scoped to and
-- refuses any other tenant.
CREATE OR REPLACE FUNCTION business.connections_purge_tenant(p_tenant_id uuid)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    removed integer;
BEGIN
    IF p_tenant_id IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'The purge is limited to the current tenant' USING ERRCODE = '42501';
    END IF;
    DELETE FROM business.customer_provider_connections WHERE tenant_id = p_tenant_id;
    GET DIAGNOSTICS removed = ROW_COUNT;
    RETURN removed;
END
$function$;
REVOKE ALL ON FUNCTION business.connections_purge_tenant(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.connections_purge_tenant(uuid) TO business_app;
