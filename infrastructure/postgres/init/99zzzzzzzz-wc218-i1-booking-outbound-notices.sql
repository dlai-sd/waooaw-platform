-- wc177-apply: update
-- Implements: architecture/reference/components/dma-executors-pack.md section 6.7 (WC217-R059: the only way a booking reaches a customer is a queued notice) (WC-218 package I)
-- Constitutional basis: C-023, C-059, C-062, C-063, FD-21, ADR-068, ADR-069
-- WC-218 (package I): the durable queue of booking notices (the confirmation and the payment link) that the message executors read. One row
-- per booking and kind, per relationship, under the same row security as the Contact Book. The row names the contact reference, the booking
-- reference and an opaque link reference; it holds no message text, no amount and no secret. A notice is pending until the sender releases
-- it after the consent, window and quiet-hours re-check; it then reads released, once. The application role may insert and may move a
-- pending notice to released, nothing else. A row leaves only through the erasure and retention functions, which are replaced here so that
-- they also remove the notices. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.booking_outbound_notices (
    notice_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('BOOKING_CONFIRMATION', 'PAYMENT_LINK')),
    contact_ref TEXT NOT NULL CHECK (char_length(contact_ref) BETWEEN 1 AND 128),
    booking_ref UUID NOT NULL,
    link_ref TEXT CHECK (link_ref IS NULL OR char_length(link_ref) BETWEEN 1 AND 500),
    expires_at TIMESTAMPTZ,
    artifact_digest TEXT CHECK (artifact_digest IS NULL OR artifact_digest ~ '^[0-9a-f]{64}$'),
    state TEXT NOT NULL DEFAULT 'PENDING' CHECK (state IN ('PENDING', 'RELEASED')),
    queued_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    released_at TIMESTAMPTZ,
    CHECK (kind <> 'PAYMENT_LINK' OR link_ref IS NOT NULL),
    CHECK ((state = 'PENDING') = (released_at IS NULL))
);
ALTER TABLE business.booking_outbound_notices OWNER TO bp_owner;

CREATE UNIQUE INDEX IF NOT EXISTS uidx_booking_outbound_notices_booking_kind
    ON business.booking_outbound_notices (tenant_id, relationship_id, booking_ref, kind);
CREATE INDEX IF NOT EXISTS idx_booking_outbound_notices_pending
    ON business.booking_outbound_notices (tenant_id, relationship_id, queued_at)
    WHERE state = 'PENDING';

CREATE OR REPLACE FUNCTION business.wc218_booking_notices_guard()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF COALESCE(current_setting('app.wc217_erasure', TRUE), '') <> 'on' THEN
            RAISE EXCEPTION 'booking_notice_not_deletable' USING ERRCODE = 'integrity_constraint_violation';
        END IF;
        RETURN OLD;
    END IF;
    IF NEW.notice_id IS DISTINCT FROM OLD.notice_id
        OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id
        OR NEW.relationship_id IS DISTINCT FROM OLD.relationship_id
        OR NEW.kind IS DISTINCT FROM OLD.kind
        OR NEW.contact_ref IS DISTINCT FROM OLD.contact_ref
        OR NEW.booking_ref IS DISTINCT FROM OLD.booking_ref
        OR NEW.link_ref IS DISTINCT FROM OLD.link_ref
        OR NEW.expires_at IS DISTINCT FROM OLD.expires_at
        OR NEW.artifact_digest IS DISTINCT FROM OLD.artifact_digest
        OR NEW.queued_at IS DISTINCT FROM OLD.queued_at THEN
        RAISE EXCEPTION 'booking_notice_identity_immutable' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF OLD.state = 'RELEASED' THEN
        RAISE EXCEPTION 'booking_notice_already_released' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NEW;
END
$function$;

CREATE OR REPLACE TRIGGER trg_booking_outbound_notices_guard
    BEFORE UPDATE OR DELETE ON business.booking_outbound_notices
    FOR EACH ROW EXECUTE FUNCTION business.wc218_booking_notices_guard();

ALTER TABLE business.booking_outbound_notices ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.booking_outbound_notices FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS booking_outbound_notices_relationship_isolation ON business.booking_outbound_notices;
CREATE POLICY booking_outbound_notices_relationship_isolation ON business.booking_outbound_notices TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS booking_outbound_notices_owner ON business.booking_outbound_notices;
CREATE POLICY booking_outbound_notices_owner ON business.booking_outbound_notices TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.booking_outbound_notices FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.booking_outbound_notices TO business_app;
GRANT UPDATE (state, released_at) ON business.booking_outbound_notices TO business_app;

-- Erasure: the relationship's notices go with its bookings and the rest of its Contact Book rows. Same contract as the WC-217 function it
-- replaces: it accepts only the tenant the transaction is set for and appends a deletion record naming each table and the count.
CREATE OR REPLACE FUNCTION business.wc217_erase_relationship(
    p_tenant uuid,
    p_relationship uuid,
    p_requested_by text,
    p_as_of timestamptz DEFAULT now()
)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    removed integer;
    removed_notices integer;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    PERFORM set_config('app.wc217_erasure', 'on', TRUE);
    DELETE FROM business.booking_outbound_notices WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS removed_notices = ROW_COUNT;
    INSERT INTO business.memory_deletion_records
        (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
    VALUES (p_tenant, p_relationship, 'ERASURE', 'booking_outbound_notices', removed_notices, p_requested_by, p_as_of);
    DELETE FROM business.booking_holds WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS removed = ROW_COUNT;
    INSERT INTO business.memory_deletion_records
        (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
    VALUES (p_tenant, p_relationship, 'ERASURE', 'booking_holds', removed, p_requested_by, p_as_of);
    RETURN removed + removed_notices + business.wc213_erase_relationship(p_tenant, p_relationship, p_requested_by, p_as_of);
END
$function$;

-- Retention: the life of the relationship plus 90 days, for the notices as for the bookings.
CREATE OR REPLACE FUNCTION business.wc217_purge_booking_holds_after_relationship(
    p_tenant uuid,
    p_relationship uuid,
    p_relationship_ended_at timestamptz,
    p_as_of timestamptz DEFAULT now()
)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    removed integer := 0;
    removed_notices integer := 0;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF p_as_of < p_relationship_ended_at + interval '90 days' THEN
        RETURN 0;
    END IF;
    PERFORM set_config('app.wc217_erasure', 'on', TRUE);
    DELETE FROM business.booking_outbound_notices WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS removed_notices = ROW_COUNT;
    IF removed_notices > 0 THEN
        INSERT INTO business.memory_deletion_records
            (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
        VALUES (p_tenant, p_relationship, 'RETENTION', 'booking_outbound_notices', removed_notices, 'retention-job', p_as_of);
    END IF;
    DELETE FROM business.booking_holds WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS removed = ROW_COUNT;
    IF removed > 0 THEN
        INSERT INTO business.memory_deletion_records
            (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
        VALUES (p_tenant, p_relationship, 'RETENTION', 'booking_holds', removed, 'retention-job', p_as_of);
    END IF;
    RETURN removed + removed_notices;
END
$function$;

REVOKE ALL ON FUNCTION business.wc217_erase_relationship(uuid, uuid, text, timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc217_purge_booking_holds_after_relationship(uuid, uuid, timestamptz, timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc217_erase_relationship(uuid, uuid, text, timestamptz) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc217_purge_booking_holds_after_relationship(uuid, uuid, timestamptz, timestamptz) TO business_app;
