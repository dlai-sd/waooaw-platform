# WC-232 CA-1 — Constitutional Analyst determination (read-only)

Baseline fd68585bb (HEAD 463dd94e7). Scope: S04, S10, S12, S13, S14; S05 intent entry only as it touches CE authority. Sources read: PIE CA-04, CA-control-register, CL05 CA01–CA12, P06, R05-R06, CX-scope-control; repository text below. No runtime, flag or deployment state was exercised: "active" means ratified text plus code present, not enabled in an environment. Draft material (I-3, FR proposals of 2026-12-21, PIE reviews) is not treated as authority.

## 1. Verdict

No control requires reopening the programme. 12 controls: **0 SATISFIED-BY-EXISTING outright, 8 PRESERVE-AND-TEST, 2 NEEDS-EVIDENCE (CA08, CA11), 2 FOUNDER-RESERVED (CA07 in part, CA09 in part).** Five concrete exceptions (section 4) must be carried into WC-232 as written; everything else is preserve-and-test of existing contracts (CX-scope-control D15 steps 1–3).

| CA | Verdict | One-line residual |
|---|---|---|
| CA01 | PRESERVE-AND-TEST | CE gate before any contribution effect; S05 rests on C-041/C-003, not on proposed ADR-070 |
| CA02 | PRESERVE-AND-TEST | Revoke/stop race fence; S13 exposes pause/revoke only, S11 out of this request |
| CA03 | PRESERVE-AND-TEST | Revised digest invalidates approval; scope is a separate act |
| CA04 | PRESERVE-AND-TEST | Hire/upgrade: existing step-up, quote, idempotency; no UI plan/charge inference |
| CA05 | PRESERVE-AND-TEST | Capacity/settlement read from WBE; essential set never metered |
| CA06 | PRESERVE-AND-TEST | Eligible-fact carry only; no pooling; consent-epoch lineage |
| CA07 | FOUNDER-RESERVED (whole-relationship, retention, Art XI reading); PRESERVE-AND-TEST (selective lesson-text erasure, export) | I-3 not issued; learning-consent withdrawal has no owner route |
| CA08 | NEEDS-EVIDENCE | ADR-023 scope is C-042 agents; ADR-059/057/060 are only PROPOSED |
| CA09 | PRESERVE-AND-TEST for direct rights; FOUNDER-RESERVED for "strong auth for stop/termination" | No ratified step-up on stop or terminate; it conflicts with C-001/Art IX |
| CA10 | PRESERVE-AND-TEST | Provenance classes and uncertainty; no fabricated receipts |
| CA11 | NEEDS-EVIDENCE | ADR-061 and ADR-070 PROPOSED; likeness/voice/label rules are strict defaults pending counsel |
| CA12 | PRESERVE-AND-TEST | Authority register in section 3 is the precedence record |

## 2. Per-control determination

Ratified bar: CONSTITUTION.md text, RATIFIED claims (knowledge/claims), ADRs with Founder acceptance, Founder-accepted ADR amendments. A PROPOSED ADR is not controlling.

### CA01 Authority and intent (S05, S13)
- Clauses: Art XI `CONSTITUTION.md:471` (no action beyond licensed authority regardless of customer instruction); C-003 and C-041 (RATIFIED, `knowledge/claims/C-003.md`, `C-041.md`); C-062 (claimed authority in a message is not authority); ADR-067 decisions 1–2 (`adr/ADR-067-…:41-44`, ACCEPTED 2026-12-21: policy ALLOW never replaces CE; CE final at execution); ADR-074 A2 cl.3 and cl.11 (`adr/ADR-074-amendment-2-…:10,18`, ACCEPTED 2026-12-28).
- Ratified and active: yes (text); CE.ValidateAction exists (`src/constitutional-engine/Services/ConstitutionalEngineService.cs`). S05 conversation layer ADR-070 is PROPOSED, so intent entry has no ratified design clause beyond the claims above.
- CX must preserve: natural text maps to a proposal or a read; never to approval, spend or publish; no UI call that skips CE; "no binding" or "stale context" is a denial with no side effect.
- Residual evidence: negative tests that a contribution with no admitted binding, a held/stopped relationship (423 `CONVERSATION_STOPPED`) or stale `ContextVersion` produces no CE-approved effect; that the web surface holds no code path to an executor without the CE verdict (static route inventory of `web/app/api`).

