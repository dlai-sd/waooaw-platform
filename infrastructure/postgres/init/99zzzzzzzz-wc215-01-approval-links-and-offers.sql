-- wc177-apply: update
-- Implements: work-contracts/WC-215-trusted-approval-for-publishing.md WC215-R024, WC215-R032, WC215-R038
-- Constitutional basis: C-001, C-023, C-059, C-062, C-063, ADR-071
-- WC-215 (pack F): two small append-only tables. approved_artifact_links ties one exact approved version of an owner item to the
-- artifact and digest the owner approved (the guard reads it before a publish). approved_offers holds what the platform wrote when
-- the owner approved an OFFER; no skill and no agent route writes it. Neither table holds a credential or a recipient address.
-- Every row belongs to one relationship and is read only when the tenant and the relationship are set for the transaction. The update
-- job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE OR REPLACE FUNCTION business.wc215_append_only()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
END
$function$;

CREATE TABLE IF NOT EXISTS business.approved_artifact_links (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    item_id UUID NOT NULL,
    approved_version_no INTEGER NOT NULL CHECK (approved_version_no >= 1),
    artifact_id UUID NOT NULL,
    artifact_digest CHAR(64) NOT NULL CHECK (artifact_digest ~ '^[0-9a-f]{64}$'),
    artifact_type TEXT NOT NULL CHECK (artifact_type ~ '^[A-Z][A-Z0-9_]{2,63}$'),
    approval_evidence_id UUID NOT NULL,
    approved_by UUID NOT NULL,
    linked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, item_id, approved_version_no)
);
ALTER TABLE business.approved_artifact_links OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_approved_artifact_links_artifact
    ON business.approved_artifact_links (tenant_id, relationship_id, artifact_id);

CREATE TABLE IF NOT EXISTS business.approved_offers (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    offer_id UUID NOT NULL,
    item_id UUID NOT NULL,
    approved_version_no INTEGER NOT NULL CHECK (approved_version_no >= 1),
    artifact_digest CHAR(64) NOT NULL CHECK (artifact_digest ~ '^[0-9a-f]{64}$'),
    terms JSONB NOT NULL CHECK (octet_length(terms::text) <= 8000),
    approval_evidence_id UUID NOT NULL,
    approved_by UUID NOT NULL,
    approved_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, offer_id)
);
ALTER TABLE business.approved_offers OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_approved_offers_item
    ON business.approved_offers (tenant_id, relationship_id, item_id, approved_version_no DESC);

CREATE OR REPLACE TRIGGER trg_approved_artifact_links_append_only
    BEFORE UPDATE OR DELETE ON business.approved_artifact_links
    FOR EACH ROW EXECUTE FUNCTION business.wc215_append_only();
CREATE OR REPLACE TRIGGER trg_approved_offers_append_only
    BEFORE UPDATE OR DELETE ON business.approved_offers
    FOR EACH ROW EXECUTE FUNCTION business.wc215_append_only();

ALTER TABLE business.approved_artifact_links ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.approved_artifact_links FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS approved_artifact_links_relationship_isolation ON business.approved_artifact_links;
CREATE POLICY approved_artifact_links_relationship_isolation ON business.approved_artifact_links TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS approved_artifact_links_owner ON business.approved_artifact_links;
CREATE POLICY approved_artifact_links_owner ON business.approved_artifact_links TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.approved_offers ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.approved_offers FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS approved_offers_relationship_isolation ON business.approved_offers;
CREATE POLICY approved_offers_relationship_isolation ON business.approved_offers TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS approved_offers_owner ON business.approved_offers;
CREATE POLICY approved_offers_owner ON business.approved_offers TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.approved_artifact_links, business.approved_offers FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.approved_artifact_links TO business_app;
GRANT SELECT, INSERT ON business.approved_offers TO business_app;
