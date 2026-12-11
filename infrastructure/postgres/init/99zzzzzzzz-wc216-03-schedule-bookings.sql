-- wc177-apply: full
-- Implements: architecture/reference/components/dma-group-k-scheduler-build-pack.md section 8 (schedule_bookings), GK-R005, GK-R012 (WC216-R037, WC216-R044)
-- Constitutional basis: C-023, C-026, C-049, C-059, C-063, C-083
-- The scheduler's booking record: one row per relationship, artifact digest and channel. It is the workflow's own record and the
-- operational index of what is waiting (platform architect item 1.7: never Temporal visibility); it is not the owner's calendar.
-- Forced row security on app.current_tenant_id, and on app.current_relationship_id whenever the runtime sets it. runtime_app (the
-- pr_runtime login's role) gets what the code does: insert, read, and update the state columns of a booking. Nothing is deleted;
-- the history of a booking stays on the relationship's timeline.
-- This file is full class, not update class: the professional schema is owned by pr_owner, and the update class may not create or
-- change anything pr_owner owns (WC-177 file classes), so it follows 99zzzzzzzz-wc180-01-professional-runtime-execution-state.sql.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'pr_owner', 'SET') THEN
        EXECUTE format('GRANT pr_owner TO %I', session_user);
        PERFORM set_config('waooaw.schedule_bookings_pr_owner_granted', 'true', true);
    END IF;
END
$membership$;
SET LOCAL ROLE pr_owner;

CREATE TABLE IF NOT EXISTS professional.schedule_bookings (
    booking_id UUID NOT NULL PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    item_id UUID NOT NULL,
    item_version INTEGER NOT NULL CHECK (item_version >= 1),
    artifact_id UUID NOT NULL,
    artifact_digest TEXT NOT NULL CHECK (char_length(artifact_digest) BETWEEN 1 AND 128),
    channel TEXT NOT NULL CHECK (char_length(channel) BETWEEN 1 AND 32),
    scheduled_for TIMESTAMPTZ NOT NULL,
    state TEXT NOT NULL CHECK (
        state IN ('REQUESTED', 'SCHEDULED', 'WAITING', 'DISPATCHING', 'RETRYING', 'COMPLETED', 'SLIPPED', 'CANCELLED', 'HALTED')
    ),
    attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts >= 0),
    reason TEXT NOT NULL DEFAULT 'NONE' CHECK (char_length(reason) BETWEEN 1 AND 64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (relationship_id, artifact_digest, channel)
);

CREATE INDEX IF NOT EXISTS schedule_bookings_channel_day_idx
    ON professional.schedule_bookings (tenant_id, relationship_id, channel, scheduled_for);

ALTER TABLE professional.schedule_bookings ENABLE ROW LEVEL SECURITY;
ALTER TABLE professional.schedule_bookings FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS tenant_relationship_isolation ON professional.schedule_bookings;
CREATE POLICY tenant_relationship_isolation ON professional.schedule_bookings FOR ALL TO runtime_app
    USING (
        tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid
        AND (
            NULLIF(current_setting('app.current_relationship_id', true), '') IS NULL
            OR relationship_id = (NULLIF(current_setting('app.current_relationship_id', true), ''))::uuid
        )
    )
    WITH CHECK (
        tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid
        AND (
            NULLIF(current_setting('app.current_relationship_id', true), '') IS NULL
            OR relationship_id = (NULLIF(current_setting('app.current_relationship_id', true), ''))::uuid
        )
    );

REVOKE ALL ON professional.schedule_bookings FROM PUBLIC, runtime_app;
GRANT USAGE ON SCHEMA professional TO runtime_app;
GRANT SELECT, INSERT ON professional.schedule_bookings TO runtime_app;
GRANT UPDATE (item_version, scheduled_for, state, attempts, reason, updated_at) ON professional.schedule_bookings TO runtime_app;

RESET ROLE;
DO $membership$
BEGIN
    IF current_setting('waooaw.schedule_bookings_pr_owner_granted', true) = 'true' THEN
        EXECUTE format('REVOKE pr_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
