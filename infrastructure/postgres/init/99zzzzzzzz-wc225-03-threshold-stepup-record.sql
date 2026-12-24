-- wc177-apply: update
-- Implements: architecture/reference/components/professional-intelligence-3-quality-thresholds-and-founder-screen-build-pack.md section 5.2
-- Implements: work-contracts/WC-225-common-professional-intelligence-engine.md WC225-R018
-- Constitutional basis: C-049, C-059, C-063
-- WC-225 (pull request F): every threshold change, clear and loosening acknowledgement records the evidence of the fresh step-up that
-- authorised it: a reference (a digest of subject, session and sign-in time; never a token) and the sign-in time. Both columns are
-- additive and nullable, so events written before this file keep their version 1 hash line and still verify. The reference enters the
-- hash chain of an event that has it. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.quality_threshold_events ADD COLUMN IF NOT EXISTS stepup_ref TEXT;
ALTER TABLE business.quality_threshold_events ADD COLUMN IF NOT EXISTS stepup_at TIMESTAMPTZ;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'quality_threshold_events_stepup_chk'
          AND conrelid = 'business.quality_threshold_events'::regclass
    ) THEN
        ALTER TABLE business.quality_threshold_events ADD CONSTRAINT quality_threshold_events_stepup_chk
            CHECK (
                (stepup_ref IS NULL AND stepup_at IS NULL)
                OR (stepup_ref ~ '^[A-Za-z0-9_.:-]{8,128}$' AND stepup_at IS NOT NULL)
            );
    END IF;
END $$;
