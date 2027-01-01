-- wc177-apply: update
-- Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R005 (finding F9)
-- Constitutional basis: C-001, C-059, C-101
-- WC-236: Billing records at most one hire start per converted trial, so two payments can never convert the same trial. Rows with no trial are not
-- constrained. If an earlier payment already converted one trial twice the index is not created and a notice says so (the row lock of the conversion still
-- serialises new payments). Succeeds when already applied. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

DO $start$
BEGIN
    IF EXISTS (
        SELECT 1 FROM business.hire_starts WHERE trial_id IS NOT NULL GROUP BY trial_id HAVING count(*) > 1
    ) THEN
        RAISE NOTICE 'hire_starts holds a trial converted by more than one payment; the unique conversion is not created until that is resolved';
    ELSE
        CREATE UNIQUE INDEX IF NOT EXISTS uq_hire_starts_one_per_trial
            ON business.hire_starts (trial_id) WHERE trial_id IS NOT NULL;
    END IF;
END
$start$;

RESET ROLE;
