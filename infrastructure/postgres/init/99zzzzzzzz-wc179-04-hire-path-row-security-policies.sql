-- wc177-apply: update
-- Implements: work-contracts/WC-179-login-defects.md WC179-R021
-- Constitutional basis: C-023, C-026, C-059, C-088
-- Migration 60 forces row security on every business table that carries tenant_id, customer_id or organisation_id.
-- Eleven tables on the Hire path (payment, wallet, coupon, pre-hire checkout and subscription records) grant the billing
-- engine's application role (wbe_app) read and write access but have no policy, so with row security forced the first
-- Hire would be refused exactly as Trial records were (WC178-R005, the same cause as R021). The billing engine owns these
-- records, does not set a tenant for them, and its grants already limit what it may do, so wbe_app gets the same
-- unconditional policy trial_allocations has; every other role still has no policy and sees nothing. The WhatsApp message
-- receipts table is written by the Business Platform role and follows the tenant boundary its other tables use.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

DO $policies$
DECLARE
    billing_table text;
BEGIN
    FOREACH billing_table IN ARRAY ARRAY[
        'bucket_reservations',
        'coupon_reservations',
        'customer_wallets',
        'pacing_preferences',
        'paid_subscriptions',
        'payment_intents',
        'pre_hire_checkout_orders',
        'price_change_notices',
        'razorpay_checkout_orders',
        'topup_orders',
        'zero_price_commercial_outcomes'
    ]
    LOOP
        EXECUTE format('DROP POLICY IF EXISTS billing_owner_access ON business.%I', billing_table);
        EXECUTE format(
            'CREATE POLICY billing_owner_access ON business.%I FOR ALL TO wbe_app USING (true) WITH CHECK (true)',
            billing_table
        );
    END LOOP;
END
$policies$;

DROP POLICY IF EXISTS tenant_isolation ON business.whatsapp_message_receipts;
CREATE POLICY tenant_isolation ON business.whatsapp_message_receipts
    FOR ALL
    TO business_app
    USING (tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid)
    WITH CHECK (tenant_id = (NULLIF(current_setting('app.current_tenant_id', true), ''))::uuid);

COMMIT;
