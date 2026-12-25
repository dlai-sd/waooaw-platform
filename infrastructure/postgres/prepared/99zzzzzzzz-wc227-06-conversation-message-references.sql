-- wc177-apply: update
-- Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md deliverable 1.2 (WC227-R005); Founder direction on H5 (2026-12-25)
-- Constitutional basis: C-023, C-059, C-063
-- PREPARED, NOT APPLIED, NOT IN THE INIT CHAIN. It changes the conversation store, so it waits for a Founder decision; no Demo database change is authorised.
-- Adds two nullable references to a conversation message so history can be tied to what the relationship already has: the approved goal item it
-- concerns (goal_ref, the item id) and the approved workstream it concerns (workstream_ref, the workstream id of an approved PLAN_NODE). Both are NULL
-- unless an authoritative record names them; a conversation is never required to belong to a goal or a workstream, and nothing is back-filled.
-- The Business Platform reads and writes them only through its own references path behind SkillEngine:ConversationReferencesEnabled, so applying this
-- file does not by itself change any behaviour. Nothing here widens a grant: the table-level grants already cover the new columns.
-- Reversible: the columns hold references only, DROP COLUMN removes them. Idempotent. The update job wraps this file in one transaction, so it carries
-- no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.conversation_messages
    ADD COLUMN IF NOT EXISTS goal_ref UUID NULL,
    ADD COLUMN IF NOT EXISTS workstream_ref VARCHAR(128) NULL;

DO $constraint$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'conversation_messages_workstream_ref_check'
          AND conrelid = 'business.conversation_messages'::regclass
    ) THEN
        ALTER TABLE business.conversation_messages
            ADD CONSTRAINT conversation_messages_workstream_ref_check
            CHECK (workstream_ref IS NULL OR length(btrim(workstream_ref)) > 0);
    END IF;
END
$constraint$;

RESET ROLE;
