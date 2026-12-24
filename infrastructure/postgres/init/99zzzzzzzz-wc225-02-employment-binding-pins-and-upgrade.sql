-- wc177-apply: update
-- Implements: architecture/reference/components/professional-intelligence-7-isolation-qualification-and-release-build-pack.md section 4 SD-24, SD-25
-- Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R056, WC225-R057, WC225-R061
-- Constitutional basis: C-049, C-059, C-063
-- WC-225 (pull request F): the elements of a relationship's version binding that the admission does not carry (prompt layers, domain
-- blocks, context schema, tool registry digest, model profile, cost policy) are pinned in an append-only table, written at hire and at
-- each authorised upgrade. The immutable-binding trigger stays; its one exception is the upgrade function below, which records the
-- upgrade row first and then raises a transaction-local flag. The trigger honours the flag only when a matching upgrade row was
-- recorded by this same transaction, so a session that sets the flag by hand changes nothing. There is no bulk upgrade function and no
-- secret in any table. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.employment_relationship_pins (
    pin_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    pin_set_id UUID NOT NULL,
    element TEXT NOT NULL CHECK (
        element IN ('PROMPT_LAYER', 'DOMAIN_BLOCK', 'CONTEXT_SCHEMA', 'TOOL_REGISTRY', 'MODEL_PROFILE', 'COST_POLICY')
    ),
    ref TEXT NOT NULL CHECK (length(ref) BETWEEN 1 AND 200),
    digest TEXT CHECK (digest IS NULL OR digest ~ '^sha256:[0-9a-f]{64}$'),
    pinned_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    source TEXT NOT NULL CHECK (source IN ('HIRE', 'UPGRADE', 'ROLLBACK')),
    FOREIGN KEY (tenant_id, relationship_id) REFERENCES business.employment_relationships (tenant_id, relationship_id)
);
ALTER TABLE business.employment_relationship_pins OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_employment_relationship_pins_set
    ON business.employment_relationship_pins (relationship_id, pin_set_id, element, ref);
CREATE INDEX IF NOT EXISTS idx_employment_relationship_pins_relationship
    ON business.employment_relationship_pins (tenant_id, relationship_id, pinned_at DESC);

CREATE TABLE IF NOT EXISTS business.employment_relationship_upgrades (
    upgrade_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    from_admission_id UUID NOT NULL REFERENCES business.agent_admissions (admission_id),
    to_admission_id UUID NOT NULL REFERENCES business.agent_admissions (admission_id),
    kind TEXT NOT NULL CHECK (kind IN ('UPGRADE', 'ROLLBACK')),
    requested_by TEXT NOT NULL CHECK (length(requested_by) BETWEEN 1 AND 128),
    approved_by TEXT NOT NULL CHECK (length(approved_by) BETWEEN 1 AND 128),
    change_summary TEXT NOT NULL CHECK (length(change_summary) BETWEEN 10 AND 500),
    reversible_until TIMESTAMPTZ NOT NULL,
    at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (tenant_id, relationship_id) REFERENCES business.employment_relationships (tenant_id, relationship_id),
    CHECK (from_admission_id <> to_admission_id)
);
ALTER TABLE business.employment_relationship_upgrades OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_employment_relationship_upgrades_relationship
    ON business.employment_relationship_upgrades (tenant_id, relationship_id, at DESC);

CREATE OR REPLACE FUNCTION business.guard_employment_binding_append_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Employment relationship pins and upgrades are append-only' USING ERRCODE = '55000';
END $$;

CREATE OR REPLACE TRIGGER employment_relationship_pins_append_only
    BEFORE UPDATE OR DELETE ON business.employment_relationship_pins
    FOR EACH ROW EXECUTE FUNCTION business.guard_employment_binding_append_only();
CREATE OR REPLACE TRIGGER employment_relationship_pins_no_truncate
    BEFORE TRUNCATE ON business.employment_relationship_pins
    FOR EACH STATEMENT EXECUTE FUNCTION business.guard_employment_binding_append_only();
CREATE OR REPLACE TRIGGER employment_relationship_upgrades_append_only
    BEFORE UPDATE OR DELETE ON business.employment_relationship_upgrades
    FOR EACH ROW EXECUTE FUNCTION business.guard_employment_binding_append_only();
CREATE OR REPLACE TRIGGER employment_relationship_upgrades_no_truncate
    BEFORE TRUNCATE ON business.employment_relationship_upgrades
    FOR EACH STATEMENT EXECUTE FUNCTION business.guard_employment_binding_append_only();