### CA02 Standing professional duty (S13 delegated-autonomy surface)
- Clauses: ADR-074 A2 cl.2, 3, 4, 7, 9, 10, 11 (`…amendment-2:9-12,14,16-18`); ADR-066 Addendum 2 (ACCEPTED 2026-12-28); Art XI `:477`.
- Ratified: yes. Code: `src/business-platform/Services/Autonomous/DelegatedAutonomyService.cs:9-11,41` (PAUSE/REVOKE actions, revisioned); route `EmploymentRelationshipsController.cs:1409`.
- CX must preserve: show read/propose delegation separately from execution approval; revoke/pause is an immediate act whose in-flight outputs show as pending recheck, not as undone; mandatory safety processing is independent of delegation.
- Residual evidence: existing delegated-autonomy race fixtures (WC-229) cited as inherited; one CX integration case that revoke while a claimed trigger exists shows `PENDING_RECHECK` and no new turn. Activation flag state is not verified here.

### CA03 Artifact and scope (S10)
- Clauses: ADR-067 decision 2 (`…ADR-067:44-46`: `ALLOW_WITH_CHANGES` at execution means new artifact, new digest, never silent edit); ADR-074 A2 cl.11 (execution uses its own approval artifact, never standing authority); C-041.
- Ratified: yes. Code reuse per WC-232 S10 row: digest-bound acceptance and scope proxy commands (`RealWorkPanel.tsx`).
- CX must preserve: feedback ≠ version acceptance ≠ execution scope; revision invalidates earlier approval; receipt bound to digest.
- Residual evidence: revision-then-stale-approval and scope-refusal fixtures asserting durable state, not screen text.

### CA04 Commercial consent (S04, S13)
- Clauses: ADR-066 and Addendum 1 (ACCEPTED 2026-12-27); ADR-072 (ACCEPTED 2026-12-17, hire order and budget); C-041 as to spend; existing step-up `RelationshipPaymentService.cs:476,609`, `EmploymentContractAcceptanceService.cs:209`. No ratified claim or amendment governs end-customer consent generally (`ADR-067:21,35`).
- Ratified: yes for the ADRs; WC-230 is the settlement contract.
- CX must preserve: free profiling, contract acceptance, plan act and payment are separate acts; quote expiry and idempotency; amounts and settlement from WBE only; truthful display of contractual options.
- Residual evidence: early/mid/late hire, duplicate payment and expired-quote fixtures; no Web arithmetic (grep gate).

### CA05 Capacity and margin (S13)
- Clauses: ADR-066 Addendum 1; ADR-074 A1 cl.1–4 (`…amendment-1:9-12`); ADR-074 A2 cl.4 and cl.10.
- Ratified: yes. P06 notes `capacity_state.py` is arithmetic; reserve/settle wiring is not proven by P06.
- CX must preserve: UI reads authoritative capacity; exhaustion yields a platform notice and an unblocked essential set (cl.2 and 4).
- Residual evidence: exhausted-capacity fixture with stop/pause/terminate/status still reachable. Wiring proof stays in WC-229/230 qualification (inherited).

### CA06 Custody and continuity (S04, S12)
- Clauses: Art VI `CONSTITUTION.md:251,253` (ledgers not merged; no access without authorisation); C-052 and C-034 (isolation, RATIFIED); C-063 minimisation; ADR-068 A1 cl.13 (`…ADR-068-amendment-1:22`: no cross-customer pooling even anonymised) and review closure (b) (consent epoch).
- Ratified: yes. Code: `TrialHireLinkService.cs`, `HireGoalConfirmationService.cs`.
- CX must preserve: carry only eligible facts with provenance; excluded records stay excluded; physical relationship records are not merged.
- Residual evidence: convert fixture with eligible and excluded records plus cross-tenant refusal (`CustomerDataRequestsController.cs:23,45-47` owner membership).

### CA07 Customer information rights (S12, S13) — partly FOUNDER-RESERVED
- Clauses: Art IX `:329` (portability); Art XI `:473` (no ledger evidence retroactively modified or deleted); ADR-068 A1 cl.1–4 (`:10-13`, ACCEPTED 2026-12-27): text only in erasable payload store, selective erasure keeps proof row with deletion and CE record, whole-relationship erasure and retention purge are distinct and not the selective mechanism, consent marker gates reads, withdrawal stops use at once (wording and timing marked counsel), export includes consent events; C-063, C-078.
- Ratified and active: ADR-068 A1 accepted; but its Art XI basis is "interpretive note (draft I-3)" (`:9`). `WC-231:12,27,67` and `founder-decision-record.csv` WD-05/WD-06 record I-3 as DRAFT, not issued; retention schedule and digest status deferred to counsel. Code: `LearningLedgerOwnerController.cs:31,106` flag `Ledger:OwnerEvidence:Enabled`, default off (no setting found in repo config).
- CX must preserve: export and correction; selective lesson-text erasure only when the flag is on, else a truthful unavailable; never "delete everything" wording; proof rows (numbers) remain and the UI says so; no content digest retained.
- Residual evidence: flag-on/off, erase, export, correction fixtures; cross-tenant refusal. Founder-reserved: any CX presentation of whole-relationship erasure, retention purge or "right to be forgotten" (needs I-3 issued or an Art XI-conformant Founder decision). Consent withdrawal: see exception E4.

