# CBA-1 — Chief Business Architect determination (WC-232; S04, S08, S13, value claims)

Baseline fd68585bb. Founder-authorised focused request CBA-1. Static, read-only source review; no Docker, no tests run, no runtime, no paid calls. This is not Demo qualification and not an acceptance pass.

## 1. Verdict

**CONDITIONAL ENDORSEMENT — S04, S08 and S13 may proceed to design and Web build on the condition that the Web displays server-produced figures only.** Every customer-visible commercial figure has an authoritative producer in existing code, so no new commercial capability is needed (D15). Three things block a stronger verdict:

1. Two figures (package fit against *current WC-229 entitlement*, and carry-over of PUZZLE/PROFILE/draft facts on early hire) have no traced producer or read path. These stay "unknown / unavailable" in the UI until traced.
2. WC-230 settlement behaviour is behind `WC230_LIFECYCLE_CONFORMANCE`, default **False** (`src/billing-engine/config.py:54`). With the flag off the consequence preview for termination returns `PENDING`, refund 0, at period end (`customer_billing_routes.py:~415-424`). The customer must not be shown "refund to the second" unless the server returns it.
3. The WC-229/230/231 ledgers still read `result: PLANNED` and WC-230/231 contracts still read "IMPLEMENTATION NOT AUTHORISED" in the original status row (a later row supersedes it). Code and tests exist in `tests/billing-engine/test_wc229_*`, `test_wc230_*`; I did not run them. "Delivered" is taken from the request, not verified.

No finding CBA01–09 can be closed on static evidence; see section 3.

## 2. Commercial figure trace (no UI arithmetic permitted)

Disposition: **reuse** = render as returned; **adapt** = thin read projection/display mapping only; **blocked** = no producer proven.

