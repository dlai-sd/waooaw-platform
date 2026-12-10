# DMA Mesh Decision Record (Founder Role, By Delegation)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-decision-record.md` |
| Authoring office | Chief Solution Architect (Office 05), analysing in the Founder's role |
| Work Contract | WC-211 |
| Status | **FOUNDER DECISIONS BY DELEGATION.** On 2026-12-10 the Founder wrote: "you analyse it getting my founder shoes and document your proposal and proceed with it", having already written "i am good with your proposal to address such points" |
| Effect | Each decision below is recorded as the Founder's and is the working basis for the build packs. It is **reversible** by the Founder at any time, and each row says what would make me bring it back |
| Not covered by this delegation | An ADR (Enterprise Architect records it), the reading of a ratified claim (C-056), any legal opinion (counsel), edits to `ROADMAP.md` or Class 1 documents, real prices published to customers, any deployment, provider activation, spend or customer traffic. Those keep their own authority |
| Parent documents | [dma-platform-mesh-adr-requests.md](dma-platform-mesh-adr-requests.md), the build packs A, F, D, H, K, N |

## 2. How The Founder's Role Was Applied

Five tests, in this order, for every point:

1. **The owner's day.** A small local business owner gives the agent about two minutes a day. A rule that adds owner effort without adding trust is wrong.
2. **Trust first.** Nothing goes out in the owner's name without her seeing the exact version, at launch. Autonomy is earned after evidence.
3. **Cost and margin.** No metered thing without a catalogue entry and a basis; the 55% floor stays.
4. **Speed to proof.** Prefer the choice that lets a pilot owner see value on Demo soonest, with the least new machinery.
5. **Reversibility.** Prefer the choice that can be changed after the pilot without a migration.

## 3. Decisions

### 3.1 Decisions already taken (carried)

| # | Decision | Date |
|---|---|---|
| FD-1 | REQ-01: Professional Runtime is the only caller of DMA; DMA asks through a tool loop | 2026-12-10 |
| FD-2 | REQ-05: the included boost is treated as inside C-056 for segregation, visibility and read access; the wallet and 10% fee only for a top-up the owner chooses | 2026-12-10 |

FD-2 binds the design as a working rule. Its constitutional reading is still the Enterprise Architect's and counsel's to confirm; until then boost executors are not built.

### 3.2 Approvals

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-3 | Exception-only approval (REQ-10) | Approving everything protects trust but costs time; the digest keeps it near two minutes. Auto-approval changes what the Constitutional Engine accepts, so it should not be first | **Not at launch.** The owner approves every consequential item through one daily digest. Design a later `STANDING_RULE` approval for named low-risk types only (answers inside the approved price list, reminders from an approved template). **Never eligible:** first message to a new contact, anything with spend, any claim about results, any media of a real person, any boost change. Evidence is bound to the rule version, revocable by the owner, with a weekly review line | Pilot owners average more than 5 minutes a day approving, or more than 70% of approvals are accepted unchanged |
| FD-4 | Approval window | Offers and prices change in days; a 24-hour window matches the worked cases | **24 hours** for posts and replies; **72 hours** for a campaign brief or content calendar; set per plan | Pilot shows owners approving late in the evening |
| FD-5 | Who may approve | Many owners have an assistant; the Decision Space already names delegates | **Owner plus one named delegate** the owner invites; the timeline shows who approved | A pilot owner asks for more |