### CA08 Channel identity and consent (S14, S13)
- Clauses: ADR-023 (`adr/ADR-023-…`, Accepted v6): Meta-verified phone is identity for C-042 agents; tier table `:236-296` (Tier 2 explicit YES; Tier 3 PIN; Tier 4 portal-only, `:286-289`); C-062 and C-003 (claimed authority in a message is nothing); ADR-067 decision 3 (`consent.optin`, `channel.window`, `quiet_hours` re-run at dispatch; `…ADR-067:46`); ADR-046 (workload identity, ACCEPTED). Code: `CustomerChannelApprovalStepUp.cs:9-30` (five-minute fresh sign-in, portal only); `ConsentLedger.cs:12,31,79-92` (STOP revokes on all channels of a contact); `ChannelWindowCheck.cs:7-15` (24-hour window is rule-set data, template outside window).
- Not ratified: ADR-059 (channel trust boundary), ADR-057 (single workspace), ADR-058, ADR-060 (Google sign-in) are PROPOSED. ADR-023 is written for C-042 agents; its application to owner-side DMA WhatsApp is by code, not by a ratified clause. Opt-in/window/STOP rules govern a business's contacts (ADR-067 `:21`); the Founder-owned rule-set publication is required for them to bind (not verified).
- CX must preserve: phone possession or Flow reply is never sufficient for a Tier 3/4 act; replies bind to exact subject and digest; stale, foreign, revoked-channel and wrong-member handoffs are refused; STOP and withdrawal win over any queued send; no WhatsApp text counts as approval unless it is the Tier 2 explicit confirmation of a named action.
- Residual evidence: replay, stale subject, revoked channel, wrong member, expired handoff fixtures (no live send); confirmation that the published rule set carries the window and quiet hours for the owner channel; Founder acceptance or ruling for ADR-059/ADR-060 reliance (E3).

### CA09 Direct rights and termination (S13)
- Clauses: Art IX `:325` (override at any time without justification), `:333` (know authority level), `:335` (terminate immediately and without restriction); Art XI `:469,477`; C-001 (absolute, unconditional, architecturally guaranteed); ADR-074 A1 cl.2 (`:10`: stop, pause, resume, terminate, approve, reject, status are deterministic and never metered or blocked); ADR-023 `:286-289` (only stop reversal is Tier 4).
- Ratified: yes. Code: `EmploymentRelationshipsController.cs:873` stop (membership role check only), `:921` release, `:819` transitions, `RelationshipEmergencyStopService.cs` (durable latch; propagation may stay pending); WhatsApp text stop at `WhatsAppJourneyService.cs:429`.
- CX must preserve: pause, revoke delegation, emergency stop, termination and release are distinct acts with distinct evidence; stop latch, request and confirmed cessation shown separately; rights reachable with inference off; termination settlement from WBE, no Web arithmetic; no refund or export promise beyond WC-230.
- Residual evidence: inference-disabled fixture, stop/revoke race, retried termination. **Exception E2** governs "strong auth for stop and termination".

### CA10 Truthful presentation (S10, S12)
- Clauses: C-023 (evidence before success); C-049 (honest limitation); ADR-068 A1 cl.10–12 (`:19-21`: corrected figures disclosed with reason; improvement only from later independent outcomes against a comparator; owner-stated counts are `OWNER`/`SAID`, never `OBSERVED`).
- Ratified: yes.
- CX must preserve: proposal, accepted evidence, receipt, observed outcome and attribution are visibly different; missing evidence stays unknown; applied lesson is not a measured improvement.
- Residual evidence: unknown/rejected/corrected fixtures; no fabricated receipt or ROI.

