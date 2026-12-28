-- wc177-apply: update
-- Implements: work-contracts/WC-231-learning-ledger-text-storage-and-erasure.md WC231-R001, WC231-R002, WC231-R003, WC231-R004, WC231-R012
-- Constitutional basis: C-023, C-059, C-063, C-078, FD-21, FD-22, ADR-044, ADR-068 Amendment 1 (accepted by the Founder 2026-12-27)
-- WC-231 (foundation, additive): lesson free text moves to the erasable payload store. The ledger keeps only a random payload reference; the digest of the
-- text lives only in the payload store, so it is erased with it. Erasure state is derived (the payload erased_at plus an append-only erasure event), never a
-- mutable column. The only UPDATE the ledger_lessons guard allows is one audited, once-per-row move of a lesson's text columns to NULL together with setting
-- payload_ref_id, while the migration window is open and only through the function below, which only bp_owner can run; closing the window refuses it forever.
-- A consent event table with an epoch is added (append-only). The read gate that uses it waits for the consent wording (counsel) and is not applied here.
-- Nothing is written to existing rows by this file. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.ledger_lessons ADD COLUMN IF NOT EXISTS payload_ref_id UUID;
ALTER TABLE business.ledger_lessons ALTER COLUMN lesson_text DROP NOT NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_ledger_lessons_payload_ref
    ON business.ledger_lessons (payload_ref_id) WHERE payload_ref_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS business.ledger_lesson_erasure_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    lesson_id TEXT NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('CUSTOMER_REQUEST', 'CONSENT_WITHDRAWN', 'RETENTION')),
    requested_by TEXT NOT NULL CHECK (length(requested_by) BETWEEN 1 AND 128),
    erased_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.ledger_lesson_erasure_events OWNER TO bp_owner;
CREATE UNIQUE INDEX IF NOT EXISTS uidx_ledger_lesson_erasure_once ON business.ledger_lesson_erasure_events (tenant_id, relationship_id, lesson_id);

CREATE TABLE IF NOT EXISTS business.learning_consent_events (
    event_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('GRANTED', 'WITHDRAWN')),
    epoch BIGINT GENERATED ALWAYS AS IDENTITY,
    recorded_by TEXT NOT NULL CHECK (length(recorded_by) BETWEEN 1 AND 128),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.learning_consent_events OWNER TO bp_owner;
CREATE INDEX IF NOT EXISTS idx_learning_consent_relationship ON business.learning_consent_events (tenant_id, relationship_id, epoch DESC);

CREATE TABLE IF NOT EXISTS business.wc231_text_migration_window (
    singleton BOOLEAN PRIMARY KEY DEFAULT true CHECK (singleton),
    closed_at TIMESTAMPTZ
);
ALTER TABLE business.wc231_text_migration_window OWNER TO bp_owner;
INSERT INTO business.wc231_text_migration_window (singleton) VALUES (true) ON CONFLICT (singleton) DO NOTHING;

