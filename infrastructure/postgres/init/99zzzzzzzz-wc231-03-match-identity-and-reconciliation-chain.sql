-- wc177-apply: update
-- Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R006, WC231-R007, WC231-R008, WC231-R010
-- Constitutional basis: C-023, C-049, C-059, C-063, FD-22, ADR-068 Amendment 1 (accepted by the Founder 2026-12-27)
-- WC-231 (additive, after 99zzzzzzzz-wc231-02): what a prediction, result or lesson is about (goal id and revision, population, work item, observation window,
-- and for a lesson the metric and unit) is kept beside the record in ledger_match_identities, and a governed successor of a reconciliation is kept in
-- ledger_reconciliation_chain. Neither table changes an existing row or column. A reconciliation has at most one successor (no fork: the supersedes column is
-- unique) and the original is never changed. Both tables are append-only and row-secured by relationship like the ledger. When a ledger row is removed by the
-- WC-213 relationship erasure, its identity and chain rows go with it. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.ledger_match_identities (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('prediction', 'result', 'lesson')),
    record_id TEXT NOT NULL CHECK (length(record_id) BETWEEN 1 AND 100),
    identity JSONB NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, kind, record_id)
);

CREATE TABLE IF NOT EXISTS business.ledger_reconciliation_chain (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    reconciliation_id TEXT PRIMARY KEY REFERENCES business.ledger_reconciliations (reconciliation_id) ON DELETE CASCADE,
    supersedes_reconciliation_id TEXT NOT NULL REFERENCES business.ledger_reconciliations (reconciliation_id) ON DELETE CASCADE,
    reason TEXT NOT NULL CHECK (length(reason) BETWEEN 1 AND 300),
    governed_by TEXT NOT NULL CHECK (length(governed_by) BETWEEN 1 AND 200),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (reconciliation_id <> supersedes_reconciliation_id)
);
CREATE UNIQUE INDEX IF NOT EXISTS uidx_ledger_reconciliation_chain_no_fork
    ON business.ledger_reconciliation_chain (supersedes_reconciliation_id);

CREATE TABLE IF NOT EXISTS business.ledger_governed_comparisons (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    goal_id TEXT NOT NULL CHECK (length(goal_id) BETWEEN 1 AND 100),
    from_revision INTEGER NOT NULL CHECK (from_revision >= 0),
    to_revision INTEGER NOT NULL CHECK (to_revision >= 0),
    reason TEXT NOT NULL CHECK (length(reason) BETWEEN 1 AND 300),
    governed_by TEXT NOT NULL CHECK (governed_by ~ '^owner:.{1,120}$'),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, goal_id, from_revision, to_revision),
    CHECK (from_revision <> to_revision)
);

