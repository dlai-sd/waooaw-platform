# WC-232 - AI-native customer experience transformation: one relationship across desktop, mobile web and WhatsApp (PROPOSED NUMBER)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010) prepares this contract; the Founder accepts and merges |
| Status | **ADMISSION COMPLETE EXCEPT FINAL VISUAL APPROVAL. PRODUCTIVE IMPLEMENTATION NOT AUTHORISED.** On 29 December 2026 the Founder approved the number, the roadmap deviation, the six-package grouping and the single-branch single-PR strategy, accepted the estimate as indicative only, directed all five office requests to be run, issued seven corrections (CR01 to CR07) and then decided the seven open points (section 5A). Source: Founder commissioning brief of 29 December 2026 (`tests/Inputs/PIE-Commissioning-Brief.md`, sha256 `813e4bcd45a6f7b1d09a38ac4259cf50efb346525c41c4047fc787041d471f12`), preparation assignment only |
| Number | **WC-232 is approved by the Founder (29 December 2026).** It was the next unused number: `SPRINT-REGISTRY.md` ended at WC-231. WC-168 to WC-173 stay reserved |
| Roadmap | Not listed in `ROADMAP.md`. The roadmap deviation is approved in writing by the Founder (29 December 2026, FR-006); `ROADMAP.md` itself is untouched and is not edited by this contract |
| Source package | `tests/Inputs/WAOOAW-CX-PIE-Handover-v1.0.zip` (v0.30 cumulative handover, sha256 `a1ebd51ff5d0e8218df1baf76e4f99b96ed0da4fa18967c5eb020938478a45de`; every delivered file matches its `SHA256SUMS.txt`). The register copies this contract cites are in `validation/evidence/wc232/registers/` |
| Main baseline | `origin/main` `fd68585bba63848e2049d3c3d30b3f37d2a1d253` (PR #769 merged). Branch `ib/232/native-ai-customer-experience` was created from it |
| Delivered upstream | WC-229, WC-230 and WC-231 are merged at that baseline (PR #769). They are upstream references and are not reopened |
| Process control | `validation/process-control.yaml` r025-5bbcd14ee053; all 19 declared source digests matched the worktree at occupation |
| Implementing office | Platform IT Expert, after explicit Founder authorisation in the session that implements |
| Ledger | `work-contracts/WC-232-requirements.yaml` (`WC232-R001` to `WC232-R023`), validated in the Docker runner |

## Outcome

The professional intelligence the platform already delivers becomes reachable through one coherent professional relationship on desktop, mobile web and WhatsApp: familiar at entry, intelligence revealed progressively, a professional workplace and not a chatbot or a conventional SaaS dashboard. DiMaP identity, free profiling, one induction journey whatever the hire timing, the contextual jigsaw and outcomes, a mature composer, creative collaboration, proactive contribution, learning, customer control, and the existing themes and languages are preserved. Desktop and mobile are equally important. The charter objectives G1 to G8 control (acquisition, everyday accessibility, desktop excellence, AI-native collaboration, consistency, retention, trust, engineering economy).

## 1. Executive objective, scope, non-goals, baseline, assumptions, measurable outcomes

**Authorised behaviour (once admitted and authorised):** a customer-facing presentation, projection and channel-adapter layer over the delivered backbone. Sixteen stories (S01 to S16), delivered as six work packages on one branch and in one pull request.

**Owning components (reuse first):** Web (`web/app`, `web/components`, `web/lib`), Business Platform (`src/business-platform`) for minimal compatible projections and the WhatsApp channel adapter, Professional Runtime (`src/professional-runtime`) and the DMA package (`src/digital-marketing-agent`) as read-only sources of declarations and standing turns.

**Non-goals (D15, brief section 5):** no seventh core; no rebuild of the reasoning engine; no DMA-specific intelligence in common UI; no database or relationship-id consolidation; no commercial calculation in Web; no bypass of approvals, consent or Constitutional Engine decisions; no scope expansion; no customer outreach, paid calls, deployment or live marketing; no native app stack (D01); no per-story, stacked or partial pull request; no productive implementation before the Founder's explicit approval.

**Source baseline and differences found at preparation.** Current HEAD equals the pinned research baseline, so there is no code drift. The WC-229 to WC-231 delivery is in the baseline. Differences recorded (not a speculative rewrite):

| # | Difference | Effect |
|---|---|---|
| 1 | The handover names `src/professional-runtime/goal_outputs.py` (API06). The file is `src/digital-marketing-agent/digital_marketing/goal_outputs.py` | Path correction in S02/S08; the declaration source stays in the DMA package, read through the existing declaration route, never imported into common UI |
| 2 | S05 ingress gap **confirmed at HEAD**: `ChannelNeutralConversationController.SubmitContributionAsync` forwards `ContextHint.ContextKey ?? "CONVERSATION"` as the skill id; `ConversationService` (lines 1023 to 1055) requires an accepted trial skill, a CE decision and a mandate resolved from that exact skill id; `OperationalMandateResolver` (lines 445 to 500) requires an ACCEPTED relationship skill, an unsuperseded runtime binding for the same skill id, a matching version, APPLICABLE applicability, GRANTED or CONSTRAINED authority and a goal. No skill with id `CONVERSATION` exists in the binding model | The neutral route is **not yet** an admitted intent-first ingress, but **EA-1 (section 5) establishes that an admitted server-side entry already exists**: `ConversationService.ResolveChannelSkillAsync` (WC213-R060, ADR-070) derives the skill id from the relationship's own accepted, ready skills, and WhatsApp already enters through it. The defect is one ingress-parity line in the neutral controller (it forwards a presentation context key as a skill id). Ruling: admissible minimal integration (no Founder decision) subject to gates G1 and G2 at the positive fixture. The legacy route (`web/app/api/conversations/[relationshipId]/route.ts`, `requiredString(body, 'skillId')`) stays only as a safety and migration mechanism until parity and never satisfies S05 (CR03) |
| 3 | API register row API14 lists identity settings, appearance and workspace layout. They exist at HEAD as `web/app/api/identity/{settings,appearance,workspace-layout}/route.ts` and `PortalAppearanceController.cs` | Confirmed reuse; schemas are recorded at admission |
| 4 | All 13 other register anchors exist at HEAD (route families and files listed in section 3) | Existence only; method, schema and version still need generated-contract capture at admission |

**Assumptions:** the Demo activation state of WC-229 to WC-231 is Founder-reported and unverified; flags default off; synthetic fixtures only; Docker only; mandatory CI and the pre-push hook are never bypassed.

**Measurable outcomes (thresholds accepted by the Founder, 29 December 2026):** at most 2 taps from any screen to the professional; a straightforward review with a 30-second median and a 60-second 90th percentile; no unnecessary re-asking across channels (same facts, progress and profile after a channel switch); zero forced skill or model selection in the target journey; no loss of a direct right (stop, delegation, billing, data) when inference is unavailable; WCAG 2.2 Level AA for the applicable Web experience; the "three environments" of CSA-A10-01 are desktop web, mobile web and WhatsApp; all active assertions carry a recorded result, none silently skipped. 80 percent free-profile comfort is a future customer validation metric and not an implementation blocker. Package suitability and induction continuity are mandatory product objectives: a truthful "unknown" state is a safeguard while a figure is unavailable, never a substitute for delivering the requirement.

## 2. Strategic implementation plan

### Work packages (grouping keeps every story and obligation)

| Package | Stories | Shared economy | Depends on |
|---|---|---|---|
| WP1 Shell, renderer, rights, accessibility | S01, S02, S13, S15 | One shell, one profession-neutral declaration renderer, one rights surface, one token, locale and RTL layer used by every later package; the rights and accessibility fixtures are written once | Admission only |
| WP3 Interaction and channels | S05, S06, S14 | One composer and timeline contract used by web and WhatsApp; one subject, version and idempotency envelope; one channel renderer | WP1; S05 blocked on EA01 |
| WP2 Acquisition and profiling | S03, S04, S07, S08 | One induction journey, one lineage projection, one profile and package-fit renderer, one jigsaw state model | WP1; S07 contextual selection after S05 |
| WP4 Creative work and approvals | S09, S10 | One artifact and version view, one calendar projection, one approval and scope receipt component | WP1 |
| WP5 Proactive contribution and learning | S11, S12 | One event-to-notification projection and one learning projection (applied lesson versus measured improvement) | WP1 |
| WP6 Parity and retirement | S16 | One parity matrix and one retirement checklist | All |

Order inside the single branch: WP1, then WP3 (composer, channels; S05 behind a flagged adapter) in parallel with WP2 (S03, S04, S08), then S07 contextual selection after S05, then WP4 and WP5, then WP6. S13 and S15 are present from the first commit of WP1; no later package may ship without their fixtures passing.

### Reuse, common components, contracts, fixtures, migration, testing economies
1. **One declaration renderer** (S02) feeds S07, S08, S09, S11 and S12, so each story supplies data and no story builds its own surface.
2. **One interaction envelope** (message id, subject id, subject version, context version, Idempotency-Key, locale) shared by web, voice and WhatsApp; this is what `ChannelNeutralConversationController` already requires.
3. **One fixture set** of synthetic owners (unhired, hired before induction, during, after; stopped; revoked; foreign; stale) serves all 16 stories; the 15 decision and 10 journey assertions reuse the same journeys.
4. **One design-system layer** (existing semantic tokens, skins, themes, locales, RTL) is verified once per package, not per story.
5. **No new store, service or core.** Migration is route, component and preference migration only, additive and flagged.
6. **One consolidated Docker run** replaces 16 story-level runs (section 7).

### Effort, elapsed time and cost (planning estimates, ±30% uncertainty, not measured velocity)
Unit: one Platform IT Expert engineering day (a focused working session). Basis: story size from the 547 assertions (388 proposed executable, 81 design evidence, 78 process evidence), reuse of delivered components, and no calibration against WC-229 to WC-231 actuals (not measured here; calibrate at admission).

| Item | Grouped P50 (range) | Main uncertainty |
|---|---|---|
| WP1 shell, renderer, rights, accessibility | 10 (8 to 13) | Final high-fidelity design choice |
| WP3 interaction and channels | 11 (8 to 16) | S05 outcome (2 to 6 days of the range), WhatsApp media and Flow support |
| WP2 acquisition and profiling | 11 (9 to 14) | Lineage projection gaps (API05) |
| WP4 creative and approvals | 6 (5 to 8) | Asset access, scope receipts |
| WP5 proactive and learning | 6 (5 to 8) | Event-to-notification delivery path |
| WP6 parity and retirement | 2 (2 to 3) | Parity proof |
| Integrated qualification, defect batches, evidence | 8 (6 to 10) | Baseline failures |
| Admission closure, PR, CI repair | 4 (3 to 5) | CI re-runs |
| **Total** | **58 (46 to 77)** | |

**Calibration (CR06; indicative, not a delivery commitment).** The only comparable delivered programme is WC-229/230/231: PR #769 carried 544 files, about 48,800 added lines and about 58 commits between 27 December 2026 11:43 UTC (implementation authorisation effective) and 28 December 23:54 IST (merge), roughly 36 hours of agent-led elapsed time, with the earlier preparation PR #768 before it. So the 58 "engineering days" are human-equivalent effort and overstate agent elapsed time. WC-232 is more UI-heavy: manual accessibility checks, visual iteration, WhatsApp channel checks and Founder gates do not compress the same way, and n=1 is a weak basis. Revised indicative elapsed time after implementation authorisation: about 2 to 4 weeks (implementation, one consolidated Docker qualification, defect batches, CI and review), plus the time the admission gates take. The 12-week figure in the first draft is withdrawn. The 25 to 40 percent grouping benefit stays directional, not measured. No separate investigation is made.

Earlier elapsed statement (superseded by the calibration above): about 12 weeks in one sequential stream, including Founder reviews at the gates. External cost: none (no paid inference, messaging, deployment or provider call). Internal cost: model usage proportional to effort, Docker and CI minutes for one integrated candidate plus an expected 3 to 5 batched re-runs.

**Against ungrouped execution (qualitative, with an indicative figure):** 16 separate stories would each rebuild shell wiring, fixtures and a Docker cycle, and would collide on shared files (`NativeWorkspace.tsx`, the conversation route, the renderer). Indicative extra effort is 25 to 40 percent (about 15 to 25 days) from duplicated fixtures, 16 qualification cycles and rebase conflicts, plus higher risk of inconsistent behaviour across stories. Grouping saves cost only where it removes duplication; no acceptance row, safeguard or review is dropped to save it.

## 3. Story specification

Legend: **REUSE** (existing contract consumed as is), **ADAPT** (Web presentation of an existing contract), **MINIMAL** (smallest backward-compatible projection or adapter, needs EA admission), **BLOCKED** (genuine gap, no work until decided). Identity for every customer route is the existing customer identity route with membership (`[CustomerIdentityRoute(requiresMembership: true)]`); tenant and relationship scoping stay server-side. Schema versions below are recorded from the generated OpenAPI and source at admission (R017); "(V)" marks a verified route that exists at HEAD, but whose schema version still needs capture.

| Story | Parents (assertions) | Deliverables and source paths | Authoritative contract (method, path) | Identity, state, errors, concurrency | Class | Depends on | Fixtures and evidence |
|---|---|---|---|---|---|---|---|
| S01 Unified relationship shell and adaptive panel (R001) | M01, BP03, BP09, P08, D09, AR-01, CSA-A10 (47) | `web/components/native-conversation/NativeWorkspace.tsx`, dock, `web/app/api/identity/workspace-layout/route.ts`; shell, contextual panel, direct-rights dock | GET/PUT workspace layout (V); relationship workspace outputs `GET /api/relationships/{id}/workspace/outputs` (V) | Customer membership; layout is a preference (last-write with version); never gates a right | ADAPT | WP1 start | A, B, C comparative specimens; shell fixtures; design evidence |
| S02 Declaration renderer and DiMaP identity (R002) | D13, P03-A03, CSA-A08 (7) | `NativeWorkspace.tsx`, `ProfilePanel.tsx`; declarations from `src/digital-marketing-agent/digital_marketing/goal_outputs.py` via the existing outputs route | `GET /api/relationships/{id}/workspace/outputs` (V) | Read only; unknown declaration types render a truthful "not available" block | ADAPT | S01, API06 | Declaration fixtures for two professions (no DMA-only logic in common UI) |
| S03 Discovery and free profiling entry (R003) | M02-A01, M03-A01, P02-A01, J01 (11) | `web/app/api/acquisition/{continue,events,queue}` and acquisition components | Existing acquisition continue and events routes (V) | Visitor then owner; admission and offerability are server results; resume by existing token | REUSE | S01 | Free entry without payment; negative: closed admission |
| S04 Hire before, during, after with continuity (R004) | D03, D06, J03, J04, R01, M02-A05/A06, M03-A09/A10, P02-A02/A03/A06, AR-02/03 (50) | `src/business-platform/Services/TrialEndHire/TrialHireLinkService.cs`, `HireGoalConfirmationService.cs`; `web/app/api/acquisition/{hire-preview,hire-checkout}`, `relationships/{id}/hire-plan`, `hire-start`, `trial-status` | Existing quote, checkout and hire-plan confirm routes (V) | Quote expiry, idempotency, explicit contract acceptance, payment reconciliation, separate plan act; never a blanket carry-over | REUSE, then a MINIMAL read-only BP projection over the existing link for PUZZLE, PROFILE and timeline continuity (mandatory; "unknown" is interim only, never PASS) | S03; API05 verification | Hire early, mid, late, duplicate payment, expired quote; custody preserved |
| S05 Intent-first contribution (R005) | R01-I01 to I06, R03, J05, M02-A10, M04-A01 (22) | Composer path; `web/app/api/conversations/[relationshipId]/route.ts` and `/stream` (legacy, kept); `ChannelNeutralConversationController.cs` `POST .../conversation/contributions` | Neutral contributions route requires UUID `Idempotency-Key`, `ContextVersion`, `ContributionKind` TEXT or REVIEWED_VOICE; stale context returns `CONVERSATION_CONTEXT_STALE`; stopped returns 423 `CONVERSATION_STOPPED` | S05 submits natural owner text and an optional versioned subject reference through the existing neutral contributions route; the BP resolves the skill id server-side through `ConversationService.ResolveChannelSkillAsync` (as WhatsApp does), `ContextHint.ContextKey` is a hint used only if it is a member of that server-derived set and never defaults to `CONVERSATION`; on `CONVERSATION_SKILL_SELECTION_REQUIRED` one business-language clarification (the legacy composer is a safety path only, not S05 satisfaction) | CE decision, then exact admitted mandate (unchanged), then BP reservation, then PR planner turn | **MINIMAL** (EA-1 Option A, one BP controller line; flagged; rollback is a revert plus Founder switch `dma_conversation_layer_enabled`) | EA-1 gates G1 (non-anchor intent reaches the real loop with sound authority; otherwise Founder D15 Option B) and G2 (loop on, else existing `SELECTION_REQUIRED`) | Positive multi-capability fixture with zero forced selection and a real planner turn; negatives: no binding, held, stop, stale, duplicate, foreign context key, unpublished layers, no reservation; `CONVERSATION` never reaches the resolver |
| S06 Mature composer (R006) | D12, COMP, M02-A09, P05-A03/A04, CSA-A09 (31) | Existing composer and dock; `web/app/api/voice/[relationshipId]/route.ts` | Reviewed voice route (V); attachment types only where admitted | Send CTA, keyboard submit, microphone, attachments only when admitted; draft survives context change; recovery after failure | ADAPT; MINIMAL for attachment ingestion if absent | S05 for the intent path; legacy path until then | Composer matrix (CTA, keyboard, voice, attachment, retry); unavailable affordances truthful |
| S07 Fact-driven jigsaw (R007) | D04, D07, D08, J02, R04, BP05, M02-A02 to A04, AR-04/05 (37) | `web/components/native-conversation/PuzzleBoard.tsx`, `PuzzleSvg.tsx`, `motion.ts` | Pointed-tile context via existing contexts route `GET .../conversation/contexts` (V) | Exact tile selection; accepted contribution animates once; clarification never completes; reduced-motion equivalent; D08 geometry deferred | ADAPT; contextual selection after S05 | S02, S05 | Tile states; one-shot celebration; reduced motion |
| S08 Profile and package fit (R008) | D05, R02, M03-A02 to A08, P02-A04/A05, M02-A11 (34) | `web/components/native-conversation/ProfilePanel.tsx`; legacy `web/lib/workbench/maturity.ts` retired from authority | `GET .../conversation/profile` and `POST .../conversation/profile/corrections` (V); `hire-preview` | Authoritative, evidence-backed profile only; negative facts never inflate maturity; no frontend scoring | ADAPT, with a MINIMAL read-only comparison of fit against current entitlement from existing producers (mandatory; no Web scoring; "unknown" is interim only) | S07, API06 | Negative-fact fixture; early-hire upgrade justified or validated; no proactive downgrade |
| S09 Campaign brief, calendar, media (R009) | BP04, M04-A02 to A05, A13, P03-A02 (27) | `web/components/operation/CalendarBlock.tsx`; `CALENDAR_POST_DRAFT.schema.json`; `relationships/{id}/real-work`, `operation/[[...path]]` | Real-work and operation proxy routes (V) | Hint is not a slot; non-content activities shown truthfully; media provenance and access checked | ADAPT; MINIMAL for asset access if absent | S02 | Calendar fixtures; media access denied and allowed |
| S10 Versioned feedback, approval, scope, receipts (R010) | J06, R06, M04-A06 to A10, A14, M03-A12, P03-A01, AR-06 (31) | `web/components/workbench/RealWorkPanel.tsx`, `MonitorPanel.tsx` | Real-work version and scope acts; distinct digest-bound acceptance and scope proxy commands | A revision invalidates a stale approval; no execution without exact scope; receipts bound to digest | ADAPT | S09 | Revision, stale approval, scope refusal, receipt binding |
| S11 Meaningful proactive contribution (R011) | J07, R07, M05-A01 to A05, A13, P04-A01, AR-07 (26) | `src/professional-runtime/standing_event_turns.py` outcomes as read; `WorkbenchProjectionService.cs` | Existing workbench projection routes (V) | Mandate, reserve, event-to-notification, revoke fence; deduplicated; nothing when nothing is meaningful | REUSE; MINIMAL for customer delivery if event-to-notification path absent | S02 | Grounded proposal; revoke fences pending; dedupe |
| S12 Evidence-based contribution and learning (R012) | J08, R08, M05-A06 to A10, A14, P04-A02/A03, AR-08 (31) | `LearningLedgerOwnerController.cs`; `web/app/api/relationships/{id}/learning-corrections` | `GET .../learning-ledger/export`, `GET .../learning-ledger/corrections`, `POST .../learning-ledger/lessons/{lessonId}/erasure` (V), flag `Ledger:OwnerEvidence:Enabled` | Correction visible; applied lesson distinguished from measured improvement; erase and export; flag off means truthful unavailable | REUSE | S11 | Correction, erase, export, flag-off fixtures |
| S13 Direct rights (R013) | J09, P06, CSA-A01 to A06, M05-A12 (46) | `web/app/api/relationships/{id}/delegated-autonomy`, `web/app/api/emergency-stop`, `customer-data-requests`, billing routes | Existing delegated-autonomy, emergency-stop, billing, data-rights routes (V); `POST .../conversation/data-rights` (V) | Directly reachable without inference (ADR-074 A1 cl.2: the essential set is never metered or blocked); the existing step-up for stop release and channel approval is preserved as is and **no new strong-authentication step is added to stop or termination** (CA-1 E2: not ratified, Founder decision needed to add); capacity and termination from WBE, never computed in Web; no consent-withdraw control is shown (CA-1 E4: no owner route yet); the UI promises no refund beyond the server result, and the isolated qualification environment runs the existing WC-230 lifecycle with its flag on for that run only (decision 6) | REUSE | S01 (first slice) | Denied membership, expired consent, stop and revoke race, existing step-up preserved |
| S14 Governed WhatsApp context, media, handoff (R014) | M06-A01 to A16, P05-A01/A02/A05/A07, J10, R05, AR-09, D07 (73) | `WhatsAppJourneyService.cs`, `WhatsAppCloudProviderAdapter.cs`, `ChannelContinuityService.cs`, `Workbench/ExperienceWhatsAppRenderer.cs`; conversation `handoffs`, `messages/{id}/states` | `POST .../conversation/handoffs`, `.../handoffs/{id}/activate`, `.../revert`, `GET .../messages/{id}/states` (V) | Exact subject binding, stale or foreign target refused, outbox and callback proof; professional media, list and Flow only where admitted | REUSE then MINIMAL channel adapter | S05, S07 | Select tile, reply, reopen on web; stale and foreign; no live message |
| S15 Responsive, token-based, multilingual, accessible (R015) | M07-A01 to A16, D02, R09, M02-A08, M03-A13, M04-A12, P05-A06, AR-10 (74) | Existing tokens, skins, themes, `web/app/api/identity/{settings,appearance}` | Identity settings and appearance routes (V), `PortalAppearanceController.cs` | Locale propagation to the neutral route (currently `und` for text); RTL; mobile keyboard; reduced motion | ADAPT | All, from first slice | WCAG 2.2 AA manual checks; four language layers; RTL |
| S16 Parity and retirement (R016) | CSA-A07, AR-11 (7) | Legacy paths after parity | n/a | Retirement only after parity proof; safeguards and historical data never deleted | ADAPT | S01 to S15 | Parity matrix J01 to J10 |

For every story the deliverable also includes its tests, migration and rollback entry, and its evidence row; the 604 active assertion rows are bound in `validation/evidence/wc232/registers/controlling-acceptance-register.csv`.

## Canonical Requirement Index

| Requirement | Statement |
|---|---|
| WC232-R001 | S01 unified relationship shell and adaptive contextual panel, direct-rights dock preserved |
| WC232-R002 | S02 profession-neutral declaration renderer and DiMaP presentation identity |
| WC232-R003 | S03 discovery and free profiling entry with no payment |
| WC232-R004 | S04 hire before, during or after induction, one induction, custody-safe continuity |
| WC232-R005 | S05 intent-first contribution through the admitted server-side channel skill resolution only (EA-1 Option A); the UI never names or invents a skill; the legacy route is a safety and migration path and never satisfies S05; intent-first is claimed only where the loop turn runs (G1, G2) |
| WC232-R006 | S06 mature composer, voice and attachments where admitted, recovery, truthful unavailability |
| WC232-R007 | S07 fact-driven jigsaw, accessible motion, exact tile selection |
| WC232-R008 | S08 authoritative profile and package-fit presentation, goals and direction, no frontend scoring |
| WC232-R009 | S09 campaign brief, calendar and media presentation |
| WC232-R010 | S10 versioned feedback, approval, scope and receipts |
| WC232-R011 | S11 meaningful, deduplicated proactive contribution, revoke fence honoured |
| WC232-R012 | S12 evidence-based contribution, learning, correction, export and erasure |
| WC232-R013 | S13 direct authority, commercial and data rights, independent of AI, from the first slice |
| WC232-R014 | S14 governed WhatsApp context, media and handoff with exact subject binding |
| WC232-R015 | S15 responsive, token-based, multilingual, accessible experience, from the first slice |
| WC232-R016 | S16 retire redundant UI paths only after parity |
| WC232-R017 | Baseline currency and exact contract capture (method, path, schema, version, identity, authority, idempotency, state, error, fixture) per affected slice before its code |
| WC232-R018 | Admission gates closed with named owners and evidence: design ratification, EA01 ingress, CSA semantic coverage, CBA commercial truth, CA authority |
| WC232-R019 | Coverage integrity: 15 decisions, 10 journeys, 172 parents, 547 original assertions (604 active after CSA repair), 42 findings all retained with original IDs and each bound to a story, package, evidence class and result |
| WC232-R020 | One branch, one pull request, logical commits and checkpoints; no per-story, stacked or partial pull request |
| WC232-R021 | Consolidated Docker qualification after all authorised stories, with baseline, candidate SHA, image digests, commands and results recorded; no fabricated pass |
| WC232-R022 | Additive flagged delivery, migration and rollback; legacy path and historical data preserved |
| WC232-R023 | Scope, spend and truthfulness guard: D15 reuse, minimal extension, no paid call, deployment or outreach, unavailable capability shown as unavailable |

## 4. Coverage matrix

Totals reconcile to the handover: 15 decisions (D01 to D15), 10 journeys (J01 to J10), 172 parents, 547 original assertions, 42 findings. **One controlling acceptance register** now governs: `registers/controlling-acceptance-register.csv` (620 rows: 547 original IDs retained, of which 16 compound rows are `SUPERSEDED_BY_CHILDREN`; 32 atomic children; 41 added rows; **604 ACTIVE rows**). It supersedes the proposed classes in `assertion-binding.csv` and the handover's CL05 file as the register of record; both stay as evidence of origin. All results are NOT RUN; none is claimed otherwise.

| Dimension | Count | Binding |
|---|---|---|
| Parents | 172 (every parent has at least one assertion) | `registers/CL01-parent-register.csv`, original IDs retained |
| Active assertions | 604 (547 − 16 compound + 32 children + 41 added) | `registers/controlling-acceptance-register.csv` (story, work package, lane, confirmed evidence class, rewrite flag, result) |
| The 41 added rows | 41 | Founder condition (29 December 2026): all derive from existing approved scope. Each cites an existing source obligation: M02 to M07 specifications, the blueprint, the composer standard MUSTs, charter section 11 and section 5, P09-A016/CA11 and finding CBA07. Rows to note: ADD-19 (a SHOULD in M05), ADD-28 (conditional on WhatsApp Flow being admitted), ADD-34 and ADD-35 (charter measures, process evidence), ADD-41 (CBA07: free-profiling cost is read from existing cost events and recorded for review; no new instrumentation or policy) |
| Assertions with an overlay anchor | 492 originals | Group anchors, **not** exact contracts: exact binding is captured per slice at admission (R017) |
| Decision-level assertions | 55 originals (D01 to D15) | Bound by decision trace to one exact story and the realising rows; D08 to D11, D14 and D15 close on decision or gate records |
| Confirmed evidence class (active) | 550 executable, 13 design evidence, 41 process evidence | Design and process rows are met by recorded review and register evidence, never by a fake executable test |
| Ambiguous rows | 45 flagged `REWRITE_PENDING` | PIE rewrites wording without changing the obligation at implementation start, recorded in the register; no further institutional review |
| Findings | 42: 29 PARTIAL, 7 QUALIFICATION_PENDING, 6 REPAIRED | `registers/CL05-finding-gates.csv`; owners in section 5 |

**Semantic review and decomposition.** The 172 and 547 counts are a baseline, not proof of exhaustive coverage. CSA establishes semantic completeness and atomic acceptance by actually reading each assertion against its source obligation (request CSA-1, CR04); meaning, coverage and independently observable obligations decide, not assertion length or punctuation. Any assertion split keeps its original ID with a `-a`, `-b` suffix and an explanation. Execution is de-duplicated (one run per fixture, shared across stories); obligations are not.

**Decision coverage (D01 to D15)**

| Decision | Story or package | Evidence class |
|---|---|---|
| D01 one relationship, three channels, no native stack | S01, S14, S15 | Executable and process |
| D02 tokens, skins, themes, languages | S15 | Executable |
| D03 free profiling, one induction | S03, S04 | Executable |
| D04, D05 profiling goals; package recommendation | S07, S08, S13 | Executable |
| D06 welcome | S04 | Executable and design |
| D07 jigsaw | S07, S14 | Executable and design |
| D08 geometry deferred | S07 | Design |
| D09 adaptive workspace, working design | S01 | Design (Founder selection) |
| D10, D11 slices and review | all | Process |
| D12 composer | S06 | Executable |
| D13 DiMaP identity | S02 | Executable |
| D14 specimens illustrative | all | Process (requirements classified binding or example at admission) |
| D15 scope protection | all | Process and regression guard |

**Journey coverage (J01 to J10).** J01 to S03; J02 to S07 and S05; J03 and J04 to S04; J05 to S05, S06, S09; J06 to S09, S10; J07 to S11; J08 to S12; J09 to S13; J10 to S14. Every journey is exercised once in the consolidated run on web and, where the journey is channel-facing, on WhatsApp through the synthetic provider only.

## 5. Admission plan

No code starts until the gate for the affected slice is closed. A genuine core gap is separated from missing evidence: only S05 is a confirmed gap (difference 2); every other open item is missing evidence to collect.

| Gate | Owner | Evidence to close | Blocks | Stage |
|---|---|---|---|---|
| Design ratification (D09) | Design owner prepares, Founder decides | **Founder direction: B+C convergence** (conversation-led mobile, adaptive desktop, one architecture); specimens A, B, C delivered; final visual approval outstanding | S01 layout, S07 visuals (not rights or tokens) | Before WP1 layout code |
| EA-1 ingress (determined) | Enterprise Architect | **Determined (`offices/EA-1-determination.md`):** an admitted entry exists; Option A minimal integration; gates G1 and G2 verified at the positive fixture; Founder decision only if G1 fails or a classifier or conversation-scoped mandate is wanted | S05, contextual S07, neutral S14 | Closed for admission; G1/G2 proven at qualification |
| Exact contract capture (API01 to API14) | PIE with EA | Method, path, schema, version, identity, authority, idempotency, state, errors, fixtures per row (R017); missing fields are discovery blockers, not licence to invent | Each slice | Before its code |
| CSA semantic review | Chief Solution Architect | **Determined (`offices/CSA-1-determination.md`, `CSA-1-assertion-review.csv`):** all 547 assertions and 172 parents read by meaning; baseline conditionally acceptable after repair: 449 atomic, 37 omission-linked, 45 ambiguous (rewrite), 16 compound replaced by 32 atomic children, 41 added rows in scope; 129 evidence classes corrected; target register 604 atomic rows; 55 decision rows bound by decision trace to one exact story. The CSV supersedes the proposed classes in `assertion-binding.csv` | R019 | Repairs applied at implementation start; CSA re-reviews the 45 ambiguous rewrites |
| CBA commercial truth | Chief Business Architect | **Determined (`offices/CBA-1-determination.md`):** conditional endorsement; every figure has a server-side producer; Web computes none. Package fit against current WC-229 entitlement and PUZZLE/PROFILE/draft carry-over on early hire have no traced producer and render "unknown". Termination refund is not promised while `WC230_LIFECYCLE_CONFORMANCE` is off. CBA01 to CBA09 none closed (4 partial, 5 need evidence) | S04, S08, S13 | Evidence collected per slice |
| CA authority | Constitutional Analyst | **Determined (`offices/CA-1-determination.md`):** 8 controls preserve-and-test, 2 need evidence, 2 partly Founder-reserved. CX may offer only flag-gated selective lesson-text erasure; no ratified clause requires strong auth for stop and termination (not added); no consent-withdraw control until an owner route exists; end-customer consent copy must not state legal standards beyond the rule-set data; ADR-057 to 061 and 070 are not controlling | S04, S10, S12, S13, S14 | Preserve-and-test at qualification |
| WhatsApp provider facts | PIE with Founder | Current Meta fees, webhook reachability, Flow and media support; no live message | Professional media in S14 | Before media code |

**Findings by gate owner (42):** PIE contract verification with the relevant reviewer 22; CSA and qualification 13; design owner with Founder selection 3; CSA semantic review 2; CA authority verification 1; PIE route verification with EA 1. None is waived. CSA-1 maps all 42 to a story and a closure criterion; CBA06 (retention) cannot close inside WC-232, CSA06 is a scheduling check, CSA07 and EA10 close only at exact contract binding, and CBA07's criterion is corrected by added row ADD-41.

### Office determinations (run in this session on the Founder's direction; each file is evidence, not a sign-off by the institution)

| ID | Office | Outcome in one line | Record |
|---|---|---|---|
| EA-1 | Enterprise Architect | Admitted entry exists (`ResolveChannelSkillAsync`); Option A one-line neutral-route integration; no Founder decision unless G1 fails. API05: adapt with a read-only BP projection only if the field gap is evidenced; API07: artifacts reuse, asset bytes blocked ("preview unavailable") | `validation/evidence/wc232/offices/EA-1-determination.md` |
| CSA-1 | Chief Solution Architect | Not yet atomic; repairs defined (604 rows), classes corrected (501 executable, 36 process, 10 design on the original 547) | `.../CSA-1-determination.md`, `CSA-1-assertion-review.csv` |
| CBA-1 | Chief Business Architect | Commercial truth is server-side; two figures unknown; thresholds proposed for approval | `.../CBA-1-determination.md` |
| CA-1 | Constitutional Analyst | No control is satisfied outright; five concrete exceptions E1 to E5, two reserved to the Founder | `.../CA-1-determination.md` |
| DS-1 | Design owner | Three comparable specimens A, B, C on one engine and fixtures, 222 of 222 scripted checks pass in headless Chromium at 1440 and 390; B 60.0, C 51.4, A 48.4 over 73 of 100 scored weight; recommend not ratifying C yet | `validation/evidence/wc232/design/` |

## 5A. Founder decisions of 29 December 2026 (second round) and their reconciliation

| # | Decision | Reconciled as |
|---|---|---|
| 1 | EA-1 accepted: minimal integration through the existing `ResolveChannelSkillAsync` | S05 and R005 as in section 3. The backbone is preserved. Actual multi-capability professional reasoning is demonstrated during consolidated qualification (the positive fixture, with a real planner turn, no fallback). Only a demonstrated fundamental limitation (G1 or G2 failing in a way that needs a mandate, lineage, reasoning or policy change) is escalated |
| 2 | CSA-1 accepted: 604-assertion baseline, provided all 41 omissions derive from existing approved scope | Verified against each row's cited source (section 4); one controlling register; the 16 stories and 23 requirements are unchanged |
| 3 | Design direction **B+C convergence**: a conversation-led mobile experience and an adaptive desktop professional workplace sharing one architecture, relationship, intelligence and contextual outcomes | Recorded as the Founder's preferred direction, not yet final approval. The existing specimens are presented for visual approval (below); no further design exploration. S01 and S15 implement one shared shell and renderer with two presentations (mobile conversation-led, desktop adaptive), never two products |
| 4 | Thresholds: 2 taps, 30-second median review, 60-second 90th percentile, no unnecessary re-asking across channels; 80 percent free-profile comfort is a future validation metric | In section 1 and the ledger; the 80 percent figure is not a blocker |
| 5 | No constitutional amendment and no new strong-authentication requirement for stop and termination through WC-232; preserve existing rights and controls; give the precise disposition of selective erasure and consent withdrawal | See "Rights disposition" below |
| 6 | Use the existing WC-230 lifecycle capability in the isolated qualification environment where authorised; no production flag change, no new refund policy, no GST interpretation, no UI-side commercial calculation | The Docker qualification environment sets `WC230_LIFECYCLE_CONFORMANCE` on for its own run only; no production or shared-environment flag is touched; the UI renders server figures and promises no refund beyond the server result |
| 7 | "Three environments" means desktop web, mobile web and WhatsApp; WCAG 2.2 Level AA is the target for the applicable Web experience | Section 1; CSA-A10-01 reads accordingly |

**Rights disposition (no right weakened, no new authority).**

| Control | Disposition in WC-232 |
|---|---|
| Selective erasure of a learning lesson | Exposed exactly as the existing route `POST .../learning-ledger/lessons/{lessonId}/erasure` behaves, behind the existing flag `Ledger:OwnerEvidence:Enabled`. Flag off: the screen says plainly it is not available in this environment and points to the existing data-request path. No claim of whole-relationship deletion. WC-232 does not issue the interpretive note I-3 and does not amend Article XI |
| Whole-relationship erasure and data requests | Existing `customer-data-requests` and `conversation/data-rights` paths stay directly reachable without inference, unchanged |
| Consent withdrawal | The existing store holds the withdrawal state (ADR-068 A1 clause 3) but no owner route exists. WC-232 shows no withdraw control, hides no existing control, and records the missing owner route as a pre-existing backbone gap outside this contract. Any new route is a separate Founder decision. Existing rights are not reduced by its absence |
| Stop, delegation, termination | Existing controls and existing step-up are preserved as they are; none is added |

**Package suitability and induction continuity (mandatory, not satisfied by "unknown").** Both are PASS requirements (R004, R008). Path: first demonstrate consumption of the existing producers (the recommendation producer `build_recommendation` for fit words, reasons and pick; `TrialHireLinkService` and `HireGoalConfirmationService` for carry-over by reference; the existing quote, entitlement and capacity reads). Where a customer-visible piece has no read path (the trial-hire link projection, the comparison of fit against current entitlement), the smallest read-only, backward-compatible BP projection over the existing records is admitted under D15 step 3, with no new table, no copy and no scoring in Web. "Unknown" is shown only while a figure is genuinely unavailable and never counts as PASS. If the exact contract capture shows the requirement cannot be met without a core, storage, lineage, reasoning or commercial change, that is a demonstrated fundamental limitation and is escalated to the Founder, not silently narrowed.

**Design for visual approval.** Open `validation/evidence/wc232/design/index.html` (specimens A, B and C on one engine, at 1440 and 390 wide). Screenshots: `design/screenshots/B-mobile-*.png` for the conversation-led mobile direction and `design/screenshots/C-desktop-*.png` for the adaptive desktop workplace (each in employed-today, profiling-jigsaw, creative-review, rights and Urdu RTL light). The scored matrix is `design/scored-matrix.md` (B 60.0, C 51.4, A 48.4 over 73 of 100 scored weight). They are illustrative (D14); the convergence is implemented from the shared fixtures and tokens, not copied pixel for pixel.

**Founder decisions of 30 December 2026 (recorded verbatim in intent).**

| Item | Decision and how it is applied |
|---|---|
| S05 multi-capability authority | A narrowly scoped correction inside WC-232 so every capability the planner selects operates within the applicable granted authority. It is not an approval of a new per-skill mandate architecture. First reuse or minimally extend the existing mandate, capability admission, constitutional authority and runtime enforcement; keep the planner's dynamic selection and coordination of capabilities; no rigid workflows, no customer skill selection, no duplicated authority model, no lineage change. Evidence required: positive multi-capability reasoning and negative authority enforcement including refusal of an unauthorised operation. Escalate only a fundamental authority-model redesign or constitutional amendment. Disposition and evidence: `validation/evidence/wc232/capture/gap-handoff-s05.md` |
| S06 attachments | **Explicit scope exception, approved by the Founder:** attachment ingestion is deferred to a separate future backbone work contract. Reason: no upload route, document or image quarantine, owner-file custody, consent policy or server list of admitted types exists; only voice audio is governed. WC-232 builds no attachment storage, ingestion or custody. Deferred acceptance obligations (not PASS, recorded as `DEFERRED_FOUNDER_EXCEPTION` in the controlling register): **D12-04** (supported attachments) and **COMP-07** (supported attachments have an affordance). All other S06 requirements stay mandatory: voice, contextual interaction, submission, recovery, accessibility and the truthful limitation for an unsupported attachment (M02-A09-01-a/-b). Active rows become 602 plus 2 deferred |

**Founder closure decisions of 30 December 2026 (second set).** Retained in WC-232 and resolved through existing capabilities or minimal compatible integration: J05-02 and J05-03 (subject version verification before any evidence or execution; the verified subject is recorded in the message's interaction context; the owner-decision side already binds exact artifact id, digest and version and is proven by test; manifest declaration ids such as tile and dimension ids have no server-held version and pass through unverified, an accepted limitation recorded for a later manifest-owner change), M07-A08-01 (the selected locale travels in the `X-Customer-Locale` header, so the digest-pinned published request schema is unchanged), M06-A07-02 (the WhatsApp fallback link carries the current plan reference; the web handoff understands `plan` and `plan:<guid>` only, so it opens the plan and not a single item), and M07-A05-01/02 read as preservation of the existing application chrome localisation (existing chrome keeps its locale; the shell chrome and structured labels are audited in all eleven locales with an automated test; narrative copy stays English behind a stated fallback). **Deferred with approval:** P06-08 (appeal route) and ADD-30 (explicit translation), subject to preserving existing rights and truthful presentation. **Targeted dispositions of the remaining exceptions** against the authoritative records: M02-A05-04, D04-02, M03-A07-02 and P02-A05-01 are resolved by presenting data the producers already declare; M03-A05-03 and J04-01 (NF-232-B1: the recommendation declaration carries no evidence references), M01-03 and BP03-07 (NF-232-A1: no producer supplies suggested outcomes or reasons), P06-02 (NF-232-A2: the stop route returns an identical 503 for every failure, so a pending reconciliation cannot be shown truthfully) and ADD-09 (NF-232-B2: the wallet read has no allocation of capacity to objectives) are recorded as named follow-on obligations and are not PASS. ADD-34 is resolved by the Founder's approval of the contract that enumerates J01 to J10; M07-A16-05 (manual assistive-technology review) remains evidence still to be produced by a person. Copy rubric (DiMaP standard) applied to D06-01, D06-03, D06-04, J01-02 and D12-05 (`capture/copy-rubric-assessment.md`).

## 6. Integrated implementation sequence and single-PR plan

One branch (`ib/232/native-ai-customer-experience`), one pull request, none other. Checkpoints are commits, not PRs.

| Checkpoint | Commit scope | Lightweight checks only (no Docker) |
|---|---|---|
| C0 | Contract, ledger, registers (this preparation) | Ledger validation in the Docker runner |
| C1 | WP1: shell, renderer, rights (S13), tokens, locale and accessibility base (S15), with their tests | Type check, lint, jest unit tests written (not run per story), compile |
| C2 | WP3: composer, envelope, legacy path adapter, WhatsApp renderer; S05 behind a flag | Static and compile checks |
| C3 | WP2: acquisition, hire continuity, profile, jigsaw | Static and compile checks |
| C4 | WP4 and WP5: creative, approvals, proactive, learning | Static and compile checks |
| C5 | WP6: parity matrix and the retirement controls (flagged, **inactive**): implemented and unit-tested before qualification, nothing retired | Static and compile checks |
| C6 | Consolidated Docker baseline and candidate qualification, batched defect fixes | Docker (section 7), once, after every authorised story is implemented |
| C7 | Parity demonstrated in the integrated run, then retirement controls activated only for paths whose parity row is PASS, final regression | Docker (affected tests plus final integrated regression) |
| C8 | Evidence, engineering map `--write`, platform state refresh, author review bound to the head, the single PR and mandatory CI | Repository gates |

Cross-cutting rights and accessibility are in C1 and every later checkpoint keeps their fixtures green in the integrated run. Retirement controls are built at C5 and activated only at C7, only for paths whose parity row is PASS in the integrated run (CR02). The legacy conversation path is a safety and migration mechanism and never satisfies the S05 intent-first objective (CR03). An exceptional early Docker check is allowed only for a demonstrated blocking dependency, documented with narrow scope.

## 7. Consolidated Docker qualification plan

1. **Baseline and candidate in the consolidated phase only (CR05):** no Docker test runs during or after individual stories; the baseline on `origin/main` at `fd68585bb` and the candidate run both happen in the consolidated testing phase after every authorised story is implemented. The only exception is a demonstrated blocking dependency, documented with narrow scope. Record baseline failures (a known failing DMA test, `test_wc220_understanding`, is expected and excluded from regression claims).
2. **Candidate:** after all authorised stories, build or reuse immutable images (`waooaw-platform-test-runner-full`, `-dotnet`, `-python`; rebuild only changed layers). Record candidate SHA and image digests.
3. **Commands (existing runners):** web: `scripts/validation_control/run_web_test_gate.sh` and the Playwright config in `web/`; .NET: `scripts/validation_control/run_dotnet_test_gate.sh` (warnings as errors); Python: `scripts/validation_control/run_python_quality_gate.sh`; spec lint including `customer_forbidden_responses.py`; journey pack `tests/journey-acceptance` through `scripts/run_acceptance_with_synthetic_customers.sh` with synthetic customers only. Exact invocations are captured in the evidence file at run time.
4. **Lanes and expected results:** functional (J01 to J10), cross-channel (device and browser matrix, interruption, replay, duplicate, stale, foreign), authority (denied membership, expired consent, stop and revoke race, step-up), commercial (quote expiry, duplicate payment, conversion continuity), professional (admitted routing, evidence-backed profile, event-to-outcome trace), accessibility (WCAG 2.2 AA manual checks, keyboard, screen reader, contrast, reduced motion, RTL, mobile keyboard), reliability (SSE reconnect, provider failure, outbox retry, rollback). Expected: every executable row PASS or BLOCKED with a named gate; design and process rows carry recorded review evidence.
5. **Failure triage:** classify each failure as baseline, introduced or environmental; fix in coherent batches; rerun affected tests plus the final integrated regression; never rebuild unchanged images.
6. **Gates:** mandatory CI (spec lint, quality, C-059, C-065, Test Champion) runs on the one PR and is never bypassed; deployment is a separate Founder-authorised gate with its own checks. Prototype smoke tests are not qualification.
7. **Evidence:** candidate SHA, digests, commands, outcomes, fixtures and results in `validation/evidence/wc232/`; paid or live qualification needs separate permission.

## 8. Risk, dependency and decision register; recommendation

| # | Risk or dependency | Mitigation | Owner |
|---|---|---|---|
| 1 | S05 ingress: neutral route skips the admitted resolver | EA-1 Option A one-line integration with gates G1 and G2 at the positive fixture; Founder decision only if G1 fails | EA, Founder |
| 2 | Final design not ratified (D09) | Build tokens, rights and renderer first; layout code only after ratification | Design owner, Founder |
| 3 | Lineage projection (API05) may lack PUZZLE, PROFILE, timeline continuity | MINIMAL projection or truthful unavailable; no blanket copy | EA |
| 4 | WhatsApp professional media, list and Flow unproven; fees unknown | Plain text path first; no live message | PIE, Founder |
| 5 | Event-to-notification and learning flag activation unverified | Flag-off shows truthful unavailable | PIE |
| 6 | Active assertions not run; 45 ambiguous rows to rewrite | Controlling register; honest results only | PIE |
| 7 | Estimate not calibrated against actual velocity | ±30% stated; recalibrate at admission | PIE |
| 8 | One large PR and CI-run risk | Logical commits, one batched CI plan, no stacked PRs | PIE |

**Recommendation (final admission assessment, 29 December 2026, after the Founder's second-round decisions): admission is complete except the Founder's visual approval of the B+C design. Productive implementation remains withheld until the Founder authorises it.** Ready: baseline verified (zero drift); all 14 route families exist; S05 has an admitted entry (EA-1, accepted); commercial truth is server-side (CBA-1); the authority map and rights disposition are set (CA-1, decision 5); one controlling register of 604 active rows (CSA-1, accepted, 41 additions each traced to existing scope); specimens A, B and C exist (DS-1); thresholds, environments and WCAG target are fixed. Not yet true, stated honestly: the design is not finally approved (D09); the multi-capability reasoning of S05 (G1, G2) is proven only at qualification; the trial-hire link projection, the fit-against-entitlement comparison and owner asset access have no traced read path and are implemented as admitted minimal read-only projections, or escalated if they prove to need a core change; the 45 ambiguous assertions are rewritten at implementation start; CBA06 retention cannot close inside WC-232; all active results are NOT RUN; the institutional statuses (6 repaired, 29 partial, 7 qualification pending) are not claimed closed.

**Unresolved Founder-reserved decisions:** only (1) the final visual approval of the B+C convergence (specimens listed in section 5A), then (2) explicit implementation authorisation. No other decision is open. A D15 decision arises only if the consolidated qualification demonstrates a fundamental limitation (for example G1 failing, or a mandate, lineage, storage or commercial change being unavoidable). The selective-erasure note (I-3), strong authentication for stop and termination, new refund policy and GST interpretation are expressly not part of WC-232.

**Authorisation requested:** explicit implementation authorisation for all stories S01 to S16 as one branch and one pull request, with consolidated Docker qualification after implementation and mandatory CI, once the design is approved. Until then nothing in `src/` or `web/` is touched, and there is no spend, deployment or outreach.

(Earlier requests, resolved: number and roadmap deviation approved; six-package single-branch single-PR plan approved; 58-day estimate accepted as indicative only; five office requests run; thresholds, environments and WCAG target accepted.)

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

**Planned versus demonstrated (CR07).** The "Met by" column is *planned* conformance: the requirement that will meet the rule. Conformance is *demonstrated* only when the named evidence exists as a recorded PASS at the candidate commit. Until then every row reads PLANNED, and R005 (rule 2) is BLOCKED by the S05 gap, so rule 2 is not demonstrated.

| # | Rule | Met by requirement (planned) | Exemption (reason) | Demonstrated by (evidence at qualification) |
|---|---|---|---|---|
| 1 | Reuse first | WC232-R023 | | Diff review against the non-goals; no new core, store or endpoint; reuse register in the contract capture record |
| 2 | The agent decides | WC232-R005 | | Positive multi-capability fixture with zero forced selection and a real planner turn: message id, CE decision, admitted entry, reservation, planner turn record (not a fallback reply) |
| 3 | Observe before asking | WC232-R003 | | Profiling fixture where public facts are used before any question; J01 and M02-A01 assertions PASS |
| 4 | Speak the owner's language | WC232-R015 | | Locale propagation, four language layers and RTL fixtures PASS; M07-A01 to A16 PASS |
| 5 | Simulate | WC232-R008 | | Package-fit and early-hire fixtures show the authoritative result before commitment; M03-A02 to A08 PASS |
| 6 | Act inside the Decision Space | WC232-R013 | | Authority negatives PASS: denied membership, expired consent, stop and revoke race, no inferred approval, separate scope |
| 7 | Improve | WC232-R012 | | Correction, applied-lesson versus measured-improvement and erasure fixtures PASS; M05-A06 to A10 PASS |
| 8 | Two windows, one channel | WC232-R014 | | Same subject and state across web and WhatsApp (synthetic provider); stale and foreign refused; M06 PASS |
| 9 | The WAOOAW factor | WC232-R007 | | Jigsaw states, one-shot celebration and reduced-motion equivalent PASS; Founder design acceptance recorded |
| 10 | The constitutional shell holds | WC232-R013 | | CE authority, consent and rights fixtures PASS; no path bypasses CE.ValidateAction |

## Definition Of Done

Completion (CR01): every mandatory authorised requirement R001 to R023 is PASS at the exact candidate commit, except the Founder-approved scope exception for attachment ingestion (D12-04 and COMP-07, section 5A), which is DEFERRED and never PASS. BLOCKED and FOUNDER_RESERVED are truthful reporting states, not completion states; a mandatory requirement left in either state prevents completion unless the Founder explicitly waives it in writing, and any such waiver is recorded in the ledger row. In addition: the 604 active assertion results in the controlling register are recorded at the candidate SHA from the consolidated Docker run and mandatory CI; baseline versus introduced failures are classified; S05 is PASS only through the admitted intent-first entry, and the legacy path never counts (CR03); retirement is activated only where integrated parity is PASS (CR02); AI-native conformance is demonstrated, not only planned (CR07); the author review is bound to the final head; the engineering map is regenerated; the Founder reviews and merges the single PR.

## Stop Conditions

Stop and report if: the Founder has not authorised implementation; the design is not ratified for a layout slice; EA-1 has not admitted an ingress for S05, S07 contextual selection or neutral S14; a slice needs a core, mandate, lineage, storage, reasoning, commercial or policy change (separate Founder decision); an endpoint would have to be invented; a safeguard, consent, approval or right would be weakened; a paid call, live message, deployment or outreach would be needed; Docker runners are unavailable; or a mandatory CI gate cannot be satisfied without bypass.
