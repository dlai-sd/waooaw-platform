-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-trial-pass-proposal.md (WC220-R016, WC220-R018, WC220-R067)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220 8B trial model pass: one small table that remembers each pass Business Platform minted, so that a pass is minted once per turn and is accepted once.
-- A pass holds identifiers, the paise ceiling, the mandate digest and the mandate itself (the same shape as a resolved mandate, which carries no secret and no
-- message text). Each row belongs to one relationship and is read only when both the tenant and the relationship are set for the transaction. The update job
-- wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.trial_model_passes (
    pass_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    turn_id TEXT NOT NULL CHECK (length(turn_id) BETWEEN 1 AND 96),
    reservation_id UUID NOT NULL,
    ceiling_paise BIGINT NOT NULL CHECK (ceiling_paise BETWEEN 1 AND 20000),
    mandate_digest TEXT NOT NULL CHECK (mandate_digest ~ '^sha256:[0-9a-f]{64}$'),
    mandate_json JSONB NOT NULL CHECK (octet_length(mandate_json::text) <= 16384),
    expires_at TIMESTAMPTZ NOT NULL,
    state TEXT NOT NULL DEFAULT 'MINTED',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    consumed_at TIMESTAMPTZ
);
ALTER TABLE business.trial_model_passes OWNER TO bp_owner;

DO $pass_constraints$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'trial_model_passes_state_values' AND conrelid = 'business.trial_model_passes'::regclass
    ) THEN
        ALTER TABLE business.trial_model_passes
            ADD CONSTRAINT trial_model_passes_state_values CHECK (state IN ('MINTED', 'CONSUMED'));
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'trial_model_passes_turn_unique' AND conrelid = 'business.trial_model_passes'::regclass
    ) THEN
        ALTER TABLE business.trial_model_passes
            ADD CONSTRAINT trial_model_passes_turn_unique UNIQUE (tenant_id, relationship_id, turn_id);
    END IF;
END
$pass_constraints$;

CREATE INDEX IF NOT EXISTS idx_trial_model_passes_relationship
    ON business.trial_model_passes (tenant_id, relationship_id, created_at);

ALTER TABLE business.trial_model_passes ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.trial_model_passes FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS trial_model_passes_relationship_isolation ON business.trial_model_passes;
CREATE POLICY trial_model_passes_relationship_isolation ON business.trial_model_passes TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS trial_model_passes_owner ON business.trial_model_passes;
CREATE POLICY trial_model_passes_owner ON business.trial_model_passes TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.trial_model_passes FROM PUBLIC, business_app;
GRANT SELECT, INSERT, UPDATE ON business.trial_model_passes TO business_app;

RESET ROLE;
