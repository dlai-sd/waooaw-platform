-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-planner-and-trajectory-build-pack.md section 6.4, 6.5, 6.7 and 6.11 (WC220-R016, WC220-R020, WC220-R025, WC220-R052)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220 6A wiring: the two small stores the trial planner needs and the delivered stores cannot hold. The context fact store is append only and
-- keyed for owner facts, so a declined ask, the last ask put to the owner, the chase periods already declared and the notice of public observation
-- cannot live there. (1) The planner state is one small row per relationship and key that the planner may replace. (2) The trajectory is the planner's
-- own record of each turn, unique on (run, step), so a turn replayed after a crash writes one record and the one-large-moment-a-day count comes from it.
-- A turn record holds identifiers, enumerations and digests only; the writer refuses any text key. Every row belongs to one relationship and is read only
-- when both the tenant and the relationship are set for the transaction. Nothing here holds a credential. The update job wraps this file in one
-- transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.trial_planner_state (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    key TEXT NOT NULL CHECK (key ~ '^[a-z][a-z0-9_.:-]{1,95}$'),
    value_json JSONB NOT NULL CHECK (octet_length(value_json::text) <= 4096),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, key)
);
ALTER TABLE business.trial_planner_state OWNER TO bp_owner;

CREATE TABLE IF NOT EXISTS business.trial_planner_turns (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    run_id UUID NOT NULL,
    step_index INTEGER NOT NULL CHECK (step_index BETWEEN 0 AND 11),
    day_key TEXT NOT NULL CHECK (day_key ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}$'),
    large_moment BOOLEAN NOT NULL DEFAULT false,
    record_json JSONB NOT NULL CHECK (octet_length(record_json::text) <= 16384),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (relationship_id, run_id, step_index)
);
ALTER TABLE business.trial_planner_turns OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_trial_planner_turns_large_day
    ON business.trial_planner_turns (tenant_id, relationship_id, day_key) WHERE large_moment;

-- A recorded turn is never changed; a removal is allowed only inside the retention and erasure functions, as for the context facts.
CREATE OR REPLACE TRIGGER trg_trial_planner_turns_append_only
    BEFORE UPDATE OR DELETE ON business.trial_planner_turns
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

ALTER TABLE business.trial_planner_state ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.trial_planner_state FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS trial_planner_state_relationship_isolation ON business.trial_planner_state;
CREATE POLICY trial_planner_state_relationship_isolation ON business.trial_planner_state TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS trial_planner_state_owner ON business.trial_planner_state;
CREATE POLICY trial_planner_state_owner ON business.trial_planner_state TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.trial_planner_turns ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.trial_planner_turns FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS trial_planner_turns_relationship_isolation ON business.trial_planner_turns;
CREATE POLICY trial_planner_turns_relationship_isolation ON business.trial_planner_turns TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS trial_planner_turns_owner ON business.trial_planner_turns;
CREATE POLICY trial_planner_turns_owner ON business.trial_planner_turns TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.trial_planner_state, business.trial_planner_turns FROM PUBLIC, business_app;
GRANT SELECT, INSERT, UPDATE ON business.trial_planner_state TO business_app;
GRANT SELECT, INSERT ON business.trial_planner_turns TO business_app;

RESET ROLE;
