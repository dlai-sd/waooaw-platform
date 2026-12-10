# Group H Build Pack: Connections

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-h-connections-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-210 (deliverable 2, batch 1, pack H) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) group H, TB-2; [dma-group-a-skill-invocation-build-pack.md](dma-group-a-skill-invocation-build-pack.md); `architecture/reference/security/customer-connection-custody-decision-2026-11-26.md`; WC-149, WC-174, WC-199 |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 8, section 3.6; ADR-069 decision 4, PROPOSED, taken in the Founder's role pending his confirmation). Requirements: 19 (GH-R001 to GH-R012, GH-R020 to GH-R026) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | **Custody**: the connection record stays the `ProviderCustodyConnectionInterface` Key Vault custody. Add a **termination purge test** and a **swap-custody test**; the keep-or-exit custody decision is taken before `PublishSandboxOnly` is lifted for any pilot owner | ADR-063 section 6 |
| U2 | **The Meta connection needs a scope-extension step** before Instagram works (pack G section 1a U1); this pack owns the re-consent screen text and the "needs upgrade" health state | IT Expert facts |
| U3 | Add requirements GH-R020 to GH-R021 | this update |
| U4 | **Google joins the connection interface** as one connector family `GOOGLE` with **separate scope groups** (Business Profile, Search Console, analytics), each consented on Google's own screen and never silently. **The path built is per-customer OAuth** (answers D-GBP-1; the manager-invitation route is unverified and a client who invites a personal account may block it). `invalid_grant` gives `NEEDS_REPAIR`. Connection facts gain the scope groups granted, **review status per scope group** (`NOT_SUBMITTED`, `IN_REVIEW`, `VERIFIED`, `TESTING_ONLY`: testing-mode tokens expire in 7 days and an unverified app is capped at 100 users), **API access** for Business Profile (`QUOTA_0`, `APPROVED`) and a **location reference per Google location** (the `SandboxGuard` target kind `GBP_LOCATION` and skill 19 need it). The connection belongs to WC-217 story 2 as its first part; WC-213 story 2 only keeps the scope map and readiness machinery provider-neutral data, with no live Google token in step 2 | EA batch 3 item 8, section 3.6 |
| U5 | **Custody class per family.** Each connector family has its own narrow interface over one custody component (ADR-069 decision 4, pack G U12); a payment or ads credential never shares a type with a social token. **Google Business Profile is the second connector family**, so the keep-or-exit custody decision of ADR-063 section 6 comes **before any live Google token**, not only before the sandbox lift. That decision is routed to the Founder (this office with the Security Architect bring it, EA batch 3 Q6) | EA batch 3 item 8, sections 3.2 (d) and 3.6, F-7 |
| U6 | Add requirements GH-R022 to GH-R026 | EA batch 3 item 8 |

| ID | Requirement | Test and where |
|---|---|---|
| GH-R020 | Terminating a hire purges the customer's provider secrets and connection rows for that relationship | termination test, .NET Docker runner |
| GH-R021 | Swapping the custody backend keeps every connection readable through the same interface | contract test, .NET Docker runner |
| GH-R022 | `GOOGLE` is one connector family with separate scope groups (Business Profile, Search Console, analytics); a scope group is requested only through an explicit owner step on Google's own screen, never silently, and `invalid_grant` sets `NEEDS_REPAIR` | connection service tests with a fake Google OAuth client, .NET Docker runner |
| GH-R023 | Connection facts for `GOOGLE` carry the scope groups granted, `reviewStatus` per scope group (`NOT_SUBMITTED`, `IN_REVIEW`, `VERIFIED`, `TESTING_ONLY`) and `apiAccess` for Business Profile (`QUOTA_0`, `APPROVED`), and never a key, token or vault path | contract test over the response schema and a pattern scan, .NET Docker runner |
| GH-R024 | Each Google location is a separate versioned reference inside the one connection, returned in the facts, and the `SandboxGuard` target kind `GBP_LOCATION` is read from it | facts and guard contract test, .NET Docker runner |
| GH-R025 | The `GOOGLE` family stores no live token while the custody keep-or-exit decision is not recorded; with the setting off or absent the connect flow refuses (fail closed) | connection service test with the custody setting, .NET Docker runner |
| GH-R026 | The scope map and readiness comparison take Google rows as data with no Google-specific code path, and the fixture matrix of GH-R006 passes for a `GOOGLE` fixture with no live token | pure-function test, Docker |

## 2. The Finding That Shapes This Pack

Connections are largely built. The owner already connects, tests, revokes and publishes through
`ProviderConnectionsController`; `ProviderConnectionService` stores scopes, expiry and verification; a daily
`SocialConnectionHealthRunner` marks a failing connection `NEEDS_REPAIR` and raises one alert; and
`ICustomerConnectionInterface` is the **only** way any agent or platform part reaches a connected account, returning facts and
results, never a key. DMA is never a party to any of it. This pack adds only what the mesh needs: richer facts for DMA to
read, a per-skill scope map, and an event so a revoke or repair stops queued work at once.

