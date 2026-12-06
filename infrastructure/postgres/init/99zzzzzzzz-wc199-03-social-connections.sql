-- wc177-apply: update
-- Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R002, WC199-R007, WC199-R010, WC199-R012, WC199-R015
-- Constitutional basis: C-023, C-059, C-063, C-083, C-084
-- WC-199 shared social connections: (1) provider rows for the YouTube public API key and the LinkedIn app, entered by the
-- Founder and kept in Key Vault, never here; (2) connection records gain EXPIRING, LinkedIn, the last failure code and
-- the last health check time; (3) tenant-isolated tables for normalized performance snapshots (bounded, with an expiry)
-- and for the evidence and daily budget of every call made for a connection; (4) two SECURITY DEFINER functions the
-- health job uses to find due connections across tenants and to purge expired rows. None of these holds a token or secret.
-- The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

-- One block: the provider table's forced row security is lifted for the insert and restored in the same block, so no
-- setting has to survive between statements (a full init chain runs this file without a wrapping transaction).
DO $social_connections_providers$
DECLARE
    forced boolean;
BEGIN
    SELECT relforcerowsecurity INTO forced FROM pg_class WHERE oid = to_regclass('business.provider_configs');
    IF forced THEN
        EXECUTE 'ALTER TABLE business.provider_configs NO FORCE ROW LEVEL SECURITY';
    END IF;
    INSERT INTO business.provider_configs
        (tenant_id, provider_name, auth_method, mcp_server_url, scope_set, vault_path_key,
         display_name, category, test_url, test_auth_scheme)
    VALUES
        (NULL, 'youtube-api', 'API_KEY', NULL, ARRAY['youtube.readonly']::TEXT[], 'providers/platform/youtube-api',
         'YouTube public key (Google)', 'AGENT_API',
         'https://www.googleapis.com/youtube/v3/videoCategories?part=snippet&regionCode=IN', 'X_GOOG_API_KEY'),
        (NULL, 'linkedin', 'API_KEY', NULL, ARRAY['openid', 'profile', 'w_member_social']::TEXT[], 'providers/platform/linkedin',
         'LinkedIn', 'AGENT_API', NULL, NULL)
    ON CONFLICT (provider_name) WHERE tenant_id IS NULL DO NOTHING;
    IF forced THEN
        EXECUTE 'ALTER TABLE business.provider_configs FORCE ROW LEVEL SECURITY';
    END IF;
END
$social_connections_providers$;

DO $social_connections_checks$
DECLARE
    constraint_row RECORD;
BEGIN
    FOR constraint_row IN
        SELECT c.conrelid::regclass AS table_name, c.conname
        FROM pg_constraint c
        WHERE c.contype = 'c'
          AND c.conrelid IN ('business.customer_provider_connections'::regclass,
                             'business.provider_connection_states'::regclass)
          AND pg_get_constraintdef(c.oid) LIKE '%(provider = %'
          AND pg_get_constraintdef(c.oid) NOT LIKE '%linkedin%'
    LOOP
        EXECUTE format('ALTER TABLE %s DROP CONSTRAINT %I', constraint_row.table_name, constraint_row.conname);
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.customer_provider_connections'::regclass
        AND conname = 'customer_provider_connections_provider_wc199b') THEN
        ALTER TABLE business.customer_provider_connections ADD CONSTRAINT customer_provider_connections_provider_wc199b
            CHECK (provider IN ('meta', 'youtube', 'linkedin'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.provider_connection_states'::regclass
        AND conname = 'provider_connection_states_provider_wc199b') THEN
        ALTER TABLE business.provider_connection_states ADD CONSTRAINT provider_connection_states_provider_wc199b
            CHECK (provider IN ('meta', 'youtube', 'linkedin'));
    END IF;

    FOR constraint_row IN
        SELECT c.conname
        FROM pg_constraint c
        WHERE c.contype = 'c'
          AND c.conrelid = 'business.customer_provider_connections'::regclass
          AND pg_get_constraintdef(c.oid) LIKE '%status = ANY%'
          AND pg_get_constraintdef(c.oid) NOT LIKE '%EXPIRING%'
    LOOP
        EXECUTE format('ALTER TABLE business.customer_provider_connections DROP CONSTRAINT %I', constraint_row.conname);
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.customer_provider_connections'::regclass
        AND conname = 'customer_provider_connections_status_wc199') THEN
        ALTER TABLE business.customer_provider_connections ADD CONSTRAINT customer_provider_connections_status_wc199
            CHECK (status IN ('CONNECTED', 'EXPIRING', 'NEEDS_REPAIR', 'REVOKED'));
    END IF;
END
$social_connections_checks$;

ALTER TABLE business.customer_provider_connections
    ADD COLUMN IF NOT EXISTS last_failure_code TEXT,
    ADD COLUMN IF NOT EXISTS last_checked_at TIMESTAMPTZ;

DO $social_connections_code$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.customer_provider_connections'::regclass
        AND conname = 'customer_provider_connections_failure_code_wc199') THEN
        ALTER TABLE business.customer_provider_connections ADD CONSTRAINT customer_provider_connections_failure_code_wc199
            CHECK (last_failure_code IS NULL OR last_failure_code ~ '^[A-Z][A-Z0-9_]{2,59}$');
    END IF;
