-- wc177-apply: update
-- Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md D1, D9
-- Constitutional basis: C-023, C-026, C-059, C-063
-- WC-134 reads a per-relationship inference binding (provider, model, rates, prompt, validity) that only a Founder
-- approval may create; the table is SELECT-only for the application role and nothing wrote it. This file adds the one
-- writer: business.approve_conversation_inference_binding, owned by bp_owner, executable by business_app, which creates
-- (or, when the earlier row expired or was deactivated, renews) the binding and appends the approval record in one
-- transaction. The caller must carry the tenant in app.current_tenant_id. The function refuses a stale or malformed
-- binding, never changes a binding that is still active and unexpired unless the identical request is replayed (replay
-- returns the existing row and writes nothing), and raises 23505 for a different request against a live binding.
-- The approval record names who approved, when, a request digest and an evidence digest; its id is the binding's
-- approved_evidence_id. It is append-only. The binding identity gains configuration_revision, because a customer's
-- later skill decision changes the revision the owner matches and must be approvable without rewriting history.
-- The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.conversation_inference_binding_approvals (
    approval_id UUID PRIMARY KEY CHECK (approval_id <> '00000000-0000-0000-0000-000000000000'::UUID),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    binding_id UUID NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('CREATED', 'RENEWED')),
    approved_by_subject TEXT NOT NULL CHECK (length(approved_by_subject) BETWEEN 1 AND 254),
    approved_at TIMESTAMPTZ NOT NULL,
    reason TEXT CHECK (reason IS NULL OR length(reason) <= 500),
    request_digest TEXT NOT NULL CHECK (request_digest ~ '^sha256:[0-9a-f]{64}$'),
    binding_digest TEXT NOT NULL CHECK (binding_digest ~ '^sha256:[0-9a-f]{64}$'),
    evidence_digest TEXT NOT NULL CHECK (evidence_digest ~ '^sha256:[0-9a-f]{64}$')
);
CREATE INDEX IF NOT EXISTS conversation_inference_binding_approvals_binding
    ON business.conversation_inference_binding_approvals (tenant_id, binding_id, approved_at);

ALTER TABLE business.conversation_inference_binding_approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.conversation_inference_binding_approvals FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS inference_binding_approval_tenant ON business.conversation_inference_binding_approvals;
CREATE POLICY inference_binding_approval_tenant ON business.conversation_inference_binding_approvals
    USING (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::UUID)
    WITH CHECK (tenant_id = nullif(current_setting('app.current_tenant_id', true), '')::UUID);
REVOKE ALL ON business.conversation_inference_binding_approvals FROM PUBLIC, business_app;
GRANT SELECT ON business.conversation_inference_binding_approvals TO business_app;

CREATE OR REPLACE FUNCTION business.protect_conversation_inference_binding_approval() RETURNS TRIGGER
LANGUAGE plpgsql SET search_path = pg_catalog AS $body$
BEGIN
    RAISE EXCEPTION 'Inference binding approvals are append-only' USING ERRCODE = '23514';
END
$body$;
CREATE OR REPLACE TRIGGER protect_conversation_inference_binding_approval
    BEFORE UPDATE OR DELETE ON business.conversation_inference_binding_approvals
    FOR EACH ROW EXECUTE FUNCTION business.protect_conversation_inference_binding_approval();

DO $identity$
DECLARE
    old_name TEXT;
BEGIN
    FOR old_name IN
        SELECT con.conname::TEXT
        FROM pg_constraint AS con
        WHERE con.conrelid = 'business.conversation_inference_bindings'::regclass
            AND con.contype = 'u'
            AND con.conname <> 'conversation_inference_binding_identity'
            AND (
                SELECT array_agg(att.attname::TEXT ORDER BY att.attname::TEXT COLLATE "C")
                FROM pg_attribute AS att
                WHERE att.attrelid = con.conrelid AND att.attnum = ANY (con.conkey)
            ) = ARRAY[
                'admission_id', 'admission_revision', 'model_policy_digest', 'prompt_digest',
                'relationship_id', 'skill_id', 'skill_version', 'tenant_id'
            ]
    LOOP
        EXECUTE format(
            'ALTER TABLE business.conversation_inference_bindings DROP CONSTRAINT IF EXISTS %I', old_name
        );
    END LOOP;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'conversation_inference_binding_identity'
            AND conrelid = 'business.conversation_inference_bindings'::regclass
    ) THEN
        ALTER TABLE business.conversation_inference_bindings
            ADD CONSTRAINT conversation_inference_binding_identity UNIQUE (
                tenant_id, relationship_id, admission_id, admission_revision, configuration_revision,
                skill_id, skill_version, prompt_digest, model_policy_digest
            );
    END IF;
