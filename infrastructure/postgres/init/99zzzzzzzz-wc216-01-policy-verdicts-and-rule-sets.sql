-- wc177-apply: update
-- Implements: architecture/reference/components/dma-group-i-consent-policy-build-pack.md section 4.3 and section 6 (WC216-R003, WC216-R022, WC216-R024, WC216-R025, WC216-R027)
-- Constitutional basis: C-023, C-049, C-059, C-062, C-063, ADR-067
-- WC-216 (pack I): two append-only tables. policy_rule_sets holds the versioned rule sets the Founder publishes (data, never code); a
-- published version is never edited and a rule set without a counsel status does not exist. policy_verdicts holds what the policy check
-- decided for one exact artifact digest, with the rule-set version it was decided under; a later check is a new row. Neither table
-- holds a credential or a customer's message text. A verdict belongs to one relationship and is read only when the tenant and the
-- relationship are set for the transaction. A rule set is platform data: a transaction that has a tenant set (every call on behalf of
-- a customer) reads only published and retired versions and can write none; only the administration path, which sets no tenant, writes.
-- The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE OR REPLACE FUNCTION business.wc216_append_only()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
END
$function$;

-- A rule set changes only by moving forward: DRAFT to PUBLISHED (with its publish time), PUBLISHED to RETIRED. Nothing else moves.
CREATE OR REPLACE FUNCTION business.wc216_rule_set_guard()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF NEW.rule_set_id IS DISTINCT FROM OLD.rule_set_id
        OR NEW.name IS DISTINCT FROM OLD.name
        OR NEW.version IS DISTINCT FROM OLD.version
        OR NEW.counsel_status IS DISTINCT FROM OLD.counsel_status
        OR NEW.body_json IS DISTINCT FROM OLD.body_json
        OR NEW.owner IS DISTINCT FROM OLD.owner
        OR NEW.text_digest IS DISTINCT FROM OLD.text_digest
        OR NEW.created_at IS DISTINCT FROM OLD.created_at THEN
        RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF OLD.status = 'DRAFT' AND NEW.status = 'PUBLISHED' AND NEW.published_at IS NOT NULL THEN
        RETURN NEW;
    END IF;
    IF OLD.status = 'PUBLISHED' AND NEW.status = 'RETIRED' AND NEW.published_at IS NOT DISTINCT FROM OLD.published_at THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
END
$function$;

CREATE TABLE IF NOT EXISTS business.policy_rule_sets (
    rule_set_id UUID NOT NULL PRIMARY KEY,
    name TEXT NOT NULL CHECK (name ~ '^[a-z][a-z0-9._-]{2,63}$'),
    version TEXT NOT NULL CHECK (version ~ '^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$'),
    status TEXT NOT NULL CHECK (status IN ('DRAFT', 'PUBLISHED', 'RETIRED')),
    counsel_status TEXT NOT NULL CHECK (counsel_status IN ('NOT_REVIEWED', 'REVIEWED')),
    body_json JSONB NOT NULL CHECK (jsonb_typeof(body_json) = 'object' AND octet_length(body_json::text) <= 262144),
    owner TEXT NOT NULL CHECK (length(owner) BETWEEN 1 AND 128),
    published_at TIMESTAMPTZ,
    text_digest CHAR(64) NOT NULL CHECK (text_digest ~ '^[0-9a-f]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT policy_rule_sets_name_version_key UNIQUE (name, version),
    CONSTRAINT policy_rule_sets_published_has_time CHECK (status = 'DRAFT' OR published_at IS NOT NULL)
);
ALTER TABLE business.policy_rule_sets OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_policy_rule_sets_published
    ON business.policy_rule_sets (name, status, published_at DESC);

CREATE TABLE IF NOT EXISTS business.policy_verdicts (
    verdict_id UUID NOT NULL PRIMARY KEY,
    seq BIGINT GENERATED ALWAYS AS IDENTITY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    artifact_id UUID NOT NULL,
    artifact_digest CHAR(64) NOT NULL CHECK (artifact_digest ~ '^[0-9a-f]{64}$'),
    rule_set_version TEXT NOT NULL CHECK (rule_set_version ~ '^[A-Za-z0-9][A-Za-z0-9._-]{0,31}$'),
    revision INTEGER NOT NULL CHECK (revision >= 1),
    verdict TEXT NOT NULL CHECK (verdict IN ('ALLOW', 'ALLOW_WITH_CHANGES', 'HOLD_FOR_OWNER', 'BLOCK')),
    checks_json JSONB NOT NULL CHECK (octet_length(checks_json::text) <= 65536),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    supersedes_verdict_id UUID,
    CONSTRAINT policy_verdicts_digest_version_revision_key
        UNIQUE (tenant_id, relationship_id, artifact_digest, rule_set_version, revision)
);
ALTER TABLE business.policy_verdicts OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_policy_verdicts_digest
    ON business.policy_verdicts (tenant_id, relationship_id, artifact_digest, seq DESC);
CREATE INDEX IF NOT EXISTS idx_policy_verdicts_artifact
    ON business.policy_verdicts (tenant_id, relationship_id, artifact_id);

CREATE OR REPLACE TRIGGER trg_policy_rule_sets_guard
    BEFORE UPDATE OR DELETE ON business.policy_rule_sets
    FOR EACH ROW EXECUTE FUNCTION business.wc216_rule_set_guard();
CREATE OR REPLACE TRIGGER trg_policy_verdicts_append_only
    BEFORE UPDATE OR DELETE ON business.policy_verdicts
    FOR EACH ROW EXECUTE FUNCTION business.wc216_append_only();

ALTER TABLE business.policy_verdicts ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.policy_verdicts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS policy_verdicts_relationship_isolation ON business.policy_verdicts;
CREATE POLICY policy_verdicts_relationship_isolation ON business.policy_verdicts TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS policy_verdicts_owner ON business.policy_verdicts;
CREATE POLICY policy_verdicts_owner ON business.policy_verdicts TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.policy_rule_sets ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.policy_rule_sets FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS policy_rule_sets_read ON business.policy_rule_sets;
CREATE POLICY policy_rule_sets_read ON business.policy_rule_sets FOR SELECT TO business_app
    USING (status <> 'DRAFT' OR NULLIF(current_setting('app.current_tenant_id', TRUE), '') IS NULL);
DROP POLICY IF EXISTS policy_rule_sets_admin_insert ON business.policy_rule_sets;
CREATE POLICY policy_rule_sets_admin_insert ON business.policy_rule_sets FOR INSERT TO business_app
    WITH CHECK (NULLIF(current_setting('app.current_tenant_id', TRUE), '') IS NULL);
DROP POLICY IF EXISTS policy_rule_sets_admin_update ON business.policy_rule_sets;
CREATE POLICY policy_rule_sets_admin_update ON business.policy_rule_sets FOR UPDATE TO business_app
    USING (NULLIF(current_setting('app.current_tenant_id', TRUE), '') IS NULL)
    WITH CHECK (NULLIF(current_setting('app.current_tenant_id', TRUE), '') IS NULL);
DROP POLICY IF EXISTS policy_rule_sets_owner ON business.policy_rule_sets;
CREATE POLICY policy_rule_sets_owner ON business.policy_rule_sets TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.policy_rule_sets, business.policy_verdicts FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.policy_verdicts TO business_app;
GRANT SELECT, INSERT ON business.policy_rule_sets TO business_app;
GRANT UPDATE (status, published_at) ON business.policy_rule_sets TO business_app;
