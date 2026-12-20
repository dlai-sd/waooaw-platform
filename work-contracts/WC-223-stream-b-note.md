# WC-223 stream B note (reservation proof, WC223-R001)

Implements: work-contracts/WC-223-ai-native-conversation-live.md WC223-R001
Constitutional basis: C-001, C-059, C-063

## What was built

- Billing engine: `GET /trial/reservation-proof?tenant_id=&relationship_id=&reservation_id=`. It reads the reservation on the relationship's own TRIAL wallet account and answers `{reservationId, tenantId, relationshipId, state, held, heldPaise, expiresAt}`. `held` is true only while the state is `RESERVED` and not past `expires_at`; a settled, released, unknown-outcome or expired reservation answers `held: false`, `heldPaise: 0`. A reservation that is not on that tenant's relationship TRIAL account (or does not exist) answers 404 `TRIAL_RESERVATION_NOT_FOUND`, which reveals nothing about other tenants.
- Auth: the existing `/trial` ops guard (`X-Ops-Token` equal to the billing `OPS_AUTH_TOKEN`, 403 otherwise), the same as `/trial/hire-readiness` and `/trial/ceiling`. It is a read, so it does not depend on `TRIAL_SPEND_CAP_ENABLED`.
- Business Platform: `HttpTrialReservationProof : ITrialReservationProof` calls that route through the named `WBE` client (which carries `X-Ops-Token`). Fail closed: any exception, any status but 200, a body that is not an object, a tenant/relationship/reservation id that does not match, `held` not exactly `true`, or a hold of 0 or less is null. `TrialPassRegistration.AddTrialModelPass` registers it; `UnconfiguredTrialReservationProof` is kept for tests.

## Mint inputs checked against Demo data

- Parent mandate (`PostgresTrialPassParents`): reads `business.operational_mandate_snapshots` joined to `business.employment_relationships` (`stopped_at`) under the tenant and relationship settings that RLS needs; `business_app` has SELECT on both. `mandate_json` is written with the web (camelCase) options from `OperationalMandateV1`, so `mandateDigest`, `stopped`, `relationshipLifecycle` (`TRIAL_ACTIVE`) and `engagementMode` (`TRIAL`) are exactly the keys the mint reads. The mint compares `parentMandateDigest` with the stored one; the Professional Runtime sends the turn's mandate id and digest. No change needed.
- Layer lookup (`PromptLayerStoreTrialPassLayers` over `SqlPromptLayerStore.FindAsync`): reads `business.prompt_layers` by name and version and needs status `PUBLISHED`. The data comes from `infrastructure/postgres/init/99zzzzzzzz-wc223-01-trial-prompt-layers.sql` (another stream); until that file has been applied on Demo the mint answers `TRIAL_PASS_LAYER_UNKNOWN`.
- Ceiling: the planner's `reservePaise` is 540 and the mint maximum defaults to 1000, so no setting is needed.
- Reservation id: the Professional Runtime's reservation id is the billing `turn_key` (uuid5 of relationship id and `{turn}:spend`), which is the `wallet_reservations.reservation_id` the new route reads.

## Demo settings (names only)

- Business Platform: `BillingEngine:OpsAuthToken` (the `WBE` client's `X-Ops-Token`, equal to billing's `OPS_AUTH_TOKEN`), the WBE base URL already used by the `WBE` client, and the Founder switches `trial_planner_enabled` and `trial_model_pass_enabled` (`TrialModelPass__Enabled`).
- Billing engine: `OPS_AUTH_TOKEN`, `TRIAL_SPEND_CAP_ENABLED` (so reservations exist at all), and a trial started with a `relationship_id` (the TRIAL account is looked up by relationship).

## Files changed

- `src/billing-engine/trial/reservation_proof.py` (new)
- `src/billing-engine/trial/router.py` (route and headers)
- `src/business-platform/Services/TrialPass/TrialPassInfrastructure.cs` (`HttpTrialReservationProof`, registration)
- `src/business-platform/Services/TrialPass/TrialModelPassService.cs` (comment and header only)
- `tests/business-platform.Tests/TrialPass/Wc223ReservationProofTests.cs` (new)
- `tests/billing-engine/test_wc223_reservation_proof.py` (new)
- `work-contracts/WC-223-stream-b-note.md` (this note)

The business-platform OpenAPI file is untouched (the route is billing's internal `/trial` route, not a Business Platform route), so no digest pin moves.

## What remains

- Nothing was run (Docker only, by the brief): the new C# and pytest tests are unexecuted.
- The billing route is an ops-token read, as the other `/trial` reads are; the Professional Runtime reserve route is signed mTLS. If the Founder wants the proof on the signed path as well, that is a later hardening.
- AI Runtime still has to accept the reader layer name and the `TRIAL_PLANNER` operation label for a reader pass (stream for AI Runtime).
- A live mint on Demo needs the prompt-layer init file applied and the switches on; the scenario run proves it end to end.
