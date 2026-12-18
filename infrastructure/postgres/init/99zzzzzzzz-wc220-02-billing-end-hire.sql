-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-end-hire-and-handoff-build-pack.md section 6.4 (WC220-R033, WC220-R051)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220: the hire start is the payment provider's confirmation time, never the time a call arrives. razorpay_captures gains the provider's
-- own timestamp for the captured payment (null when the provider did not send one, which billing reports as SERVER_FALLBACK). hire_starts
-- is one row per payment reference: when the hire started, where that time came from, and which trial the payment converted (none for a
-- payment confirmed after the trial end). The payment reference is the key, so a replay returns the same row and nothing is paid twice.
-- Rows are only inserted and read. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

ALTER TABLE business.razorpay_captures
    ADD COLUMN IF NOT EXISTS provider_confirmed_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS business.hire_starts (
    payment_reference TEXT PRIMARY KEY CHECK (length(payment_reference) BETWEEN 1 AND 200),
    customer_id UUID NOT NULL,
    agent_type VARCHAR(64) NOT NULL,
    subscription_id UUID,
    trial_id UUID,
    hire_started_at TIMESTAMPTZ NOT NULL,
    hire_started_at_source TEXT NOT NULL CHECK (hire_started_at_source IN ('PROVIDER', 'SERVER_FALLBACK')),
    trial_started_at TIMESTAMPTZ,
    trial_ends_at TIMESTAMPTZ,
    offer_applies BOOLEAN,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT hire_starts_trial_shape CHECK (
        (trial_id IS NULL AND offer_applies IS NULL AND trial_started_at IS NULL AND trial_ends_at IS NULL)
        OR (trial_id IS NOT NULL AND offer_applies IS NOT NULL AND trial_started_at IS NOT NULL AND trial_ends_at IS NOT NULL)
    )
);
CREATE INDEX IF NOT EXISTS idx_hire_starts_trial
    ON business.hire_starts (trial_id) WHERE trial_id IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_hire_starts_started
    ON business.hire_starts (hire_started_at);

REVOKE ALL ON business.hire_starts FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.hire_starts TO wbe_app;

RESET ROLE;
