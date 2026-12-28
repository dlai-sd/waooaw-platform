-- wc177-apply: update
-- Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R001, WC231-R003, WC231-R004, WC231-R012
-- Constitutional basis: C-023, C-059, C-063, C-078, FD-21, FD-22, ADR-044, ADR-068 Amendment 1 (accepted by the Founder 2026-12-27)
-- WC-231 (additive, after 99zzzzzzzz-wc231-01): the erasable lesson payload table, the selective erasure function and the database consent gate.
-- The lesson text, hypothesis, outcome and their digest live only in payload_store.lesson_payloads, so erasing the payload erases the digest with it. The
-- application role can read and insert only; erasure is one function that checks the caller's relationship scope, empties the payload once and appends one
-- erasure event. The consent gate is off by default (no existing relationship is broken); once the owner switches it on, a missing or withdrawn consent
-- hides and refuses lesson text at the database (fail closed). Switching it on is an owner act gated on the consent wording; production consent collection
-- is not activated by this file. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
GRANT USAGE, CREATE ON SCHEMA payload_store TO bp_owner;
GRANT USAGE ON SCHEMA payload_store TO business_app;
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS payload_store.lesson_payloads (
    payload_ref_id UUID PRIMARY KEY,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    lesson_id TEXT NOT NULL,
    lesson_text TEXT,
    hypothesis TEXT,
    outcome TEXT,
    text_digest TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    erased_at TIMESTAMPTZ,
    CONSTRAINT lesson_payload_erased_is_empty CHECK (
        erased_at IS NULL OR (lesson_text IS NULL AND hypothesis IS NULL AND outcome IS NULL AND text_digest IS NULL)),
    CONSTRAINT lesson_payload_live_has_text CHECK (erased_at IS NOT NULL OR lesson_text IS NOT NULL)
);
CREATE UNIQUE INDEX IF NOT EXISTS uidx_lesson_payloads_lesson ON payload_store.lesson_payloads (tenant_id, relationship_id, lesson_id);

CREATE TABLE IF NOT EXISTS business.wc231_consent_gate (
    singleton BOOLEAN PRIMARY KEY DEFAULT true CHECK (singleton),
    enforced BOOLEAN NOT NULL DEFAULT false,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
INSERT INTO business.wc231_consent_gate (singleton) VALUES (true) ON CONFLICT (singleton) DO NOTHING;

-- True when the gate is off, or when the latest consent event of this relationship is GRANTED. No event means no consent once the gate is on.
CREATE OR REPLACE FUNCTION business.wc231_learning_allowed(p_tenant uuid, p_relationship uuid)
RETURNS boolean
LANGUAGE sql STABLE SET search_path = pg_catalog, business
AS $function$
    SELECT NOT COALESCE((SELECT enforced FROM business.wc231_consent_gate WHERE singleton), false)
        OR COALESCE((SELECT state = 'GRANTED' FROM business.learning_consent_events
                      WHERE tenant_id = p_tenant AND relationship_id = p_relationship ORDER BY epoch DESC LIMIT 1), false)
$function$;

ALTER TABLE payload_store.lesson_payloads ENABLE ROW LEVEL SECURITY;
ALTER TABLE payload_store.lesson_payloads FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS lesson_payloads_read ON payload_store.lesson_payloads;
CREATE POLICY lesson_payloads_read ON payload_store.lesson_payloads FOR SELECT TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID
        AND business.wc231_learning_allowed(tenant_id, relationship_id));
DROP POLICY IF EXISTS lesson_payloads_write ON payload_store.lesson_payloads;
CREATE POLICY lesson_payloads_write ON payload_store.lesson_payloads FOR INSERT TO business_app
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID
        AND business.wc231_learning_allowed(tenant_id, relationship_id));
DROP POLICY IF EXISTS lesson_payloads_owner ON payload_store.lesson_payloads;
CREATE POLICY lesson_payloads_owner ON payload_store.lesson_payloads TO bp_owner USING (true) WITH CHECK (true);

-- Selective erasure of one lesson's payload. It works after consent is withdrawn (it does not read through the consent gate) and only for the caller's own
-- relationship. A lesson that still holds its text in the append-only ledger row (not yet moved) cannot be erased selectively and is reported, never faked.
CREATE OR REPLACE FUNCTION business.wc231_erase_lesson(p_tenant uuid, p_relationship uuid, p_lesson_id text, p_reason text, p_requested_by text)
RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business, payload_store
AS $function$
DECLARE
    v_ref uuid;
    v_changed integer;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid
       OR p_relationship IS DISTINCT FROM NULLIF(current_setting('app.current_relationship_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_mismatch' USING ERRCODE = 'insufficient_privilege';
    END IF;
    SELECT payload_ref_id INTO v_ref FROM business.ledger_lessons
     WHERE tenant_id = p_tenant AND relationship_id = p_relationship AND lesson_id = p_lesson_id;
    IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
    IF v_ref IS NULL THEN RETURN 'LEGACY_INLINE_TEXT'; END IF;
    UPDATE payload_store.lesson_payloads
       SET lesson_text = NULL, hypothesis = NULL, outcome = NULL, text_digest = NULL, erased_at = now()
     WHERE payload_ref_id = v_ref AND erased_at IS NULL;
    GET DIAGNOSTICS v_changed = ROW_COUNT;
    INSERT INTO business.ledger_lesson_erasure_events (tenant_id, relationship_id, lesson_id, reason, requested_by)
    VALUES (p_tenant, p_relationship, p_lesson_id, p_reason, p_requested_by) ON CONFLICT DO NOTHING;
    RETURN CASE WHEN v_changed = 1 THEN 'ERASED' ELSE 'ALREADY_ERASED' END;
END
$function$;
REVOKE ALL ON FUNCTION business.wc231_erase_lesson(uuid, uuid, text, text, text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc231_erase_lesson(uuid, uuid, text, text, text) TO business_app;

-- Whole-relationship erasure and retention delete ledger_lessons rows only through the WC-213 functions, which raise app.wc213_erasure. When a lesson row goes,
-- its payload and its erasure event go with it, so no orphan payload or content-free marker is left (WC231-R006). This is not selective erasure.
CREATE OR REPLACE FUNCTION business.wc231_lesson_deleted()
RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business, payload_store
AS $function$
BEGIN
    IF OLD.payload_ref_id IS NOT NULL THEN
        DELETE FROM payload_store.lesson_payloads WHERE payload_ref_id = OLD.payload_ref_id;
    END IF;
    DELETE FROM business.ledger_lesson_erasure_events
     WHERE tenant_id = OLD.tenant_id AND relationship_id = OLD.relationship_id AND lesson_id = OLD.lesson_id;
    RETURN NULL;
END
$function$;
REVOKE ALL ON FUNCTION business.wc231_lesson_deleted() FROM PUBLIC;
CREATE OR REPLACE TRIGGER trg_ledger_lessons_cleanup
    AFTER DELETE ON business.ledger_lessons
    FOR EACH ROW EXECUTE FUNCTION business.wc231_lesson_deleted();

-- The owner's switch for the consent gate. Not granted to the application role.
CREATE OR REPLACE FUNCTION business.wc231_set_consent_gate(p_enforced boolean)
RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    UPDATE business.wc231_consent_gate SET enforced = p_enforced, changed_at = now() WHERE singleton;
$function$;
REVOKE ALL ON FUNCTION business.wc231_set_consent_gate(boolean) FROM PUBLIC;

RESET ROLE;
GRANT SELECT, INSERT ON payload_store.lesson_payloads TO business_app;
GRANT SELECT ON business.wc231_consent_gate TO business_app;
