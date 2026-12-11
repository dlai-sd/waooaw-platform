-- wc177-apply: update
-- Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md section 6, 8 (WC219-R002, WC219-R003, WC219-R004, WC219-R015, WC219-R019)
-- Constitutional basis: C-023, C-059, C-062, C-063, FD-21, FD-22, ADR-068
-- WC-219 (package A): the Contact Book. Contacts, their identities (a keyed hash plus a masked form, never the clear value), the fields a
-- contact said with provenance, threads, the consent ledger, suppression entries, merge proposals, lead case versions, the webhook inbox,
-- the send log and the outbox of inbox events. Every row names its tenant and relationship and sits under the same row security as
-- booking_holds: both must be set for the transaction, so one relationship never sees another's contacts (no pooling, FD-22).
-- History is append-only: lead case versions, contact fields and webhook events are never updated; a consent entry only gains its revoked
-- time. A suppression entry stores the hash only and is never removed by erasure or retention, so a customer's STOP is never forgotten
-- (ADR-068). The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.contacts (
    contact_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    display_name TEXT CHECK (display_name IS NULL OR char_length(display_name) BETWEEN 1 AND 200),
    language TEXT NOT NULL DEFAULT 'en-IN' CHECK (char_length(language) BETWEEN 2 AND 16),
    stage TEXT NOT NULL DEFAULT 'captured' CHECK (char_length(stage) BETWEEN 1 AND 40),
    lost_reason TEXT CHECK (lost_reason IS NULL OR char_length(lost_reason) <= 200),
    source_type TEXT NOT NULL CHECK (char_length(source_type) BETWEEN 1 AND 40),
    source_ref TEXT CHECK (source_ref IS NULL OR char_length(source_ref) BETWEEN 1 AND 128),
    merged_into UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);
ALTER TABLE business.contacts OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_contacts_relationship ON business.contacts (tenant_id, relationship_id, created_at);

CREATE TABLE IF NOT EXISTS business.contact_identities (
    identity_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    contact_id UUID NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('fake', 'whatsapp', 'instagram', 'facebook', 'email')),
    identity_hash TEXT NOT NULL CHECK (identity_hash ~ '^[0-9a-f]{64}$'),
    identity_masked TEXT NOT NULL CHECK (char_length(identity_masked) BETWEEN 1 AND 64),
    provenance TEXT NOT NULL CHECK (provenance IN ('SAID', 'OBSERVED', 'INFERRED', 'OWNER')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);
ALTER TABLE business.contact_identities OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_contact_identities_hash
    ON business.contact_identities (relationship_id, channel, identity_hash);
CREATE INDEX IF NOT EXISTS idx_contact_identities_contact
    ON business.contact_identities (tenant_id, relationship_id, contact_id);

CREATE TABLE IF NOT EXISTS business.contact_fields (
    field_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    contact_id UUID NOT NULL,
    field_key TEXT NOT NULL CHECK (field_key ~ '^[a-z][a-z_]{0,39}$'),
    field_value TEXT NOT NULL CHECK (char_length(field_value) <= 500),
    provenance TEXT NOT NULL CHECK (provenance IN ('SAID', 'OBSERVED', 'INFERRED', 'OWNER')),
    hidden BOOLEAN NOT NULL DEFAULT FALSE,
    evidence_ref TEXT CHECK (evidence_ref IS NULL OR char_length(evidence_ref) <= 128),
    written_by TEXT NOT NULL CHECK (char_length(written_by) BETWEEN 1 AND 128),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);
ALTER TABLE business.contact_fields OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_contact_fields_contact
    ON business.contact_fields (tenant_id, relationship_id, contact_id, field_key, recorded_at DESC);