### 3.3 Owner alerts (policy PG-24, as built)

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-6 | Quiet hours | The policy is built and tested; a second rule set would confuse owners | **23:00 to 06:00 India time** stays. Owner hours become an optional per-owner preference later | Owners complain of night messages |
| FD-7 | Does the daily digest count against the 30 a month | One WhatsApp message to the owner costs about ₹0.115 as a utility message and about ₹0.86 as a marketing message (cost model placeholders); a digest only on days with items is at most 30 a month, about ₹3.5 as utility or ₹26 even if priced as marketing, inside a plan's cost model (corrected on review: the first draft used the marketing rate) | **It counts** as a normal alert. It is sent on WhatsApp **only on days with at least one waiting item**, always in the portal. No change to the 30 | Counted alerts exceed 25 a month for a pilot owner |
| FD-8 | Weekly note on WhatsApp | `INFORMATION` is portal-only by policy; an extra weekly message adds cost and noise | **Portal only.** The weekly summary line is **appended to the digest** on days a digest is sent, so there is no extra message | Owners say they do not open the portal |
| FD-9 | Language | Owners think in Marathi, Hindi or English; WhatsApp needs an approved template per language | Language comes from the profiling conversation; **three templates (digest, urgent, repair) in English, Hindi and Marathi** are submitted for approval; fallback English | Template approval is refused or slow (Founder action: submit templates) |

### 3.4 Gateway, skills and money

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-10 | Gateway form (REQ-02, [ADR-063](../../../adr/ADR-063-platform-tool-gateway-form-and-executors.md) PROPOSED) | Fewest moving parts; every external call already passes the gateway library | **Keep the library form** (no sixth service). Observation tools run in Professional Runtime through it; media jobs run in AI Runtime beside inference; **executors are `ICustomerConnectionInterface` operations in Business Platform, not gateway tools** (corrected by the Enterprise Architect) | Latency or isolation needs force a service |
| FD-11 | Kill switch (ADR-063) | The Founder must be able to stop one skill or one customer at once | **Business Platform data per skill and per relationship, toggled from the Founder operations area, not a deployment setting**; checked by Professional Runtime before invoking, at every loop step and at dispatch; **fails closed**; takes effect within one invocation | None |
| FD-12 | Token custody | The custody experiment is running and hides the answer behind one interface | **Keep Key Vault behind `ICustomerConnectionInterface`** through AO-M1; callers see only the interface; decide the vault after the first Demo runs | AO-M1 review |
| FD-13 | Skill catalogue authority (REQ-03) | Two catalogues invite drift | **The adapter manifest is the source**; the Business Platform table holds the copy admitted at assignment | Enterprise Architect finds a gap |
| FD-14 | Skill completion kind (REQ-11) | Skills need models outside a conversation reply | **Approve** the second operation kind with composed, versioned layers and one-tier fallback. Layers L1 and L2 are the Founder's; L3 the domain owner's (the Founder until one exists); L4 drafted by the skill owner, **released only after the replay set passes** | A layer change causes a replay regression |
| FD-15 | Top-up and allowances (REQ-04) | The Founder already fixed a top-up of 25% of the monthly hire price and allowances from the reverse estimate plus 50% | **D7 prevails** over the old unit-priced top-up table, which stays an internal cost reference only. Every metered unit gets a Thread Catalog entry **before** it is enabled | Pilot costs differ from the estimate by more than 25% |
| FD-16 | Price against the 55% floor | The candidate prices do not meet the floor; lowering the floor breaks C-089 | **Keep the floor.** Pilot owners are named and served as a concierge pilot **without a customer price**; package prices are set after the pilot from measured cost. No price is published by this record | Pilot cost data is in |

### 3.5 Rules, data and privacy

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-17 | Policy order (REQ-06) | Two authorities need an order | **Group I runs before the owner sees an item; the Constitutional Engine is final at execution; the stricter verdict wins and is stored with the digest.** If either is down: held for the owner, nothing sent | A real disagreement appears in a replay |
| FD-18 | Rule-set owners (D8) | The Founder and the domain owner own the rules; counsel advises | **Founder:** claims and voice; **domain owner (the Founder until named):** the domain pack. Versioned, each verdict names the version | A domain owner is named |
| FD-19 | Legal readings pending counsel | No counsel is engaged; the safe default must not depend on one | Until counsel answers, apply the **stricter reading**: visible AI label on generated media; the first reply says it is an assistant; no real person's likeness or voice without written, revocable consent; **review replies and comment replies are proposals the owner approves, never automatic**; no cross-customer data | Counsel advises otherwise |
| FD-20 | Contact data (REQ-07) | A business's customers' data needs the tightest boundary | **A new Business Platform aggregate per relationship, beside the workspace**, with row security by relationship; contacts merge automatically only when the person typed the link herself (D11); erasure on request | ADR-057 is accepted and changes the base |
| FD-21 | Retention | C-056 gives 90 days after termination for ad data; Google limits derived data to 30 days | **Per customer, for the life of the relationship plus 90 days**; raw Google-derived data 30 days; derived numbers kept with their date and source; public benchmarks only for comparison; counsel to confirm | Counsel advises |
| FD-22 | Cross-customer learning | Conflicts with Meta and Google terms and with C-056 and C-048 | **Never.** Each skill learns from the customer's own results and public sources | None |

