-- wc177-apply: update
-- Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R034, WC213-R036, WC213-R037, WC213-R038, WC213-R040, WC213-R041, WC213-R042, WC213-R043
-- Constitutional basis: C-023, C-049, C-059, C-062, C-063, FD-21, FD-22, ADR-068
-- WC-213 (pack L): the improvement ledger. A prediction is a range with a confidence and a horizon; a result is written only by
-- the platform from an independent event and is never an agent statement; a reconciliation is computed, never supplied; a
-- lesson is read before the next run. Every row is append-only (an update is refused, a delete is allowed only inside the
-- erasure and retention functions of file 05, which append a deletion record) and belongs to one relationship, read only when
-- both the tenant and the relationship are set for the transaction. The ledger keeps metrics and ids, not message text.
-- Benchmarks hold public figures only, each with a source and a date; no column can carry a customer's figure.
-- The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.ledger_predictions (
    prediction_id TEXT PRIMARY KEY CHECK (prediction_id ~ '^pr_[a-z0-9]{8,40}$'),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    skill_id TEXT NOT NULL CHECK (skill_id ~ '^[A-Za-z0-9_.-]{1,100}$'),
    skill_version TEXT CHECK (skill_version IS NULL OR length(skill_version) BETWEEN 1 AND 40),
    operation TEXT CHECK (operation IS NULL OR operation ~ '^[A-Za-z0-9_.-]{1,100}$'),
    invocation_id TEXT CHECK (invocation_id IS NULL OR length(invocation_id) BETWEEN 1 AND 100),
    metric TEXT NOT NULL CHECK (metric ~ '^[a-z][a-z0-9_]{1,63}$'),
    low NUMERIC(18, 4) NOT NULL,
    high NUMERIC(18, 4) NOT NULL,
    unit TEXT NOT NULL CHECK (unit ~ '^[a-z][a-z0-9_ /%-]{0,39}$'),
    confidence TEXT NOT NULL CHECK (confidence IN ('low', 'medium', 'high')),
    horizon_days INTEGER NOT NULL CHECK (horizon_days BETWEEN 1 AND 365),
    basis JSONB NOT NULL CHECK (jsonb_typeof(basis) = 'array' AND octet_length(basis::text) <= 1200),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (high > low)
);
ALTER TABLE business.ledger_predictions OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_ledger_predictions_metric
    ON business.ledger_predictions (tenant_id, relationship_id, metric, created_at);

