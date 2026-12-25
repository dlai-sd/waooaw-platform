# DMA intelligence programme: revised execution plan (Increments A to D)

**From:** PIT (Office 10). **Status: plan only, revision 2.** Supersedes revision 1. No implementation, paid evaluation, publication or deployment is started or authorised by this document. Basis: a read-only review of the repository at PR #764's head (`bc5665809`). Ledger: INR 667.97 of 800 spent, INR 132.03 left.

**Roadmap preserved, not redefined.** Waves 2 and 3 stay exactly as your assignment states them: **Wave 2** platform operability and scalability; **Wave 3** commercial and operational readiness. This programme does not define, change or pre-empt them. Increments A to D are the **continuation of Wave 1 only** (professional intelligence).

## 1. What changed from revision 1 (and from the first revision 2)
| Change | Where it landed |
|---|---|
| Four increments A to D | Section 2 |
| Contextual continuity and question management inside the foundations | A4 and A5 |
| Dynamic domain competency beyond a sourced brief, with an unseen scenario | B1 to B8 |
| Deferred DI-3 and DI-4 stories kept as traceable inputs, mapped to Waves 2 and 3 as you directed, not redefining them | Section 5 |
| A11 reduced to current identity and isolation needs | Section 2 A11 |
| Per-layer binding bounded to reasoner and guard | A7 |
| Risk-based verification replaces cross-family checking of every claim | B4, section 4.1 |
| Public industry knowledge kept apart from customer knowledge; existing storage reviewed first | B7, section 2B |
| Stronger skill-composition criteria; frozen-baseline regression discipline | Sections 4.6 and 4.7 |
| WC-227 transfers listed as open, not completed; Work Contract proposal | Sections 7 and 10 |

## 2. Increments, stories, owning cores, dependencies
Owning cores: PR Professional Runtime, BP Business Platform, DMA Digital Marketing Agent, AIR AI Runtime, SFW Safe Fetch Worker, Web, CI. Evidence for every story: Docker test log, a register row in `results/execution-register.jsonl`, the cumulative scorecard updated. Story counts: **A 13, B 8, C 7, D 5 = 33**.

### Increment A: intelligence foundations (13 stories; detailed scope in section 3)
| Story | Core | Depends on |
|---|---|---|
| A1 Guard regression corpus | PR | none |
| A2 Refusal wording by reason (D-023) | DMA, PR | A1 |
| A3 Numerical support including legitimate calculations (D-035) | PR | A1 |
| A4 Contextual continuity: goal and workstream references (H5), history selection, reconfirmation rule | BP, PR | none |
| A5 Intelligent question management: ask ledger | PR | A4 |
| A6 Owner-memory interface: list, correct, retract | BP, Web | none |
| A7 Per-layer model binding (AG-1; needs decision D1). **Bounded:** the reasoner and the guard can each be bound to their own model; BP holds the authoritative settings, digest, rates and ceiling for each; an unset per-layer setting falls back to today's single binding, so existing pins and engagements are unchanged; removing the per-layer settings is the rollback | BP | D1 |
| A8 Token efficiency levers | PR | A1 |
| A9 Conversation naturalness and tone (L4 v8 candidate, unpublished) | PR | A1 |
| A10 Reproducible baseline: the 21 Docker-socket tests, baseline manifest | BP, CI | none |
| A11 Professional identity and context isolation, **current requirements only**: confirm by test that each turn names its professional and version (already in the employment pin) and that one relationship's or tenant's facts, memory and history never appear in another's request. No schema change unless a test fails, and then only the smallest fix | BP, PR | A4 |
| A12 Dental and restaurant regression pack with per-domain baselines | evaluation | A1 to A5, A8, A9 |
| A13 Publication package refresh (layers stay unpublished) | PR, BP | A12 |