END
$identity$;

CREATE OR REPLACE FUNCTION business.approve_conversation_inference_binding(
    p_tenant UUID, p_relationship UUID, p_approval UUID, p_binding UUID,
    p_admission UUID, p_accepted_contract UUID, p_configuration_revision INTEGER, p_admission_revision INTEGER,
    p_professional_type TEXT, p_professional_version TEXT, p_skill_id TEXT, p_skill_version TEXT,
    p_prompt_ref TEXT, p_prompt_version TEXT, p_prompt_digest TEXT,
    p_model_policy_ref TEXT, p_model_policy_version TEXT, p_model_policy_digest TEXT,
    p_binding_json JSONB, p_binding_digest TEXT, p_request_digest TEXT, p_evidence_digest TEXT,
    p_approved_by TEXT, p_approved_at TIMESTAMPTZ, p_reason TEXT
) RETURNS TABLE (
    result_outcome TEXT, result_binding_id UUID, result_binding_digest TEXT,
    result_evidence_id UUID, result_expires_at TIMESTAMPTZ
)
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog SET row_security = on
AS $function$
DECLARE
    v_existing business.conversation_inference_bindings%ROWTYPE;
    v_expires TIMESTAMPTZ;
    v_existing_expires TIMESTAMPTZ;
    v_now TIMESTAMPTZ := clock_timestamp();
    v_outcome TEXT;
