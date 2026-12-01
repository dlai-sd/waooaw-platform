-- wc177-apply: full
-- Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md D1 Trial cause 5 (option A)
-- Constitutional basis: C-023, C-026, C-059, C-063
-- The runtime identity fence (identity.lock_conversation_runtime_membership) found a binding only by actor_subject. A
-- web customer's runtime actor is the workspace membership's account id (the participant), while the binding's subject
-- is the Keycloak sub, so no web send, retry, ingestion or inference ever passed the fence. WhatsApp actors, whose
-- subject is the account id, did.
-- The function now tries the subject first and, only when no binding of that issuer has that subject, resolves the
-- ACTIVE binding of that issuer for that account. To let the function owner (identity_resolver_owner) read by account
-- under forced row security, four narrow policies are added for that role alone: a SELECT policy on
-- identity.actor_bindings, an UPDATE (row lock, WITH CHECK false) policy on it, and the same pair on
-- business.organisations. Each admits a row only while the transaction carries app.identity_issuer, an empty
-- app.identity_subject and app.identity_account, so the existing subject policies and every function that keys on the
-- subject see no new row. No other role gains access and no row can be changed through these policies.
-- This file is full class: the lock function belongs to identity_resolver_owner and identity.actor_bindings to
-- web_session_owner, and the update principal holds neither (it holds bp_owner and wbe_owner only).
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
DO $membership$
BEGIN
    IF NOT pg_has_role(session_user, 'identity_resolver_owner', 'SET') THEN
        EXECUTE format('GRANT identity_resolver_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc188_identity_resolver_granted', 'true', true);
    END IF;
    IF NOT pg_has_role(session_user, 'web_session_owner', 'SET') THEN
        EXECUTE format('GRANT web_session_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc188_web_session_owner_granted', 'true', true);
    END IF;
    IF NOT pg_has_role(session_user, 'bp_owner', 'SET') THEN
        EXECUTE format('GRANT bp_owner TO %I', session_user);
        PERFORM set_config('waooaw.wc188_bp_owner_granted', 'true', true);
    END IF;
END
$membership$;

DROP POLICY IF EXISTS runtime_account_read ON identity.actor_bindings;
CREATE POLICY runtime_account_read ON identity.actor_bindings
    FOR SELECT
    TO identity_resolver_owner
    USING (
        status = 'ACTIVE'
        AND actor_issuer = NULLIF(pg_catalog.current_setting('app.identity_issuer', true), '') COLLATE "C"
        AND NULLIF(pg_catalog.current_setting('app.identity_subject', true), '') IS NULL
        AND account_id::text = NULLIF(pg_catalog.current_setting('app.identity_account', true), '')
    );

-- PostgreSQL row-lock reads (FOR SHARE) need an UPDATE policy; WITH CHECK false keeps every mutation denied.
DROP POLICY IF EXISTS runtime_account_row_lock ON identity.actor_bindings;
CREATE POLICY runtime_account_row_lock ON identity.actor_bindings
    FOR UPDATE
    TO identity_resolver_owner
    USING (
        status = 'ACTIVE'
        AND actor_issuer = NULLIF(pg_catalog.current_setting('app.identity_issuer', true), '') COLLATE "C"
        AND NULLIF(pg_catalog.current_setting('app.identity_subject', true), '') IS NULL
        AND account_id::text = NULLIF(pg_catalog.current_setting('app.identity_account', true), '')
    )
    WITH CHECK (false);

DROP POLICY IF EXISTS resolver_account_scope ON business.organisations;
CREATE POLICY resolver_account_scope ON business.organisations
    FOR SELECT
    TO identity_resolver_owner
    USING (
        identity_managed
        AND identity_status = 'ACTIVE'
        AND NULLIF(pg_catalog.current_setting('app.identity_subject', true), '') IS NULL
        AND EXISTS (
            SELECT 1
            FROM identity.memberships AS membership
            JOIN identity.actor_bindings AS actor ON actor.account_id = membership.account_id
            WHERE membership.tenant_id = organisations.tenant_id
                AND actor.actor_issuer = NULLIF(pg_catalog.current_setting('app.identity_issuer', true), '') COLLATE "C"
                AND actor.account_id::text = NULLIF(pg_catalog.current_setting('app.identity_account', true), '')
                AND actor.status = 'ACTIVE'
        )
    );

DROP POLICY IF EXISTS resolver_account_row_lock ON business.organisations;
CREATE POLICY resolver_account_row_lock ON business.organisations
    FOR UPDATE
    TO identity_resolver_owner
    USING (
        identity_managed
        AND identity_status = 'ACTIVE'
        AND NULLIF(pg_catalog.current_setting('app.identity_subject', true), '') IS NULL
        AND EXISTS (
            SELECT 1
            FROM identity.memberships AS membership
            JOIN identity.actor_bindings AS actor ON actor.account_id = membership.account_id
            WHERE membership.tenant_id = organisations.tenant_id
                AND actor.actor_issuer = NULLIF(pg_catalog.current_setting('app.identity_issuer', true), '') COLLATE "C"
                AND actor.account_id::text = NULLIF(pg_catalog.current_setting('app.identity_account', true), '')
                AND actor.status = 'ACTIVE'
                AND membership.status = 'ACTIVE'
                AND membership.roles IN (ARRAY['OWNER']::text[], ARRAY['MANAGER']::text[])
        )
    )
    WITH CHECK (false);

