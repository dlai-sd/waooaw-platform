# Implements: architecture/reference/components/professional-runtime.md
# Constitutional basis: C-059 (Implementation Traceability)
# ib_item: IB-009

## Professional Runtime

**Spec:** [`architecture/reference/components/professional-runtime.md`](../../architecture/reference/components/professional-runtime.md)
**Constitutional claims:** C-025, C-047, C-059
**ADRs:** ADR-005, ADR-015

## Status

Scaffold only — implementation begins when `platform_phase: IMPLEMENTATION` is set by Founder.

## Local Development

```bash
docker compose up professional-runtime
```

## Execution state (WC180-R011)

Accepted Trials, stop and pause controls, work items, projections and idempotency records are durable. With `DATABASE_URL`
set (the `pr_runtime` PgBouncer URL) they are written to `professional.relationship_execution_*` before the HTTP answer
is produced, under forced row security on `app.current_tenant_id`. Without it the runtime logs `volatile execution state`
once and keeps them in process memory, which is lost on restart; use that only for local work and unit tests. When the
database cannot be reached, reads answer the `UNAVAILABLE` projection and writes answer `503 EXECUTION_STATE_UNAVAILABLE`.

## Tests

Unit tests and CCTs: Sprint 012+. Coverage requirement: ≥90% (C-076).
`tests/professional-runtime/test_wc180_execution_state_postgres.py` runs against the real init-chain database through
`scripts/test-wc179-trial-chain-postgres.sh`.