ALTER TABLE business.employment_relationship_pins ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.employment_relationship_pins FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS employment_relationship_pins_tenant_isolation ON business.employment_relationship_pins;
CREATE POLICY employment_relationship_pins_tenant_isolation ON business.employment_relationship_pins TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS employment_relationship_pins_owner ON business.employment_relationship_pins;
CREATE POLICY employment_relationship_pins_owner ON business.employment_relationship_pins TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.employment_relationship_upgrades ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.employment_relationship_upgrades FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS employment_relationship_upgrades_tenant_isolation ON business.employment_relationship_upgrades;
CREATE POLICY employment_relationship_upgrades_tenant_isolation ON business.employment_relationship_upgrades TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS employment_relationship_upgrades_owner ON business.employment_relationship_upgrades;
CREATE POLICY employment_relationship_upgrades_owner ON business.employment_relationship_upgrades TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.employment_relationship_pins FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.employment_relationship_pins TO business_app;
REVOKE ALL ON business.employment_relationship_upgrades FROM PUBLIC, business_app;
GRANT SELECT ON business.employment_relationship_upgrades TO business_app;

-- The trigger of 31-agent-instance-binding.sql, additively: the admission id and version may change only inside an authorised upgrade,
-- proven by an upgrade row recorded in this transaction for exactly this change. Every other change is refused as before.
CREATE OR REPLACE FUNCTION business.validate_agent_instance_binding()
RETURNS TRIGGER
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, business
AS $$
DECLARE
    authorised BOOLEAN := FALSE;
BEGIN
    IF TG_OP = 'UPDATE' AND (
        NEW.agent_instance_id IS DISTINCT FROM OLD.agent_instance_id
        OR NEW.agent_instance_minted_at IS DISTINCT FROM OLD.agent_instance_minted_at
        OR NEW.professional_admission_id IS DISTINCT FROM OLD.professional_admission_id
        OR NEW.professional_type IS DISTINCT FROM OLD.professional_type
        OR NEW.professional_version IS DISTINCT FROM OLD.professional_version
    ) THEN
        IF COALESCE(current_setting('waooaw.agent_binding_upgrade', TRUE), '') = 'on'
            AND NEW.agent_instance_id IS NOT DISTINCT FROM OLD.agent_instance_id
            AND NEW.agent_instance_minted_at IS NOT DISTINCT FROM OLD.agent_instance_minted_at
            AND NEW.professional_type IS NOT DISTINCT FROM OLD.professional_type
            AND OLD.professional_admission_id IS NOT NULL
            AND NEW.professional_admission_id IS NOT NULL THEN
            SELECT EXISTS (
                SELECT 1
                FROM business.employment_relationship_upgrades AS upgrade
                WHERE upgrade.tenant_id = OLD.tenant_id
                  AND upgrade.relationship_id = OLD.relationship_id
                  AND upgrade.from_admission_id = OLD.professional_admission_id
                  AND upgrade.to_admission_id = NEW.professional_admission_id
                  AND upgrade.at = transaction_timestamp()
            ) INTO authorised;
        END IF;
        IF NOT authorised THEN
            RAISE EXCEPTION 'agent instance binding is immutable';
        END IF;
    END IF;
    IF NEW.professional_admission_id IS NOT NULL AND NOT EXISTS (
        SELECT 1
        FROM business.agent_admissions AS admission
        WHERE admission.admission_id = NEW.professional_admission_id
          AND admission.professional_type_id = NEW.professional_type
          AND admission.professional_version = NEW.professional_version
          AND admission.state = 'ACTIVE'
    ) THEN
        RAISE EXCEPTION 'agent instance requires an active matching professional admission';
    END IF;
    RETURN NEW;
END;
$$;

