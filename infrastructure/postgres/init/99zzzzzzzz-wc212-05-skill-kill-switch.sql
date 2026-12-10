-- wc177-apply: update
-- Implements: work-contracts/WC-212-skill-engine.md (Founder scope decision at START: the Business Platform kill-switch toggle)
-- Implements: adr/ADR-063-skill-tool-surface-and-fetch-worker.md section 5 (kill switch per skill and per relationship, fail closed)
-- Constitutional basis: C-023, C-059, C-063
-- WC-212: the Founder's kill switch for a skill, platform-wide or for one relationship. Each toggle is one append-only event that
-- carries the constitutional evidence id of the decision, so the current state is the latest event and the history is complete.
-- No event is edited or deleted. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.skill_kill_switch_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    skill_id TEXT NOT NULL CHECK (skill_id ~ '^[A-Z][A-Z0-9_]{2,63}$'),
    relationship_id UUID,
    held BOOLEAN NOT NULL,
    reason TEXT NOT NULL CHECK (length(reason) BETWEEN 3 AND 300),
    changed_by TEXT NOT NULL CHECK (length(changed_by) BETWEEN 1 AND 128),
    evidence_id UUID NOT NULL,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.skill_kill_switch_events OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_skill_kill_switch_scope
    ON business.skill_kill_switch_events (skill_id, relationship_id, changed_at DESC);

CREATE OR REPLACE FUNCTION business.guard_skill_kill_switch_append_only() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Kill switch events are append-only' USING ERRCODE = '55000';
END $$;

DROP TRIGGER IF EXISTS skill_kill_switch_append_only ON business.skill_kill_switch_events;
CREATE TRIGGER skill_kill_switch_append_only
    BEFORE UPDATE OR DELETE ON business.skill_kill_switch_events
    FOR EACH ROW EXECUTE FUNCTION business.guard_skill_kill_switch_append_only();

REVOKE ALL ON business.skill_kill_switch_events FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.skill_kill_switch_events TO business_app;

-- True when the latest platform-wide event or the latest event for this relationship holds the skill. A skill with no event is not held.
CREATE OR REPLACE FUNCTION business.skill_is_held(p_skill_id TEXT, p_relationship_id UUID)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT COALESCE((
        SELECT held FROM business.skill_kill_switch_events
        WHERE skill_id = p_skill_id AND relationship_id IS NULL ORDER BY changed_at DESC, event_id DESC LIMIT 1
    ), false) OR COALESCE((
        SELECT held FROM business.skill_kill_switch_events
        WHERE skill_id = p_skill_id AND relationship_id = p_relationship_id ORDER BY changed_at DESC, event_id DESC LIMIT 1
    ), false)
$function$;
REVOKE ALL ON FUNCTION business.skill_is_held(TEXT, UUID) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.skill_is_held(TEXT, UUID) TO business_app;