BEGIN
    IF p_tenant IS NULL OR p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID THEN
        RAISE EXCEPTION 'inference binding tenant authority required' USING ERRCODE = '42501';
    END IF;
    IF p_binding_json IS NULL OR jsonb_typeof(p_binding_json) <> 'object' THEN
        RAISE EXCEPTION 'INFERENCE_BINDING_ARGUMENT_INVALID' USING ERRCODE = '22023';
    END IF;
    v_expires := (p_binding_json ->> 'expiresAt')::TIMESTAMPTZ;
    IF p_relationship IS NULL OR p_binding IS NULL OR p_admission IS NULL OR p_accepted_contract IS NULL
        OR p_approval IS NULL OR p_approval = '00000000-0000-0000-0000-000000000000'::UUID
        OR p_configuration_revision IS NULL OR p_configuration_revision < 1
        OR p_admission_revision IS NULL OR p_admission_revision < 1
        OR coalesce(length(p_professional_type), 0) NOT BETWEEN 1 AND 200
        OR coalesce(length(p_professional_version), 0) NOT BETWEEN 1 AND 64
        OR coalesce(length(p_skill_id), 0) NOT BETWEEN 1 AND 200
        OR coalesce(length(p_skill_version), 0) NOT BETWEEN 1 AND 64
        OR coalesce(length(p_prompt_ref), 0) NOT BETWEEN 1 AND 200
        OR coalesce(length(p_prompt_version), 0) NOT BETWEEN 1 AND 64
        OR coalesce(length(p_model_policy_ref), 0) NOT BETWEEN 1 AND 200
        OR coalesce(length(p_model_policy_version), 0) NOT BETWEEN 1 AND 64
        OR p_prompt_digest IS NULL OR p_prompt_digest !~ '^sha256:[0-9a-f]{64}$'
        OR p_model_policy_digest IS NULL OR p_model_policy_digest !~ '^sha256:[0-9a-f]{64}$'
        OR p_binding_digest IS NULL OR p_binding_digest !~ '^sha256:[0-9a-f]{64}$'
        OR p_request_digest IS NULL OR p_request_digest !~ '^sha256:[0-9a-f]{64}$'
        OR p_evidence_digest IS NULL OR p_evidence_digest !~ '^sha256:[0-9a-f]{64}$'
        OR coalesce(length(p_approved_by), 0) NOT BETWEEN 1 AND 254
        OR p_approved_at IS NULL OR abs(extract(epoch FROM (v_now - p_approved_at))) > 300
        OR p_binding_json ->> 'bindingId' IS DISTINCT FROM p_binding::TEXT
        OR p_binding_json ->> 'promptDigest' IS DISTINCT FROM p_prompt_digest
        OR p_binding_json ->> 'modelPolicyDigest' IS DISTINCT FROM p_model_policy_digest
        OR v_expires IS NULL OR v_expires <= v_now OR v_expires > v_now + INTERVAL '366 days' THEN
        RAISE EXCEPTION 'INFERENCE_BINDING_ARGUMENT_INVALID' USING ERRCODE = '22023';
    END IF;

    SELECT binding.* INTO v_existing
    FROM business.conversation_inference_bindings AS binding
    WHERE binding.tenant_id = p_tenant AND binding.relationship_id = p_relationship
        AND binding.admission_id = p_admission AND binding.admission_revision = p_admission_revision
        AND binding.configuration_revision = p_configuration_revision
        AND binding.skill_id = p_skill_id AND binding.skill_version = p_skill_version
        AND binding.prompt_digest = p_prompt_digest AND binding.model_policy_digest = p_model_policy_digest
    FOR UPDATE;
    IF FOUND THEN
        v_existing_expires := (v_existing.binding_json ->> 'expiresAt')::TIMESTAMPTZ;
        IF v_existing.binding_id <> p_binding THEN
            RAISE EXCEPTION 'INFERENCE_BINDING_CONFLICT' USING ERRCODE = '23505';
        END IF;
        IF v_existing.active AND v_existing_expires > v_now THEN
            IF EXISTS (
                SELECT 1 FROM business.conversation_inference_binding_approvals AS approval
                WHERE approval.tenant_id = p_tenant AND approval.binding_id = v_existing.binding_id
                    AND approval.approval_id = v_existing.approved_evidence_id
                    AND approval.request_digest = p_request_digest
            ) THEN
                RETURN QUERY SELECT 'REPLAYED'::TEXT, v_existing.binding_id, v_existing.binding_digest,
                    v_existing.approved_evidence_id, v_existing_expires;
                RETURN;
            END IF;
            RAISE EXCEPTION 'INFERENCE_BINDING_CONFLICT' USING ERRCODE = '23505';
        END IF;
        UPDATE business.conversation_inference_bindings
        SET binding_json = p_binding_json, binding_digest = p_binding_digest,
            approved_evidence_id = p_approval, active = true
        WHERE binding_id = v_existing.binding_id AND tenant_id = p_tenant;
        v_outcome := 'RENEWED';
    ELSE
        INSERT INTO business.conversation_inference_bindings (
            binding_id, tenant_id, admission_id, relationship_id, accepted_contract_id, configuration_revision,
            admission_revision, professional_type, professional_version, skill_id, skill_version,
            prompt_ref, prompt_version, prompt_digest, model_policy_ref, model_policy_version, model_policy_digest,
            binding_json, binding_digest, approved_evidence_id, active
        ) VALUES (
            p_binding, p_tenant, p_admission, p_relationship, p_accepted_contract, p_configuration_revision,
            p_admission_revision, p_professional_type, p_professional_version, p_skill_id, p_skill_version,
            p_prompt_ref, p_prompt_version, p_prompt_digest, p_model_policy_ref, p_model_policy_version,
            p_model_policy_digest, p_binding_json, p_binding_digest, p_approval, true
        );
        v_outcome := 'CREATED';
    END IF;
    INSERT INTO business.conversation_inference_binding_approvals (
        approval_id, tenant_id, relationship_id, binding_id, outcome, approved_by_subject, approved_at,
        reason, request_digest, binding_digest, evidence_digest
    ) VALUES (
        p_approval, p_tenant, p_relationship, p_binding, v_outcome, p_approved_by, p_approved_at,
        p_reason, p_request_digest, p_binding_digest, p_evidence_digest
    );
    RETURN QUERY SELECT v_outcome, p_binding, p_binding_digest, p_approval, v_expires;
END;
$function$;
ALTER FUNCTION business.approve_conversation_inference_binding(
    UUID, UUID, UUID, UUID, UUID, UUID, INTEGER, INTEGER, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT,
    TEXT, TEXT, TEXT, JSONB, TEXT, TEXT, TEXT, TEXT, TIMESTAMPTZ, TEXT
) OWNER TO bp_owner;
REVOKE ALL ON FUNCTION business.approve_conversation_inference_binding(
    UUID, UUID, UUID, UUID, UUID, UUID, INTEGER, INTEGER, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT,
    TEXT, TEXT, TEXT, JSONB, TEXT, TEXT, TEXT, TEXT, TIMESTAMPTZ, TEXT
) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.approve_conversation_inference_binding(
    UUID, UUID, UUID, UUID, UUID, UUID, INTEGER, INTEGER, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT, TEXT,
    TEXT, TEXT, TEXT, JSONB, TEXT, TEXT, TEXT, TEXT, TIMESTAMPTZ, TEXT
) TO business_app;
