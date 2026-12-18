-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md section 6.10 (WC220-R065)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220 R065: who confirmed the payment that started a hire. hire_starts gains confirmation_mode (PROVIDER, the default, or SIMULATED) and the
-- source of the hire start time may now also be SIMULATED; a hire is SIMULATED exactly when its time source is. provider_time_basis records what
-- the provider's time was (the webhook event time, or the payment's own created_at), so a time is never presented as more than it is. A simulated
-- confirmation is a labelled record of its own (payment reference prefixed sim_, its own time, the environment it was made in); it is never
-- written to razorpay_captures, so the provider reconciliation never sees it. Existing rows are PROVIDER and unchanged. Rows are only inserted
-- and read. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

ALTER TABLE business.hire_starts
    ADD COLUMN IF NOT EXISTS confirmation_mode TEXT NOT NULL DEFAULT 'PROVIDER';
ALTER TABLE business.hire_starts
    ADD COLUMN IF NOT EXISTS provider_time_basis TEXT;
ALTER TABLE business.razorpay_captures
    ADD COLUMN IF NOT EXISTS provider_time_basis TEXT;

ALTER TABLE business.hire_starts
    DROP CONSTRAINT IF EXISTS hire_starts_hire_started_at_source_check;
DO $idempotent$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'hire_starts_source_values' AND conrelid = 'business.hire_starts'::regclass) THEN
        ALTER TABLE business.hire_starts
            ADD CONSTRAINT hire_starts_source_values
            CHECK (hire_started_at_source IN ('PROVIDER', 'SERVER_FALLBACK', 'SIMULATED'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'hire_starts_confirmation_mode_values' AND conrelid = 'business.hire_starts'::regclass) THEN
        ALTER TABLE business.hire_starts
            ADD CONSTRAINT hire_starts_confirmation_mode_values
            CHECK (confirmation_mode IN ('PROVIDER', 'SIMULATED') AND ((confirmation_mode = 'SIMULATED') = (hire_started_at_source = 'SIMULATED')));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'hire_starts_provider_time_basis_values' AND conrelid = 'business.hire_starts'::regclass) THEN
        ALTER TABLE business.hire_starts
            ADD CONSTRAINT hire_starts_provider_time_basis_values
            CHECK (provider_time_basis IS NULL OR provider_time_basis IN ('PROVIDER_EVENT_TIME', 'PROVIDER_PAYMENT_CREATED'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'razorpay_captures_provider_time_basis_values' AND conrelid = 'business.razorpay_captures'::regclass) THEN
        ALTER TABLE business.razorpay_captures
            ADD CONSTRAINT razorpay_captures_provider_time_basis_values
            CHECK (provider_time_basis IS NULL OR provider_time_basis IN ('PROVIDER_EVENT_TIME', 'PROVIDER_PAYMENT_CREATED'));
    END IF;
END
$idempotent$;

CREATE TABLE IF NOT EXISTS business.simulated_payment_confirmations (
    payment_reference TEXT PRIMARY KEY CHECK (payment_reference LIKE 'sim\_%' AND length(payment_reference) BETWEEN 5 AND 64),
    order_reference TEXT NOT NULL CHECK (order_reference LIKE 'sim\_%' AND length(order_reference) BETWEEN 5 AND 64),
    checkout_intent_id UUID NOT NULL,
    amount_paise BIGINT NOT NULL CHECK (amount_paise > 0),
    confirmed_at TIMESTAMPTZ NOT NULL,
    environment TEXT NOT NULL CHECK (environment IN ('demo', 'uat')),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_simulated_payment_confirmations_intent
    ON business.simulated_payment_confirmations (checkout_intent_id);

REVOKE ALL ON business.simulated_payment_confirmations FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.simulated_payment_confirmations TO wbe_app;

RESET ROLE;
