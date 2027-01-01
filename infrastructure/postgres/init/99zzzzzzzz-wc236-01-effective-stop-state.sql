-- wc177-apply: update
-- Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R019 (F8, story S9)
-- Constitutional basis: C-001, C-005, C-023, C-024, C-059
-- WC-236: the append-only, versioned effective stop state of one relationship. The insert-only latch and the dispatch-stop fence row
-- (constitutional.employment_dispatch_stops) are reused unchanged; this table records, for each relationship, the order of stops and releases so that
-- every consumer reads the CURRENT effective authority: the highest version decides. A fence row with no version is a stop (historical stops stay
-- fenced). A release adds a RELEASED version and never deletes or updates the latch, the fence row or any earlier version; a later stop adds a STOPPED
-- version, so a second emergency after a release is stopped again. A release authority (the evidence of the stop it releases) is single-use. The
-- update job wraps this file in one transaction, so it carries no BEGIN or COMMIT. Idempotent.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

GRANT USAGE ON SCHEMA business TO ai_runtime_app;

CREATE TABLE IF NOT EXISTS business.employment_effective_stop_states (
    tenant_id UUID NOT NULL,
    relationship_ref TEXT NOT NULL,
    state_version BIGINT NOT NULL CHECK (state_version > 0),
    effective_state TEXT NOT NULL CHECK (effective_state IN ('STOPPED', 'RELEASED')),
    authority_ref TEXT NOT NULL CHECK (btrim(authority_ref) <> ''),
    origin_authority_ref TEXT,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_ref, state_version)
);

CREATE UNIQUE INDEX IF NOT EXISTS employment_effective_stop_release_once
    ON business.employment_effective_stop_states (tenant_id, relationship_ref, origin_authority_ref)
    WHERE effective_state = 'RELEASED' AND origin_authority_ref IS NOT NULL;

ALTER TABLE business.employment_effective_stop_states ENABLE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS employment_effective_stop_states_tenant ON business.employment_effective_stop_states;
CREATE POLICY employment_effective_stop_states_tenant ON business.employment_effective_stop_states
USING (tenant_id = nullif(current_setting('app.current_tenant_id', TRUE), '')::UUID)
WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', TRUE), '')::UUID);

CREATE OR REPLACE FUNCTION business.reject_effective_stop_state_mutation() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog AS $$
BEGIN
    RAISE EXCEPTION 'The effective stop state record is append-only' USING ERRCODE = '55000';
END
$$;
DROP TRIGGER IF EXISTS trg_employment_effective_stop_states_append_only ON business.employment_effective_stop_states;
CREATE OR REPLACE TRIGGER trg_employment_effective_stop_states_append_only
    BEFORE UPDATE OR DELETE ON business.employment_effective_stop_states
    FOR EACH ROW EXECUTE FUNCTION business.reject_effective_stop_state_mutation();

REVOKE ALL ON business.employment_effective_stop_states FROM PUBLIC;
GRANT SELECT ON business.employment_effective_stop_states TO ai_runtime_app, constitutional_app, business_app;

-- The ordered append, under the relationship's dispatch lock. Not granted to any runtime login: it is reached only through record_employment_stop_state (which
-- verifies the caller's authority) and the latch insert trigger (the stop itself). A stop while the latest state is STOPPED, and a replay of the same release,
-- return the existing version. A release is refused when nothing is stopped after an earlier release (stale authority) or when its originating stop evidence
-- was already released.
CREATE OR REPLACE FUNCTION business.append_employment_stop_state(
    p_tenant UUID, p_relationship TEXT, p_state TEXT, p_authority_ref TEXT, p_origin_ref TEXT DEFAULT NULL)
RETURNS BIGINT LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE
    v_key TEXT;
    v_version BIGINT;
    v_state TEXT;
BEGIN
    IF p_state NOT IN ('STOPPED', 'RELEASED') THEN
        RAISE EXCEPTION 'Unknown effective stop state' USING ERRCODE = '22023';
    END IF;
    IF coalesce(btrim(p_authority_ref), '') = '' THEN
        RAISE EXCEPTION 'An effective stop state needs an authority reference' USING ERRCODE = '22023';
    END IF;
    PERFORM ai_runtime.lock_employment_dispatch(p_tenant, p_relationship);
    v_key := ai_runtime.employment_dispatch_relationship_key(p_relationship);
    SELECT s.state_version, s.effective_state INTO v_version, v_state
    FROM business.employment_effective_stop_states s
    WHERE s.tenant_id = p_tenant AND s.relationship_ref = v_key
    ORDER BY s.state_version DESC LIMIT 1;
    IF p_state = 'STOPPED' THEN
        IF v_state = 'STOPPED' THEN
            RETURN v_version;
        END IF;
    ELSE
        IF coalesce(btrim(p_origin_ref), '') = '' THEN
            RAISE EXCEPTION 'A release needs the evidence of the stop it releases' USING ERRCODE = '22023';
        END IF;
        IF v_state = 'RELEASED' THEN
            IF EXISTS (SELECT 1 FROM business.employment_effective_stop_states s
                       WHERE s.tenant_id = p_tenant AND s.relationship_ref = v_key
                         AND s.state_version = v_version AND s.origin_authority_ref = p_origin_ref) THEN
                RETURN v_version;
            END IF;
            RAISE EXCEPTION 'Release authority is stale: the relationship is not stopped' USING ERRCODE = '55000';
        END IF;
        IF EXISTS (SELECT 1 FROM business.employment_effective_stop_states s
                   WHERE s.tenant_id = p_tenant AND s.relationship_ref = v_key
                     AND s.effective_state = 'RELEASED' AND s.origin_authority_ref = p_origin_ref) THEN
            RAISE EXCEPTION 'Release authority was already used' USING ERRCODE = '55000';
        END IF;
    END IF;
    INSERT INTO business.employment_effective_stop_states
        (tenant_id, relationship_ref, state_version, effective_state, authority_ref, origin_authority_ref)
    VALUES (p_tenant, v_key, coalesce(v_version, 0) + 1, p_state, btrim(p_authority_ref), nullif(btrim(p_origin_ref), ''));
    RETURN coalesce(v_version, 0) + 1;
