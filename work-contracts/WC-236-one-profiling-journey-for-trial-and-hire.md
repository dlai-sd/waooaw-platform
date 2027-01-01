# WC-236 - Professional induction, business understanding and intelligence convergence across trial, direct hire and trial-to-hire (PROPOSED NUMBER; working title, the file name keeps its original slug)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010) prepares; the Founder accepts and merges |
| Status | **STORIES CONFIRMED BY THE FOUNDER (1 January 2027); IMPLEMENTATION NOT YET AUTHORISED.** Main objective: trial and hire paths with conversation and customer profiling, end to end, with the published-skill, DMA-version and published-asset discrepancies removed in the same contract (story map and register below). R001 to R009 and the ledger are the starting point; R010 to R017 remain candidates to be finalised from demonstrated deficiencies; R018 is new. Implementation, publication, activation and spend each need the Founder's explicit authorisation. It does not expand into a general platform transformation. Opened on the Founder's direction of 31 December 2026 as the follow-on to WC-235 R004. Needs the Founder's approval of the number and the roadmap deviation |
| Number | WC-236 is the next unused number after WC-235. WC-168 to WC-173 stay reserved |
| Roadmap | Not listed in `ROADMAP.md`. The roadmap deviation needs the Founder's written approval (FR-006). `ROADMAP.md` is not edited |
| Upstream | WC-220 (AI-native trial), WC-228 and WC-229 (professional intelligence), WC-232 (native AI customer experience), WC-235 (defects and root causes) |

## Outcome

The business outcome is **professional induction, business understanding and competent DMA intelligence across trial, direct hire and trial-to-hire engagements**. It is not to extend the trial's profiling mechanism to hired customers. DMA inducts itself into a customer's business irrespective of how the customer engages it; the engagement only supplies authority, entitlement and commercial boundary. Reusing the trial's jigsaw, score and proposal is one means, to be kept where it is correct (WC-232 S08 package fit follows professional diagnosis, it is not its purpose).

## Founder direction and architectural principles (1 January 2027)
Status stays **PROPOSED; implementation is not authorised**. The findings, requirements R001 to R009 and the evidence ledger below are the starting point of the next iteration. The revision itself follows the integrated testing round after WC-235's formal deployment (see the revision gate). The principles the revision applies:
| # | Principle |
|---|---|
| P1 | Profiling is an independent professional skill. Engagement wrappers supply authority, entitlement and commercial boundaries, not professional intelligence |
| P2 | Reuse existing implementations where they are correct; do not preserve defects or introduce parallel intelligence paths |
| P3 | Distinguish professional understanding, advice, observation, proposal and consequential execution when setting authority, and make authority activity-specific (understand and advise: valid engagement, admitted capability, entitlement; observe: consent, scope, budget; propose goals and plans: professional recommendation without assumed approval; execute consequential work: goal, Decision Space and execution authority; publish, communicate or spend externally: explicit authorisation). This sets the direction and authorises no new activity now |
| P4 | Business diagnosis and professional recommendations precede package-fit recommendations |
| P5 | Durable customer understanding is preserved, while corrections, freshness checks and necessary clarification are allowed ("never unnecessarily asked again") |
| P6 | Legitimate trial behaviour, safeguards and entitlement are protected; known intelligence and financial defects are not |
| P7 | One authoritative pricing, usage and settlement basis; provider cost, institutional cost and customer charge are distinguished and not assumed equal; exposure is distinguished from consumption; unresolved obligations are recovered by original execution and reservation identity, without duplicate settlement or unsupported release |
| P8 | Effective configuration and expertise binding: the value, source, precedence and loaded version in force, with conflicting or invalid configuration detected; and the actual reasoning uses the right admitted expertise, skill version, customer context and model configuration |
| P9 | Superseded or competing implementations are retired once their replacements are qualified |

