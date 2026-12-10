-- wc177-apply: update
-- Implements: work-contracts/WC-212-skill-engine.md WC212-R004, WC212-R005
-- Constitutional basis: C-023, C-059, C-063, C-083, C-084, C-091
-- WC-212 (pack M section 4.1a, pack C section 4, ADR-063 section 2, ADR-066 decision 7): (1) every metered unit of the DMA engine
-- is registered in the Thread Catalog as PENDING_FOUNDER_AUTH with every value 0, so no unit can reserve, run or be shown
-- until the Founder enters its value through the Pricing Console (C-091); no rate, price or allowance is typed here;
-- (2) the provider registry row for the Google Places key, with no credential and no placeholder: the Founder enters the key
-- through the registry screen and an absent version means not configured; (3) the registry gains the observation kind and the
-- source policy the observation sources need. Units held back on purpose: the dormant ad top-up fee, the audience upload that
-- counsel blocks, and the included boost that waits for its memo. Idempotent. The update job wraps this file in one
-- transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

INSERT INTO institutional.thread_catalog
    (thread_id, display_name, provider, unit_description,
     raw_cost_inr_paise, fx_buffer_pct, operational_overhead_pct, risk_premium_pct,
     is_platform_thread, applicable_agents, status, founder_authorized_at,
     founder_authorized_by, notes)
SELECT unit.thread_id, unit.display_name, 'To be set by Founder', unit.unit_description,
       0, 0, 0, 0, TRUE, '{}', 'PENDING_FOUNDER_AUTH', NULL, NULL,
       'value to be entered through the Pricing Console by the Founder (WC-212)'
FROM (VALUES
    ('observation.read.google_place', 'Google Places read', 'Per read'),
    ('observation.read.site_audit', 'Public site audit read', 'Per page audit'),
    ('observation.read.youtube_public', 'YouTube public read', 'Per read'),
    ('observation.read.instagram_media', 'Instagram connected media read', 'Per read'),
    ('observation.read.google_business_profile', 'Google Business Profile read', 'Per read'),
    ('observation.read.search_console', 'Search Console read', 'Per read'),
    ('observation.read.analytics', 'Web analytics read', 'Per read'),
    ('observation.read.meta_page_insights', 'Meta Page insights read', 'Per read'),
    ('observation.read.meta_ads_insights', 'Meta ads insights read', 'Per read'),
    ('model.local', 'Skill model call, local tier', 'Per tier-priced call'),
    ('model.mid', 'Skill model call, mid tier', 'Per tier-priced call'),
    ('model.frontier', 'Skill model call, frontier tier', 'Per tier-priced call'),
    ('media.image', 'Generated image', 'Per 1K image'),
    ('media.clip_5s', 'Generated clip', 'Per 5 seconds'),
    ('media.avatar_minute', 'Avatar video', 'Per minute'),
    ('media.scan_image', 'Image content safety scan', 'Per image scan'),
    ('media.scan_text', 'Text content safety scan', 'Per text scan'),
    ('media.scan_waste', 'Discarded render', 'Per discarded render'),
    ('media.voice_1k_chars', 'Generated speech', 'Per 1,000 characters'),
    ('print.export', 'Print-ready file', 'Per print-ready file'),
    ('email.message', 'Email message', 'Per email accepted for one recipient'),
    ('whatsapp.service_reply', 'WhatsApp service reply', 'Per free-form reply in the 24-hour window')
) AS unit(thread_id, display_name, unit_description)
ON CONFLICT (thread_id) DO NOTHING;

ALTER TABLE business.provider_configs
    ADD COLUMN IF NOT EXISTS provider_kind TEXT,
    ADD COLUMN IF NOT EXISTS source_policy JSONB;

DO $observation_registry_checks$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.provider_configs'::regclass
        AND conname = 'provider_configs_provider_kind_check') THEN
        ALTER TABLE business.provider_configs ADD CONSTRAINT provider_configs_provider_kind_check
            CHECK (provider_kind IS NULL
                OR provider_kind IN ('oauth_tool', 'llm', 'observation', 'content_safety', 'media'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.provider_configs'::regclass
        AND conname = 'provider_configs_source_policy_object_check') THEN
        ALTER TABLE business.provider_configs ADD CONSTRAINT provider_configs_source_policy_object_check
            CHECK (source_policy IS NULL OR jsonb_typeof(source_policy) = 'object');
    END IF;
END
$observation_registry_checks$;

-- One block: the provider table's forced row security is lifted for the writes and restored in the same block, so no
-- setting has to survive between statements (a full init chain runs this file without a wrapping transaction).
DO $observation_registry_rows$
DECLARE
    forced boolean;
BEGIN
    SELECT relforcerowsecurity INTO forced FROM pg_class WHERE oid = to_regclass('business.provider_configs');
    IF forced THEN
        EXECUTE 'ALTER TABLE business.provider_configs NO FORCE ROW LEVEL SECURITY';
    END IF;
    INSERT INTO business.provider_configs
        (tenant_id, provider_name, auth_method, mcp_server_url, scope_set, vault_path_key,
         display_name, category, test_url, test_auth_scheme, provider_kind, source_policy)
    VALUES
        (NULL, 'google-places', 'API_KEY', NULL, ARRAY['places.read']::TEXT[], 'providers/platform/google-places',
         'Google Places key', 'AGENT_API', NULL, NULL, 'observation',
         '{"source":"google.place_public","costComponent":"observation.read.google_place","retentionDays":30,"retentionReason":"Google-derived data","targetClass":"place_id","purposes":["customer_profiling","competitive_intelligence"]}'::jsonb)
    ON CONFLICT (provider_name) WHERE tenant_id IS NULL DO NOTHING;
    -- The YouTube public key row exists from WC-199; it only gains its kind and policy, once.
    UPDATE business.provider_configs
    SET provider_kind = 'observation',
        source_policy = '{"source":"youtube.public","costComponent":"observation.read.youtube_public","retentionDays":30,"retentionReason":"Google-derived data","targetClass":"channel","purposes":["customer_profiling","competitive_intelligence"]}'::jsonb
    WHERE tenant_id IS NULL AND provider_name = 'youtube-api' AND provider_kind IS NULL AND source_policy IS NULL;
    IF forced THEN
        EXECUTE 'ALTER TABLE business.provider_configs FORCE ROW LEVEL SECURITY';
    END IF;
END
$observation_registry_rows$;
