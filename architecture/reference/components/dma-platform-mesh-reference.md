# DMA And Platform Mesh Reference (Promotion Candidate)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-platform-mesh-reference.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005) |
| Work Contract | WC-208 (deliverable 1 of 5: promotion) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation, deployment, provider connection or spend is authorized |
| Binding force | Sections marked **[ADR]** bind only when the matching request in [dma-platform-mesh-adr-requests.md](dma-platform-mesh-adr-requests.md) is accepted by the Enterprise Architect and the Founder. Unmarked sections restate decisions already fixed by an accepted ADR, a ratified claim or a recorded Founder decision |
| Source of the content | `strategy/dma-brainstorm/` (Enterprise Architect proposal of 9 December 2026), checked against the repository on 10 December 2026 |
| Founder decisions carried | D1 to D15 in [HANDOVER-TO-SOLUTION-ARCHITECT.md](../../../strategy/dma-brainstorm/HANDOVER-TO-SOLUTION-ARCHITECT.md) section 2 |
| Next deliverable | Per-group OpenAPI contracts (deliverable 2, its own Work Contract), which may not start for a group until its **[ADR]** rows are resolved |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 4). ADR-069 (executors E1 to E5, addendum to ADR-063), ADR-070 (the conversation layer) and ADR-071 (closed proposal kinds and stable skill ids) are PROPOSED, taken in the Founder's role pending his confirmation |

This file exists so that nothing a Solution Architect needs lives only under `strategy/`. It does not repeat the scenario
JSON or the owner-voice examples; those stay in the brainstorm pages and become conformance fixtures in deliverable 2.

## 2. What This Reference Changes And What It Does Not

It states the DMA to platform mesh as reference architecture. It does **not** change a ratified ADR. Where the mesh
overlaps an accepted ADR, this document follows the ADR and records the overlap in section 4 and in the ADR requests. It adds
no technology, no service and no price.

Constitutional basis (each claim text was read on 10 December 2026; the handover cited some from memory, see ADR request
REQ-09): C-002 and C-023 (evidence first), C-036 (skills as units), C-041 (tool authorization by Decision Space), C-043
(customer spend ceiling), C-049 (honest limitation), C-051 (resource boundaries communicated to the customer), C-056
(advertising intermediary duties), C-058 (video brief before generation), C-059 (traceability), C-061 (media safety scan),
C-062 (AI-specific threat defence), C-063 (data minimisation), C-078 (PII scrubbing before an external model call), C-079
(fail-safe halt without the Constitutional Engine), C-088 to C-091 (billing profile, margin floor, price protection, Thread
Catalog); ADR-020, 021, 024, 026, 029, 034, 035, 040, 042, 043, 044, 046, 049, 051, 052, 057, 059.

## 3. Trust Boundary Rules

Rules TB-1 to TB-11 restate rules R1 to R11 of the mesh blueprint. The right column says what already enforces the rule.

