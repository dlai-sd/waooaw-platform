-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.1, P6.7 (WC229-R028, WC229-R049; an attributed shared cost counts in the period it belongs to)
-- Constitutional basis: C-059, C-088, C-089
-- WC-229 (additive, after 99zzzzzzzz-wc229-07): a shared cost event names the period it belongs to, so that each relationship's recorded share is incurred cost in that period's exposure
-- (financial-state specification section 6: actual cost is attributed to the hire's period). An event without a period is never counted, and the writer states both ends or neither. Append-only
-- rows are unchanged; only two nullable columns are added. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

ALTER TABLE business.shared_cost_events ADD COLUMN IF NOT EXISTS period_start TIMESTAMPTZ;
ALTER TABLE business.shared_cost_events ADD COLUMN IF NOT EXISTS period_end TIMESTAMPTZ;
ALTER TABLE business.shared_cost_events DROP CONSTRAINT IF EXISTS shared_cost_events_period_check;
ALTER TABLE business.shared_cost_events
    ADD CONSTRAINT shared_cost_events_period_check
    CHECK ((period_start IS NULL AND period_end IS NULL) OR (period_start IS NOT NULL AND period_end IS NOT NULL AND period_end > period_start));

RESET ROLE;
