-- wc177-apply: update
-- Implements: adr/ADR-074-amendment-2-autonomous-event-reasoning-standing-authority.md decisions 2, 5, 6, 7, 9, 10 (WC-229)
-- Constitutional basis: C-001, C-023, C-043, C-059, C-063, ADR-066 Addendum 2
-- WC-229 (additive, after 99zzzzzzzz-wc229-02): the customer's delegation of autonomy as an append-only, revisioned history (standing_authority_events); the
-- unique claim of every trigger record by exactly one dispatch (autonomous_trigger_claims); and the dispatches themselves (autonomous_dispatches). A trigger
-- record can be claimed once: the primary key refuses a second claim through a different batch, whatever the concurrency. A dispatch identity is unique per
-- attempt. Everything is content-free (identifiers and closed words) and row-secured by relationship. The update job wraps this file in one transaction.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.standing_authority_events (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    revision INTEGER NOT NULL CHECK (revision >= 1),
    state TEXT NOT NULL CHECK (state IN ('ACTIVE', 'PAUSED', 'REVOKED')),
    captured_via TEXT NOT NULL CHECK (captured_via IN ('EMPLOYMENT_ACCEPTANCE', 'OWNER_SETTING')),
    acceptance_ref TEXT CHECK (acceptance_ref IS NULL OR length(acceptance_ref) BETWEEN 1 AND 200),
    actor_id UUID NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, revision)
);

CREATE TABLE IF NOT EXISTS business.autonomous_dispatches (
    dispatch_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    trigger_identity TEXT NOT NULL CHECK (trigger_identity ~ '^sha256:[0-9a-f]{64}$'),
    attempt INTEGER NOT NULL CHECK (attempt >= 1),
    authority_revision INTEGER NOT NULL CHECK (authority_revision >= 1),
    lineage_id TEXT NOT NULL CHECK (length(lineage_id) BETWEEN 1 AND 100),
    stage INTEGER NOT NULL CHECK (stage >= 0),
    state TEXT NOT NULL CHECK (state IN ('CLAIMED', 'DISPATCHED', 'COMPLETED', 'NO_ACTION', 'REFUSED', 'REVOKED')),
    code TEXT CHECK (code IS NULL OR code ~ '^[A-Z0-9_]{1,64}$'),
    reservation_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, relationship_id, trigger_identity, attempt)
);
CREATE INDEX IF NOT EXISTS idx_autonomous_dispatches_window
    ON business.autonomous_dispatches (tenant_id, relationship_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_autonomous_dispatches_lineage
    ON business.autonomous_dispatches (tenant_id, relationship_id, lineage_id);

CREATE TABLE IF NOT EXISTS business.autonomous_trigger_claims (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    record_kind TEXT NOT NULL CHECK (record_kind IN ('OBSERVATION_RESULT', 'EXECUTION_RESULT', 'BUSINESS_EVENT', 'LEARNED_EVIDENCE', 'SCHEDULER_TICK')),
    record_id TEXT NOT NULL CHECK (record_id ~ '^[A-Za-z0-9][A-Za-z0-9_.:-]{3,63}$'),
    trigger_identity TEXT NOT NULL,
    dispatch_id UUID NOT NULL REFERENCES business.autonomous_dispatches (dispatch_id),
    claimed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, record_kind, record_id)
);

CREATE OR REPLACE TRIGGER trg_standing_authority_events_append_only
    BEFORE UPDATE OR DELETE ON business.standing_authority_events
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_autonomous_trigger_claims_append_only
    BEFORE UPDATE OR DELETE ON business.autonomous_trigger_claims
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

ALTER TABLE business.standing_authority_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.standing_authority_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS standing_authority_events_relationship_isolation ON business.standing_authority_events;
CREATE POLICY standing_authority_events_relationship_isolation ON business.standing_authority_events TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS standing_authority_events_owner ON business.standing_authority_events;
CREATE POLICY standing_authority_events_owner ON business.standing_authority_events TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.autonomous_dispatches ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.autonomous_dispatches FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS autonomous_dispatches_relationship_isolation ON business.autonomous_dispatches;
CREATE POLICY autonomous_dispatches_relationship_isolation ON business.autonomous_dispatches TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS autonomous_dispatches_owner ON business.autonomous_dispatches;
CREATE POLICY autonomous_dispatches_owner ON business.autonomous_dispatches TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.autonomous_trigger_claims ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.autonomous_trigger_claims FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS autonomous_trigger_claims_relationship_isolation ON business.autonomous_trigger_claims;
CREATE POLICY autonomous_trigger_claims_relationship_isolation ON business.autonomous_trigger_claims TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS autonomous_trigger_claims_owner ON business.autonomous_trigger_claims;
CREATE POLICY autonomous_trigger_claims_owner ON business.autonomous_trigger_claims TO bp_owner USING (true) WITH CHECK (true);

GRANT SELECT, INSERT ON business.standing_authority_events, business.autonomous_trigger_claims, business.autonomous_dispatches TO business_app;
GRANT UPDATE (state, code, reservation_id, updated_at) ON business.autonomous_dispatches TO business_app;

RESET ROLE;