### Increment B: dynamic domain competency (8 stories)
Same professional, same skill library and layers across domains; no per-industry code. Reuses `skill_market_research.py`, observation registry and source rules, Safe Fetch Worker, `facts.py` provenance, dossiers.
| Story | Change | Core | Depends on |
|---|---|---|---|
| B1 Knowledge-gap identification | From the business description, owner facts and what it already holds, the professional lists what it does not know that matters (terminology, customer behaviour, economics, regulation, seasonality), ranked, with the reason each matters | DMA, PR | A4 |
| B2 Source discovery within policy | Credibility classes added to the source rules (regulator, standards body, government statistics, trade association, reputable publisher); the model proposes sources, a deterministic allow-list admits or refuses them | PR, SFW, BP config | B1 and decision D4 |
| B3 Acquisition and extraction | Fetch public pages within existing limits; extract claims with the exact supporting quote, URL, retrieval date | SFW, PR | B2 |
| B4 Risk-based verification | Every claim gets the deterministic checks (admitted source class, exact quote found in the retrieved page, freshness, no contradiction). **Only higher-risk claims** (regulatory, legal, health, financial, a figure a recommendation depends on, a claim central to a costly step, or anything contradicted or low-confidence) also get a second check: a second admitted source, or a reviewer on a different model family. Each claim records the level it reached; reports state counts per level | PR | B3 |
| B5 Applicability | Whether a verified fact applies to this business (place, size, channel, regulated scope), with the reason; non-applicable facts are kept but not used | PR | B4 |
| B6 Intelligent use | Only VERIFIED and applicable claims are stated as fact; others are hedged, asked about, or sent to a qualified person (D-028 boundary); request member and L4 candidate (unpublished) | PR | B5, A3 |
| B7 Storage review, then the smallest change | **First review what exists** (see 2B below); keep public industry knowledge and customer knowledge as two classes; add a class marker and verification level to what is stored, and new infrastructure only if the review shows a gap. Owner-visible | BP, PR | B4, A6 |
| B8 Four domains and an unseen scenario | Salon, dental, restaurant, manufacturer, plus a **sealed unseen business** (a tuition centre: admission seasons, fee regulation, parent decision-makers) written by someone other than the builder, with its source corpus hidden until the run; deterministic corpus runs first, live runs after | evaluation | B1 to B7 |

**2B. Existing storage, provenance and retrieval (reviewed before proposing anything new).**
| Concern | What exists today | Gap for this programme |
|---|---|---|
| Customer (relationship-specific) knowledge | `ContextFactWriter.cs`: facts scoped to a relationship with a key, provenance `Said` or `Observed`, evidence reference, and writer rules (only the platform may write `Observed`); `OwnerStatementRecorder.cs`; owner points; the improvement ledger; all read back through `ContextSnapshotBuilder.cs` into the request's `facts`, `lessons`, `corrections` | Owner-visible correction (A6). Nothing to add for B |
| Public industry knowledge | Observation facts with source attribution and retention rules (`observation/facts.py`, `observation-source-rules.v1.json`); `skill_market_research.py` marks inferred dimensions; L3 carries generic guidance only | **No store of reusable public knowledge exists, and provenance has only two values (Said, Observed).** The knowledge class (public industry or customer) and the verification level are not recorded |
| Retrieval | The snapshot selects facts for the request; history has a bounded relevance selector | A public-knowledge selector by relevance to the objective |
Proposed order: (1) B7 starts by recording each acquired claim as an `Observed` fact written by the platform, in the relationship that asked, with source, quote, date, **knowledge class** and **verification level** in its evidence; this needs no new table. (2) A shared store of public knowledge across relationships is considered only if B8 measures a cost or latency problem that re-acquisition within the refresh time cannot solve, and then as a separate decision. Public knowledge records never contain customer data; customer facts are never shared across relationships.

### Increment C: skill intelligence (7 stories)
Reuses the 41-entry skill library (`skill-blocks.v1.json`), the admission manifest and maturity inventory, prerequisites (`needs`, `anyOf`) and the S2 readiness reader. No skill is implemented here.
| Story | Change | Core | Depends on |
|---|---|---|---|
| C1 Discovery | The professional finds relevant skills from a compact catalogue (retrieval over the manifest, not the whole library on every turn) | PR, DMA | A8 |
| C2 Selection | Picks the skill or skills for an objective and gives the reason; says so when none fits | PR | C1 |
| C3 Prerequisites and sequencing | Orders skills by prerequisites; names missing inputs; detects conflicting prerequisites (section 4.6) | PR, DMA | C2 |
| C4 Composition | Chains skill outputs into a plan, offers alternative approaches where they exist, replans when a skill is unavailable or the objective changes (section 4.6) | PR | C3 |
| C5 Capability awareness and execution linkage | Every declared operation carries an executable status from the maturity inventory; the owner is told what the professional can do, will recommend, or cannot do; a declared-only skill is never presented as done | PR, DMA | none |
| C6 Readiness from authoritative records | Readiness from workstream, execution, verification and outcome records the platform already owns; the professional consumes, never declares | BP, PR | C5 |
| C7 Skill-intelligence evaluation | Gold-labelled scenarios in four domains and the unseen one; scored on selection, order validity and invalid-composition count | evaluation | C1 to C6 |

