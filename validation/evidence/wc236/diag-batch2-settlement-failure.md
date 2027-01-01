# WC-236 diagnostic batch 2: billing unavailable or settlement failing after successful inference

Scope: characterisation tests against the UNCHANGED implementation (src/ and infrastructure/ at origin/main b2c9970d3; no product, config, Terraform, workflow or
prompt change; only three test files and this record were added). Predictions come from `architecture/reference/as-implemented-reference-architecture.md` sections 9
and 12.4. Each test asserts the actual behaviour and carries its PREDICTION and INVARIANT in a comment. No paid inference: the only substitutions are the model
handler/provider (stub), the PR->Billing transport (fault injection) and `_verify` (mTLS/delegated-context check) on the Billing routes.

Interpretation rules applied: reservation expiry is not proof of non-consumption; a reserved amount is not actual cost; a swallowed error is not a successful settlement.
Failure states are kept apart: **thrown exception**, **unsuccessful return value**, **lost response (committed)**, **partial commit**, **uncertain provider outcome**. Three
financial defects are also kept apart throughout: **stuck hold** (over-restriction: money held that nothing will release), **unrecorded real spend** (under-recording: cost
incurred, ledger says nothing or less), **unbilled consumption** (work delivered or provider paid with no charge to the customer's allowance).

## Headline: predictions confirmed, disproved or qualified

| # | Prediction | Result |
|---|-----------|--------|
| 1 | A settle that throws leaves the 540/70 hold RESERVED, content returned, nothing recovers it | **Confirmed** on the real routes and Postgres: RESERVED 540 (actual NULL), available 20,000 -> 19,460; real cost ~9 paise. |
| 2 | 409 on settle returns content, hold unchanged | **Qualified**: the hold is not "stuck"; the 409 arises only when the reservation is already terminal (SETTLED at another amount, or RELEASED). The first writer wins; the later call's actual cost is never recorded (**unrecorded detail**, not a stuck hold). |
| 3 | Lost response: replay same amount is idempotent, different amount 409 | Confirmed. A lost reply after commit is **not** a stuck hold (SETTLED 9). PR never retries by itself. |
| 4 | Billing outage on the next reserve: reader, composer, planner model fall back quietly | **Confirmed for reader/composer; DISPROVED for the planner.** The planner reads the unreadable Billing as `BUDGET_SPENT` and shows the owner the cap line ("I am still learning ... I have used what a trial allows"): an outage is reported as a spent allowance. It also does not fall back to a scorer for the turn: one WAIT record. |
| 5 | Uncertain provider outcome settles the whole reserve, never UNKNOWN | Confirmed: SETTLED at 540 (actual = reserve). Not a hold. The only deliberately kept hold is `binding_conflict`. |
| 6 | `mark_unknown` has no non-test caller; no consumer of wallet `expires_at` releases holds | Confirmed by scan. The only reader of wallet-reservation `expires_at` is the read-only proof route. |
| 7 | T1 (8,000): 14 stuck 540 holds refuse the 15th reserve | Confirmed (T2 22, T3 29, T4 37). After that the reader, composer and planner all degrade silently for T1 to T3; T4 shows the "still learning" key. |
| 8 | AIR settle failure withholds the text, stores UNRESOLVED/PROVIDER_OUTCOME_UNKNOWN, does not release, replay does not re-dispatch | Confirmed for 503, 409, lost reply and connect error. **New**: a `RuntimeError` from the owner (credential not yet available) is **not** in the except list, escapes `execute`, stores nothing, leaves the claim taken and the reservation RESERVED. |
| 9 | Financial healing does not restore content | Confirmed: after BP reports SETTLED the replay is still UNRESOLVED with no text. The customer is charged and has no content, permanently. |
| 10 | BP commits its local row before Billing; only ReconcileAsync heals; no scheduled caller | Confirmed **by source only** (fixture not reusable; see Unverified). |
| 11 | Path C: close swallowed, no retry, dispatch-failure release then close under-charges | Confirmed at the reservation service; the no-retry wiring confirmed by source order. |
| 12 | PR pricing is within 1 paise of the BP ceiling | Confirmed: BP >= PR by 0 or 1 across nine token pairs. The 540 reserve is 8x the largest call BP can cost (66 paise). |
| 13 | Concurrent reserves never over-reserve | Confirmed on Postgres (12 concurrent ledger reserves; 30 concurrent route reserves). |
| 14 | spend events are emitted before commit | Confirmed: a rolled-back reserve leaves a `spend_reserved` log line and no row. |

## Tables

Test ids are short names; the class or file is given once. `T` = `tests/professional-runtime/test_wc236_diag_settlement_trial.py`, `A` =
`tests/ai-runtime/test_wc236_diag_settlement_air.py`, `N` = `tests/business-platform.Tests/Wc236DiagSettlementTests.cs`. Commands are in the last section.

### A. Trial path (PR -> Billing). Real ToolHandlerModel, TrialSpendPort/Client, Billing routes, WalletLedger, Postgres

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| A1 settle raises (connect error), reader 540 | content returned; hold stays RESERVED 540; no recovery | reader returns the parsed content; hold RESERVED 540, actual NULL; `wallet_available` 20,000 -> 19,460; Billing never saw the settle; PR call log reserve 200, settle not delivered. Class: thrown exception, content returned, reservation stuck | **Stuck hold**: no terminal financial state; over-restriction 531 paise against ~9 real. Not under-recording of the wallet (it over-holds) | trial_spend.py:405-445 (`except httpx.HTTPError: return False`); :538-546 (port ignores); trial_planner_runtime.py:690-703 (finally releases) | T `test_a1_a_settle_that_cannot_reach_billing...` |
| A1 composer 70 | same, actual ~7 | RESERVED 70; available 19,930; overstated 10x | same | same | T `test_a1_the_composer_hold_of_70...` |
| A1 unsuccessful return | false return ignored | release returns False on a real 409 (already RELEASED), port returns None, no exception | none additional | trial_spend.py:443-445 | T `test_a1_a_refused_settle_is_an_unsuccessful_return_value...` |
| A2 409 on settle | content returned; hold unchanged | two real 409s: (a) prior settle at 7, this settle at 9 -> 409 `WALLET_IDEMPOTENCY_CONFLICT`, ledger SETTLED 7; (b) prior release -> settle refused 409 (`already resolved`), ledger RELEASED 0. Content returned both times | **Unrecorded real spend** (detail): the 9-paise call is not in the ledger. No stuck hold | ledger.py:533-535, 740-742 | T `test_a2_a_409_on_the_settle...` |
| A3 lost response | SETTLED; same amount replays; different amount 409 | ReadTimeout after commit: ledger SETTLED 9, available 19,991. Replay at 9 -> True; at 13 -> False (409); ledger unchanged. PR has no retrying caller | none (uncertain transport outcome handled idempotently); **retry is driven by nobody** | ledger.py:521-532 (replay by digest) | T `test_a3_a_lost_settle_response...` |
| A4 outage on next reserve (reader, composer, planner model) | None returned, no model call, no hold | handler 0 calls, all three return None, ledger empty, `tranche_open` False; `Held` = UNAVAILABLE with key `trial.spend.checking`. Reader and composer show the customer nothing about the outage | none for these two: degrade, not fail (fail closed on spend) | trial_spend.py:386-403; trial_planner_runtime.py:605-609 | T `test_a4_a_billing_outage_on_the_next_reserve...` |
| A4 planner turn in the same outage | runs on its code scorer | **DISPROVED IN PART**: one WAIT record, stop reason `BUDGET_SPENT`, owner line kind CAP ("I am still learning ... used what a trial allows"). No model call, no observation, no hold | **A dependency outage is presented to the customer as a fact about her allowance** | trial_planner.py:631-638 (`tranche_open` False => BUDGET_SPENT), :1014-1020; planner-declaration.v1.json:411 | T `test_a4_a_planner_turn_during_a_billing_outage...` |
| A5 uncertain provider outcome | whole reserve settled; never UNKNOWN; content withheld | planner model raises TimeoutError, reader returns None; both holds SETTLED at 540 (actual = reserve); available 20,000 - 1,080 | A reserved amount charged as cost (**over-recording**, not a stuck hold); UNKNOWN state unused | trial_planner_runtime.py:627-628, 665-666, 690-703 | T `test_a5_an_unknown_provider_outcome...` |
| A5 no tokens, and binding conflict | no tokens -> reserve is the charge; binding_conflict keeps hold | content-returning call without token counts SETTLED 540; binding_conflict leaves RESERVED 540 deliberately (warning logs "no automatic recovery releases a trial wallet hold") | stuck hold (deliberate); AIR returns no `costRupees` (asserted) so pricing is token-derived or the reserve | trial_planner_runtime.py:650-664, 671-678; tool_handlers/inference.py:105-111 | T `test_a5_a_call_that_reports_no_tokens...` |
| Recovery actors | `mark_unknown` no caller; nothing consumes wallet `expires_at` to release | AST/text scan: `mark_unknown` appears only at its definition (ledger.py:618); the only writers of wallet-reservation state are `_resolve` and `mark_unknown` (ledger.py only); `expires_at` read only by the INSERT and `trial/reservation_proof.py`; the allowance sweeper targets `offering_component_reservations` | none found to release; confirms no recovery actor | ledger.py:618, 878-900; reservation_proof.py:34-45; meter/reservation_sweeper.py:42 | T `test_d3_nothing_in_src_marks_a_wallet_hold...` |

### E. Stuck exposure versus actual cost, and the T1 effect

Cap 20,000 paise, tranche shares 40/20/20/20 (T1 8,000; T2 12,000; T3 16,000; T4 20,000), reader hold 540, composer hold 70, measured real cost 5-19 paise for a
read and 6-7 for a composer call (this test uses 9 and 7 paise, at TRIAL_MODEL_*_PAISE_PER_MILLION 2600/21200).

| Tranche | Stuck 540 holds until the next reserve is refused | Held | Real cost of those calls (9 each) | Refusal code | Customer message key |
|---------|----|------|------|------|------|
| T1 | 14 (15th: 8,100 > 8,000) | 7,560 | 126 (60x) | `TRIAL_TRANCHE_NOT_RELEASED` | none |
| T2 | 22 | 11,880 | 198 | `TRIAL_TRANCHE_NOT_RELEASED` | none |
| T3 | 29 | 15,660 | 261 | `TRIAL_TRANCHE_NOT_RELEASED` | none |
| T4 | 37 (38th: 20,520 > 20,000) | 19,980 | 333 | `TRIAL_CAP_REACHED` | `trial.spend.still_learning` |

After the refusal the model is never asked again: reader, composer and planner model return None (handler call count stays at the number of holds). In T1 the composer's 70-paise
holds still fit in the remaining 440 (6 more, 420), so 7,980 of 8,000 is held while the real cost of the 20 calls is 14 x 9 + 6 x 7 = 168 paise (~2%). The customer therefore gets the
rules-based reading and the declared wording with no notice in T1 to T3; the trial is not overspent (SETTLED stays 0 and reservations never exceed the cap), it is over-restricted.
Tests: T `test_e_stuck_540_holds_exhaust_a_tranche...[T1..T4]`, `test_e_real_spend_of_the_same_calls...`. Only a tranche opening (engagement) or the lot ending relieves it; the
lot-end job writes EXPIRE only for the unspent value and leaves the hold (D3 test).

### B. AIR generation (Path B). Real GovernedGenerationService and `_execute`; real AIR owner `settle` over a scripted Business Platform

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| B1 settle fails after provider success (BP 503, BP 409, lost reply, connect error) | text withheld; UNRESOLVED/PROVIDER_OUTCOME_UNKNOWN; no release | confirmed for all four: provider 1 call; stored result UNRESOLVED/PROVIDER_OUTCOME_UNKNOWN with the permit's reservation and commercial ids; text absent from result and storage; `owner.release` not called. The lost reply (BP committed) is stored identically to an outright failure | **Stuck hold** (reservation left RESERVED for BP); **unbilled consumption** if BP never settled while the provider was paid; thrown vs uncertain indistinguishable | conversation_generation.py:818-824, 842-887; conversation_generation_owner.py:244-253 | A `test_b1_a_failed_settle_after_the_provider_answered[...]` |
| B1 hosted gateway | same through the real hosted gateway | provider answered with text once; HTTP 200 body UNRESOLVED/PROVIDER_OUTCOME_UNKNOWN, no text; release not called | same | conversation_generation.py:891-960 | A `test_b1_the_hosted_gateway_path...` |
| B2 non-listed exception | (new) `RuntimeError("Workload credential is not yet available")` is not in the except list | escapes `execute` and `_execute` (no catch-all): no result stored, claim stays (admission and dispatch), release not called, reservation RESERVED, content withheld; redelivery answers ORIGINAL_OUTCOME_UNKNOWN with no second provider call | **Uncertain provider outcome is not recorded at all** (the other failures are) | conversation_generation_owner.py:143-144; conversation_generation.py:842 (except list) | A `test_b2_a_non_listed_exception...`, `test_b2_through_the_http_handler...` |
| B3 replay, same idempotency key | stored UNRESOLVED returned; reconcile called; no re-dispatch | confirmed: provider calls stay 1. When BP reconciles SETTLED, the replay is still UNRESOLVED/PROVIDER_OUTCOME_UNKNOWN, no text, evidence id added; reconcile route and `recover-content` also return no text | **Customer charged (SETTLED) and content permanently unavailable** | conversation_generation.py:710-745 | A `test_b3_a_replay_with_the_same_key...` |
| B BP owner: local row vs coordinator | local SETTLED commits before Billing; coordinator wbe_state updated after | source order confirmed: operational_state and `actual_paise` UPDATE plus `transaction.CommitAsync` precede `_offeringUsage.SettleAsync`; `wbe_state` UPDATE follows in a separate transaction; Billing unit is input+output tokens | two records of one cost can disagree (local SETTLED, wbe RESERVED) until reconcile | ConversationInferenceOwner.cs:661-895 (commit :837, Billing :885-897, wbe_state :901-909) | N `B_TheOwnerCommitsItsLocalSettlementBeforeCallingBilling...` |
| B ReconcileAsync heals? scheduled caller? | heals SETTLED/RELEASED vs RESERVED; only the controller calls it | healing branch present (:1029-1046); users of `IConversationInferenceOwner` are the owner, trial-pass owner, controller, Program.cs; none is a hosted service; the only call is `owner.ReconcileAsync(caller, value, ct)` in the controller | no autonomous healing; depends on AIR replay hitting the reconcile endpoint | ConversationInferenceOwner.cs:906-1060; ConversationInferenceController.cs:53-61 | N `B_ReconcileHealsALocallySettled...` |

### C. Employed loop (Path C). Real BillingReasoningReservations over the delivered Wc225Billing double with fault injection

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| C1 settle throws | swallowed; hold RESERVED; content unaffected | `CloseAsync` returns normally; hold RESERVED, actual 0, no settle call; one warning "could not be returned or settled: OfferingUsageOwnerUnavailableException". Reported 3 units unrecorded | **Stuck hold** and **unrecorded real spend** | ProfessionalReasoningReservations.cs:616-696 (catch :689) | N `C_ASettleThatThrowsIsSwallowed...` |
| C1 lost reply (committed) | harmless | SETTLED with 3 units although the close saw a failure | none (no stuck hold) | same | N `C_ALostSettleReplyAfterBillingCommitted...` |
| C1 reconcile throws | close stops before any settle/release | RESERVED, no Billing call, one warning | stuck hold | :624-635 | N `C_AThrowingReconcileStops...` |
| C1 release throws (dispatch failure) | best-effort; hold RESERVED; failure still rethrown | RESERVED, one warning; the gateway `throw;` after the release keeps the dispatch failure visible (source) | stuck hold | :560-570; HttpConversationExecutionGateway.cs:669-678 | N `C_AReleaseThatThrows...`, `C_TheRuntimeTerminalRow...` |
| C2 no retry | RuntimeTerminal set before close; worker query excludes terminal rows | source order: `ingestion.ApplyAsync` (writes `RuntimeTerminal = true` for completed/failed/cancelled/stopped) precedes `allowance.CloseAsync`; query has `&& !row.RuntimeTerminal`; exactly one `allowance.CloseAsync` call. A second `CloseAsync` after recovery would settle (tested), but nothing issues it | recovery has a working ledger and no caller | ConversationRuntimeEventWorker.cs:138, 195; ConversationRuntimeEventIngestion.cs:680 | N `C_TheRuntimeTerminalRowIsWrittenBefore...`, `C_ARetryAfterBillingRecovers...` |
| C3 dispatch failure then later close | under-charge | after `ReleaseAsync` (state RELEASED) a `CloseAsync` with 3 reported units does nothing: no settle, no warning | **Unrecorded real spend / unbilled consumption** if PR ran despite the dispatch error | ProfessionalReasoningReservations.cs:616-650 | N `C_ADispatchFailureReleases...` |
| C reserve outage | null reservation, nothing held; gateway sends the delivered envelope | null, nothing held, one warning; an outage is not told to the owner (only ALLOWANCE_EXHAUSTED for every component) | none | :468-535; HttpConversationExecutionGateway.cs:587-604 | N `C_ABillingOutageOnTheNextReserve...` |
| Gateway error mapping | every non-2xx, timeout, transport failure is one exception | source: non-2xx (409 included) and TaskCanceled/HttpRequestException/404 all become `OfferingUsageOwnerUnavailableException` | callers cannot tell a refused settle from a lost reply | AuthenticatedOfferingUsageGateway.cs:326-350 | N `C_TheBillingGatewayMapsEvery...` |

### D. Pricing, concurrency, stuck availability, telemetry

| Item | Predicted | ACTUAL | Invariant violated | Source | Test |
|------|-----------|--------|--------------------|--------|------|
| D1 PR vs BP at 2600/21200 | BP never lower, at most 1 paise higher | (in,out) PR/BP: (1,1) 1/2, (400,60) 3/4, (1000,100) 5/6, (1500,100) 7/7, (2000,150) 9/10, (3000,200) 13/13, (8192,2048) 65/66, (0,100) 3/3, (1000,0) 3/3. A settle at PR's amount can be 1 paise under BP's evidence, never over. 540 is 8x the largest BP cost (66) | none; the reserve is far above any honest cost | trial_measure.py:61-66; ConversationInferenceOwner.cs:1831-1843; TrialPassInferenceOwner.cs:242-250, 330-336 | T `test_d1_pr_prices_the_sum...[9 pairs]`, N `D1_TheBusinessPlatformCeilsEachComponent...[9]`, `D1_TheTrialPassOwnerUsesTheSameCost...` |
| D1 AIR `costRupees` | none returned | no `costRupees` in any src/ai-runtime file; PR defaults `cost_rupees` to 0.0 and prices from tokens (or keeps the reserve when tokens are absent, A5) | none | tool_handlers/inference.py:105-111 | T `test_a5_a_call_that_reports_no_tokens...` |
| D2 simultaneous reserves | never over-reserve | 12 concurrent ledger reserves of 3,000 on a 20,000 lot: exactly 6 RESERVED, 6 `WALLET_INSUFFICIENT`, available 2,000. 30 concurrent route reserves of 540 in T1: exactly 14 RESERVED (7,560 <= 8,000), 16 REFUSED | none | ledger.py:424 (`_lock_account`), spend_cap.py:225-228 (advisory lock) | T `test_d2_twelve_simultaneous...`, `test_d2_thirty_simultaneous...` |
| D3 stuck holds consume availability | forever, expiry releases nothing | a hold made with a clock 2 h back (expires 1 h 45 m ago) is still RESERVED, still counted in `balance` and the SQL `wallet_available`, and a 19,500 reserve is refused `TRIAL_CAP_REACHED`; `reservation_proof` reports `held` False (expired) while the ledger still counts it; `ledger.expire` 15 days on writes EXPIRE for 19,460 only and leaves the hold RESERVED | reservation expiry is not non-consumption; ledger and proof route disagree | reservation_proof.py:44-45; ledger.py:652-687 | T `test_d3_a_hold_past_its_expiry...` |
| D4 spend event before commit | rollback after emit possible | a reserve inside a transaction that then raises: the log has `spend_reserved` 540 and the table has 0 reservations, available 20,000 | telemetry claims a state the ledger does not hold (settled/reserved paise counters can overcount) | ledger.py:485 (emit), :6 (caller commits); spend_events.py:112-127 | T `test_d4_a_spend_event_is_logged_before...` |

## Corrections to the reference architecture document

1. Section 12.4 Path A, "Uncertain provider outcome ... Actual stays at the whole reserve; never moved to UNKNOWN": say the hold is **SETTLED at the reserve** (terminal, a recorded charge of 540/70),
   not "held". The hold is kept only for `binding_conflict` (RESERVED, deliberate, warned). Neither ever becomes UNKNOWN.
2. Section 12.4 Path A, non-2xx row: only 409 (changed amount or already resolved) was exercised; it does not leave a stuck hold (the reservation is already terminal); the later cost is unrecorded. State that 404/5xx were
   not produced by the real routes here and rely on the same `status_code == 200` branch.
3. Section 12.4 (and 12.1): add that a Billing outage is shown to the owner by the **planner** as the cap line (BUDGET_SPENT), while the reader and composer degrade silently. (Path C does distinguish them: only ALLOWANCE_EXHAUSTED for every component tried is told to the owner; the trial planner does not.)
4. Section 12.4 Path B: add the RuntimeError escape (B2): not every failure after provider success is persisted as UNRESOLVED; a non-listed exception leaves no stored result and an unreleased reservation.
5. Section 12.4 Path B: state explicitly that financial healing (BP reconcile to SETTLED) never restores content (B3): settled cost with permanently unavailable text.
6. Section 12.4 Path C: refine "stuck hold": a **thrown** close is a stuck hold; a **lost reply after commit** is SETTLED; a dispatch-failure release followed by a completed run is unrecorded spend. Add that the BP gateway collapses refusal, timeout and transport failure into one exception.
7. Section 9/12.4 exposure: add the table in section E (14/22/29/37 stuck 540 holds per tranche; refusal codes; message key only at T4), the 60x overstatement, and that 540 is 8x the largest call the binding can cost (66 paise).
8. Section 9 "Recovery is not uniform": add that `reservation_proof` reads wallet `expires_at`, so after 900 s the proof route says "not held" while the ledger still counts the hold. Consequence for a replay after 900 s is unverified.
9. Section 9 pricing: direction is BP >= PR (never the reverse), 0 or 1 paise.
10. Section 12.4 "Partial commit ... a log may claim SETTLED on a rolled-back transaction": confirmed for reserve (D4); settle telemetry has the same order (`_observe` before the caller commits), asserted by source not by rollback run.

## Unverified / not exercised (new and carried)

- BP `ConversationInferenceOwner.SettleAsync`/`ReconcileAsync` against a failing Billing gateway on Postgres: **not run**. The only fixture is a private nested class (Testcontainers, ~1,000 lines of seeding, needs the Docker socket absent in the runner); ordering, state split, healing branch and callers are asserted on source text. The actual local-row/coordinator values after a failing Billing are therefore unobserved.
- The real `AuthenticatedOfferingUsageGateway` HTTP behaviour (timeouts, 409 mapping) is asserted on source; the tests inject the resulting exception.
- Row-level security and the real `billing_runtime` login: the Billing tests connect as a superuser (RLS bypassed); the tranche CHECK constraint of `99zzzzzzzz-wc220-05` is absent in the minimal schema (that file needs observation tables); only valid tranches are used. The wallet init files 99zzzzzzzz-wc136-05 and -wc179-01 are applied as shipped.
- `_verify` (mTLS plus delegated-context signature verification) is a stand-in on the Billing side; PR signs for real, Billing's own predicate runs on the stand-in context.
- The PR 15 s Billing timeout and the 12 s bridge are simulated by transport faults, not by elapsed time. The BP trial-pass mint, replay protection via passes and AIR/BP evidence settle (actual above ceiling) on the trial path were not re-exercised (batch 1 S4 covered the 423 variant).
- The AIR store is the in-memory twin (its claim/begin_dispatch/save rules were proven on Postgres in batch 1).
- Whether a redelivered generation after B2 (credential unavailable) ever reaches a reconcile that heals the reservation: the replay here answers ORIGINAL_OUTCOME_UNKNOWN and calls reconcile once; the BP answer is a mock.
- Production frequency of each fault is unknown; this record proves behaviour, not likelihood. Provider spend remains unconfirmed.
- Cluster-level roles `bp_owner`, `business_app` (created only if missing), `wbe_app`, `wbe_owner` were needed by the init files and are left in the shared Postgres; the database `wc236_b2` was dropped.

## WC-236 implementation status note: wallet reconciliation (independent review, WP3)

**Time never authorises settlement or release.** `WalletHoldReconciler.run` only moves a RESERVED hold past `expires_at + grace` to UNKNOWN and opens one obligation keyed by the reservation id. `settle` requires `OutcomeEvidence(USAGE, evidence_id, reference)` and `release` requires `OutcomeEvidence(NON_DISPATCH, ...)`; a missing, nil or wrong-kind evidence raises `WALLET_OUTCOME_EVIDENCE_REQUIRED` before any ledger write. The evidence kind, id and reference are stored on the obligation when it resolves; a resolution made through the wallet routes is mirrored with the evidence id of its ledger entry. Without evidence the hold stays UNKNOWN, keeps reducing availability and is listed in `exposure_report.openObligations`. Residual path, unchanged and flag-gated: the WC-212 offering-allowance `ReservationSweeper` still frees units on expiry when `DMA_RESERVATION_EXPIRY_ENABLED` is on and `UNCERTAIN_EXPOSURE_HELD` is off; both default off, and the Founder should not enable the first without the second. The wallet routes accept any caller-supplied evidence id (no registry of evidence): a separate hardening item.

**Reconciliation grace (evidence-derived).** Inputs from the code: wallet hold TTL 900 s (`spend_cap.HOLD_SECONDS`); AIR permit 60 s and gateway generation timeout min(30 s, remaining); hosted provider HTTP timeout 20 s; AIR to Business Platform and Professional Runtime to Billing client timeouts 15 s; Business Platform worker backoff 45 s; Temporal wake activities: start-to-close 300 s (daily observation) or 90 s (proactive review), 3 attempts, intervals 30 s then 60 s (capped 300 s). Computation: a live execution can still settle after the hold expires only through the longest activity attempt plus the retry wait plus one settle call: 300 + (30 + 60) + 15 = 405 s; the dispatch tail (60 + 30 + 15 + 45 = 150 s) is smaller. With a 1.5 margin: about 608 s, rounded to **10 minutes**. `WALLET_HOLD_RECONCILIATION_GRACE_MINUTES` default is 10 (was 15); the switch stays off; the final value is Founder-reserved.

**Migrations.** Prerequisites: `99zzzzzzzz-wc136-05` (wallet tables; the obligations table deliberately has no foreign key so ordering and rollback stay independent), roles `wbe_owner`, `bp_owner`, `wbe_app`, `ai_runtime_app`. Defect found and fixed: the first draft of `-02` used `SET LOCAL ROLE air_owner`, but the update job allows only `bp_owner,wbe_owner` memberships (`EXPECTED_MEMBERSHIPS`), so it would have been refused; the secured-output table is now `business.conversation_generation_withheld`, owned by `bp_owner` like the effective-stop-state table, with no foreign key to the AIR-owned claims table (the store inserts only from an existing claim of the same execution). Deployment order: Billing schema first, then Billing, Business Platform, Professional Runtime and AI Runtime in any order (both files are additive and every statement is idempotent). Compatibility: old code on the new database is unaffected (new tables and columns are unused); new Billing code with the flag off touches nothing; new AI Runtime code on an old database logs and continues as before (saving is best-effort and a failed read of secured output is treated as none secured); the reconciler needs the obligations table, so enable its flag only after `-01` is applied. Rollback: stop the flag and leave the tables; dropping them is safe only after the obligations are all resolved, and secured content rows can be dropped only with the UNRESOLVED results they belong to.

**Who can read secured content.** `ai_runtime_app` only (SELECT, INSERT, and UPDATE on `content_json`, `state`, `remedy`, `updated_at`), under row-level security forced on the owner as well, keyed by `app.current_tenant_id` that the AIR store sets for every call. PUBLIC and `business_app` are revoked; `bp_owner` is the owner and is subject to the forced policy. The content is plaintext JSON with the same protection as a completed result in `result_json`: there is no column encryption, and `air_verifier` does not receive it. A suppressed or unrecoverable outcome erases `content_json`; a database check forbids content in those states. Recommended follow-up (not done): a retention sweep that erases DELIVERED content after the delivery window. The obligations table is granted to `wbe_app` only (SELECT, INSERT; UPDATE on the resolution columns) and holds no customer content.

## Reproducible commands (Docker only; long-lived containers `wc236-diag-pg` and `wc236-diag-dotnet`)

```
# Schema (own database wc236_b2 in wc236-diag-pg): roles bp_owner/wbe_app/wbe_owner/business_app if missing, schemas business (owner bp_owner) and institutional, then
#   docker exec -i wc236-diag-pg psql -U postgres -d wc236_b2 < infrastructure/postgres/init/99zzzzzzzz-wc136-05-wallet-entity.sql
#   docker exec -i wc236-diag-pg psql -U postgres -d wc236_b2 < infrastructure/postgres/init/99zzzzzzzz-wc179-01-wallet-account-lock.sql
# Trial path (real Billing routes and ledger on Postgres):
docker compose --profile test-python run --rm --no-deps -e HOME=/tmp \
  -e WC236_DIAG_DATABASE_URL=postgresql://postgres:wc236diagpw@host.docker.internal:55436/wc236_b2 --user "$(id -u):$(id -g)" test-runner-python \
  python3 -m pytest tests/professional-runtime/test_wc236_diag_settlement_trial.py -p no:cacheprovider -q --no-cov          # 28 passed
# AIR (no database):
docker compose --profile test-python run --rm --no-deps -e HOME=/tmp --user "$(id -u):$(id -g)" test-runner-python \
  python3 -m pytest tests/ai-runtime/test_wc236_diag_settlement_air.py -p no:cacheprovider -q --no-cov                        # 8 passed
# BP (no database needed; the runner shares /tmp/artifacts/bp with batch 1):
docker exec -e NUGET_PACKAGES=/tmp/nuget wc236-diag-dotnet dotnet test tests/business-platform.Tests/business-platform.Tests.csproj \
  --no-restore --artifacts-path /tmp/artifacts/bp --filter "FullyQualifiedName~Wc236DiagSettlement"                          # 21 passed
```
Neighbours run to prove nothing broke (same session as the new files where the directory matches): PR `test_wc236_diag_stop_release_pr`, `test_wc220_trial_spend_and_observation`, `test_wc220_trial_eyes_and_pass`,
`test_wc222_holder_trial_clients` with the new file: 136 passed (the new file skips without the URL). AIR `test_conversation_generation`, `test_wc236_diag_stop_release_air` with the new file: 106 passed, 3 skipped (the three real-store tests
need the URL). Billing `test_wc220_trial_spend`, `test_wallet_private_routes`, `test_wallet_ledger`: 47 passed. BP `Wc225SpendSettlement` and `Wc229ContinuityReservation` with the new class: 39 passed (21 new). `ruff check` on both new Python files: clean.
The new trial file imports Billing modules beside PR's (parking PR's `workload_identity` and `relationship_workspace`, and stubbing `database` and `config`, then restoring); it leaves `sys.modules` as it found it for those names.
