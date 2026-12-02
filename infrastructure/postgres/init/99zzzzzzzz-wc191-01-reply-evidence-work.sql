-- wc177-apply: full
-- Implements: work-contracts/WC-191-professional-reply-evidence-recorded-by-the-constitutional-engine.md WC191-R003
-- Constitutional basis: C-005, C-023, C-026, C-059, C-063
-- A finished professional reply with pending evidence is listed here by a trigger so a background worker can ask the
-- Constitutional Engine to record it, retrying while the engine is unavailable. The list is owner-only (the same
-- pattern as business.conversation_runtime_work): the application role can neither read nor write it, and a claim
-- returns one entry at a time through a SECURITY DEFINER function. The trigger removes the entry when the message is
-- recorded. Old pending replies are put on the list once by the back-fill at the end of this file.
-- This file is full class: the table, the trigger and the functions belong to bp_owner.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '60s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'bp_owner', 'SET') THEN
        EXECUTE format('GRANT bp_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc191_bp_owner_granted', 'true', true);
    END IF;
END
$membership$;

CREATE TABLE IF NOT EXISTS business.conversation_reply_evidence_work (
    message_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    environment TEXT NOT NULL,
    relationship_id UUID NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (message_id) REFERENCES business.conversation_messages (message_id) ON DELETE CASCADE
);
ALTER TABLE business.conversation_reply_evidence_work OWNER TO bp_owner;
ALTER TABLE business.conversation_reply_evidence_work ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.conversation_reply_evidence_work FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS reply_evidence_work_owner ON business.conversation_reply_evidence_work;
CREATE POLICY reply_evidence_work_owner ON business.conversation_reply_evidence_work TO bp_owner
USING (TRUE) WITH CHECK (TRUE);
REVOKE ALL ON business.conversation_reply_evidence_work FROM PUBLIC, business_app;
CREATE INDEX IF NOT EXISTS reply_evidence_work_due
ON business.conversation_reply_evidence_work (environment, next_attempt_at, message_id);

CREATE OR REPLACE FUNCTION business.sync_conversation_reply_evidence_work()
RETURNS TRIGGER LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog SET row_security = on
AS $function$
BEGIN
    IF NEW.processing_state IN ('COMPLETED', 'FAILED') AND NEW.evidence_state = 'PENDING' THEN
        INSERT INTO business.conversation_reply_evidence_work (message_id, tenant_id, environment, relationship_id)
        VALUES (NEW.message_id, NEW.tenant_id, NEW.environment, NEW.relationship_id)
        ON CONFLICT (message_id) DO NOTHING;
    ELSIF TG_OP = 'UPDATE' THEN
        DELETE FROM business.conversation_reply_evidence_work WHERE message_id = NEW.message_id;
    END IF;
    RETURN NEW;
END
$function$;
ALTER FUNCTION business.sync_conversation_reply_evidence_work() OWNER TO bp_owner;
REVOKE ALL ON FUNCTION business.sync_conversation_reply_evidence_work() FROM PUBLIC;
DROP TRIGGER IF EXISTS conversation_reply_evidence_work_sync ON business.conversation_messages;
CREATE TRIGGER conversation_reply_evidence_work_sync
AFTER INSERT OR UPDATE ON business.conversation_messages
FOR EACH ROW WHEN (NEW.actor = 'PROFESSIONAL')
EXECUTE FUNCTION business.sync_conversation_reply_evidence_work();

CREATE OR REPLACE FUNCTION business.claim_conversation_reply_evidence_work(p_environment TEXT)
RETURNS TABLE (message_id UUID, tenant_id UUID, relationship_id UUID, attempts INTEGER)
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog SET row_security = on
AS $function$
#variable_conflict use_column
DECLARE candidate RECORD;
BEGIN
    IF p_environment IS NULL OR length(p_environment) NOT BETWEEN 1 AND 64 THEN
        RAISE EXCEPTION 'Reply evidence environment is invalid' USING ERRCODE = '22023';
    END IF;
    SELECT work.* INTO candidate FROM business.conversation_reply_evidence_work AS work
    WHERE work.environment = p_environment AND work.next_attempt_at <= now()
    ORDER BY work.next_attempt_at, work.message_id
    LIMIT 1 FOR UPDATE SKIP LOCKED;
    IF candidate IS NULL THEN RETURN; END IF;
    -- 30 seconds, doubling after each attempt, never more than one hour.
    UPDATE business.conversation_reply_evidence_work AS work
    SET attempts = work.attempts + 1,
        next_attempt_at = now() + least(interval '1 hour', interval '30 seconds' * power(2, least(work.attempts, 7)))
    WHERE work.message_id = candidate.message_id;
    RETURN QUERY SELECT candidate.message_id, candidate.tenant_id, candidate.relationship_id, candidate.attempts + 1;
END
$function$;
ALTER FUNCTION business.claim_conversation_reply_evidence_work(TEXT) OWNER TO bp_owner;
REVOKE ALL ON FUNCTION business.claim_conversation_reply_evidence_work(TEXT) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.claim_conversation_reply_evidence_work(TEXT) TO business_app;

-- Back-fill: finished professional replies that already say pending, tenant by tenant under row security. The tenants
-- come from the owner-only runtime work directory, which has one row for every customer message ever sent.
SET LOCAL ROLE bp_owner;
DO $backfill$
DECLARE tenant RECORD;
BEGIN
    FOR tenant IN SELECT DISTINCT directory.tenant_id FROM business.conversation_runtime_work AS directory LOOP
        PERFORM set_config('app.current_tenant_id', tenant.tenant_id::TEXT, TRUE);
        INSERT INTO business.conversation_reply_evidence_work (message_id, tenant_id, environment, relationship_id)
        SELECT message.message_id, message.tenant_id, message.environment, message.relationship_id
        FROM business.conversation_messages AS message
        WHERE message.tenant_id = tenant.tenant_id
            AND message.actor = 'PROFESSIONAL'
            AND message.processing_state IN ('COMPLETED', 'FAILED')
            AND message.evidence_state = 'PENDING'
        ON CONFLICT (message_id) DO NOTHING;
    END LOOP;
    PERFORM set_config('app.current_tenant_id', '', TRUE);
END
$backfill$;
RESET ROLE;

DO $membership$
BEGIN
    IF current_setting('waooaw.wc191_bp_owner_granted', TRUE) = 'true' THEN
        EXECUTE format('REVOKE bp_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
