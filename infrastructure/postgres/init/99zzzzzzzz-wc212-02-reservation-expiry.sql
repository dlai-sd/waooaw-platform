-- wc177-apply: update
-- Implements: work-contracts/WC-212-skill-engine.md WC212-R030, WC212-R040
-- Constitutional basis: C-023, C-059, C-088, C-089
-- WC-212 (pack M section 4.4, ADR-066 decision 5): a reservation that is held but never settled frees itself. The offering
-- reservation gains a nullable expires_at and the state EXPIRED (a widening of the two state checks, nothing is dropped
-- from the data), the invariant trigger lets RESERVED move to EXPIRED and nothing else new, and a late settlement (a
-- provider call that ran after the hold expired) is recorded in its own append-only table as a platform cost: it is never
-- written to the customer's allocation counters. Idempotent. The update job wraps this file in one transaction, so it
-- carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

ALTER TABLE business.offering_component_reservations ADD COLUMN IF NOT EXISTS expires_at TIMESTAMPTZ;

DO $expiry_state$
DECLARE
    old_check RECORD;
BEGIN
    FOR old_check IN
        SELECT conname FROM pg_constraint
        WHERE conrelid = 'business.offering_component_reservations'::regclass
          AND contype = 'c'
          AND pg_get_constraintdef(oid) LIKE '%RESERVED%'
          AND conname NOT LIKE '%wc212%'
    LOOP
        EXECUTE format('ALTER TABLE business.offering_component_reservations DROP CONSTRAINT %I', old_check.conname);
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.offering_component_reservations'::regclass
        AND conname = 'offering_reservation_state_wc212') THEN
        ALTER TABLE business.offering_component_reservations ADD CONSTRAINT offering_reservation_state_wc212
            CHECK (state IN ('RESERVED', 'SETTLED', 'RELEASED', 'EXPIRED'));
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conrelid = 'business.offering_component_reservations'::regclass
        AND conname = 'offering_reservation_shape_wc212') THEN
        ALTER TABLE business.offering_component_reservations ADD CONSTRAINT offering_reservation_shape_wc212
            CHECK (
                (state = 'RESERVED' AND actual_units IS NULL AND settled_at IS NULL)
                OR (state = 'SETTLED' AND actual_units IS NOT NULL AND actual_raw_paise IS NOT NULL
                    AND actual_marked_up_paise IS NOT NULL AND settled_at IS NOT NULL
                    AND settlement_evidence_id IS NOT NULL)
                OR (state = 'RELEASED' AND actual_units = 0 AND actual_raw_paise = 0
                    AND actual_marked_up_paise = 0 AND settled_at IS NOT NULL
                    AND non_dispatch_evidence_id IS NOT NULL)
                OR (state = 'EXPIRED' AND actual_units = 0 AND actual_raw_paise = 0
                    AND actual_marked_up_paise = 0 AND settled_at IS NOT NULL)
            );
    END IF;
END
$expiry_state$;


SET LOCAL ROLE bp_owner;
CREATE OR REPLACE FUNCTION business.guard_offering_usage_immutable() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Offering usage is append-only' USING ERRCODE = '55000';
    END IF;
    IF (NEW.reservation_id, NEW.allocation_id, NEW.tenant_id, NEW.customer_id,
        NEW.relationship_id, NEW.accepted_contract_id, NEW.contract_version,
        NEW.bundle_profile_id, NEW.trial_id, NEW.agent_instance_id,
        NEW.professional_type, NEW.professional_version, NEW.skill_id,
        NEW.skill_version, NEW.work_item_id, NEW.invocation_id, NEW.component_id,
        NEW.idempotency_key, NEW.request_digest, NEW.owner_evidence_id,
        NEW.catalogue_thread_id, NEW.provider_account_id, NEW.rate_version,
        NEW.raw_unit_cost_paise, NEW.marked_up_unit_cost_paise, NEW.maximum_units,
        NEW.reserved_raw_paise, NEW.reserved_marked_up_paise, NEW.reserved_at, NEW.expires_at)
       IS DISTINCT FROM
       (OLD.reservation_id, OLD.allocation_id, OLD.tenant_id, OLD.customer_id,
        OLD.relationship_id, OLD.accepted_contract_id, OLD.contract_version,
        OLD.bundle_profile_id, OLD.trial_id, OLD.agent_instance_id,
        OLD.professional_type, OLD.professional_version, OLD.skill_id,
        OLD.skill_version, OLD.work_item_id, OLD.invocation_id, OLD.component_id,
        OLD.idempotency_key, OLD.request_digest, OLD.owner_evidence_id,
        OLD.catalogue_thread_id, OLD.provider_account_id, OLD.rate_version,
        OLD.raw_unit_cost_paise, OLD.marked_up_unit_cost_paise, OLD.maximum_units,
        OLD.reserved_raw_paise, OLD.reserved_marked_up_paise, OLD.reserved_at, OLD.expires_at) THEN
        RAISE EXCEPTION 'Offering reservation identity is immutable' USING ERRCODE = '55000';
    END IF;
    IF OLD.state <> 'RESERVED' OR NEW.state NOT IN ('SETTLED', 'RELEASED', 'EXPIRED') THEN
        RAISE EXCEPTION 'Offering reservation transition is invalid' USING ERRCODE = '55000';
    END IF;
    RETURN NEW;
END $$;

-- The schema owner creates and keeps the table (wbe_owner has no CREATE on the schema); the reservation id is unique and checked by the
-- writer, not by a foreign key, because the schema owner holds no privilege on the reservation table. No sweep index is created for
-- the same reason (creating one needs CREATE on the schema and ownership of the table together); the sweep reads a bounded batch.
CREATE TABLE IF NOT EXISTS business.offering_late_settlements (
    late_settlement_id UUID PRIMARY KEY,
    reservation_id UUID NOT NULL UNIQUE,
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    component_id TEXT NOT NULL,
    actual_units BIGINT NOT NULL CHECK (actual_units >= 0),
    actual_raw_paise BIGINT NOT NULL CHECK (actual_raw_paise >= 0),
    absorbed_by TEXT NOT NULL DEFAULT 'PLATFORM' CHECK (absorbed_by = 'PLATFORM'),
    settlement_evidence_id UUID NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

REVOKE ALL ON business.offering_late_settlements FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.offering_late_settlements TO wbe_app;