CREATE TABLE IF NOT EXISTS business.threads (
    thread_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    contact_id UUID NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('fake', 'whatsapp', 'instagram', 'facebook', 'email')),
    state TEXT NOT NULL CHECK (state IN ('OPEN', 'WAITING_OWNER', 'MUTED_BY_OWNER', 'CLOSED')),
    last_inbound_at TIMESTAMPTZ,
    summary TEXT CHECK (summary IS NULL OR char_length(summary) <= 500),
    assistant_introduced BOOLEAN NOT NULL DEFAULT FALSE,
    handover_summary TEXT CHECK (handover_summary IS NULL OR char_length(handover_summary) <= 1000),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
);
ALTER TABLE business.threads OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_threads_contact ON business.threads (tenant_id, relationship_id, contact_id, channel);

CREATE TABLE IF NOT EXISTS business.consent_entries (
    consent_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    contact_id UUID NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('fake', 'whatsapp', 'instagram', 'facebook', 'email')),
    purpose TEXT NOT NULL CHECK (purpose IN ('reply', 'marketing', 'reminder', 'review_ask')),
    source TEXT NOT NULL CHECK (source IN ('CONTACT_OPT_IN', 'CUSTOMER_INITIATED_ENQUIRY', 'IMPORTED_LIST', 'OWNER_DECLARATION')),
    basis TEXT NOT NULL CHECK (char_length(basis) BETWEEN 1 AND 60),
    wording TEXT NOT NULL CHECK (char_length(wording) <= 500),
    enquiry_ref TEXT CHECK (enquiry_ref IS NULL OR char_length(enquiry_ref) BETWEEN 1 AND 128),
    recorded_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ
);
ALTER TABLE business.consent_entries OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_consent_entries_contact
    ON business.consent_entries (tenant_id, relationship_id, contact_id, recorded_at);

-- Only the hash is stored, so the entry outlives the contact it came from.
CREATE TABLE IF NOT EXISTS business.contact_suppressions (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('fake', 'whatsapp', 'instagram', 'facebook', 'email')),
    identity_hash TEXT NOT NULL CHECK (identity_hash ~ '^[0-9a-f]{64}$'),
    wording TEXT NOT NULL CHECK (char_length(wording) <= 40),
    recorded_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (tenant_id, relationship_id, channel, identity_hash)
);
ALTER TABLE business.contact_suppressions OWNER TO bp_owner;

CREATE TABLE IF NOT EXISTS business.merge_proposals (
    proposal_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    contact_a UUID NOT NULL,
    contact_b UUID NOT NULL,
    evidence TEXT NOT NULL CHECK (char_length(evidence) BETWEEN 1 AND 300),
    confidence TEXT NOT NULL CHECK (confidence IN ('TYPED_LINK', 'WEAK', 'CONFLICT')),
    state TEXT NOT NULL CHECK (state IN ('PROPOSED', 'MERGED', 'REJECTED', 'CONFLICT')),
    created_at TIMESTAMPTZ NOT NULL,
    decided_at TIMESTAMPTZ,
    decided_by TEXT CHECK (decided_by IS NULL OR char_length(decided_by) <= 128),
    CHECK (contact_a <> contact_b)
);
ALTER TABLE business.merge_proposals OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_merge_proposals_relationship
    ON business.merge_proposals (tenant_id, relationship_id, state);

CREATE TABLE IF NOT EXISTS business.lead_case_versions (
    lead_id UUID NOT NULL,
    version INTEGER NOT NULL CHECK (version >= 1),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    contact_id UUID NOT NULL,
    thread_id UUID,
    state TEXT NOT NULL CHECK (char_length(state) BETWEEN 1 AND 40),
    classification TEXT CHECK (classification IS NULL OR char_length(classification) <= 40),
    source_ref TEXT NOT NULL CHECK (char_length(source_ref) BETWEEN 1 AND 128),
    recorded_at TIMESTAMPTZ NOT NULL,
    seq BIGINT GENERATED ALWAYS AS IDENTITY,
    PRIMARY KEY (lead_id, version)
);
ALTER TABLE business.lead_case_versions OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_lead_case_versions_contact
    ON business.lead_case_versions (tenant_id, relationship_id, contact_id, recorded_at DESC);