| ID | Rule | Already fixed by | Status |
|---|---|---|---|
| TB-1 | **Propose, never execute.** Every DMA result is an artifact or a plan whose side-effects list is empty. The platform approves, pays and acts | Founder D2; `digital_marketing/skills.py` returns `sideEffects: []`; ADR-059 advisory-only Trial profile (Trial only) | **[ADR]** extends ADR-059 from the Trial profile to every skill |
| TB-2 | **One door to paid services and provider accounts.** Models, media, messaging, ads and observation sources are reached only through platform gateways. DMA holds no provider, model or customer credential | Founder D3; ADR-042 (every external call passes the Constitutional Tool Gateway); ADR-059 (adapter has no credential beyond its workload identity); custody decision of 26 November 2026 | **[ADR]** |
| TB-3 | **Every call carries identity and budget:** relationship, skill, operation, plan and cost estimate | ADR-046 delegated-context envelope (60-second, BP-signed); section 6 below | **[ADR]** adds operation and artifact binding to the envelope |
| TB-4 | **Exact-version approval.** An artifact is approved by content hash; any change needs a new approval and a new policy verdict; execution refuses an unapproved hash | Publication contract section 8.3 (idempotency and state) and the `hash` rules in the conversational employment contract | **[ADR]** states it as a platform-wide invariant |
| TB-5 | **Cheap before costly.** Media and ad calls follow the ladder idea, sketch, preview, final, enforced by the gateway | C-058 (brief approved before any generation) | **[ADR]** |
| TB-6 | **Consent and policy before send.** Every outbound message, post or ad has a stored verdict for its exact hash | Existing consent rules in the C/D/E contract | **[ADR]** |
| TB-7 | **Events close the loop.** Results return as append-only events and feed each skill's learns-from links; nothing is learned from another customer's data | C-034 (data isolation); C-056 (5) | Unmarked |
| TB-8 | **Private by default.** DMA is internal-only. It is reached only from Professional Runtime over mutual TLS with an exact workload identity. No customer bearer token reaches DMA | ADR-049 (Professional Runtime is the sole ordinary caller); ADR-046; ADR-059 | Unmarked |
| TB-9 | **Versioned contracts.** The skill catalogue, schemas and prompt layers are versioned; a new skill version is replayed against the test conversations before it is switched on | ADR-043 section 5 (skill versioning); ADR-054 to 056 (acceptance evidence) | **[ADR]** adds prompt layers and replay |
| TB-10 | **Fail safe and visible.** A gateway failure leaves the artifact unexecuted and tells the owner. No silent retry spends money | ADR-031 and C-079 (fail-safe halt); ADR-042 exception translator | Unmarked |
| TB-11 | **One conversational voice.** Every message an owner reads is composed by the platform's conversation layer in one voice; **a skill returns structure (`OwnerMessage`), never owner prose.** The shared prompt layer L2 carries the conduct; the policy check `voice.conduct` and the composer call one linter. A message to an owner's customer is a different object: a skill-authored draft inside a proposal (`MESSAGE_REPLY` or `MESSAGE_OUTBOUND`), checked by group I with the same linter and approved by the owner as an exact artifact | Founder D5; profiling walkthrough; ADR-070 decisions 1, 5 and 8 (PROPOSED, taken in the Founder's role pending his confirmation; pack O) | **[ADR]** |

Two further rules come from the repository, not the brainstorm:

| ID | Rule | Basis |
|---|---|---|
| TB-12 | Content read by the observation gateway (pages, posts, reviews, search results) is **untrusted data**. It is passed to a model only as quoted evidence inside layer L5, never as instruction, and prompt-injection screening applies before it reaches a model | C-062 |
| TB-13 | Text sent to an external model, and every contact record field, passes PII scrubbing or minimisation first | C-078, C-063 |

## 4. Topology And The Open Call-Direction Decision

Existing and accepted: Professional Runtime (PR) is the **sole ordinary caller** of the DMA adapter; the adapter is a private
service with no public ingress, ports `8443` (adapter v1) and `8444` (private mutual TLS) and `default-deny` egress (ADR-049,
ADR-059). The ports named in the assignment are **inbound listeners of DMA**. They do not carry a DMA-initiated call.

The mesh blueprint, however, draws groups B, C, D, E, F, H, I, J, K, M and N as calls that **DMA starts** towards Business
Platform (BP), AI Runtime (AIR) and the gateway. No accepted ADR allows an adapter to originate a call, and ADR-049 denies
undeclared egress. The path is therefore a design decision, not a detail **[ADR]** (REQ-01):

| Option | Shape | Fit with accepted ADRs | Main cost |
|---|---|---|---|
| **A. PR-mediated tool loop (recommended)** | DMA returns *tool requests* (observe, infer, estimate, check) with its partial result. PR runs each request through the Constitutional Tool Gateway (ADR-042) and BP, then re-invokes DMA with the results. DMA never originates a connection | Keeps ADR-049 (sole caller, default-deny egress) and ADR-059 unchanged; TB-1 and TB-2 become structural, not conventional | Extra round trips; the operation protocol needs a resumable multi-step form (the adapter already advertises streaming and replay) |
| B. DMA as an mTLS client of platform endpoints | DMA calls a platform gateway directly with its own workload identity | Needs an ADR-049 amendment (egress and callee allow-list) and an ADR-046 route matrix for adapter-to-platform calls | A new inbound attack surface on BP and AIR from an agent image; each route needs its own identity and rate policy |

Until REQ-01 is decided, every group contract in deliverable 2 is written **transport-neutral**: the same request and response
body, once as a tool request (A) and once as a direct call (B). The body, errors, idempotency and conformance cases do not
differ.

## 5. The Fourteen Groups

"Proposed owner" is the container that owns the data or the action. It is the Solution Architect's decomposition and is
confirmed in the ADR requests. "Today" follows the 9 December 2026 code survey, re-checked where noted.

| ID | Group | Proposed owner | Existing seam to extend | Today | Status |
|---|---|---|---|---|---|
| A | Skill invocation | PR calls the DMA adapter | ADR-049 transport, ADR-046 identity, `employment-interface-manifest.v1.json` | Verified in code | Unmarked, plus the operation vocabulary in section 7 |
| B | Customer context and improvement ledger | BP (data owner) | Relationship workspace (ADR-057), conversation core | Partly | **[ADR]** REQ-07 |
| C | Observation gateway | **Open** (candidate: PR through the Constitutional Tool Gateway) | ADR-042 CTG, ADR-020 MCP tool servers | Partly (public page reads exist in emulators) | **[ADR]** REQ-02 |
| D | Inference gateway | AIR | ADR-029 provider selection, Founder Models registry (WC-198), ADR-042 `llm.complete` | Verified in code | Unmarked, plus prompt layers |
| E | Media gateway | **Open** (candidate: AIR) | Voice and media gateways, WC-062 voice contracts | Partly | **[ADR]** REQ-02 |
| F | Approvals | BP | Approval and inference-approval surfaces | Verified in code | **[ADR]** exact-hash and exception-only mode |
| G | Execution (executors) | PR workflow with the Constitutional Tool Gateway | Publication contract section 8, Temporal, WC-149 custody interface | Partly (Facebook text publish live for testers) | **[ADR]** REQ-02 |
| H | Connections | BP | `ICustomerConnectionInterface`, custody decision of 26 November 2026 | Verified in code | Unmarked, plus scope-upgrade events |
| I | Consent and policy | BP | Consent rules in the C/D/E contract; Constitutional Engine remains the authority at execution | Specified only | **[ADR]** REQ-06 |
| J | Unified inbox and contact record | BP | Conversation core, customer engagement workspace | Partly | **[ADR]** REQ-07 |
| K | Scheduler and publishing queue | PR (Temporal) | Temporal workflows, owner outbox | Specified only | Unmarked |
| L | Events and metrics | BP event store, delivered to DMA through PR | ADR-044 audit sink for proof; BP events for results | Partly | **[ADR]** REQ-07 retention |
| M | Credit and billing | WBE (ADR-034) | Bucket reserve and release, Usage Meter, Thread Catalog (C-091) | Partly | **[ADR]** REQ-04 |
| N | Owner channels and notifications | BP | Owner WhatsApp journey and outbox, email alerts | Verified in code | Unmarked |

### 5.1 Corrections after the build packs (2026-12-10)

Reading the code for the build packs ([dma-mesh-decision-record.md](dma-mesh-decision-record.md), packs A to N) changed the
owner and seam columns above. **Where this section and a pack disagree, the pack governs.**

| Group | Correction | Pack |
|---|---|---|
| A | The wire operation stays the domain operation (`(skill_id, operation)` in `OPERATIONS`); observe, infer, explain, simulate, plan and improve are internal phases, not wire operations | A |
| B | Mostly built in the Agent Operation items and the profile field list (`ProposeAsync` is the only intake); provenance maps onto `Origin`, `SourceRef` and the author states | B and L |
| C | The gateway already requires a Billing Engine reservation before every call; a public-read pattern exists (YouTube, call ledger); a safe-fetch control is new and mandatory | C |
| D | Extends the existing governed inference chain with a second operation kind (`SKILL_COMPLETION`) and a third (`CONVERSATION_SERVICE`, ADR-070); prompt layers are new | D |
| E | The only genuinely new group; images first | E |
| F | Owner records are Agent Operation items (FD-23); WC-170 artifacts are created from approved versions | F |
| G | Executors are operations on `ICustomerConnectionInterface` run from the Agent Operation publish path in BP, not PR workflows; Instagram media publishing is the new part. ADR-069 (PROPOSED): one CE action type `REAL_WORK_EXECUTE_STEP` with a closed `operation` field, one `SandboxGuard`, one narrow interface per family over one custody component | G |
| H | Largely built; adds richer facts, a scope map and connection events | H |
| I | Business and channel rules only; Constitutional Engine evaluators stay authoritative | I |
| J | The lead aggregate is specified (contract 7.5); contact, thread and consent storage is new | J |
| K | The calendar and publish step are the Agent Operation's; PR adds slot planning and timing | K |
| L | Results come from the real-work timeline and outcome trace; the ledger is new | B and L |
| M | Extends the Billing Engine offering-usage chain; adds estimate, ladder, expiry, balance | M |
| N | Maps onto the existing alert policy PG-24; no second policy | N |
| O | A fifteenth group, added after the blueprint: the conversation layer (router, `OwnerMessage`, voice composer, journey planner, language), in Professional Runtime with its inference on the kind `CONVERSATION_SERVICE`. ADR-070 (PROPOSED, taken in the Founder's role pending his confirmation) extends ADR-043 and TB-11 | O |

## 6. Shared Envelope And Conventions

Every group follows these conventions. They apply whichever transport REQ-01 selects.

| Item | Rule |
|---|---|
| Identity | Short-lived workload credential bound to relationship, operation and artifact (hash where one exists). Never a customer bearer token |
| Context fields | `relationship`, `skill`, `operation` (one per skill step), `plan`, `trace`, `idempotency-key` |
| Idempotency | The same key returns the same answer and charges once. A key is scoped to relationship and operation |
| Fail closed | If a check cannot complete the verdict is `HOLD_FOR_OWNER` or `DENY`, never `ALLOW` |
| Attribution | Every response carries customer, skill, operation, plan and cost, so the ledger and the credit guard can attribute every rupee |
| Provenance | Every stored fact carries one of `SAID`, `OBSERVED`, `INFERRED`, `OWNER`, with date and evidence |
| Voice | Owner-facing text follows TB-11 |
| Errors | RFC 9457 problem details (as ADR-049), with the machine code from section 13 |
| Versioning | Contract version in the path; breaking change needs a new major version |
| Required in every group contract (deliverable 2) | Protocol semantics, identity, authorization, limits, idempotency, errors, timeouts, retries, compatibility, telemetry and degraded behaviour |

## 7. Skill Unit Standard (extends ADR-043) [ADR] REQ-03

ADR-043 already defines a skill as the smallest independently testable, versionable unit, with a catalogue, pinning at
assignment and a major and minor version rule. This reference **does not replace it**. It adds what a *DMA* skill declares so
that one skill can be built, replayed and improved without invention.

A DMA skill declares, in the skill manifest:

1. **Identity and version** (ADR-043), plus its plan depth in Starter, Runner and Winner.
2. **Connect:** the connections and observation sources it needs and the owner action each requires.
3. **Baseline and goal ladder:** the first measured starting point, and a goal that is an improvement from it, never an activity
   count.
4. **Six operations**, each a versioned operation of group A: `observe`, `infer`, `explain`, `simulate`, `plan` (the *act*
   step proposes), `improve`. A skill may omit an operation only by declaring why.
5. **Prompt layers L1 to L6:** L1 house rules (fixed, constitutional), L2 marketing doctrine and house voice, L3 domain pack,
   L4 skill prompt, L5 customer context (assembled by the platform per turn from stored facts), L6 this turn. L1 to L4 are named
   and versioned; no free-form prompt reaches a model.
6. **Guard rails:** the structure that must never be left to a model: consent, limits, approvals, spend caps, evidence rules.
7. **Improvement:** the measure, the baseline, the experiment cadence and the improvement score against the customer's own
   baseline over 90 days, with confidence.
8. **Dependencies:** `needs`, `any-of`, `learns-from`, and the platform services it uses (mapped to groups).
9. **Evidence class and conformance:** the replay conversations and CCT identifiers that must pass before the version is enabled.

The 90 and 10 rule: reasoning, inference, explanation, simulation, drafting and improvement are model work; consent, caps,
approvals, evidence labels and the audit trail are deterministic structure. A skill that only repeats given inputs, or that
accepts an owner's claim without evidence, fails the rule (Founder D1, with the code finding of 9 December 2026).

**Reconciliation required:** ADR-043 puts the catalogue in a BP `skills` table; ADR-059 and ADR-051 serve the employment manifest
from the adapter. Which is authoritative for a DMA skill is REQ-03 question 1. The catalogue manifest is generated from
`strategy/dma-brainstorm/skills-data.js` and `skills-full-*.js`. Skill identifiers there (for example `4`, `P5`, `TH`) must be
reconciled with the DMA specification numbering before generation (handover item 10).

**Closed vocabularies, DECIDED 2026-12-10 (Enterprise Architect, batch 3 sections 3.3 and 3.4):** ADR-071 (PROPOSED, taken in the Founder's role pending his confirmation) fixes the closed list of 18 proposal kinds (a proposal has a kind and a payload type), the stable skill id as the only wire id (41 ids for the 42 catalogue skills; skills 4 and 5 share `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` with a required `channel`), catalogue codes as labels in `catalogueCodes[]`, scheme-qualified `legacyAliases` that never resolve a skill, and the manifest `prerequisites` and `proposalTypes[]` blocks. The skill manifest is the only authoring source (ADR-064). Identifiers in the brainstorm data are labels, not wire ids.

## 8. Gateways And Executors

### 8.1 Observation sources (group C) [ADR] REQ-02

Facts, not pages: the gateway returns small tagged facts with evidence, date, retention and cost. A partial answer is allowed
and names its limitation. Results are cached per customer and source, so profiling, set-up and analytics share one read.

| Source | Access | Cache | Terms to apply |
|---|---|---|---|
| `instagram.public_profile` | Public | 24 h | Public data only; nothing behind a login |
| `facebook.page_public` | Public | 24 h | Public data only |
| `google.place_public` | Public | 24 h | Google data kept at most 30 days; no cross-customer comparison |
| `google.business_profile` | Connected | 6 h | Same Google limits; owner consent for automated replies; needs Google approval |
| `meta.page_insights` | Connected | 6 h | Meta terms; needs App Review |
| `search.local_results` | Public | 12 h | Provider terms and rate limits |
| `site.audit` | Public | 7 days | Robots rules |
| `competitor.public` | Public | 24 h | Public only; names never shown to other customers |
| `meta.ad_library` | Public | 24 h | Library terms |

Each read has a cost line (a Thread Catalog entry, C-091) and counts against a monthly read budget per plan (Founder D6).

### 8.2 Execution pre-flight (group G) [ADR] REQ-02

An executor acts only if all hold, checked in this order: (1) artifact hash equals the approved hash; (2) a current
`ALLOW` verdict exists for that hash; (3) a valid credit reservation exists for any cost; (4) the connection is healthy and
holds the needed scope; (5) caps, quiet hours and the channel window allow it now; (6) no kill switch is set for the skill or
customer; (7) the idempotency key has not already succeeded. The Constitutional Engine validation of ADR-042 runs in the same
pipeline and is not replaced by these checks.

### 8.3 Executor catalogue and promotion path

Order fixed by the Founder (D12): Instagram publish, then owner-approved reply executors, then boost.

| Executor | Provider and permission | Today | Note |
|---|---|---|---|
| `facebook.post.create` | Meta Pages | Live for listed testers | Already works |
| `instagram.media.publish` | Meta Instagram content publish | Emulator | Two steps (container, then publish), resumable by container id |
| `instagram.comment.reply`, `facebook.comment.reply` | Meta comments | Emulator | Second App Review submission |
| `gbp.review.reply`, `gbp.post.create` | Google Business Profile | Not built | Google access; owner consent for automated replies |
| `whatsapp.session.reply`, `whatsapp.template.send` | WhatsApp Cloud API | Owner channel only | Business number needs the partner route (parked) |
| `meta.ads.boost.create`, `pause`, `budget.update` | Meta Marketing API, WAOOAW-owned ad account | Emulator | Needs Full access and the cap; see REQ-05 |
| `email.send` | Email provider | Not built | Sender authentication and consent |
| `media.render` | Media vendors through group E | Partly | Behind the credit guard and label rules |
| `website.publish` | Hosting provider | Not built | Owner owns domain and hosting |

Promotion path per executor: emulator, tester or sandbox account on Demo, live with a customer allow-list, general
availability. A step passes by its conformance cases, not by date. Receipts carry provider object id, link, time and actual
cost, and feed the credit guard (commit) and the ledger (result).

**ADR-069 pointer (PROPOSED, taken in the Founder's role pending his confirmation; addendum 1 to ADR-063):** the admitted executor operations are closed by name and by effect class (`PUBLIC_POST`, `PUBLIC_RECORD_EDIT`, `PUBLIC_REPLY`, `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST`, `RESERVATION`); a public reply counts; every consequential call is the CE action type `REAL_WORK_EXECUTE_STEP` with a required closed `operation` field; pre-flight step 5 is one `SandboxGuard.Check(family, targetKind, targetRef)` for all families, on by default and failing closed; each family has its own narrow interface over one custody component; bookings are stored in the Contact Book of ADR-068; a connected read is not an executor and runs in BP. Decision 6 of ADR-069 (a pause that removes risk may run while the Constitutional Engine is unavailable, only for triggers already latched) is severable and needs the Founder's separate acceptance; until then the stricter rule stands.

## 9. Credit Guard And Cost Ladder (group M) [ADR] REQ-04

The credit guard is **not a new service**. ADR-034 already provides a per-customer wallet with buckets, a balance check, a
reservation lock before execution with release on failure, a Usage Meter and a ration gate before model dispatch. The guard
extends WBE with:

| Step | Operation | Result |
|---|---|---|
| 1 | Estimate | `PROCEED`, `NEEDS_OWNER_YES` or `DENY`, with low, high and basis |
| 2 | Reserve | A time-limited hold so two skills cannot spend one allowance |
| 3 | Commit | Actual cost recorded; difference returned |
| 4 | Release | Hold freed on cancel or failure |

States: `ESTIMATED` to `RESERVED` to `COMMITTED`; `RESERVED` to `RELEASED` or `EXPIRED`.

Ladder, as rules: a preview needs an approved sketch (unless the plan marks the item simple); a final render needs an approved
preview; one controlled retry is inside the allowance and a second returns `NEEDS_OWNER_YES`; a single item has a hard
ceiling and a month a hard cap, both read from the Pricing screen, never typed into a skill.

Constraints that bind the design:

- Every metered unit (model call tier, image, clip, avatar minute, read, template message, boost rupee) needs a Thread Catalog
  entry before cost is incurred (C-091). A price or limit without a catalog basis is a stop condition.
- Allowances come from the reverse-journey estimate plus a 50% buffer (D6). One top-up pack costs 25% of the monthly hire price
  (D7). The existing top-up table in `dma-bundle-definitions.md` section 5 is unit-priced and stale (handover item 2); REQ-04
  names which prevails.
- Customers see the package price only (D9); per-skill prices stay internal. The owner must still be told remaining capacity in
  plain terms (C-051).
- Package prices must exceed the bundle cost floor by the Founder-set minimum margin (C-089). The estimator shows the candidate
  prices do not meet a 55% floor. This reference sets no price.
- The included boost (D14) is governed by REQ-05 before any executor spends on it.

## 10. Consent And Policy (group I) [ADR] REQ-06

Purpose: nothing goes out, and nothing is shown for approval, until it is checked. The verdict is stored with the artifact hash
and the rule-set version, so a rule change can be replayed against past artifacts.

| Check | Tests | Outcome when failed |
|---|---|---|
| `consent.optin` | Recorded opt-in for channel and purpose; no STOP | `BLOCK` |
| `channel.window` | WhatsApp 24-hour window; Instagram private-reply window; template outside the window | `BLOCK`, or suggest the approved template |
| `quiet_hours` | Owner and customer quiet hours; frequency caps | Delay to the next allowed time |
| `claims.domain` | No guaranteed results, no skin before-and-after, no medical claims, age rule | `ALLOW_WITH_CHANGES` with wording |
| `offer.terms` | Price and offer match the approved list | `HOLD_FOR_OWNER` |
| `ai.label` | Visible label and metadata on AI video and audio | `ALLOW_WITH_CHANGES` |
| `likeness.consent` | Written, revocable consent for any face or voice | `BLOCK` |
| `ai.disclosure` | First reply says it is an assistant | `ALLOW_WITH_CHANGES` |
| `voice.conduct` | The house voice (TB-11) | `ALLOW_WITH_CHANGES` |

Verdicts: `ALLOW`, `ALLOW_WITH_CHANGES`, `HOLD_FOR_OWNER`, `BLOCK`. If the service or a source of truth is unavailable the
verdict is `HOLD_FOR_OWNER`. Execution refuses an artifact without a current `ALLOW`.

Rule sets are maintained by the Founder and the domain owner; counsel advises and does not own them (D8). Rule content that
depends on a legal reading (AI labels under the IT Rules, ASCI, DPDP, the WhatsApp AI-provider clause) is **not decided here**:
the questions are collected in the ADR requests for counsel.

Boundary with the Constitutional Engine: group I is a business policy check. It does not replace `CE.ValidateAction`, which
remains the constitutional authority on every tool call (ADR-042, C-041) and halts on CE unavailability (C-079). REQ-06
states the order and which verdict wins when they differ.

## 11. Unified Inbox And Contact Record (group J) [ADR] REQ-07

| Object | Holds | Key rules |
|---|---|---|
| Contact | Name, identities per channel, language, source and campaign, consent entries, stage (`new`, `qualified`, `booked`, `repeat`, `lost`), lost reason, owner notes | Created on first message; every field carries provenance |
| Thread | Channel, state (`OPEN`, `WAITING_OWNER`, `MUTED_BY_OWNER`, `CLOSED`), last inbound time, summary, hand-over history | A muted thread accepts no agent reply until the owner hands it back |
| Consent entry | Wording in the person's words, time, channel, purpose, STOP and withdrawal | Marketing needs a live entry; STOP revokes all marketing at once |
| Merge proposal | Two contacts, evidence, confidence | Automatic only when the person typed the link herself (D11); otherwise the owner confirms |

The contact is a **business's own customer or lead**, not the WAOOAW employment relationship. ADR-057 makes one BP workspace
authoritative per (tenant, relationship); REQ-07 states whether contacts and threads are projections of that workspace or a
separate owner, and who owns the conversation tables shared with the WhatsApp conversation engine (ADR-053). Erasure on a
data request removes or anonymises a contact and keeps only what law requires.

## 12. Improvement Ledger And Benchmarks (groups B and L) [ADR] REQ-07

| Entry | Holds | Key rules |
|---|---|---|
| Prediction | Skill, operation, metric, low and high, confidence, horizon, basis | Written before acting; ranges only; "not enough data" allowed |
| Result | Measured value, source, time | Written by the platform, never by DMA |
| Reconciliation | Inside or outside the range, error size | Computed by the ledger |
| Lesson | What changed, what to do differently, experiment record | Read by the skill before its next run |
| Improvement score | Change against the customer's own baseline over 90 days, with confidence | Not shown below the minimum data (60 days in the worked cases, a placeholder) |
| Benchmark | Public benchmarks for domain, city and metric, plus the customer's own history | No cross-customer pooling (TB-7); source and date on every number; Google-derived data kept at most 30 days |

Retention of derived numbers that outlast their Google source is **open for counsel** (handover item 6).

## 13. Error Vocabulary

Machine codes by group. A contract may add codes but not rename these.

| Group | Codes |
|---|---|
| A | `skill_disabled`, `version_unsupported`, `context_missing`, `cancelled` |
| C | `needs_connection`, `source_unavailable`, `rate_limited`, `terms_blocked`, `read_budget_reached` |
| D | `model_unavailable`, `budget_exceeded`, `prompt_version_unknown`, `context_too_large` |
| E | `ladder_not_satisfied`, `likeness_consent_missing`, `vendor_failed`, `label_failed` |
| F | `hash_changed`, `expired`, `not_authorised`, `duplicate` |
| G | `hash_mismatch`, `kill_switch`, `auth_expired`, `content_rejected`, `rate_limited`, `partial_failure`, `unknown_outcome`, `cap_exceeded` |
| H | `scope_missing`, `needs_repair`, `revoked` |
| I | `policy_service_unavailable` (verdict `HOLD_FOR_OWNER`) |
| J | `thread_muted`, `window_closed`, `consent_missing`, `merge_conflict`, `contact_not_found` |
| K | `cap_reached`, `quiet_hours`, `conflict`, `slipped` |
| B, L | `not_enough_data`, `retention_expired`, `scope_denied`, `prediction_missing` |
| M | `ladder_not_satisfied`, `allowance_reached`, `price_unknown`, `estimate_expired` |
| N | `owner_hours`, `channel_failed`, `too_many` |

Credit decisions are `PROCEED`, `NEEDS_OWNER_YES`, `DENY`. Execution-time behaviour: `auth_expired` marks the connection
`NEEDS_REPAIR` with no retry; `unknown_outcome` checks the provider before any retry and never auto-retries a spending
action; `partial_failure` resumes from the stored step and never repeats the first step.

## 14. Conformance Cases Carried To Deliverable 2

Thirty-nine cases are written in the brainstorm pages and are carried into each group contract **unchanged** (deliverable 2).
They are not copied here.

| Source page | Cases | Groups |
|---|---|---|
| `mesh-contracts-level-1.html` | 11 | C, I, M |
| `mesh-contracts-level-2.html` | 14 | J, B and L, G |
| `mesh-contracts-level-3.html` | 14 | A, D, E, F, H, K, N |

## 15. Not Promoted, And Why

| Item | Reason it stays outside reference architecture |
|---|---|
| Package prices, margins, allowances in rupees | Founder and Business Architect decisions; estimates are placeholders until the pilot pack runs (handover item 12) |
| Whether the included boost is a skill or a package line | Founder undecided (handover section 2) |
| WhatsApp partner choice | Parked by the Founder |
| Legal readings (labels, likeness, DPDP, retention, WhatsApp AI clause, review-reply automation, tax) | Need counsel; none is engaged |
| Outside-world facts (Meta, Google, WhatsApp, Razorpay, media vendors) | Dated evidence in `go-no-go.html`; re-read before a contract relies on one. The Graph API default of v21.0 expires 21 January 2027 |
| Tier-3 cross-customer learning | Conflicts with Meta and Google terms; excluded by TB-7 |
