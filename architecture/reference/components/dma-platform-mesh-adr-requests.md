# DMA And Platform Mesh: ADR Requests To The Enterprise Architect

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-platform-mesh-adr-requests.md` |
| From | Chief Solution Architect (Office 05, INST-005) |
| To | Chief Enterprise Architect (Office 04, INST-004), through the Founder |
| Work Contract | WC-208 (deliverable 1 of 5) |
| Status | **RAISED.** Nothing here is decided. This office does not create or amend an ADR (C-031 and the office Decision Space) |
| Companion | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md), whose **[ADR]** rows point here |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 5) |

## 2. Finding That Changes The Handover

The handover (section 3) proposes four **new** ADRs: trust boundary, skill unit standard, platform tool gateway, and credit guard.
Three of the four overlap an accepted ADR. Writing them as new decisions would create two rules for one subject, which the
handover itself lists as a stop condition. They are therefore raised as **amendments or extensions**, and only REQ-01 and REQ-05
may need a new decision.

| Handover proposal | Accepted ADR that already covers it | Raised as |
|---|---|---|
| ADR: DMA and platform trust boundary | ADR-049 (PR is the sole ordinary caller, default-deny egress), ADR-059 (no credential, advisory-only Trial profile, exact identity), ADR-046 | REQ-01 (new or amend) |
| ADR: skill unit standard | ADR-043 (skill definition, catalogue, versioning), ADR-035 | REQ-03 (amend ADR-043) |
| ADR: platform tool gateway | ADR-042 (Constitutional Tool Gateway as a shared library, provider registry), ADR-020 | REQ-02 (amend ADR-042) |
| ADR: credit guard and cost ladder | ADR-034 (WBE reserve and release, Usage Meter, Thread Catalog), ADR-024, C-089, C-091 | REQ-04 (amend ADR-034) |
| Amend ADR-026 | ADR-026 and C-056 (RATIFIED) | REQ-05 |
| Consent and policy reference | CE.ValidateAction (ADR-042, ADR-040, C-079) | REQ-06 |
| Inbox, contact record, ledger | ADR-057, ADR-053, conversation core | REQ-07 |

## 3. The Requests

**Status after the Enterprise Architect's second session (2026-12-10):** REQ-01 → ADR-062, REQ-02 → ADR-063, REQ-03 → ADR-064, REQ-11 → ADR-065, REQ-04 → ADR-066, REQ-06 → ADR-067, REQ-07 → ADR-068 (all PROPOSED, awaiting the Founder). REQ-05 answered by an interpretation memo (inside C-056; counsel for legal and tax). REQ-10 deferred (not an ADR). REQ-12 and REQ-13 answered earlier (ADR-061). REQ-08 pins: Graph v27.0, fallback v25.0 (see the draft Work Contract). REQ-09 unchanged.

**Status after the Enterprise Architect's third session (2026-12-10, [batch 3](dma-mesh-ea-batch-3-2026-12-10.md)):** REQ-14 → **ADR-070** (answered, section below). **ADR-069** (executors E1 to E5, addendum 1 to ADR-063: answers XD-1, XD-3, XD-4, XD-5, D-ADS-3 and D-BKP-3 of the executors pack; not a numbered request) and **ADR-071** (closed proposal kinds and stable skill ids, follow-up to REQ-03) are also **PROPOSED, taken in the Founder's role, pending his confirmation**. The Founder accepts, amends or rejects each on its own, and decision 6 of ADR-069 (the safe-direction pause while the Constitutional Engine is unavailable) separately (batch 3 question Q1).

Each request states the decision needed, why the existing text is not enough, the options, this office's recommendation (a
recommendation, not a decision), what it blocks, and the owner.

### REQ-01 Call direction and path between DMA and the platform

- **Decision needed:** how DMA reaches observation, inference, approvals, policy, credit and the other platform groups.
- **Why existing text is not enough:** ADR-049 says Professional Runtime is the sole ordinary caller and the adapter is not a
  callback target; ADR-059 says the adapter trusts only Professional Runtime; ADR-049 denies undeclared egress. The Founder
  assignment names ports 8443 and 8444, which are DMA's **inbound** listeners. No accepted ADR permits a DMA-initiated call.
- **Options:** (A) PR-mediated tool loop: DMA returns tool requests, PR executes them through the Constitutional Tool Gateway and
  BP and re-invokes DMA with results. (B) DMA as an mTLS client of platform endpoints, which needs an ADR-049 egress and callee
  allow-list and an ADR-046 route matrix for adapter-to-platform calls.
- **Recommendation:** A. It keeps ADR-049 and ADR-059 unchanged and makes TB-1 and TB-2 structural. Cost: a resumable
  multi-step operation protocol (the adapter already advertises streaming and replay).
- **Blocks:** the transport section of every group contract. Bodies, errors and cases are written transport-neutral meanwhile.
- **Owner:** Enterprise Architect, with the Security Architect for B.

### REQ-02 Platform tool gateway: observation, media and executors (amend ADR-042)

- **Decision needed:** (a) where observation tools run (group C) and where media jobs run (group E); (b) whether executors
  (group G) are Constitutional Tool Gateway tools in Professional Runtime; (c) how the provider registry expresses observation
  sources, source terms, retention and cost lines; (d) where the kill switch for a skill or customer lives.
- **Why existing text is not enough:** ADR-042 defines the gateway as a Python **library** imported by PR and AIR, "not a
  standalone service", and a provider registry per tenant. It has no observation source registry, no source terms, no ladder,
  no kill switch and no executor receipt shape. ADR-021 puts customer tokens in oauth-vault, while the custody decision of
  26 November 2026 (an experiment) keeps them in Key Vault behind `ICustomerConnectionInterface`; the publication contract
  still says vault (invariant 5). The gateway amendment must state which holds.
- **Recommendation:** keep the library form (no sixth service); observation sources, executors and media jobs become registry
  rows and tools; the observation tool runs in PR through the library so evidence and CE validation come for free. Confirm that
  group E runs in AIR beside inference.
- **Blocks:** groups C, E, G.
- **Owner:** Enterprise Architect; Platform Architect for hosting; Security Architect for the custody reconciliation.

### REQ-03 Skill unit standard for DMA (amend ADR-043, ADR-035)

- **Decision needed:** (a) which store is authoritative for a DMA skill: the BP `skills` table of ADR-043 or the manifest served
  by the adapter (ADR-059, ADR-051); (b) adopt the DMA skill template (reference section 7) as the standard form: six
  operations, prompt layers L1 to L6, baseline and goal ladder, improvement score; (c) how a prompt layer version is pinned,
  replayed and switched on, and who owns each layer.
- **Why existing text is not enough:** ADR-043 has tools, providers, DCM category, crystallizer and CCT suite but no prompt
  layers, no operations, no improvement loop and no replay gate. Two catalogues (BP table and adapter manifest) would conflict.
- **Recommendation:** amend ADR-043 so the manifest served by the adapter is the source and the BP table is its admitted copy at
  assignment; add the template as an optional block that DMA must declare.
- **Blocks:** the generated skill catalogue manifest and group A and D contracts.
- **Owner:** Enterprise Architect; AI Architect for layers and replay.

### REQ-04 Credit guard and cost ladder (amend ADR-034, ADR-024)

- **Decision needed:** (a) express estimate, reserve, commit, release and the ladder as WBE operations; (b) name each metered
  unit and its Thread Catalog entry (C-091); (c) which top-up definition prevails (D7, 25% of the monthly hire price, against the
  unit-priced table in `dma-bundle-definitions.md` section 5); (d) where per-skill allowances come from (the reverse-journey
  estimate plus 50%, D6) and who approves them.
- **Why existing text is not enough:** ADR-034 reserves a budget around a model call but has no ladder, no estimate-before-spend
  answer such as `NEEDS_OWNER_YES`, and no read or boost units. The bundle document is stale (avatar minute, Kling no longer a
  direct vendor, call allowances below the reverse estimate).
- **Constraint:** candidate prices do not meet the 55% margin floor (C-089). This request prices nothing. The Founder and the
  Business Architect decide.
- **Recommendation:** amend ADR-034; do not add a service.
- **Blocks:** group M; the S3 and S4 slices that spend.
- **Owner:** Enterprise Architect; Business Architect for prices; Founder for the floor.

### REQ-05 Included boost against ADR-026 and C-056

- **Decision needed:** whether ADR-026 and the ratified claim C-056 apply to the included, WAOOAW-paid boost (D14: 300, 500
  and 500 rupees a month), and if so how.
- **Conflict found:** C-056 (RATIFIED, LAW) applies "when WAOOAW ... pay[s] advertising platforms ... and bill[s] the customer
  for that spend" and then guarantees segregation per customer, **real-time visibility of every rupee spent**, pass-through of
  platform credits, read access to the sub-account, data sovereignty and a fixed fee. The mesh rule says the owner is shown "no
  bill" for the included boost. ADR-026 adds a customer-funded wallet, Invoice 2 and a 10% fee, which conflicts with D14 as the
  handover item 3 notes. It is unresolved whether an unbilled included boost is inside or outside C-056, and which of its
  duties survive if outside.
- **Why this is raised and not decided:** it is a constitutional interpretation. If the Enterprise Architect finds a
  contradiction, this becomes a Constitutional Blocker under the office stop rules.
- **Recommendation (for the decision maker, not a decision):** treat the included boost as inside C-056 for segregation,
  visibility and read access (the customer may see what was spent without being billed), and treat the wallet and 10% fee as
  applying only to a top-up the owner chooses (D7).
- **Blocks:** `meta.ads.boost.*` executors and any boost spend. Does not block the first executor (Instagram publish).
- **Owner:** Enterprise Architect and the Founder; counsel for the tax and advertising reading.

### REQ-06 Consent and policy service and its boundary with the Constitutional Engine

- **Decision needed:** (a) the order and authority between group I and `CE.ValidateAction`; (b) fail-closed behaviour when each
  is down (C-079 halts on CE unavailability; group I answers `HOLD_FOR_OWNER`); (c) rule-set ownership and versioning (D8,
  Founder and domain owner), and where the rule sets are stored and approved; (d) data the checks may read (consent entries,
  prices), under C-063.
- **Why existing text is not enough:** there is no consent service in the reference architecture; consent rules sit inside the
  agent contracts. Two policy authorities without an order would give contradictory verdicts.
- **Recommendation:** group I is a BP service that runs before approval; CE remains the final constitutional authority at
  execution; where they differ the stricter verdict wins and is stored with the hash.
- **Counsel questions (collected, not answered):** AI labels and metadata under the IT Rules amendment in force from 20
  February 2026 and ASCI guidelines due about 29 December 2026; likeness and voice consent; DPDP consent and retention; the
  WhatsApp AI-provider clause (Terms 4.7); automated replies to reviews; tax treatment of an included boost.
- **Blocks:** group I and every outbound action.
- **Owner:** Enterprise Architect; Security Architect; Founder for rule sets; counsel for legal readings.

### REQ-07 Inbox, contact record, improvement ledger and benchmark data ownership

- **Decision needed:** (a) whether contacts and threads are a projection of the single authoritative relationship workspace
  (ADR-057) or a separate BP owner, and who owns the conversation tables shared with the WhatsApp conversation engine (ADR-053 and the conversation-engine documents);
  (b) classification, retention and erasure for contacts, ledger entries and benchmarks; (c) the 30-day Google retention limit
  against derived numbers kept longer; (d) the prohibition on cross-customer pooling as an architecture rule.
- **Why existing text is not enough:** ADR-057 is **PROPOSED**, not accepted, and concerns the employment relationship, not a
  business's end customers. Retention needs counsel.
- **Recommendation:** treat the contact and thread as a new BP-owned aggregate beside the workspace, per relationship, with
  row-level isolation by relationship; treat the ledger as append-only (as ADR-044 does for proof) with a separate operational
  store for content.
- **Blocks:** groups J, B and L; slice S2 onwards.
- **Owner:** Enterprise Architect; Data Architect; counsel for retention.

### REQ-08 Graph API version (platform item, not an ADR)

`MetaGraphClient.DefaultGraphVersion` is `"v21.0"` (verified in `src/business-platform/Services/MetaGraphClient.cs`). The
handover says that version expires on 21 January 2027. A Work Component must move it, and the Instagram publish executor
(first build slice) depends on a current version. Owner: Platform IT Expert under its own Work Contract; this office specifies
the version policy in deliverable 2.

### REQ-09 Corrections to the handover claim citations

Handover section 7.3 cites claims "from memory" and asks that each be checked. Checked on 10 December 2026:

| Handover wording | What the claim text says | Action |
|---|---|---|
| C-023 "approval evidence and consent" | Evidence First: record evidence atomically before returning success | Cite C-023 for evidence; cite no claim for consent until REQ-06 names one |
| C-063 "consent" | Data minimisation: no PII not needed for the declared skills | Cite for TB-13 only |
| C-088 to C-091 "margin floor and top-ups" | Billing profile, minimum margin floor, price protection during a contract, Thread Catalog sovereignty. No top-up claim | Cite C-089 and C-091; the top-up rule is a Founder decision (D7) |
| C-049 "honest limitation" | Agent must say when it cannot deliver the stated outcome | Correct |
| C-056 "provider-spend rules" | Agency-model duties, see REQ-05 | Correct, but binding |
| C-061 "content safety" | Mandatory content safety scan before media is stored or delivered | Correct; add to group E |

Claims the handover omitted and the reference now cites: C-043, C-051, C-058, C-062, C-078, C-079.

### REQ-10 Exception-only approval (raised by pack F)

- **Decision needed:** whether a Decision Space may delegate approval and scope confirmation to a standing rule for named low-risk artifact types, with `APPROVAL` evidence marked `STANDING_RULE` bound to the rule version, and what `ArtifactBindingEvaluator` must require.
- **Why:** DC-3 of the AE-02 contract says a consequential step runs only with both records for the exact artifact, recorded by the owner or a named delegate. An automatic approval changes what the Constitutional Engine accepts.
- **Founder position (FD-3):** not at launch; later only for answers inside the approved price list and reminders from an approved template. Never for a first message to a new contact, spend, a claim about results, media of a real person, or a boost change.
- **Owner:** Enterprise Architect, Founder. **Blocks:** nothing at launch.

### REQ-11 A second inference operation kind (raised by pack D)

- **Decision needed:** may the conversation-inference chain admit `SKILL_COMPLETION` with an optional conversation id, composed versioned prompt layers sealed by Business Platform, and one-tier fallback. Amend ADR-029 (Amendment 3) or record under REQ-02.
- **Founder position (FD-14):** approved. **Owner:** Enterprise Architect. **Blocks:** pack D changes D1 to D3.

### REQ-12 Two lifecycles, one owner record (raised by pack G) - ANSWERED 2026-12-10

- **Answer (Enterprise Architect single-pass session): ACCEPT WITH CONDITIONS, scope mapping rejected.** The item approval may be the `APPROVAL` decision when the platform creates the artifact from the approved row. `PublishAuthority` may **not** be the `SCOPE_CONFIRMATION`; scope is a separate per-artifact owner or delegate act at scheduling. Conditions C1 to C12 and Constitutional Engine changes CE-1 to CE-3 are in [dma-mesh-ea-decisions-2026-12-10.md](dma-mesh-ea-decisions-2026-12-10.md). No ADR-062.
- **Original question:** confirm that an Agent Operation item approval plus the owner's standing publish authority satisfies the two decisions of DC-3. FD-23 is corrected accordingly.

### REQ-13 Content safety scanner (raised by pack E) - ANSWERED 2026-12-10 as ADR-061 (PROPOSED)

- **Answer:** Azure AI Content Safety in `southindia`, a library in AI Runtime behind `IContentSafetyScanner`, called through the gateway tool `content_safety.scan`; scan the exact post-label bytes before storage; fail closed; no bytes kept in quarantine; the reportable class halts the relationship and goes to a designated officer by a manual, counsel-defined procedure; customer uploads stay off. Full text: [ADR-061](../../../adr/ADR-061-content-safety-scanner-for-generated-media.md). **Founder acceptance required.**

### Corrections to earlier requests after reading the code (2026-12-10)

| Request | Correction |
|---|---|
| REQ-02 | Group G executors are not Professional Runtime tools. They are operations on `ICustomerConnectionInterface` called from the Agent Operation publish path in Business Platform (pack G). Observation (C) still runs in Professional Runtime through the gateway; media (E) in AI Runtime |
| REQ-04 | The credit guard is not new: it extends the Billing Engine **offering-usage** chain (`reserve`, `settle`, `release`, `reconcile`) and the WC-170 spend chain. Adds `estimate`, the ladder, reservation expiry and balance (pack M) |
| REQ-06 | Constitutional rules (spend ceiling, honest limitation, AI security) stay in the Constitutional Engine evaluators; group I adds only business and channel rules (pack I) |
| REQ-07 | The lead aggregate is already specified (contract section 7.5) and partly coded; group J adds contact, thread and consent storage (pack J). Provenance mapping for context is in packs B and L |

### REQ-14 The conversation layer: router, voice, direction and language (raised by pack O) - ANSWERED 2026-12-10 as ADR-070 (PROPOSED)

- **Answer (Enterprise Architect, [batch 3](dma-mesh-ea-batch-3-2026-12-10.md) section 3.1): ACCEPT** as an extension of ADR-043 and TB-11, recorded as [ADR-070](../../../adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md) (PROPOSED, taken in the Founder's role, pending his confirmation; it amends ADR-029 as Amendment 4). The routing classification does **not** use `SKILL_COMPLETION`; it has its own operation kind `CONVERSATION_SERVICE` with purposes `ROUTE` and `COMPOSE`, a required conversation id and no skill block, on the same governed chain. Customer messages are not composed by the layer (skill-authored proposals under group I). The planner reads prerequisites from the admitted manifest (ADR-071) and the BP fact `skill_outcome_ready`.
- **Decision needed:** extend ADR-043 (skill architecture, the intent crystallizer, skills pinned at session open) and rule TB-11 (one conversational voice) so that (a) a conversation with several pinned skills is routed to the right skill by a router instead of raising `CONVERSATION_SKILL_SELECTION_REQUIRED`, (b) skills return a structured `OwnerMessage` and the platform composes every owner-facing message, (c) a journey planner chooses the one next step from the skill prerequisites, and (d) language (Marathi, Hindi, English) has an owner.
- **Recommendation (as raised):** accept as an extension of ADR-043 and TB-11; the routing classification may use the `SKILL_COMPLETION` kind of ADR-065 or its own purpose (decision for the Enterprise Architect; decided: its own kind).
- **Blocks:** nothing is built without it being recorded; the engine contract carries the build behind the flag `dma_conversation_layer_enabled`. Still owed: the Founder's confirmation of ADR-070.
- **Founder direction:** 2026-12-10, "this shall go in engine work contract ... executed at earliest so all skills produce consistent experience for customers".

## 4. What Can Start Before The Requests Close

| Group | Blocking requests | Deliverable 2 may start |
|---|---|---|
| A Skill invocation | REQ-01, REQ-03 | Yes, transport-neutral body; catalogue source open |
| D Inference gateway | REQ-03 (layers) | Yes |
| H Connections | REQ-02 (custody) | Yes, over `ICustomerConnectionInterface` |
| K Scheduler | none | Yes |
| N Owner notifications | none | Yes |
| F Approvals | REQ-01 | Yes for hash and states; transport open |
| C, E, G | REQ-02 | No for hosting; yes for bodies and cases |
| M Credit and billing | REQ-04 | After REQ-04 |
| I Consent and policy | REQ-06 | After REQ-06 |
| J, B, L | REQ-07 | After REQ-07 |
| Boost executors | REQ-05 | After REQ-05 and Founder authorization |

## 5. Stops Applied

This office stopped and routed, rather than decided: the call path (REQ-01), the gateway form and custody (REQ-02), the boost
and C-056 (REQ-05), legal questions (REQ-06) and retention (REQ-07). It created no price, limit or rule that lacks a basis in
the cost model or an accepted decision.