## 3. What Exists (verified 2026-12-10)

| Item | Where | Behaviour |
|---|---|---|
| Customer routes | `src/business-platform/Controllers/ProviderConnectionsController.cs`, base `api/v1/provider-connections` | `GET` list; `POST meta/start`, `meta/callback`; `GET platforms`; `POST {platform}/start`, `{platform}/callback`; `POST {platform}/{id}/test`; `POST {platform}/{id}/revoke`; `POST {id}/revoke`; `POST {id}/publish`; `POST youtube/public` |
| Connection record | `ProviderConnectionService.cs` | `Id, Provider, Status, AccountName, AccountId, Scopes[], ExpiresAt, ConnectedAt, LastVerifiedAt, LastFailureCode` |
| The one interface | `ICustomerConnectionInterface` in `src/business-platform/Services/AgentOperation/AgentOperationPorts.cs` | `ListAsync(tenantId)` returns `ConnectionFacts(ConnectionId, Connector, Status, AccountId, AccountName)`; `PublishAsync(...)` returns `ConnectedPost`; throws `ConnectionNeedsRepairException` |
| Health | `SocialConnectionHealthRunner` (`SocialConnectionHealthWorker.cs`) | About daily: renew and light read; refusal sets `NEEDS_REPAIR` and raises one alert through `ISocialRepairNotifier`; purges expired snapshots |
| Custody | Custody decision of 26 Nov 2026 (an experiment) | Key in Key Vault as `customer-connection-{id}`, read only inside BP at publish time; the exit path changes only what sits behind the interface. A second connector family (`GOOGLE`, U4) triggers the keep-or-exit decision before any live Google token (U5) |

## 4. What Changes

| # | Change | Why |
|---|---|---|
| H1 | `ConnectionFacts` gains `Scopes[]`, `Health` (`OK`, `DEGRADED`, `NEEDS_REPAIR`, `REVOKED`), `LastVerifiedAt`, `ExpiresAt`. Still no key, token or vault path | DMA decides what it can do from facts; it needs scopes and health |
| H2 | `GET /internal/v1/relationships/{relationshipId}/connections` (new, signed workload call from PR) returns the H1 facts for one relationship | PR passes facts to DMA at invocation start and through `context.read` kind `connections` |
| H3 | **Scope map per skill operation** in the skill manifest: `requiredScopes[]` per operation and channel. PR compares it with H1 and yields one of `READY`, `NEEDS_CONNECTION`, `SCOPE_UPGRADE_NEEDED`, `NEEDS_REPAIR` **before** invoking, deterministically (no model) | Level 3 case 10: never a silent permission request |
| H4 | **Connection events** (outbox): `connection.changed` with `change` in `GRANTED`, `SCOPE_UPGRADE_NEEDED`, `NEEDS_REPAIR`, `REVOKED`, written in the same database transaction as the change | A revoke must reach PR in seconds |
| H5 | `ConnectionEventConsumer` in PR: on `REVOKED` or `NEEDS_REPAIR` cancels queued executions for that provider (group K) and appends a timeline event; on `SCOPE_UPGRADE_NEEDED` asks group N for one plain prompt with a Connect action | Level 3 cases 9 and 10 |
| H6 | The repair and upgrade prompt opens the **provider's own** allow screen through the existing `start` routes. No password and no token passes through WAOOAW screens or DMA | C-063, custody decision |
| H7 | **The `GOOGLE` family** (U4): scope groups, `reviewStatus` per scope group, `apiAccess` and a location reference per Google location join the H1 facts for a `GOOGLE` connection; the scope map (H3) and readiness (section 6) accept Google rows as data | Google joins the connection interface (EA batch 3 section 3.6) |

## 5. Wire Contract

### 5.1 Facts read by PR (H2)

`GET /internal/v1/relationships/{relationshipId}/connections` (workload identity, tenant scoped; the relationship must belong to
the delegated tenant)

```json
{
  "schemaVersion": "1.0.0",
  "relationshipId": "…uuid…",
  "connections": [
    { "connectionId": "…uuid…", "connector": "instagram", "accountId": "…", "accountName": "rupali.bridal",
      "status": "ACTIVE", "health": "OK", "scopes": ["instagram_basic", "instagram_content_publish"],
      "expiresAt": "2027-01-30T00:00:00Z", "lastVerifiedAt": "2026-12-10T02:00:00Z" }
  ]
}
```

`connector` values are those of the existing platform registry; `status` and `health` are closed sets (section 6). No field
may carry a key, a token or a vault path; a contract test fails if any property name or value matches the repository's
credential patterns.

