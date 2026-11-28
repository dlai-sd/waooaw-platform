-- wc177-apply: update
-- Implements: work-contracts/WC-179-login-defects.md WC179-R021
-- Constitutional basis: C-023, C-026, C-059, C-088
-- Migration 60 forces row security on every business table that carries tenant_id. business.my_agents_selection_flash
-- (the five-minute confirmation hand-off after a Trial or Hire) has tenant_id and grants business_app SELECT, INSERT and
-- UPDATE, but no policy was ever written, so every insert was refused (42501) and no Trial could be admitted. The policy
-- is the tenant boundary the other business tables use: the Business Platform sets app.current_tenant_id on every
-- command, and a row is visible and writable only inside that tenant.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

DROP POLICY IF EXISTS tenant_isolation ON business.my_agents_selection_flash;
CREATE POLICY tenant_isolation ON business.my_agents_selection_flash
    FOR ALL
    TO business_app
    USING (tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid)
    WITH CHECK (tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid);

COMMIT;
