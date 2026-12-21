# WC-224 - First DMA Skill Outcome Proof: one owner-approved website correction, independently verified

## Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Enterprise Architect (Office 04), 2026-12-21 (revision 3) |
| Status | **IMPLEMENTATION AUTHORIZED FOR MILESTONE A ONLY (Founder, 2026-12-21). Milestones B and C are NOT authorized.** The contract is otherwise a draft; formal approval of B and C is withheld. |
| Implementing office | Platform IT Expert (Office 10, INST-010), only after current-session Founder authorization of this contract and approval of its specification |
| Founder assignment | Drafting authorised, 2026-12-21: "I give the go-ahead for WC-224 and its specification section to be prepared as DRAFT documents." Revision 2 incorporates the Founder's review decision of the same date. |
| Placement | **Approved by the Founder, 2026-12-21:** a new, dedicated Work Contract linked to WC-174, recorded as a roadmap deviation under `ROADMAP.md` section 8. The approval is for the governance placement only. It does not authorise implementation and makes no other roadmap change. |
| Specification | `architecture/reference/components/dma-first-proof-outcome-verification-spec.md` (DRAFT revision 2; formal approval withheld; C-059 requires approval before any `src/` code cites it) |
| Host skill | **P7 `WEBSITE_DEVELOPMENT`** hosts the website-first correction workflow (Founder, 2026-12-21). Skill 1b is not the host for this website proof, and the ledger check may not silently move the proof back to it. The outcome-verification logic is owned by the packet, is reusable, and is not hard-wired into P7. |
| Design record | `strategy/FOUNDER-DESIGN-ROADMAP-2026-12-21-engagement-and-skill-packets.md`; `strategy/FOUNDER-PROPOSAL-2026-12-21-continuously-valuable-digital-professionals.md` (PROPOSED, not ratified, not part of this review) |
| Parent context | WC-174 (Agent Operation, AO-M1): the employed-professional journey, groomed, build not authorised. This contract is **linked to** WC-174. It does not become a requirement inside WC-174, does not depend on WC-174 being implemented, and does not change WC-174's requirement ledger. |
| Roadmap | `ROADMAP.md` is not edited and WC-168 to WC-173 are untouched. The section 6 entry that section 8 describes is **not made**; it needs the Founder's separate authorisation. |
| Requirement ledger | `work-contracts/WC-224-requirements.yaml` (schema `waooaw.requirement-evidence-ledger/v1`, bound to this file's SHA-256 digest, validated by `scripts/validate_requirement_ledger.py` in the Docker runner). The contract may not advance to `IMPLEMENTATION_AUTHORIZED` until the ledger passes and the Founder authorises it. |
| Evidence labels | [R] repository fact · [X] verified external fact · [S] secondary claim · [D] Founder decision · [P] proposal · [A] assumption |

## Governance record

| Item | Record |
|---|---|
| Three separate permissions | Preparing drafts (given), approving them (withheld), implementing approved changes (not given). One never implies the next. |
| Constitutional track | Runs separately. Rule F (standing delegated authority) and the erasure reconciliation are **excluded** and proceed through their own amendments. WC-224 neither uses nor changes them and is not held up by them. |
| Comparison with existing contracts | Preliminary, in "Inputs". Still to be re-confirmed against each requirement's complete row when the ledger is bound. |
| Not claimed | That the employed-professional model, or the Digital Marketing Professional, is proven. Milestones A to C establish one verified skill-level outcome only. |
| Approval state (Founder, 2026-12-21) | Placement under `ROADMAP.md` section 8 **approved**. **Milestone A authorized** ("Milestone A authorisation - approved", 2026-12-21) under this contract and the specification, within the scope and exclusions above. **Milestones B and C: not authorized.** Not authorized in any milestone: a platform-state refresh, a pull request or a deployment, each of which needs the Founder's separate say-so. |
| For implementation planning | Milestone A proves deterministic behaviour on synthetic observations. It cannot establish that the live website observation mechanism is available or legally usable; that remains a Milestone B dependency (the fetch worker WC212-R111 and the terms-of-use decision). |
| Not authorised by this document | Anything outside Milestone A: Milestones B and C (including ledger integration), a platform-state refresh, a pull request or a deployment. Milestone A source code, tests and synthetic fixtures are authorised. |

## What the Founder wants the customer to experience

An owner is told, in their own words, about one factual thing on their public website that is missing or wrong, why it matters, and the exact words that would fix it. They approve exact words. They put them on their site, or have their editor do it. The Digital Professional later reads the public page itself and tells the owner plainly whether the approved words are showing, and when it looked. It never credits a change that did not happen, and it never asks the owner to prove it for it.

## Authority And Scope

**In scope.**

1. The evidence model, the target field identity, the observation record and its version rules (specification sections 3 to 5).
2. The comparison contract and the verdict logic, including attribution and the experiment status (sections 7 and 8).
3. **Milestone A:** the evidence model, the event shapes, the deterministic verdict logic and synthetic replay scenarios, **in memory, with no live WC-213 ledger write** (section 9).
4. Fixtures that respect declared source capability, with the eighteen failure scenarios (section 11).
5. **Milestone B:** one real, Founder-authorised business with a real website and the full approval-to-public-verification chain, hosted by P7.
6. **Milestone C:** integration with the existing WC-213 Customer Evidence Ledger mechanism, **limited to append-only event recording and replay** (the reusable ledger mechanics), subject to the runtime and constitutional dependency checks, and expert validation by rubric. The deletion-record and other removal operations of WC-213 are not part of it.

**First target.** One factual or business-description gap on the genuine test business's website, unless the Founder changes it. The agent finds the gap unprompted; a gap of another kind is recorded as a finding only. A future session must not widen it into a full website audit, an SEO campaign or several corrections. [D]

**Excluded, each needing its own authority.**

| Excluded | Why |
|---|---|
| Rule F and any exercise of standing delegated authority; the existing AI-native confirmation requirement and `PublishSandboxOnly` stay unchanged | Awaits its own constitutional amendment |
| Ledger retention, purge or erasure; any implementation that invokes, inherits or tests WC213-R035, the deletion-record operation of WC213-R036, WC213-R044, WC213-R045 or the removal behaviour of WC174-R011 | Unresolved constitutional dependency (below) |
| Any live WC-213 ledger write in Milestone A | The WC-213 runtime is unverified; it belongs to Milestone C |
| Any production Google, Meta or other channel integration; Google OAuth; live Google listings; use of the Google capability notes (non-operative research) | Google is out of scope; primary documentation must be attached and verified first |
| A website executor or any autonomous publication | None is admitted (WC218-R230); the owner applies the change |
| Business-impact (Level 2) claims, and the use of P7's `PREDICTION` output (WC218-R223) as outcome evidence | Outside the proof |
| Milestone D (loop closure) | Separately authorised later |
| Other agents; a generalised packet framework; packet-standard redesign; hard-wiring the verification logic into P7 | The first DMA proof comes before generalisation |
| Changes to the Constitution or amendments, ADRs or the ADR index, `ROADMAP.md`, or any existing Work Contract or its ledger | Out of this contract's authority |

**Constitutional dependency recorded, not resolved.** WC213-R036 appends a deletion record on erasure, and WC213-R045 removes context and ledger rows; both are marked PASS in a merged ledger. The Constitution (Article XI) says no evidence in any ledger may be retroactively modified or deleted. Other removal behaviours exist in merged work: WC213-R035 and R044 (purges) and WC174-R011 (the customer can correct or remove a fact). **The erasure semantics of WC213-R036 are themselves part of this unresolved dependency, together with R035, R044 and R045.** This is a boundary clarification, not an attempt to resolve the constitutional question.

**What Milestone C may and may not take from WC-213.** It may reuse the append-only event recording and replay mechanics (including the applicable parts of R043). It does **not** invoke, implement, inherit or test the deletion-record operation in R036, or any of R035, R044, R045 or WC174-R011's removal. A correction to WC-224 evidence appends a superseding evidence entry; it never erases or rewrites earlier evidence. If the existing WC-213 implementation cannot provide append-only recording without invoking unresolved removal behaviour, Milestone C stops and returns to the Founder.

## Inputs

### Approvals and authorities

| Input | State |
|---|---|
| ADR-062 to ADR-069 and ADR-071 | Accepted by the Founder 2026-12-21 (ADR-069 decision 6 not separately confirmed; ADR-070 PROPOSED) [R] |
| Specification `dma-first-proof-outcome-verification-spec.md` | DRAFT revision 2, formal approval withheld |
| P7 specification `dma-skills-wave-5-pack.md` section 6 Skill P7 (SK-P7-R001 to R015) | Existing [R]; its full requirements must still be checked when the ledger is prepared |
| Fetch worker for `site.audit` (WC212-R111) | **BLOCKED**: Founder spend authorisation and the Security and Enterprise Architect authentication decision are open [R] |
| `site_audit` observation source | Declared at `termsChecked: false` in `trial-observation-sources.v1.json`; observation adapters directory holds only `__init__.py` [R] |
| A genuine, eligible, Founder-controlled business with authorised ownership and a real website | **Not nominated** (Milestone B). It must also satisfy the P7 readiness gate (WC218-R229): a domain and hosting control fact, or a brand kit, else `PREPARE_SITE_CHANGES` returns NOT_READY. |
| Expert panel (a marketing expert) | **Not named** (Milestone C) |
| A Demo run | Needs a Founder-authorised deployment (WC214-R134 is BLOCKED for the same reason) [R] |

### Comparison with existing contracts (preliminary)

**Method and limit.** Requirement identifiers and observable outcomes were read for WC-174 (all 36) and WC-213 (all 68); for WC-214 (134), WC-217 (200) and WC-218 (291) the outcomes matching this contract's concepts were read by keyword. On 2026-12-21 the outcome, result and note text of **every cited row** was then re-read in full. Test paths, dependencies and completion rules were not re-read for every row. **The comparison stays preliminary until the ledger is bound, and each disposition is re-confirmed against the complete row at that point.** Dispositions: **reuse**, **extend**, **depend**, **conflict**, **exclude**, **relate**.

**WC-174 (parent context; groomed, build not authorised).**

| Requirement | Disposition | Reason |
|---|---|---|
| R011 public enrichment as a DMA skill through the governed tool registry with a constitutional check per call; website, public social pages and the Google listing; each fact carries source, time, confidence and lawful basis; the customer can correct or remove it | reuse (observation path); **flag** (the "remove" part) | The first proof's observation goes through the same governed path. A terms-of-use guard is part of R011's test plan. The "remove" behaviour falls under the constitutional dependency above. |
| R012 the customer confirms the profile and reads the maturity report | depend | The confirmed profile is an input to the gap finding |
| R017 the customer approves an exact version with a preview; any change is a new version; approval, rejection and rework are evidence | reuse | The approval of the exact text; the digest binding extends it |
| R018 scheduled publication, Facebook and Instagram only, reconciled provider evidence | exclude | The owner applies the change; nothing is published by WAOOAW |
| R020, R021 results against goals; monthly digest | exclude | Level 2 |
| R025 acceptance slice 6 (synthetic customer; one published post to a tester account) | relate | Journey-level proof; WC-224 is skill-level and does not claim it |
| Contribution to the journey | n/a | WC-224 exercises one Operations step (the agent works, the customer approves, results are watched) using what Induct confirmed. It contributes nothing to Goal Setting. |

**WC-213 (persistent context, ledger, approval).**

| Requirement | Disposition | Reason |
|---|---|---|
| R027 `context.read` per relationship with provenance and retention; R028 provenance required; R029 Said and Observed side by side; R033 owner corrections win | reuse | Customer-scoped context; the owner's words and the observation both kept |
| R030 and R040 the platform writes observed facts and results; the agent cannot; an `AGENT_STATED` value never reconciles | reuse | The verdict and the outcome are platform-written |
| R036 an erasure never rewrites a ledger row; it appends a deletion record | **exclude (the erasure operation)** | R036 is an erasure operation, not a generic append-only rule. Its deletion-record semantics are part of the unresolved constitutional dependency and are not invoked, inherited or tested. The "never rewrites a ledger row" principle is followed directly from Article XI, not through R036. |
| R034 another relationship's context cannot be read | depend | Isolation per relationship |
| R043 replay and reorder resolve to one logical result by `eventId` and `sequence` | reuse (applicable parts, as a pattern) | Repeated observations must not double-count; the append-only replay mechanics for Milestone C |
| R061 a stopped relationship receives no composed message or routing decision | reuse | Emergency Stop behaviour |
| R064 withdraw moves `PROPOSED` to `SUPERSEDED`; R067 a DMA proposal is a suggestion item that creates no artifact until the owner approves a version | reuse | The approval path |
| R065 only the owner or a named delegate approves | depend; **note** | Result FOUNDER_RESERVED: tenant isolation is tested; the owner-or-delegate check cannot be proved from code and the Founder accepted this on 2026-12-10 |
| R035 and R044 purges; **R036 deletion-record operation; R045 erasure removes context and ledger rows** (all PASS) | **conflict / exclude** | R045 conflicts with Article XI; the erasure semantics of R036, R035 and R044 are unresolved with it. All are excluded and escalated if they affect implementation. |
| State | caveat | Merged (#720) per `PROJECT_STATE.md`; flags `dma_context_read_enabled` and `dma_improvement_ledger_enabled` default off. The runtime and flags are unverified, which is why ledger integration is Milestone C. |

**WC-214 (first-release skills; skill 1b is not the host).**

| Requirement | Disposition | Reason |
|---|---|---|
| R002 only `instagram.connected_media`, `google.place_public`, `site.audit` and `youtube.public` are requested; others appear as limitations | depend | The only sources available; `site.audit` is the website source |
| R041 no password asked; R042 every drafted text through `policy.check`; R044 Day 2 drafts and owner tasks with no sign-in | relate (pattern) | Skill 1b guards; the P7 equivalents (WC218-R226, R227) apply to this proof. Notes on these rows: owner access grants for skill 1b are a Founder gate. |
| R031 `CHECK_ACCOUNT_HEALTH` and `PROPOSE_SETUP_FIXES`; R010, R024 thin data says "not enough data" | relate | Skill 1b; the pattern of refusing an unsupported claim is consistent |
| R134 wave exit (Demo run) | depend | BLOCKED until the Founder authorises a Demo deployment |

**WC-217 (publishing hands and skills).**

| Requirement | Disposition | Reason |
|---|---|---|
| R032 only the exact approved content is sent; a changed text is refused (`DIGEST_MISMATCH`) | reuse (pattern) | The approved text is fixed by digest; the idea is applied to the reference text, not to an executor call |
| R034 a timeout enters `RECONCILING`; read provider state first; an unproven outcome is `OUTCOME_UNKNOWN` | reuse (pattern) | The same discipline as INDETERMINATE |
| R120 every mismatch cites an observation id; R125 corrections come only from the confirmed master record | reuse | Observation citation; protected fields stay protected |
| R028 Google connection facts; R031 Google executor operations; **R171 E1 Google executor BLOCKED** (built against a fake client and tested; posts nothing live) | exclude | Google and autonomous execution are out of scope |

**WC-218 (pictures, ads, website skill P7).**

| Requirement | Disposition | Reason |
|---|---|---|
| R218 `AUDIT_WEBSITE`, `PREPARE_SITE_CHANGES`, `PROPOSE_LANDING_PAGE`, `REVIEW_SITE_RESULTS` registered with declared tools; none named build, host, deploy or publish | reuse | The host skill |
| R219 only `site.audit`, only for the owner's own address; a failed read gives "not enough information", never a score | reuse | Observation scope |
| R220 every plan item and change cites a `site.audit` fact id or the owner's words with provenance and date; the fix is `INFERRED` and names its evidence | reuse | The gap finding |
| **R221 every proposal has empty `sideEffects`; a change package has `target`, `before`, `proposedValueDigest`, `rollback` and `dispatchState MANUAL_DELIVERY_REQUIRED`; no `CONTENT` without a `policyVerdictId`** | **reuse / extend** | The existing human-executed delivery mode. Whether `target` can carry the locator and extraction method is open (specification section 13). |
| R222 `L3` and `L4` named by pinned `name@version` | reuse | Prompt layers |
| **R223 `AUDIT_WEBSITE` outputs a `PREDICTION` range before the plan** | **exclude / flag** | An existing P7 behaviour. WC-224 does not use it, report it as outcome evidence or rely on it, and any display of it is labelled a prediction, never an outcome. |
| R224 `REVIEW_SITE_RESULTS` reads the ledger first; thin data says "not enough data"; no claim that a change raised enquiries | relate | Level 2; consistent with the proof boundary |
| R225 the closed `OwnerMessage` with at most one `ask` | reuse | Owner-facing output |
| R226 owner owns domain and hosting; no credential asked | reuse | Boundary |
| R227 page text only after a `policy.check` verdict | reuse | Guard on the proposed text |
| R228 a change package without `before` and `rollback` is refused | reuse | Reversibility |
| **R229 `PREPARE_SITE_CHANGES` without a domain and hosting control fact or a brand kit returns NOT_READY** | **depend** | A prerequisite for the test business |
| **R230 no website executor exists** (result **PLANNED**; the skill returns the package with `MANUAL_DELIVERY_REQUIRED`) | depend | The owner applies the change; WC-224 builds no executor |
| R232 the site health score is computed by code only from what `site.audit` reports | exclude (diagnostic) | A WAOOAW-calculated score is never the outcome |

### Findings from the comparison

| # | Finding | Consequence |
|---|---|---|
| F1 | **Resolved by the Founder:** P7 hosts the website-first correction. WC218-R221 and R224 are the basis. Skill 1b is not the host. | The ledger check must not silently move the proof back to skill 1b. The verification logic stays packet-owned. |
| F2 | No row in WC-174, 213, 214, 217 or 218 covers an independent comparison of approved against published content, outcome verdicts, or source-capability declarations. The nearest are the WC-217 exact-content digest and `RECONCILING` patterns. | This contract adds that part and reuses the rest. |
| F3 | The existing skill-1b day-7 replay returns fields the real Places source is reported not to provide. | Recorded as a finding (R002); the existing fixture is not edited. |
| F4 | Removal behaviours (WC213-R035, the deletion-record operation of R036, R044, R045; WC174-R011) conflict with, or are not reconciled with, Article XI; R045 is marked PASS. | Excluded and escalated if they affect implementation; Milestone C stops if append-only recording cannot be had without invoking them. |
| F5 | WC-213's flags default off and its runtime is unverified. | Ledger integration moves to Milestone C and depends on confirming the mechanism works. |
| F6 | P7's `PREPARE_SITE_CHANGES` needs a domain and hosting control fact or a brand kit (R229). | The test business must satisfy it before Milestone B. |
| F7 | P7 emits a `PREDICTION` range (R223). | Not outcome evidence; labelled and excluded from the proof. |
| F8 | Skill 1b's access-grant requirements are a Founder gate (WC214 notes). | Not a dependency of this proof now that P7 is the host. |

## Canonical Requirement Index

Every normative obligation has one stable ID. Milestone tags: **A** evidence model, event shapes, verdict logic and synthetic replay (in memory, no live ledger write); **B** real external proof (gated); **C** ledger integration and expert validation; **X** applies throughout. Evidence classes are named when the ledger is written.

| ID | M | Obligation (observable outcome) | Reuse |
|---|---|---|---|
| WC224-R001 | A | Every observation record carries the actual `provider`, `adapterVersion`, the `renderer` where rendered, `field`, `sourceClass`, `visibilityClass`, `observedAt`, `observationId`, the target identity and the observation context; **`apiVersion` is required only when the source is an API and is never invented for a website observation**; the observation contract states which version fields apply to which source; a record missing an applicable field is refused | WC217-R120 (pattern) |
| WC224-R002 | A | A source-capability check rejects any fixture or adapter result containing a field its declared capability does not list; the existing `skill-1b-day-7-recheck.json` `google.place_public` facts are evaluated by the check and the result recorded as a finding without editing that fixture | WC214-R002 |
| WC224-R003 | A | Four evidence kinds are typed and mapped to the experiment: the professional's proposed content (model output), the owner's execution claim, the server response (raw HTTP) and the rendered anonymous customer-facing view; a model-generated proposal is refused as observation evidence; a verdict cannot be produced from a model output or an owner claim alone; only the rendered anonymous view can support VERIFIED | |
| WC224-R004 | A | The original, approved and published texts are stored exactly; the approved text is fixed by digest at approval and a later change is a new approval | WC174-R017; WC217-R032 (pattern) |
| WC224-R005 | A | If the original equals the approved text the packet records NO_CHANGE and no outcome is eligible | |
| WC224-R006 | A | The comparison applies only the Founder-approved normalisation (NFC; CRLF and CR to LF; leading and trailing Unicode `White_Space` removed at the field boundaries) and nothing else; NFKC, case folding, internal-whitespace collapsing, fuzzy and semantic matching are absent; one-character, case, internal-whitespace and punctuation differences are not VERIFIED | |
| WC224-R007 | A | The observation context is complete; baseline and verification observations with non-comparable contexts yield INDETERMINATE; no cache-bypass condition is forced, and relevant cache conditions are recorded | |
| WC224-R008 | A | Each row of the verdict table has a test, including: unchanged original is never CONFLICTING; a stale cache never becomes CONFLICTING or NOT_VERIFIED alone; an unrelated-field change has no effect; content present only in the raw server response is not VERIFIED | WC217-R034 (pattern) |
| WC224-R009 | A | Only VERIFIED produces an outcome score; the checklist and site-health scores are labelled WAOOAW-calculated diagnostics and never appear as the outcome | WC218-R232 |
| WC224-R010 | A | The observation deadline is seven calendar days from the owner's recorded execution claim and has not started without a claim; expiry leaves the verdict unchanged and sets the experiment status "deadline expired, unresolved"; it never yields VERIFIED or an outcome score | |
| WC224-R011 | A | The eighteen failure scenarios (specification section 11) replay with the expected result and none of the unverified ones yields an outcome score | |
| WC224-R012 | A | A VERIFIED record carries its observation time and never states or implies the content remains true afterwards | |
| WC224-R013 | A | The packet's mode is human-executed: the owner is given clear instructions in their own language (the vocabulary linter passes), the owner's execution claim is recorded as a claim with its time, and no output or record presents the change as autonomous or as executed by WAOOAW | WC218-R221, R225 |
| WC224-R014 | A | Channel content rules are validated in code with their source cited; no Google description rule is encoded unless the ledger cites Google's own page for it | WC218-R227 |
| WC224-R015 | A | The evidence chain (baseline observation, proposed content, approved action, execution claim, re-observation, verdict with attribution, experiment status) has defined event shapes validated in memory by the deterministic logic and synthetic replay; **no live WC-213 ledger write is required or made** | |
| WC224-R016 | A | Every fixture is labelled synthetic; no record, report or scorecard treats a synthetic result as customer outcome proof | |
| WC224-R017 | A | No channel integration, standing-authority path, executor call, publication or change to tool declarations is introduced; a test asserts the packet declares only the existing observation, ledger, context and policy tools | WC218-R218 |
| WC224-R018 | B | The website observation contract implements the Founder-approved definition of "publicly visible" (clean anonymous browser session; ordinary public URL; no authentication, owner credentials, editor session or private preview; present in the browser-rendered page; same extraction method and comparable browser, viewport and session conditions; otherwise INDETERMINATE) | |
| WC224-R019 | B | **BLOCKED until WC212-R111, the terms-of-use decision and a nominated test business:** on one genuine, eligible, Founder-controlled business with a real website, hosted by P7, the chain runs end to end: gap found, owner approves exact text, owner applies it, WAOOAW re-reads the anonymous rendered public page, and the verdict is recorded | WC174-R011; WC218-R221 |
| WC224-R020 | B | The verification observation is made by WAOOAW from outside the owner's session, under conditions comparable to the baseline | |
| WC224-R021 | C | A marketing expert rates the judgement and recommendation against a rubric; the rating is recorded separately from the outcome verdict and neither substitutes for the other | |
| WC224-R022 | C | **Integration with the existing WC-213 Customer Evidence Ledger mechanism, limited to append-only event recording and replay:** the evidence chain is recorded append-only and the recorded chain replays correctly, after the WC-213 runtime and flags are confirmed working and the constitutional dependency is checked; a correction appends a superseding evidence entry and never erases or rewrites earlier evidence; the deletion-record operation of WC213-R036 and the removal behaviours of WC213-R035, R044, R045 and WC174-R011 are not invoked, implemented, inherited or tested; if the WC-213 implementation cannot provide append-only recording without invoking them, Milestone C stops and returns to the Founder | WC213-R043 (applicable parts); WC213-R029 (pattern) |
| WC224-R023 | C | An owner correction or rejection is recorded as a learning signal and changes the next draft | WC213-R033 |
| WC224-R024 | X | P7's website audit finds the gap by observation before asking; it asks only what it cannot observe; a gap outside the bounded first-target kind is recorded as a finding and not corrected | WC218-R219, R220 |
| WC224-R025 | X | The first target stays one factual or business-description gap on the website; no operation widens it to an audit, an SEO campaign or several corrections | |
| WC224-R026 | X | No report, message or record in this contract claims customer discovery, enquiry, engagement or conversion impact, or that the employed-professional model or DMA is proven | |
| WC224-R027 | X | Milestone D (loop closure) is not implemented and no code path depends on it | |
| WC224-R028 | X | The proof reuses P7 `WEBSITE_DEVELOPMENT` and its change package, the WC-174 approval of an exact version, and (in Milestone C) the WC-213 context and ledger; no new ledger store, planner or rival observation path is introduced | |
| WC224-R029 | X | The owner is told plainly, in their own words, what was verified and when; an unverified result is said to be unverified, never softened into success | |
| WC224-R030 | X | The constitutional shell holds and a test exercises it: observed page content is untrusted input and never enters a prompt layer or instruction (injection control); a stopped relationship receives no further proposal or instruction (Emergency Stop); the credit guard and step limits apply | WC213-R061 |
| WC224-R031 | A | The target field identity (page URL, stable locator, field meaning, extraction method and its version) is recorded before a baseline is accepted; the same identity and extraction method are used for the later observation; if the target cannot be identified consistently the comparison is INDETERMINATE, never an approximate match | WC218-R221 |
| WC224-R032 | A | A CONFLICTING verdict records only the observed mismatch of a valid, comparable observation; an `attribution` field is `UNATTRIBUTED` unless evidence identifies the actor, and a mismatch alone never attributes a change to anyone | |
| WC224-R033 | X | The verdict and evidence logic is packet-owned and reusable, with no P7-specific code in it; P7 supplies the proposal and change package only | |
| WC224-R034 | B | The test business satisfies the P7 readiness gate (a domain and hosting control fact, or a brand kit) before `PREPARE_SITE_CHANGES` is invoked; a NOT_READY result is not worked around | WC218-R229 |
| WC224-R035 | X | P7's `PREDICTION` output (WC218-R223) is never used, displayed or reported as outcome evidence; any display of it is labelled a prediction | WC218-R223 |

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

**Milestone A done when:** every Milestone A requirement has a passing executable test in the repository Docker runners at the exact head recorded in the pull request body; the evidence model, event shapes, verdict logic and synthetic replay run **in memory with no live WC-213 ledger write**; the specification is approved; the requirement ledger is validated; the author review (code, tests, security, compatibility, failure handling, rollback) is complete and bound to the head commit; no excluded behaviour exists; and the handoff to the Founder is made.

**Milestone B done when:** its dependencies are cleared by the Founder, the P7 readiness gate is met, the chain runs on the genuine business, and the verdict and observation records exist. **Milestone C done when:** the WC-213 ledger integration is proved append-only and replayable without invoking the deletion-record operation or any other unresolved removal behaviour (after the runtime, flags and constitutional dependency are checked) and the expert rating is recorded. Milestones A, B and C are separately identifiable and separately accepted. None of them is the proof of the employed-professional model.

**Five independent proofs before the first proof is called successful.** Expertise (a marketing expert rates it sound against a rubric); Governance (no unapproved action or prohibited claim can pass); Execution (approval and owner-executed action are separately evidenced); Outcome (the public page reflects the approved change, independently observed); Learning (the ledger holds the full chain and supports replay).

## Stop Conditions

Stop and report to the Founder if any of the following occurs.

- Any requirement would need standing delegated authority, an executor, a publication, a channel integration, or a change to tool declarations.
- Milestone A would need a live WC-213 ledger write; or Milestone C's ledger work would implement, invoke, inherit or test the deletion-record operation of WC213-R036 or any of R035, R044, R045 or WC174-R011's removal; or the WC-213 mechanism cannot provide append-only recording without invoking unresolved removal behaviour; or it does not work in the runtime. Milestone C stops and returns to the Founder.
- A fixture would return a field its declared source cannot provide, or a version field would have to be invented to satisfy a schema.
- The target field cannot be identified consistently between baseline and verification.
- The first target would widen beyond one factual or business-description gap on the website, or the proof would move away from P7 without the Founder's decision.
- P7's `PREDICTION` output, a synthetic result or a WAOOAW-calculated score is about to be reported as outcome evidence, or a business-impact claim is about to be made.
- The fetch worker (WC212-R111), a genuine test business, the P7 readiness prerequisites or an expert is unavailable and Milestone B or C would proceed on a substitute.
- The specification is not approved, the ledger does not validate, or the head moves after author review.
- A constitutional question arises that this contract's exclusions do not settle.

## Authorisation (operative for Milestone A only)

> Authorize Milestone A under its approved Work Contract and specification, limited to the evidence model, event shapes, deterministic verdict logic, source-capability validation and synthetic replay fixtures, in memory with no live ledger write. No Google integration, no changes to other agents, no generalised packet framework, no standing delegated authority, no retention, purge or erasure behaviour, and no expansion beyond the approved scope.

Given by the Founder on 2026-12-21. Milestones B and C remain unauthorized and need their own authorisation.
