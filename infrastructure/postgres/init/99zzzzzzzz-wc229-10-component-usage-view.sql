-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P6.9 (WC229-R050; operations can see how a component, including the continuity reserve, is being used)
-- Constitutional basis: C-059, C-088, C-089
-- A read-only view of reservations by relationship, component and period: how many were reserved, settled, released or expired, the units and the raw and marked-up cost. It names no component: the
-- continuity reserve is a configured component id, so operations filter this view by it. It decides nothing and holds no customer content. The update job wraps this file in one transaction.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE OR REPLACE VIEW business.v_component_usage_by_month AS
SELECT r.tenant_id, r.relationship_id, r.component_id, date_trunc('month', r.reserved_at) AS month_start,
       COUNT(*) AS reservations,
       COUNT(*) FILTER (WHERE r.state = 'SETTLED') AS settled,
       COUNT(*) FILTER (WHERE r.state = 'RELEASED') AS released,
       COUNT(*) FILTER (WHERE r.state = 'EXPIRED') AS expired,
       COUNT(*) FILTER (WHERE r.state = 'RESERVED') AS open,
       COALESCE(SUM(r.actual_units) FILTER (WHERE r.state = 'SETTLED'), 0) AS settled_units,
       COALESCE(SUM(r.actual_raw_paise) FILTER (WHERE r.state = 'SETTLED'), 0) AS settled_raw_paise,
       COALESCE(SUM(r.actual_marked_up_paise) FILTER (WHERE r.state = 'SETTLED'), 0) AS settled_marked_up_paise
FROM business.offering_component_reservations r
GROUP BY r.tenant_id, r.relationship_id, r.component_id, date_trunc('month', r.reserved_at);
REVOKE ALL ON business.v_component_usage_by_month FROM PUBLIC, business_app;
GRANT SELECT ON business.v_component_usage_by_month TO wbe_app;

RESET ROLE;
