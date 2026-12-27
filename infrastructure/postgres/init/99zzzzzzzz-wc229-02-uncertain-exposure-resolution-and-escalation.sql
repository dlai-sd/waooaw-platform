-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md WC229-R055 (P6.11 uncertain exposure: write-off and escalation)
-- Constitutional basis: C-059, C-088, C-089, ADR-066 Addendum 1 point 12 (accepted by the Founder 2026-12-27)
-- WC-229 (additive, after 99zzzzzzzz-wc229-01): an expired reservation whose provider outcome is unknown keeps its exposure. Exposure leaves it only by a late
-- settlement (offering_late_settlements, existing), authoritative settlement evidence, or an authorised write-off recorded here with who authorised it and under
-- which Founder instrument or decision. Units held at expiry are recorded in offering_held_units, and come back exactly once, on the first resolution of that
-- reservation (Founder decision WD-52): only a reservation whose units were held can restore, so settled, chargeable work never does, and restoring units
-- never changes exposure or the period cost cap. Reaching the reconciliation horizon raises an escalation (investigation) and changes nothing else. Both tables are
-- append-only and read by the reserve statement and the sweeper. Nothing is written to existing rows. The update job wraps this file in one transaction, so it
-- carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

CREATE TABLE IF NOT EXISTS business.offering_exposure_resolutions (
    reservation_id UUID PRIMARY KEY REFERENCES business.offering_component_reservations (reservation_id),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    kind TEXT NOT NULL CHECK (kind IN ('AUTHORISED_WRITE_OFF', 'SETTLEMENT_EVIDENCE')),
    authorised_by TEXT NOT NULL CHECK (length(authorised_by) BETWEEN 1 AND 128),
    authority_ref TEXT NOT NULL CHECK (length(authority_ref) BETWEEN 1 AND 256),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS business.offering_held_units (
    reservation_id UUID PRIMARY KEY REFERENCES business.offering_component_reservations (reservation_id),
    allocation_id UUID NOT NULL,
    units BIGINT NOT NULL CHECK (units > 0),
    held_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS business.offering_exposure_escalations (
    reservation_id UUID PRIMARY KEY REFERENCES business.offering_component_reservations (reservation_id),
    tenant_id UUID NOT NULL,
    relationship_id UUID NOT NULL,
    horizon_hours INTEGER NOT NULL CHECK (horizon_hours > 0),
    raised_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE OR REPLACE FUNCTION business.reject_exposure_record_mutation() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'Exposure resolution and escalation records are append-only' USING ERRCODE = '55000';
END
$$;
CREATE OR REPLACE TRIGGER trg_offering_exposure_resolutions_append_only
    BEFORE UPDATE OR DELETE ON business.offering_exposure_resolutions
    FOR EACH ROW EXECUTE FUNCTION business.reject_exposure_record_mutation();
CREATE OR REPLACE TRIGGER trg_offering_exposure_escalations_append_only
    BEFORE UPDATE OR DELETE ON business.offering_exposure_escalations
    FOR EACH ROW EXECUTE FUNCTION business.reject_exposure_record_mutation();
CREATE OR REPLACE TRIGGER trg_offering_held_units_append_only
    BEFORE UPDATE OR DELETE ON business.offering_held_units
    FOR EACH ROW EXECUTE FUNCTION business.reject_exposure_record_mutation();

REVOKE ALL ON business.offering_exposure_resolutions, business.offering_exposure_escalations, business.offering_held_units FROM PUBLIC, business_app;
GRANT SELECT, INSERT ON business.offering_exposure_resolutions, business.offering_exposure_escalations, business.offering_held_units TO wbe_app;