| Figure | Authoritative producer (file:line) | Disp. | Web temptation / note |
|---|---|---|---|
| Quote / payable (list, discount, tax, payable) | `src/billing-engine/payment/router.py:119-133` (model), `:214-285` (`POST /payments/hire-preview`; discount via PromotionsService, `payable = gross - discount` at ~:276) | reuse | Gross/GST are resolved server-side by the Next route `web/app/api/acquisition/hire-preview/route.ts:72-100` via `web/lib/api/hire-quote.ts`, then re-posted to WBE. Tax is passed through, not recomputed by WBE here — it is the catalogue's. Web must not derive tax or discount. |
| Quote after checkout (`list/discount/tax/payable`, outcome kind) | `router.py:288-330` (`_pre_hire_outcome`), `POST /hire-checkout` `:558`, confirm `:725`, bind `:793`, cancel `:835` | reuse | Show `customer_safe_next_action` and outcome kind; pending/unresolved must not invite a second payment (P02 rule 2). |
| Displayed amount formatting | `web/components/acquisition/DisclosureContinuation.tsx:62,135,229-233` | reuse (format only) | `payableInrPaise / 100` is unit conversion for display; acceptable. Initial value is the catalogue `priceInrPaise`; replace with preview result before any "you pay" claim. |
| Package fit words, reasons, pick | `src/digital-marketing-agent/digital_marketing/goal_outputs.py:492-500` (`build_recommendation`; "no price, no capacity, no number"), enum `goal_data.py:24`; guards `goal_guard.py:60-92`, `goal_judgement.py:342-356` | reuse | Fit is words only. Web must not map fit to a score, rank by price, or infer a downgrade. |
| Package name and price next to fit | `web/components/native-conversation/ProfilePanel.tsx:~196-205` (join by `packageCode`; price from sold catalogue else `null`) | reuse/adapt | Good pattern. Must render "price unavailable" when `null`; never fall back to a trial unit price. |
| Fit versus current-package entitlement (insufficient capacity → "feasible work on current package") | Comparison producer feeding `build_recommendation` (`comparison["fits"]`) not traced to WC-229 entitlement mapping | **blocked** | Highest temptation: Web computing "your package covers N%". Forbidden. Show fit word only; entitlement-based advice waits for a traced server field (P02 residual EA03/CBA03). |
| Capacity / remaining units | WBE projection `src/billing-engine/relationship_workspace.py:326` (`projection`), read by BP `src/business-platform/Services/Workbench/WorkbenchCommercialReader.cs:29-36,94,110`; served `WorkbenchController.cs:266-272` (`workbench/wallet`); `Unavailable` fallback `:38-39` | reuse | Snapshot = component balances, period end, `TopUpAvailable`, limitation. Display balances as given; show limitation text on `Available=false`. Do not subtract usage client-side. |
| Plan, fee paid, period, credit available, locked/renewal price, scheduled change | `customer_billing_routes.py:136-181` (`summary`), route `:506-510` | reuse | `creditAvailablePaise`, `lockedPrice.*` are server fields. Do not compute renewal price or next charge. |
| Pro rata (upgrade difference) | `payment/prorata.py:109-122` (`upgrade_fee_difference_paise`); surfaced as `proratedFeeDifferencePaise` `customer_billing_routes.py:~459` via `POST .../consequence` `:512` | reuse | Show the returned figure after consequence preview; never compute from price and dates. |
| Termination refund, effective time, export window | `customer_billing_routes.py:397-424` (`_terminate`), `prorata.py:89-106` (`refund_fee_paise`), `payment/lifecycle_policy.py:64-71` (`service_ends_at`, `export_available_until`); executed `payment/lifecycle.py:1245` | reuse, **flag-dependent** | Flag off → `PENDING`, refund 0. Flag on → `COMPLETED`, refund pro rata, export +90 d. UI shows exactly the returned `status`/`refundFeePaise`; no "you will get X back" copy. Termination must not wait on settlement (CL03). |
| Settlement (credit note, tax reversal, refund ledger) | WC230-R007 `tests/billing-engine/test_wc230_credit_notes.py` planned; lifecycle `payment/lifecycle.py:555` (`BillingAdjustments`); P06: GST credit-note dependency | adapt / partly blocked | Counsel-dependent values stay configuration (WC230 residual risk). No tax-credit claim in UI until counsel evidence (CL03 release gate). |
| Top-up carry-over / unused refund | `payment/topup_lifecycle.py:21-44` (pure arithmetic), `meter/capacity_state.py:73-80` | adapt | P06: arithmetic, not proof of reserve/settle wiring. Display only if surfaced by projection; else hide. |
| Pause/suspension credit | `payment/lifecycle_policy.py:36-62`, `payment/platform_suspension.py:56` | reuse | Server-returned only. |
| Entitlements (what the package includes) | `web` catalogue/`ProfilePanel` packages; WC-229 requirement "no entitlement is assumed / no entitlement sold for a capability that does not exist" (ledger lines 26, 242) | reuse, caveat | Source of truth is the sold package record, not profile text. Not verified against WC-229 delivery. |
| Trial-to-hire carry-over | `src/business-platform/Services/TrialEndHire/TrialHireLinkService.cs:38-78,107-159` (validated `fromTrialId`, linked relationship; `StorePreviewSource` selects PREVIEW/PLAN only, `:48-66`), `HireGoalConfirmationService.cs:118-138,168-269` | reuse (PREVIEW/PLAN/lessons); **blocked** (PUZZLE/PROFILE/history/draft) | Web must not re-ask carried facts, and must not rebuild a puzzle from local state. If a declaration cannot be read: "pending/unavailable" plus professional refresh. Needs a conditional minimal read adapter only after proof of no supported path (D15). |
| Emergency stop / rights state | `WorkbenchController.cs:~310-330`, `RelationshipEmergencyStopService.cs:129-196` (per CL03/P06, not re-read) | reuse | Show request, latch, propagation, confirmed cessation as separate states. |

Places Web could be tempted to compute (all prohibited): tax or GST split; discount; "savings"; pro-rata days/seconds; refund on termination; upgrade difference; remaining capacity or percentage used; renewal date price; package coverage %; fit-to-price ranking; carry-over counts. Suggested enforcement: a lint/test in WC-232 asserting no arithmetic on `*Paise` fields beyond `/100` formatting in customer-facing components (admin pricing components legitimately only format server values too, but are out of scope).

## 3. CBA01–CBA09 resolution

Status key: closed / partial / needs-evidence. None is closed; static review cannot close a measured or runtime finding.

