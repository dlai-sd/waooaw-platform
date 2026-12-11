-- wc177-apply: update
-- Implements: architecture/reference/components/dma-group-j-inbox-contact-build-pack.md section 6 and 1a U7 (WC219-R004)
-- Constitutional basis: C-023, C-059, C-062, C-063, FD-21, ADR-068, ADR-069
-- WC-219 (package A): booking_holds already lives in the Contact Book (WC-217) under the same row security, the same retention and the same
-- erasure functions; this file ties it to the contact record. A contact's holds are found by her contact reference inside one
-- relationship (an index, no other change), and the contact and relationship erasure of 99zzzzzzzz-wc219-a1 remove them in the same
-- transaction as the contact. The unique index of one live hold per owner and slot and the opaque payment reference check stay as WC-217
-- made them. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

CREATE INDEX IF NOT EXISTS idx_booking_holds_contact
    ON business.booking_holds (tenant_id, relationship_id, contact_ref);
