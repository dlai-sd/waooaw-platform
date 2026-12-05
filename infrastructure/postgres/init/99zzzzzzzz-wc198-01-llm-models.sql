-- Implements: work-contracts/WC-198-founder-models-registry-and-customer-model-picker.md WC198-R001
-- Constitutional basis: C-023, C-051, C-059, C-063
-- WC-198: the Founder's list of language models. A row names a provider that already exists in the provider registry
-- (whose credential is managed on the Founder Providers page), a display name and version, an optional https endpoint,
-- a cost level, whether the model is switched on, and whether it is the default for a free Trial. The table holds no
-- secret: the key stays in Key Vault under the provider's credential. At most one row is the Trial default.
-- Idempotent: Demo re-applies every init file at BP startup.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';

CREATE TABLE IF NOT EXISTS business.llm_models (
    model_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    provider_id UUID NOT NULL REFERENCES business.provider_configs (id),
    display_name TEXT NOT NULL CHECK (length(display_name) BETWEEN 1 AND 80),
    version TEXT NOT NULL CHECK (length(version) BETWEEN 1 AND 40),
    endpoint_url TEXT CHECK (endpoint_url IS NULL OR (endpoint_url ~ '^https://' AND length(endpoint_url) <= 500)),
    cost_tier TEXT NOT NULL CHECK (cost_tier IN ('FREE', 'LOW', 'MEDIUM', 'HIGH')),
    enabled BOOLEAN NOT NULL DEFAULT false,
    trial_default BOOLEAN NOT NULL DEFAULT false,
    guidance TEXT CHECK (guidance IS NULL OR length(guidance) <= 240),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_by TEXT,
    CHECK (NOT trial_default OR enabled)
);
ALTER TABLE business.llm_models OWNER TO bp_owner;

CREATE UNIQUE INDEX IF NOT EXISTS uidx_llm_models_provider_name_version
    ON business.llm_models (provider_id, display_name, version);
CREATE UNIQUE INDEX IF NOT EXISTS uidx_llm_models_one_trial_default
    ON business.llm_models ((true)) WHERE trial_default;

REVOKE ALL ON business.llm_models FROM PUBLIC, business_app;
GRANT SELECT, INSERT, DELETE ON business.llm_models TO business_app;
GRANT UPDATE (provider_id, display_name, version, endpoint_url, cost_tier, enabled, trial_default, guidance, updated_at, updated_by)
    ON business.llm_models TO business_app;

COMMIT;
