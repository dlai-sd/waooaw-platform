-- wc177-apply: update
-- Implements: work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md WC236-R005 (finding F9)
-- Constitutional basis: C-001, C-059, C-101
-- WC-236: one eligible conversion per trial and a carry-over that can be retried. The link of a hire to its trial gets a unique claim on the trial, the time the
-- carry-over finished (a link without it is a carry-over still to do or to heal) and the acquisition intent that made it (a replay of the same intent is recognised as
-- its own earlier link).
-- Historical duplicates are never hidden: every link that is not the earliest claim of its trial is flagged claim_quarantined and recorded in
-- business.trial_hire_link_quarantine with its own reconciliation id, readable through business.trial_hire_link_quarantine_open. The unique index covers every row
-- that is not quarantined, so it is enforced for all new rows from the moment it exists. No historical link is marked carried: carry_completed_at stays empty until the
-- sweep has actually carried (or re-checked) the hire, which is safe because every carried item is keyed and written once.
-- Every statement succeeds when already applied. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.trial_hire_links ADD COLUMN IF NOT EXISTS carry_completed_at TIMESTAMPTZ;
ALTER TABLE business.trial_hire_links ADD COLUMN IF NOT EXISTS acquisition_intent_id UUID;
ALTER TABLE business.trial_hire_links ADD COLUMN IF NOT EXISTS claim_quarantined BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE IF NOT EXISTS business.trial_hire_link_quarantine (
    reconciliation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL,
    hire_relationship_id UUID NOT NULL,
    trial_id UUID NOT NULL,
    claimed_by_hire_relationship_id UUID NOT NULL,
    reason TEXT NOT NULL DEFAULT 'HISTORICAL_DUPLICATE_TRIAL_CLAIM',
    state TEXT NOT NULL DEFAULT 'OPEN' CHECK (state IN ('OPEN', 'RECONCILED')),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reconciled_at TIMESTAMPTZ,
    UNIQUE (tenant_id, hire_relationship_id)
);
ALTER TABLE business.trial_hire_link_quarantine OWNER TO bp_owner;
REVOKE ALL ON business.trial_hire_link_quarantine FROM PUBLIC;
GRANT SELECT ON business.trial_hire_link_quarantine TO business_app;

-- The earliest link of a trial keeps the claim; each later one is quarantined with a record naming the hire that holds the claim.
WITH ranked AS (
    SELECT tenant_id, hire_relationship_id, trial_id,
           first_value(hire_relationship_id) OVER w AS holder,
           row_number() OVER w AS position
    FROM business.trial_hire_links
    WHERE NOT claim_quarantined
    WINDOW w AS (PARTITION BY tenant_id, trial_id ORDER BY linked_at, hire_relationship_id)
), duplicates AS (
    SELECT * FROM ranked WHERE position > 1
), recorded AS (
    INSERT INTO business.trial_hire_link_quarantine (tenant_id, hire_relationship_id, trial_id, claimed_by_hire_relationship_id)
    SELECT tenant_id, hire_relationship_id, trial_id, holder FROM duplicates
    ON CONFLICT (tenant_id, hire_relationship_id) DO NOTHING
    RETURNING tenant_id
)
UPDATE business.trial_hire_links link
SET claim_quarantined = TRUE
FROM duplicates
WHERE link.tenant_id = duplicates.tenant_id AND link.hire_relationship_id = duplicates.hire_relationship_id;

CREATE UNIQUE INDEX IF NOT EXISTS uq_trial_hire_links_one_claim_per_trial
    ON business.trial_hire_links (tenant_id, trial_id) WHERE NOT claim_quarantined;

CREATE OR REPLACE VIEW business.trial_hire_link_quarantine_open AS
    SELECT reconciliation_id, tenant_id, hire_relationship_id, trial_id, claimed_by_hire_relationship_id, reason, recorded_at
    FROM business.trial_hire_link_quarantine WHERE state = 'OPEN';
ALTER VIEW business.trial_hire_link_quarantine_open OWNER TO bp_owner;
GRANT SELECT ON business.trial_hire_link_quarantine_open TO business_app;

GRANT UPDATE (carry_completed_at) ON business.trial_hire_links TO business_app;
RESET ROLE;
