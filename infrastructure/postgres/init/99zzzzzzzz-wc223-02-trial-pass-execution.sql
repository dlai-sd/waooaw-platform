-- wc177-apply: update
-- Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
-- Constitutional basis: C-001, C-059, C-063, C-078
-- WC-223 stream I: a trial model pass is sufficient authority for exactly one governed generation, and the inference owner needs to know which execution used it
-- up, so that only that execution can read the binding again, settle or release, and no other execution can. The column holds one execution identifier and no
-- other data; it is written in the same statement that marks the pass CONSUMED. Existing rows keep NULL (a pass used up before this column existed can never
-- settle a generation, which is the safe direction). business_app already holds SELECT, INSERT and UPDATE on the whole table. Idempotent.
-- The update job wraps this file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

ALTER TABLE business.trial_model_passes ADD COLUMN IF NOT EXISTS consumed_execution_id UUID;

RESET ROLE;