### CA11 Governed media and dynamic UI (S10, S14)
- Clauses: Amendment A-005 (`CONSTITUTION.md:829-851`, creative identity as protected right; profile change needs explicit acknowledgement); ADR-067 decisions 3, 9, 10 (`:46,53-55`: AI label, no real person's face or voice without written revocable consent, assistant disclosure, review replies are proposals; scanner verdict final for media); ADR-069 A1 cl.3 (format validation before provider call); C-062 (model output untrusted).
- Ratified: A-005, ADR-067, ADR-069 A1 yes. **ADR-061 (content-safety scanner) and ADR-070 (voice) are PROPOSED**; decision 9 defaults are "until counsel answers" (FD-19); WD-26 defers vendor, consent and counsel for video/voice/avatar.
- CX must preserve: render only admitted declarations and media; a visible AI label; unknown declaration, unscanned or unreviewed voice, expired asset access fail closed; no real-person likeness without recorded consent.
- Residual evidence: fail-safe fixtures; Founder statement of which media classes are admitted for S14. Do not assume ADR-061 scanner is controlling until accepted.

### CA12 Release and precedence (all)
- Clauses: Art XIV precedence; C-031 (an ADR cannot self-accept); WC-231 `:67` ("I-3 is not effective until the Founder issues it").
- Ratified: see section 3. PIE's CL05 CA12 "remaining controlling authorities" is answered by section 3.
- CX must preserve: UI or prototype never overrides a clause; an unresolved conflict blocks only the affected surface.
- Residual evidence: record the clause list in section 3 against the WC-232 story rows; activation flags verified at consolidated qualification.

## 3. Authority register used (status as read)

- RATIFIED: Constitution Art VI, IX, XI, A-005; claims C-001, C-003, C-023, C-034, C-041, C-048, C-049, C-052, C-062, C-063, C-078, C-079.
- ACCEPTED ADRs: 023 (v6), 044, 046, 066 + Add.1 + Add.2, 067, 068 + A1, 069 + Add.1, 071, 072, 073, 074 + A1 + A2.
- PROPOSED only, not controlling: ADR-057, 058, 059, 060, 061, 070.
- DRAFT, not issued: interpretive note I-3 (Art XI and erasure); Founder-resolution proposals of 2026-12-21 (principle 8, "constitutional accountability" is a draft).
- Founder dispositions (principles, not instruments): WD-05 approved as principle, WD-06 retention deferred to counsel, WD-26 media vendor deferred.
- No counsel position is recorded as accepted for consent wording, withdrawal timing, digest status, retention or likeness/voice.

## 4. Concrete exceptions to carry

- **E1 (CA07, Founder-reserved).** Art XI `:473` is unamended; selective erasure rests on ADR-068 A1 plus an unissued interpretive note. CX may expose the selective lesson-text erasure only as the accepted ADR-068 A1 cl.2 mechanism, flag-gated; it may not present whole-relationship erasure, retention purge or "delete my data" as a customer action. WC-231 also says no new callers of `EraseRelationshipAsync`.
- **E2 (CA09, Founder-reserved).** WC-232 S13 states "strong auth for stop and termination". No ratified clause requires it. C-001 and Art XI `:469` make override absolute and Art IX `:335` makes termination "immediately and without restriction"; ADR-023 `:289` step-up applies to stop **release** only; the current stop route has membership check only. Determination: do not add a step-up gate to emergency stop or termination; keep the existing step-up on release, contract acceptance and payment. A step-up on stop or terminate needs a Founder decision and CE conflict ruling before implementation.
- **E3 (CA08/CA12).** `CustomerChannelApprovalStepUp.cs:12-14` relies on ADR-060 Amendment 1 (fresh Google sign-in by owner) and ADR-060 is PROPOSED. Treat as existing behaviour to preserve, not a basis to extend; ratification status needs Founder confirmation.
- **E4 (CA07/CA06, backbone gap).** ADR-068 A1 cl.3 (withdrawal stops use at once) is accepted, and the store has `RecordLearningConsentAsync` (`LedgerStores.cs:58,364`), but no controller or service caller in `src/business-platform` was found, and consent enforcement defaults off (`LedgerStores.cs:402`). S12/S13 must not render a learning-consent withdraw control until an owner route exists; under D15 step 4 record it as a backbone gap, not a CX build.
- **E5 (CA08/CA11).** ADR-067 `:21,35` records no ratified claim for end-customer consent or its withdrawal; opt-in, 24-hour window, STOP and likeness rules rest on accepted ADR-067 and stricter-default FD-19 pending counsel. CX copy may not state legal consent standards or timings beyond the rule-set data.

## 5. What is not an exception

Consent-before-send, separate approval versus scope, digest-bound acceptance, no inferred approval from text, CE final at execution, delegated autonomy limited to read and propose, rights reachable without a model, and no pooled learning are all covered by ratified text and need preserve-and-test evidence only. No new obligation is created by this determination. This is an analyst desk determination, not a compliance certification, and does not authorise implementation.
