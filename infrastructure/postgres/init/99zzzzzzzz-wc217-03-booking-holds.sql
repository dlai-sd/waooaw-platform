-- wc177-apply: update
-- Implements: architecture/reference/components/dma-executors-pack.md section 6.2, 6.5, 6.11 GX-BKP-R003, GX-BKP-R015 (WC217-R048, WC217-R060)
-- Constitutional basis: C-023, C-059, C-062, C-063, FD-21, ADR-068, ADR-069
-- WC-217 (package C): the booking record of the Contact Book. One row per held, confirmed or cancelled slot, per relationship, under the same
-- row security as the Contact Book (tenant and relationship must both be set for the transaction). The row names the service, the slot, the
-- state, the hold expiry, the contact reference, the lead case reference and an opaque payment reference and status; it also keeps the
-- amount and currency the owner approved, a number, so a captured payment can be compared with it. No credential, no payment secret and no
-- calendar lives here: it is a minimal record of what was booked, not a booking product. A second live hold for one owner and slot is
-- refused by the database. A row leaves only through the erasure and retention functions, which append a deletion record in the same
-- transaction. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.booking_holds (
    hold_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    contact_ref TEXT NOT NULL CHECK (char_length(contact_ref) BETWEEN 1 AND 128),
    lead_case_ref TEXT CHECK (lead_case_ref IS NULL OR char_length(lead_case_ref) BETWEEN 1 AND 128),
    service TEXT NOT NULL CHECK (char_length(service) BETWEEN 1 AND 200),
    slot_start TIMESTAMPTZ NOT NULL,
    slot_end TIMESTAMPTZ NOT NULL,
    state TEXT NOT NULL CHECK (
        state IN ('REQUESTED', 'HELD', 'CONFIRMED', 'CANCELLED', 'EXPIRED', 'FAILED', 'OUTCOME_UNKNOWN')
    ),
    hold_expires_at TIMESTAMPTZ NOT NULL,
    payment_ref TEXT CHECK (payment_ref IS NULL OR payment_ref ~ '^[A-Za-z0-9_.:-]{1,128}$'),
    payment_status TEXT CHECK (
        payment_status IS NULL OR payment_status IN ('LINK_ISSUED', 'PAID', 'FAILED', 'EXPIRED', 'RECONCILING')
    ),
    approved_amount_minor BIGINT CHECK (approved_amount_minor IS NULL OR approved_amount_minor > 0),
    approved_currency TEXT CHECK (approved_currency IS NULL OR approved_currency ~ '^[A-Z]{3}$'),
    version INTEGER NOT NULL DEFAULT 1 CHECK (version >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    CHECK (slot_end > slot_start),
    CHECK (hold_expires_at <= slot_start)
);
ALTER TABLE business.booking_holds OWNER TO bp_owner;

-- One live hold per owner and slot. A cancelled, expired or failed row frees the slot; an unknown outcome keeps it, so nothing is double-booked.
CREATE UNIQUE INDEX IF NOT EXISTS uidx_booking_holds_live_slot
    ON business.booking_holds (tenant_id, relationship_id, slot_start)
    WHERE state IN ('REQUESTED', 'HELD', 'CONFIRMED', 'OUTCOME_UNKNOWN');
CREATE UNIQUE INDEX IF NOT EXISTS uidx_booking_holds_payment_ref
    ON business.booking_holds (payment_ref)
    WHERE payment_ref IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_booking_holds_relationship
    ON business.booking_holds (tenant_id, relationship_id, slot_start);
CREATE INDEX IF NOT EXISTS idx_booking_holds_open_payment
    ON business.booking_holds (payment_status)
    WHERE payment_status = 'LINK_ISSUED';
CREATE INDEX IF NOT EXISTS idx_booking_holds_expiry
    ON business.booking_holds (hold_expires_at)
    WHERE state = 'HELD';

CREATE OR REPLACE FUNCTION business.wc217_booking_holds_guard()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF COALESCE(current_setting('app.wc217_erasure', TRUE), '') <> 'on' THEN
            RAISE EXCEPTION 'booking_hold_not_deletable' USING ERRCODE = 'integrity_constraint_violation';
        END IF;
        RETURN OLD;
    END IF;
    IF NEW.hold_id IS DISTINCT FROM OLD.hold_id
        OR NEW.tenant_id IS DISTINCT FROM OLD.tenant_id
        OR NEW.relationship_id IS DISTINCT FROM OLD.relationship_id
        OR NEW.contact_ref IS DISTINCT FROM OLD.contact_ref
        OR NEW.lead_case_ref IS DISTINCT FROM OLD.lead_case_ref
        OR NEW.service IS DISTINCT FROM OLD.service
        OR NEW.slot_start IS DISTINCT FROM OLD.slot_start
        OR NEW.slot_end IS DISTINCT FROM OLD.slot_end
        OR NEW.hold_expires_at IS DISTINCT FROM OLD.hold_expires_at THEN
        RAISE EXCEPTION 'booking_hold_identity_immutable' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN NEW;
END
$function$;

CREATE OR REPLACE TRIGGER trg_booking_holds_guard
    BEFORE UPDATE OR DELETE ON business.booking_holds
    FOR EACH ROW EXECUTE FUNCTION business.wc217_booking_holds_guard();

ALTER TABLE business.booking_holds ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.booking_holds FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS booking_holds_relationship_isolation ON business.booking_holds;
CREATE POLICY booking_holds_relationship_isolation ON business.booking_holds TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS booking_holds_owner ON business.booking_holds;
CREATE POLICY booking_holds_owner ON business.booking_holds TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.booking_holds FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.booking_holds TO business_app;
GRANT UPDATE (state, payment_ref, payment_status, approved_amount_minor, approved_currency, version, updated_at)
    ON business.booking_holds TO business_app;

-- The sweep and the webhook receiver have no relationship in hand: they find a hold by its payment reference or by its state, and then
-- act on it inside a scope set for that one tenant and relationship. These functions return identifiers only.
CREATE OR REPLACE FUNCTION business.wc217_booking_find_by_payment_ref(p_payment_ref text)
RETURNS TABLE (tenant_id uuid, relationship_id uuid, hold_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT h.tenant_id, h.relationship_id, h.hold_id
    FROM business.booking_holds h
    WHERE h.payment_ref = p_payment_ref
$function$;

CREATE OR REPLACE FUNCTION business.wc217_booking_open_payments()
RETURNS TABLE (tenant_id uuid, relationship_id uuid, hold_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT h.tenant_id, h.relationship_id, h.hold_id
    FROM business.booking_holds h
    WHERE h.payment_status = 'LINK_ISSUED'
$function$;

-- An unpaid hold past its expiry. A paid hold and a hold whose payment is being reconciled stay until the owner decides.
CREATE OR REPLACE FUNCTION business.wc217_booking_expired_holds(p_as_of timestamptz)
RETURNS TABLE (tenant_id uuid, relationship_id uuid, hold_id uuid)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    SELECT h.tenant_id, h.relationship_id, h.hold_id
    FROM business.booking_holds h
    WHERE h.state = 'HELD'
        AND h.hold_expires_at <= p_as_of
        AND COALESCE(h.payment_status, '') NOT IN ('PAID', 'RECONCILING')
$function$;

REVOKE ALL ON FUNCTION business.wc217_booking_find_by_payment_ref(text) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc217_booking_open_payments() FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc217_booking_expired_holds(timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc217_booking_find_by_payment_ref(text) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc217_booking_open_payments() TO business_app;
GRANT EXECUTE ON FUNCTION business.wc217_booking_expired_holds(timestamptz) TO business_app;

-- Erasure: the relationship's bookings go with the rest of its Contact Book rows. The function accepts only the tenant the transaction is set
-- for, appends a deletion record naming the table and the count, and then runs the context and ledger erasure of WC-213.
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
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    PERFORM set_config('app.wc217_erasure', 'on', TRUE);
    DELETE FROM business.booking_holds WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS removed = ROW_COUNT;
    INSERT INTO business.memory_deletion_records
        (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
    VALUES (p_tenant, p_relationship, 'ERASURE', 'booking_holds', removed, p_requested_by, p_as_of);
    RETURN removed + business.wc213_erase_relationship(p_tenant, p_relationship, p_requested_by, p_as_of);
END
$function$;

-- Retention: the life of the relationship plus 90 days. The caller passes when the relationship ended; before that date plus 90 days nothing
-- is removed.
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
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF p_as_of < p_relationship_ended_at + interval '90 days' THEN
        RETURN 0;
    END IF;
    PERFORM set_config('app.wc217_erasure', 'on', TRUE);
    DELETE FROM business.booking_holds WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS removed = ROW_COUNT;
    IF removed > 0 THEN
        INSERT INTO business.memory_deletion_records
            (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
        VALUES (p_tenant, p_relationship, 'RETENTION', 'booking_holds', removed, 'retention-job', p_as_of);
    END IF;
    RETURN removed;
END
$function$;

REVOKE ALL ON FUNCTION business.wc217_erase_relationship(uuid, uuid, text, timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc217_purge_booking_holds_after_relationship(uuid, uuid, timestamptz, timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc217_erase_relationship(uuid, uuid, text, timestamptz) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc217_purge_booking_holds_after_relationship(uuid, uuid, timestamptz, timestamptz) TO business_app;
