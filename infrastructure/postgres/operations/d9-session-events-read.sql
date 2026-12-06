-- Implements: work-contracts/WC-195 customer workbench session check (Demo forward-fix testing, 2026-12-06)
-- Constitutional basis: C-023, C-049, C-063
-- Read-only query of the web application's own session security events (refresh success and failure with their reason codes).
-- It reads event type, outcome, reason code and time only; session and actor references are hashed and are not printed.
-- It changes nothing: it runs inside a read-only transaction that is rolled back. Run through scripts/wc168_demo_db_catalog_read.sh only.
BEGIN READ ONLY;
\pset tuples_only on
\pset format unaligned
\pset fieldsep '|'

SELECT 'EVENT|' || to_char(occurred_at AT TIME ZONE 'UTC', 'HH24:MI:SS') || '|' || event_type || '|' || outcome || '|' || reason_code || '|' || source_boundary
FROM institutional.identity_security_events
WHERE occurred_at > now() - interval '4 hours'
  AND event_type IN ('REFRESH_SUCCESS', 'REFRESH_FAILURE', 'SESSION_EXPIRY', 'SESSION_REVOCATION_ONE', 'AUTHORIZATION_DENIAL')
ORDER BY occurred_at DESC
LIMIT 60;

SELECT 'COUNT|' || event_type || '|' || outcome || '|' || reason_code || '|' || count(*)
FROM institutional.identity_security_events
WHERE occurred_at > now() - interval '24 hours'
  AND event_type IN ('REFRESH_SUCCESS', 'REFRESH_FAILURE', 'SESSION_EXPIRY')
GROUP BY 1;

ROLLBACK;
