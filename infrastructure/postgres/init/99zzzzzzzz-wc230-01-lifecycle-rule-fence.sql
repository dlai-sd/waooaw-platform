-- wc177-apply: update
-- Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R010 (rollback never deletes billing events or refunds; consent-safe rollback fence)
-- Constitutional basis: C-034, C-038, C-059
-- WC-230 (additive): the lifecycle rule that governed one termination, kept beside its period, append-only. WC230_V2 is the corrected rule (service ends at the
-- request instant with a pro rata refund; or an explicit election to keep service to the period end). Once a period carries this mark it stays governed by that
-- rule: switching the conformance setting off does not reinterpret, rewrite or delete what was decided, and nothing here deletes a billing event, a refund or a
-- period. The row cannot be updated or deleted, so a rollback cannot erase the fact that the corrected rule applied. The update job wraps this file in one
-- transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.relationship_period_rule_marks (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    period_start TIMESTAMPTZ NOT NULL,
    rule_version TEXT NOT NULL CHECK (rule_version IN ('WC230_V2', 'WC230_V2_ELECTED_PERIOD_END')),
    command_id UUID NOT NULL,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, period_start)
);

CREATE OR REPLACE FUNCTION business.reject_period_rule_mark_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'A lifecycle rule mark is append-only' USING ERRCODE = '55000';
END
$$;
CREATE OR REPLACE TRIGGER trg_period_rule_marks_append_only
    BEFORE UPDATE OR DELETE ON business.relationship_period_rule_marks
    FOR EACH ROW EXECUTE FUNCTION business.reject_period_rule_mark_mutation();

REVOKE ALL ON business.relationship_period_rule_marks FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.relationship_period_rule_marks TO wbe_app;
