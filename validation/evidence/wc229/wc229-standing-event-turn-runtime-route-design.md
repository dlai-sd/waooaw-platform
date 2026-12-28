# Runtime route for autonomous event turns: implementation design (reuses accepted ADR-074 Amendment 2)

Status: DESIGN, not implemented. The Business Platform side (dispatcher, authority, claims, reservation, CE admission) is implemented and its `IAutonomousTurnGateway` fails closed until this exists.

Why a route is needed: the accepted dispatch route `.../conversations/{id}/executions` is bound to a conversation message and the owner's words. An autonomous turn has neither. Amendment 2 decision 13 says reuse the existing dispatch route family; the precedent is the relationship-scoped internal family (`/api/v1/internal/relationships/{relationshipId}/evaluation-trial`, ServiceBearerAuth, replay by identity).

| Item | Design |
|---|---|
| Route | `POST /api/v1/internal/relationships/{relationshipId}/standing-event-turns`, `x-internal`, same ServiceBearerAuth and CorrelationId as the evaluation-trial route; `DELETE .../standing-event-turns/{dispatchId}` for the revocation cancel |
| Request | `dispatchId`, `mandate` (OperationalMandateV1, purpose `STANDING_EVENT_REASONING`), `reservation` (id, paise, expiresAt, executionRef = dispatchId), `triggerIdentity`, `records[{kind, ref}]` (closed kinds), `lineage{lineageId, stage}`, `authorityRevision`. No free text, no owner words |
| Runtime checks | mandate digest and purpose; relationship equals the signed context; records within `TRIGGER_KINDS`; the reservation is proved through the existing mint (never issued by the runtime); Emergency Stop and kill switch; replay by `dispatchId` returns the first outcome |
| Execution | the existing `EmployedLoopRuntime.run(body, reservation, execution_id, now, trigger=(kind, ref))` with an empty-content body and the first record as the wake; further records go in the request as references only. No second engine |
| Effect boundary | before each proposal commit the runtime asks BP `MayContinueAsync(dispatchId)` through the existing policy recheck port; false means the output is `PENDING_RECHECK` |
| Response | `{conclusion: COMPLETED | NO_ACTION_REQUIRED | FAILED, reasoningSpend{units, estimatedPaise, modelCalls, turnRef}}`, the existing spend shape |
| Contract proofs | OpenAPI entry plus the schema-conformance test used by the other internal routes; a shared fixture for the request read by the BP client and the runtime handler |
| Gate | `AutonomousEvents:Enabled` stays off; paid inference stays gated |