### 3.6 Launch defaults for the build packs

These are placeholders the packs named. They are **adopted as launch defaults for Demo and the pilot** and measured in the replay and the pilot:

| Setting | Value | Pack |
|---|---|---|
| Tool loop steps per invocation | 6 (hard maximum 12) | A |
| Continuation size | 65,536 bytes | A |
| Daily cap per channel | 2 Instagram posts, 1 Facebook post | K |
| Publishing quiet window | 22:00 to 08:00 in the business's time zone (India default) | K |
| Gap between posts on one channel | 30 minutes | K |
| Retry delay (non-spending only) | 5 minutes, once | K |
| Connection health cache | 60 seconds | H |
| Model call ceiling | 30 seconds | D |
| Approval window | 24 hours (72 for briefs and calendars) | F |

### 3.7 Found while writing batch 2: two approval lifecycles already exist

Reading the code for pack G showed that the platform has **two built lifecycles** that the packs A to N had not reconciled: the
**Agent Operation** of WC-174 (AO-M1), where the owner sees calendar items with versions, approves a version, schedules and
publishes (`AgentOperationService`, `ApproveAsync`, `MoveAsync`, `PublishAsync`, states `PROPOSED`, `DRAFT`, `APPROVED`,
`SCHEDULED`, `PUBLISHED`, `PUBLISH_FAILED`), and the **real-work artifact** of WC-170 (`RealWorkArtifactService`, CE
`ArtifactBindingEvaluator`). `AgentOperationService` has no reference to real work. The owner lives in the first; Constitutional
Engine binding lives in the second.

| # | Point | Founder-view analysis | Decision | Revisit when |
|---|---|---|---|---|
| FD-23 | System of record for DMA content (**corrected by the Enterprise Architect session of 2026-12-10, REQ-12**) | The owner already knows the calendar screens. A second place to approve would double her work and break trust. But a constitutional record must be a decision the owner actually made about an exact artifact; a standing permission set before any artifact exists is not one (C-023, DC-3) | **The Agent Operation item is the owner's one record.** A DMA proposal becomes an item through the agent intake `ProposeAsync`. **Act 1:** she approves a version (`ApproveAsync`); in the same act the platform creates the WC-170 artifact from exactly what will be sent, computes the digest and records `APPROVAL` through the decision service. **Act 2:** she (or a named delegate) confirms **this** artifact on **this** account and time at scheduling or publish-now; that records `SCOPE_CONFIRMATION` bound to the digest, the Decision Space version and the target. `PublishAuthority` stays a **permission gate**, never evidence. A slot the system proposes is a proposal until she confirms it, one tap or a batch from the digest, so her day stays about two minutes. A system actor may trigger a publish only for a slot that already has both records. (First draft derived scope from `PublishAuthority`; the session **rejected** that part.) | A later standing scope grant is considered only with REQ-10 and pilot evidence |
| FD-24 | Where publishing is allowed | AO-M1 limits publishing to test accounts through `PublishSandboxOnly` and `SandboxAccountIds` | **Keep the sandbox limit** until the Founder lifts it for a named pilot owner; no executor bypasses it | The Founder names a pilot owner for live publishing (FA-3) |

