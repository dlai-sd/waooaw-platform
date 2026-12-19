-- wc177-apply: update
-- Implements: architecture/reference/components/ai-native-trial-domain-pack-and-economics-build-pack.md section 6.8 (WC220-R068)
-- Constitutional basis: C-001, C-059, C-101
-- WC-220 8C. The Founder enters a package's delivery cost per month beside its price. It lives in the PACKAGE version body (deliveryCostPaisePerMonth,
-- and deliveryCostPaisePerUnit on a component), so it is entered through the existing pricing admin draft, authorize and effective path and carries
-- that path's audit events; no table and no column is added and no value is defaulted. This file adds one guard only: when a PACKAGE body carries
-- deliveryCostPaisePerMonth it is a whole, non-negative number (an absent or null value stays "not entered"). The measured cost of each planner call
-- and observation read needs no new column: it is the settled reservation's actual_paise on the trial account, and the report reads it as it is.
-- Safe to re-run. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

DO $delivery_cost$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'pricing_versions_package_delivery_cost_valid'
          AND conrelid = 'institutional.pricing_versions'::regclass
    ) THEN
        ALTER TABLE institutional.pricing_versions
            ADD CONSTRAINT pricing_versions_package_delivery_cost_valid
            CHECK (
                kind <> 'PACKAGE'
                OR (body -> 'deliveryCostPaisePerMonth') IS NULL
                OR jsonb_typeof(body -> 'deliveryCostPaisePerMonth') = 'null'
                OR (
                    jsonb_typeof(body -> 'deliveryCostPaisePerMonth') = 'number'
                    AND (body ->> 'deliveryCostPaisePerMonth') ~ '^[0-9]{1,12}$'
                )
            );
    END IF;
END
$delivery_cost$;

RESET ROLE;
