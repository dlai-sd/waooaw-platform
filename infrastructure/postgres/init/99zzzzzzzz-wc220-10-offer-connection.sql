-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md section 6.7 (WC220-R067)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220 amendment A4: when the owner's own words ask to connect Google, the agent's output carries the closed word `google` so the client can show
-- the connection card. It is kept in the same row as the declaration it came with (the outputs answer reports it for the latest turn) and holds
-- no secret and no content. Safe to re-run. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.conversation_output_declarations
    ADD COLUMN IF NOT EXISTS offer_connection TEXT;
DO $idempotent$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'conversation_output_declarations_offer_connection_values' AND conrelid = 'business.conversation_output_declarations'::regclass) THEN
        ALTER TABLE business.conversation_output_declarations
            ADD CONSTRAINT conversation_output_declarations_offer_connection_values
            CHECK (offer_connection IS NULL OR offer_connection IN ('google'));
    END IF;
END
$idempotent$;
