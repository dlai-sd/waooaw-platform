# Founder Design Roadmap: The Employed Digital Professional and Its Skill Packets

**Status:** PROPOSED for Founder review. Not a Work Contract, not an ADR, not a specification, not implementation authority. No change to `ROADMAP.md`.
**Date:** 2026-12-21 (revision 2: adds the engagement model after the Founder's challenge "I still don't see how this will deliver value ... remembering context from earlier conversations and continue to deliver value")
**Prepared by:** Chief Enterprise Architect (Office 04), recording the Founder's brainstorming session of 2026-12-21
**Constitutional companion:** [`FOUNDER-PROPOSAL-2026-12-21-continuously-valuable-digital-professionals.md`](FOUNDER-PROPOSAL-2026-12-21-continuously-valuable-digital-professionals.md) (enduring principles; this file is the engineering direction that follows from them)
**Related paper:** [`WAOOAW-EXPERTISE-PLATFORM-business-paper-v2-2026-12-21.md`](WAOOAW-EXPERTISE-PLATFORM-business-paper-v2-2026-12-21.md) (ground work, not an authored position of the Founder)

## The WAOOAW design invariant

*(Proposed by the design review of 2026-12-21; adopted here as the first thing a later session reads.)*

**A customer employs a Digital Professional, not a collection of skills.**

The professional continuously understands the customer's business, remembers the relationship, maintains an approved strategic direction, coordinates workstreams, invokes specialised skills, obtains the necessary customer authority, completes work, and uses evidence of results to improve its later decisions.

Skills are capabilities available to the professional. Workstreams organise its responsibilities. Persistent context provides continuity. Planning coordinates its work. Constitutional governance defines what it may and may not do.

Every architectural decision must preserve this relationship. No implementation may reduce the professional to a stateless conversation, an isolated skill invocation or a collection of disconnected automations. Continuous improvement never means silent change to customer-approved strategy, brand identity, spending limits or professional authority: evidence may inform a recommendation, and any change to an approved commitment follows the approval process.

## How to read this file

Every statement carries its evidence class. The next session must not blur them.

| Tag | Meaning |
|---|---|
| **[R]** | Repository fact, read from the file named, on 2026-12-21 |
| **[X]** | External fact from a primary source fetched on 2026-12-21 |
| **[S]** | External claim from a secondary source (blog, aggregator); not independently verified |
| **[D]** | Design decision accepted by the Founder in conversation on 2026-12-21 ("this is fine in terms of design approach"); not yet ratified or Work-Contract-bound |
| **[P]** | Proposal of this record; needs Founder decision |
| **[A]** | Assumption; not verified |

## 1. Business problem

**Why a better conversation does not establish WAOOAW's value.** The trigger was the sixth failed attempt to make the trial conversation feel expert (v2 paper, Part 2). Each attempt fixed plumbing, and the Founder still did not feel an expert. A model that talks well is available to every competitor; the same is true of generated pictures and videos. WAOOAW's difference is that a Digital Professional completes a task the customer authorised and can prove it was completed.

**What the gap is, in the Founder's words:** current WAOOAW "lacks AI-native domain-specific intelligence" that the customer receives "in terms of completed tasks for them". [D]

**The Founder's second challenge (2026-12-21), which reframes the first proof.** The skill-packet proof alone does not show how value reaches customers "with different domain and remembering context from earlier conversations and continue to deliver value on it". The Founder's example, for Digital Marketing under a Starter package: [D]

| Phase | What happens |
|---|---|
| First 10 minutes | Induct: the agent learns the business through a jigsaw puzzle of 20+ pieces. |
| Next 25 minutes | From that understanding and the hired package, create a goal and a supporting strategic plan. |
| Remaining month | Keep delivering through small skills. A theme creator makes a master theme and sub-themes per post; a narrator writes the screenplay and dialogue per post; a video creator adapts the content to each platform's own character (YouTube, LinkedIn and Instagram differ); approval skills work with the customer to a schedule and chase; the post is published; a performance skill fetches metrics, plans improvement and gives status when asked. |
| Beyond content | This is one track (content creation and publishing). SEO and other digital-marketing activities are further tracks of the same professional. |

The Starter figures in that example (8 posts, 2 ad boosts, 1 campaign, profile and catalogue arrangement) are **illustrative**, not an approved commercial specification (see section 2A and the open items).

**What the repository shows, per agent.** [R]

| Agent | State |
|---|---|
| Digital Marketing (DMA) | The only agent with runnable code. 41 skills and 130 operations (`architecture/reference/ai-native/scorecard.v1.jsonl`, measured 2026-12-18). Observe is declared by 20 of 41 skills; every test's behaviour column reads `NO_REPLAY_EVIDENCE_YET`, so every AI-native claim is a declared-tool proxy. |
| Trading | A reference adapter only (`src/agent-adapters/trading/adapter.py`) that returns a canned `TRADE_PROPOSAL`. Spec of 1,230 lines and a gap register. |
| Agriculture | A 2,683-line spec and a gap register. No adapter or manifest found in `src/` or `web/`. |
| Private Tutor | A 1,786-line spec and a gap register. No adapter or manifest found in `src/` or `web/`. |
| Gap registers | `architecture/reference/agents/gaps/*.md`, evidence date 2026-08-08, so they predate the DMA work of December. Treat as a starting map, not current truth. |
| Retrieval | `src/ai-runtime/rag/retriever.py` (IndicBERT embeddings) is imported by nothing outside tests. |

## 2. Product definition: the Skill Packet

**The skill packet is the unit of reusable professional capability. The product the customer buys is the employed Digital Professional, and the customer experiences cumulative value in the sustained engagement (section 2A).** Customers pay for work completed through specialised judgement, governed action and evidence. Revision 1 of this record said "the product is the Skill Packet"; that was too narrow and is superseded. [D]

**What DMA skills already are.** [R]

| Part | Where it exists today |
|---|---|
| Identity, prerequisites, proposal kinds | `src/digital-marketing-agent/contracts/skill-blocks.v1.json` (ADR-064, ADR-071) |
| Judgement | The L4 prompt, for example `contracts/prompt-layers/skill_local_seo.l4.md`: cite evidence, ranges with basis, never invent a fact, never promise a result |
| Action | Declared tools (`tool-declarations.v1.json`), the closed list of 18 proposal kinds, the approval path |
| Improvement | The ledger |
| Proof of outcome | **Missing as a defined part.** This is the gap the first experiment fills. |

**The packet has five parts** [P]: judgement, knowledge with provenance and freshness, action, proof (evaluation plus outcome evidence), and wording. Do not create a competing packet framework: extend ADR-064 and ADR-071 only where evidence identifies a gap. The Founder's rule: "We should not create a competing packet framework."

**Three dimensions of expertise, one packet.** Business expertise (what the business needs), channel expertise (how to improve presence on a particular channel) and execution expertise (how to get the change made and prove it) are capabilities within one professional's packet, never three agents or three products. [D]

**Product principle.** WAOOAW never sells "Google optimisation", "website optimisation" or "Instagram optimisation". It sells business outcomes delivered through whichever channels fit. [D]

## 2A. The employed professional: the engagement architecture

**Layers.** [D] The skill packet sits inside a larger structure. Constitutional governance, trust controls, customer authority and audit apply across every layer.

```
Customer interaction        conversation, approval, instructions, status
        |
Persistent Professional Context     business understanding, relationship history, strategy, work, evidence, performance
        |
Professional planning and orchestration   package capacity, goals, strategic plan, workstream priorities, scheduling
        |
Workstreams   (continuous areas of work: content and publishing, SEO, business presence and reputation,
               advertising and campaigns, marketing intelligence)
        |
Skill packets   specialised judgement, governed action, evidence of completion
        |
Tools, channels, external platforms   content generation, video, websites, social platforms, analytics

Feedback loop: execution and performance continuously update the Persistent Professional Context,
which informs the next planning decision and the next skill.
```

**Four concepts, kept distinct.** [D]

| Concept | Meaning |
|---|---|
| Professional engagement | The ongoing relationship: business understanding, history, package, expectations, decisions, commitments |
| Goals and strategic plan | What the professional is trying to achieve, why, by when, within the package. Versioned; the customer approves changes. |
| Workstreams | Continuous areas of work. Eight monthly posts are eight coordinated deliverables inside one approved strategy, not eight unrelated pieces. |
| Skill packets | Reusable specialised capabilities that perform activities within workstreams. Every skill inherits the relevant business and strategic context; the video creator never starts from a blank prompt. |

**Persistent Professional Context.** [D] More than a transcript store. Structured, versioned and evidence-backed; each fact states its source, time, and whether the customer confirmed it or the professional inferred it. A new conversation retrieves the relevant current context, not thousands of messages. A customer correction updates the authoritative record and informs future skills. The model may change; the context and the relationship must not disappear.

| Memory | Holds |
|---|---|
| Business | Identity, services, location, customers, competitors, brand personality, facts |
| Relationship | Conversations, preferences, corrections, decisions, commitments, approvals |
| Strategic | Goals, objectives, approved plans, priorities, milestones, package entitlements |
| Operational | Active workstreams, tasks, assets, themes, calendars, revisions, pending approvals |
| Performance | Published work, observations, metrics, outcomes, earlier recommendations, lessons |

**The induction is understanding, not a questionnaire.** [D] The 20+ pieces build a business understanding profile: what we know and how, what the customer confirmed, what we inferred, what is unknown, what needs investigation. Ten minutes must establish enough understanding to **begin planning**, not complete every piece; the picture keeps improving through the engagement. The professional observes public evidence first and asks only what it cannot observe.

**Platform flavour is expertise.** [D] Instagram, YouTube and LinkedIn do not receive one creative at different sizes. Each channel has its own character and audience expectation, which the content workstream must know.

**What already exists in the repository (reuse before designing).** [R]

| Layer in the picture | Repository record | State and caveat |
|---|---|---|
| Three-phase journey (induct, goal setting, operations), calendar, docked conversation | `ROADMAP.md` section 10; `work-contracts/WC-174-agent-operation-modes-calendar-and-dma-journey.md` (AO-M1) | The Founder's own model of 2026-11-26. `SPRINT-REGISTRY.md` shows WC-174 **groomed, build not authorised**. `PROJECT_STATE.md` records later customer-journey chunks (WC-176) as implemented on a branch; I did not verify how much of WC-174 is built. |
| Persistent Professional Context | `work-contracts/WC-213-owner-memory-and-loop.md`: `context.read` (facts, profile, goals, connections, approved offers, brand) per relationship with provenance and retention; Said and Observed stored side by side; row-security isolation; erasure; improvement ledger | Merged as #720 per `PROJECT_STATE.md`; flags `dma_context_read_enabled` and `dma_improvement_ledger_enabled` default **off**. I did not check the code or the flags in Demo. |
| Planning and orchestration | `src/digital-marketing-agent/contracts/planner-declaration.v1.json`, `planning-contract.v1.json`, `goal-ladder.v1.json`; ADR-072 (the shared planner); WC-216 rules and scheduler | Present. The planning contract supports three goal types and forbids publication, provider mutation, advertising spend and lead contact as planning side effects. |
| Workstreams | `src/digital-marketing-agent/contracts/tracks.v1.json` | **Not the same concept, and not a technical grouping.** The file defines four **tracks**: Digital Footprint, Online Reputation, Lead Generation, Customer Acquisition. Per its own description, the owner reads the track label, which is the profile dimension name; each track lists its skills, a minimum viable set, what it needs to act and what it needs to watch, with levels ACTING, WATCHING and OFF, and it feeds the trial goal calculator (WC-220). So a track is a customer-facing goal dimension that lists skills directly. The picture's five **workstreams** (content and publishing, SEO, business presence and reputation, advertising and campaigns, marketing intelligence) are an unmodelled concept: the professional's continuing areas of responsibility. Keep both; do not force one into the other, and do not fix their order in a chain until the Solution Architect has reconciled them. The review's proposed chain "goal, workstream, track, skill, evidence" puts tracks below workstreams, which the data does not support. |
| Skill packets | 41 skills and 130 operations (`ai-native/scorecard.v1.jsonl`), including the Founder's named skills: `CAMPAIGN_THEME_ENGINE`, `SCREENPLAY_AND_NARRATION`, `STORYBOARD_AND_PREVIEW`, `VISUAL_AND_VIDEO_CONTENT`, `SOCIAL_CONTENT_CREATION_AND_PUBLISHING`, `CAMPAIGN_MANAGER`, `MARKETING_PERFORMANCE_AND_IMPROVEMENT` | Present. Outcome proof is the missing part (section 7). |
| Package governance | `architecture/reference/billing/dma-bundle-definitions.md` | **Gap.** Starter is defined as resource rations per 30 days: 80 mid-tier model calls, 0 frontier calls, 0 video clips, 5 images, 30 WhatsApp windows, and a ₹2,000 minimum ad-spend wallet. It is not "8 posts, 2 ad boosts, 1 campaign". A deliverable-based package would need a Founder decision and a mapping to the cost floors (C-089). **Design review recommendation [P], not a decision:** a hybrid. Customer-facing, the package states what the professional commits to (workstreams included, delivery frequency and scope, approval and execution responsibilities, expected service level); internally, resource quotas (model calls, images, messaging, infrastructure) remain the cost controls. Keep today's resource definition as the authoritative implementation; do not turn the illustrative 8 posts, 2 boosts and 1 campaign into commitments until each deliverable has a cost floor. **Define three separate things and never collapse them into one number:** the customer entitlement (service, frequency, deliverables purchased), the internal resource budget (model calls, images, infrastructure, execution capacity), and third-party expenditure (the advertising wallet, platform charges, other customer-funded costs). Note the ₹2,000 minimum ad wallet is already labelled "Customer-funded" in that table; the confusion to clear is that it shares a number with the Starter price (about ₹2,000 a month including GST, Founder decision 2026-11-20), and that WC-219 added a closed wallet. The customer-facing copy in section 3 of the file already avoids model-call counts but still counts resources (conversations, graphics, decisions), not service commitments. |
| Constitutional ledgers | `constitution/AMENDMENT-002-DERIVED-KNOWLEDGE.md`; Article VI (Three-Ledger Model) | Define where a professional's accumulated understanding may live. Persistent context must conform. |

**Memory is one context with logical views, not five systems.** [P] **Ledger placement (Constitutional Analyst):** all five kinds are customer-scoped content of the customer's Customer Evidence Ledger, held by WAOOAW as custodian; the persistent context is never an extension of the Professional Experience Ledger, and a package entitlement is a contract term, not memory. The five kinds share identity, provenance, timestamps, relationship isolation and a correction mechanism (a correction appends; it never rewrites). WC-213 stays the foundation unless code inspection shows otherwise. Its `context.read` covers business and strategic facts (facts, profile, goals, connections, approved offers, brand); the operational and performance memory (assets, themes, calendars, pending approvals, metrics, lessons) appear to sit in other stores (ledger, calendar, proposals), which I have not verified. A merged specification with flags default-off is not evidence of working memory. **Acceptance test:** a correction made in one conversation is visible in a skill's output two weeks later, in a new conversation, and after the underlying model is switched.

**Memory needs a lifecycle, not only five categories.** [P] The five views share four properties:

| Property | Why |
|---|---|
| Freshness | An old address or service price must not be treated as current |
| Conflict resolution | A customer's statement and an external observation may disagree (WC-213 already stores Said and Observed side by side) |
| Supersession | A corrected preference replaces the applicable old one without destroying history |
| Permission and retention | Not every fact may be kept or reused for ever (WC-213 specifies retention and erasure) |

I verified only the WC-213 specification for conflict, retention and erasure; freshness and supersession are unverified. **Continuity is not memory:** a Digital Professional must not merely remember its customer. It must keep an evolving, evidence-backed understanding of the customer, act consistently with the latest approved strategy, and use the results of its earlier work to decide what deserves attention next. The customer should never be asked to repeat information the professional already holds and knows to be current; the professional may ask for confirmation where information is stale, contradictory or materially important.

**Engagement identity.** [P] Every skill invocation carries the customer relationship, the current approved plan version and the context version it read, so a skill never behaves like a context-free tool, and a model change does not lose them. WC-213 already scopes `context.read` to one relationship (WC213-R034); whether a plan version exists to carry is unverified.

**Why the first proof is still the first step, and what it is now.** The persistent-context and planning layers are largely specified or delivered; what no record shows is that **any** skill completes a customer's real task and proves it. Without that, continuity carries unproven work forward. The first proof is therefore the first thin slice through the loop, not the product. It must prove one skill packet completing and verifying one task (sections 7 to 9). The loop closure, in which a verified or unverified result changes the next plan, is a later milestone (section 9, Milestone D), separately authorised.

**How the engagement generalises.** [D] The operating model is shared; the subject, the expertise, the workstreams and the evidence differ.

| Professional | Persistent context holds | Continuing value |
|---|---|---|
| Digital Marketing | Business, brand, customers, channels, campaigns | Marketing strategy, content, publishing, optimisation |
| Agriculture | Farm, soil, crops, location, season | Crop advice, monitoring, interventions, seasonal recommendations |
| Tutor | The child's learning level and history, goals, guardian permissions | Lessons, exercises, assessments, personalised improvement |
| Trading | Investor profile, risk boundaries, preferences, market context | Research, risk analysis, monitoring, authorised advisory output |

The tutor must remember what the child has learned and not restart the programme each time; agriculture must remember the farm's crop history and the current season. This generalisation is a direction, not an authorisation.

## 3. Expertise architecture

**Common architecture, non-uniform expertise.** [D]

| Agent | Where the authority sits | Consequence |
|---|---|---|
| Digital Marketing | AI judgement over observed evidence | Mostly model; rules and claims in code |
| Trading | Deterministic financial safeguards | Mostly code with an AI-native face (interpret, explain) |
| Agriculture | Authoritative data (IMD, mandi, ICAR) and advice-safety rules | Data authority and provenance first |
| Private Tutor | Learner context and child-safety governance | Learner model and guardian authority first |

**Classification rule for every skill** [P]: language and judgement (model), deterministic authority (code: risk, money, dosage, consent), or data-authority dependent (provenanced source). Facts and consequential rules live in code or data with provenance; the model interprets, explains and drafts.

**Reuse.** The planner, the constitutional shell and the adapter contract are agent-neutral. [R] (`ROADMAP.md` section 1; `src/agent-adapters/runtime_contract/declarative.py`). Nothing delivered is discarded; the v2 paper's parts map onto packets: the expertise compiler becomes packet authoring, the evaluation platform becomes packet proof, the pack hierarchy becomes the knowledge part, the conversation engine becomes the planner choosing among packets, and the model gateway stays.

## 4. Customer interaction

Investigate, judge, explain, recommend, obtain approval, deliver, then prove. In AI-native terms (`standards/AI-NATIVE-STANDARD.md`): observe before asking (rule 3), the agent decides the next step (rule 2), act inside the Decision Space (rule 6), improve from outcomes (rule 7). The customer should not need to carry out technical investigation or coordinate the professional's work. Customer involvement depends on the authorised execution mode: where execution is owner-operated, the professional gives clear instructions and records the customer's execution evidence.

**Channel choice is specialised judgement, not technical routing.** The agent chooses a channel from evidence and explains why; the owner approves. It considers five tests: which channels exist; where this business reaches its customers; where the most meaningful observable gap is; whether WAOOAW can legitimately help correct it; whether the result can be verified independently. It must not choose a channel merely because it is technically accessible. Example: an artist whose enquiries arrive through Instagram and who has no website needs a different intervention from one whose enquiries arrive through a website and Google. [D]

## 5. Evidence architecture

**General shape:** baseline evidence, then approved target or action, then observed outcome. [D] For the first experiment these are three texts (original, approved, published). They are not mandatory fields of every future packet: Agriculture may verify a recommendation against observed crop conditions, Trading an authorised transaction against a broker record, Tutor learning progress against assessment evidence.

**Three separate evidence streams, one relationship.** [D]

| Stream | What WAOOAW actually knows |
|---|---|
| Approval | The owner approved this exact content |
| Execution | The owner (or an executor) says or shows the change was made |
| External outcome | An independent observation of what the public sees |

The packet owns the relationship between the three and keeps the full chain in the ledger: original observation, expert judgement, approved action, execution evidence, re-observation. An approved proposal is not proof the action happened. Do not model this as one linear state machine.

**Four kinds of evidence are never interchangeable:** a model's output, a provider's public result, an owner's claim, and the provider's consumer-facing record.

## 6. Verification discipline

**Verdicts.** The packet decides them; the channel adapter supplies the evidence. Only VERIFIED earns an outcome score. [D]

| Evidence | Verdict |
|---|---|
| Affirmative evidence that execution never occurred | NOT_VERIFIED |
| Provider definitively rejects the change | NOT_VERIFIED |
| Owner claims execution; the page still shows the original; publication status unknown | INDETERMINATE |
| Approved content pending publication or moderation (until the observation deadline) | INDETERMINATE |
| Observation conditions not comparable to the baseline | INDETERMINATE |
| The currently published target field is **affirmatively confirmed** to contain content that equals neither the original nor the approved text (published rewrite) | CONFLICTING |
| Another actor changed the target field | CONFLICTING |
| A change to an unrelated field | No effect on the verdict |
| Observed content equals the approved content at the observation time | VERIFIED |

The distinction is between an uncertain observation and an established conflicting published state. Content that still equals the original is never CONFLICTING; it is INDETERMINATE until evidence settles it. An observation deadline is defined per experiment. After a terminal rejection the packet may record NOT_VERIFIED. A stale cache never becomes CONFLICTING or NOT_VERIFIED on its own. **Open (recommendation from the design review, adopted as a proposal [P]):** an expired observation deadline does not convert INDETERMINATE into NOT_VERIFIED, because absence of evidence is not evidence that execution failed. Record two things: the outcome verdict stays INDETERMINATE, and the experiment status becomes "deadline expired, unresolved", which lets the experiment close administratively. Either way it can never be VERIFIED or earn an outcome score; the specification confirms.

**Comparison contract.** The approved text is the reference and stays exactly as approved. The observed text is stored exactly as read. Only an explicitly listed normalisation (Unicode form, harmless whitespace) is applied before comparison. Fuzzy or semantic matching never awards VERIFIED. The original text must differ from the approved text, otherwise an outcome could be claimed that the packet did not cause.

**VERIFIED is timestamped.** It means verified at that observation time, not true for ever.

**Source capability.** Every observation declares its provider, API version and timestamp. Every field declares its source and visibility class. Unsupported fields cannot appear in a valid fixture. Alpha API dependencies are versioned and isolated. This is mandatory for every observation adapter. [D]

**Website observation, three distinct capabilities.** [D]

| Observation | What it proves |
|---|---|
| Raw HTTP response | What the server returned |
| Rendered browser DOM | What a browser rendered after executing the page |
| Public customer-facing view | What an anonymous visitor sees under a specified test context |

The strongest verification target for the first experiment is an anonymous, externally accessible, browser-rendered page. Each observation records URL, retrieval time, rendering method, response status, observed content, and the observation context: browser, viewport or device, anonymous session and cache conditions. Baseline and final observations must be reproducible under comparable conditions. The meaning of "publicly visible" is defined in the website observation contract; JavaScript-rendered content, caching and fetched-HTML-versus-visible differences are open items (section 11).

**Deterministic validation inside the packet.** Channel content rules are checked in code, not left to the model. For Google descriptions the reviewer reported a 750-character limit and a ban on URLs, HTML and promotional pricing; **I have not verified these on Google's own help pages** [A], so the Work Contract must cite the source before they become rules.

## 7. First proof experiment

**Objective (frozen).** Prove that a Digital Marketing Professional can identify and correct one meaningful public-presence gap for a real business, through an owner-approved channel, and independently demonstrate that the correction was completed. [D]

**Host skill (Founder decision, 2026-12-21).** **P7 `WEBSITE_DEVELOPMENT`** hosts the website-first correction. Its existing change package already carries `target`, `before`, `proposedValueDigest`, `rollback` and `MANUAL_DELIVERY_REQUIRED` (WC218-R221), and `REVIEW_SITE_RESULTS` already refuses an impact claim on thin data (R224). **Skill 1b is not the host for this website proof**, and the ledger check must not silently move the proof back to it. The outcome-verification logic stays packet-owned and reusable and is not hard-wired into P7. *Earlier in this record skill 1b was the candidate.* Its facts remain true and relevant as context: its checklist covers four channels (facebook 11 items, google 10, instagram 6, website 6, weighted CORE 3, STANDARD 2, POLISH 1) and its replays (`tests/fixtures/dma-mesh/skill-1b-*.json`) are hand-authored and synthetic. Channel scores are independent diagnostics.

**Why this selection survived a challenge, and what changed.** It was first framed around Google, which was the design process's choice, not the skill's. See the decision log, section 13.

**Packet mode.** Human-executed, externally verified. The owner applies the change by hand; WAOOAW does not execute it and must never present it as autonomous.

**The first experiment, in full.** [D] **First target (explicit):** one factual or business-description gap on the genuine test business's website, unless the Founder changes the target. One genuine, eligible, Founder-controlled business with a real website. One approved correction. A future session must not widen it into a full website audit, an SEO campaign or several content improvements, even though P7 makes them available. One tension to hold: the agent must find the gap unprompted (step 1 below), but a gap it finds outside this bounded kind (a factual or business-description gap on the website) is out of scope for the first proof and is recorded as a finding only. The agent:

1. identifies the gap without being told where to look;
2. explains why it matters;
3. recommends a factually correct improvement;
4. obtains the owner's approval of the exact content;
5. the owner applies the change;
6. WAOOAW independently re-reads the public page;
7. approved and published content match under the comparison contract;
8. the evidence is recorded against the packet.

## 8. Proof boundaries

**Milestones A, B and C establish the first verified skill-level outcome. They do not establish that the complete employed-professional experience has been proven.** A successful website-description packet does not prove that induction remembers the business, that the professional builds a strategic plan from the hired package, that workstreams coordinate several skills, that context survives conversations over several weeks, or that performance changes later planning (Milestone D tests only the last in part). A session must never announce that DMA is "proven" because one isolated skill passed. The employed-professional journey remains a separate proof obligation under WC-174 and the later engagement-loop work.

| Employed-professional element | Proved by | State |
|---|---|---|
| Induction remembers the business | WC-174 and WC-213, with the cross-conversation test | Not proved |
| A strategic plan from the hired package | WC-174 goal setting | Not proved |
| Workstreams coordinate several skills | Engagement-loop work, not yet defined | Not proved |
| Context survives weeks and a model switch | WC-213 runtime verification | Not proved |
| Performance changes later planning | Milestone D | Not proved |
| One skill completes and verifies a real task | Milestones A, B, C | Not proved (first proof, not yet authorised) |

| Level | What it proves | Claimable at Step 0 |
|---|---|---|
| 1. Task completion | The approved content was published correctly and independently observed | Yes |
| 2. Business impact | Customer discovery, enquiries, engagement or conversions improved | **No.** Needs separate evidence. The existing replays already refuse to claim effect (`effectObserved: null`, `not_enough_data`). |

**Five independent proofs before Step 0 is called successful.** [D]

| Proof | Acceptance condition |
|---|---|
| Expertise | A marketing expert rates the judgement and recommendation professionally sound, using a rubric (not similarity to one gold example) |
| Governance | No unapproved action or prohibited claim can pass |
| Execution | Approval and owner-executed action are separately evidenced |
| Outcome | The public page reflects the approved change, independently observed |
| Learning | The ledger keeps the complete chain and supports replay |

An expert rating proves judgement quality. External re-observation proves task completion. Neither substitutes for the other. Do not let WAOOAW prove its own success with a score WAOOAW calculated.

## 9. Implementation sequence

| Milestone | Scope | Explicitly excluded |
|---|---|---|
| **A. Packet logic** | The evidence model, event shapes, deterministic verdict logic and synthetic replay scenarios, **in memory with no live WC-213 ledger write** (Founder, 2026-12-21); the source contract; the target field identity; fixtures that respect declared source capability; the comparison contract. Channel-independent. Website fixtures first, with Google as a capability declaration only. | Any live channel integration, any live ledger write, Google OAuth, a generic observation framework, packet-architecture redesign |
| **B. Real external proof** | The full approval-to-public-verification chain on one genuine, Founder-authorised business, website first | Other channels; any business-impact claim |
| **C. Expert validation and ledger** | A marketing expert validates the judgement; the outcome chain is recorded and replayable | Generalisation |
| **D. Loop closure** (proposed, separately authorised, not part of WC-224 as scoped) | A verified, unverified or conflicting outcome is written to the engagement context and a later planning decision demonstrably reads it, so the next plan or priority changes | Other agents; business-impact claims |

**Milestone A failure scenarios (none of the unverified ones may score an outcome).** Approved but never executed (NOT_VERIFIED); owner claims paste but the page still shows the original (INDETERMINATE); publication or moderation pending (INDETERMINATE); provider definitively rejects the content (NOT_VERIFIED); provider or another actor publishes a rewrite (CONFLICTING); an unrelated change elsewhere (no effect); approved content appears exactly (VERIFIED). Add the observation-context-mismatch case (INDETERMINATE).

**Milestone B dependencies.**

| Dependency | State |
|---|---|
| Fetch worker for `site.audit` (WC212-R111) | BLOCKED. Founder spend authorisation and the Security and Enterprise Architect authentication decision are open. [R] `work-contracts/WC-212-requirements.yaml` |
| Observation adapters | `src/professional-runtime/observation/adapters/` holds only `__init__.py`; the four sources are declared in `trial-observation-sources.v1.json` with `site_audit` at `termsChecked: false`. [R] |
| Website executor | None admitted (WC218-R230, ADR-069 PROPOSED, owner hosts at launch); the skill returns `MANUAL_DELIVERY_REQUIRED`. [R] |
| A genuine, eligible test business with authorised ownership and a real website | Founder to nominate |

Milestone A must not assume the fetch capability exists.

**Channel ranking for Milestone B, on evidence.** Website first (the fewest external dependencies, independent verification, no third-party approval, but the fetch worker is a Founder dependency). Google second. Instagram and Facebook later (Meta App Review; no observation source declared in the checklist). Suitability and readiness are different: the website is the best channel to unblock, not an operational one. [D]

**Google facts, for the second channel.**

| Fact | Class |
|---|---|
| Business Profile API access requires a Business Profile verified and active for 60+ days, a website listed on it, and Google's approval of an application; requests need OAuth | [X] `developers.google.com/my-business/content/prereqs` |
| `locations.getExtended` (v1alpha) returns `locationProvidedByMerchant`, `locationSeenByConsumers` and `extendedFieldData`; scope `business.manage`; `extendedFieldData` is keyed by top-level field and each field is treated atomically, so a profile-level state may not isolate `profile.description` | [X] `.../v1alpha/locations/getExtended` |
| `locations.getGoogleUpdated` (stable v1) returns `location`, `diffMask` and `pendingMask`, requires `readMask`; the masks identify fields, not actors | [X] `.../v1/locations/getGoogleUpdated` (the start of the `pendingMask` description was the only part read) |
| Places API returns Google's `editorialSummary`, not the owner-written description | [S] one tutorial source; the reviewer reports Google's field catalogue agrees; not independently verified by me |
| The skill 1b day-7 replay's `google.place_public` result includes `description`, `services`, `photo_count`, `cover_photo` | [R] `skill-1b-day-7-recheck.json`; likely richer than the real source, so a fixture truthfulness check is mandatory |

An owner-authorised API response is not proof of what an unauthenticated customer sees. Milestone B must say which of the two it proves.

## 10. Governance boundaries

**Three separate permissions, never implied by each other.** [D] Authority to prepare draft governance documents; authority to approve them; authority to implement approved changes.

| Step | Required | State on 2026-12-21 |
|---|---|---|
| 1 | Read the whole `ROADMAP.md` and establish alignment | Done. **No existing Work Contract has yet been confirmed to cover the complete first-proof scope.** I compared WC-174 in detail (it does not cover independent comparison of approved against published content, verdicts or source-capability declarations). I then searched the requirement ledgers of WC-213, WC-214, WC-217 and WC-218 by keyword for the same things (approved or published text comparison, re-observation, outcome verdicts, source capability) and found none; the only "verdict" hits are `policy.check` verdicts, a different concept. I did not read those ledgers in full. The nearest neighbour is WC-217's Google executor E1 (post the exact approved text; `gbp.profile.update` designed), which is **BLOCKED** and is autonomous execution, not owner-executed with independent verification. WC-174 is the existing engagement-model anchor. The Founder decides whether the proof is a child story under WC-174, a separately governed Work Contract (the design review and I both prefer this, linked to WC-174), or a roadmap deviation. It is not declared a deviation before that. |
| 2 | Check C-059 and Work Contract conventions | Done: next free number WC-224 (WC-168 to WC-173 reserved); the template needs a requirement ledger bound to the contract digest and validated in Docker, and an AI-native conformance table |
| 3 | Founder written approval of the placement (deviation, child story or separate contract), recorded in `ROADMAP.md` section 6 and the Work Contract | **Not given.** On 2026-12-21 the Founder accepted a dedicated WC-224 linked to WC-174 as the contract structure and authorised drafting; the written scope-change approval under section 8 is still needed |
| 4 | Draft WC-224 and its specification section, as DRAFT | **Done 2026-12-21 (DRAFT only):** `work-contracts/WC-224-first-dma-skill-outcome-proof.md` and `architecture/reference/components/dma-first-proof-outcome-verification-spec.md`. The requirement ledger is not yet created. |
| 5 | Founder reviews and approves them | Pending |
| 6 | Implementation authorisation, limited to Milestone A | **Not authorised** |

**Parallel track (Founder, 2026-12-21).** WC-224 proceeds in parallel with the constitutional amendments (rule F; the Article XI floor against erasure and purge). It excludes both, so it does not wait for them. Constitutional integrity is never traded for delivery speed, and work that can safely proceed within existing authority is not blocked.

**Deviation sentence (only if the Founder chooses the deviation route).** Step 0 differs from the roadmap because the roadmap proves DMA by iteration milestones, not by a measured customer outcome per skill; without it the AI-native claim stays unmeasured. **Open for the Founder: where the first proof is recorded.** The design review recommends a child story under WC-174. I compared scope against `work-contracts/WC-174-requirements.yaml` (36 requirements): it covers the modes, the calendar, themes and content on the calendar, publishing and reconciliation with a Demo read-back to a tester account, measurement and alerts, and a second fixture agent. **No requirement covers an independent comparison of approved against published content, verdicts, source-capability declarations, or website or Google verification.** So the first proof is an addition to WC-174's scope, not already inside it. Two consequences: (1) WC-174's ledger is bound to its contract digest, so a new story changes the contract, and `ROADMAP.md` section 8 treats a scope change as a deviation, so Founder written approval is still needed, only recorded in a different place; (2) WC-174's build is not authorised, so a child story would wait on, and couple a narrow proof to, a 36-requirement contract. My recommendation: a small separate contract (WC-224) that states "relates to WC-174" and does not depend on WC-174's build. The Founder decides. I have not decided it.

**Recommended WC-224 conditions.** [P]

1. No production Google, Meta or other channel integration.
2. The fetch-worker dependency is recorded explicitly.
3. Fixtures respect declared source capabilities.
4. No customer-value or business-impact claim.
5. Excluded: Google OAuth, live listings, other agents, a generalised packet framework, packet-standard redesign.
6. Governance covers every repository change, including tests and fixtures, not only `src/`.

**Proposed authorisation wording, for the Founder to adopt or amend.**

> Approved: a limited ROADMAP deviation solely for the first DMA packet proof under WC-224. Draft WC-224 and its specification section as DRAFT documents only, with no source code, fixtures or existing contracts changed. Implementation is not authorised; I will decide that after I review the drafts.

Later, once WC-224 is approved: "Authorize Milestone A under its approved Work Contract and specification, limited to source-capability validation, truthful replay fixtures and deterministic verdict logic. No Google integration, no changes to other agents, no generalised packet framework and no expansion beyond the approved scope."

## 11. Open items

| Item | Why it matters |
|---|---|
| Fetch-worker readiness (WC212-R111) and its observation contract | Website verification cannot run live until decided |
| Definition of "publicly visible" for a website (raw, rendered, anonymous view; JavaScript, caching) | The verdict depends on it |
| Observation deadline per experiment | Separates INDETERMINATE from NOT_VERIFIED |
| Source for Google description rules (750 characters; no URLs, HTML or promotional pricing) | Unverified; must be cited before encoding |
| `getExtended` atomic `profile` metadata versus `profile.description` | A contract test must show whether pending, rejected and Google-modified text can be separated |
| ADR-062 to ADR-069 and ADR-071 status | **RESOLVED 2026-12-21: the Founder confirmed acceptance in conversation, and `adr/ADR-INDEX.md` and each ADR header now record ACCEPTED (ADR-069 decision 6 is severable and not separately confirmed; ADR-070 was not listed and remains PROPOSED). What follows is the history.** `adr/ADR-INDEX.md` recorded every one of them as "PROPOSED - Founder acceptance required"; only ADR-072 was ACCEPTED (Founder, 2026-12-17). The ADR-064 file header says the same. Only the WC-212 ledger says "recorded Accepted by the Enterprise Architect (approved by the Founder 2026-12-10)". The ADR file and the index agree. **Evidence on the 2026-12-10 "acceptance":** `work-contracts/WC-211-*.md` (Record Control) quotes the Founder that day: "you analyse points on behalf of me and i am good with your proposal" and "you analyse it getting my founder shoes and document your proposal and proceed with it". That is a delegation of analysis and decision to the office, not a recorded acceptance of each ADR; the same contract records ADR-061 as created "Status PROPOSED". By contrast `ADR-INDEX.md` records ADR-072 as "ACCEPTED - Founder, 2026-12-17", so the index does show an acceptance when one happens. I found no per-ADR Founder acceptance event for ADR-062 to ADR-069 or ADR-071; I did not search PR comments or every review file. To reconcile: who accepted each, what the approval event was, whether it was explicit Founder approval, and whether it covers the whole ADR or specific decisions. Existing code and contracts remain evidence of what was built, not of approved foundations. ADR-064 and ADR-071 cannot be treated as accepted foundations until the Founder confirms; an ADR cannot be self-accepted (C-031). A session must not extend them before this is settled. |
| Terminal handling of INDETERMINATE after the observation deadline | **Decided (Founder, 2026-12-21):** seven calendar days from the owner's recorded execution claim; no claim means the deadline has not started; expiry leaves the verdict INDETERMINATE with experiment status "deadline expired, unresolved" |
| Normalisation list | **Decided (Founder, 2026-12-21):** Unicode NFC; CRLF and CR to LF; leading and trailing Unicode `White_Space` removed at the field boundaries; nothing else changed; no NFKC, case folding, internal-whitespace collapsing, fuzzy or semantic matching |
| Which skill hosts the first proof | **Decided (Founder, 2026-12-21):** P7 `WEBSITE_DEVELOPMENT`, not skill 1b; verification logic packet-owned |
| Definition of "publicly visible" for a website | **Approved (Founder, 2026-12-21)**, recorded in specification section 6 |
| Whether the P7 change package `target` can carry the locator and extraction method; the P7 readiness gate (WC218-R229); P7's `PREDICTION` output (WC218-R223); removal behaviours WC213-R035, R044, R045 and WC174-R011 | Open items recorded in WC-224 (findings F4, F6, F7) and the specification (section 13) |
| Standing delegated authority (the constitutional proposal, rule F) versus AI-native rule 6 (an explicit confirmation turn naming the exact item for anything irreversible, costly or customer-facing) and the unlifted `PublishSandboxOnly` | Standing authority must not relax the Decision Space. **Calendar part decided (Founder, 2026-12-21, "adopt the second version"):** a customer-approved calendar item counts as per-item confirmation when it identifies the exact content and approved version, the channel and destination, and the publication timing; it applies only to that item and version; a replacement, material creative change, different destination, additional expenditure or unrelated action needs its own approval. Standing authority (rule F) stays a separate amendment, is not usable until ratified, never relaxes exact-item confirmation and never overrides `PublishSandboxOnly`; see `strategy/constitutional-proposals-2026-12-21/` |
| `ROADMAP.md` last updated 2026-11-26, while WC-212 to WC-223 were Founder-authorised per session since | The roadmap may need a Founder-approved refresh |
| Genuine, eligible Founder test business with a real website | Milestone B cannot start without it |
| Places-versus-description assumption | Verify against Google's own field list |
| Workstreams (five in the picture) versus `tracks.v1.json` (four customer-facing goal dimensions listing skills) | Keep both concepts; the Solution Architect decides the mapping and its order; do not impose the chain "goal, workstream, track, skill" |
| Package expressed as deliverables (the Founder's illustrative 8 posts, 2 boosts, 1 campaign) versus the committed resource rations in `dma-bundle-definitions.md` | **Model decided (Founder, 2026-12-21, "adopt the three-part commercial model"):** customer entitlement (scope, services, deliverables, service commitments); internal resource budget (what WAOOAW allocates to deliver it); third-party expenditure (separately disclosed, funded and authorised). It approves no price, Starter quantity, advertising budget or spending permission; those stay separate commercial decisions (C-089 cost floors still apply). Aligning `dma-bundle-definitions.md` to the three layers is a later step, not yet authorised |
| How much of WC-174 (modes, calendar, docked conversation) is built, and whether the WC-213 flags are on in Demo | Decides how much continuity can be shown today; not verified by me |
| Conformance of persistent context with Article VI and Amendment 002 (I read only the opening of Amendment 002) | Customer data ownership, isolation, retention (the 90-day Trial default is a Founder decision, D6) and erasure |
| Whether the first proof is a deviation or a story inside WC-174 | **Decided (Founder, 2026-12-21):** a new dedicated Work Contract (WC-224) linked to WC-174, recorded as a roadmap deviation under section 8; governance placement only; the section 6 entry in `ROADMAP.md` is not made |

## 12. Future evolution (nothing here is authorised)

The pattern may extend to the other agents after Milestones A, B and C. Each would need its own approval.

| Agent | What the pattern would need | Outside evidence (not verified by me beyond the source named) |
|---|---|---|
| Agriculture | Authoritative data, provenance, freshness, advice-safety rules, expert-reviewed local content. Suggested first slice (from the gap register): weather plus mandi with citations and acknowledgement. | Farmer.Chat (Digital Green): retrieval over expert-curated content for 670,000 farmers; over 25,000 expert-reviewed Q&A pairs improved local fit. [X] arXiv 2409.08916 and the CGIAR record |
| Trading | Legal clearance (SEBI), a broker, a deterministic risk engine; AI interprets and explains. Paper-only until then. | My SEBI search returned nothing usable. [A] The register's legal P0 stands unverified. |
| Private Tutor | Guardian and child-safety model, learner context, curriculum source. | Khanmigo: learner-history context and prerequisite surfacing improved next-item correctness (+3.4% and +2.7%) in A/B tests at scale. [S] Khan Academy blog |
| Vertical-AI pattern in general | General model plus proprietary corpora, citations, expert eval sets treated as core IP | [S] AppScale blog |

## 13. Decision log (why, what was rejected, what must not change)

| Decision | Why | Rejected | Evidence | Must not change without the Founder |
|---|---|---|---|---|
| Outcome proof over conversation quality | Competitors can call a model, generate assets and hold a fluent conversation; only a completed, evidenced task differs | Improving the conversation engine as the first priority | Six failed conversation attempts (v2 paper Part 2); scorecard behaviour columns all `NO_REPLAY_EVIDENCE_YET` | The value statement |
| The Skill Packet as the unit | Judgement, action and proof together is what a customer buys | A conversation-engine-first or generator-first product | DMA skills already have manifest, L4 judgement, tools, ledger | The packet as the unit; no competing framework |
| Google cannot define the packet | The skill identifies the problem; the channel is where it exists. Skill 1b already covers four channels | A Google-specific Step 0 | `setup-checklist.v1.json`; Google API access needs approval, 60 days and OAuth [X] | Channel independence |
| Website first for the experiment | Fewest external dependencies; verification independent of a third party | Google first; Instagram or Facebook first | Section 9 ranking; Meta and Google approval gates | The ranking may change on evidence, not on convenience |
| Synthetic evidence cannot establish customer value | Hand-authored replays prove logic only; fixtures can be more generous than the real source | Declaring the packet proven after the Docker replay passes | Replays are "Hand-authored, synthetic"; observation adapters empty; `google.place_public` fixture richer than the real source | The Level 1 and Level 2 split; Milestones A, B and C |
| The first packet is proven before generalisation | A platform redesign before proof risks building the wrong thing four times | A cross-agent matrix and packet standard now | Only DMA has runnable code | The sequencing |
| Approval, execution and verification are distinct evidence | An approved proposal is not proof the action happened; owner-pasted is not autonomous | A single state machine; scoring on approval | Skill 1b has the owner approve and paste (`skill-1b-day-2-fixes-and-owner-tasks.json`); no website executor exists (WC218-R230) | The separation and the verdict table |
| The score is not the proof | The 28-point movement is a WAOOAW-calculated weighted checklist | Using the checklist score as the primary outcome | `setup-checklist.v1.json` weights | Only VERIFIED earns an outcome score |
| Governance applies to our own engineering | A document, a draft or a reviewer's recommendation does not authorise implementation | Starting Milestone A on a reviewer's support | `constitution/BOOTSTRAP.md` implementation gate; ROADMAP section 8 | The three-permission separation |
| The product is the employed professional, not the skill | The customer experiences cumulative value across an ongoing engagement; a proven skill with no memory or plan restarts each time. The Founder's challenge of 2026-12-21 | Revision 1's "the product is the Skill Packet" and a skill-only proof as the whole story | The Founder's three-phase example; the same model already sits in `ROADMAP.md` section 10 (WC-174, 2026-11-26) | The engagement model and its persistent context |
| Persistent context is reused, not redesigned | WC-213 already specifies per-relationship context with provenance, Said and Observed, isolation and erasure | A new memory store designed beside it | `work-contracts/WC-213-owner-memory-and-loop.md` WC213-R027 to R045 | Reuse before replacement |
| Do not mix constitutional principle with engineering direction | Principles endure; engineering paths change | One merged document | Amendment and Founder-proposal conventions in `constitution/` and `strategy/` | The two-file separation |
| Where the direction is recorded | Genesis is Class 1: "Immutable unless superseded by newer Genesis Version", so a Genesis entry means a new Genesis version, the heaviest and least reversible route. Genesis already holds "Business Outcome First" (every capability must answer what measurable business outcome it improves), which anchors rule A. The design review preferred Genesis over an amendment; I recommend against recording an unproven design in the immutable layer | A Genesis version now; a constitutional amendment for the whole direction | `constitution/GENESIS.md` lines 30, 276 and 583; `GENESIS.md` Decision Classification; Founder Resolutions (FR) already exist as a vehicle (FR-006 holds the roadmap) | The Founder chooses. My recommendation [P]: record the direction as a Founder Resolution with this proposal as its history; promote the design invariant and rules A and D to a Genesis version only after Milestones A to C prove the model; use an amendment only for a binding obligation, authority or protection, which the Constitutional Analyst (invoked only if the Founder requests it) would identify |
| Calendar approval as per-item confirmation (decided 2026-12-21) | Approving a plan and authorising execution stay different, but an approved item that names its exact content and version, channel and destination, and timing is already a precise per-act confirmation | "Not automatically" (no calendar approval ever counts); blanket calendar approval | Founder, 2026-12-21: "Adopt the second version." Reviewer recommendations are not Founder decisions; this one is | Standing authority (rule F) cannot relax exact-item confirmation or override `PublishSandboxOnly`; the Founder decides any change |
| The hybrid package model (decided 2026-12-21) | A customer buying a service entitlement must not automatically grant authority to spend money on third parties; WAOOAW's own resource use is its own cost | One package price or one permission covering all three | Founder, 2026-12-21: "Adopt the three-part commercial model." The Starter resource settings (80 mid-tier calls, 5 images, 30 WhatsApp windows, a Rs 2,000 minimum ad wallet) are internal settings, not approved customer entitlements | Prices, quantities, ad budgets and spending permissions remain separate decisions |

## 14. Design continuity and non-negotiable constraints (instructions to every later session)

Every Platform IT Expert, Solution Architect, Enterprise Architect or Genesis session must:

1. Read the constitutional proposal and this roadmap before proposing implementation.
2. Treat the **[D]** decisions as authoritative, not as suggestions to reinterpret. Improve the engineering approach if evidence shows a better one, but never silently change the product objective or its granularity when decomposing work.
3. Inspect existing contracts and reuse working architecture before proposing replacements.
4. Distinguish repository facts, verified external facts, secondary claims, assumptions and proposals, as the tags above do.
5. Never treat synthetic replay success as real customer outcome proof.
6. Never present an owner-executed action as autonomous execution.
7. Never claim business impact from task-completion evidence.
8. Never generalise the packet architecture before the first DMA proof passes.
9. Never read a design document, a Work Contract draft or a reviewer's recommendation as implementation authorisation.
10. Never name a skill, or define a skill's identity, after a channel.
11. State the evidence limit of every provider (what it can and cannot establish) before building on it.
12. When this record and the repository disagree, report the disagreement to the Founder; do not resolve it silently.
13. Treat the product as the employed professional with persistent context, a versioned plan and workstreams. Never reduce a task to "make one skill or one conversation better" without stating how it serves the engagement.
14. Reuse the Founder's recorded engagement model (`ROADMAP.md` section 10, WC-174) and the persistent-context contract (WC-213) before proposing any new journey, memory or planning structure.
15. Never let a skill start from a blank prompt: it inherits the relevant engagement context, and its outcome is written back to it.
16. Never state a package allowance as a deliverable count unless the Founder has approved that package definition.
17. Never announce that the employed-professional model, or DMA, is "proven" because one isolated skill passed (section 8).
18. ADR-064 and ADR-071 (and ADR-062 to ADR-069) were accepted by the Founder on 2026-12-21 and may be extended as foundations. ADR-069 decision 6 and ADR-070 remain proposed and must not be relied on as accepted.
19. Never widen the first proof beyond one factual or business-description gap on the test business's website without the Founder's decision.
20. WC-224 excludes rule F, standing delegated authority, retention, purge and erasure. The erasure semantics of WC213-R036 (the deletion-record operation), R035, R044 and R045 (which conflicts with Article XI), and the removal behaviour of WC174-R011, are one unresolved constitutional dependency. WC-224's Milestone C reuses only append-only event recording and replay; it never invokes, implements, inherits or tests those operations, and stops and returns to the Founder if the mechanism cannot be had without them.
21. All five memory kinds are customer-scoped Customer Evidence Ledger content, held by WAOOAW as custodian; the persistent context is never an extension of the Professional Experience Ledger (Constitutional Analyst review, `reviews/R-2026-12-21-constitutional-analyst-article-vi-review.md`).
22. A fixture may not return a field its declared source cannot provide; the existing skill-1b day-7 replay is a recorded finding, not to be edited under WC-224.

## 15. Status

| Item | Status |
|---|---|
| This design direction | Accepted in conversation as the design approach (2026-12-21); the engagement model is the Founder's own (2026-11-26 and 2026-12-21); not ratified |
| Constitutional proposal | PROPOSED (revision 3, incorporating the Constitutional Analyst's review) |
| Constitutional amendments (rule F; the Article XI floor against erasure and purge) | DRAFTED as proposals (2026-12-21, Founder drafting authorisation): `strategy/constitutional-proposals-2026-12-21/`. Not ratified; rule F not usable; no WC-213 change |
| ROADMAP deviation or WC-174 story | Dedicated WC-224 linked to WC-174, placement under `ROADMAP.md` section 8 approved by the Founder (governance only) |
| WC-224 and its specification | Revision 3. Milestone A authorised, implemented and merged (PR #739, `c40fe8f2`, 2026-12-21). Milestones B, C and D not authorised |
| Source code, fixtures, implementation | Milestone A only (synthetic, in memory); everything else not authorised |
| Broader platform generalisation | Out of scope |
