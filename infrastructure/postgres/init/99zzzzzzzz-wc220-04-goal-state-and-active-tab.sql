-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md section 6.7 (WC220-R024, R026 to R030, R049)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220 story 4: the goal state the agent returns with its output declarations (kept next to the piece states, in the same row, bounded) and the
-- workspace tab the customer was on when sending one message (kept with the pointer row, so the delivered message row is untouched). The goal
-- state holds the customer's goals with their quotes, the lessons from their edits and the calibration log; it holds no secret and no contact
-- detail. A message may now carry a tab without pointing at a piece, so the pointed piece becomes optional. The update job wraps this file in one
-- transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.conversation_output_declarations
    ADD COLUMN IF NOT EXISTS goal_state_json JSONB;
ALTER TABLE business.conversation_output_declarations
    DROP CONSTRAINT IF EXISTS conversation_output_declarations_goal_state_bound;
DO $idempotent$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'conversation_output_declarations_goal_state_bound' AND conrelid = 'business.conversation_output_declarations'::regclass) THEN
        ALTER TABLE business.conversation_output_declarations
            ADD CONSTRAINT conversation_output_declarations_goal_state_bound
            CHECK (goal_state_json IS NULL OR (jsonb_typeof(goal_state_json) = 'object' AND octet_length(goal_state_json::text) <= 524288));
    END IF;
END
$idempotent$;

ALTER TABLE business.conversation_message_pointers
    ALTER COLUMN pointed_piece_id DROP NOT NULL;
ALTER TABLE business.conversation_message_pointers
    ADD COLUMN IF NOT EXISTS active_tab TEXT;
ALTER TABLE business.conversation_message_pointers
    DROP CONSTRAINT IF EXISTS conversation_message_pointers_active_tab_values;
DO $idempotent$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'conversation_message_pointers_active_tab_values' AND conrelid = 'business.conversation_message_pointers'::regclass) THEN
        ALTER TABLE business.conversation_message_pointers
            ADD CONSTRAINT conversation_message_pointers_active_tab_values
            CHECK (active_tab IS NULL OR active_tab IN ('INDUCT', 'GOALS', 'OPERATIONS'));
    END IF;
END
$idempotent$;
