-- wc177-apply: update
-- Implements: architecture/reference/components/wc227-reservation-lifecycle-evidence-route.md (WC227-R010, R025, R028; Founder review finding R01)
-- Constitutional basis: C-059, C-063, C-091
-- PREPARED, NOT APPLIED, NOT IN THE INIT CHAIN. It is an authority change (a new read grant), so it waits for the Founder's decision.
-- The reservation table belongs to the billing owner (wbe_owner) and the Business Platform role holds no grant on it. This file gives the Business
-- Platform one read-only projection of it, and nothing else: identifiers, state, paise and timestamps of a single reservation, filtered inside the view
-- to the tenant and relationship the connection is scoped to. It carries no request digest, no evidence payload, no idempotency key and no customer field.
-- Reversible by DROP VIEW. Idempotent. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE OR REPLACE VIEW business.reservation_lifecycle_evidence AS
SELECT
    reservation_id,
    tenant_id,
    relationship_id,
    component_id,
    state,
    reserved_marked_up_paise,
    actual_marked_up_paise,
    reserved_at,
    settled_at,
    settlement_evidence_id,
    non_dispatch_evidence_id
FROM business.offering_component_reservations
WHERE tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid
  AND relationship_id = NULLIF(current_setting('app.current_relationship_id', true), '')::uuid;

REVOKE ALL ON business.reservation_lifecycle_evidence FROM PUBLIC;
GRANT SELECT ON business.reservation_lifecycle_evidence TO business_app;

RESET ROLE;