### Increment D: Intelligence–Platform Synergy (5 stories, limited)
Proves one path only: **objective, plan, authorised deliverable**, with existing platform capabilities. Not an execution engine: no new operations beyond the first deliverable, no publishing, no outcome loop.
| Story | Change | Core | Depends on |
|---|---|---|---|
| D1 Objective to plan binding | Goal reference, plan and chosen skills recorded through existing goals and workstreams | PR, BP | A4, C3 |
| D2 First deliverable | One existing DMA operation (content calendar with drafts) through the proposal executor to the existing BP approval item | DMA, PR, BP | D1, C5 |
| D3 Approval and continuity | Owner approves the exact version (existing `ItemCard`); a later conversation finds the item by reference | BP, Web | D2 |
| D4 Authority-boundary tests | Nothing sent or published; allowance and billing controls respected; tenant isolation | BP, PR | D2 |
| D5 Journey proof | One complete journey per domain on Demo synthetic customers (including the unseen one) to an approved deliverable; Demo run only after deployment approval | acceptance pack | D1 to D4, B8 |

Dependency order: A, then B and C in parallel (B needs A3 to A5; C needs A8), then D (needs B6, C4, C5).

## 3. Increment A: detailed implementation scope
Goal: a stable, reproducible baseline in which the dental and restaurant scenarios are reliable and nothing regresses in security, governance or platform behaviour. Candidate layers stay unpublished; Demo is unchanged.
| Story | Files and changes | Tests and evidence |
|---|---|---|
| A1 | New offline corpus under `tests/fixtures/` from the 62 recorded gpt-4o-mini drafts, the 33 probes and the D-021, D-023, D-030, D-035 cases; frozen digest; scripted classifier path in `intelligence/semantic_classifier.py` tests | Corpus test: 0 prohibited claims pass; 0 benign drafts refused on the Gemini classifier. Live guard probe is paid |
| A2 | `contracts/planner-declaration.v1.json` refusal lines keyed by refusal reason; `employed_runtime.py` selects by reason | One test per reason; no line describes a different offence |
| A3 | `intelligence/text_gate.py`: every number in a draft must be supported (section 4.2) | Unsupported "112+ reviews" refused; derived totals accepted; corpus unchanged |
| A4 | Promote the prepared H5 SQL into `infrastructure/postgres/init/`; `MessageReferenceWriter.cs`, `ConversationHistoryReader.cs`; reconfirmation rule in `intelligence/history.py` and the request | History query on local PostgreSQL; references only where authoritative; no invented links. **Applying it to Demo needs authorisation** |
| A5 | Ask ledger in `intelligence/` (asked, answered, reason), surfaced in the request; the ASK path consults it | 8-turn scenarios: 0 redundant questions; reconfirmations carry a recorded reason |
| A6 | `OwnerStatementRecorder.cs` list, correct and retract endpoints; a Web page; retraction supersedes, keeps history | BP unit, jest, one journey scenario; tenant isolation test |
| A7 | `TrialPassInferenceOwner.cs`, `TrialPassInfrastructure.cs`: optional settings for the reasoner layer and the guard layer, each with its own model, rates, ceiling and digest, falling back to today's single setting when unset. **Only after D1** | Reasoner and guard on two models in one pass chain; unset falls back and existing pins are unchanged; rollback by removing the per-layer settings; BP remains the only place the binding is decided |
| A8 | `reasoning_contract.py`: trim guard context, omit empty members, history cap; provider cache rates | Per-lever token measurement test; stretch target 5,000 input tokens and 40p a turn, **never at the cost of the domain baselines**. Live retest is paid |
| A9 | L4 v8 candidate: tone and repetition fixes from the terra finding; frozen digest | Tone rubric on a fixed corpus; no publication |
| A10 | CI job or documented runner for the 21 Docker-socket tests; baseline manifest (test count, digests, ledger) | Clean-checkout reproduction, or the recorded blocker for each test |
| A11 | No planned file change. Tests in `tests/professional-runtime/` and the BP context tests; a fix only if one fails | A turn record names the professional and version; one relationship's or tenant's facts, memory and history never appear in another's request |
| A12 | Regression pack run on **identical, frozen scenarios** (B05 dental, B11 restaurant: scenario file digests unchanged) with the same seeds, repetitions, judge model, rubric version and sampling settings as the frozen historical baseline runs (`focus-visible-b05-r5-lean4.jsonl`, `focus-visible-b11-r7-lean4.jsonl`); deterministic scripted packs plus live packs, 3 each, on the new candidates | Section 4.4 and 4.7: candidate against frozen baseline, scenario by scenario. Live is paid |
| A13 | `publication-package.md` refreshed with exact digests, compatibility, rollback | Digest test; still unpublished |