| FD-25 | Graph API version (REQ-08) | **Founder direction, 2026-12-10, not delegated** | Use the latest stable version as of today (**v27.0**, introduced 2026-11-04) and keep it a setting (`graph_api_version`, no default in code) so a newer version is adopted by a settings change only | Demo proof fails: fall back to v25.0 |

REQ-12 was **answered on 2026-12-10** by the Enterprise Architect single-pass session
([dma-mesh-ea-decisions-2026-12-10.md](dma-mesh-ea-decisions-2026-12-10.md)): accept with conditions C1 to C12, with the
publish-authority scope mapping rejected (see FD-23 above). No ADR-062 is needed. Hardening changes CE-1 to CE-3 to the
Constitutional Engine need their own Work Contract; **CE-2 must land before the sandbox limit (FD-24) is lifted.**
REQ-13 was answered the same day as **ADR-061 (PROPOSED)**: Azure AI Content Safety in `southindia`, a library in AI Runtime;
Founder acceptance required.

## 4. Founder Actions That Cannot Be Delegated

| # | Action | Why it stays with the Founder |
|---|---|---|
| FA-1 | Engage counsel and send the one brief (labels, likeness, DPDP, retention, WhatsApp AI clause, review automation, tax of an included boost, and the reporting procedure for the reportable class of C-061, items L-1 to L-6 of the session record) | Legal advice must come from qualified counsel |
| FA-2 | Submit the nine WhatsApp templates (three templates in three languages) | Meta account action |
| FA-3 | Choose a pilot owner with a verified Google profile older than 60 days, and two further pilot owners; lift the sandbox limit for her only after CE-2 has landed | Relationship and consent |
| FA-4 | Start any Demo deployment, provider connection, spend or customer traffic, including the small test spend on the Azure Content Safety resource | Authority boundary of PROJECT_STATE |
| FA-5 | Ask the Enterprise Architect to record REQ-01, 02, 03, 04, 05, 06, 07, 10 and 11 as ADRs or references; accept or amend ADR-061 | ADRs need the Enterprise Architect office |
| FA-6 | Register the Thread Catalog units `media.scan_image`, `media.scan_text`, `media.scan_waste` (C-091) | Founder-set rates |
| FA-7 | Name the designated officer for the reportable class (the Founder until named) | Accountability |
| FA-8 | Apply to PhotoDNA Cloud Service and, as an alternative, the Google child-safety toolkit; qualification is not assured and uploads depend on it | Applications are the Founder's |
| FA-9 | Ask the Business Architect to re-confirm the first image vendor, price and region (the register's GO for Imagen 4 Fast looks stale) and update the Go / No-Go register | The register is Founder-served |

## 5. What Proceeds Now

**ADR numbers (all PROPOSED, 2026-12-10, awaiting the Founder):** FD-1 → ADR-062; FD-10, FD-11, FD-12 → ADR-063; FD-13 → ADR-064; FD-14 → ADR-065; FD-15 → ADR-066; FD-17 → ADR-067; FD-20 → ADR-068; FD-23 and the scanner → ADR-061. FD-2 is read in the EA memo (`dma-mesh-ea-batch-2-2026-12-10.md` section 4), pending acceptance and counsel. Exception-only approval (REQ-10) is deferred.

With these decisions the groups that waited on them can be written: C (observation), G (executors, Instagram publish first), M
(credit guard on the WC-170 spend chain), I (consent and policy), E (media), and J, B, L (inbox, context, ledger). They are WC-211.
Boost executors stay held for FD-2's constitutional confirmation.

## 6. Author Review

Each decision was checked against its source: the policy contract (FD-6 to FD-9), the WC-170 lifecycle (FD-3 to FD-5), the
custody decision (FD-12), C-056 and the Founder decisions D1 to D15 (FD-2, FD-15, FD-16, FD-21, FD-22). No decision lowers a
constitutional floor, publishes a price, or authorizes spend or deployment.