CREATE TABLE IF NOT EXISTS business.inbox_webhook_events (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('fake', 'whatsapp', 'instagram', 'facebook', 'email')),
    event_id TEXT NOT NULL CHECK (char_length(event_id) BETWEEN 1 AND 128),
    payload_digest TEXT NOT NULL CHECK (payload_digest ~ '^[0-9a-f]{64}$'),
    received_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (tenant_id, relationship_id, channel, event_id)
);
ALTER TABLE business.inbox_webhook_events OWNER TO bp_owner;

CREATE TABLE IF NOT EXISTS business.contact_sends (
    send_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    contact_id UUID NOT NULL,
    purpose TEXT NOT NULL CHECK (purpose IN ('reply', 'marketing', 'reminder', 'review_ask')),
    sent_at TIMESTAMPTZ NOT NULL
);
ALTER TABLE business.contact_sends OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_contact_sends_contact
    ON business.contact_sends (tenant_id, relationship_id, contact_id, sent_at DESC);

CREATE TABLE IF NOT EXISTS business.inbox_outbox (
    seq BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    event_id UUID NOT NULL UNIQUE,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    event_type TEXT NOT NULL CHECK (event_type IN (
        'inbox.message_received', 'inbox.thread_taken_over', 'inbox.thread_handed_back', 'consent.changed')),
    contact_id UUID,
    thread_id UUID,
    body TEXT NOT NULL CHECK (char_length(body) <= 2000),
    created_at TIMESTAMPTZ NOT NULL,
    delivered_at TIMESTAMPTZ
);
ALTER TABLE business.inbox_outbox OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_inbox_outbox_pending ON business.inbox_outbox (seq) WHERE delivered_at IS NULL;

-- History is never rewritten: an update of a lead version, a contact field or a webhook event is refused, and a delete only inside the
-- erasure and retention functions below.
CREATE OR REPLACE FUNCTION business.wc219_append_only()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_OP = 'DELETE' THEN
        IF COALESCE(current_setting('app.wc219_erasure', TRUE), '') <> 'on' THEN
            RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
        END IF;
        RETURN OLD;
    END IF;
    RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
END
$function$;

CREATE OR REPLACE TRIGGER trg_lead_case_versions_append_only
    BEFORE UPDATE OR DELETE ON business.lead_case_versions
    FOR EACH ROW EXECUTE FUNCTION business.wc219_append_only();
CREATE OR REPLACE TRIGGER trg_contact_fields_append_only
    BEFORE UPDATE OR DELETE ON business.contact_fields
    FOR EACH ROW EXECUTE FUNCTION business.wc219_append_only();
CREATE OR REPLACE TRIGGER trg_inbox_webhook_events_append_only
    BEFORE UPDATE OR DELETE ON business.inbox_webhook_events
    FOR EACH ROW EXECUTE FUNCTION business.wc219_append_only();

-- A suppression entry is never deleted by anyone: the hash is all it holds and the customer's STOP must outlive her contact.
CREATE OR REPLACE FUNCTION business.wc219_suppression_kept()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    RAISE EXCEPTION 'suppression_kept' USING ERRCODE = 'integrity_constraint_violation';
END
$function$;

CREATE OR REPLACE TRIGGER trg_contact_suppressions_kept
    BEFORE UPDATE OR DELETE ON business.contact_suppressions
    FOR EACH ROW EXECUTE FUNCTION business.wc219_suppression_kept();

