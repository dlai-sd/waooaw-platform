-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.7 (WC229-R047; the work a lesson was applied to was actually executed)
-- Constitutional basis: C-023, C-049, C-059, C-063
-- WC-229 (additive, after 99zzzzzzzz-wc229-05): the append-only record that the work an application was made for was executed, written only from an authoritative execution receipt. One row per
-- (relationship, work reference); the first execution reference stands and a repeat is ignored. Row-secured by relationship like the applications. The update job wraps this file in one transaction.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.ledger_lesson_application_executions (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    work_ref TEXT NOT NULL CHECK (length(work_ref) BETWEEN 1 AND 120),
    execution_ref TEXT NOT NULL CHECK (length(execution_ref) BETWEEN 1 AND 200),
    executed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, work_ref)
);

CREATE OR REPLACE TRIGGER trg_ledger_lesson_application_executions_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_lesson_application_executions
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

ALTER TABLE business.ledger_lesson_application_executions ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_lesson_application_executions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_lesson_application_executions_relationship_isolation ON business.ledger_lesson_application_executions;
CREATE POLICY ledger_lesson_application_executions_relationship_isolation ON business.ledger_lesson_application_executions TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_lesson_application_executions_owner ON business.ledger_lesson_application_executions;
CREATE POLICY ledger_lesson_application_executions_owner ON business.ledger_lesson_application_executions TO bp_owner USING (true) WITH CHECK (true);

GRANT SELECT, INSERT ON business.ledger_lesson_application_executions TO business_app;

RESET ROLE;
