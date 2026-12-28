-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.6 (WC229-R046; serving lesson metadata)
-- Constitutional basis: C-023, C-049, C-059, C-063, FD-22
-- WC-229 (additive, after 99zzzzzzzz-wc229-05): what is asserted about a lesson beyond its text, each assertion its own append-only row: its kind, until when it is valid, the basis on which
-- it claims a cause, and that a later lesson supersedes it or contradicts it. Nothing here is a lesson text (that stays in the erasable payload store), nothing is inferred (an absent
-- assertion is absent, never a default), and a lesson that is erased takes its assertions with it. Row-secured by relationship like the ledger. The update job wraps this file in one
-- transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.ledger_lesson_assertions (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    lesson_id TEXT NOT NULL REFERENCES business.ledger_lessons (lesson_id) ON DELETE CASCADE,
    assertion TEXT NOT NULL CHECK (assertion IN ('KIND', 'VALID_UNTIL', 'CAUSAL_BASIS', 'SUPERSEDED_BY', 'CONTRADICTED_BY')),
    assertion_value TEXT NOT NULL CHECK (length(assertion_value) BETWEEN 1 AND 80),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, lesson_id, assertion, assertion_value)
);
CREATE INDEX IF NOT EXISTS idx_ledger_lesson_assertions_relationship
    ON business.ledger_lesson_assertions (tenant_id, relationship_id, lesson_id);

CREATE OR REPLACE TRIGGER trg_ledger_lesson_assertions_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_lesson_assertions
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

ALTER TABLE business.ledger_lesson_assertions ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_lesson_assertions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_lesson_assertions_relationship_isolation ON business.ledger_lesson_assertions;
CREATE POLICY ledger_lesson_assertions_relationship_isolation ON business.ledger_lesson_assertions TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_lesson_assertions_owner ON business.ledger_lesson_assertions;
CREATE POLICY ledger_lesson_assertions_owner ON business.ledger_lesson_assertions TO bp_owner USING (true) WITH CHECK (true);

GRANT SELECT, INSERT ON business.ledger_lesson_assertions TO business_app;

RESET ROLE;
