-- wc177-apply: update
-- Implements: work-contracts/WC-213-owner-memory-and-loop.md WC213-R035, WC213-R036, WC213-R044, WC213-R045
-- Constitutional basis: C-023, C-059, C-062, C-063, FD-21, FD-22, ADR-068
-- WC-213 (packs B and L): retention and erasure. Raw Google-derived rows are removed by tag, at most 30 days after they were kept;
-- derived numbers in the ledger keep their date and source and are not touched. An erasure removes the relationship's context and
-- ledger rows and appends a deletion record for each table; it never rewrites a row. The functions are the only way a row of an
-- append-only table can go. The erasure function accepts only the tenant the transaction is set for. The update job wraps this
-- file in one transaction, so it carries no BEGIN or COMMIT.
SET LOCAL lock_timeout = '5s';
SET LOCAL statement_timeout = '30s';
SET LOCAL ROLE bp_owner;

-- p_older_than_days NULL removes every tagged row (a purge by tag); the retention job passes 30 so that a row stays at most 30 days.
CREATE OR REPLACE FUNCTION business.wc213_purge_google_derived(
    p_as_of timestamptz DEFAULT now(),
    p_older_than_days integer DEFAULT NULL
)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    cutoff timestamptz := CASE WHEN p_older_than_days IS NULL THEN NULL ELSE p_as_of - make_interval(days => p_older_than_days) END;
    context_removed integer;
    observation_removed integer;
BEGIN
    PERFORM set_config('app.wc213_erasure', 'on', TRUE);
    WITH gone AS (
        DELETE FROM business.context_facts
        WHERE google_derived AND (cutoff IS NULL OR recorded_at < cutoff)
        RETURNING tenant_id, relationship_id
    ), written AS (
        INSERT INTO business.memory_deletion_records
            (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
        SELECT tenant_id, relationship_id, 'GOOGLE_DERIVED_PURGE', 'context_facts', count(*)::integer, 'retention-job', p_as_of
        FROM gone GROUP BY tenant_id, relationship_id
        RETURNING rows_removed
    )
    SELECT COALESCE(sum(rows_removed), 0)::integer INTO context_removed FROM written;
    WITH gone AS (
        DELETE FROM business.observation_facts f
        USING business.observations o
        WHERE f.observation_id = o.observation_id AND f.google_derived AND (cutoff IS NULL OR o.observed_at < cutoff)
        RETURNING o.tenant_id, o.relationship_id
    ), written AS (
        INSERT INTO business.memory_deletion_records
            (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
        SELECT tenant_id, relationship_id, 'GOOGLE_DERIVED_PURGE', 'observation_facts', count(*)::integer, 'retention-job', p_as_of
        FROM gone GROUP BY tenant_id, relationship_id
        RETURNING rows_removed
    )
    SELECT COALESCE(sum(rows_removed), 0)::integer INTO observation_removed FROM written;
    RETURN context_removed + observation_removed;
END
$function$;
REVOKE ALL ON FUNCTION business.wc213_purge_google_derived(timestamptz, integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc213_purge_google_derived(timestamptz, integer) TO business_app;

CREATE OR REPLACE FUNCTION business.wc213_erase_relationship(
    p_tenant uuid,
    p_relationship uuid,
    p_requested_by text,
    p_as_of timestamptz DEFAULT now()
)
RETURNS integer
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, business
AS $function$
DECLARE
    lessons integer;
    reconciliations integer;
    results integer;
    predictions integer;
    facts integer;
    observations integer;
BEGIN
    IF p_tenant IS DISTINCT FROM NULLIF(current_setting('app.current_tenant_id', TRUE), '')::uuid THEN
        RAISE EXCEPTION 'scope_denied' USING ERRCODE = 'insufficient_privilege';
    END IF;
    PERFORM set_config('app.wc213_erasure', 'on', TRUE);
    DELETE FROM business.ledger_lessons WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS lessons = ROW_COUNT;
    DELETE FROM business.ledger_reconciliations WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS reconciliations = ROW_COUNT;
    DELETE FROM business.ledger_results WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS results = ROW_COUNT;
    DELETE FROM business.ledger_predictions WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS predictions = ROW_COUNT;
    DELETE FROM business.context_facts WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS facts = ROW_COUNT;
    DELETE FROM business.observations WHERE tenant_id = p_tenant AND relationship_id = p_relationship;
    GET DIAGNOSTICS observations = ROW_COUNT;
    INSERT INTO business.memory_deletion_records
        (tenant_id, relationship_id, reason, source_table, rows_removed, requested_by, deleted_at)
    VALUES
        (p_tenant, p_relationship, 'ERASURE', 'ledger_lessons', lessons, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'ledger_reconciliations', reconciliations, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'ledger_results', results, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'ledger_predictions', predictions, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'context_facts', facts, p_requested_by, p_as_of),
        (p_tenant, p_relationship, 'ERASURE', 'observations', observations, p_requested_by, p_as_of);
    RETURN lessons + reconciliations + results + predictions + facts + observations;
END
$function$;
REVOKE ALL ON FUNCTION business.wc213_erase_relationship(uuid, uuid, text, timestamptz) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION business.wc213_erase_relationship(uuid, uuid, text, timestamptz) TO business_app;