| ID | Status | Remaining evidence | Owner |
|---|---|---|---|
| CBA01 free value and comfort | needs-evidence | Unaided synthetic-customer free-profile run: useful finding without payment, uncertainty understood, no checkout prerequisite. Real-customer comfort needs an authorised study. | CSA qualification |
| CBA02 early hire continuity | partial | Source: linked `fromTrialId`, one welcome/payment separation specified (P02). Missing: PUZZLE/PROFILE/draft carry path trace (`StorePreviewSource` covers PREVIEW/PLAN only); runtime proof of no repeated profiling, one welcome, no duplicate payment on pending checkout. | PIE contract verification (EA02 residual) + CSA |
| CBA03 package recommendation authority | partial | Fit producer and words-only rule located (`goal_outputs.py:492`); price join correct. Missing: comparison producer ↔ WC-229 current entitlement mapping; legacy mention-count `maturity.ts` retirement parity; feasible-current-package alternative source. Runtime plan-fit qualification. | PIE verification (EA03 residual) + CSA |
| CBA04 customer-operated risk | needs-evidence | Measured effort and zero forced skill choices (thresholds in section 4). | CSA |
| CBA05 cross-device productivity | needs-evidence | Same fixtures on phone/desktop/WhatsApp; no empirical result exists. | CSA |
| CBA06 retention value | needs-evidence | Operational contribution/learning evidence over a real horizon; activity counts excluded. Synthetic data cannot show retention. | CSA + Founder (real cohort) |
| CBA07 unit economics | needs-evidence | Attributed actual profiling/media/messaging/service cost versus authoritative net revenue and controlling margin policy; `TrialEconomicsService.cs`/billing telemetry are candidate sources, untraced here. No new metering. | WBE/EA/CSA |
| CBA08 commercial trust and rights | partial | Rights controls and termination/settlement producers exist (section 2). Missing: WC230 flag state in the qualifying environment; export/erasure scope (selective lesson erasure is flag-gated, not whole relationship); counsel evidence for credit note/refund terms (WC230-R009 Founder-reserved); rights task-success run. | CSA + Founder (counsel) |
| CBA09 design comparison | partial | A/B/C specimens and protocol exist (P08); missing measured tasks, Founder-approved thresholds and selection. Section 4 proposals supply thresholds; untested cells stay unscored. | Design owner + Founder |

## 4. Measurement thresholds — ALL VALUES ARE PROPOSALS FOR FOUNDER APPROVAL

Synthetic customers only (bridal studio, dental practice, restaurant, retail; vary maturity, language, device, interruption, missing evidence), identical fixtures across A/B/C, order counterbalanced. Synthetic results show design defects, not market demand or retention. Each cell needs ≥5 runs per scenario before a median is quoted; otherwise "unscored".

| Measure | Proposed threshold | Rationale | How measured |
|---|---|---|---|
| Taps to reach the professional (from signed-in landing) | ≤2 taps on phone and desktop for 100% of fixtures; ≥3 is a defect | Register provisional ≤2 (CBA register); preserves D12 engagement-first | Scripted/observed path count, device reported, excluding auth prompts |
| Time to straightforward review (approve/reject one proposed item) | median ≤30 s, p90 ≤60 s, success ≥90% unaided | Register provisional 30 s; p90 stops long-tail hiding; failures reported separately | Stopwatch from item presented to confirmed decision, same fixture, wrong-turn count recorded |
| Context retention across channels (web↔WhatsApp↔return) | 0 repeated questions for facts already accepted and unchanged; 100% of fixtures resume at the correct subject/version | Matches "Repeated induction" metric and D03 "without repeat" | Seeded accepted facts; switch channel and device; count re-asks and wrong-subject resumes; exclude legitimate refresh |
| Acquisition comfort (free profile, no hire) | ≥80% of synthetic participants state one useful finding unaided and ≥80% rate "no pressure to pay" ≥4/5; 0 forced checkout steps | D03/D04 free value; CBA01 | Post-task unaided recall plus 5-point item; real comfort only via authorised study; never a conversion proxy |
| Early-hire upgrade justification | 100% of upgrade suggestions carry a server-sourced evidence reason and an unchanged-rights statement; 0 unsolicited downgrades; ≥80% of participants can state why the upgrade was suggested | D05; fit words only, price from catalogue | Review every early-hire fixture output against the fit declaration; comprehension question after viewing |

Secondary guard (proposal): 0 customer-visible commercial figures not traceable to a server field in the section 2 table (audit by inspection of rendered values against API responses in the A/B/C runs).

## 5. What I could not verify

- Runtime behaviour, tests, and flag state in Demo/Production (Docker and live access not used).
- Whether WC-229/230/231 are actually merged and green; ledgers say PLANNED.
- `web/lib/api/hire-quote.ts` internals (who computes `gstAmountInrPaise`) — assumed catalogue-sourced.
- Comparison producer ↔ entitlement mapping; PUZZLE/PROFILE carry-over; WBE capacity reserve/settle wiring.
- Line numbers marked `~` are approximate; CL03/P06 anchors for stop/termination were inherited, not re-read.

## 6. Residual decisions (Founder-reserved only)

1. Approve or amend the section 4 thresholds (proposals).
2. Counsel-dependent refund/credit-note/GST terms (WC230-R009) before any customer copy states them.
3. Whether the qualifying environment runs with `WC230_LIFECYCLE_CONFORMANCE` on; otherwise copy must describe period-end termination.

Everything else (Web renders server figures; unknown stays unknown; no downgrade nudge) is within delegated design authority and recorded as assumption.
