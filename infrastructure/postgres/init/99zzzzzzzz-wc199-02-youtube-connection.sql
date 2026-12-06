-- Implements: work-contracts/WC-199-generic-social-platform-connections.md WC199-R002, WC199-R016
-- Constitutional basis: C-023, C-059, C-063, C-083, C-084
-- WC-199 YouTube proof of concept: (1) a YouTube provider row so the Founder can enter the Google OAuth client
-- (JSON clientId and clientSecret) on the provider screen, kept in Key Vault and never here; (2) the customer
-- connection tables accept the youtube provider and a channel id, and record when a connection was last verified.
-- Idempotent: Demo re-applies every init file at BP startup, and a row the Founder already changed is left alone.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

SELECT set_config(
  'waooaw.youtube_connection_was_forced',
  COALESCE((
    SELECT relforcerowsecurity::text
    FROM pg_class
    WHERE oid = to_regclass('business.provider_configs')
  ), 'false'),
  true
);

DO $youtube_connection_rls$
BEGIN
  IF current_setting('waooaw.youtube_connection_was_forced')::boolean THEN
    EXECUTE 'SET LOCAL ROLE bp_owner';
    EXECUTE 'ALTER TABLE business.provider_configs NO FORCE ROW LEVEL SECURITY';
    EXECUTE 'RESET ROLE';
  END IF;
END
$youtube_connection_rls$;

SET LOCAL ROLE bp_owner;

INSERT INTO business.provider_configs
    (tenant_id, provider_name, auth_method, mcp_server_url, scope_set, vault_path_key,
     display_name, category)
VALUES
    (NULL, 'youtube', 'API_KEY', NULL, ARRAY['youtube.readonly']::TEXT[], 'providers/platform/youtube',
     'YouTube (Google)', 'AGENT_API')
ON CONFLICT (provider_name) WHERE tenant_id IS NULL DO NOTHING;

DO $youtube_connection_checks$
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
          AND pg_get_constraintdef(c.oid) NOT LIKE '%youtube%'
    LOOP
        EXECUTE format('ALTER TABLE %s DROP CONSTRAINT %I', constraint_row.table_name, constraint_row.conname);
    END LOOP;

    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.customer_provider_connections'::regclass
        AND conname = 'customer_provider_connections_provider_wc199') THEN
        ALTER TABLE business.customer_provider_connections ADD CONSTRAINT customer_provider_connections_provider_wc199
            CHECK (provider IN ('meta', 'youtube'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.provider_connection_states'::regclass
        AND conname = 'provider_connection_states_provider_wc199') THEN
        ALTER TABLE business.provider_connection_states ADD CONSTRAINT provider_connection_states_provider_wc199
            CHECK (provider IN ('meta', 'youtube'));
    END IF;

    FOR constraint_row IN
        SELECT c.conname
        FROM pg_constraint c
        WHERE c.contype = 'c'
          AND c.conrelid = 'business.customer_provider_connections'::regclass
          AND pg_get_constraintdef(c.oid) LIKE '%account_id ~%'
          AND pg_get_constraintdef(c.oid) NOT LIKE '%A-Za-z%'
    LOOP
        EXECUTE format('ALTER TABLE business.customer_provider_connections DROP CONSTRAINT %I', constraint_row.conname);
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.customer_provider_connections'::regclass
        AND conname = 'customer_provider_connections_account_id_wc199') THEN
        ALTER TABLE business.customer_provider_connections ADD CONSTRAINT customer_provider_connections_account_id_wc199
            CHECK (account_id ~ '^[A-Za-z0-9_-]{1,64}$');
    END IF;
END
$youtube_connection_checks$;

ALTER TABLE business.customer_provider_connections
    ADD COLUMN IF NOT EXISTS last_verified_at TIMESTAMPTZ;

GRANT UPDATE (last_verified_at) ON business.customer_provider_connections TO business_app;

RESET ROLE;

DO $youtube_connection_rls$
BEGIN
  IF current_setting('waooaw.youtube_connection_was_forced')::boolean THEN
    EXECUTE 'SET LOCAL ROLE bp_owner';
    EXECUTE 'ALTER TABLE business.provider_configs FORCE ROW LEVEL SECURITY';
    EXECUTE 'RESET ROLE';
  END IF;
END
$youtube_connection_rls$;

COMMIT;
