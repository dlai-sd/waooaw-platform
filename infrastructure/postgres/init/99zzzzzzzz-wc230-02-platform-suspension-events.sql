-- wc177-apply: update
-- Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (a suspension the platform caused is recorded with its evidence, append-only)
-- Constitutional basis: C-034, C-038, C-059
-- WC-230 (additive): the start and the end of a suspension that the platform caused, each its own row, with the evidence reference that shows it. The rows cannot be updated or
-- deleted, so the record that the platform was at fault cannot be erased or softened afterwards. The credit owed for such a suspension (the time beyond the first 24 hours, to the
-- second) is computed from these rows and issued by the counsel-gated credit mechanism (WC230-S07); nothing here issues, refunds or deletes anything. The update job wraps this
-- file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.platform_suspension_events (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    suspension_id UUID NOT NULL,
    event TEXT NOT NULL CHECK (event IN ('STARTED', 'ENDED')),
    occurred_at TIMESTAMPTZ NOT NULL,
    evidence_ref TEXT NOT NULL CHECK (length(btrim(evidence_ref)) BETWEEN 1 AND 200),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, suspension_id, event)
);

CREATE OR REPLACE FUNCTION business.reject_platform_suspension_event_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'A platform suspension event is append-only' USING ERRCODE = '55000';
END
$$;
CREATE OR REPLACE TRIGGER trg_platform_suspension_events_append_only
    BEFORE UPDATE OR DELETE ON business.platform_suspension_events
    FOR EACH ROW EXECUTE FUNCTION business.reject_platform_suspension_event_mutation();

REVOKE ALL ON business.platform_suspension_events FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.platform_suspension_events TO wbe_app;
