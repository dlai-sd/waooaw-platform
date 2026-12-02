-- wc177-apply: full
-- Implements: work-contracts/WC-192-relinked-customer-restore-and-account-close.md WC192-R001
-- Constitutional basis: C-005, C-023, C-026, C-059, C-063
-- A customer's profile, settings and registration stay under the sign-in id they registered with. When a Keycloak user is
-- deleted and created again, WC-190 re-links the account to the new id, but the pages that read the profile look it up by
-- the sign-in id and find nothing. The repair is to put the ORIGINAL Keycloak id back and turn the original sign-in on
-- again. This file lets identity.operator_relink_sign_in do that when it is called with the same old and new subject:
--   * the old binding is RETIRED: it retires whichever binding of the same login method is ACTIVE and activates the old one
--     (outcome RESTORED);
--   * the old binding is ACTIVE: nothing changes (outcome ALREADY_CURRENT, as before).
-- No table, policy or grant changes. The ACTIVE binding is found through the existing runtime_account_read policy (WC-188):
-- with an issuer and an account set and no subject, identity_resolver_owner may read the ACTIVE bindings of that one
-- account. It is then retired through the existing actor_scope policy by naming its subject, exactly as WC-190 does for the
-- old binding. Everything else in the function is unchanged from WC-190.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'identity_resolver_owner', 'SET') THEN
        EXECUTE format('GRANT identity_resolver_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc192_identity_resolver_granted', 'true', true);
    END IF;
END
$membership$;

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
    old_account text := current_setting('app.identity_account', true);
    old_binding record;
    sibling record;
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
    PERFORM set_config('app.identity_issuer', p_issuer, true);
    IF p_old_subject = p_new_subject THEN
        PERFORM set_config('app.identity_subject', p_old_subject, true);
        SELECT binding.account_id, binding.login_method_id, binding.status INTO old_binding
        FROM identity.actor_bindings AS binding
        WHERE binding.actor_issuer = p_issuer COLLATE "C" AND binding.actor_subject = p_old_subject COLLATE "C"
        FOR UPDATE;
        IF NOT FOUND OR old_binding.status = 'ACTIVE' THEN
            outcome := 'ALREADY_CURRENT';
        ELSE
            -- The binding that is ACTIVE now: read the ACTIVE bindings of this one account (no subject set), then retire it
            -- by naming its subject.
            PERFORM set_config('app.identity_subject', '', true);
            PERFORM set_config('app.identity_account', old_binding.account_id::text, true);
            SELECT binding.actor_subject INTO sibling
            FROM identity.actor_bindings AS binding
            WHERE binding.actor_issuer = p_issuer COLLATE "C"
              AND binding.account_id = old_binding.account_id
              AND binding.login_method_id = old_binding.login_method_id
              AND binding.status = 'ACTIVE';
            IF FOUND THEN
                PERFORM set_config('app.identity_subject', sibling.actor_subject, true);
                UPDATE identity.actor_bindings SET status = 'RETIRED'
                WHERE actor_issuer = p_issuer COLLATE "C" AND actor_subject = sibling.actor_subject COLLATE "C";
            END IF;
            PERFORM set_config('app.identity_subject', p_old_subject, true);
            UPDATE identity.actor_bindings SET status = 'ACTIVE'
            WHERE actor_issuer = p_issuer COLLATE "C" AND actor_subject = p_old_subject COLLATE "C";
            outcome := 'RESTORED';
        END IF;
    ELSE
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
    END IF;
    PERFORM set_config('app.identity_issuer', coalesce(old_issuer, ''), true);
    PERFORM set_config('app.identity_subject', coalesce(old_subject, ''), true);
    PERFORM set_config('app.identity_account', coalesce(old_account, ''), true);
    RETURN outcome;
EXCEPTION WHEN OTHERS THEN
    PERFORM set_config('app.identity_issuer', coalesce(old_issuer, ''), true);
    PERFORM set_config('app.identity_subject', coalesce(old_subject, ''), true);
    PERFORM set_config('app.identity_account', coalesce(old_account, ''), true);
    RAISE;
END
$function$;
ALTER FUNCTION identity.operator_relink_sign_in(text, text, text, text, uuid) OWNER TO identity_resolver_owner;
REVOKE ALL ON FUNCTION identity.operator_relink_sign_in(text, text, text, text, uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION identity.operator_relink_sign_in(text, text, text, text, uuid) TO business_app;
REVOKE CREATE ON SCHEMA identity FROM identity_resolver_owner;

DO $membership$
BEGIN
    IF current_setting('waooaw.wc192_identity_resolver_granted', true) = 'true' THEN
        EXECUTE format('REVOKE identity_resolver_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
