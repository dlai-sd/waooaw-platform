-- wc177-apply: update
-- Implements: work-contracts/WC-179-login-defects.md WC179-R019
-- Constitutional basis: C-023, C-026, C-059, C-088
-- business.is_active_professional_admission and business.validate_agent_instance_binding are SECURITY DEFINER functions
-- owned by bp_owner that read business.agent_admissions. Migration 60 forces row security on that table, which applies
-- to its owner too, and its only policy keys on the session setting app.current_tenant_id. The Business Platform calls
-- the first function through a raw database command that never receives that setting, so the function saw no rows and
-- every new Trial failed with "The selected professional admission is not active or does not match the requested type
-- and version". The functions are the boundary: they return a boolean or raise, never a row. Letting their owner read
-- the table follows the pattern of resolver_actor_scope on business.organisations. No application role gains access.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

DROP POLICY IF EXISTS agent_admissions_definer_read ON business.agent_admissions;
CREATE POLICY agent_admissions_definer_read ON business.agent_admissions
    FOR SELECT
    TO bp_owner
    USING (true);

COMMIT;
