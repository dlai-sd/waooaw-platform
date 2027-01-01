-- wc177-apply: update
-- Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R005 (finding F9)
-- Constitutional basis: C-001, C-059, C-101
-- WC-236: one eligible conversion per trial and a carry-over that can be retried. The link of a hire to its trial gets a unique claim on the trial (two
-- hires can no longer link the same trial), the time the carry-over finished (a link without it is a carry-over still to do or to heal) and the
-- acquisition intent that made it (a replay of the same intent is recognised as its own earlier link). Billing records at most one hire start per converted
-- trial. Every statement succeeds when already applied. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.trial_hire_links ADD COLUMN IF NOT EXISTS carry_completed_at TIMESTAMPTZ;
ALTER TABLE business.trial_hire_links ADD COLUMN IF NOT EXISTS acquisition_intent_id UUID;

-- A link written before this file existed carried over (or failed to) under the earlier rules; it is treated as finished so that only new links are retried.
UPDATE business.trial_hire_links SET carry_completed_at = linked_at WHERE carry_completed_at IS NULL AND acquisition_intent_id IS NULL;

DO $claim$
BEGIN
    IF EXISTS (
        SELECT 1 FROM business.trial_hire_links GROUP BY tenant_id, trial_id HAVING count(*) > 1
    ) THEN
        RAISE NOTICE 'trial_hire_links holds a trial linked by more than one hire; the unique claim is not created until that is resolved';
    ELSE
        CREATE UNIQUE INDEX IF NOT EXISTS uq_trial_hire_links_one_per_trial
            ON business.trial_hire_links (tenant_id, trial_id);
    END IF;
END
$claim$;

GRANT UPDATE (carry_completed_at) ON business.trial_hire_links TO business_app;
RESET ROLE;
