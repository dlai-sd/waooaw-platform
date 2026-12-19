-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-tools-spend-and-tranches-build-pack.md section 6.6 and architecture/reference/components/ai-native-trial-benchmark-sources-decision.md section 5 (WC220-R018, WC220-R058)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220 6B. Two small guards, both only added and both safe to re-run.
-- (1) A trial reservation pins the tranche that was open when it was made; when a tranche is pinned it is one of T1 to T4, so the acquisition
--     cost view never reads an invented tranche. Reservations without a tranche (every delivered one) are unchanged.
-- (2) Every stored observation names its source rule (store, derive_only or live_only; WC220-R058). A source the rules table does not know
--     is live_only, and a live_only observation may hold only an evidence reference (a place identifier, a retrieved-at time, a reference),
--     never the content read. Rows written before this file are derive_only, which is what the delivered facts-only store already is.
-- Rows are only inserted and read. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

DO $trial_tranche$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'wallet_reservations_tranche_values' AND conrelid = 'business.wallet_reservations'::regclass
    ) THEN
        ALTER TABLE business.wallet_reservations
            ADD CONSTRAINT wallet_reservations_tranche_values
            CHECK ((pinned_versions ->> 'tranche') IS NULL OR (pinned_versions ->> 'tranche') IN ('T1', 'T2', 'T3', 'T4'));
    END IF;
END
$trial_tranche$;

RESET ROLE;
SET LOCAL ROLE bp_owner;

ALTER TABLE business.observations
    ADD COLUMN IF NOT EXISTS source_rule TEXT NOT NULL DEFAULT 'derive_only';
ALTER TABLE business.observation_facts
    ADD COLUMN IF NOT EXISTS source_rule TEXT NOT NULL DEFAULT 'derive_only';

DO $source_rules$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'observations_source_rule_values' AND conrelid = 'business.observations'::regclass
    ) THEN
        ALTER TABLE business.observations
            ADD CONSTRAINT observations_source_rule_values
            CHECK (source_rule IN ('store', 'derive_only', 'live_only'));
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'observation_facts_source_rule_values' AND conrelid = 'business.observation_facts'::regclass
    ) THEN
        ALTER TABLE business.observation_facts
            ADD CONSTRAINT observation_facts_source_rule_values
            CHECK (source_rule IN ('store', 'derive_only', 'live_only'));
    END IF;
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'observation_facts_live_only_reference_only' AND conrelid = 'business.observation_facts'::regclass
    ) THEN
        ALTER TABLE business.observation_facts
            ADD CONSTRAINT observation_facts_live_only_reference_only
            CHECK (source_rule <> 'live_only' OR (key IN ('place_id', 'retrieved_at', 'evidence_ref') AND NOT google_derived));
    END IF;
END
$source_rules$;

RESET ROLE;
