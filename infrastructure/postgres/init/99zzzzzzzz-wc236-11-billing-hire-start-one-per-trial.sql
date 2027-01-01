-- wc177-apply: update
-- Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R005 (finding F9)
-- Constitutional basis: C-001, C-059, C-101
-- WC-236: Billing records at most one hire start per converted trial, so two payments can never convert the same trial. Rows with no trial are not
-- constrained. Historical duplicates are never hidden: every hire start that is not the earliest for its trial is flagged trial_claim_quarantined and recorded in
-- business.hire_start_quarantine with its own reconciliation id (business.hire_start_quarantine_open lists the open ones). The unique index covers every row that is
-- not quarantined, so it is enforced for all new rows from the moment it exists. Succeeds when already applied. The update job wraps this file in one transaction, so it
-- carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
-- The principal hand-off makes bp_owner the owner of every business table, so apply as bp_owner; only a table still owned by wbe_owner is altered as wbe_owner.
SET LOCAL ROLE bp_owner;
DO $owner$
DECLARE
    table_owner name;
BEGIN
    SELECT pg_get_userbyid(c.relowner) INTO table_owner FROM pg_class c WHERE c.oid = 'business.hire_starts'::regclass;
    IF table_owner = 'wbe_owner' THEN
        SET LOCAL ROLE wbe_owner;
    ELSIF table_owner <> 'bp_owner' THEN
        RAISE EXCEPTION 'business.hire_starts is owned by %, not by bp_owner or wbe_owner', table_owner USING ERRCODE = '42501';
    END IF;
END
$owner$;

ALTER TABLE business.hire_starts ADD COLUMN IF NOT EXISTS trial_claim_quarantined BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS business.hire_start_quarantine (
    reconciliation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    payment_reference TEXT NOT NULL UNIQUE,
    trial_id UUID NOT NULL,
    claimed_by_payment_reference TEXT NOT NULL,
    reason TEXT NOT NULL DEFAULT 'HISTORICAL_DUPLICATE_TRIAL_CONVERSION',
    state TEXT NOT NULL DEFAULT 'OPEN' CHECK (state IN ('OPEN', 'RECONCILED')),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reconciled_at TIMESTAMPTZ
);

WITH ranked AS (
    SELECT payment_reference, trial_id,
           first_value(payment_reference) OVER w AS holder,
           row_number() OVER w AS position
    FROM business.hire_starts
    WHERE trial_id IS NOT NULL AND NOT trial_claim_quarantined
    WINDOW w AS (PARTITION BY trial_id ORDER BY hire_started_at, payment_reference)
), duplicates AS (
    SELECT * FROM ranked WHERE position > 1
), recorded AS (
    INSERT INTO business.hire_start_quarantine (payment_reference, trial_id, claimed_by_payment_reference)
    SELECT payment_reference, trial_id, holder FROM duplicates
    ON CONFLICT (payment_reference) DO NOTHING
    RETURNING payment_reference
)
UPDATE business.hire_starts start
SET trial_claim_quarantined = TRUE
FROM duplicates
WHERE start.payment_reference = duplicates.payment_reference;

CREATE UNIQUE INDEX IF NOT EXISTS uq_hire_starts_one_per_trial
    ON business.hire_starts (trial_id) WHERE trial_id IS NOT NULL AND NOT trial_claim_quarantined;

CREATE OR REPLACE VIEW business.hire_start_quarantine_open AS
    SELECT reconciliation_id, payment_reference, trial_id, claimed_by_payment_reference, reason, recorded_at
    FROM business.hire_start_quarantine WHERE state = 'OPEN';

RESET ROLE;
