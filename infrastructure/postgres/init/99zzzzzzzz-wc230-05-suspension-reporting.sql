-- wc177-apply: update
-- Implements: work-contracts/WC-230-employment-lifecycle-pro-rata-conformance.md WC230-R006 (who reported a platform suspension, for what scope, and its voiding)
-- Constitutional basis: C-034, C-038, C-059
-- WC-230 (additive, after 99zzzzzzzz-wc230-02): each suspension event now also records the identity that reported it, the role it acted in, and the scope affected, and the event kind VOIDED exists for a future
-- authorised correction (a correction is a new row with its reason, never an edit; no caller is authorised for it yet). The table stays append-only; nothing here calculates or issues a credit. The update job wraps this
-- file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

ALTER TABLE business.platform_suspension_events ADD COLUMN IF NOT EXISTS reported_by TEXT;
ALTER TABLE business.platform_suspension_events ADD COLUMN IF NOT EXISTS reporter_role TEXT;
ALTER TABLE business.platform_suspension_events ADD COLUMN IF NOT EXISTS affected_scope TEXT;
ALTER TABLE business.platform_suspension_events ADD COLUMN IF NOT EXISTS correction_reason TEXT;
ALTER TABLE business.platform_suspension_events DROP CONSTRAINT IF EXISTS platform_suspension_events_event_check;
ALTER TABLE business.platform_suspension_events
    ADD CONSTRAINT platform_suspension_events_event_check CHECK (event IN ('STARTED', 'ENDED', 'VOIDED'));
