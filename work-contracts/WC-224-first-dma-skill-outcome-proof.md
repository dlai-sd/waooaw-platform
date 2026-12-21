# WC-224 - First DMA Skill Outcome Proof: one owner-approved public-presence correction, independently verified

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Enterprise Architect (Office 04), 2026-12-21 |
| Status | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED** |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract and approval of its specification |
| Founder assignment | Drafting authorised in conversation, 2026-12-21: "I give the go-ahead for WC-224 and its specification section to be prepared as DRAFT documents." Implementation is not authorised. |
| Specification | `architecture/reference/components/dma-first-proof-outcome-verification-spec.md` (DRAFT, not approved; C-059 requires approval before any `src/` code cites it) |
| Design record | `strategy/FOUNDER-DESIGN-ROADMAP-2026-12-21-engagement-and-skill-packets.md`; `strategy/FOUNDER-PROPOSAL-2026-12-21-continuously-valuable-digital-professionals.md` (PROPOSED, not ratified) |
| Parent context | WC-174 (Agent Operation, AO-M1): the employed-professional journey, groomed, build not authorised. This contract is **linked to** WC-174 and does not depend on WC-174's build. |
| Roadmap | Not an item of `ROADMAP.md`. `ROADMAP.md` is not edited and WC-168 to WC-173 are untouched. Whether this is a deviation, a child story or a separately governed contract is the Founder's decision (section "Governance record"). |
| Requirement ledger | **Not yet created.** `work-contracts/WC-224-requirements.yaml` (schema `waooaw.requirement-evidence-ledger/v1`, bound to this file's SHA-256 digest and validated by `scripts/validate_requirement_ledger.py` in the Docker runner) must exist and pass before this contract may advance to `IMPLEMENTATION_AUTHORIZED`. |
| Evidence labels | [R] repository fact · [X] verified external fact · [S] secondary claim · [D] Founder-accepted in conversation · [P] proposal · [A] assumption |

## Governance record

| Item | Record |
|---|---|
| Three separate permissions | Preparing drafts (given for this document and its specification), approving them (not given), implementing approved changes (not given). One never implies the next. |
| Placement | The design review and the Chief Enterprise Architect recommend a dedicated contract linked to WC-174. A story added to WC-174 would change a digest-bound 36-requirement ledger and wait on WC-174's build. `ROADMAP.md` section 8 treats a scope change as a deviation, so the Founder's written approval of the placement is needed either way. |
| Comparison with existing contracts | Completed in "Inputs" below by reading requirement identifiers and outcomes. |
| Constitutional track | Runs separately. Rule F (standing delegated authority) and the erasure reconciliation are **excluded** and proceed through their own amendments. This contract neither uses nor changes them. |
| Not claimed | That the employed-professional model, or the Digital Marketing Professional, is proven. Milestones A to C establish one verified skill-level outcome only. |

## What the Founder wants the customer to experience

An owner is told, in their own words, about one thing on their public website that is missing or wrong, why it matters, and the exact words that would fix it. They approve exact words. They put them on their site, or have their editor do it. The Digital Professional later reads the public page itself and tells the owner plainly whether the approved words are showing, and when it looked. It never credits a change that did not happen, and it never asks the owner to prove it for it.

## Authority And Scope

**In scope.**

1. The source-capability contract and the observation record (specification sections 4 and 5).
2. The comparison contract and the verdict logic, including the experiment status (sections 6 and 7).
3. The ledger chain written through the existing WC-213 ledger mechanism (section 8).
4. Fixtures that respect declared source capability, with the twelve failure scenarios (section 10).
5. Milestone B: one real, Founder-authorised business with a real website, the full approval-to-public-verification chain, website first.
6. Milestone C: expert validation by rubric and the recorded, replayable chain.

**First target.** One factual or business-description gap on the genuine test business's website, unless the Founder changes it. A future session must not widen it into a full website audit, an SEO campaign or several content improvements. The agent finds the gap unprompted; a gap of another kind is recorded as a finding only. [D]

**Excluded, each needing its own authority.**

| Excluded | Why |
|---|---|
| Rule F and any exercise of standing delegated authority; the existing AI-native confirmation requirement and `PublishSandboxOnly` are unchanged | Awaits its own constitutional amendment |
| Ledger retention, purge or erasure; any implementation that inherits WC213-R045 | Unresolved constitutional dependency (below) |
| Any production Google, Meta or other channel integration; Google OAuth; live Google listings | Milestone B is website first; Google is a second channel and needs Google's approval |
| A website executor or any autonomous publication | None is admitted (WC218-R230); the owner applies the change |
| Business-impact (Level 2) claims | Outside the proof |
| Milestone D (loop closure) | Separately authorised later |
| Other agents; a generalised packet framework; packet-standard redesign | The first DMA proof comes before generalisation |
| Changes to the Constitution or amendments, ADRs or the ADR index, `ROADMAP.md`, or any existing Work Contract | Out of this contract's authority |

**Constitutional dependency recorded, not resolved.** WC213-R036 says an erasure never rewrites a ledger row and appends a deletion record; WC213-R045 says erasure removes context and ledger rows. The Constitution (Article XI) says no evidence in any ledger may be retroactively modified or deleted. Milestone C's ledger work must not silently inherit R045. If the conflict affects implementation it is escalated to the Founder, not interpreted away.

## Inputs

### Approvals and authorities

| Input | State |
|---|---|
| ADR-062 to ADR-069 and ADR-071 | Accepted by the Founder 2026-12-21 (ADR-069 decision 6 not separately confirmed; ADR-070 PROPOSED) [R] |
| Specification `dma-first-proof-outcome-verification-spec.md` | DRAFT, not approved |
| Skill 1b specification `dma-skills-wave-1-pack.md` section 6 (SK-1B-R001 to R005) | Existing [R] |
| Fetch worker for `site.audit` (WC212-R111) | **BLOCKED**: Founder spend authorisation and the Security and Enterprise Architect authentication decision are open [R] |
| Observation adapters (`src/professional-runtime/observation/adapters/`) | Holds only `__init__.py`; four sources declared in `trial-observation-sources.v1.json`, `site_audit` at `termsChecked: false` [R] |
| A genuine, eligible, Founder-controlled business with authorised ownership and a real website | **Not nominated** (Milestone B) |
| Expert panel (a marketing expert) | **Not named** (Milestone C) |
| A Demo run | Requires a Founder-authorised deployment (WC214-R134 is BLOCKED for the same reason) [R] |

### Comparison with existing contracts

**Method and limit.** I read the requirement identifiers and observable outcomes of WC-174 (all 36) and WC-213 (all 68), and for WC-214 (134), WC-217 (200) and WC-218 (291) I read the outcomes matching this contract's concepts by keyword, plus WC-218 R218 to R232 in full (outcome lines). I did not read the full prose of every row, so each disposition below is to be re-confirmed against the row when the ledger is written. Dispositions: **reuse** (use as built), **extend** (build on it), **depend** (needs it), **conflict**, **exclude**.

**WC-174 (parent context; groomed, build not authorised).**

| Requirement | Disposition | Reason |
|---|---|---|
| R011 public enrichment as a DMA skill through the governed tool registry with a constitutional check per call; covers website, public social pages and the Google listing | reuse | The first proof's observation goes through the same governed path; it does not add a rival one |
| R012 the customer confirms the profile and reads the maturity report with evidence and a correction path | depend | The confirmed profile is an input to the gap finding |
| R017 the customer approves an exact version with a preview; any change is a new version; approval, rejection and rework are evidence | reuse | The approval of the exact text is this requirement; the digest binding extends it (spec section 3) |
| R020 and R021 results against goals; monthly digest | exclude | Level 2, outside the proof |
| R018 scheduled publication through a publication intent | exclude | The owner applies the change; nothing is published by WAOOAW |
| R025 acceptance slice 6 (synthetic customer through induct, goals, plan, one published post to a tester account, results) | relate | Journey-level proof; WC-224 is skill-level and does not claim it |
| Contribution of WC-224 to the journey | n/a | WC-224 exercises one Operations step (the agent works, the customer approves, results are watched), using what Induct confirmed. It contributes nothing to Goal Setting. |

**WC-213 (persistent context, ledger, approval).**

| Requirement | Disposition | Reason |
|---|---|---|
| R027 `context.read` per relationship with provenance and retention; R028 provenance required; R029 Said and Observed side by side; R033 owner corrections win | reuse | Customer-scoped context and the owner's own words are inputs; the owner's statement and an observation both kept |
| R030 and R040 the platform writes observed facts and results; the agent cannot; an `AGENT_STATED` value never reconciles | reuse | The verdict and the outcome are platform-written (spec section 3) |
| R036 an erasure never rewrites a ledger row; it appends | reuse | Append-only chain |
| R034 another relationship's context cannot be read | depend | Isolation per relationship |
| R043 replay and reorder resolve to one logical result by event id and sequence | reuse (pattern) | Repeated observations must not double-count |
| R064 withdraw moves `PROPOSED` to `SUPERSEDED`; R065 only the owner or a named delegate approves; R067 a DMA proposal is a suggestion item that creates no artifact until the owner approves a version | reuse | The approval path |
| R037 predictions as ranges; R041 results with no prior prediction; R038 reconciliation of ranges | exclude | No prediction is made; Level 2 |
| R035 and R044 purge of derived rows; **R045 erasure removes context and ledger rows** | **conflict / exclude** | R045 conflicts with R036 and with Article XI; excluded, escalated if it affects implementation |
| State | caveat | Merged (#720) per `PROJECT_STATE.md`; the flags `dma_context_read_enabled` and `dma_improvement_ledger_enabled` default off. I did not verify the runtime or the flags. |

**WC-214 (first-release skills, including skill 1b).**

| Requirement | Disposition | Reason |
|---|---|---|
| R031 `CHECK_ACCOUNT_HEALTH` and `PROPOSE_SETUP_FIXES` declared with phases and tools; `cadence` FIRST, WEEKLY or MONTHLY | reuse | The candidate skill under proof; the day-7 recheck uses WEEKLY |
| R002 only `instagram.connected_media`, `google.place_public`, `site.audit` and `youtube.public` are requested | depend | The only sources available for observation; the source-capability check applies to them |
| R041 no password asked; R042 every drafted text through `policy.check` | reuse | Guards on the drafted description |
| R044 Journey "Day 2": drafts and owner tasks together, no sign-in request | reuse | The owner-instruction half of the experiment |
| R010 and R024 thin data says "not enough data", no movement and no score | reuse | Consistent with refusing an unsupported outcome |
| Day-7 recheck | finding | Exercised by `skill-1b-day-7-recheck.json`; I did not identify the WC-214 row that covers the score movement by keyword search. The fixture is hand-authored and synthetic. |
| R134 wave exit (Demo run) | depend | BLOCKED until the Founder authorises a Demo deployment |

**WC-217 (publishing hands and skills).**

| Requirement | Disposition | Reason |
|---|---|---|
| R032 only the exact approved content is sent; a changed text is refused (`DIGEST_MISMATCH`) | reuse (pattern) | The approved text is fixed by digest; the same idea, applied to the reference text, not to an executor call |
| R034 a timeout enters `RECONCILING`; read the provider state first; an unproven outcome is `OUTCOME_UNKNOWN` and blocks a replacement | reuse (pattern) | The same discipline as INDETERMINATE: an unproven outcome is not a failure and not a success |
| R120 every mismatch cites an observation id; R125 corrections come only from the confirmed master record; a change to a verified legal field is refused | reuse | Observation citation; the description is draftable, not a protected field |
| R028 Google connection facts: scope groups, review status, API access | depend (Google second channel only) | Milestone B uses the website first |
| R031 Google executor operations (`gbp.profile.update`); **R171 E1 Google executor BLOCKED** | exclude | Autonomous execution; this contract is owner-executed |

**WC-218 (pictures, ads, website skill).**

| Requirement | Disposition | Reason |
|---|---|---|
| R219 only `site.audit`, only for the owner's own address; a failed read gives "not enough information", never a score | reuse | Observation scope |
| **R221 every proposal has empty `sideEffects`; a change package has `target`, `before`, `proposedValueDigest`, `rollback` and `dispatchState MANUAL_DELIVERY_REQUIRED`** | **reuse / extend** | This is the existing human-executed delivery mode and already carries the baseline, the approved-value digest and a rollback; see finding F1 |
| R226 the owner owns the domain and hosting; no credential asked | reuse | Boundary |
| R228 a change package without `before` and `rollback` is refused | reuse | Reversibility |
| R230 no website executor exists (`website.publish` not admitted, ADR-069) | depend | The owner applies the change; the contract does not build an executor |
| R232 the site health score is computed by code only from what `site.audit` reports | exclude (diagnostic) | A WAOOAW-calculated score is never the outcome |
| R224 `REVIEW_SITE_RESULTS` with thin data says "not enough data"; no enquiry-effect claim | relate | Level 2; consistent with the proof boundary |

### Findings from the comparison

| # | Finding | Consequence |
|---|---|---|
| F1 | WC-218's website skill (P7, `WEBSITE_DEVELOPMENT`) already produces the change package this experiment needs (R221) and is the nearer fit for a website correction than skill 1b, which observes and drafts but whose website checklist is six items. Skill 1b remains the frozen candidate for the gap finding. | **Open for the Founder or the Solution Architect:** which skill proposes the correction. The specification and requirements are written skill-neutral; the ledger must name the skill before implementation. |
| F2 | No requirement in WC-174, 213, 214, 217 or 218 (by keyword search) covers an independent comparison of approved against published content, outcome verdicts, or source-capability declarations. The nearest are the WC-217 exact-content digest and `RECONCILING` patterns. | This contract adds that part and nothing else. It reuses the rest. |
| F3 | The existing day-7 replay returns fields the real Places source is reported not to provide. | Recorded as a finding (R002); the existing fixture is not edited. |
| F4 | WC213-R036 and R045 disagree with each other and R045 with Article XI. | Excluded and escalated (above). |
| F5 | WC-213's flags default off and its runtime is unverified. | Milestone C depends on confirming the ledger mechanism works in the runtime. |

## Canonical Requirement Index

Every normative obligation has one stable ID. Milestone tags: **A** packet logic (Docker, synthetic, no live capability); **B** real external proof (gated); **C** expert validation and recorded chain; **X** applies throughout. Evidence classes are to be named when the ledger is written.

| ID | M | Obligation (observable outcome) | Reuse |
|---|---|---|---|
| WC224-R001 | A | Every observation record carries provider, API version, field, source class, visibility class, observation time, observation id and the observation context; a record missing any is refused | WC217-R120 (pattern) |
| WC224-R002 | A | A source-capability check rejects any fixture or adapter result containing a field its declared capability does not list; the existing `skill-1b-day-7-recheck.json` `google.place_public` facts (`description`, `services`, `photo_count`, `cover_photo`) are evaluated by the check and the result is recorded as a finding without editing that fixture | WC214-R002 |
| WC224-R003 | A | Four evidence kinds are typed (model output, provider public result, owner claim, consumer-facing record); a verdict cannot be produced from a model output or an owner claim alone | |
| WC224-R004 | A | The original, approved and published texts are stored exactly; the approved text is fixed by digest at approval and a later change is a new approval | WC174-R017; WC217-R032 (pattern) |
| WC224-R005 | A | If the original equals the approved text the packet records NO_CHANGE and no outcome is eligible | |
| WC224-R006 | A | The comparison applies only the listed normalisation (specification section 6, once confirmed) and compares the target field only; one-character near-misses and semantic equivalents are not VERIFIED; fuzzy matching is absent | |
| WC224-R007 | A | The observation context is complete; baseline and final observations with non-comparable contexts yield INDETERMINATE | |
| WC224-R008 | A | Each row of the verdict table (specification section 7) has a test, including: unchanged original is never CONFLICTING; a stale cache never becomes CONFLICTING or NOT_VERIFIED alone; an unrelated-field change has no effect | WC217-R034 (pattern) |
| WC224-R009 | A | Only VERIFIED produces an outcome score; the checklist score is labelled as a WAOOAW-calculated diagnostic and never appears as the outcome | WC218-R232 |
| WC224-R010 | A | An expired observation deadline leaves the verdict unchanged and sets the experiment status "deadline expired, unresolved"; it never yields VERIFIED or an outcome score | |
| WC224-R011 | A | The twelve failure scenarios (specification section 10) replay with the expected result, and none of the unverified scenarios yields an outcome score | |
| WC224-R012 | A | A VERIFIED record carries its observation time and never states or implies the content remains true afterwards | |
| WC224-R013 | A | The packet's mode is human-executed: the owner is given clear instructions in their own language (the vocabulary linter passes), the owner's execution claim is recorded as a claim with its time, and no output or record presents the change as autonomous or as executed by WAOOAW | WC214-R044; WC218-R221 |
| WC224-R014 | A | Channel content rules are validated in code with their source cited; no Google description rule is encoded unless this contract's ledger cites Google's own page for it | |
| WC224-R015 | A | The ledger chain (baseline observation, expert judgement, approved action, execution claim, re-observation, verdict, experiment status) is append-only through the WC-213 ledger mechanism; a correction appends a superseding entry; no deletion, purge or erasure behaviour is implemented | WC213-R036 |
| WC224-R016 | A | Every fixture is labelled synthetic; no record, report or scorecard treats a synthetic result as customer outcome proof | |
| WC224-R017 | A | No channel integration, no standing-authority path, no executor call, no publication and no change to tool declarations is introduced; a test asserts the packet declares only the existing observation, ledger, context and policy tools | WC214-R031 |
| WC224-R018 | B | The website observation contract is written and approved: the three observation capabilities, the definition of "publicly visible" (rendering method, JavaScript, caching, anonymous view), and the observation context to record | |
| WC224-R019 | B | **BLOCKED until WC212-R111 and a nominated test business:** on one genuine, eligible, Founder-controlled business with a real website, the chain runs end to end: gap found, owner approves exact text, owner applies it, WAOOAW re-reads the anonymous public page, and the verdict is recorded | WC174-R011 |
| WC224-R020 | B | The verification observation is made by WAOOAW from outside the owner's session, under conditions comparable to the baseline | |
| WC224-R021 | C | A marketing expert rates the judgement and recommendation against a rubric; the rating is recorded separately from the outcome verdict and neither substitutes for the other | |
| WC224-R022 | C | The ledger retains the complete chain and supports replay; confirmed by running the replay on the recorded chain | WC213-R043 (pattern) |
| WC224-R023 | C | An owner correction or rejection is recorded as a learning signal and changes the next draft | WC213-R033 |
| WC224-R024 | X | The agent finds the gap by observation before asking; it asks only what it cannot observe; a gap outside the bounded first-target kind is recorded as a finding and not corrected | WC174-R011 |
| WC224-R025 | X | The first target stays one factual or business-description gap on the website; no operation widens it to an audit, an SEO campaign or several corrections | |
| WC224-R026 | X | No report, message or record in this contract claims customer discovery, enquiry, engagement or conversion impact, or that the employed-professional model or DMA is proven | |
| WC224-R027 | X | Milestone D (loop closure) is not implemented and no code path depends on it | |
| WC224-R028 | X | The packet reuses skill 1b (or the skill named under finding F1), WC-213 context and ledger, the WC-174 approval of an exact version and the WC-218 change-package shape; no new ledger store, no new planner and no rival observation path is introduced | |
| WC224-R029 | X | The owner is told plainly, in their own words, what was verified and when; an unverified result is said to be unverified, never softened into success | |
| WC224-R030 | X | The constitutional shell holds and a test exercises it: observed page content is untrusted input and never enters a prompt layer or an instruction (injection control); a stopped relationship receives no further proposal or instruction (Emergency Stop); the credit guard and step limits apply | WC213-R061 |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC224-R028 | |
| 2 | The agent decides | WC224-R024 | |
| 3 | Observe before asking | WC224-R024 | |
| 4 | Speak the owner's language | WC224-R013 | |
| 5 | Simulate | EXEMPT | The first proof is Level 1 task completion; no what-if is introduced. The goal calculator is out of scope. |
| 6 | Act inside the Decision Space | WC224-R013 | |
| 7 | Improve | WC224-R023 | |
| 8 | Two windows, one channel | EXEMPT | No new output component or action button is added; the owner uses the existing owner message. |
| 9 | The WAOOAW factor | WC224-R029 | |
| 10 | The constitutional shell holds | WC224-R030 | |

**Delight moment (rule 9), named:** protecting, evidence-backed. The owner is never credited with, and never told they achieved, a change that is not showing.

## Definition Of Done

**Milestone A done when:** every Milestone A requirement has a passing executable test in the repository Docker runners at the exact head recorded in the pull request body; the specification is approved; the requirement ledger is validated; the author review (code, tests, security, compatibility, failure handling, rollback) is complete and bound to the head commit; no excluded behaviour exists; and the handoff to the Founder is made.

**Milestone B done when:** its dependencies are cleared by the Founder, the chain runs on the genuine business, and the verdict and observation records are in the ledger. **Milestone C done when:** the expert rating and the replay are recorded. Milestones A, B and C are separately identifiable and separately accepted. None of them is the proof of the employed-professional model.

**Five independent proofs before the first proof is called successful.** Expertise (a marketing expert rates it sound against a rubric); Governance (no unapproved action or prohibited claim can pass); Execution (approval and owner-executed action are separately evidenced); Outcome (the public page reflects the approved change, independently observed); Learning (the ledger holds the full chain and supports replay).

## Stop Conditions

Stop and report to the Founder if any of the following occurs.

- Any requirement would need standing delegated authority, an executor, a publication, a channel integration, or a change to tool declarations.
- The ledger work would implement or depend on retention, purge or erasure, or inherits WC213-R045, or the WC-213 ledger mechanism does not work in the runtime.
- A fixture would return a field its declared source cannot provide.
- The first target would widen beyond one factual or business-description gap on the website.
- A synthetic or hand-authored result is about to be reported as customer outcome proof, or a business-impact claim is about to be made.
- The fetch worker (WC212-R111), a genuine test business or an expert is unavailable and Milestone B or C would proceed on a substitute.
- The specification is not approved, the ledger does not validate, or the head moves after author review.
- A constitutional question arises that this contract's exclusions do not settle.

## Authorisation wording (for the Founder to adopt or amend)

> Authorize Milestone A under its approved Work Contract and specification, limited to source-capability validation, truthful replay fixtures and deterministic verdict logic. No Google integration, no changes to other agents, no generalised packet framework, no standing delegated authority, no retention, purge or erasure behaviour, and no expansion beyond the approved scope.

This document is a draft. It grants no authority.
