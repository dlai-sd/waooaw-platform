-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md sections 6.4 to 6.8 and
--   architecture/reference/components/ai-native-trial-journey-and-entry-build-pack.md section 6.6 (WC220-R031 to WC220-R035, WC220-R048, WC220-R055, WC220-R057)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220: the Business Platform tables of the end of a trial and the hire. They are platform-operated like platform_switch_overrides: a
-- platform job (the purge, the queue release, the Founder board) reads them across tenants, so they carry no row security and every
-- service filters by tenant itself. None holds a secret, a customer message or business text.
--   trial_hire_links          the hire relationship that came from a trial (fromTrialId), and how
--   trial_carry_over_links    what was carried from the trial relationship into the hire relationship, by reference, once per item
--   trial_retention           a trial that ended: when it ended and until when the picture is kept; PURGED after the purge job ran
--   trial_admission_queue     a trial start held back by the daily ceiling or the Founder pause, in order, with an honest end
--   trial_funnel_events       bounded funnel events J0 to J8: a name, a step, a domain tag and a path tag, never a person
-- The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.trial_hire_links (
    tenant_id UUID NOT NULL,
    hire_relationship_id UUID NOT NULL,
    trial_id UUID NOT NULL,
    trial_relationship_id UUID NOT NULL,
    link_kind TEXT NOT NULL CHECK (link_kind IN ('TRIAL_CONVERSION', 'RETURN_WITHIN_RETENTION')),
    linked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, hire_relationship_id)
);
CREATE INDEX IF NOT EXISTS idx_trial_hire_links_trial
    ON business.trial_hire_links (tenant_id, trial_id);
ALTER TABLE business.trial_hire_links OWNER TO bp_owner;
REVOKE ALL ON business.trial_hire_links FROM PUBLIC;
GRANT SELECT, INSERT ON business.trial_hire_links TO business_app;

CREATE TABLE IF NOT EXISTS business.trial_carry_over_links (
    tenant_id UUID NOT NULL,
    trial_relationship_id UUID NOT NULL,
    hire_relationship_id UUID NOT NULL,
    item_kind TEXT NOT NULL CHECK (item_kind IN ('FACT', 'PREVIEW', 'LESSON')),
    source_ref TEXT NOT NULL CHECK (length(source_ref) BETWEEN 1 AND 256),
    carried_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, trial_relationship_id, hire_relationship_id, item_kind, source_ref)
);
ALTER TABLE business.trial_carry_over_links OWNER TO bp_owner;
REVOKE ALL ON business.trial_carry_over_links FROM PUBLIC;
GRANT SELECT, INSERT ON business.trial_carry_over_links TO business_app;

CREATE TABLE IF NOT EXISTS business.trial_retention (
    tenant_id UUID NOT NULL,
    trial_relationship_id UUID NOT NULL,
    trial_id UUID NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    retain_until TIMESTAMPTZ NOT NULL,
    state TEXT NOT NULL DEFAULT 'RETAINED' CHECK (state IN ('RETAINED', 'HIRED', 'PURGED')),
    purged_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, trial_relationship_id),
    CHECK (retain_until >= ends_at),
    CHECK ((state = 'PURGED') = (purged_at IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS idx_trial_retention_due
    ON business.trial_retention (retain_until) WHERE state = 'RETAINED';
ALTER TABLE business.trial_retention OWNER TO bp_owner;
REVOKE ALL ON business.trial_retention FROM PUBLIC;
GRANT SELECT, INSERT, UPDATE ON business.trial_retention TO business_app;

CREATE TABLE IF NOT EXISTS business.trial_admission_queue (
    queue_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    acquisition_intent_id UUID NOT NULL UNIQUE,
    professional_type VARCHAR(64) NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('CEILING_REACHED', 'PAUSED', 'CEILING_UNREADABLE')),
    status TEXT NOT NULL DEFAULT 'QUEUED' CHECK (status IN ('QUEUED', 'READY', 'ADMITTED', 'ENDED')),
    queued_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    ready_at TIMESTAMPTZ,
    admitted_at TIMESTAMPTZ,
    ended_at TIMESTAMPTZ,
    CHECK (expires_at > queued_at)
);
CREATE INDEX IF NOT EXISTS idx_trial_admission_queue_order
    ON business.trial_admission_queue (queued_at) WHERE status IN ('QUEUED', 'READY');
ALTER TABLE business.trial_admission_queue OWNER TO bp_owner;
REVOKE ALL ON business.trial_admission_queue FROM PUBLIC;
GRANT SELECT, INSERT, UPDATE ON business.trial_admission_queue TO business_app;

CREATE TABLE IF NOT EXISTS business.trial_funnel_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_name TEXT NOT NULL CHECK (event_name ~ '^[a-z][a-z0-9_]{2,47}$'),
    step TEXT NOT NULL CHECK (step ~ '^J[0-8]_[A-Z_]{3,20}$'),
    domain_tag TEXT CHECK (domain_tag IS NULL OR domain_tag ~ '^[a-z][a-z0-9_]{1,47}$'),
    path_tag TEXT CHECK (path_tag IS NULL OR path_tag ~ '^[A-Z][A-Z_]{2,31}$'),
    occurred_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_trial_funnel_events_window
    ON business.trial_funnel_events (occurred_at, event_name);
ALTER TABLE business.trial_funnel_events OWNER TO bp_owner;
REVOKE ALL ON business.trial_funnel_events FROM PUBLIC;
GRANT SELECT, INSERT ON business.trial_funnel_events TO business_app;

-- The purge of a trial that ended without a hire removes its previews the way the delivered erasure removes facts and ledger rows: in one
-- step that appends a deletion record naming the table and the count, never the content.
CREATE OR REPLACE FUNCTION business.wc220_purge_trial_previews(p_tenant UUID, p_relationship UUID, p_asof TIMESTAMPTZ)
RETURNS INTEGER
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    removed INTEGER;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID THEN
        RAISE EXCEPTION 'tenant_scope_mismatch' USING ERRCODE = 'insufficient_privilege';
    END IF;
    DELETE FROM business.conversation_output_declarations
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS removed = ROW_COUNT;
    INSERT INTO business.memory_deletion_records (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
    VALUES (p_tenant, p_relationship, 'RETENTION', 'conversation_output_declarations', removed, 'trial-retention-purge', p_asof);
    RETURN removed;
END
$function$;
REVOKE ALL ON FUNCTION business.wc220_purge_trial_previews(UUID, UUID, TIMESTAMPTZ) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc220_purge_trial_previews(UUID, UUID, TIMESTAMPTZ) TO business_app;

RESET ROLE;