CREATE TABLE IF NOT EXISTS business.ledger_results (
    result_id TEXT PRIMARY KEY CHECK (result_id ~ '^rs_[a-z0-9]{8,40}$'),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    event_id TEXT NOT NULL CHECK (length(event_id) BETWEEN 1 AND 100),
    sequence BIGINT NOT NULL CHECK (sequence >= 0),
    metric TEXT NOT NULL CHECK (metric ~ '^[a-z][a-z0-9_]{1,63}$'),
    value NUMERIC(18, 4) NOT NULL,
    unit TEXT NOT NULL CHECK (unit ~ '^[a-z][a-z0-9_ /%-]{0,39}$'),
    measured_at TIMESTAMPTZ NOT NULL,
    source TEXT NOT NULL CHECK (length(source) BETWEEN 1 AND 120),
    work_item_id TEXT NOT NULL CHECK (length(work_item_id) BETWEEN 1 AND 100),
    evidence_id TEXT NOT NULL CHECK (length(evidence_id) BETWEEN 1 AND 100),
    derivation TEXT NOT NULL CHECK (derivation = 'INDEPENDENT'),
    prediction_missing BOOLEAN NOT NULL DEFAULT false,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.ledger_results OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_ledger_results_event
    ON business.ledger_results (tenant_id, relationship_id, event_id, sequence);
CREATE INDEX IF NOT EXISTS idx_ledger_results_metric
    ON business.ledger_results (tenant_id, relationship_id, metric, measured_at);

CREATE TABLE IF NOT EXISTS business.ledger_reconciliations (
    reconciliation_id TEXT PRIMARY KEY CHECK (reconciliation_id ~ '^rc_[a-z0-9]{8,40}$'),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    prediction_id TEXT NOT NULL REFERENCES business.ledger_predictions (prediction_id),
    result_id TEXT NOT NULL REFERENCES business.ledger_results (result_id),
    in_range BOOLEAN NOT NULL,
    error_size NUMERIC(18, 4) NOT NULL,
    computed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (in_range = (error_size = 0))
);
ALTER TABLE business.ledger_reconciliations OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_ledger_reconciliations_pair
    ON business.ledger_reconciliations (prediction_id, result_id);
CREATE INDEX IF NOT EXISTS idx_ledger_reconciliations_relationship
    ON business.ledger_reconciliations (tenant_id, relationship_id, computed_at);

CREATE TABLE IF NOT EXISTS business.ledger_lessons (
    lesson_id TEXT PRIMARY KEY CHECK (lesson_id ~ '^ls_[a-z0-9]{8,40}$'),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    skill_id TEXT NOT NULL CHECK (skill_id ~ '^[A-Za-z0-9_.-]{1,100}$'),
    lesson_text TEXT NOT NULL CHECK (length(lesson_text) BETWEEN 1 AND 400),
    hypothesis TEXT CHECK (hypothesis IS NULL OR length(hypothesis) <= 300),
    outcome TEXT CHECK (outcome IS NULL OR length(outcome) <= 300),
    created_from_reconciliation_id TEXT REFERENCES business.ledger_reconciliations (reconciliation_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.ledger_lessons OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_ledger_lessons_skill
    ON business.ledger_lessons (tenant_id, relationship_id, skill_id, created_at DESC);

-- Public figures only. There is no tenant or relationship column, so no customer's figure has anywhere to live (FD-22).
CREATE TABLE IF NOT EXISTS business.benchmarks (
    benchmark_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    domain TEXT NOT NULL CHECK (domain ~ '^[a-z][a-z0-9_]{1,63}$'),
    city TEXT CHECK (city IS NULL OR length(city) BETWEEN 1 AND 80),
    metric TEXT NOT NULL CHECK (metric ~ '^[a-z][a-z0-9_]{1,63}$'),
    value_low NUMERIC(18, 4),
    value_high NUMERIC(18, 4),
    value_text TEXT NOT NULL CHECK (length(value_text) BETWEEN 1 AND 200),
    source TEXT NOT NULL CHECK (length(source) BETWEEN 1 AND 200),
    source_date DATE NOT NULL,
    retrieved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (value_low IS NULL OR value_high IS NULL OR value_high >= value_low)
);
ALTER TABLE business.benchmarks OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_benchmarks_lookup ON business.benchmarks (domain, metric, city);

CREATE OR REPLACE TRIGGER trg_ledger_predictions_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_predictions
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_ledger_results_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_results
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_ledger_reconciliations_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_reconciliations
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_ledger_lessons_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_lessons
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

ALTER TABLE business.ledger_predictions ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_predictions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_predictions_relationship_isolation ON business.ledger_predictions;
CREATE POLICY ledger_predictions_relationship_isolation ON business.ledger_predictions TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_predictions_owner ON business.ledger_predictions;
CREATE POLICY ledger_predictions_owner ON business.ledger_predictions TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.ledger_results ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_results FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_results_relationship_isolation ON business.ledger_results;
CREATE POLICY ledger_results_relationship_isolation ON business.ledger_results TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_results_owner ON business.ledger_results;
CREATE POLICY ledger_results_owner ON business.ledger_results TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.ledger_reconciliations ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_reconciliations FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_reconciliations_relationship_isolation ON business.ledger_reconciliations;
CREATE POLICY ledger_reconciliations_relationship_isolation ON business.ledger_reconciliations TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_reconciliations_owner ON business.ledger_reconciliations;
CREATE POLICY ledger_reconciliations_owner ON business.ledger_reconciliations TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.ledger_lessons ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_lessons FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_lessons_relationship_isolation ON business.ledger_lessons;
CREATE POLICY ledger_lessons_relationship_isolation ON business.ledger_lessons TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_lessons_owner ON business.ledger_lessons;
CREATE POLICY ledger_lessons_owner ON business.ledger_lessons TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.ledger_predictions, business.ledger_results, business.ledger_reconciliations,
    business.ledger_lessons, business.benchmarks FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.ledger_predictions, business.ledger_results, business.ledger_reconciliations,
    business.ledger_lessons TO business_app;
GRANT SELECT ON business.benchmarks TO business_app;
