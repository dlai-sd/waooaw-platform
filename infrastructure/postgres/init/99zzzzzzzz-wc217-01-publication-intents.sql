-- wc177-apply: update
-- Implements: work-contracts/WC-217-publishing-hands-and-skills.md WC217-R003, WC217-R004, WC217-R008 (pack G section 6)
-- Constitutional basis: C-023, C-026, C-059, C-062, C-063
-- WC-217 (publish pipeline): one intent store for every executor family and an append-only history of each intent. An intent is unique
-- on (tenant_id, idempotency_key), so the same request twice is one post and the same key with another request hash is a conflict before
-- any provider call. The intent holds states, opaque provider references, a digest and a code, never a caption, a token or a secret;
-- step_ref names the provider step already made (for example an Instagram container) so a resume never repeats it. Every row belongs to
-- one relationship and is read only when the tenant is set for the transaction (and the relationship, when the caller knows it).
-- The reconciliation worker has no tenant, so it lists RECONCILING intents through one definer function and then works each intent in
-- its own scoped transaction. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.publication_intents (
    intent_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    operation_family TEXT NOT NULL CHECK (operation_family ~ '^[A-Z][A-Z0-9_]{2,31}$'),
    operation TEXT NOT NULL CHECK (operation ~ '^[a-z][a-z0-9_.]{2,63}$'),
    idempotency_key TEXT NOT NULL CHECK (char_length(idempotency_key) BETWEEN 8 AND 128),
    canonical_request_hash TEXT NOT NULL CHECK (canonical_request_hash ~ '^[0-9a-f]{64}$'),
    state TEXT NOT NULL CHECK (
        state IN (
            'REQUESTED', 'VALIDATING', 'BLOCKED', 'ACCEPTED', 'DISPATCHING', 'RECONCILING', 'PUBLISHED', 'FAILED',
            'OUTCOME_UNKNOWN', 'STOPPED', 'CORRECTION_REQUIRED', 'DELETE_PENDING', 'DELETED'
        )
    ),
    step_ref TEXT CHECK (char_length(step_ref) <= 2000),
    provider_correlation TEXT CHECK (char_length(provider_correlation) <= 128),
    publication_ref TEXT CHECK (char_length(publication_ref) <= 128),
    receipt_digest TEXT CHECK (receipt_digest ~ '^[0-9a-f]{64}$'),
    code TEXT CHECK (char_length(code) <= 64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, idempotency_key)
);
ALTER TABLE business.publication_intents OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_publication_intents_family_state
    ON business.publication_intents (operation_family, state, updated_at);
CREATE INDEX IF NOT EXISTS idx_publication_intents_relationship
    ON business.publication_intents (tenant_id, relationship_id, created_at DESC);

CREATE TABLE IF NOT EXISTS business.publication_events (
    event_id UUID PRIMARY KEY,
    intent_id UUID NOT NULL,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    state TEXT NOT NULL CHECK (char_length(state) BETWEEN 1 AND 32),
    code TEXT CHECK (char_length(code) <= 64),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.publication_events OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_publication_events_intent
    ON business.publication_events (tenant_id, intent_id, recorded_at);

CREATE OR REPLACE FUNCTION business.wc217_publication_events_append_only()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
END
$function$;

CREATE OR REPLACE TRIGGER trg_publication_events_append_only
    BEFORE UPDATE OR DELETE ON business.publication_events
    FOR EACH ROW EXECUTE FUNCTION business.wc217_publication_events_append_only();

ALTER TABLE business.publication_intents ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.publication_intents FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS publication_intents_isolation ON business.publication_intents;
CREATE POLICY publication_intents_isolation ON business.publication_intents TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND (NULLIF(current_setting('app.current_relationship_id', TRUE), '') IS NULL
            OR relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID))
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND (NULLIF(current_setting('app.current_relationship_id', TRUE), '') IS NULL
            OR relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID));
DROP POLICY IF EXISTS publication_intents_owner ON business.publication_intents;
CREATE POLICY publication_intents_owner ON business.publication_intents TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.publication_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.publication_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS publication_events_isolation ON business.publication_events;
CREATE POLICY publication_events_isolation ON business.publication_events TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND (NULLIF(current_setting('app.current_relationship_id', TRUE), '') IS NULL
            OR relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID))
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND (NULLIF(current_setting('app.current_relationship_id', TRUE), '') IS NULL
            OR relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID));
DROP POLICY IF EXISTS publication_events_owner ON business.publication_events;
CREATE POLICY publication_events_owner ON business.publication_events TO bp_owner USING (true) WITH CHECK (true);

-- The worker's list across tenants: only intents that wait for the provider, bounded. It returns the rows and changes nothing.
CREATE OR REPLACE FUNCTION business.publication_intents_reconciling(p_family TEXT)
RETURNS SETOF business.publication_intents
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT * FROM business.publication_intents
    WHERE operation_family = p_family AND state = 'RECONCILING'
    ORDER BY updated_at
    LIMIT 200
$function$;
REVOKE ALL ON FUNCTION business.publication_intents_reconciling(TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.publication_intents_reconciling(TEXT) TO business_app;

REVOKE ALL ON business.publication_intents, business.publication_events FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.publication_intents TO business_app;
GRANT UPDATE (state, step_ref, provider_correlation, publication_ref, receipt_digest, code, updated_at)
    ON business.publication_intents TO business_app;
GRANT SELECT, INSERT ON business.publication_events TO business_app;