END
$$;
REVOKE ALL ON FUNCTION business.append_employment_stop_state(UUID, TEXT, TEXT, TEXT, TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.append_employment_stop_state(UUID, TEXT, TEXT, TEXT, TEXT) TO bp_owner;

-- The one entry for a runtime login. The mutation is checked against the CURRENT stop authority of this tenant and relationship, never against a string the
-- caller supplies alone:
--   * the tenant setting must equal the tenant argument (the setting is what row-level security reads), and the relationship must exist for that tenant;
--   * STOPPED needs that relationship's stop latch (authority = the latch id, or a re-arm of that latch); the Constitutional Engine login, which itself
--     issues stops (including ones with no Business Platform latch), needs only the relationship to exist for the tenant;
--   * RELEASED needs the latch to be EVIDENCE_CONFIRMED with evidence id equal to the origin authority: the evidence of the CURRENT stop. An older stop's
--     evidence, a stop still pending, a relationship with no stop, and a used authority are all refused.
CREATE OR REPLACE FUNCTION business.record_employment_stop_state(
    p_tenant UUID, p_relationship TEXT, p_state TEXT, p_authority_ref TEXT, p_origin_ref TEXT DEFAULT NULL)
RETURNS BIGINT LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
DECLARE
    v_rel UUID;
BEGIN
    IF p_tenant IS DISTINCT FROM nullif(current_setting('app.current_tenant_id', true), '')::uuid THEN
        RAISE EXCEPTION 'Effective stop state tenant context mismatch' USING ERRCODE = '42501';
    END IF;
    v_rel := ai_runtime.employment_dispatch_relationship_key(p_relationship)::uuid;
    IF NOT EXISTS (SELECT 1 FROM business.employment_relationships r
                   WHERE r.tenant_id = p_tenant AND r.relationship_id = v_rel) THEN
        IF p_state = 'STOPPED' AND session_user::text = 'constitutional_app' THEN
            -- A Constitutional Engine stop of a contract that is not a relationship of this tenant has nothing to version: no row is written for it
            -- (its fence row stands on its own) and the stop itself is never failed by this record.
            RETURN 0;
        END IF;
        RAISE EXCEPTION 'No such relationship for this tenant' USING ERRCODE = '42501';
    END IF;
    IF p_state = 'STOPPED' THEN
        IF NOT EXISTS (SELECT 1 FROM business.relationship_emergency_stop_latches l
                       WHERE l.tenant_id = p_tenant AND l.relationship_id = v_rel
                         AND (l.latch_id::text = p_authority_ref OR p_authority_ref LIKE l.latch_id::text || ':rearm:%'))
           AND session_user::text IS DISTINCT FROM 'constitutional_app' THEN
            RAISE EXCEPTION 'No stop authority for this relationship' USING ERRCODE = '42501';
        END IF;
    ELSIF p_state = 'RELEASED' THEN
        IF NOT EXISTS (SELECT 1 FROM business.relationship_emergency_stop_latches l
                       WHERE l.tenant_id = p_tenant AND l.relationship_id = v_rel
                         AND l.state = 'EVIDENCE_CONFIRMED' AND l.evidence_id::text = p_origin_ref) THEN
            RAISE EXCEPTION 'Release authority is not the current stop evidence' USING ERRCODE = '55000';
        END IF;
    END IF;
    RETURN business.append_employment_stop_state(p_tenant, p_relationship, p_state, p_authority_ref, p_origin_ref);
END
$$;
REVOKE ALL ON FUNCTION business.record_employment_stop_state(UUID, TEXT, TEXT, TEXT, TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.record_employment_stop_state(UUID, TEXT, TEXT, TEXT, TEXT)
TO constitutional_app, business_app, bp_owner;

-- The first stop of a relationship (the latch insert) records its STOPPED version beside the fence row, in the same statement.
CREATE OR REPLACE FUNCTION business.fence_employment_dispatch_on_stop()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog AS $$
BEGIN
    PERFORM ai_runtime.lock_employment_dispatch(NEW.tenant_id, NEW.relationship_id::text);
    INSERT INTO constitutional.employment_dispatch_stops (tenant_id, relationship_ref)
    VALUES (NEW.tenant_id, NEW.relationship_id::text) ON CONFLICT DO NOTHING;
    PERFORM business.append_employment_stop_state(NEW.tenant_id, NEW.relationship_id::text, 'STOPPED', NEW.latch_id::text);
    RETURN NEW;
END
$$;