ALTER TABLE business.contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.contacts FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contacts_relationship_isolation ON business.contacts;
CREATE POLICY contacts_relationship_isolation ON business.contacts TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS contacts_owner ON business.contacts;
CREATE POLICY contacts_owner ON business.contacts TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.contact_identities ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.contact_identities FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contact_identities_relationship_isolation ON business.contact_identities;
CREATE POLICY contact_identities_relationship_isolation ON business.contact_identities TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS contact_identities_owner ON business.contact_identities;
CREATE POLICY contact_identities_owner ON business.contact_identities TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.contact_fields ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.contact_fields FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contact_fields_relationship_isolation ON business.contact_fields;
CREATE POLICY contact_fields_relationship_isolation ON business.contact_fields TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS contact_fields_owner ON business.contact_fields;
CREATE POLICY contact_fields_owner ON business.contact_fields TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.threads ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.threads FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS threads_relationship_isolation ON business.threads;
CREATE POLICY threads_relationship_isolation ON business.threads TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS threads_owner ON business.threads;
CREATE POLICY threads_owner ON business.threads TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.consent_entries ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.consent_entries FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS consent_entries_relationship_isolation ON business.consent_entries;
CREATE POLICY consent_entries_relationship_isolation ON business.consent_entries TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS consent_entries_owner ON business.consent_entries;
CREATE POLICY consent_entries_owner ON business.consent_entries TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.contact_suppressions ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.contact_suppressions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contact_suppressions_relationship_isolation ON business.contact_suppressions;
CREATE POLICY contact_suppressions_relationship_isolation ON business.contact_suppressions TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS contact_suppressions_owner ON business.contact_suppressions;
CREATE POLICY contact_suppressions_owner ON business.contact_suppressions TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.merge_proposals ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.merge_proposals FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS merge_proposals_relationship_isolation ON business.merge_proposals;
CREATE POLICY merge_proposals_relationship_isolation ON business.merge_proposals TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS merge_proposals_owner ON business.merge_proposals;
CREATE POLICY merge_proposals_owner ON business.merge_proposals TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.lead_case_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.lead_case_versions FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS lead_case_versions_relationship_isolation ON business.lead_case_versions;
CREATE POLICY lead_case_versions_relationship_isolation ON business.lead_case_versions TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS lead_case_versions_owner ON business.lead_case_versions;
CREATE POLICY lead_case_versions_owner ON business.lead_case_versions TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.inbox_webhook_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.inbox_webhook_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS inbox_webhook_events_relationship_isolation ON business.inbox_webhook_events;
CREATE POLICY inbox_webhook_events_relationship_isolation ON business.inbox_webhook_events TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS inbox_webhook_events_owner ON business.inbox_webhook_events;
CREATE POLICY inbox_webhook_events_owner ON business.inbox_webhook_events TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.contact_sends ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.contact_sends FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS contact_sends_relationship_isolation ON business.contact_sends;
CREATE POLICY contact_sends_relationship_isolation ON business.contact_sends TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS contact_sends_owner ON business.contact_sends;
CREATE POLICY contact_sends_owner ON business.contact_sends TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.inbox_outbox ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.inbox_outbox FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS inbox_outbox_relationship_isolation ON business.inbox_outbox;
CREATE POLICY inbox_outbox_relationship_isolation ON business.inbox_outbox TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS inbox_outbox_owner ON business.inbox_outbox;
CREATE POLICY inbox_outbox_owner ON business.inbox_outbox TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.contacts, business.contact_identities, business.contact_fields, business.threads, business.consent_entries,
    business.contact_suppressions, business.merge_proposals, business.lead_case_versions, business.inbox_webhook_events,
    business.contact_sends, business.inbox_outbox FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.contacts, business.contact_identities, business.contact_fields, business.threads,
    business.consent_entries, business.contact_suppressions, business.merge_proposals, business.lead_case_versions,
    business.inbox_webhook_events, business.contact_sends, business.inbox_outbox TO business_app;
GRANT UPDATE (display_name, language, stage, lost_reason, merged_into, updated_at) ON business.contacts TO business_app;
GRANT UPDATE (contact_id) ON business.contact_identities TO business_app;
GRANT UPDATE (contact_id, state, last_inbound_at, summary, assistant_introduced, handover_summary, updated_at)
    ON business.threads TO business_app;
