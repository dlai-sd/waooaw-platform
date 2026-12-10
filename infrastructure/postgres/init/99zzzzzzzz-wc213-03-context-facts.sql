-- wc177-apply: update
-- Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R027, WC213-R029, WC213-R030, WC213-R034, WC213-R035, WC213-R036, WC213-R045
-- Constitutional basis: C-023, C-059, C-062, C-063, FD-21, FD-22, ADR-068
-- WC-213 (packs B and L): the customer context store. A fact the owner said and a fact the platform observed are two rows with
-- their own provenance, so neither overwrites the other. Only the platform and the owner's own chat can write a row (there is
-- no agent writer value). Rows are append-only: an update is refused, and a delete is allowed only inside the retention and
-- erasure functions of file 05, which also append a deletion record. Every row belongs to one relationship and is read only
-- when both the tenant and the relationship are set for the transaction. Nothing here holds a credential. The update job wraps
-- this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE OR REPLACE FUNCTION business.wc213_append_only()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_OP = 'UPDATE' THEN
        RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF COALESCE(current_setting('app.wc213_erasure', TRUE), '') <> 'on' THEN
        RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN OLD;
END
$function$;

CREATE TABLE IF NOT EXISTS business.context_facts (
    fact_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    key TEXT NOT NULL CHECK (key ~ '^[a-z][a-z0-9_.]{1,63}$'),
    provenance TEXT NOT NULL CHECK (provenance IN ('SAID', 'OBSERVED')),
    written_by TEXT NOT NULL CHECK (written_by IN ('PLATFORM', 'OWNER_CHAT')),
    value_json JSONB NOT NULL CHECK (octet_length(value_json::text) <= 600),
    evidence_ref TEXT NOT NULL CHECK (length(evidence_ref) BETWEEN 1 AND 256),
    observed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    google_derived BOOLEAN NOT NULL DEFAULT false,
    retention_days INTEGER CHECK (retention_days IS NULL OR retention_days BETWEEN 1 AND 365),
    expires_at TIMESTAMPTZ,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK (provenance = 'SAID' OR written_by = 'PLATFORM'),
    CHECK (NOT google_derived OR (retention_days IS NOT NULL AND retention_days <= 30))
);
ALTER TABLE business.context_facts OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_context_facts_side_by_side
    ON business.context_facts (tenant_id, relationship_id, key, provenance, evidence_ref);
CREATE INDEX IF NOT EXISTS idx_context_facts_relationship
    ON business.context_facts (tenant_id, relationship_id, key);
CREATE INDEX IF NOT EXISTS idx_context_facts_google
    ON business.context_facts (recorded_at) WHERE google_derived;

-- What was removed, when and why. It names a table and a count, never the removed content (C-063).
CREATE TABLE IF NOT EXISTS business.memory_deletion_records (
    deletion_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('GOOGLE_DERIVED_PURGE', 'RETENTION', 'ERASURE')),
    source_table TEXT NOT NULL CHECK (source_table ~ '^[a-z_]{3,60}$'),
    rows_removed INTEGER NOT NULL CHECK (rows_removed >= 0),
    requested_by TEXT NOT NULL CHECK (length(requested_by) BETWEEN 1 AND 128),
    deleted_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.memory_deletion_records OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_memory_deletion_records_relationship
    ON business.memory_deletion_records (tenant_id, relationship_id, deleted_at DESC);

CREATE OR REPLACE FUNCTION business.wc213_deletion_record_immutable()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
END
$function$;

CREATE OR REPLACE TRIGGER trg_context_facts_append_only
    BEFORE UPDATE OR DELETE ON business.context_facts
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_memory_deletion_records_immutable
    BEFORE UPDATE OR DELETE ON business.memory_deletion_records
    FOR EACH ROW EXECUTE FUNCTION business.wc213_deletion_record_immutable();

ALTER TABLE business.context_facts ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.context_facts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS context_facts_relationship_isolation ON business.context_facts;
CREATE POLICY context_facts_relationship_isolation ON business.context_facts TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS context_facts_owner ON business.context_facts;
CREATE POLICY context_facts_owner ON business.context_facts TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.memory_deletion_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.memory_deletion_records FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS memory_deletion_records_tenant_isolation ON business.memory_deletion_records;
CREATE POLICY memory_deletion_records_tenant_isolation ON business.memory_deletion_records TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS memory_deletion_records_owner ON business.memory_deletion_records;
CREATE POLICY memory_deletion_records_owner ON business.memory_deletion_records TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.context_facts, business.memory_deletion_records FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.context_facts TO business_app;
GRANT SELECT ON business.memory_deletion_records TO business_app;
