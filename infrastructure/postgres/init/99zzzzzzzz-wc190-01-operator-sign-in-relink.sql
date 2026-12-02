-- wc177-apply: full
-- Implements: work-contracts/WC-190-returning-customers-secret-visibility-and-demo-revisit-checks.md WC190-R001
-- Constitutional basis: C-005, C-023, C-026, C-059, C-063
-- A customer whose Keycloak user was deleted and created again signs in with a new subject (sub), so the platform
-- cannot find the account bound to the old one. The Founder re-links the account to the new sign-in. Two narrow
-- capabilities, no new role and no new policy:
--   1. identity.operator_relink_subject(registration): the issuer, subject and state of the actor that owns one
--      registration. It is owned by identity_operator_directory_owner, which already reads registrations under the
--      operator_directory_read policy; it only gains SELECT on the registrations account column.
--   2. identity.operator_relink_sign_in(...): retires the ACTIVE binding of the old actor and binds the same login
--      method and account to the new actor, in one transaction. It is owned by identity_resolver_owner, which already
--      holds UPDATE (status) on identity.actor_bindings; it gains INSERT on that table. Both writes go through the
--      existing actor_scope policy because the function sets the actor settings to the old actor for the retire and to
--      the new actor for the insert, then restores them. The old binding stays as a RETIRED row (history).
-- This file is full class: the functions belong to identity_resolver_owner and identity_operator_directory_owner and
-- identity.actor_bindings to web_session_owner.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'identity_resolver_owner', 'SET') THEN
        EXECUTE format('GRANT identity_resolver_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc190_identity_resolver_granted', 'true', true);
    END IF;
    IF NOT pg_has_role(session_user, 'identity_operator_directory_owner', 'SET') THEN
        EXECUTE format('GRANT identity_operator_directory_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc190_directory_granted', 'true', true);
    END IF;
    IF NOT pg_has_role(session_user, 'web_session_owner', 'SET') THEN
        EXECUTE format('GRANT web_session_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc190_web_session_owner_granted', 'true', true);
    END IF;
END
$membership$;

GRANT INSERT ON identity.actor_bindings TO identity_resolver_owner;
GRANT SELECT (account_id) ON identity.registrations TO identity_operator_directory_owner;

GRANT CREATE ON SCHEMA identity TO identity_operator_directory_owner;
CREATE OR REPLACE FUNCTION identity.operator_relink_subject(p_registration_id uuid)
RETURNS TABLE (actor_issuer text, actor_subject text, state text)
LANGUAGE sql STABLE SECURITY DEFINER
SET search_path = pg_catalog
SET row_security = on
AS $function$
    SELECT r.actor_issuer::text, r.actor_subject::text, r.state::text
    FROM identity.registrations AS r
    WHERE r.registration_id = p_registration_id
      AND r.account_id IS NOT NULL
$function$;
ALTER FUNCTION identity.operator_relink_subject(uuid) OWNER TO identity_operator_directory_owner;
REVOKE ALL ON FUNCTION identity.operator_relink_subject(uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION identity.operator_relink_subject(uuid) TO business_app;
REVOKE CREATE ON SCHEMA identity FROM identity_operator_directory_owner;

GRANT CREATE ON SCHEMA identity TO identity_resolver_owner;
CREATE OR REPLACE FUNCTION identity.operator_relink_sign_in(
    p_issuer text,
    p_old_subject text,
    p_new_subject text,
    p_trust_config_digest text,
    p_correlation_id uuid
)
RETURNS text
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog
SET row_security = on
AS $function$
DECLARE
    old_issuer text := current_setting('app.identity_issuer', true);
    old_subject text := current_setting('app.identity_subject', true);
    old_binding record;
    existing_account uuid;
    outcome text;
BEGIN
    IF p_issuer IS NULL OR length(p_issuer) NOT BETWEEN 1 AND 256
        OR p_old_subject IS NULL OR length(p_old_subject) NOT BETWEEN 1 AND 256
        OR p_new_subject IS NULL OR length(p_new_subject) NOT BETWEEN 1 AND 256
        OR p_trust_config_digest IS NULL OR p_trust_config_digest !~ '^[0-9a-f]{64}$'
        OR p_correlation_id IS NULL THEN
        RAISE EXCEPTION 'Sign-in re-link request is invalid' USING ERRCODE = '22023';
    END IF;
    IF p_old_subject = p_new_subject THEN
        RETURN 'ALREADY_CURRENT';
    END IF;
    PERFORM set_config('app.identity_issuer', p_issuer, true);
    PERFORM set_config('app.identity_subject', p_new_subject, true);
    SELECT binding.account_id INTO existing_account
    FROM identity.actor_bindings AS binding
    WHERE binding.actor_issuer = p_issuer COLLATE "C" AND binding.actor_subject = p_new_subject COLLATE "C";
    IF FOUND THEN
        outcome := 'NEW_SIGN_IN_ALREADY_BOUND';
    ELSE
        PERFORM set_config('app.identity_subject', p_old_subject, true);
        SELECT binding.account_id, binding.login_method_id INTO old_binding
        FROM identity.actor_bindings AS binding
        WHERE binding.actor_issuer = p_issuer COLLATE "C" AND binding.actor_subject = p_old_subject COLLATE "C"
          AND binding.status = 'ACTIVE'
        FOR UPDATE;
        IF NOT FOUND THEN
            outcome := 'NO_ACTIVE_BINDING';
        ELSE
            UPDATE identity.actor_bindings SET status = 'RETIRED'
            WHERE actor_issuer = p_issuer COLLATE "C" AND actor_subject = p_old_subject COLLATE "C";
            PERFORM set_config('app.identity_subject', p_new_subject, true);
            INSERT INTO identity.actor_bindings (actor_binding_id, actor_issuer, actor_subject, login_method_id,
                account_id, status, proof_source, verified_at, auth_time, trust_config_digest, correlation_id)
            VALUES (gen_random_uuid(), p_issuer, p_new_subject, old_binding.login_method_id, old_binding.account_id,
                'ACTIVE', 'KEYCLOAK_FEDERATED_IDENTITY', now(), now(), p_trust_config_digest, p_correlation_id);
            outcome := 'RELINKED';
        END IF;
    END IF;
    PERFORM set_config('app.identity_issuer', coalesce(old_issuer, ''), true);
    PERFORM set_config('app.identity_subject', coalesce(old_subject, ''), true);
    RETURN outcome;
EXCEPTION WHEN OTHERS THEN
    PERFORM set_config('app.identity_issuer', coalesce(old_issuer, ''), true);
    PERFORM set_config('app.identity_subject', coalesce(old_subject, ''), true);
    RAISE;
END
$function$;
ALTER FUNCTION identity.operator_relink_sign_in(text, text, text, text, uuid) OWNER TO identity_resolver_owner;
REVOKE ALL ON FUNCTION identity.operator_relink_sign_in(text, text, text, text, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION identity.operator_relink_sign_in(text, text, text, text, uuid) TO business_app;
REVOKE CREATE ON SCHEMA identity FROM identity_resolver_owner;

DO $membership$
BEGIN
    IF current_setting('waooaw.wc190_identity_resolver_granted', true) = 'true' THEN
        EXECUTE format('REVOKE identity_resolver_owner FROM %I', session_user);
    END IF;
    IF current_setting('waooaw.wc190_directory_granted', true) = 'true' THEN
        EXECUTE format('REVOKE identity_operator_directory_owner FROM %I', session_user);
    END IF;
    IF current_setting('waooaw.wc190_web_session_owner_granted', true) = 'true' THEN
        EXECUTE format('REVOKE web_session_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
