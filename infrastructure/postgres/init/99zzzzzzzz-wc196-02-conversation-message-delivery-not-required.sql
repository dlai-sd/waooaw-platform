-- wc177-apply: full
-- Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R006
-- Constitutional basis: C-005, C-023, C-026, C-059, C-063
-- ConversationOutboundContributionService records a message that is not published to WhatsApp (the profile notice, the
-- operation notices, any web-only contribution) with delivery_state NOT_REQUIRED, but the WC-120 check only allowed
-- ACCEPTED, FAILED and UNRESOLVED, so the database refused every such row and the notice was never posted. The check is
-- widened by one value; no row is rewritten and no other constraint, policy or grant changes.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'bp_owner', 'SET') THEN
        EXECUTE format('GRANT bp_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc196_delivery_granted_bp_owner', 'true', true);
    END IF;
END
$membership$;

-- Dropped and re-added in one statement so a re-run is safe; NOT VALID takes only a brief lock and the validation below
-- reads the table without blocking writers.
ALTER TABLE business.conversation_messages
    DROP CONSTRAINT IF EXISTS conversation_messages_delivery_check,
    ADD CONSTRAINT conversation_messages_delivery_check
    CHECK (delivery_state IN ('ACCEPTED', 'FAILED', 'UNRESOLVED', 'NOT_REQUIRED')) NOT VALID;
ALTER TABLE business.conversation_messages
    VALIDATE CONSTRAINT conversation_messages_delivery_check;

DO $membership$
BEGIN
    IF current_setting('waooaw.wc196_delivery_granted_bp_owner', true) = 'true' THEN
        EXECUTE format('REVOKE bp_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