## Revision gate (nothing below is final until it passes)
| Step | When |
|---|---|
| Correct the business objective, set the principles, preserve the findings and the outstanding requirements | Now (this text) |
| Formal WC-235 deployment, then the integrated native AI UX customer and architectural testing round | After the Founder's release |
| Reconcile every outstanding WC-235 requirement, including the deferred WhatsApp wording comparison (F5) | With that round |
| Decide the specific DMA skill corrections, the welcome and induction corrections, platform integration, financial and configuration priorities, and which implementations retire | After the round, from demonstrated deficiencies |
| Separate mandatory correctness and safety requirements from customer-value improvements and deferred architectural opportunities; finalise scope and acceptance evidence | Then return the revised scope, root causes, corrections, dependencies and observable customer outcomes for Founder review |
| Authorise implementation | Founder only. No automatic expansion into a general platform transformation |
A diagnostic rule for the round: if DMA already has adequate profiling expertise but the wrong skill is activated, correct the activation, not the skill; if the right skill is activated and the advice is still superficial, the correction belongs in DMA's professional expertise and methodology.

## Founder decisions recorded (31 December 2026)
| Decision | Value |
|---|---|
| Hire profiling reuses the trial's profiling skill, jigsaw and planner | Yes |
| Allowance for a hired professional's profiling conversation | The per-hire setup grant (₹20 for 30 days, seeded) |
| Authority | Advice only: no actions, no approvals, no spend beyond the setup grant; goal verification and the mandate check for every other skill unchanged |
| Profiling sequence | The same for trial and hire, up to the score and the proposal |
| Profiling is a DMA professional skill, independent of the engagement wrapper (Founder direction, 1 January 2027) | Trial and employment supply commercial entitlement and authority only. The professional implementation is reused as it is; WC-236 adds no parallel intelligence path and no general platform enhancement |

## Verified findings (WC-235 R004 scoping, 31 December 2026)
Six coupling points tie profiling to the trial envelope. Each is a point where the envelope must be separated from the skill.
| # | Coupling | Evidence (source) | Proposed separation |
|---|---|---|---|
| 1 | The lifecycle check requires state `TrialActive` and an active trial binding, in the resolver and again inside the skill derivation | `ConversationSkillCatalogue.CheckTrialLifecycleAsync`; `DeriveTrialSkillsAsync` | Add an envelope parameter: a hire envelope checks state `Active` and not stopped, with no trial binding |
| 2 | The advisory mandate is built with engagement `TRIAL` and the trial profile digest, and the runtime recomputes the mandate digest | `OperationalMandateResolver.ResolveTrialAdvisoryAsync` | A named advisory profile for a hire, reviewed with the mandate schema and its digest rules in the Business Platform and the Professional Runtime |
| 3 | The Professional Runtime runs the profiling turn only for `engagement_mode == TRIAL` and `TRIAL_ACTIVE`, and the mandate model is a closed set | `conversation_execution.py`, `conversation_models.py` | Dispatch by envelope, not by trial state; extend the closed set deliberately |
| 4 | The model pass is minted for a live trial, under trial layers and the constitutional actions `TRIAL_MODEL_PASS_*` | `TrialModelPassService`; Constitutional Engine log | A hire-profiling engagement kind with its own constitutional action names, reviewed against the claims |
| 5 | Spend is reserved against the trial allocation, which becomes CONVERTED on hire activation | Billing Engine `trial/spend_routes.py`, `paid_activation.py` | Reserve against the per-hire setup grant |
| 6 | The planner's facts, the jigsaw and the planner hook are keyed to the trial relationship | `trial_planner_runtime.py` | Key them to the relationship, whichever envelope it is in |

