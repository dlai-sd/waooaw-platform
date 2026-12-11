-- wc177-apply: update
-- Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (WC-219 package W1: the image vendor key on the Providers screen)
-- Constitutional basis: C-023, C-059, C-063, C-083, C-084
-- WC-219 (package W1): a provider row so the Founder can enter the picture vendor's API key on the existing Admin > Providers screen. The key is
-- kept in Key Vault and never here; the row is seeded with no credential. The AI Runtime reaches the key only through the internal provider
-- credential resolver, which returns a reference to the secret version, never the value. The test calls the vendor's model list (no charge, no
-- picture is made). Nothing is switched on by this row: pictures stay off until the image vendor model is set to GEMINI_IMAGE by the Founder.
-- Idempotent: a row the Founder already changed is left alone. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

-- One block: the provider table's forced row security is lifted for the single insert and restored in the same block.
DO $gemini_image_provider$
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
        (NULL, 'gemini-image', 'API_KEY', NULL, ARRAY[]::TEXT[], 'providers/platform/gemini-image',
         'Gemini picture key (makes pictures for posts)', 'AGENT_API',
         'https://generativelanguage.googleapis.com/v1beta/models', 'X_GOOG_API_KEY')
    ON CONFLICT (provider_name) WHERE tenant_id IS NULL DO NOTHING;
    IF forced THEN
        EXECUTE 'ALTER TABLE business.provider_configs FORCE ROW LEVEL SECURITY';
    END IF;
END
$gemini_image_provider$;
