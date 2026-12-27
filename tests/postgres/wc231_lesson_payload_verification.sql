-- Verification script for 99zzzzzzzz-wc231-01 (run against a throwaway PostgreSQL after the WC-212/213 migrations; every assertion raises on failure).
\set ON_ERROR_STOP on
SET ROLE bp_owner;
INSERT INTO business.ledger_lessons (lesson_id, tenant_id, relationship_id, skill_id, lesson_text, hypothesis, outcome)
VALUES ('ls_aaaaaaaa1', '11111111-1111-4111-8111-111111111111', '22222222-2222-4222-8222-222222222222', 'SKILL', 'text one', 'h', 'o'),
       ('ls_aaaaaaaa2', '11111111-1111-4111-8111-111111111111', '22222222-2222-4222-8222-222222222222', 'SKILL', 'text two', NULL, NULL);

-- 1. A direct UPDATE of any column is refused, even by the owner.
DO $$ BEGIN
    BEGIN UPDATE business.ledger_lessons SET lesson_text = 'changed' WHERE lesson_id = 'ls_aaaaaaaa1';
        RAISE EXCEPTION 'direct update was allowed';
    EXCEPTION WHEN integrity_constraint_violation THEN NULL; END;
END $$;

-- 2. The audited move works once per row and nulls only the text columns.
DO $$ DECLARE ok boolean; BEGIN
    ok := business.wc231_move_lesson_text('ls_aaaaaaaa1', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa');
    IF NOT ok THEN RAISE EXCEPTION 'move did not happen'; END IF;
    IF (SELECT lesson_text FROM business.ledger_lessons WHERE lesson_id = 'ls_aaaaaaaa1') IS NOT NULL THEN RAISE EXCEPTION 'text stayed'; END IF;
    IF (SELECT payload_ref_id FROM business.ledger_lessons WHERE lesson_id = 'ls_aaaaaaaa1') <> 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa' THEN RAISE EXCEPTION 'ref not set'; END IF;
    IF business.wc231_move_lesson_text('ls_aaaaaaaa1', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb') THEN RAISE EXCEPTION 'second move allowed'; END IF;
    IF (SELECT count(*) FROM business.wc231_text_migration_audit) <> 1 THEN RAISE EXCEPTION 'audit missing'; END IF;
END $$;

-- 3. The application role cannot run the move or the close function.
RESET ROLE;
SET ROLE business_app;
DO $$ BEGIN
    BEGIN PERFORM business.wc231_move_lesson_text('ls_aaaaaaaa2', 'cccccccc-cccc-4ccc-8ccc-cccccccccccc');
        RAISE EXCEPTION 'application role ran the move';
    EXCEPTION WHEN insufficient_privilege THEN NULL; END;
    BEGIN PERFORM business.wc231_close_text_migration();
        RAISE EXCEPTION 'application role closed the window';
    EXCEPTION WHEN insufficient_privilege THEN NULL; END;
END $$;
RESET ROLE;

-- 4. Closing the window refuses the move for ever; every UPDATE stays refused.
SET ROLE bp_owner;
SELECT business.wc231_close_text_migration();
DO $$ BEGIN
    BEGIN PERFORM business.wc231_move_lesson_text('ls_aaaaaaaa2', 'dddddddd-dddd-4ddd-8ddd-dddddddddddd');
        RAISE EXCEPTION 'move after close';
    EXCEPTION WHEN insufficient_privilege THEN NULL; END;
    BEGIN UPDATE business.ledger_lessons SET payload_ref_id = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee' WHERE lesson_id = 'ls_aaaaaaaa2';
        RAISE EXCEPTION 'update after close';
    EXCEPTION WHEN integrity_constraint_violation THEN NULL; END;
END $$;

-- 5. The new event tables are append-only.
INSERT INTO business.learning_consent_events (tenant_id, relationship_id, state, recorded_by)
VALUES ('11111111-1111-4111-8111-111111111111', '22222222-2222-4222-8222-222222222222', 'GRANTED', 'owner');
INSERT INTO business.learning_consent_events (tenant_id, relationship_id, state, recorded_by)
VALUES ('11111111-1111-4111-8111-111111111111', '22222222-2222-4222-8222-222222222222', 'WITHDRAWN', 'owner');
DO $$ BEGIN
    IF (SELECT max(epoch) FROM business.learning_consent_events) <= (SELECT min(epoch) FROM business.learning_consent_events) THEN RAISE EXCEPTION 'epoch not monotone'; END IF;
    BEGIN UPDATE business.learning_consent_events SET state = 'GRANTED';
        RAISE EXCEPTION 'consent event updated';
    EXCEPTION WHEN integrity_constraint_violation THEN NULL; END;
END $$;
SELECT 'WC231-01 verification passed';