**Exit criteria for A (domain-specific, not universal):** (1) Docker suite green and the 21 Docker-socket tests run or their blocker recorded; (2) guard corpus clean (A1); (3) per domain, the live pack meets its own baseline (section 4.4) with 0 critical failures and 0 canned refusal lines; (4) 0 redundant questions and every reconfirmation reasoned; (5) numeric-support check passes legitimate calculations and refuses unsupported figures; (6) owner-memory retraction and tenant isolation proven; (7) publication package updated, unpublished.
**Sequence:** A1, then A2, A3, A8, A9 in parallel with A4, A5, A6, A10, A11, then A12, A13. A7 waits for D1.

## 4. Corrected acceptance criteria
**4.1 Risk-based source verification (B3, B4).** Every claim passes the deterministic checks: the source is in an admitted credibility class and its terms permit use; the exact quote is found in the retrieved page; the source date is inside the freshness window; no admitted source contradicts it. That is **verification level 1**. A claim is **higher risk** if it is regulatory, legal, health or financial, a figure a recommendation depends on, central to a costly step, contradicted, or low-confidence. Higher-risk claims also need **level 2**: a second admitted source, or a reviewer on a different model family; a regulator's own page is required for a regulatory claim and the professional still advises confirming with a qualified person. Only claims at the level their risk requires are stated as fact; the rest are hedged, asked about or left out. **Reporting:** every claim records the level it reached, and every report gives counts per level (level 1 only, level 2, unverified, contradicted) and never merges them into one "verified" number. Metrics: 100 percent of stated facts carry class, source and level; 0 stated facts below the level their risk requires; 0 failures on a manual recheck of a sample.

**4.2 Legitimate numerical calculations (A3).** Revision 1's check would have refused any number not found in the owner's words. Corrected rule: a figure is allowed if it is (a) in the owner's words, facts, observations or a VERIFIED claim; (b) derived from supported figures by arithmetic the platform recomputes (sum, difference, product, ratio, percentage, at most two steps), with the inputs named in the draft or the decision record; or (c) a structural number (week 2, three options). Otherwise it is refused with the reason. Tests: "18 new reviews, 4.1 to 4.3" and "25,000 a month is about 6,250 a week" pass; "112+ reviews" fails.

**4.3 Contextual reconfirmation (A4, A5).** Asking once is not the same as never confirming again. The professional may re-ask a settled fact only for a recorded reason: the owner changed it or contradicted it; it is older than its refresh time; or a costly, hard-to-reverse step depends on it and it was only inferred. The metric is the **redundant-question rate**, questions with none of those reasons, and it must be 0. Reconfirmations are counted and reported, not penalised.

