-- wc177-apply: update
-- Implements: work-contracts/WC-229-dma-professional-competency-upgrade.md P4.6 (WC229-R046; a lesson that states a cause is recorded as such)
-- Constitutional basis: C-023, C-049, C-059, C-063
-- WC-229 (additive, after 99zzzzzzzz-wc229-06): one more closed assertion name, CLAIMS_CAUSE, so that whether a lesson states a cause is recorded by its writer as a structured fact and
-- never read from its wording. The row stays append-only. The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.ledger_lesson_assertions DROP CONSTRAINT IF EXISTS ledger_lesson_assertions_assertion_check;
ALTER TABLE business.ledger_lesson_assertions
    ADD CONSTRAINT ledger_lesson_assertions_assertion_check
    CHECK (assertion IN ('KIND', 'VALID_UNTIL', 'CAUSAL_BASIS', 'SUPERSEDED_BY', 'CONTRADICTED_BY', 'CLAIMS_CAUSE'));

RESET ROLE;
