-- wc177-apply: update
-- Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R016
-- Constitutional basis: C-001, C-059, C-101
-- WC-236: an authorised generation output whose settlement is unresolved is secured under the original execution identity (tenant-scoped, row-level
-- security, the same protection as a completed result) so delivery can be recovered after reconciliation without a second dispatch. A suppressed or
-- unrecoverable outcome erases the content and records the commercial remedy. Idempotent. The update job wraps this file in one transaction, so it
-- carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE air_owner;

CREATE TABLE IF NOT EXISTS ai_runtime.conversation_generation_withheld (
    tenant_id UUID NOT NULL, relationship_id UUID NOT NULL, idempotency_key UUID NOT NULL,
    execution_id UUID NOT NULL, request_digest TEXT NOT NULL CHECK (request_digest ~ '^[0-9a-f]{64}$'),
    content_json JSONB,
    state TEXT NOT NULL DEFAULT 'HELD' CHECK (state IN ('HELD', 'DELIVERED', 'SUPPRESSED', 'UNRECOVERABLE')),
    remedy TEXT CHECK (remedy IS NULL OR remedy IN ('CHARGE_REFUND_DUE', 'NO_CHARGE_RELEASED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(), updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant_id, relationship_id, idempotency_key),
    FOREIGN KEY (tenant_id, relationship_id, idempotency_key)
        REFERENCES ai_runtime.conversation_generations (tenant_id, relationship_id, idempotency_key),
    CHECK (state IN ('HELD', 'DELIVERED') OR content_json IS NULL),
    CHECK (state NOT IN ('SUPPRESSED', 'UNRECOVERABLE') OR remedy IS NOT NULL)
);
ALTER TABLE ai_runtime.conversation_generation_withheld ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_runtime.conversation_generation_withheld FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS generation_withheld_tenant_scope ON ai_runtime.conversation_generation_withheld;
CREATE POLICY generation_withheld_tenant_scope ON ai_runtime.conversation_generation_withheld
    USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::UUID)
    WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::UUID);
REVOKE ALL ON ai_runtime.conversation_generation_withheld FROM PUBLIC, ai_runtime_app;
GRANT SELECT, INSERT ON ai_runtime.conversation_generation_withheld TO ai_runtime_app;
GRANT UPDATE (content_json, state, remedy, updated_at) ON ai_runtime.conversation_generation_withheld TO ai_runtime_app;

RESET ROLE;
