# WC-227 Reservation Lifecycle Evidence Route (read-only, Founder)

**Status:** specification for implementation under WC-227 PR-2, authorised by Founder decision 4 of 2026-12-24 ("the bounded read-only reservation lifecycle evidence specification and implementation, subject to existing constitutional and authority controls"). It adds one read-only route. It changes no write path, no billing rule, no authority and no WC-226 obligation.
**Implements:** `work-contracts/WC-227-wave1-professional-intelligence-and-employment-value.md` (WC227-R010, R025, R028); closes dependency D2 and the Founder review finding R01. Constitutional basis: C-059, C-063, C-091.

## 1. Problem

The governed live chain can only call a reservation lifecycle PROVEN when it reads the authoritative RESERVE and then SETTLE or RELEASE events from the billing authority (`live_chain.py`, `LifecyclePort`). No authorised read route exists, so every live result carries reservation proof UNPROVEN and cannot become FINAL. Cost is currently taken from the settled figure inside the operator turn trace, which is the Business Platform's recording of the turn, not the authority's event record.

## 2. Source of truth

Table `business.offering_component_reservations` (init file `99zzzzz-wc134-offering-usage.sql`): one row per reservation with `state` in RESERVED, SETTLED, RELEASED, `reserved_at`, `settled_at`, `settlement_evidence_id`, `non_dispatch_evidence_id`, and the reserved and actual paise. The row is written only by the reserve, settle and release paths that already exist; this route only reads it.

## 3. Route

`GET /api/v1/founder/reservations/{reservationId}/lifecycle?tenantId={guid}&relationshipId={guid}`

| Property | Rule |
|---|---|
| Authority | Same gate as `GET /api/v1/founder/professional-turns/{turnRef}` (`[StaffIdentityRoute]`, Founder-admin policy). No customer or acceptance identity can call it |
| Scope | Both `tenantId` and `relationshipId` are required and must match the row; any mismatch or unknown id returns 404 with no detail, so existence across tenants is never revealed |
| Method | Read only; `Cache-Control: no-store`; no request body |
| Audit | One structured log line "A reservation lifecycle was read" with subject, reservation id, tenant and relationship, never the evidence payload (same pattern as the trace route) |

## 4. Response

```json
{
  "schemaVersion": "waooaw.reservation-lifecycle/v1",
  "reservationId": "guid",
  "tenantId": "guid",
  "relationshipId": "guid",
  "componentId": "professional_reasoning_turn",
  "state": "SETTLED",
  "reservedPaise": 70,
  "settledPaise": 60,
  "events": [
    { "event": "RESERVE", "at": "2026-12-24T14:00:00Z", "evidenceId": null },
    { "event": "SETTLE",  "at": "2026-12-24T14:00:03Z", "evidenceId": "guid" }
  ]
}
```

**Projection rules.** `RESERVE` at `reserved_at` always. State SETTLED adds `SETTLE` at `settled_at` with `settlement_evidence_id` and `settledPaise` from the actual marked-up paise. State RELEASED adds `RELEASE` at `settled_at` with `non_dispatch_evidence_id` and `settledPaise` 0. State RESERVED has the single RESERVE event (an open reservation is reported open, never closed). A row whose state and timestamps contradict each other is a 500 with a fixed error code and is never projected. Free text, provider names and request digests are never returned.

## 5. Failure modes and fitness checks

| Failure | Behaviour | Check |
|---|---|---|
| Unknown or cross-tenant id | 404, identical body | route test over two tenants |
| Missing or malformed query | 400 | route test |
| Contradictory row | 500 fixed code, no projection | service test |
| Customer or provisioner caller | 403 | authorisation test |
| Concurrent settle during read | reads one committed row; never a partial event list | by construction (single row read) |

Measurable fitness: for every reservation a live pilot turn creates, the Founder route returns exactly `[RESERVE, SETTLE]` (or `[RESERVE, RELEASE]`) and `settledPaise` equals the traced settled paise; any difference is a reconciliation finding, not an adjustment.

## 6. Consumer

`scripts/professional_evaluation/live_ports.py` gains `FounderLifecycleReader` (a `LifecyclePort`, `PROVENANCE` GOVERNED_CHAIN) that calls this route and maps it to `LifecycleEvent` RESERVE then SETTLE or RELEASE. With it, the live chain can report the reservation proof PROVEN; without it, UNPROVEN as today. The pilot does not wait for the route: it runs with UNPROVEN and results are labelled interim.

## 7. Out of scope

Write paths; customer-visible lifecycle; billing rules, prices or allowances; any WC-226 gap (halt gate, runway notification, billing decoupling); Production.

## 8. Implementation (WC-227 PR-2) and the authority gate

The table in section 2 belongs to the billing owner (`wbe_owner`) and the Business Platform role holds no grant on it, so a direct read would be an authority
change. The route is therefore built on a narrow, read-only projection, `business.reservation_lifecycle_evidence`, prepared in
`infrastructure/postgres/prepared/99zzzzzzzz-wc227-03-reservation-lifecycle-read.sql`:

| Property | Value |
|---|---|
| Columns | reservation id, tenant, relationship, component, state, reserved and actual marked-up paise, reserved and settled timestamps, the two evidence ids |
| Never carried | request digest, idempotency key, owner evidence id, customer id, any payload |
| Scope | The view filters to `app.current_tenant_id` and `app.current_relationship_id`, so even a wrong query cannot read another relationship |
| Grant | `SELECT` to `business_app` only; `REVOKE ALL FROM PUBLIC`; reversible by `DROP VIEW` |
| Status | **Prepared, not applied.** Applying it is a Founder decision (new read authority). Until then the route answers 500 on a missing view and the live chain reports the reservation proof UNPROVEN, never PROVEN |

Code: `Services/ReservationLifecycle/ReservationLifecycle.cs` (projection and contradiction refusal), `Controllers/FounderReservationLifecycleController.cs`
(Founder gate, scope, 400, 404, 500), registration in `Wc213BRegistration.cs`. Tests: `Wc227ReservationLifecycleTests` (11) and the pilot assembly rehearsal,
which now proves every rehearsed turn PROVEN through `FounderLifecycleReader`.
