-- wc177-apply: update
-- Implements: architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.2 (CS-04; WC225-R051, R053)
-- Constitutional basis: C-023, C-059, C-063, C-083, C-084, C-091
-- PREPARED, NOT APPLIED, NOT IN THE INIT CHAIN: registering the reasoning unit is part of Founder decision FD-A, so under FD-A this file is copied
-- unchanged into infrastructure/postgres/init and applied once by the update job, then the Founder prices it in the Pricing Console.
-- Registers the one generic metered unit of an employed professional's reasoning turn (one unit is one bounded reasoning turn) in the Thread Catalog as
-- PENDING_FOUNDER_AUTH with every value 0, so no unit can reserve, run or be shown until the Founder enters its value through the Pricing Console (C-091).
-- No rate, price, allowance or provider account is typed here. Nothing professional-specific is named. Idempotent. The update job wraps this file in
-- one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

INSERT INTO institutional.thread_catalog
    (thread_id, display_name, provider, unit_description,
     raw_cost_inr_paise, fx_buffer_pct, operational_overhead_pct, risk_premium_pct,
     is_platform_thread, applicable_agents, status, founder_authorized_at,
     founder_authorized_by, notes)
SELECT unit.thread_id, unit.display_name, 'To be set by Founder', unit.unit_description,
       0, 0, 0, 0, TRUE, '{}', 'PENDING_FOUNDER_AUTH', NULL, NULL,
       'value to be entered through the Pricing Console by the Founder (WC-225 FD-A)'
FROM (VALUES
    ('professional_reasoning_turn', 'Professional reasoning turn', 'Per bounded reasoning turn')
) AS unit(thread_id, display_name, unit_description)
ON CONFLICT (thread_id) DO NOTHING;

RESET ROLE;