END
$social_connections_code$;

GRANT UPDATE (last_failure_code, last_checked_at) ON business.customer_provider_connections TO business_app;

CREATE TABLE IF NOT EXISTS business.social_performance_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    connection_id UUID NOT NULL,
    platform TEXT NOT NULL CHECK (platform ~ '^[a-z]{3,20}$'),
    post_id TEXT NOT NULL CHECK (length(post_id) BETWEEN 1 AND 128),
    title TEXT NOT NULL CHECK (length(title) <= 200),
    excerpt TEXT NOT NULL CHECK (length(excerpt) <= 140),
    published_at TIMESTAMPTZ,
    views BIGINT CHECK (views IS NULL OR views >= 0),
    likes BIGINT CHECK (likes IS NULL OR likes >= 0),
    comments BIGINT CHECK (comments IS NULL OR comments >= 0),
    shares BIGINT CHECK (shares IS NULL OR shares >= 0),
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    fetched_on DATE NOT NULL DEFAULT ((now() AT TIME ZONE 'UTC')::date),
    expires_at TIMESTAMPTZ NOT NULL,
    CHECK (expires_at > fetched_at)
);
ALTER TABLE business.social_performance_snapshots OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_social_snapshots_day
    ON business.social_performance_snapshots (connection_id, platform, post_id, fetched_on);
CREATE INDEX IF NOT EXISTS idx_social_snapshots_tenant
    ON business.social_performance_snapshots (tenant_id, connection_id, fetched_at DESC);
CREATE INDEX IF NOT EXISTS idx_social_snapshots_expiry
    ON business.social_performance_snapshots (expires_at);

CREATE TABLE IF NOT EXISTS business.social_connection_calls (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    connection_id UUID,
    platform TEXT NOT NULL CHECK (platform ~ '^[a-z]{3,20}$'),
    operation TEXT NOT NULL CHECK (operation IN ('CONNECT', 'READ', 'PUBLISH', 'RENEW', 'REVOKE', 'PUBLIC_READ', 'CHECK')),
    outcome TEXT NOT NULL CHECK (outcome IN ('OK', 'REFUSED', 'FAILED')),
    failure_code TEXT CHECK (failure_code IS NULL OR failure_code ~ '^[A-Z][A-Z0-9_]{2,59}$'),
    idempotency_key TEXT CHECK (idempotency_key IS NULL OR length(idempotency_key) BETWEEN 8 AND 128),
    reference TEXT CHECK (reference IS NULL OR length(reference) <= 128),
    called_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.social_connection_calls OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_social_calls_idempotency
    ON business.social_connection_calls (connection_id, operation, idempotency_key)
    WHERE idempotency_key IS NOT NULL AND outcome = 'OK';
CREATE INDEX IF NOT EXISTS idx_social_calls_budget
    ON business.social_connection_calls (tenant_id, connection_id, called_at DESC);

ALTER TABLE business.social_performance_snapshots ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.social_performance_snapshots FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS social_snapshots_tenant_isolation ON business.social_performance_snapshots;
CREATE POLICY social_snapshots_tenant_isolation ON business.social_performance_snapshots TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS social_snapshots_owner ON business.social_performance_snapshots;
CREATE POLICY social_snapshots_owner ON business.social_performance_snapshots TO bp_owner
    USING (true) WITH CHECK (true);

ALTER TABLE business.social_connection_calls ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.social_connection_calls FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS social_calls_tenant_isolation ON business.social_connection_calls;
CREATE POLICY social_calls_tenant_isolation ON business.social_connection_calls TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS social_calls_owner ON business.social_connection_calls;
CREATE POLICY social_calls_owner ON business.social_connection_calls TO bp_owner
    USING (true) WITH CHECK (true);

REVOKE ALL ON business.social_performance_snapshots FROM PUBLIC, business_app;
GRANT SELECT, INSERT, DELETE ON business.social_performance_snapshots TO business_app;
REVOKE ALL ON business.social_connection_calls FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.social_connection_calls TO business_app;

CREATE OR REPLACE FUNCTION business.social_connections_due(p_limit integer)
RETURNS TABLE (tenant_id uuid, connection_id uuid, provider text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT c.tenant_id, c.id, c.provider
    FROM business.customer_provider_connections c
    WHERE c.status IN ('CONNECTED', 'EXPIRING')
      AND COALESCE(c.last_checked_at, c.connected_at) < now() - interval '20 hours'
    ORDER BY COALESCE(c.last_checked_at, c.connected_at)
    LIMIT LEAST(GREATEST(p_limit, 1), 200)
$function$;
REVOKE ALL ON FUNCTION business.social_connections_due(integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.social_connections_due(integer) TO business_app;

CREATE OR REPLACE FUNCTION business.social_purge_expired()
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    snapshots integer;
    calls integer;
BEGIN
    DELETE FROM business.social_performance_snapshots WHERE expires_at < now();
    GET DIAGNOSTICS snapshots = ROW_COUNT;
    DELETE FROM business.social_connection_calls WHERE called_at < now() - interval '35 days';
    GET DIAGNOSTICS calls = ROW_COUNT;
    RETURN snapshots + calls;
END
$function$;
REVOKE ALL ON FUNCTION business.social_purge_expired() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.social_purge_expired() TO business_app;

