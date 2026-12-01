-- wc177-apply: update
-- Implements: work-contracts/WC-188-demo-walk-4-defects-start-stop-image-source-and-script-drift.md WC188-R003
-- Constitutional basis: C-023, C-026, C-059, C-088
-- business.billing_profiles holds the legal name, GSTIN, address and state a tax invoice is issued to, and until now
-- nothing wrote it, so every invoice said "Customer" and took the supplier's state. The billing engine now writes it for
-- the signed-in customer's tenant. The table carries tenant_id, so it gets forced row security with a policy for the
-- billing engine's application role (wbe_app) and none for any other role. A write is accepted only for the tenant the
-- billing engine set for the transaction (app.current_tenant_id); a read inside a tenant sees that tenant's profiles.
-- Tax invoices are issued from a payment, before the Hire has a relationship, and without a tenant setting, so a read
-- with no tenant set (the issuing code) sees every profile; it can only read, and the table grant limits the role to
-- SELECT, INSERT and UPDATE. The address is optional: a customer may give only name and state, which is all a payment
-- needs, so the NOT NULL on address is dropped (its length check still applies to any value given).
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

ALTER TABLE business.billing_profiles ALTER COLUMN address DROP NOT NULL;
ALTER TABLE business.billing_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE business.billing_profiles FORCE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS billing_profiles_read ON business.billing_profiles;
CREATE POLICY billing_profiles_read ON business.billing_profiles
    FOR SELECT
    TO wbe_app
    USING (
        NULLIF(current_setting('app.current_tenant_id', true), '') IS NULL
        OR tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid
    );

DROP POLICY IF EXISTS billing_profiles_insert ON business.billing_profiles;
CREATE POLICY billing_profiles_insert ON business.billing_profiles
    FOR INSERT
    TO wbe_app
    WITH CHECK (tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid);

DROP POLICY IF EXISTS billing_profiles_update ON business.billing_profiles;
CREATE POLICY billing_profiles_update ON business.billing_profiles
    FOR UPDATE
    TO wbe_app
    USING (tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid)
    WITH CHECK (tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid);

COMMIT;
