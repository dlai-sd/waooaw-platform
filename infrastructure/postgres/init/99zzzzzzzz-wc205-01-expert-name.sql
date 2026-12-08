-- wc177-apply: update
-- Implements: work-contracts/WC-205-agent-workbench-repaint-and-expert-name.md WC205-R001
-- Constitutional basis: C-023, C-026, C-059, C-063
-- The name a customer gives the professional they hired. One row per hire, found by the tenant and the relationship, so
-- the name follows the hire to every device. The value is short display text of letters, digits, spaces and a few marks;
-- the application checks it before it is stored. When there is no row the application shows the family name. The role
-- the application uses sees and writes only the rows of the tenant the request names. Idempotent. The update job wraps
-- this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.relationship_expert_name (
    tenant_id       UUID        NOT NULL,
    relationship_id UUID        NOT NULL,
    expert_name     VARCHAR(24) NOT NULL,
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id),
    FOREIGN KEY (tenant_id, relationship_id)
        REFERENCES business.employment_relationships (tenant_id, relationship_id)
);
ALTER TABLE business.relationship_expert_name OWNER TO bp_owner;

ALTER TABLE business.relationship_expert_name ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.relationship_expert_name FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS relationship_expert_name_tenant_isolation ON business.relationship_expert_name;
CREATE POLICY relationship_expert_name_tenant_isolation ON business.relationship_expert_name
    TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);

REVOKE ALL ON business.relationship_expert_name FROM PUBLIC, business_app;
GRANT SELECT, INSERT, UPDATE ON business.relationship_expert_name TO business_app;