For a `GOOGLE` connection (H7) each entry also carries `scopeGroups[]` (the groups granted), `reviewStatus` per scope group (`NOT_SUBMITTED`, `IN_REVIEW`, `VERIFIED`, `TESTING_ONLY`), `apiAccess` for Business Profile (`QUOTA_0`, `APPROVED`) and `locations[]` (one reference per Google location). Same rule: no key, token or vault path.

### 5.2 Event (H4)

```json
{ "schemaVersion": "1.0.0", "eventId": "…uuid…", "eventType": "connection.changed",
  "relationshipId": "…", "connectionId": "…", "connector": "instagram",
  "change": "REVOKED", "scopesNow": [], "occurredAt": "2026-12-10T03:00:00Z", "reasonCode": "OWNER_REVOKED" }
```

Delivered through the BP outbox to PR with at-least-once delivery. `eventId` is the idempotency key; PR applies each once.
Reason codes are closed: `OWNER_REVOKED`, `PROVIDER_REVOKED`, `TOKEN_EXPIRED`, `PROVIDER_REFUSED`, `SCOPE_REDUCED`, `GRANTED`,
`SCOPE_GRANTED`.

### 5.3 Scope map in the skill manifest (H3)

```json
{ "skill": "SOCIAL_CONTENT_CREATION_AND_PUBLISHING", "operation": "CREATE_DRAFTS",
  "channels": { "instagram": { "required": ["instagram_basic"], "forPublish": ["instagram_content_publish"] } } }
```

## 6. States

Connection `status`: the existing values (`ACTIVE`, and the revoked and failed values already stored) are unchanged. The new
closed `health` set is derived, not stored separately:

| health | Derived when |
|---|---|
| `OK` | `ACTIVE`, not expired, last verification succeeded |
| `DEGRADED` | `ACTIVE`, verification overdue by more than two intervals or a recent soft failure |
| `NEEDS_REPAIR` | `CONNECTION_NEEDS_REPAIR` set by the health runner or a publish refusal |
| `REVOKED` | owner or provider revoked |

| Readiness for an invocation | Rule |
|---|---|
| `READY` | every `required` scope present and health `OK` or `DEGRADED` for read-only operations |
| `NEEDS_CONNECTION` | no connection for the channel |
| `SCOPE_UPGRADE_NEEDED` | connection present, a required scope missing |
| `NEEDS_REPAIR` | health `NEEDS_REPAIR` |

`READY` for publishing additionally needs `forPublish` scopes and health `OK`.

## 7. Behaviour Rules

- DMA continues on public data when a channel is not `READY` and says plainly what it cannot see or do (level 3 cases 9, 10).
- A revoke is honoured at once: the event is written with the revoke; queued executions for that provider are cancelled by PR; the owner is told once.
- A scope upgrade is **never requested silently**: the prompt names the skill, the reason and the screen, and the old behaviour keeps working without it.
- No retry on `NEEDS_REPAIR`; the artifact stays approved and waits (level 2 case 13).
- Facts are read fresh per invocation; PR does not cache health for more than 60 seconds (placeholder).

## 8. Classes And Files

| Class | File | Change |
|---|---|---|
| `ConnectionFacts` | `AgentOperationPorts.cs` (edit) | Add fields H1; callers updated |
| `ICustomerConnectionInterface` | same | `ListAsync` returns the richer facts; no new member returns a key (contract test) |
| `RelationshipConnectionsController` | `src/business-platform/Controllers/` (new) | `GET /internal/v1/relationships/{id}/connections` under the signed workload policy |
| `ConnectionHealthDeriver` | `src/business-platform/Services/` (new) | Derives `health` from the record |
| `ConnectionEventPublisher` | `src/business-platform/Services/` (new) | Writes `connection.changed` to the outbox in the change's transaction; called by revoke, callback, health runner and publish-refusal paths |
| `ConnectionEventConsumer` | `src/professional-runtime/connection_events.py` (new) | H5 |
| `ScopeReadiness` | `src/professional-runtime/scope_readiness.py` (new) | H3 comparison; pure function, no I/O |
| `ConnectionToolHandler` (part of `ContextToolHandler`) | `src/professional-runtime/tool_handlers/context.py` | Serves `context.read` kind `connections` from H2 |

## 9. Identity And Security

- H2 and H4 are signed workload calls (ADR-046); PR is the only reader. DMA cannot call H2.
- Row security by tenant and relationship on the connection tables (existing rules); the new route adds no cross-tenant path.
- Logs and events carry connection ids and scope names only. A secret-absence scan covers images, prompts, logs and evidence, as the custody decision requires.

## 10. Errors

