-- wc177-apply: full
-- Implements: work-contracts/WC-196-channel-parity-web-and-whatsapp-with-synthetic-switch-testing.md WC196-R012
-- Constitutional basis: C-005, C-023, C-026, C-059, C-063, ADR-023
-- A customer's relationship participant is the membership ACCOUNT id (a generated id), never the identity subject. The
-- route directory keeps the identity subject in actor_id (it is needed to re-verify the identity link) and the account in
-- account_id, so the outbox-work trigger must compare the channel binding's participant to account_id. WC-134 compared it
-- to actor_id, which can never match a real customer. Only the bodies of business.sync_whatsapp_outbox_work and
-- business.renew_whatsapp_relationship_route change (one participant comparison each); the trigger that calls it, the tables, policies and grants are unchanged and no data is rewritten. A route
-- row whose actor_id equals its account_id (the synthetic customers already published) still satisfies the new rule.
-- This file is full class: the function belongs to bp_owner.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'bp_owner', 'SET') THEN
        EXECUTE format('GRANT bp_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc196_route_participant_granted_bp_owner', 'true', true);
    END IF;
END
$membership$;

CREATE OR REPLACE FUNCTION business.sync_whatsapp_outbox_work()
RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog SET row_security = on
AS $function$
DECLARE route RECORD; binding RECORD; existing RECORD;
BEGIN
    SELECT * INTO existing FROM business.whatsapp_outbox_work WHERE outbox_id = NEW.outbox_id;
    IF existing IS NOT NULL AND TG_OP = 'UPDATE' THEN
        IF (NEW.outbox_id, NEW.tenant_id, NEW.environment, NEW.relationship_id,
            NEW.conversation_id, NEW.portal_context_id, NEW.recipient_binding_digest,
            NEW.aggregate_id, NEW.sequence, NEW.payload_digest, NEW.payload_reference,
            NEW.idempotency_key, NEW.operation_family, NEW.owner, NEW.purpose)
            IS DISTINCT FROM
            (OLD.outbox_id, OLD.tenant_id, OLD.environment, OLD.relationship_id,
            OLD.conversation_id, OLD.portal_context_id, OLD.recipient_binding_digest,
            OLD.aggregate_id, OLD.sequence, OLD.payload_digest, OLD.payload_reference,
            OLD.idempotency_key, OLD.operation_family, OLD.owner, OLD.purpose) THEN
            RAISE EXCEPTION 'Indexed WhatsApp outbox source is immutable' USING ERRCODE = '42501';
        END IF;
        UPDATE business.whatsapp_outbox_work SET
            due_at = CASE WHEN NEW.state IN ('LEASED', 'DISPATCHING')
                THEN greatest(NEW.next_attempt_at, coalesce(NEW.lease_expires_at, NEW.next_attempt_at))
                ELSE NEW.next_attempt_at END,
            terminal = NEW.state IN ('DELIVERED', 'BLOCKED')
                OR (NEW.state = 'PENDING' AND NEW.attempt_number >= 12)
        WHERE outbox_id = NEW.outbox_id;
        RETURN NEW;
    END IF;
    IF NEW.portal_context_id IS NOT NULL THEN RETURN NEW; END IF;
    -- A customer transaction may publish only its own canonical outbox coordinates.
    IF NEW.tenant_id IS DISTINCT FROM
        nullif(current_setting('app.current_tenant_id', true), '')::UUID THEN
        RETURN NEW;
    END IF;
    SELECT * INTO route FROM business.whatsapp_relationship_routes
        WHERE tenant_id = NEW.tenant_id AND sender_hash = NEW.recipient_binding_digest;
    IF route IS NULL OR route.service_tenant_id = NEW.tenant_id THEN RETURN NEW; END IF;
    SELECT * INTO binding FROM business.channel_bindings
        WHERE tenant_id = NEW.tenant_id AND binding_id = route.binding_id;
    IF binding IS NULL OR binding.channel <> 'WHATSAPP'
        OR binding.relationship_id IS DISTINCT FROM NEW.relationship_id
        OR binding.conversation_id IS DISTINCT FROM NEW.conversation_id::TEXT
        OR binding.external_subject_hash IS DISTINCT FROM NEW.recipient_binding_digest
        OR binding.participant_id IS DISTINCT FROM route.account_id
        OR binding.bound_evidence_id IS DISTINCT FROM route.bound_evidence_id THEN
        RAISE EXCEPTION 'WhatsApp outbox directory requires exact attachment source' USING ERRCODE = '23514';
    END IF;
    INSERT INTO business.whatsapp_outbox_work
        (outbox_id, service_tenant_id, tenant_id, environment, sender_hash, binding_id, due_at, terminal)
    VALUES (NEW.outbox_id, route.service_tenant_id, NEW.tenant_id, NEW.environment,
        route.sender_hash, route.binding_id,
        CASE WHEN NEW.state IN ('LEASED', 'DISPATCHING')
            THEN greatest(NEW.next_attempt_at, coalesce(NEW.lease_expires_at, NEW.next_attempt_at))
            ELSE NEW.next_attempt_at END,
        NEW.state IN ('DELIVERED', 'BLOCKED') OR (NEW.state = 'PENDING' AND NEW.attempt_number >= 12));
    RETURN NEW;
END
$function$;
ALTER FUNCTION business.sync_whatsapp_outbox_work() OWNER TO bp_owner;
REVOKE ALL ON FUNCTION business.sync_whatsapp_outbox_work() FROM PUBLIC, business_app;

