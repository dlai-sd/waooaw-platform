-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.7 (WC229-R047, CT-L06)
-- Constitutional basis: C-023, C-049, C-059, C-063, FD-22
-- WC-229 (additive, after 99zzzzzzzz-wc229-04): the record that a lesson was applied to a piece of work, written when the turn that cites it is stored (proposal
-- time), before any outcome exists. It holds only the lesson, the work reference and the time; the baseline the later comparison is made against is the result
-- of the lesson's own reconciliation, read through the existing ledger rows, so nothing is copied that could drift. One row per lesson and work item (a replay
-- adds none). Append-only and row-secured by relationship like the ledger; it goes with its lesson when relationship erasure removes the lesson. The update job
-- wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.ledger_lesson_applications (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    lesson_id TEXT NOT NULL REFERENCES business.ledger_lessons (lesson_id) ON DELETE CASCADE,
    work_ref TEXT NOT NULL CHECK (length(work_ref) BETWEEN 1 AND 120),
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, lesson_id, work_ref)
);
CREATE INDEX IF NOT EXISTS idx_ledger_lesson_applications_relationship
    ON business.ledger_lesson_applications (tenant_id, relationship_id, applied_at);

CREATE OR REPLACE TRIGGER trg_ledger_lesson_applications_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_lesson_applications
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

ALTER TABLE business.ledger_lesson_applications ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_lesson_applications FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_lesson_applications_relationship_isolation ON business.ledger_lesson_applications;
CREATE POLICY ledger_lesson_applications_relationship_isolation ON business.ledger_lesson_applications TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_lesson_applications_owner ON business.ledger_lesson_applications;
CREATE POLICY ledger_lesson_applications_owner ON business.ledger_lesson_applications TO bp_owner USING (true) WITH CHECK (true);

GRANT SELECT, INSERT ON business.ledger_lesson_applications TO business_app;

RESET ROLE;