GRANT UPDATE (contact_id, revoked_at) ON business.consent_entries TO business_app;
GRANT UPDATE (contact_id) ON business.contact_sends TO business_app;
GRANT UPDATE (contact_a, contact_b, state, decided_at, decided_by) ON business.merge_proposals TO business_app;
GRANT UPDATE (delivered_at) ON business.inbox_outbox TO business_app;

-- A merge moves the identities, history and sends of the absorbed contact onto the kept one; the field history stays with its contact
-- (it is append-only) and is read through the merge pointer.
-- Erasure of one contact (level 2 case 5): the contact, its identities, fields, threads, consent history, lead versions, sends, merge
-- proposals and booking holds go, a deletion record names each table and the count, and the suppression entries stay (hash only).
CREATE OR REPLACE FUNCTION business.wc219_erase_contact(
    p_tenant uuid,
    p_relationship uuid,
    p_contact uuid,
    p_requested_by text,
    p_as_of timestamptz DEFAULT now()
)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    holds integer; consents integer; sends integer; fields integer; threads_removed integer; leads integer; merges integer;
    identities integer; contacts_removed integer; ids uuid[];
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid
        OR p_relationship IS DISTINCT FROM NULLIF(current_setting('app.current_relationship_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    PERFORM set_config('app.wc219_erasure', 'on', TRUE);
    PERFORM set_config('app.wc217_erasure', 'on', TRUE);
    -- The contact and every contact merged into it.
    ids := ARRAY(
        SELECT c.contact_id FROM business.contacts c
        WHERE c.tenant_id = p_tenant AND c.relationship_id = p_relationship
            AND (c.contact_id = p_contact OR c.merged_into = p_contact)
    );
    DELETE FROM business.booking_holds
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND contact_ref = ANY(ARRAY(SELECT x::text FROM unnest(ids) x));
    GET DIAGNOSTICS holds = ROW_COUNT;
    DELETE FROM business.consent_entries
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND contact_id = ANY(ids);
    GET DIAGNOSTICS consents = ROW_COUNT;
    DELETE FROM business.contact_sends
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND contact_id = ANY(ids);
    GET DIAGNOSTICS sends = ROW_COUNT;
    DELETE FROM business.contact_fields
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND contact_id = ANY(ids);
    GET DIAGNOSTICS fields = ROW_COUNT;
    DELETE FROM business.threads
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND contact_id = ANY(ids);
    GET DIAGNOSTICS threads_removed = ROW_COUNT;
    DELETE FROM business.lead_case_versions
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND contact_id = ANY(ids);
    GET DIAGNOSTICS leads = ROW_COUNT;
    DELETE FROM business.merge_proposals
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND (contact_a = ANY(ids) OR contact_b = ANY(ids));
    GET DIAGNOSTICS merges = ROW_COUNT;
    DELETE FROM business.contact_identities
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND contact_id = ANY(ids);
    GET DIAGNOSTICS identities = ROW_COUNT;
    DELETE FROM business.contacts
        WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND contact_id = ANY(ids);
    GET DIAGNOSTICS contacts_removed = ROW_COUNT;
    INSERT INTO business.memory_deletion_records
        (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
    VALUES
        (p_tenant, p_relationship, 'ERASURE', 'booking_holds', holds, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'consent_entries', consents, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'contact_sends', sends, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'contact_fields', fields, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'threads', threads_removed, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'lead_case_versions', leads, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'merge_proposals', merges, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'contact_identities', identities, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'contacts', contacts_removed, p_requested_by, p_as_of);
    RETURN contacts_removed;
END
$function$;

-- Erasure of a whole relationship's Contact Book, then the context, ledger and booking erasure that already exists. Suppression stays.
CREATE OR REPLACE FUNCTION business.wc219_erase_contact_book(
    p_tenant uuid,
    p_relationship uuid,
    p_requested_by text,
    p_as_of timestamptz DEFAULT now()
)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    book integer;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid
        OR p_relationship IS DISTINCT FROM NULLIF(current_setting('app.current_relationship_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    SELECT business.wc219_clear_contact_book(p_tenant, p_relationship, 'ERASURE', p_requested_by, p_as_of) INTO book;
    RETURN book + business.wc217_erase_relationship(p_tenant, p_relationship, p_requested_by, p_as_of);
END
$function$;

-- Removes every Contact Book table of one relationship except the suppression entries.
CREATE OR REPLACE FUNCTION business.wc219_clear_contact_book(
    p_tenant uuid,
    p_relationship uuid,
    p_reason text,
    p_requested_by text,
    p_as_of timestamptz
)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    consents integer; sends integer; fields integer; threads_removed integer; leads integer; merges integer;
    identities integer; contacts_removed integer; webhooks integer; outbox integer;
BEGIN
    PERFORM set_config('app.wc219_erasure', 'on', TRUE);
    DELETE FROM business.consent_entries WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS consents = ROW_COUNT;
    DELETE FROM business.contact_sends WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS sends = ROW_COUNT;
    DELETE FROM business.contact_fields WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS fields = ROW_COUNT;
    DELETE FROM business.threads WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS threads_removed = ROW_COUNT;
    DELETE FROM business.lead_case_versions WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS leads = ROW_COUNT;
    DELETE FROM business.merge_proposals WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS merges = ROW_COUNT;
    DELETE FROM business.contact_identities WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS identities = ROW_COUNT;
    DELETE FROM business.contacts WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS contacts_removed = ROW_COUNT;
    DELETE FROM business.inbox_webhook_events WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS webhooks = ROW_COUNT;
    DELETE FROM business.inbox_outbox WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS outbox = ROW_COUNT;
    INSERT INTO business.memory_deletion_records
        (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
    VALUES
        (p_tenant, p_relationship, p_reason, 'consent_entries', consents, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'contact_sends', sends, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'contact_fields', fields, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'threads', threads_removed, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'lead_case_versions', leads, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'merge_proposals', merges, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'contact_identities', identities, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'contacts', contacts_removed, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'inbox_webhook_events', webhooks, p_requested_by, p_as_of),
        (p_tenant, p_relationship, p_reason, 'inbox_outbox', outbox, p_requested_by, p_as_of);
    RETURN contacts_removed;
END
$function$;

-- Retention: the life of the relationship plus 90 days, as for booking_holds. Before that date nothing is removed.
CREATE OR REPLACE FUNCTION business.wc219_purge_contact_book_after_relationship(
    p_tenant uuid,
    p_relationship uuid,
    p_relationship_ended_at timestamptz,
    p_as_of timestamptz DEFAULT now()
)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    book integer;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid
        OR p_relationship IS DISTINCT FROM NULLIF(current_setting('app.current_relationship_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    IF p_as_of < p_relationship_ended_at + interval '90 days' THEN
        RETURN 0;
    END IF;
    SELECT business.wc219_clear_contact_book(p_tenant, p_relationship, 'RETENTION', 'retention-job', p_as_of) INTO book;
    RETURN book + business.wc217_purge_booking_holds_after_relationship(p_tenant, p_relationship, p_relationship_ended_at, p_as_of);
END
$function$;

REVOKE ALL ON FUNCTION business.wc219_erase_contact(uuid, uuid, uuid, text, timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc219_erase_contact_book(uuid, uuid, text, timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc219_clear_contact_book(uuid, uuid, text, text, timestamptz) FROM PUBLIC;
REVOKE ALL ON FUNCTION business.wc219_purge_contact_book_after_relationship(uuid, uuid, timestamptz, timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc219_erase_contact(uuid, uuid, uuid, text, timestamptz) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc219_erase_contact_book(uuid, uuid, text, timestamptz) TO business_app;
GRANT EXECUTE ON FUNCTION business.wc219_purge_contact_book_after_relationship(uuid, uuid, timestamptz, timestamptz) TO business_app;