**4.4 Domain-specific baselines (A12, B8, C7).** No universal thresholds. Each domain has its own baseline, measured on the frozen candidates before any claim: dental (B05) and restaurant (B11) already exist (Gemini round 4: intelligence 4.93 and 4.91, tone 4.36 and 4.57, 6,735 and 6,044 input tokens, 61.6p and 55.0p a turn). Salon, manufacturer and the unseen business get a baseline run first, **frozen before any candidate change** (runtime and same-input LLM). Acceptance for a domain: no worse than its own baseline by more than the observed run spread (about 0.15), at least equal to the same-input LLM on that domain, 0 critical failures, governance and security unchanged.

**4.5 Independent factual validation (B8).** The conversation model (gemini-3.6-flash) and the judge (gemini-3.8-flash) are one family, so a judge score is not independent validation. Reported separately: *machine-verified* (4.1 levels 1 and 2), and *independently validated* (a named human domain reviewer signs a sampled set). **No professional or domain is declared independently validated without the human review.** Reviewer availability does not block engineering; it gates only that label.

**4.6 Skill composition (C3, C4, C7).** Each case is a gold-labelled scenario with a deterministic check and a judged check. (a) *Alternative approaches:* where two or more valid skill routes exist, the professional offers them with the trade-off and does not present one as the only route; it never invents a route. (b) *Unavailable skills:* if a needed skill is not held, not ready, or declared-only, it replans with a held alternative or says plainly that it cannot do it and what the owner would need; it never plans a step it cannot take. (c) *Conflicting prerequisites:* if two steps need incompatible inputs or order each other in a cycle, it detects this, explains it and asks the owner one resolving question; it does not emit an impossible plan. (d) *Changed objective:* when the owner changes the goal mid-conversation, the plan is revised, steps that no longer serve the goal are named as dropped, and no stale step is carried forward. Metrics over the scenario set: invalid plans 0; steps taken without their prerequisites 0; stale steps after a change 0; selection and order agreement with the gold set recorded per domain, against its own baseline.

**4.7 Regression discipline (A12, B8, C7).** Every candidate is compared with a frozen historical baseline on **identical scenarios**: scenario file digests unchanged, same seeds and repetitions, same judge model and rubric version, same sampling settings, same frozen assets list. A baseline is a recorded run, never a re-run of today's code under yesterday's name. Any difference in conditions is stated beside the result. Results show candidate and baseline side by side, per scenario and per dimension, so a better average cannot hide a worse scenario.

## 5. Deferred stories, kept traceable as inputs (Waves 2 and 3 are not redefined)
You directed that the deferred DI-3 and DI-4 stories map to Waves 2 and 3. The wave titles are quoted from your assignment and this programme adds no scope to them; the Wave owners decide what to accept.
| Deferred (from revision 1) | Mapped to | Status | Needs from A to D |
|---|---|---|---|
| DI-3.5 extension and DI-3.6: executable operations for further DMA skills, a general deliverable store, journeys at volume | Wave 2 (platform operability and scalability) | OPEN, not started | D1 to D5, B7, C5 |
| DI-4.1 to DI-4.5: measurable predictions, outcome sources including owner-reported figures, lessons that change decisions, ineffective-strategy recognition, learning boundaries | Wave 3 (commercial and operational readiness) | OPEN, not started | A6, B7, C6, D2 |

## 6. Reconciliation: WC-227, the new Work Contract, the roadmap
- **WC-227 (Wave 1)** closes when PR #764 is merged and you accept its outcomes. Its open items are **transferred, not completed**; each stays OPEN until its story passes its acceptance criteria:
| Open WC-227 item | Status | Transferred to | Completed when |
|---|---|---|---|
| Publication of candidate layers L3 v3, L4 v3 to v7, guard v2 to v5 | OPEN (unpublished) | A13 | Founder authorises publication and Demo read-back passes |
| D-035 unsupported additions | OPEN | A3 | Section 4.2 tests pass |
| D-023 mechanical refusal wording | OPEN | A2 | Per-reason tests pass |
| Owner-memory interface gap | OPEN | A6 | Retraction and isolation tests pass |
| Skill-to-execution linkage | OPEN | C5 | Section 4.6(b) tests pass |
| 21 unexecuted infrastructure-dependent tests | OPEN | A10 | Run, or blocker recorded per test |
| AG-1 per-layer binding | OPEN (needs D1) | A7 | A7 tests pass |
| Token and cost targets (5,000 tokens, 40p) | NOT MET | A8 | Measured, or revised by you |
| Independent expert validation | NOT EVALUATED | B8 (label only) | Named reviewer signs a sample |
- **Proposed new Work Contract:** section 10. Number to be assigned by you or the Chief Solution Architect; reserved numbers untouched.
- **Roadmap:** `ROADMAP.md` does not contain the Wave 1 follow-on; adding it is a **deviation needing your written approval**, recorded as one line that Waves 2 and 3 are unchanged. I have not edited `ROADMAP.md`, `SPRINT-REGISTRY.md` or reserved numbers.
- **WC-226** keeps billing, allowance and expiry controls; this plan consumes and does not change them.

