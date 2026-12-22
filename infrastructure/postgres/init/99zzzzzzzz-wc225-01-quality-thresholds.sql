-- wc177-apply: update
-- Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md section 5.2
-- Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R017, WC225-R018, WC225-R021
-- Constitutional basis: C-049, C-059, C-063
-- WC-225 (pull request C): the Founder-tunable quality thresholds. quality_threshold_overrides holds at most one value per professional
-- type (or '*'), threshold key and language; quality_threshold_events is the append-only, hash-chained audit of every change (who, old,
-- new, why, when); quality_threshold_snapshots records every exported value set by digest and chain head so a qualification can prove it
-- was judged under a value set the platform knows. No table holds a secret. The update job wraps this file in one transaction, so it
-- carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE SEQUENCE IF NOT EXISTS business.quality_threshold_set_version_seq AS BIGINT START WITH 1;
ALTER SEQUENCE business.quality_threshold_set_version_seq OWNER TO bp_owner;

CREATE TABLE IF NOT EXISTS business.quality_threshold_overrides (
    professional_type_id TEXT NOT NULL CHECK (professional_type_id = '*' OR professional_type_id ~ '^[a-z][a-z0-9_]{1,99}$'),
    threshold_key TEXT NOT NULL CHECK (threshold_key ~ '^[a-z][a-z0-9_]{2,63}$'),
    language TEXT NOT NULL DEFAULT '*' CHECK (language IN ('*', 'en', 'hi', 'mr')),
    value NUMERIC NOT NULL,
    accepted BOOLEAN NOT NULL DEFAULT false,
    changed_by TEXT NOT NULL CHECK (length(changed_by) BETWEEN 1 AND 128),
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (professional_type_id, threshold_key, language)
);
ALTER TABLE business.quality_threshold_overrides OWNER TO bp_owner;

CREATE TABLE IF NOT EXISTS business.quality_threshold_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id UUID NOT NULL,
    professional_type_id TEXT NOT NULL CHECK (professional_type_id = '*' OR professional_type_id ~ '^[a-z][a-z0-9_]{1,99}$'),
    threshold_key TEXT NOT NULL CHECK (threshold_key ~ '^[a-z][a-z0-9_]{2,63}$'),
    language TEXT NOT NULL DEFAULT '*' CHECK (language IN ('*', 'en', 'hi', 'mr')),
    action TEXT NOT NULL CHECK (action IN ('SET', 'CLEAR', 'ACCEPT')),
    old_value NUMERIC,
    new_value NUMERIC,
    reason TEXT NOT NULL CHECK (length(reason) BETWEEN 3 AND 300),
    changed_by TEXT NOT NULL CHECK (length(changed_by) BETWEEN 1 AND 128),
    loosening BOOLEAN NOT NULL DEFAULT false,
    loosening_acknowledged BOOLEAN NOT NULL DEFAULT false,
    set_version BIGINT NOT NULL CHECK (set_version >= 1),
    prev_hash TEXT NOT NULL CHECK (prev_hash = '' OR prev_hash ~ '^[0-9a-f]{64}$'),
    row_hash TEXT NOT NULL CHECK (row_hash ~ '^[0-9a-f]{64}$'),
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((action = 'CLEAR') = (new_value IS NULL)),
    CHECK (NOT loosening OR loosening_acknowledged)
);
ALTER TABLE business.quality_threshold_events OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_quality_threshold_events_request
    ON business.quality_threshold_events (request_id);
CREATE UNIQUE INDEX IF NOT EXISTS uidx_quality_threshold_events_version
    ON business.quality_threshold_events (set_version);
CREATE INDEX IF NOT EXISTS idx_quality_threshold_events_slot
    ON business.quality_threshold_events (professional_type_id, threshold_key, changed_at DESC);

CREATE TABLE IF NOT EXISTS business.quality_threshold_snapshots (
    snapshot_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    set_version BIGINT NOT NULL,
    chain_head TEXT NOT NULL CHECK (chain_head = '' OR chain_head ~ '^[0-9a-f]{64}$'),
    digest TEXT NOT NULL CHECK (digest ~ '^[0-9a-f]{64}$'),
    scope TEXT NOT NULL CHECK (length(scope) BETWEEN 1 AND 128),
    exported_by TEXT NOT NULL CHECK (length(exported_by) BETWEEN 1 AND 128),
    exported_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.quality_threshold_snapshots OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_quality_threshold_snapshots_digest
    ON business.quality_threshold_snapshots (digest);

CREATE OR REPLACE FUNCTION business.guard_quality_threshold_append_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Quality threshold events and snapshots are append-only' USING ERRCODE = '55000';
END $$;

CREATE OR REPLACE TRIGGER quality_threshold_events_append_only
    BEFORE UPDATE OR DELETE ON business.quality_threshold_events
    FOR EACH ROW EXECUTE FUNCTION business.guard_quality_threshold_append_only();

CREATE OR REPLACE TRIGGER quality_threshold_snapshots_append_only
    BEFORE UPDATE OR DELETE ON business.quality_threshold_snapshots
    FOR EACH ROW EXECUTE FUNCTION business.guard_quality_threshold_append_only();

REVOKE ALL ON business.quality_threshold_overrides FROM PUBLIC, business_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON business.quality_threshold_overrides TO business_app;
REVOKE ALL ON business.quality_threshold_events FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.quality_threshold_events TO business_app;
REVOKE ALL ON business.quality_threshold_snapshots FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.quality_threshold_snapshots TO business_app;
REVOKE ALL ON SEQUENCE business.quality_threshold_set_version_seq FROM PUBLIC, business_app;
GRANT USAGE ON SEQUENCE business.quality_threshold_set_version_seq TO business_app;
