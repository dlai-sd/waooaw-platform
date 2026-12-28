-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11, G-31.2 Option C: the part of an earmark a reservation period keeps is accounted apart from recognised revenue)
-- Constitutional basis: C-034, C-059, C-089
-- A settlement step now states how much of the earmark the reservation period kept so that it stays covered (retained earmark). Recognised revenue is the lot's own record and is untouched by it; the
-- cap increment recognised in the settlement period is the authorised increment less what was retained, so the work's total cap is the increment once. Append-only like the step. The update job wraps this
-- file in one transaction.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

ALTER TABLE business.offering_topup_cap_steps ADD COLUMN IF NOT EXISTS retained_paise BIGINT NOT NULL DEFAULT 0 CHECK (retained_paise >= 0);

CREATE OR REPLACE VIEW business.v_topup_retained_earmarks AS
SELECT f.tenant_id, f.relationship_id, f.reservation_id, f.lot_id, s.retained_paise, f.reserved_period_start, s.settled_period_start, s.recorded_at
FROM business.offering_reservation_topup_funding f
JOIN business.offering_topup_cap_steps s ON s.reservation_id = f.reservation_id AND s.outcome = 'APPLIED'
WHERE s.retained_paise > 0;
REVOKE ALL ON business.v_topup_retained_earmarks FROM PUBLIC, business_app;
GRANT SELECT ON business.v_topup_retained_earmarks TO wbe_app;

RESET ROLE;