## Billing findings carried from WC-235 (Founder-accepted, 1 January 2027)
Found while correcting the composer reservation incident. They are architectural, were not implemented under WC-235, and the hire's setup-grant spend (R002) depends on them, so they are carried here. Evidence is in `validation/evidence/wc235/incident-composer-reservation-2160-paise.md`.
| # | Finding | Evidence | Principle to apply |
|---|---|---|---|
| B1 | A kept or unknown trial wallet hold has no automatic recovery. The ledger expires only unspent lot value, the balance counts `RESERVED` and `UNKNOWN` holds, `mark_unknown` has no caller and no route, and no worker sweeps trial wallet reservations | `wallet/ledger.py` (`_LOT_COLUMNS`, `expire`, `mark_unknown`) | Financial exposure is not actual consumption: keep them separate, with an identifiable reconciliation obligation for every uncertain hold |
| B2 | Two pricing calculations: the Professional Runtime's `TRIAL_MODEL_*_PAISE_PER_MILLION` and AI Runtime's approved rate artifact. The conversation result carries no cost | `trial_measure.py`; `conversation_generation.py`; `inference.py` (`costRupees` defaults to 0.0) | One authoritative pricing and settlement basis |
| B3 | An uncertain outcome settles the whole reserve as final consumption, and a missing rate falls back to an upper-bound price (92 paise for the composer's real call, capped at the reserve) | `trial_planner_runtime.py` `_complete`; `paise_from_tokens` | A missing price configuration must fail visibly and never silently inflate a customer charge; an upper bound is exposure, not consumption |
| B4 | The live Professional Runtime has `TRIAL_MODEL_PASS_ENABLED=false` in its environment while passes work through the runtime switch override | Demo container env | The effective runtime configuration must be distinguishable from superseded static configuration |

## What customers will not yet receive in full after PR 802 (Founder feedback, 1 January 2027)
| # | Gap, in the customer's words | Why it remains after WC-235 | Carried by |
|---|---|---|---|
| G1 | "I hired a professional and it started working with me straight away, whether or not my goal was ready." | A hired professional without a verified goal gets guidance ("What happens next") and a named refusal, not a conversation. Every employed reply needs the verified goal, and the profiling skill is bound to the trial envelope | WC236-R001, R003, **R010** |
| G2 | "The professional knows me the same way whether I started with a trial or hired directly." | Trial and direct hire run different paths; facts told in a trial are not carried once into a hire; six coupling points tie profiling to the trial | WC236-R001, R005 |
| G3 | "The professional is expert in my field and gets better at it." | The broader DMA expertise and skill competency upgrade is not part of WC-235; whether the fix is activation or expertise is decided by the testing round | **WC236-R011, R012, R013** (candidates; scope set after the testing round) |
| G4 | "What I was charged is exact, and a held amount is never lost." | A kept or uncertain hold has no automatic recovery, two pricing calculations exist, and a missing rate inflates a charge; the ₹21.60 incident stays open | WC236-R007, R008, R009 (B1 to B4) |

## Requirements
| ID | Requirement |
|---|---|
| WC236-R001 | A hired professional without a verified goal runs the same profiling skill, jigsaw and planner as the trial, in the native workspace |
| WC236-R002 | The hire's profiling is bounded by the setup grant and refuses to spend beyond it; the trial path is unchanged |
| WC236-R003 | The hire envelope has its own advisory mandate profile and constitutional action names; every other skill still requires the verified goal, Decision Space and accepted contract |
| WC236-R004 | When profiling yields a score, a hire sees a package-fit suggestion: upgrade or stay, with the reason, from the existing authoritative producers; no frontend scoring |
| WC236-R005 | Continuity: facts told in a trial are carried into the hire once, custody-safe, and never asked again (WC-232 S04) |
| WC236-R006 | The trial's behaviour, spend and tests are unchanged (regression proof) |
| WC236-R007 | Every uncertain or kept trial wallet hold carries an identifiable reconciliation obligation and is recovered or resolved by a mechanism; reports distinguish exposure (held) from consumption (settled) (B1, B3) |
| WC236-R008 | One authoritative pricing and settlement basis for a call's cost across AI Runtime, the Business Platform and the Professional Runtime; a missing price configuration fails visibly and never silently raises a customer charge (B2, B3) |
| WC236-R009 | The effective runtime configuration of a switch or setting is distinguishable from superseded static configuration, so an operator can tell which value is in force (B4) |
| WC236-R010 | **CANDIDATE.** Professional welcome and induction: on any engagement (trial, direct hire, trial-to-hire), irrespective of goal readiness, DMA introduces itself, sets a professional agenda and begins understanding the customer's business, inside the engagement's authority (G1) |
| WC236-R011 | **CANDIDATE.** Genuine AI-native professional intelligence: advice is contextual, skill-driven and useful, with no disguised templated response. Includes the deferred WC-235 R011 F5 WhatsApp wording comparison as a separately traceable item |
| WC236-R012 | **CANDIDATE.** Professional business diagnosis: DMA identifies meaningful marketing problems and opportunities, explains its reasoning, recommends priorities and reasonable outcomes, and only then states whether the current package suffices (P4; refines R004) |
| WC236-R013 | **CANDIDATE.** Effective expertise and skill binding: the actual reasoning uses the correct admitted expertise, skill version, customer context and model configuration, and the binding in force is observable (P8). The diagnostic rule decides whether the fix is activation or expertise |
| WC236-R014 | **CANDIDATE.** Consolidation: shared profiling and induction replace obsolete or competing paths once the replacement is qualified, with no parallel intelligence path left behind (P2, P9) |
| WC236-R015 | **CANDIDATE.** One expression stage: the common conversation layer (ADR-070 requirement retained) is evaluated against its approved intent and the duplicate composition mechanisms (the layer's `VoiceComposer` and the WC-235 trial composer) converge into it. Customer-facing communication is distinguished from professional work products: content creation, screenplay and advertisement copy legitimately produce prose, and the layer preserves their professional meaning and work-product integrity |
| WC236-R016 | **CANDIDATE.** One governed inference envelope: `PROFESSIONAL_RESPONSE` is retired as a separately declared skill operation and as a competing customer response route; its legitimate governed mechanisms (prompt and model governance, financial authority, evidence, attribution) are retained and reused. The scrubbing gap is resolved and the replacement qualified **before** retirement |
| WC236-R017 | **CANDIDATE.** The DMA Review Expert role is defined (one role, multiple independent reviewers) with its responsibilities, competency assessment and independence rule, and the architecture does not depend on a named holder |
| WC236-R018 | One source of truth for what is admitted, published and in force: the skills, the DMA version (and which version string is authoritative), the layers and policies, the languages, the model policy and the effective settings. Each discrepancy in the register (D1 to D7) is reconciled or decided, the admission Demo trusts is derived from a governed source and not a test fixture, and its artifact binding is verified against the running image |

## Founder grooming dispositions (1 January 2027; decisions for grooming, not implementation, publication, activation or expenditure)
Grounded in WC-229, WC-230, WC-231 and their dependencies; the analysis is `validation/evidence/wc235/adr070-and-professional-response-analysis.md` (local evidence branch `ib/235/harness-evidence`).
| # | Subject | Disposition | Carried by |
|---|---|---|---|
| G1 | ADR-070 (conversation layer) | Retain the requirement. Evaluate the existing implementation against its approved intent and converge duplicate composition mechanisms. Distinguish customer-facing communication from professional work products: content creation, screenplay writing and advertisement copywriting legitimately produce prose, and the layer preserves professional meaning and work-product integrity. (ADR-070 decision 1 says "a skill returns structure, never owner prose"; the work-product distinction needs a recorded clarification of that rule.) | R015 |
| G2 | `PROFESSIONAL_RESPONSE` | Retire as a separately declared skill operation and a competing customer response route. Retain and reuse its governed inference mechanisms: prompt and model governance, financial authority, evidence and attribution. Resolve the scrubbing gap and qualify the replacement before retirement. Until then it stays off | R016 |
| G3 | DMA Review Expert | One role that may have multiple independent reviewers. Competency assessment covers professional knowledge, methodology, judgement, customer collaboration, work-product quality and business outcomes. Independent of skill authors and implementers. Language-specific review may be done by appropriately qualified reviewers. Role only: no named holder is required | R017 |
| G4 | Grounding | Architectural decisions continue to rest on WC-229, WC-230 and WC-231 and their authoritative dependencies | All |

## Scope confirmed by the Founder (1 January 2027) and story map
**Main objective: trial and hire paths with conversation and customer profiling, end to end.** Customer profiling is the free prerequisite skill in trial and in hire; the engagement supplies authority, entitlement and commercial boundary only, and the same skill runs through the same common path in both. The same contract also removes the discrepancies in published skills, DMA version and published assets (register below). This confirms the direction and the stories; **implementation still needs the Founder's explicit authorisation**, and nothing here authorises publication, activation or spend.

| Story | Requirements | What it delivers | Depends on |
|---|---|---|---|
| S1 Ground truth and discrepancy closure | R018, R009 | One register of what is admitted, published and in force (skills, DMA version, layers, languages, model policy, effective settings), each discrepancy resolved or decided | None; goes first |
| S2 Profiling on the common path, trial and hire | R001, R003, R005, R010 | The route is chosen by the skill, not the engagement; the trial's induction turn is the profiling skill's own `INDUCTION_TURN` operation; trial and hire differ only in policy (authority, entitlement, budget) | S1 |
| S3 One expression stage | R011, R015 | The ADR-070 layer evaluated against its approved intent; the layer's composer and the WC-235 trial composer converge; work-product prose keeps its integrity | S1 |
| S4 One governed inference envelope | R016 | `PROFESSIONAL_RESPONSE` scrub gap closed, the replacement qualified, then retired as a declared operation and competing route | S1 |
| S5 Financial integrity of the path | R007, R008, R002 | Cost cap enforced, reserves sized from measured cost, one pricing and settlement basis, hold recovery, setup-grant spend bounded | S1; precondition for any customer use (WC-229 commercial control) |
| S6 Professional review of profiling | R017, R012, R013 | DMA Review Expert review of the profiling instruction layer and expertise; diagnosis before package fit; the right expertise bound | S2, S3 |
| S7 End-to-end qualification | R006, R014 | Trial and hire journeys through the customer UI, budgeted and evidence-preserving, against the corrected harness | S2 to S6 |
| S8 Retire superseded routes | R014 | Trial induction route, employed-only fallbacks and duplicate composers retired once the replacement is qualified | S7 |
Order: S1, then S5, then S2, S3 and S4 (largely parallel), then S6, S7, S8. Each story is built and qualified once.

### Discrepancy register (story S1; status shows what is verified)
| # | Discrepancy | Evidence | Status |
|---|---|---|---|
| D1 | Skills: 41 in the catalogue, **3 admitted** (customer profiling, market research and maturity, content strategy and calendar), 4 skills declared by the planner of which **2 are not admitted** (competitive intelligence, account setup and health), WC-229 text says "41 admitted skills", and the product page advertises more than can be enabled (WC-188 D9) | Admission record, `planner-declaration.v1.json`, `skill-blocks.v1.json`, WC-229 "Existing Versus Proposed" | Verified (source) |
| D2 | The admission Demo trusts is built from a **test fixture** (`tests/fixtures/agent-admission/...json`); its `artifactDigest` `sha256:085fe31...` equals the compatibility tuple `ociDigest` and is not the running DMA image (`sha256:41cdd5a0...`) | `environment-deployment.yaml` (digest derived from the fixture), admission fixture, live app image | Verified (source and live); whether anything verifies the digest against the running image is open |
| D3 | DMA version strings: professional 1.0.0, skill 1.0.0, adapter 1.0.0, specification 3.1, manifest 1.4.0, protocol `1.0-candidate` in the tuple and `1.0.0` in the admission | Compatibility tuple, admission record | Verified (source); which is authoritative is open |
| D4 | Published assets: the L3 expertise layer v1 is live and pinned by admission, while v2 and v3 exist in the repository unpublished; skill instruction (L4) layers are drafts "NOT DOMAIN REVIEWED" and unpublished; reader v1 and v2 both live; the admission's prompt and model policies live in a registry file, not in the published layer table | Live layer table, layer files, `dma-conversation-policies.v1.json` | Verified (source and live) |
| D5 | Languages: admission `en, hi`; Business Platform `SkillEngine__Languages` `["en-IN"]`; ADR-070 `en-IN, hi-IN, mr-IN`; the trial composer and copy `en, hi, mr` | Admission record, live BP setting, ADR-070, WC-235 code | Verified |
| D6 | Model policy: the admitted operations name `HOSTED_SARVAM_CAPPED`; the provider configured and exercised on Demo is Google | Admission record, live usage | Verified (source); provider set-up to be read |
| D7 | Effective configuration: the Founder switch table and the service environments disagree (conversation layer on in the switches and off in BP and AI Runtime settings; improvement ledger on in the switches and off in BP settings); the employed adapters list is empty and the gateway is off | Switch table read, live app settings | Verified (live) |
Closing a discrepancy means either reconciling the sources or recording which one is authoritative; where it changes what customers see, it needs a Founder decision.

## Disposition of R001 to R009 after the Founder's assessment (1 January 2027)
The ledger text is retained unchanged as the starting point; the revision applies these dispositions after the testing round.
| Requirement | Disposition | Direction of the revision |
|---|---|---|
| R001 | Revise | One DMA professional intelligence implementation for welcome, profiling, diagnosis, advice and planning, not the trial planner reused as it is (P1, P2) |
| R002 | Retain, strengthen financial integrity | The setup-grant boundary stays; its spend depends on R007 and R008 being correct first |
| R003 | Revise design | Activity-specific authority (P3); no further specialised intelligence path; no weakening of any existing control |
| R004 | Expand outcome | Professional diagnosis first, then package fit (P4); see R012 |
| R005 | Strengthen | Durable understanding with evidence, corrections, freshness and fresh authorisation where required; "never unnecessarily asked again" (P5) |
| R006 | Revise | Protect legitimate trial behaviour, safeguards and entitlement; do not freeze known defects, because R001, R007 and R008 change shared intelligence and billing (P6) |
| R007 | Retain, broaden | Cover the affected trial and hire setup-grant reservations; recover by the original execution and reservation identities; no duplicate settlement or unsupported release |
| R008 | Retain, correct ownership and dependency | One authoritative rate and usage basis; provider cost, institutional cost and customer charge distinguished, not assumed equal |
| R009 | Strengthen | Effective value, source, precedence and loaded version, and detection of conflicting or invalid configuration, not display only |
The dependency order in the ledger is corrected accordingly: R002 depends on R007 and R008, not the reverse.

## Provisional sequencing (to be re-cut after the testing round; nothing starts until authorised)
Grouped by component so that each group would be built once and qualified once in one Docker run, then proved live on Demo through the customer UI.
| Group | Requirements | Component | Depends on | Exit evidence |
|---|---|---|---|---|
| A. Financial foundation | R007, R008, R009 | Billing Engine, AI Runtime, Professional Runtime, Founder switch view | None. Goes first because R002's setup-grant spend relies on one pricing basis | Cross-service pricing parity test; missing-rate refusal; an unknown hold is marked, reported and resolved; effective switch source shown |
| B. One professional path | R001, R003, R005, R006 | Business Platform resolver, Professional Runtime dispatch, planner keys | A | Trial safeguards unchanged; every engagement runs the same professional implementation; understanding carried and refreshed |
| C. Induction and diagnosis | R010, R012, R002, R004 | Web native workspace, Business Platform, DMA skill | B | A direct hire is greeted and advised at once with no goal; diagnosis before package fit; spend bounded by the setup grant |
| D. Intelligence, binding and consolidation | R011, R013, R014 | DMA skill, Professional Runtime, retirement of superseded paths | B; the testing round's findings | Advice is contextual; the right expertise and skill version are bound; superseded paths retired after qualification |

## Design questions to settle at the start of implementation
Where to hold the envelope name so that the mandate digest stays stable; whether the closed engagement set grows or a profile field carries the envelope; how the setup grant is shown to the customer; which constitutional action names the hire profiling uses. For the induction (R010): what a hire with no verified goal may be told and asked inside advice-only authority, and how the same conversation later hands over to the verified goal without asking again. For the financial foundation (R007 to R009): which service owns the price of a call, and how a held amount is resolved without a second ledger. For competency (R011): the Founder's scope and the measure. Each is answered in the design section before code.

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC236-R001 | |
| 2 | The agent decides | WC236-R001 | |
| 3 | Observe before asking | WC236-R001 | |
| 4 | Speak the owner's language | WC236-R004 | |
| 5 | Simulate | WC236-R004 | |
| 6 | Act inside the Decision Space | WC236-R003 | |
| 7 | Improve | EXEMPT | No learning change; WC-231 owns it |
| 8 | Two windows, one channel | WC236-R001 | |
| 9 | The WAOOAW factor | WC236-R004 | |
| 10 | The constitutional shell holds | WC236-R003 | |

## Definition Of Done
Each requirement passes at the exact candidate commit through one consolidated Docker qualification and a live Demo journey through the customer UI only (no API, database or state shortcut), with Demo deployed through `deploy.yaml`. The trial's regression evidence is part of the proof. Author review and Founder handoff.

## Stop Conditions
Stop and report if a change would weaken step-up, the mandate check, the Constitutional Engine decision, consent or isolation; if the trial path regresses; if the hire's profiling cannot be bounded by the setup grant; or if any change needs `deploy.yaml`, new infrastructure, UAT or Production.
