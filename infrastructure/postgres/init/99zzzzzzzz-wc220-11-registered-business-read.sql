-- wc177-apply: full
-- Implements: work-contracts/WC-220-ai-native-trial.md (defect D16, rule 3: observe before asking)
-- Constitutional basis: C-005, C-023, C-026, C-059, C-063
-- The Trial agent asked "What is the name of your business?" although the customer typed their business name and kind of
-- business when registering. Identity rows are actor-scoped by forced row security, and the conversation path knows the
-- account (the runtime identity fence bound it to the message's execution) but not the provider subject, so it could not
-- read the registration. One narrow, read-only capability and no new role and no new policy:
--   identity.registered_business_for_account(account): the business name and the kind of business of the account's
--   completed registration, as typed. It is owned by identity_operator_directory_owner, which already reads registrations
--   under the operator_directory_read policy; it only gains SELECT on the two registration profile columns. No contact
--   detail, digest, subject or any other column is reachable through it.
-- This file is full class: the function belongs to identity_operator_directory_owner.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'identity_operator_directory_owner', 'SET') THEN
        EXECUTE format('GRANT identity_operator_directory_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc220_directory_granted', 'true', true);
    END IF;
END
$membership$;

GRANT SELECT (business_name, business_domain) ON identity.registrations TO identity_operator_directory_owner;

GRANT CREATE ON SCHEMA identity TO identity_operator_directory_owner;
CREATE OR REPLACE FUNCTION identity.registered_business_for_account(p_account uuid)
RETURNS TABLE (business_name text, business_domain text)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog
SET row_security = on
AS $function$
    SELECT r.business_name::text, r.business_domain::text
    FROM identity.registrations AS r
    WHERE r.account_id = p_account
      AND r.state = 'Completed'
      AND pg_catalog.btrim(r.business_name) <> ''
    ORDER BY r.completed_at DESC NULLS LAST, r.created_at DESC
    LIMIT 1
$function$;
ALTER FUNCTION identity.registered_business_for_account(uuid) OWNER TO identity_operator_directory_owner;
REVOKE ALL ON FUNCTION identity.registered_business_for_account(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION identity.registered_business_for_account(uuid) TO business_app;
REVOKE CREATE ON SCHEMA identity FROM identity_operator_directory_owner;

DO $membership$
BEGIN
    IF current_setting('waooaw.wc220_directory_granted', true) = 'true' THEN
        EXECUTE format('REVOKE identity_operator_directory_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
