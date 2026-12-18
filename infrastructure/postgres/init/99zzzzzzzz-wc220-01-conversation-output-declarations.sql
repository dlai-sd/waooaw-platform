-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-induction-puzzle-and-conversation-build-pack.md section 6.2 (WC220-R061)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220: the output declarations an agent sends with a conversation turn (the puzzle of the AI Native trial). One row per declaration the
-- runtime event output.declared carried, kept apart from conversation_events so the closed public event vocabulary does not change. A row
-- is the declaration the agent wrote, validated in shape by Business Platform, plus its plain fallback blocks; it holds no secret and no
-- raw customer message. Rows are only inserted and read; a newer declaration for the same component replaces the older one in the read, it
-- never edits it. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.conversation_output_declarations (
    declaration_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    conversation_id UUID NOT NULL,
    execution_id UUID NOT NULL,
    sequence BIGINT NOT NULL CHECK (sequence >= 1), -- noqa: RF04
    output_id TEXT NOT NULL CHECK (char_length(output_id) BETWEEN 1 AND 128),
    component_id TEXT NOT NULL CHECK (char_length(component_id) BETWEEN 1 AND 128),
    component_kind TEXT NOT NULL CHECK (component_kind ~ '^[A-Z][A-Z_]{0,39}$'),
    kind_version INTEGER NOT NULL CHECK (kind_version >= 1),
    declaration_json JSONB NOT NULL CHECK (octet_length(declaration_json::text) <= 65536),
    fallback_json JSONB NOT NULL CHECK (jsonb_typeof(fallback_json) = 'array' AND octet_length(fallback_json::text) <= 16384),
    piece_states_json JSONB CHECK (piece_states_json IS NULL OR (jsonb_typeof(piece_states_json) = 'object' AND octet_length(piece_states_json::text) <= 393216)),
    declared_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT conversation_output_declarations_conversation_fk FOREIGN KEY (conversation_id)
    REFERENCES business.conversations (conversation_id)
);
ALTER TABLE business.conversation_output_declarations OWNER TO bp_owner;

-- The piece of the puzzle the customer pointed at when sending one message. A separate table, so the delivered message row is untouched.
CREATE TABLE IF NOT EXISTS business.conversation_message_pointers (
    tenant_id UUID NOT NULL,
    message_id UUID NOT NULL,
    conversation_id UUID NOT NULL,
    pointed_piece_id TEXT NOT NULL CHECK (pointed_piece_id ~ '^[A-Za-z0-9_.-]{1,64}$'),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, message_id),
    CONSTRAINT conversation_message_pointers_message_fk FOREIGN KEY (message_id)
    REFERENCES business.conversation_messages (message_id)
);
ALTER TABLE business.conversation_message_pointers OWNER TO bp_owner;
ALTER TABLE business.conversation_message_pointers ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.conversation_message_pointers FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS conversation_message_pointers_tenant_isolation ON business.conversation_message_pointers;
CREATE POLICY conversation_message_pointers_tenant_isolation ON business.conversation_message_pointers TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS conversation_message_pointers_owner ON business.conversation_message_pointers;
CREATE POLICY conversation_message_pointers_owner ON business.conversation_message_pointers TO bp_owner USING (true) WITH CHECK (true);
REVOKE ALL ON business.conversation_message_pointers FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.conversation_message_pointers TO business_app;

CREATE UNIQUE INDEX IF NOT EXISTS uidx_conversation_output_declarations_event
    ON business.conversation_output_declarations (tenant_id, execution_id, sequence);
CREATE INDEX IF NOT EXISTS idx_conversation_output_declarations_latest
    ON business.conversation_output_declarations (tenant_id, relationship_id, declared_at DESC);

ALTER TABLE business.conversation_output_declarations ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.conversation_output_declarations FORCE ROW LEVEL SECURITY;
DROP POLICY IF EXISTS conversation_output_declarations_tenant_isolation ON business.conversation_output_declarations;
CREATE POLICY conversation_output_declarations_tenant_isolation ON business.conversation_output_declarations TO business_app
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', TRUE), '')::UUID);
DROP POLICY IF EXISTS conversation_output_declarations_owner ON business.conversation_output_declarations;
CREATE POLICY conversation_output_declarations_owner ON business.conversation_output_declarations TO bp_owner USING (true) WITH CHECK (true);

REVOKE ALL ON business.conversation_output_declarations FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.conversation_output_declarations TO business_app;
