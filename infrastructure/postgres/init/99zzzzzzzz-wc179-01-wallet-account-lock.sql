-- wc177-apply: update
-- Implements: work-contracts/WC-179-login-defects.md WC179-R016
-- Constitutional basis: C-023, C-026, C-059, C-088
-- The billing engine locks a wallet account before it credits it (SELECT ... FOR UPDATE in wallet/ledger.py
-- _lock_account). PostgreSQL requires UPDATE privilege on at least one column for any row lock, and the wallet entity
-- migration (99zzzzzzzz-wc136-05) granted the billing role only SELECT and INSERT on business.wallet_accounts, so every
-- Trial credit failed with "permission denied for table wallet_accounts". An account's only mutable column is its status
-- (ACTIVE or CLOSED); granting UPDATE on that column alone satisfies the lock and leaves every other column append-only.
BEGIN;
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE wbe_owner;

GRANT UPDATE (status) ON business.wallet_accounts TO wbe_app;

COMMIT;