-- Same rule for a same-owner renewal: the old and the new binding belong to the participant (the account), while p_actor
-- stays the identity subject compared with the stored route row.
CREATE OR REPLACE FUNCTION business.renew_whatsapp_relationship_route(
    p_service UUID, p_sender TEXT, p_previous UUID, p_binding UUID, p_link UUID,
    p_issuer TEXT, p_actor UUID, p_account UUID, p_membership UUID, p_evidence UUID,
    p_published TIMESTAMPTZ)
RETURNS BOOLEAN LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog SET row_security = on
AS $function$
DECLARE previous RECORD; old_binding RECORD; target RECORD; selected UUID;
BEGIN
    selected := nullif(current_setting('app.current_tenant_id', true), '')::UUID;
    SELECT * INTO previous FROM business.whatsapp_relationship_routes
        WHERE service_tenant_id = p_service AND sender_hash = p_sender FOR UPDATE;
    IF previous IS NULL OR previous.tenant_id IS DISTINCT FROM selected
        OR previous.binding_id IS DISTINCT FROM p_previous OR p_binding = p_previous
        OR previous.actor_id IS DISTINCT FROM p_actor OR previous.actor_issuer IS DISTINCT FROM p_issuer
        OR previous.account_id IS DISTINCT FROM p_account OR previous.membership_id IS DISTINCT FROM p_membership
        OR p_link IS NULL OR p_link = '00000000-0000-0000-0000-000000000000'::UUID
        OR p_evidence IS NULL OR p_evidence = '00000000-0000-0000-0000-000000000000'::UUID
        OR p_published IS NULL OR p_published > clock_timestamp() OR p_published < previous.published_at THEN
        RAISE EXCEPTION 'WhatsApp same-owner renewal denied' USING ERRCODE = '42501';
    END IF;
    SELECT * INTO old_binding FROM business.channel_bindings
        WHERE tenant_id = selected AND binding_id = p_previous FOR SHARE;
    SELECT * INTO target FROM business.channel_bindings
        WHERE tenant_id = selected AND binding_id = p_binding FOR SHARE;
    IF old_binding IS NULL OR target IS NULL
        OR old_binding.status <> 'ENDED' OR old_binding.revoked_at IS NULL
        OR old_binding.revoked_evidence_id IS NULL
        OR old_binding.revoked_evidence_id = '00000000-0000-0000-0000-000000000000'::UUID
        OR old_binding.bound_evidence_id IS DISTINCT FROM previous.bound_evidence_id
        OR old_binding.participant_id IS DISTINCT FROM p_account
        OR old_binding.external_subject_hash IS DISTINCT FROM p_sender
        OR old_binding.channel <> 'WHATSAPP'
        OR target.status <> 'ACTIVE' OR target.revoked_at IS NOT NULL OR target.channel <> 'WHATSAPP'
        OR target.participant_id IS DISTINCT FROM p_account OR target.external_subject_hash IS DISTINCT FROM p_sender
        OR target.bound_evidence_id IS DISTINCT FROM p_evidence OR target.bound_at IS NULL
        OR target.bound_at < old_binding.revoked_at OR target.bound_at > p_published
        OR target.relationship_id IS DISTINCT FROM old_binding.relationship_id
        OR target.participant_role IS DISTINCT FROM old_binding.participant_role
        OR target.conversation_id IS DISTINCT FROM old_binding.conversation_id
        OR target.assurance_level <> 'TIER_4_PORTAL_FRESH'
        OR EXISTS (SELECT 1 FROM business.whatsapp_journey_contacts
            WHERE tenant_id = selected AND phone_hmac = p_sender AND opted_out_at IS NOT NULL)
        OR EXISTS (SELECT 1 FROM business.channel_bindings
            WHERE tenant_id = selected AND channel = 'WHATSAPP' AND status = 'ACTIVE'
                AND external_subject_hash = p_sender AND binding_id <> p_binding) THEN
        RAISE EXCEPTION 'WhatsApp same-owner renewal denied' USING ERRCODE = '42501';
    END IF;
    INSERT INTO business.whatsapp_relationship_route_history VALUES (
        previous.service_tenant_id, previous.sender_hash, previous.tenant_id, previous.binding_id,
        previous.identity_link_id, previous.actor_issuer, previous.actor_id, previous.account_id,
        previous.membership_id, previous.bound_evidence_id, previous.published_at,
        p_published, old_binding.revoked_evidence_id);
    UPDATE business.whatsapp_relationship_routes SET binding_id = p_binding,
        identity_link_id = p_link, bound_evidence_id = p_evidence, published_at = p_published
        WHERE service_tenant_id = p_service AND sender_hash = p_sender AND binding_id = p_previous;
    RETURN true;
END
$function$;
ALTER FUNCTION business.renew_whatsapp_relationship_route(UUID, TEXT, UUID, UUID, UUID, TEXT, UUID, UUID, UUID, UUID, TIMESTAMPTZ) OWNER TO bp_owner;
REVOKE ALL ON FUNCTION business.renew_whatsapp_relationship_route(UUID, TEXT, UUID, UUID, UUID, TEXT, UUID, UUID, UUID, UUID, TIMESTAMPTZ) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.renew_whatsapp_relationship_route(UUID, TEXT, UUID, UUID, UUID, TEXT, UUID, UUID, UUID, UUID, TIMESTAMPTZ) TO business_app;

DO $membership$
BEGIN
    IF current_setting('waooaw.wc196_route_participant_granted_bp_owner', true) = 'true' THEN
        EXECUTE format('REVOKE bp_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