CREATE TABLE IF NOT EXISTS business.wc231_text_migration_audit (
    audit_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    lesson_id TEXT NOT NULL UNIQUE,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    payload_ref_id UUID NOT NULL,
    performed_by TEXT NOT NULL,
    performed_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
ALTER TABLE business.wc231_text_migration_audit OWNER TO bp_owner;

-- The guard for ledger_lessons: an UPDATE is refused unless it is the one audited text move; a DELETE needs the erasure flag, as before.
CREATE OR REPLACE FUNCTION business.wc231_lesson_guard()
RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, business
AS $function$
BEGIN
    IF TG_OP = 'UPDATE' THEN
        IF COALESCE(current_setting('app.wc231_text_migration', TRUE), '') = 'on'
           AND OLD.payload_ref_id IS NULL AND NEW.payload_ref_id IS NOT NULL AND NEW.lesson_text IS NULL
           AND NEW.lesson_id IS NOT DISTINCT FROM OLD.lesson_id
           AND NEW.tenant_id IS NOT DISTINCT FROM OLD.tenant_id
           AND NEW.relationship_id IS NOT DISTINCT FROM OLD.relationship_id
           AND NEW.skill_id IS NOT DISTINCT FROM OLD.skill_id
           AND NEW.created_from_reconciliation_id IS NOT DISTINCT FROM OLD.created_from_reconciliation_id
           AND NEW.created_at IS NOT DISTINCT FROM OLD.created_at THEN
            RETURN NEW;
        END IF;
        RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    IF COALESCE(current_setting('app.wc213_erasure', TRUE), '') <> 'on' THEN
        RAISE EXCEPTION 'append_only_row' USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN OLD;
END
$function$;

CREATE OR REPLACE TRIGGER trg_ledger_lessons_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_lessons
    FOR EACH ROW EXECUTE FUNCTION business.wc231_lesson_guard();

-- The one audited move of an existing lesson's text out of the ledger row. The caller has already written the text to the payload store under p_payload_ref.
CREATE OR REPLACE FUNCTION business.wc231_move_lesson_text(p_lesson_id text, p_payload_ref uuid)
RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    moved integer;
    rel_tenant uuid;
    rel_relationship uuid;
BEGIN
    IF EXISTS (SELECT 1 FROM business.wc231_text_migration_window WHERE closed_at IS NOT NULL) THEN
        RAISE EXCEPTION 'migration_window_closed' USING ERRCODE = 'insufficient_privilege';
    END IF;
    PERFORM set_config('app.wc231_text_migration', 'on', TRUE);
    UPDATE business.ledger_lessons
       SET payload_ref_id = p_payload_ref, lesson_text = NULL, hypothesis = NULL, outcome = NULL
     WHERE lesson_id = p_lesson_id AND payload_ref_id IS NULL
    RETURNING tenant_id, relationship_id INTO rel_tenant, rel_relationship;
    GET DIAGNOSTICS moved = ROW_COUNT;
    PERFORM set_config('app.wc231_text_migration', 'off', TRUE);
    IF moved = 0 THEN
        RETURN false;
    END IF;
    INSERT INTO business.wc231_text_migration_audit (lesson_id, tenant_id, relationship_id, payload_ref_id, performed_by)
    VALUES (p_lesson_id, rel_tenant, rel_relationship, p_payload_ref, session_user);
    RETURN true;
END
$function$;
REVOKE ALL ON FUNCTION business.wc231_move_lesson_text(text, uuid) FROM PUBLIC;

-- Closing the window is permanent: the move function then refuses and the guard refuses every other UPDATE.
CREATE OR REPLACE FUNCTION business.wc231_close_text_migration()
RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
    UPDATE business.wc231_text_migration_window SET closed_at = COALESCE(closed_at, now()) WHERE singleton;
$function$;
REVOKE ALL ON FUNCTION business.wc231_close_text_migration() FROM PUBLIC;

-- Row security and grants follow the ledger tables: one relationship at a time for the application role, the owner sees all.
ALTER TABLE business.ledger_lesson_erasure_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.ledger_lesson_erasure_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS ledger_lesson_erasure_events_relationship_isolation ON business.ledger_lesson_erasure_events;
CREATE POLICY ledger_lesson_erasure_events_relationship_isolation ON business.ledger_lesson_erasure_events TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS ledger_lesson_erasure_events_owner ON business.ledger_lesson_erasure_events;
CREATE POLICY ledger_lesson_erasure_events_owner ON business.ledger_lesson_erasure_events TO bp_owner USING (true) WITH CHECK (true);

ALTER TABLE business.learning_consent_events ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.learning_consent_events FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS learning_consent_events_relationship_isolation ON business.learning_consent_events;
CREATE POLICY learning_consent_events_relationship_isolation ON business.learning_consent_events TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID
        AND relationship_id = NULLIF(current_setting('app.current_relationship_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS learning_consent_events_owner ON business.learning_consent_events;
CREATE POLICY learning_consent_events_owner ON business.learning_consent_events TO bp_owner USING (true) WITH CHECK (true);

CREATE OR REPLACE TRIGGER trg_ledger_lesson_erasure_events_append_only
    BEFORE UPDATE OR DELETE ON business.ledger_lesson_erasure_events
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();
CREATE OR REPLACE TRIGGER trg_learning_consent_events_append_only
    BEFORE UPDATE OR DELETE ON business.learning_consent_events
    FOR EACH ROW EXECUTE FUNCTION business.wc213_append_only();

GRANT SELECT, INSERT ON business.ledger_lesson_erasure_events, business.learning_consent_events TO business_app;