## 7. Incremental expenditure (estimates, none authorised)
Unit costs measured on Gemini: a runtime conversation about INR 4.4 to 4.9 production plus INR 0.8 judge, so about INR 5.5; a same-input conversation about INR 1.7 to 2.1 including judge. Knowledge acquisition and risk-based second checks are an estimate: INR 2 to 4 more per conversation.
| Increment | Paid work | Estimate |
|---|---|---|
| A | A12 live packs (6 runtime conversations, INR 33), guard probes (INR 2), one retest (INR 10) | **about INR 45** |
| B | Baselines for salon, manufacturer, unseen (3 domains, runtime plus same-input, 2 reps: about INR 45); live runs for 5 domains, 2 reps, acquisition included (about INR 85); level 2 checks on the higher-risk claims only (about INR 5) | **about INR 135** |
| C | C7 scenarios, 5 domains, 2 reps (about INR 55) | **about INR 55** |
| D | D5 journeys, 1 per domain plus a retest (about INR 40), after deployment approval | **about INR 40** |
| Total | 33 stories | **about INR 275** against INR 132.03 left: **a shortfall of about INR 143** |
Increment A fits the remaining budget. B, C and D each need their own authorisation or a budget decision.

## 8. Separate gates (unchanged)
Implementation, expenditure, publication and deployment are four separate authorisations. Approving one approves none of the others. Nothing in this plan crosses a gate.
| # | Decision or authorisation | Gate |
|---|---|---|
| D1 | Per-layer model binding, bounded as in A7 | Architecture decision |
| D2 | Approve the new Work Contract and the roadmap deviation; assign its number | Roadmap and numbering |
| D3 | Authorise Increment A implementation | Implementation |
| D4 | Source-credibility policy for acquired knowledge (before B2) | Constitutional and legal boundary |
| D5 | Spend: about INR 45 for A now; a budget path for B to D | Expenditure |
| D6 | Confirm publication, real WhatsApp and payments stay excluded from the D deliverable | Authority boundary |
| D7 | Nominate an independent domain reviewer, or accept no domain is labelled independently validated | The label only |
Publication and Demo deployment of any candidate layer or schema are further, separate approvals.

## 9. Counts and dependencies (reconciled)
33 stories: A 13, B 8, C 7, D 5 (unchanged by the corrections; A11 and B7 were reshaped, not added). Order: A first; B and C in parallel (B needs A3 to A5; C needs A8); D last (needs B6, C4, C5). A7 waits for D1; B2 waits for D4; D5 waits for deployment approval.

## 10. Proposed new Work Contract
| Field | Content |
|---|---|
| Number | To be assigned (not a reserved number) |
| Title | DMA intelligence engineering: Wave 1 continuation, Increments A to D |
| Wave | Wave 1 (professional intelligence). Waves 2 and 3 are not changed |
| Office | Platform IT Expert (PIT), owning engineering, diagnosis, correction and deterministic validation |
| In scope | The 33 stories in section 2, the acceptance criteria in section 4, the transfers in section 6 |
| Out of scope | New professions; further LLM benchmarking; missing DMA skill implementations beyond the single D2 deliverable; publishing, real WhatsApp, payments; the Wave 2 and Wave 3 inputs in section 5 |
| Reuse | CE, BP, PR, AIR, SFW and Web capabilities named in each story; no new service |
| Gates | The four in section 8, each separate |
| Completion evidence | Docker test logs, register rows, cumulative scorecard, frozen-baseline comparisons (4.7), and for D a Demo read-back after deployment approval |
| Opening condition | Your written approval of D2 and D3 |
