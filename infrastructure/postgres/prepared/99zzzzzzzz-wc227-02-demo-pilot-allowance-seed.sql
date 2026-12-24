-- wc177-apply: update
-- Implements: work-contracts/WC-227-wave1-professional-intelligence-and-employment-value.md (WC227-R028, R038); architecture/reference/components/professional-intelligence-closure-and-qualification.md §5.2 (CS-04; WC225-R051, R053)
-- Constitutional basis: C-023, C-059, C-088, C-091
-- PREPARED, NOT APPLIED, NOT IN THE INIT CHAIN, DEMO ONLY. This is the pilot-sized variant of 99zzzzzzzz-wc225-06: identical behaviour with 30 granted units per
-- relationship (a fixed design value: one relationship runs three conversations of eight turns and one smoke turn, 25 chargeable turns, with a margin of five; it is not derived from pilot
-- measurements). Apply it instead of, never together with, the 20-unit file. It opens a period allocation of the reasoning unit ONLY for a relationship that
-- already has an active commercial authority AND whose tenant is labelled synthetic in business.synthetic_tenants (WC-159), so on an environment with no
-- synthetic tenant (UAT, Production) it inserts nothing. Real relationships are never touched. Fencing the allocation (admission_fenced) is the instant
-- reversal. Idempotent: an allocation for the same relationship, component and period start is left as it is. The allowance is customer-chargeable units, not
-- money; the total evaluation spend is a separate control (the INR 600 pilot cap). The update job wraps this file in one transaction, so it carries no BEGIN
-- or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

SELECT set_config(
    'waooaw.wc225_synthetic_relationships',
    COALESCE(string_agg(a.tenant_id::text || ':' || a.relationship_id::text, ',' ORDER BY a.tenant_id, a.relationship_id), ''),
    true)
FROM business.relationship_commercial_authorities a
JOIN business.synthetic_tenants s ON s.tenant_id = a.tenant_id
WHERE a.active = TRUE;

RESET ROLE;
SET LOCAL ROLE wbe_owner;

DO $seed_synthetic_allowance$
DECLARE
    pair TEXT;
    v_granted CONSTANT BIGINT := 30;
    v_start CONSTANT TIMESTAMPTZ := date_trunc('month', now());
BEGIN
    IF to_regclass('business.offering_component_allocations') IS NULL
       OR NOT EXISTS (SELECT 1 FROM institutional.thread_catalog WHERE thread_id = 'professional_reasoning_turn') THEN
        RAISE NOTICE 'the reasoning unit is not registered: no synthetic allowance seeded';
        RETURN;
    END IF;
    FOREACH pair IN ARRAY string_to_array(NULLIF(current_setting('waooaw.wc225_synthetic_relationships', true), ''), ',')
    LOOP
        INSERT INTO business.offering_component_allocations
            (allocation_id, tenant_id, relationship_id, component_id, period_start, period_end, granted_units, authority_evidence_id)
        VALUES (gen_random_uuid(), split_part(pair, ':', 1)::uuid, split_part(pair, ':', 2)::uuid, 'professional_reasoning_turn',
                v_start, v_start + INTERVAL '1 month', v_granted, gen_random_uuid())
        ON CONFLICT (tenant_id, relationship_id, component_id, period_start) DO NOTHING;
    END LOOP;
END
$seed_synthetic_allowance$;

RESET ROLE;
