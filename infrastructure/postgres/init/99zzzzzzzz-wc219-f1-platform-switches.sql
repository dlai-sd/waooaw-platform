-- wc177-apply: update
-- Implements: work-contracts/WC-219-inbox-channels-environments-and-skills.md (Founder runtime switches, package F)
-- Constitutional basis: C-023, C-059, C-063, FD-24
-- WC-219 (package F): the Founder's runtime switches. platform_switch_overrides holds at most one runtime value per closed switch key
-- (the settings value applies when there is no row); platform_switch_events is the append-only audit of every change (who, old, new,
-- reason, time). Neither table holds a secret or a credential: only a closed key, a closed value and a short reason. A request id is
-- recorded once, so a repeated request replays its answer. No event is edited or deleted. The update job wraps this file in one
-- transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.platform_switch_overrides (
    switch_key TEXT PRIMARY KEY CHECK (switch_key ~ '^[a-z][a-z0-9_]{2,63}$'),
    value TEXT NOT NULL CHECK (value ~ '^[A-Za-z0-9_.:-]{1,64}$'),
    changed_by TEXT NOT NULL CHECK (length(changed_by) BETWEEN 1 AND 128),
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.platform_switch_overrides OWNER TO bp_owner;

CREATE TABLE IF NOT EXISTS business.platform_switch_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id UUID NOT NULL,
    switch_key TEXT NOT NULL CHECK (switch_key ~ '^[a-z][a-z0-9_]{2,63}$'),
    action TEXT NOT NULL CHECK (action IN ('SET', 'CLEAR')),
    old_value TEXT CHECK (old_value IS NULL OR old_value ~ '^[A-Za-z0-9_.:-]{1,64}$'),
    new_value TEXT CHECK (new_value IS NULL OR new_value ~ '^[A-Za-z0-9_.:-]{1,64}$'),
    reason TEXT NOT NULL CHECK (length(reason) BETWEEN 3 AND 300),
    changed_by TEXT NOT NULL CHECK (length(changed_by) BETWEEN 1 AND 128),
    needs_acknowledged BOOLEAN NOT NULL DEFAULT false,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((action = 'SET') = (new_value IS NOT NULL))
);
ALTER TABLE business.platform_switch_events OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_platform_switch_events_request
    ON business.platform_switch_events (request_id);
CREATE INDEX IF NOT EXISTS idx_platform_switch_events_key
    ON business.platform_switch_events (switch_key, changed_at DESC);

CREATE OR REPLACE FUNCTION business.guard_platform_switch_events_append_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Platform switch events are append-only' USING ERRCODE = '55000';
END $$;

CREATE OR REPLACE TRIGGER platform_switch_events_append_only
    BEFORE UPDATE OR DELETE ON business.platform_switch_events
    FOR EACH ROW EXECUTE FUNCTION business.guard_platform_switch_events_append_only();

REVOKE ALL ON business.platform_switch_overrides FROM PUBLIC, business_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON business.platform_switch_overrides TO business_app;
REVOKE ALL ON business.platform_switch_events FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.platform_switch_events TO business_app;
