-- wc177-apply: update
-- Implements: work-contracts/WC-212-skill-engine.md WC212-R095, WC212-R096, WC212-R097, WC212-R107, WC212-R109
-- Constitutional basis: C-023, C-059, C-062, C-063, FD-22
-- WC-212 (pack C section 8): observation records and the read ledger. Every row belongs to one relationship and is read only
-- through that relationship's tenant; a competitor read is therefore never returned to another relationship. A Google-derived
-- fact carries an expiry of at most 30 days and a purge function removes it. Facts are small and tagged; no page body column
-- exists. The read ledger counts reads per relationship, source and month against the plan's read budget. Nothing here holds a
-- credential. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.observations (
    observation_id TEXT PRIMARY KEY CHECK (observation_id ~ '^obs_[a-z0-9]{4,40}$'),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    source TEXT NOT NULL CHECK (source ~ '^[a-z_]+(\.[a-z_]+)?$'),
    target_hash TEXT NOT NULL CHECK (target_hash ~ '^[0-9a-f]{64}$'),
    purpose TEXT NOT NULL CHECK (purpose IN
        ('customer_profiling', 'competitive_intelligence', 'google_profile_skill', 'set_up_health', 'performance_review')),
    target_class TEXT NOT NULL CHECK (target_class IN ('OWN_PRESENCE', 'OWNER_NAMED_COMPETITOR')),
    status TEXT NOT NULL CHECK (status IN ('ok', 'partial')),
    cost_rupees NUMERIC(12, 4) NOT NULL DEFAULT 0 CHECK (cost_rupees >= 0),
    observed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    CHECK (expires_at > observed_at)
);
ALTER TABLE business.observations OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_observations_lookup
    ON business.observations (tenant_id, relationship_id, source, target_hash, observed_at DESC);
CREATE INDEX IF NOT EXISTS idx_observations_expiry ON business.observations (expires_at);

CREATE TABLE IF NOT EXISTS business.observation_facts (
    observation_id TEXT NOT NULL REFERENCES business.observations (observation_id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL,
    key TEXT NOT NULL CHECK (key ~ '^[a-z][a-z0-9_.]{1,63}$'),
    value_json JSONB NOT NULL CHECK (octet_length(value_json::text) <= 600),
    provenance TEXT NOT NULL CHECK (provenance IN ('OBSERVED')),
    evidence_ref TEXT NOT NULL CHECK (length(evidence_ref) BETWEEN 1 AND 256),
    google_derived BOOLEAN NOT NULL DEFAULT false,
    retention_days INTEGER CHECK (retention_days IS NULL OR retention_days BETWEEN 1 AND 365),
    expires_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (observation_id, key, evidence_ref),
    CHECK (NOT google_derived OR (retention_days IS NOT NULL AND retention_days <= 30))
);
ALTER TABLE business.observation_facts OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_observation_facts_expiry ON business.observation_facts (expires_at);

CREATE TABLE IF NOT EXISTS business.observation_reads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    source TEXT NOT NULL CHECK (source ~ '^[a-z_]+(\.[a-z_]+)?$'),
    month_start DATE NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('OK', 'REFUSED', 'FAILED')),
    failure_code TEXT CHECK (failure_code IS NULL OR failure_code ~ '^[a-z_]{3,60}$'),
    called_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.observation_reads OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_observation_reads_budget
    ON business.observation_reads (tenant_id, relationship_id, month_start, source);

DO $observation_security$
DECLARE
    target TEXT;
BEGIN
    FOREACH target IN ARRAY ARRAY['observations', 'observation_facts', 'observation_reads'] LOOP
        EXECUTE format('ALTER TABLE business.%I ENABLE ROW LEVEL SECURITY', target);
        EXECUTE format('ALTER TABLE business.%I FORCE ROW LEVEL SECURITY', target);
        EXECUTE format('DROP POLICY IF EXISTS %I ON business.%I', target || '_tenant_isolation', target);
        EXECUTE format(
            'CREATE POLICY %I ON business.%I TO business_app USING (tenant_id = NULLIF(current_setting(''app.current_tenant_id'', TRUE), '''')::UUID) '
            || 'WITH CHECK (tenant_id = NULLIF(current_setting(''app.current_tenant_id'', TRUE), '''')::UUID)',
            target || '_tenant_isolation', target
        );
        EXECUTE format('DROP POLICY IF EXISTS %I ON business.%I', target || '_owner', target);
        EXECUTE format('CREATE POLICY %I ON business.%I TO bp_owner USING (true) WITH CHECK (true)', target || '_owner', target);
        EXECUTE format('REVOKE ALL ON business.%I FROM PUBLIC, business_app', target);
    END LOOP;
END
$observation_security$;
GRANT SELECT, INSERT ON business.observations, business.observation_facts, business.observation_reads TO business_app;

CREATE OR REPLACE FUNCTION business.observation_purge_expired()
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    facts integer;
    observations integer;
    reads integer;
BEGIN
    DELETE FROM business.observation_facts WHERE expires_at < now();
    GET DIAGNOSTICS facts = ROW_COUNT;
    DELETE FROM business.observations WHERE expires_at < now();
    GET DIAGNOSTICS observations = ROW_COUNT;
    DELETE FROM business.observation_reads WHERE called_at < now() - interval '35 days';
    GET DIAGNOSTICS reads = ROW_COUNT;
    RETURN facts + observations + reads;
END
$function$;
REVOKE ALL ON FUNCTION business.observation_purge_expired() FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.observation_purge_expired() TO business_app;
