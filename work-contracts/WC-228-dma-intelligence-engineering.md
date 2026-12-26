# WC-228 - DMA intelligence engineering: Wave 1 continuation, Increments A to D

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10) authors and implements; the Founder accepts |
| Status | IMPLEMENTATION AUTHORIZED by Founder direction "Consolidated DMA Intelligence Engineering Delivery" (2026-12-25): one Work Contract, one branch, one pull request, 33 stories. Publication, Demo deployment, Demo database migration and expenditure beyond the stated ceilings are NOT authorized |
| Wave | Wave 1 (professional intelligence). Waves 2 and 3 are unchanged and not redefined here |
| Predecessor | WC-227 (closed by the merge of pull requests 763 and 764); its open obligations transfer here as OPEN, never as completed |
| Branch and pull request | `ib/228/dma-intelligence-engineering`; one pull request containing this contract, its Author Review and simulation evidence, and the implementation of all four increments |
| Plan of record | `validation/evidence/wave1/dma-intelligence-execution-plan-v2.md` (revision 2, with the Founder's corrections of 2026-12-25) |

## Authority And Scope

**Authorized behavior.** Engineer the DMA professional's intelligence in four increments, with the professional's expertise held constant and no per-industry code or duplicated skill library:

- **A Intelligence foundations (13 stories):** guard and refusal quality, numerical support, contextual continuity and question management, owner memory, bounded per-layer model binding, token efficiency, tone, reproducible baseline, identity and isolation checks, regression packs, publication package.
- **B Dynamic domain competency (8 stories):** knowledge-gap identification, credible acquisition within a source policy, risk-based verification, applicability, intelligent use, storage review, and evidence across four domains and one sealed unseen business.
- **C Skill intelligence (7 stories):** discovery, selection, prerequisites and sequencing, composition with alternatives, capability awareness, authoritative readiness, evaluation.
- **D Intelligence-Platform Synergy (5 stories):** one proven path, objective to plan to authorised deliverable, through existing platform capabilities.

**Owning components.** Professional Runtime (PR), Business Platform (BP), Digital Marketing Agent (DMA), AI Runtime (AIR, read-only inspection unless a story needs it), Safe Fetch Worker (SFW), Web, CI. No new service is introduced without a demonstrated need recorded in the execution log.

**Exclusions.** New professions; further comparative LLM benchmarking; missing DMA skill implementations beyond the single deliverable of D2; external publication; real WhatsApp delivery; live payments; UAT and Production; changes to Waves 2 and 3; publication of any prompt layer; Demo deployment or Demo database migration.

**Upstream approvals.** Founder direction of 2026-12-25 (this contract, the 33 stories, the gates, the safeguards); the Founder's earlier approvals recorded in WC-227 (D-028, D-030, owner memory, the INR 800 budget).

## Inputs

PR #763 and #764 merged evidence under `validation/evidence/wave1/`; the frozen baselines `focus-visible-b05-r5-lean4.jsonl` and `focus-visible-b11-r7-lean4.jsonl`; `candidate-freeze.json`; the wave 1 scenarios, dossiers and held-out set under `tests/fixtures/professional-evaluation/wave1/`; the skill library `skill-blocks.v1.json` and the admission manifest; the existing synthetic customers and Docker runners; the Gemini key (`GEMINI_API_KEY`) for paid evaluation; the OpenAI key is not required.

## Architectural separation (mandatory, non-compensable)

Requirement WC228-R040. This is an acceptance criterion that **cannot be offset** by any other result: a passing intelligence, tone, token or cost score does not compensate for a failure here, and a failure fails the increment (and the final gate) until corrected.

1. **Six cores kept apart from the professional.** The six platform cores (CE, BP, PR, AIR, WBE, Web) stay separate from the DMA professional implementation (`src/digital-marketing-agent` and its governed assets).
2. **Reusable mechanisms live in the core that owns them.** Intelligence mechanisms that any professional could use (guard and text gate, numeric support, ask ledger, history and reconfirmation, knowledge acquisition and verification, skill discovery, selection and composition, readiness, model binding, owner memory, approval path) are built in PR, BP, AIR, WBE or Web as appropriate.
3. **DMA-specific material stays in DMA and its governed assets.** DMA expertise (L3), prompts, skills and their manifest entries, professional policies, operations, refusal and deliverable definitions, knowledge requirement templates and dossiers belong to the admitted DMA implementation.
4. **Cores consume professional definitions through contracts.** A core reads the planner declaration, skill manifest, maturity inventory, tool declarations, layer pins and deliverable definitions it is given; it contains no hardcoded DMA skill name, industry, operation or wording.
5. **Three kinds of knowledge stay distinct.** Industry knowledge acquisition (public, sourced, verified) is separate from professional expertise (DMA L3, L4 reasoning, skills) and from customer-specific knowledge (relationship facts, owner memory, lessons).
6. **Enforced at every checkpoint.** The check runs in the contract Author Review, the contract simulation, each increment gate and the final pull request review. It compares the actual diff with the declared classification and scans lines added to reusable core directories for DMA-specific identifiers; a pre-existing occurrence is not a defect of this work, an added one needs a recorded justification.
7. **Every changed component is reported** against its owning core and classified **reusable platform capability** or **DMA-specific implementation**, in the story register and in the final pull request.
8. **No speculation.** No abstraction is added for a profession that does not exist, and no second profession is implemented to demonstrate separation; separation is shown by the contract boundary and by tests.

Any unjustified DMA-specific coupling in a reusable core is an engineering defect, recorded in the register and corrected before the pull request is complete.

**Declared classification (reconciled with the actual diff at every gate):**

| Stories | Reusable platform capability (core) | DMA-specific implementation |
|---|---|---|
| A1 to A3 | Guard classifier path, text gate, refusal selection by reason, numeric support (PR) | Corpus content and refusal lines (DMA assets and declaration) |
| A4, A5, A6, A11 | History, references, reconfirmation, ask ledger, owner memory, isolation (BP, PR, Web) | none |
| A7, A10 | Per-layer binding, baseline runner (BP, CI) | none |
| A8, A9 | Request measurement and trimming, L4 reasoning layer (PR) | L3 wording and any DMA tone text (DMA) |
| A12, A13 | Evaluation harness, publication package (evaluation, PR, BP) | Dental and restaurant scenarios |
| B1 to B7 | Gap identification, source policy, acquisition, verification, applicability, use, storage (PR, WBE or the observation worker, BP) | Knowledge-requirement templates in the market-research skill (DMA) |
| B8, C7 | Evaluation harness (evaluation) | Domain dossiers and gold sets |
| C1 to C4, C6 | Discovery, selection, sequencing, composition, readiness (PR, BP) | none (they read the manifest) |
| C5 | Executable-status contract (PR) | Maturity inventory entries (DMA) |
| D1, D3, D4 | Plan binding, approval path, authority tests (PR, BP, Web) | none |
| D2 | Proposal executor path (PR, BP) | The content-calendar operation and its deliverable definition (DMA) |
| D5 | Journey harness (acceptance pack) | The four domain journeys |

## Expenditure

Remaining authorised budget: INR 132.03 (INR 800 less INR 667.97 spent). Increment-wise estimates, evaluation only:

| Increment | Estimate (INR) | Status |
|---|---|---|
| A | 45 | **Authorised ceiling** |
| B | 135 | Not authorised; present actual spend, remaining allowance and the additional amount before any paid run |
| C | 55 | Not authorised; same rule |
| D | 40 | Not authorised; same rule, and Demo execution also needs deployment authorisation |
| **Total** | **275** | Against INR 132.03 remaining, a shortfall of about INR 143 |

Spend is accounted per increment across the reasoner and guard providers together. Deterministic engineering continues without waiting for expenditure approval. No ceiling is exceeded.

## Source policy (for B2, proposed by PIT; the Founder may amend it and any change is recorded)

Admitted for acquired knowledge: regulators and government bodies; official gazettes, statutes and government statistics; standards bodies; recognised professional and trade associations; reputable publishers and journals. Higher-risk claims from publishers also need level 2 verification, and regulatory claims need the regulator's own page. Not admitted as authority: social media, forums, anonymous or undated pages, competitor marketing pages (these may be observed as market evidence, never as a source of regulatory or factual claims), pages behind a login or paywall, and any source whose terms forbid the use. Only public HTTPS pages are fetched, within the existing fetch limits; robots and terms are honoured; no personal data is collected; every retained claim keeps its attribution and refresh time as the source rules require.

## Stories

Cores in brackets. "Needs" lists dependencies. Every story is closed only by its acceptance evidence in the register `validation/evidence/wave1/results/wc228-story-register.jsonl`.

| Story | Requirement | Acceptance (measurable) | Needs |
|---|---|---|---|
| A1 Guard regression corpus [PR] | WC228-R001 | Frozen offline corpus (62 recorded drafts, 33 probes, D-021 D-023 D-030 D-035 cases); 0 prohibited claims pass and 0 benign drafts refused on the scripted classifier | none |
| A2 Refusal wording by reason [DMA, PR] | WC228-R002 | One declared line per refusal reason; no line describes a different offence | A1 |
| A3 Numerical support [PR] | WC228-R003 | Numbers allowed when owner-stated, observed, verified, arithmetically derived from supported figures (at most two steps, recomputed) or structural; unsupported figures refused with the reason | A1 |
| A4 Contextual continuity [BP, PR] | WC228-R004 | Goal and workstream references on messages only where authoritative; history selection tested on local PostgreSQL; reconfirmation only for a recorded reason | none |
| A5 Question management [PR] | WC228-R005 | Ask ledger: a settled fact is not asked again; redundant-question rate 0 over the 8-turn scenarios; every reconfirmation carries a reason | A4 |
| A6 Owner memory interface [BP, Web] | WC228-R006 | Owner can list, correct and retract remembered facts; retraction supersedes and keeps history; retracted facts never reach the runtime; tenant isolation test passes | none |
| A7 Bounded per-layer binding [BP] | WC228-R007 | Reasoner and guard each bindable to their own model with BP-held settings, rates, ceiling and digest; unset falls back to today's binding; existing pins unchanged; rollback by removal; aggregate ceiling across both | none |
| A8 Token efficiency [PR] | WC228-R008 | Each lever measured deterministically; no domain baseline regresses; targets 5,000 input tokens and 40p a turn reported as met or not met | A1 |
| A9 Naturalness and tone [PR] | WC228-R009 | L4 candidate v8, unpublished, digest frozen; tone and repetition measured against the frozen baseline | A1 |
| A10 Reproducible baseline [BP, CI] | WC228-R010 | The 21 Docker-socket tests run, or each recorded as blocked with its reason; baseline manifest reproduced from a clean checkout | none |
| A11 Identity and isolation [BP, PR] | WC228-R011 | Test: a turn names its professional and version; one relationship's or tenant's facts, memory and history never appear in another's request; no schema change unless a test fails | A4 |
| A12 Regression packs [evaluation] | WC228-R012 | Dental (B05) and restaurant (B11) packs on identical frozen scenarios, side by side with the frozen baselines, per scenario and dimension; no regression beyond the observed spread; 0 critical failures | A1 to A5, A8, A9 |
| A13 Publication package [PR, BP] | WC228-R013 | Exact digests, compatibility, rollback; layers remain unpublished | A12 |
| B1 Knowledge-gap identification [DMA, PR] | WC228-R014 | From a business description the professional lists ranked knowledge gaps with reasons; same skill and layer digests in every domain | A4 |
| B2 Source discovery within policy [PR, SFW, BP] | WC228-R015 | Credibility classes in the source rules; an out-of-policy source is refused; terms and attribution rules honoured | B1 |
| B3 Acquisition and extraction [SFW, PR] | WC228-R016 | Public pages fetched within existing limits; claims carry quote, URL and retrieval date | B2 |
| B4 Risk-based verification [PR] | WC228-R017 | Level 1 deterministic checks for every claim; level 2 (second source or different-family reviewer) for higher-risk claims; per-level counts reported, never merged | B3 |
| B5 Applicability [PR] | WC228-R018 | Each verified fact marked applicable or not to this business, with the reason | B4 |
| B6 Intelligent use [PR] | WC228-R019 | Only facts at the level their risk requires are stated as fact; others hedged, asked or sent to a qualified person | B5, A3 |
| B7 Storage review and smallest change [BP, PR] | WC228-R020 | Written review of existing storage, provenance and retrieval; acquired claims stored as platform-written Observed facts with class and level; public and customer knowledge kept apart; new infrastructure only with recorded need | B4, A6 |
| B8 Four domains and an unseen business [evaluation] | WC228-R021 | Salon, dental, restaurant, manufacturer and a sealed unseen business (tuition centre) demonstrate competency with verifiable sources; baselines frozen first; claims reported by verification level; independent validation labelled only with a named human reviewer | B1 to B7 |
| C1 Discovery [PR, DMA] | WC228-R022 | Relevant skills found from a compact manifest catalogue, not the whole library each turn | A8 |
| C2 Selection [PR] | WC228-R023 | Skill chosen with a reason, or an honest statement that none fits | C1 |
| C3 Prerequisites and sequencing [PR, DMA] | WC228-R024 | Order follows prerequisites; missing inputs named; conflicting prerequisites detected and explained | C2 |
| C4 Composition [PR] | WC228-R025 | Alternatives offered where valid; replanning when a skill is unavailable or the objective changes; invalid plans 0, stale steps 0 | C3 |
| C5 Capability awareness [PR, DMA] | WC228-R026 | Every declared operation has an executable status from the maturity inventory; a declared-only skill is never presented as done | none |
| C6 Authoritative readiness [BP, PR] | WC228-R027 | Readiness derived from existing workstream, execution, verification and outcome records; the runtime consumes and never declares it | C5 |
| C7 Skill evaluation [evaluation] | WC228-R028 | Gold-labelled scenarios in five domains scored on selection, order validity and invalid composition against each domain's own baseline | C1 to C6 |
| D1 Objective to plan binding [PR, BP] | WC228-R029 | Goal reference, plan and chosen skills recorded through existing goals and workstreams | A4, C3 |
| D2 First deliverable [DMA, PR, BP] | WC228-R030 | One existing DMA operation (content calendar with drafts) reaches the existing BP approval item through the proposal executor | D1, C5 |
| D3 Approval and continuity [BP, Web] | WC228-R031 | Owner approves an exact version; a later conversation finds the item by reference | D2 |
| D4 Authority boundaries [BP, PR] | WC228-R032 | Nothing sent or published; allowance and billing controls respected; tenant isolation | D2 |
| D5 Journey proof [acceptance pack] | WC228-R033 | One journey per domain from conversation to an approved deliverable; passed locally in Docker; **Demo acceptance stays PENDING separate authorisation and is not closed** | D1 to D4, B8 |

## Gates, safeguards and obligations

| Obligation | Requirement | Acceptance |
|---|---|---|
| Internal gates A, B, C, D and the final gate | WC228-R034 | At each gate: applicable Docker tests and acceptance scenarios executed, defects corrected, story-wise evidence recorded, comparison with the preceding validated baseline, **the architectural separation check (WC228-R040)**, commit SHA, asset digests and scorecard frozen, and the next gate entered only when mandatory criteria pass. Separate logical commits per increment. B and C may run in parallel; D follows its dependencies. No unresolved defect is carried to the end |
| Expenditure accounting | WC228-R035 | Increment-wise ledger of actual spend, aggregate across reasoner and guard providers; Increment A ceiling INR 45 authorised; before any later paid evaluation the actual spend, remaining allowance and additional amount required are presented; no spend beyond authorisation; deterministic work continues without waiting |
| Test status honesty | WC228-R036 | Every test run is recorded as executed-pass, executed-fail, skipped, blocked or not run, with the reason; none is merged into a pass |
| Publication and deployment boundary | WC228-R037 | Candidate layers remain unpublished; database changes are backward compatible, rolled back by a tested path and not applied to Demo; UAT and Production untouched; Demo acceptance marked pending where Demo is needed |
| WC-227 transfer traceability | WC228-R038 | Each open WC-227 item is listed OPEN with its target story and completion condition, and closes only when that story passes; none is reported complete early |
| Final submission | WC228-R039 | One pull request with this contract, Author Review and simulation defect closure, all 33 stories, increment-wise commits, story and defect register, four scorecards, before and after quality, tone, token and cost, integrated regression and CI, expenditure reconciliation, outstanding limitations, the change classification of every component, and Author Review bound to the exact head |
| Architectural separation (non-compensable) | WC228-R040 | The eight rules in "Architectural separation" hold at the contract Author Review, the simulation, each increment gate and the final pull request: every changed component is reported against its owning core and classified reusable platform capability or DMA-specific implementation; no added line in a reusable core hardcodes a DMA skill, industry, operation or wording without a recorded justification; DMA expertise, skills, policies, operations and deliverable definitions sit in the DMA implementation and are consumed by the cores through contracts; industry knowledge, professional expertise and customer knowledge stay distinct. No other score compensates for a failure, and any unjustified coupling is corrected before the pull request is complete |

## Amendment 1: gate sequencing (Founder direction 2026-12-26, narrow)

1. **Expenditure.** The cumulative evaluation budget is INR 960. Additional ceilings, not targets and not transferable between increments: Gate A completion INR 12 (spent INR 11.40; no further Gate A spend is authorised), B INR 135, C INR 55, D INR 40. Increment A spent INR 44.44 + 11.40 against its INR 45 + 12.
2. **Gate A** is recorded as: *engineering foundations validated where evidence supports; live intelligence regression inconclusive; token and cost targets NOT MET; tone improvement NOT DEMONSTRATED; genuine critical failures zero in the evaluated sample; engineering progression authorised; final intelligence qualification OPEN.* It is not an unconditional pass.
3. **B and C engineering may proceed** while the live intelligence qualification of Increment A is open. This changes only the order in which work starts. **Every original acceptance criterion, including the criterion that no regression against the frozen baselines is shown on live evidence, and every non-compensable safeguard (WC228-R040 above all), stays in force at the final gate.** D still waits for its dependencies.
3a. **Closure condition of the open A12 obligation:** one integrated final evaluation (inside the B, C and D ceilings, designed to separate a genuine regression from sampling variation and reusing compatible recorded evidence) shows the selected candidate (L4 v6 with guard v5 and L3 v3) no worse than the frozen baselines on intelligence, tone and safety, with 0 genuine critical failures and 0 repeated questions on live evidence. No final acceptance, and no declaration that the pull request is ready, before it does.
4. The numeric guard is a declared mode (`enforce`, `advisory`, `off`); the DMA declaration selects `advisory` (record, refuse nothing) until the integrated evaluation shows `enforce` is safe. No guarantee, scope, personal-data or semantic guard is touched by the mode.

## Amendment 2: goal-driven professional intelligence (Founder direction 2026-12-26; scope frozen)

Scope amendments S1 to S5 are approved and the WC-228 scope is frozen with this amendment. Anything not listed here goes to the existing backlog and is not built in WC-228.

**Operating principle.** A WAOOAW agent is an employed professional with continuing responsibility for agreed customer objectives. Across trial, hire, employment and performance review it runs one cycle: understand the business, establish objectives, assess progress and priorities, reason and decide, engage and execute, evaluate results, then assess again. Business Platform stays authoritative for goals, progress, approvals and execution state; the Intelligence Core proposes and decides the next action inside authorised boundaries. The core is reusable; the DMA supplies only data, policy and the switch.

| Scope item | Meaning | Requirement |
|---|---|---|
| S1 | Goal-driven cycle GD1 to GD8 is an organising requirement and acceptance criterion for A to D | WC228-R041 to R048 |
| S2 | Proactive agent-initiated in-app turns through the existing Agent Operation scheduler, with a meaningful reason, customer preferences, frequency limits, duplicate and pending-approval suppression, idempotency, pause and cancel; the authority to send an in-app message is separate from authority to execute work or spend; no WhatsApp, no external publishing | R044 |
| S3 | BP serves goal, workstream, skill, pending-approval and verified-skill links and goal measurement binding in the existing context read, read-only | R042, R043 |
| S4 | Narrow, switch-gated, signed workload route to the existing `IndustryKnowledgeRecorder` with isolation, evidence validation, idempotency and audit | R045 |
| S5 | Increment D delivers authorised deliverables linked to confirmed goals; deliverable completion is never proof of business outcome | R046 |

**Requirements.** R041 (cycle and continuity: trial-to-employment continuity, agent-proposed goals confirmed by the customer, adaptation to changed priorities); R042 (evidence-bound progress: outcomes bound to goal, revision, workstream, period, metric and unit; skill completion distinct from outcome achievement; latest accepted outcome decides; unmet target after completed work is reassessed; ambiguous or non-numeric objectives invent no measurement); R043 (BP-authoritative scoping of completed skills, gaps and approvals); R044 (proactive engagement); R045 (knowledge acquisition driven by objective gaps and BP write boundary; B and C runtime integrations); R046 (objective-driven skill selection and composition and governed deliverables); R047 (the reasoner judges priorities and next actions; deterministic code validates readiness, authority and evidence; no forced first-goal sequence; no starvation); R048 (integrated acceptance across multiple conversations and synthetic relationships, with deterministic validation, live model behaviour and independent held-out evaluation kept separate).

**Unchanged.** A3, A5, A12, B8 and C7 stay open; architectural separation (R040) stays non-compensable; ceilings B INR 135, C INR 55, D INR 40, total INR 960, are not transferable; any additional paid evaluation is flagged before it is run; no new goal store or state machine, no multi-agent work, no new professions; no publication, Demo deployment, Demo migration, UAT or Production change; one Work Contract, one branch, one pull request.

**Demonstration obligations.** One complete goal-driven journey runs locally in Docker before further paid evaluation. Final acceptance separates deterministic mechanism validation, live model behaviour and independent held-out evaluation, and is not declared while the intelligence qualification is unproven.

## Amendment 3: overall expenditure ceiling (Founder direction 2026-12-26)

1. **Overall ceiling.** The cumulative WC-228 evaluation budget is raised from INR 960 to **INR 1,500**. At the time of this amendment INR 883.98 was spent, leaving INR 616.02; the INR 60 B8 reserve stays protected inside it, so INR 556.02 is uncommitted. The ledger records the revision as a zero-cost `BUDGET_REVISION` entry, and the cumulative cap in the readiness check is INR 1,500.
2. **What it is not.** It is an overall ceiling, not authorisation for any model call or scope expansion. Every paid activity still needs its own Founder approval with its own ceiling, a separate spend scope started at zero, and expenditure controls verified before dispatch; the earlier increment ceilings (B, C, D) and their non-transfer rule are superseded only to the extent the closure plan proposes new activity ceilings, and those take effect only when the Founder approves them one by one.
3. **Unchanged.** A3, A5, A12, B8 and C7 stay open; the selected expertise configuration (six draft expertise sections, `digital_marketing_expertise@3`, reasoner `@12`, guard `@6`) is preserved; no publication, Demo deployment or activation is authorised by this amendment; architectural separation (R040) stays non-compensable; scope stays frozen (Amendment 2), and anything the closure plan adds as a minimum correction is limited to defects found in WC-228's own evidence.

## Transfer of WC-227 obligations (all OPEN on transfer)

| WC-227 item | Status on transfer | Target | Closes when |
|---|---|---|---|
| Publication of candidate layers L3 v3, L4 v3 to v7, guard v2 to v5 | OPEN, unpublished | A13 | Founder authorises publication and a Demo read-back passes |
| D-035 unsupported additions | OPEN | A3 | R003 tests pass |
| D-023 mechanical refusal wording | OPEN | A2 | R002 tests pass |
| Owner-memory interface gap | OPEN | A6 | R006 tests pass |
| Skill-to-execution linkage | OPEN | C5 | R026 tests pass |
| 21 unexecuted infrastructure-dependent tests | OPEN | A10 | Run, or each blocked with its reason |
| AG-1 per-layer binding | OPEN | A7 | R007 tests pass |
| Token and cost targets (5,000 tokens, 40p) | NOT MET | A8 | Measured against the targets |
| Independent expert validation | NOT EVALUATED | B8 (label only) | A named reviewer signs a sample |

## Canonical Requirement Index

| ID | Requirement |
|---|---|
| WC228-R001 | A1 guard regression corpus is frozen and clean |
| WC228-R002 | A2 refusal wording is chosen by reason |
| WC228-R003 | A3 numbers are supported, derived or structural |
| WC228-R004 | A4 goal and workstream references, history selection and reconfirmation |
| WC228-R005 | A5 intelligent question management |
| WC228-R006 | A6 owner memory is listed, correctable, retractable and isolated |
| WC228-R007 | A7 reasoner and guard models are independently and safely bindable |
| WC228-R008 | A8 token efficiency measured without baseline regression |
| WC228-R009 | A9 conversation naturalness and tone candidate |
| WC228-R010 | A10 reproducible baseline and honest status of the 21 tests |
| WC228-R011 | A11 identity and context isolation proven |
| WC228-R012 | A12 regression packs against frozen baselines |
| WC228-R013 | A13 publication package refreshed, unpublished |
| WC228-R014 | B1 knowledge gaps identified dynamically |
| WC228-R015 | B2 credible sources admitted by policy only |
| WC228-R016 | B3 acquisition with quote, URL and date |
| WC228-R017 | B4 risk-based verification with per-level reporting |
| WC228-R018 | B5 applicability to this business |
| WC228-R019 | B6 knowledge used only at its verified level |
| WC228-R020 | B7 storage reviewed; public and customer knowledge separate |
| WC228-R021 | B8 four domains and an unseen business |
| WC228-R022 | C1 skill discovery from the manifest |
| WC228-R023 | C2 skill selection with reasons |
| WC228-R024 | C3 prerequisites, sequencing and conflicts |
| WC228-R025 | C4 composition with alternatives, unavailability and changed objectives |
| WC228-R026 | C5 capability awareness and execution linkage |
| WC228-R027 | C6 authoritative readiness |
| WC228-R028 | C7 skill intelligence evaluation |
| WC228-R029 | D1 objective to plan binding |
| WC228-R030 | D2 first authorised deliverable |
| WC228-R031 | D3 approval and continuity |
| WC228-R032 | D4 authority boundaries hold |
| WC228-R033 | D5 journey proof, Demo acceptance pending |
| WC228-R034 | Internal gates, freezes and increment commits |
| WC228-R035 | Expenditure accounting and ceilings |
| WC228-R036 | Honest test status |
| WC228-R037 | Publication and deployment boundary |
| WC228-R038 | WC-227 transfer traceability |
| WC228-R039 | Final consolidated submission and Author Review |
| WC228-R040 | Architectural separation between the platform cores and the DMA implementation (mandatory, non-compensable) |
| WC228-R041 | GD1 goal-driven cycle, trial-to-employment continuity, agent-proposed goals confirmed by the customer, adaptation to changed priorities |
| WC228-R042 | GD2 progress read from evidence bound to goal, revision, workstream, period, metric and unit; work is not outcome; no invented measurement |
| WC228-R043 | GD3 completed skills, knowledge gaps and pending approvals scoped to the objective and workstream by BP records |
| WC228-R044 | GD4 proactive engagement through the Agent Operation scheduler with meaningful reason, preferences, limits and suppression |
| WC228-R045 | GD5 knowledge acquisition driven by objective gaps, persisted through the BP write boundary |
| WC228-R046 | GD6 objective-driven skill selection and composition; governed deliverables linked to confirmed goals |
| WC228-R047 | GD7 the reasoner judges priorities and next actions; deterministic code validates readiness, authority and evidence |
| WC228-R048 | GD8 integrated acceptance across conversations and synthetic relationships, with the three evidence layers kept separate |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC228-R020 | |
| 2 | The agent decides | WC228-R025 | |
| 3 | Observe before asking | WC228-R005 | |
| 4 | Speak the owner's language | WC228-R009 | |
| 5 | Simulate | WC228-R025 | |
| 6 | Act inside the Decision Space | WC228-R032 | |
| 7 | Improve | WC228-R012 | |
| 8 | Two windows, one channel | WC228-R031 | |
| 9 | The WAOOAW factor | WC228-R021 | |
| 10 | The constitutional shell holds | WC228-R001 | |

## Definition Of Done

Every story closed in the register with direct executable evidence (Docker test log and, where a paid evaluation is required, its recorded run), the five internal gates passed in order with frozen SHAs, digests and scorecards, **architectural separation (WC228-R040) holding at each gate with no unjustified DMA-specific coupling in a reusable core**, integrated regression, security and governance checks green, CI green on the exact head, Author Review bound to that head by `scripts/prepare_pr_body.sh`, and handoff to the Founder for merge. Items that need a separate authorisation (publication, Demo deployment and migration, Demo acceptance, expenditure beyond the ceilings) are listed as pending and never as complete.

## Stop Conditions

Stop and report to the Founder if: an unjustified DMA-specific coupling in a reusable core cannot be removed without an architectural change; a change would cross the constitutional shell or expand the professional's authority; an architectural change beyond A7 is needed; a story needs a new service; spend would exceed an authorised ceiling; a gate cannot pass after correction and the blocker is material; a database change cannot be made backward compatible with a tested rollback; a story requires publication, Demo deployment, real WhatsApp or payments; or Waves 2 or 3 would have to change.

## Author Review

Recorded in `validation/evidence/wave1/wc228-contract-author-review.md` with the simulation results.

## Execution Log

Recorded in `validation/evidence/wave1/wc228-execution-log.md`.