-- The only way to change a binding. One relationship per call (there is no bulk form). p_pins is a JSON array of
-- {element, ref, digest} for the new pin set. A rollback is a second recorded upgrade back to the previous admission and is allowed
-- only while the upgrade it undoes is reversible.
CREATE OR REPLACE FUNCTION business.upgrade_agent_instance_binding(
    p_tenant UUID,
    p_relationship UUID,
    p_to_admission UUID,
    p_kind TEXT,
    p_requested_by TEXT,
    p_approved_by TEXT,
    p_change_summary TEXT,
    p_reversible_until TIMESTAMPTZ,
    p_pins JSONB
)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = pg_catalog, business
AS $function$
DECLARE
    v_from UUID;
    v_type TEXT;
    v_to_version TEXT;
    v_upgrade UUID := gen_random_uuid();
    v_pin JSONB;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID THEN
        RAISE EXCEPTION 'tenant_scope_mismatch' USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF p_kind NOT IN ('UPGRADE', 'ROLLBACK') THEN
        RAISE EXCEPTION 'upgrade_kind_invalid' USING ERRCODE = '22023';
    END IF;
    IF p_pins IS NULL OR jsonb_typeof(p_pins) <> 'array' THEN
        RAISE EXCEPTION 'upgrade_pins_invalid' USING ERRCODE = '22023';
    END IF;
    IF NULLIF(trim(p_requested_by), '') IS NULL OR NULLIF(trim(p_approved_by), '') IS NULL THEN
        RAISE EXCEPTION 'upgrade_requires_request_and_approval' USING ERRCODE = '22023';
    END IF;
    IF length(trim(COALESCE(p_change_summary, ''))) < 10 THEN
        RAISE EXCEPTION 'upgrade_requires_change_summary' USING ERRCODE = '22023';
    END IF;
    IF p_reversible_until IS NULL OR p_reversible_until <= now() THEN
        RAISE EXCEPTION 'upgrade_reversible_until_invalid' USING ERRCODE = '22023';
    END IF;

    SELECT relationship.professional_admission_id, relationship.professional_type
    INTO v_from, v_type
    FROM business.employment_relationships AS relationship
    WHERE relationship.tenant_id = p_tenant AND relationship.relationship_id = p_relationship
    FOR UPDATE;
    IF NOT FOUND OR v_from IS NULL THEN
        RAISE EXCEPTION 'upgrade_relationship_not_bound' USING ERRCODE = '22023';
    END IF;

    SELECT admission.professional_version
    INTO v_to_version
    FROM business.agent_admissions AS admission
    WHERE admission.tenant_id = p_tenant
      AND admission.admission_id = p_to_admission
      AND admission.professional_type_id = v_type
      AND admission.state = 'ACTIVE';
    IF v_to_version IS NULL OR p_to_admission = v_from THEN
        RAISE EXCEPTION 'upgrade_target_not_active_or_same' USING ERRCODE = '22023';
    END IF;

    IF p_kind = 'ROLLBACK' AND NOT EXISTS (
        SELECT 1
        FROM business.employment_relationship_upgrades AS prior
        WHERE prior.tenant_id = p_tenant
          AND prior.relationship_id = p_relationship
          AND prior.from_admission_id = p_to_admission
          AND prior.to_admission_id = v_from
          AND prior.reversible_until > now()
    ) THEN
        RAISE EXCEPTION 'rollback_not_available' USING ERRCODE = '22023';
    END IF;

    INSERT INTO business.employment_relationship_upgrades (
        upgrade_id, tenant_id, relationship_id, from_admission_id, to_admission_id, kind,
        requested_by, approved_by, change_summary, reversible_until, at
    )
    VALUES (
        v_upgrade, p_tenant, p_relationship, v_from, p_to_admission, p_kind,
        trim(p_requested_by), trim(p_approved_by), trim(p_change_summary), p_reversible_until, transaction_timestamp()
    );

    PERFORM set_config('waooaw.agent_binding_upgrade', 'on', TRUE);
    UPDATE business.employment_relationships
    SET professional_admission_id = p_to_admission,
        professional_version = v_to_version
    WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    PERFORM set_config('waooaw.agent_binding_upgrade', 'off', TRUE);

    FOR v_pin IN SELECT value FROM jsonb_array_elements(p_pins) LOOP
        INSERT INTO business.employment_relationship_pins (
            tenant_id, relationship_id, pin_set_id, element, ref, digest, pinned_at, source
        )
        VALUES (
            p_tenant, p_relationship, v_upgrade, v_pin ->> 'element', v_pin ->> 'ref', NULLIF(v_pin ->> 'digest', ''),
            transaction_timestamp(), p_kind
        );
    END LOOP;
    RETURN v_upgrade;
END
$function$;
REVOKE ALL ON FUNCTION business.upgrade_agent_instance_binding(
    UUID, UUID, UUID, TEXT, TEXT, TEXT, TEXT, TIMESTAMPTZ, JSONB
) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.upgrade_agent_instance_binding(
    UUID, UUID, UUID, TEXT, TEXT, TEXT, TEXT, TIMESTAMPTZ, JSONB
) TO business_app;

RESET ROLE;