-- A figure the owner was shown (so a later correction of it is owed to them), the correction obligation that creates, and every attempt to tell the owner. All
-- three are content-free (reconciliation ids and closed words). An obligation is delivered only when an attempt says DELIVERED, which the delivery code records
-- only after the notice was really accepted by the alert machinery; a FAILED or REFUSED attempt leaves the obligation pending for a retry.
CREATE TABLE IF NOT EXISTS business.ledger_figures_shown (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    reconciliation_id TEXT NOT NULL REFERENCES business.ledger_reconciliations (reconciliation_id) ON DELETE CASCADE,
    shown_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, reconciliation_id)
);
CREATE TABLE IF NOT EXISTS business.ledger_correction_obligations (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    successor_reconciliation_id TEXT NOT NULL REFERENCES business.ledger_reconciliations (reconciliation_id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, successor_reconciliation_id)
);
CREATE TABLE IF NOT EXISTS business.ledger_correction_attempts (
    attempt_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    successor_reconciliation_id TEXT NOT NULL REFERENCES business.ledger_reconciliations (reconciliation_id) ON DELETE CASCADE,
    outcome TEXT NOT NULL CHECK (outcome IN ('DELIVERED', 'FAILED', 'REFUSED')),
    error_code TEXT CHECK (error_code IS NULL OR error_code ~ '^[A-Z0-9_]{1,64}$'),
    alert_ref TEXT CHECK (alert_ref IS NULL OR length(alert_ref) <= 100),
    attempted_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
-- At most one DELIVERED attempt per obligation: a second delivery of the same logical notice is impossible at the database.
CREATE UNIQUE INDEX IF NOT EXISTS uidx_ledger_correction_attempts_delivered
    ON business.ledger_correction_attempts (tenant_id, relationship_id, successor_reconciliation_id) WHERE outcome = 'DELIVERED';
CREATE INDEX IF NOT EXISTS idx_ledger_correction_attempts_obligation
    ON business.ledger_correction_attempts (tenant_id, relationship_id, successor_reconciliation_id, attempted_at DESC);

CREATE OR REPLACE TRIGGER trg_ledger_match_identities_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_match_identities
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_ledger_reconciliation_chain_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_reconciliation_chain
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_ledger_governed_comparisons_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_governed_comparisons
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_ledger_figures_shown_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_figures_shown
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_ledger_correction_obligations_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_correction_obligations
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_ledger_correction_attempts_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_correction_attempts
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

ALTER TABLE business.ledger_figures_shown ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_figures_shown FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_figures_shown_relationship_isolation ON business.ledger_figures_shown;
CREATE POLICY ledger_figures_shown_relationship_isolation ON business.ledger_figures_shown TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_figures_shown_owner ON business.ledger_figures_shown;
CREATE POLICY ledger_figures_shown_owner ON business.ledger_figures_shown TO bp_owner USING (true) WITH CHECK (true);
ALTER TABLE business.ledger_correction_obligations ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_correction_obligations FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_correction_obligations_relationship_isolation ON business.ledger_correction_obligations;
CREATE POLICY ledger_correction_obligations_relationship_isolation ON business.ledger_correction_obligations TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_correction_obligations_owner ON business.ledger_correction_obligations;
CREATE POLICY ledger_correction_obligations_owner ON business.ledger_correction_obligations TO bp_owner USING (true) WITH CHECK (true);
ALTER TABLE business.ledger_correction_attempts ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_correction_attempts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_correction_attempts_relationship_isolation ON business.ledger_correction_attempts;
CREATE POLICY ledger_correction_attempts_relationship_isolation ON business.ledger_correction_attempts TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_correction_attempts_owner ON business.ledger_correction_attempts;
CREATE POLICY ledger_correction_attempts_owner ON business.ledger_correction_attempts TO bp_owner USING (true) WITH CHECK (true);

-- The delivery worker has no relationship in hand, so it asks the database (as the retention job does) which obligations are still pending across relationships:
-- not delivered, and not attempted within the retry interval. It returns identifiers only; the worker then works inside each relationship's own scope.
CREATE OR REPLACE FUNCTION business.wc231_pending_correction_obligations(p_limit integer, p_retry_after interval)
RETURNS TABLE (tenant_id uuid, relationship_id uuid, successor_reconciliation_id text, attempts bigint)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT o.tenant_id, o.relationship_id, o.successor_reconciliation_id,
           (SELECT count(*) FROM business.ledger_correction_attempts a
             WHERE a.tenant_id = o.tenant_id AND a.relationship_id = o.relationship_id AND a.successor_reconciliation_id = o.successor_reconciliation_id) AS attempts
      FROM business.ledger_correction_obligations o
     WHERE NOT EXISTS (SELECT 1 FROM business.ledger_correction_attempts a
                        WHERE a.tenant_id = o.tenant_id AND a.relationship_id = o.relationship_id
                          AND a.successor_reconciliation_id = o.successor_reconciliation_id AND a.outcome = 'DELIVERED')
       AND NOT EXISTS (SELECT 1 FROM business.ledger_correction_attempts a
                        WHERE a.tenant_id = o.tenant_id AND a.relationship_id = o.relationship_id
                          AND a.successor_reconciliation_id = o.successor_reconciliation_id AND a.attempted_at > now() - p_retry_after)
     ORDER BY o.created_at, o.successor_reconciliation_id
     LIMIT LEAST(GREATEST(p_limit, 1), 500)
$function$;
REVOKE ALL ON FUNCTION business.wc231_pending_correction_obligations(integer, interval) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc231_pending_correction_obligations(integer, interval) TO business_app;

ALTER TABLE business.ledger_governed_comparisons ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_governed_comparisons FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_governed_comparisons_relationship_isolation ON business.ledger_governed_comparisons;
CREATE POLICY ledger_governed_comparisons_relationship_isolation ON business.ledger_governed_comparisons TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_governed_comparisons_owner ON business.ledger_governed_comparisons;
CREATE POLICY ledger_governed_comparisons_owner ON business.ledger_governed_comparisons TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.ledger_match_identities ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_match_identities FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_match_identities_relationship_isolation ON business.ledger_match_identities;
CREATE POLICY ledger_match_identities_relationship_isolation ON business.ledger_match_identities TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_match_identities_owner ON business.ledger_match_identities;
CREATE POLICY ledger_match_identities_owner ON business.ledger_match_identities TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.ledger_reconciliation_chain ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_reconciliation_chain FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_reconciliation_chain_relationship_isolation ON business.ledger_reconciliation_chain;
CREATE POLICY ledger_reconciliation_chain_relationship_isolation ON business.ledger_reconciliation_chain TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_reconciliation_chain_owner ON business.ledger_reconciliation_chain;
CREATE POLICY ledger_reconciliation_chain_owner ON business.ledger_reconciliation_chain TO bp_owner USING (true) WITH CHECK (true);

-- Relationship erasure removes ledger rows through the WC-213 function; the identity and chain rows of a removed row go with it, so none is left orphaned.
CREATE OR REPLACE FUNCTION business.wc231_ledger_row_deleted()
RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_TABLE_NAME = 'ledger_predictions' THEN
        -- Governed comparisons name goal revisions of the relationship, not one prediction; they are removed when the relationship's ledger rows are (the only way a prediction is deleted).
        DELETE FROM business.ledger_governed_comparisons WHERE tenant_id = OLD.tenant_id AND relationship_id = OLD.relationship_id;
        DELETE FROM business.ledger_match_identities WHERE tenant_id = OLD.tenant_id AND relationship_id = OLD.relationship_id AND kind = 'prediction' AND record_id = OLD.prediction_id;
    ELSIF TG_TABLE_NAME = 'ledger_results' THEN
        DELETE FROM business.ledger_match_identities WHERE tenant_id = OLD.tenant_id AND relationship_id = OLD.relationship_id AND kind = 'result' AND record_id = OLD.result_id;
    ELSIF TG_TABLE_NAME = 'ledger_lessons' THEN
        DELETE FROM business.ledger_match_identities WHERE tenant_id = OLD.tenant_id AND relationship_id = OLD.relationship_id AND kind = 'lesson' AND record_id = OLD.lesson_id;
    ELSIF TG_TABLE_NAME = 'ledger_reconciliations' THEN
        NULL; -- the chain rows of a removed reconciliation are removed by the cascade of their foreign keys
    END IF;
    RETURN NULL;
END
$function$;
REVOKE ALL ON FUNCTION business.wc231_ledger_row_deleted() FROM PUBLIC;
CREATE OR REPLACE TRIGGER trg_ledger_predictions_identity_cleanup
    AFTER DELETE ON business.ledger_predictions FOR EACH ROW EXECUTE FUNCTION business.wc231_ledger_row_deleted();
CREATE OR REPLACE TRIGGER trg_ledger_results_identity_cleanup
    AFTER DELETE ON business.ledger_results FOR EACH ROW EXECUTE FUNCTION business.wc231_ledger_row_deleted();
CREATE OR REPLACE TRIGGER trg_ledger_lessons_identity_cleanup
    AFTER DELETE ON business.ledger_lessons FOR EACH ROW EXECUTE FUNCTION business.wc231_ledger_row_deleted();

RESET ROLE;
GRANT SELECT, INSERT ON business.ledger_match_identities, business.ledger_reconciliation_chain, business.ledger_governed_comparisons,
    business.ledger_figures_shown, business.ledger_correction_obligations, business.ledger_correction_attempts TO business_app;