GRANT CREATE ON SCHEMA identity TO identity_resolver_owner;
CREATE OR REPLACE FUNCTION identity.lock_conversation_runtime_membership(
    p_issuer TEXT, p_actor UUID, p_tenant UUID, p_membership UUID DEFAULT NULL
)
RETURNS TABLE (account_id UUID, membership_id UUID, roles TEXT[])
LANGUAGE plpgsql SECURITY DEFINER
SET search_path = pg_catalog
SET row_security = on
AS $function$
DECLARE
    old_issuer TEXT := current_setting('app.identity_issuer', true);
    old_subject TEXT := current_setting('app.identity_subject', true);
    old_account TEXT := current_setting('app.identity_account', true);
    selected RECORD;
    resolved BOOLEAN;
BEGIN
    IF p_issuer IS NULL OR length(p_issuer) NOT BETWEEN 1 AND 2048
        OR p_actor IS NULL OR p_tenant IS NULL THEN
        RAISE EXCEPTION 'Runtime Identity context is invalid' USING ERRCODE = '42501';
    END IF;
    PERFORM set_config('app.identity_issuer', p_issuer, true);
    PERFORM set_config('app.identity_subject', p_actor::text, true);
    PERFORM set_config('app.identity_account', '', true);
    SELECT account.account_id, membership.membership_id, membership.roles INTO selected
    FROM identity.actor_bindings AS actor
    JOIN identity.login_methods AS login
        ON login.login_method_id = actor.login_method_id AND login.account_id = actor.account_id
    JOIN identity.accounts AS account ON account.account_id = actor.account_id
    JOIN identity.memberships AS membership ON membership.account_id = account.account_id
    JOIN business.organisations AS organisation ON organisation.tenant_id = membership.tenant_id
    WHERE actor.actor_issuer = p_issuer COLLATE "C" AND actor.actor_subject = p_actor::text COLLATE "C"
        AND actor.status = 'ACTIVE' AND login.status = 'ACTIVE' AND account.status = 'ACTIVE'
        AND membership.status = 'ACTIVE' AND membership.tenant_id = p_tenant
        AND (p_membership IS NULL OR membership.membership_id = p_membership)
        AND membership.roles IN (ARRAY['OWNER']::text[], ARRAY['MANAGER']::text[])
        AND organisation.identity_managed AND organisation.identity_status = 'ACTIVE'
    FOR SHARE OF actor, login, account, membership, organisation;
    resolved := FOUND;
    -- A web customer's actor is the account id, not the provider subject. A subject that has a binding (even an
    -- inactive one) is a channel actor and is never resolved through its account.
    IF NOT resolved AND NOT EXISTS (
        SELECT 1 FROM identity.actor_bindings AS actor
        WHERE actor.actor_issuer = p_issuer COLLATE "C" AND actor.actor_subject = p_actor::text COLLATE "C"
    ) THEN
        PERFORM set_config('app.identity_subject', '', true);
        PERFORM set_config('app.identity_account', p_actor::text, true);
        SELECT account.account_id, membership.membership_id, membership.roles INTO selected
        FROM identity.actor_bindings AS actor
        JOIN identity.login_methods AS login
            ON login.login_method_id = actor.login_method_id AND login.account_id = actor.account_id
        JOIN identity.accounts AS account ON account.account_id = actor.account_id
        JOIN identity.memberships AS membership ON membership.account_id = account.account_id
        JOIN business.organisations AS organisation ON organisation.tenant_id = membership.tenant_id
        WHERE actor.actor_issuer = p_issuer COLLATE "C" AND actor.account_id = p_actor
            AND actor.status = 'ACTIVE' AND login.status = 'ACTIVE' AND account.status = 'ACTIVE'
            AND membership.status = 'ACTIVE' AND membership.tenant_id = p_tenant
            AND (p_membership IS NULL OR membership.membership_id = p_membership)
            AND membership.roles IN (ARRAY['OWNER']::text[], ARRAY['MANAGER']::text[])
            AND organisation.identity_managed AND organisation.identity_status = 'ACTIVE'
        ORDER BY actor.login_method_id
        LIMIT 1
        FOR SHARE OF actor, login, account, membership, organisation;
        resolved := FOUND;
    END IF;
    PERFORM set_config('app.identity_issuer', coalesce(old_issuer, ''), true);
    PERFORM set_config('app.identity_subject', coalesce(old_subject, ''), true);
    PERFORM set_config('app.identity_account', coalesce(old_account, ''), true);
    IF resolved THEN
        RETURN QUERY SELECT selected.account_id, selected.membership_id, selected.roles;
    END IF;
EXCEPTION WHEN OTHERS THEN
    PERFORM set_config('app.identity_issuer', coalesce(old_issuer, ''), true);
    PERFORM set_config('app.identity_subject', coalesce(old_subject, ''), true);
    PERFORM set_config('app.identity_account', coalesce(old_account, ''), true);
    RAISE;
END
$function$;
ALTER FUNCTION identity.lock_conversation_runtime_membership(TEXT, UUID, UUID, UUID)
    OWNER TO identity_resolver_owner;
REVOKE ALL ON FUNCTION identity.lock_conversation_runtime_membership(TEXT, UUID, UUID, UUID) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION identity.lock_conversation_runtime_membership(TEXT, UUID, UUID, UUID)
    TO business_app, bp_owner;
REVOKE CREATE ON SCHEMA identity FROM identity_resolver_owner;

DO $membership$
BEGIN
    IF current_setting('waooaw.wc188_identity_resolver_granted', true) = 'true' THEN
        EXECUTE format('REVOKE identity_resolver_owner FROM %I', session_user);
    END IF;
    IF current_setting('waooaw.wc188_web_session_owner_granted', true) = 'true' THEN
        EXECUTE format('REVOKE web_session_owner FROM %I', session_user);
    END IF;
    IF current_setting('waooaw.wc188_bp_owner_granted', true) = 'true' THEN
        EXECUTE format('REVOKE bp_owner FROM %I', session_user);
    END IF;
END
$membership$;
COMMIT;
