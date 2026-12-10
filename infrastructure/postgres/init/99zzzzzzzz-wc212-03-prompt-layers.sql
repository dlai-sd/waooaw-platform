-- wc177-apply: update
-- Implements: work-contracts/WC-212-skill-engine.md WC212-R051, WC212-R059, WC212-R067
-- Constitutional basis: C-023, C-059, C-062, C-063
-- WC-212 (pack D section 6, ADR-064 section 3): the platform-wide prompt layer registry. A layer is a named, versioned record;
-- a published version is never edited or deleted and only its status moves (PUBLISHED to RETIRED), so a binding that pinned it
-- stays reproducible. A conversation layer version is released only after its replay set passed; the report is recorded here and
-- never holds customer data. Idempotent. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE TABLE IF NOT EXISTS business.prompt_layers (
    layer_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    layer TEXT NOT NULL CHECK (layer IN ('L1', 'L2', 'L3', 'L4')),
    name TEXT NOT NULL CHECK (name ~ '^[a-z0-9_.]{2,64}$'),
    version INTEGER NOT NULL CHECK (version >= 1),
    text TEXT NOT NULL CHECK (length(text) BETWEEN 1 AND 32000),
    text_digest TEXT NOT NULL CHECK (text_digest ~ '^sha256:[0-9a-f]{64}$'),
    status TEXT NOT NULL DEFAULT 'DRAFT' CHECK (status IN ('DRAFT', 'PUBLISHED', 'RETIRED')),
    owner TEXT NOT NULL CHECK (length(owner) BETWEEN 1 AND 128),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    published_at TIMESTAMPTZ,
    UNIQUE (name, version)
);

CREATE TABLE IF NOT EXISTS business.prompt_layer_replay_reports (
    report_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    layer_id UUID NOT NULL REFERENCES business.prompt_layers(layer_id),
    report_digest TEXT NOT NULL CHECK (report_digest ~ '^sha256:[0-9a-f]{64}$'),
    passed BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE business.prompt_layers OWNER TO bp_owner;
ALTER TABLE business.prompt_layer_replay_reports OWNER TO bp_owner;

CREATE OR REPLACE FUNCTION business.guard_prompt_layer_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Prompt layers are append-only' USING ERRCODE = '55000';
    END IF;
    IF (NEW.layer_id, NEW.layer, NEW.name, NEW.version, NEW.text, NEW.text_digest, NEW.owner, NEW.created_at)
       IS DISTINCT FROM
       (OLD.layer_id, OLD.layer, OLD.name, OLD.version, OLD.text, OLD.text_digest, OLD.owner, OLD.created_at) THEN
        RAISE EXCEPTION 'A prompt layer version is never edited' USING ERRCODE = '55000';
    END IF;
    IF OLD.status <> NEW.status AND NOT (
        (OLD.status = 'DRAFT' AND NEW.status = 'PUBLISHED') OR (OLD.status = 'PUBLISHED' AND NEW.status = 'RETIRED')
    ) THEN
        RAISE EXCEPTION 'Prompt layer status transition is invalid' USING ERRCODE = '55000';
    END IF;
    RETURN NEW;
END $$;

CREATE OR REPLACE TRIGGER prompt_layers_immutable
    BEFORE UPDATE OR DELETE ON business.prompt_layers
    FOR EACH ROW EXECUTE FUNCTION business.guard_prompt_layer_immutable();

REVOKE ALL ON business.prompt_layers, business.prompt_layer_replay_reports FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.prompt_layers, business.prompt_layer_replay_reports TO business_app;
GRANT UPDATE (status, published_at) ON business.prompt_layers TO business_app;