| Code | Where | Meaning |
|---|---|---|
| `needs_connection` | readiness | No connection for the channel |
| `scope_missing` | readiness | A required scope is absent |
| `needs_repair` | readiness, publish | Connection needs the owner to reconnect |
| `revoked` | readiness | Owner or provider revoked |
| `connection_not_found` (404) | H2 | Unknown relationship or another tenant's |

## 11. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GH-R001 | `ConnectionFacts` and H2 carry scopes, health and times, and **never** a key, token, vault path or secret-like value | contract test over the response schema and a pattern scan, .NET Docker runner |
| GH-R002 | `ICustomerConnectionInterface` still has no member that returns a key (WC174-R034) | existing interface test stays green |
| GH-R003 | `health` is derived exactly per section 6 for each status and time fixture | `ConnectionHealthDeriver` unit test, Docker |
| GH-R004 | A revoke writes `connection.changed` in the same transaction; if the transaction rolls back no event exists | BP test with PostgreSQL in Docker |
| GH-R005 | PR applies each event once (duplicate `eventId` ignored) and cancels queued executions for that provider within the test interval | `ConnectionEventConsumer` test, Python Docker |
| GH-R006 | `ScopeReadiness` returns the four results for the fixture matrix and never `READY` for publish without `forPublish` scopes | pure-function test, Docker |
| GH-R007 | A skill needing a new scope produces `SCOPE_UPGRADE_NEEDED` and one prompt; the existing capability keeps working (level 3 case 10) | PR test with a fake notifier, Docker |
| GH-R008 | After revoke, DMA is invoked with that channel absent and answers on public data; no queued post for it remains (level 3 case 9) | PR and DMA replay, Docker |
| GH-R009 | A publish refusal sets `NEEDS_REPAIR`, is not retried, and leaves the approved artifact waiting | existing publish tests extended, Docker |
| GH-R010 | H2 refuses another tenant's relationship (404) and any non-PR caller (403) | route authorization test, Docker |
| GH-R011 | Existing customer routes behave as before | existing provider-connection tests stay green, Docker |
| GH-R012 | A secret-absence scan of the PR and DMA images and the test logs finds nothing | existing scan job, Docker |

## 12. Conformance Cases Carried Unchanged

Level 3 cases 9 (owner revokes Instagram: event within seconds, DMA stops Instagram work and says so) and 10 (a new skill needs
a scope not yet granted: `scope_upgrade_needed`, plain explanation, never silent) are GH-R008 and GH-R007. Level 2 case 13
(expired connection: `auth_expired`, `NEEDS_REPAIR`, reconnect prompt) is GH-R009; the code is `NEEDS_REPAIR` in the repository's vocabulary.

## 13. Rollout And Rollback

H1, H2 and the readiness comparison are additive and ship first with no behaviour change. H4 and H5 ship behind the flag
`dma_connection_events_enabled`, off by default; the existing daily health alert remains the fallback. Rollback: turn the flag off; the
outbox rows are ignorable; no migration needs undoing. The custody experiment keeps its own exit path.

## 14. Open Decisions And Stops

**Decided since this pack was written** ([dma-mesh-decision-record.md](dma-mesh-decision-record.md)): FD-12 (Key Vault behind `ICustomerConnectionInterface` through AO-M1; callers see only the interface), FD-24 (the sandbox limit stays until the Founder lifts it for a named pilot owner), and the 60-second health cache as a launch default.

| # | Question | Owner |
|---|---|---|
| 14.1 | Custody: token vault (ADR-021) or Key Vault behind the interface (experiment of 26 Nov 2026); this pack is independent of the answer because callers see only the interface (REQ-02). **Trigger DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** Google is the second connector family, so the decision comes before any live Google token; the decision itself is **ROUTED to the Founder** | Enterprise Architect, Founder (Security Architect advises) |
| 14.2 | Meta permissions per skill depend on App Review outcomes; the scope map lists what is needed, not what is approved. Google: OAuth verification (4 to 6 weeks; whether Search Console and analytics scopes are sensitive is UNVERIFIED) starts when the connection is demonstrable on Demo, authorized by the Founder (EA batch 3 Q6) | Founder (long-lead playbook) |
| 14.4 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** the Google path built is per-customer OAuth (D-GBP-1); the manager-invitation route is unverified and not built | Enterprise Architect (decided) |
| 14.3 | The 60-second health cache is a placeholder | Platform IT Expert |

Stop and raise a blocker if any design returns a key to a caller, lets DMA call H2, or requests a permission silently.

## 15. Done Oracle

Pack H is built when GH-R001 to GH-R012 and GH-R020 to GH-R026 pass in Docker at the recorded head, the existing connection tests are unchanged, the
secret-absence scan is clean, and a synthetic-customer replay shows revoke stopping queued work and a scope-upgrade prompt.
Nothing is deployed without a separate Founder start.
