-- Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R004
-- Constitutional basis: C-023, C-059, C-063, C-083, C-084
-- Grok (xAI) joins the language model providers WAOOAW can route to. Like the other platform rows it is seeded with
-- no credential: the Founder enters the key on the Providers list, and it is kept in Key Vault, never here.
-- Idempotent: Demo re-applies every init file at BP startup, and a row the Founder already changed is left alone.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

SELECT set_config(
  'waooaw.grok_provider_was_forced',
  COALESCE((
    SELECT relforcerowsecurity::text
    FROM pg_class
    WHERE oid = to_regclass('business.provider_configs')
  ), 'false'),
  true
);

DO $grok_provider_rls$
BEGIN
  IF current_setting('waooaw.grok_provider_was_forced')::boolean THEN
    EXECUTE 'SET LOCAL ROLE bp_owner';
    EXECUTE 'ALTER TABLE business.provider_configs NO FORCE ROW LEVEL SECURITY';
    EXECUTE 'RESET ROLE';
  END IF;
END
$grok_provider_rls$;

SET LOCAL ROLE bp_owner;

INSERT INTO business.provider_configs
    (tenant_id, provider_name, auth_method, mcp_server_url, scope_set, vault_path_key,
     display_name, category, test_url, test_auth_scheme)
VALUES
    (NULL, 'xai', 'API_KEY', NULL, ARRAY[]::TEXT[], 'providers/platform/xai',
     'Grok (xAI)', 'PLATFORM_LLM', 'https://api.x.ai/v1/models', 'BEARER')
ON CONFLICT (provider_name) WHERE tenant_id IS NULL DO NOTHING;

RESET ROLE;

DO $grok_provider_rls$
BEGIN
  IF current_setting('waooaw.grok_provider_was_forced')::boolean THEN
    EXECUTE 'SET LOCAL ROLE bp_owner';
    EXECUTE 'ALTER TABLE business.provider_configs FORCE ROW LEVEL SECURITY';
    EXECUTE 'RESET ROLE';
  END IF;
END
$grok_provider_rls$;

COMMIT;
