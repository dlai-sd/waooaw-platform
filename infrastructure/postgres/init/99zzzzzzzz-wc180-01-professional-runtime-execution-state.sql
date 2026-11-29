-- wc177-apply: full
-- Implements: work-contracts/WC-180-demo-live-walk-defects.md WC180-R011; adr/ADR-057 section 7
-- Constitutional basis: C-023, C-026, C-059, C-063, C-083
-- The Professional Runtime kept accepted Trials, stop controls, work items and idempotency records in process memory, so a
-- restart, a second replica or a deployment lost them and a replayed request could be accepted twice. These five tables
-- hold that state in the runtime's own schema, keyed by tenant and relationship. tenant_id and relationship_id are UUID,
-- as in professional.employment_execution_records and the Business Platform tables; the runtime refuses a tenant that is
-- not a UUID instead of storing it. Each table has forced row security on app.current_tenant_id, which the runtime sets
-- for every transaction. runtime_app (the pr_runtime login's role) gets only what the code does: Trials, controls and
-- idempotency records are written once and read; projections and work items are also updated (a work item only to a
-- higher revision). Nothing is deleted.
-- This file is full class, not update class: professional is owned by pr_owner, and the update class may not create or
-- change anything pr_owner owns (WC-177 file classes), so it follows 95-wc134-governed-conversation-generation.sql.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'pr_owner', 'SET') THEN
        EXECUTE format('GRANT pr_owner TO %I', session_user);
        PERFORM set_config('waooaw.execution_state_pr_owner_granted', 'true', true);
    END IF;
END
$membership$;
SET LOCAL ROLE pr_owner;

CREATE TABLE IF NOT EXISTS professional.relationship_execution_projections (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    projection_version TEXT NOT NULL CHECK (char_length(projection_version) BETWEEN 1 AND 64),
    body JSONB NOT NULL CHECK (jsonb_typeof(body) = 'object'),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant_id, relationship_id)
);

CREATE TABLE IF NOT EXISTS professional.relationship_execution_work_items (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    work_item_id UUID NOT NULL,
    revision INTEGER NOT NULL CHECK (revision >= 1),
    body JSONB NOT NULL CHECK (jsonb_typeof(body) = 'object'),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant_id, relationship_id, work_item_id)
);

CREATE TABLE IF NOT EXISTS professional.relationship_execution_controls (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    control_id UUID NOT NULL,
    request_digest TEXT NOT NULL CHECK (char_length(request_digest) BETWEEN 1 AND 128),
    receipt JSONB NOT NULL CHECK (jsonb_typeof(receipt) = 'object'),
    outcome JSONB NOT NULL CHECK (jsonb_typeof(outcome) = 'object'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant_id, control_id)
);

CREATE INDEX IF NOT EXISTS relationship_execution_controls_relationship_idx
    ON professional.relationship_execution_controls (tenant_id, relationship_id);

CREATE TABLE IF NOT EXISTS professional.relationship_execution_idempotency (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    actor_subject TEXT NOT NULL CHECK (char_length(actor_subject) BETWEEN 1 AND 512),
    operation TEXT NOT NULL CHECK (char_length(operation) BETWEEN 1 AND 128),
    idempotency_key TEXT NOT NULL CHECK (char_length(idempotency_key) BETWEEN 1 AND 128),
    control_id UUID NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant_id, relationship_id, actor_subject, operation, idempotency_key),
    FOREIGN KEY (tenant_id, control_id) REFERENCES professional.relationship_execution_controls (tenant_id, control_id)
);

CREATE TABLE IF NOT EXISTS professional.relationship_execution_trials (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    trial_id UUID NOT NULL,
    body JSONB NOT NULL CHECK (jsonb_typeof(body) = 'object'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (tenant_id, relationship_id),
    UNIQUE (tenant_id, trial_id)
);

DO $policies$
DECLARE
    state_table text;
BEGIN
    FOREACH state_table IN ARRAY ARRAY[
        'relationship_execution_projections',
        'relationship_execution_work_items',
        'relationship_execution_controls',
        'relationship_execution_idempotency',
        'relationship_execution_trials'
    ]
    LOOP
        EXECUTE format('ALTER TABLE professional.%I ENABLE ROW LEVEL SECURITY', state_table);
        EXECUTE format('ALTER TABLE professional.%I FORCE ROW LEVEL SECURITY', state_table);
        EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON professional.%I', state_table);
        EXECUTE format(
            'CREATE POLICY tenant_isolation ON professional.%I FOR ALL TO runtime_app '
            'USING (tenant_id = (NULLIF(current_setting(''app.current_tenant_id'', true), ''''))::uuid) '
            'WITH CHECK (tenant_id = (NULLIF(current_setting(''app.current_tenant_id'', true), ''''))::uuid)',
            state_table
        );
        EXECUTE format('REVOKE ALL ON professional.%I FROM PUBLIC, runtime_app', state_table);
    END LOOP;
END
$policies$;

GRANT USAGE ON SCHEMA professional TO runtime_app;
GRANT SELECT, INSERT ON professional.relationship_execution_controls TO runtime_app;
GRANT SELECT, INSERT ON professional.relationship_execution_idempotency TO runtime_app;
GRANT SELECT, INSERT ON professional.relationship_execution_trials TO runtime_app;
GRANT SELECT, INSERT ON professional.relationship_execution_projections TO runtime_app;
GRANT UPDATE (projection_version, body, updated_at) ON professional.relationship_execution_projections TO runtime_app;
GRANT SELECT, INSERT ON professional.relationship_execution_work_items TO runtime_app;
GRANT UPDATE (revision, body, updated_at) ON professional.relationship_execution_work_items TO runtime_app;

RESET ROLE;
DO $membership$
BEGIN
    IF current_setting('waooaw.execution_state_pr_owner_granted', true) = 'true' THEN
        EXECUTE format('REVOKE pr_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
