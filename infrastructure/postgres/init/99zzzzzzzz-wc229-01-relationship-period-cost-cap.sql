-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11 period cost cap enforcement), WC229-R050 (P6.8 feasibility)
-- Constitutional basis: C-059, C-088, C-089, ADR-066 Addendum 1 (accepted by the Founder 2026-12-27)
-- WC-229 (additive): the period cost cap of one relationship, one row per relationship and period, written by the pricing and capacity process (the 40 percent of
-- recognised net revenue of financial-state specification section 4, never a literal in code) and read by the reserve statement, which serialises concurrent
-- reservations of one relationship's components with a transaction advisory lock (no table privilege beyond SELECT) so they are decided one at a time against
-- the same cap. The reserve reads it only when the
-- default-off setting PERIOD_COST_CAP_ENFORCED is on. Nothing is written to existing rows. The update job wraps this file in one transaction, so it carries no
-- BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.relationship_period_cost_caps (
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    cap_paise BIGINT NOT NULL CHECK (cap_paise >= 0),
    source TEXT NOT NULL CHECK (length(source) BETWEEN 1 AND 128),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (tenant_id, relationship_id, period_start),
    CHECK (period_end > period_start)
);

REVOKE ALL ON business.relationship_period_cost_caps FROM PUBLIC, business_app;
GRANT SELECT ON business.relationship_period_cost_caps TO wbe_app;
