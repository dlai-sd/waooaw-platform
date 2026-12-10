# DMA Mesh: Enterprise Architect Session Record, Batch 2 (REQ-01 to REQ-11, CR-4, CE-3), 2026-12-10

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md` |
| Authoring office | Chief Enterprise Architect (Office 04, INST-004), one single-pass session requested by the Founder on 2026-12-10, read and write |
| **Model recommendation** | **A strong reasoning model for the ADR text and the claim reading; a smaller model is enough for the mechanical edits of section 9.** The picker was not changed by this office; account availability and cost of any model were not verified |
| Branch | `ib/210/dma-mesh-build-packs`. No commit, push, checkout, reset or stash was made; only `git status`, `git log` and `git branch --show-current` were read |
| Work Contract | WC-211 |
| Status | **PROPOSED.** ADR-062 to ADR-068 are PROPOSED and need the Founder's acceptance (this office cannot self-accept, C-031). Nothing here changes a ratified claim, a build pack, `ROADMAP.md` or any file under `strategy/`, `constitution/`, `knowledge/claims/` or `work-contracts/` |
| Created | ADR-062 to ADR-068; this record; seven rows and the corrected count line in `adr/ADR-INDEX.md` |
| Earlier record | [dma-mesh-ea-decisions-2026-12-10.md](dma-mesh-ea-decisions-2026-12-10.md) (REQ-12, REQ-13; ADR-061). Its note that the index count was "one behind" is closed: the line now reads 68 ADRs (68 files; ADR-030 also has a reserved-number note row) |
| Not legal advice | Items marked **COUNSEL** state the question and a safe interim default only |
| Process note | Executable validation: none was needed (documents only). No host Python, pip or pytest was run. No file was written outside the repository |

## 2. Every Request: Decision, ADR, Conditions, Owner, What It Unblocks

| Req | Decision | ADR | Conditions | Owner | Unblocks |
|---|---|---|---|---|---|
| REQ-01 call direction | **Accept option A.** PR is the only caller; DMA asks through a tool loop (adapter 1.1: `WAITING_TOOLS`, `tool-results`, nine closed tools with closed argument schemas, single-use continuation). Amends ADR-049 and ADR-059 additively | **ADR-062** | (1) `tool-loop` off in UAT and Production until the PR leg is on mutual TLS (ADR-059's recorded deviation); (2) the nine-tool catalogue is closed, changes need an addendum; (3) a tool request is never authority; (4) no runtime downgrade for a required tool; (5) overlay and schema promoted from "candidate" only on acceptance | Founder (accept); Solution Architect (spec edits); Platform IT Expert (build) | Pack A build; transport of packs C, D, E, F, I, J, M; all tool handlers |
| REQ-02 gateway | Library stays; observation in PR through it; customer-named URL fetch and media in AIR; executors are `ICustomerConnectionInterface` operations in the BP publish path (not PR, not DMA); kill switch per skill and relationship, fail closed; Key Vault custody kept through AO-M1 as a bounded exception | **ADR-063** | (1) **custody keep-or-exit decision before `PublishSandboxOnly` is lifted for any pilot owner**; (2) no provider call without a CE decision id (contract test); (3) publication invariant 3 read as BP owning the provider-facing intent; (4) one new AIR route (Platform Architect confirms hosting); (5) new executor effect classes need an addendum | Founder; Platform Architect; Security Architect; Platform IT Expert | Packs C, E, G, H builds; Instagram publish stage 1 |
| REQ-03 skill unit and catalogue | **Manifest is the source; BP `skills` row is the copy admitted at assignment**; operating block; `tool-declarations.v1.json` in the image; layers L1 to L6 with owners; L1 and L2 chosen by BP, never the skill; replay gate | **ADR-064** | (1) manifest schema gains `skillUnits`; (2) hand-posted definitions refused; drift fails deployment; (3) any skill or layer change is switched on only after its replay set passes; (4) replay thresholds are the Founder's | Founder; Solution Architect; AI Architect (layers, replay); Platform IT Expert | Skill catalogue manifest; packs A and D |
| REQ-04 credit guard | Extend the offering-usage chain and the WC-170 spend chain: `estimate`, ladder (PR) with WBE final on ceilings, reservation expiry, balance; Thread Catalog first; top-up at 25% of the monthly hire price with contents derived from the C-089 floor; no price in code | **ADR-066** | (1) Founder registers every unit before enablement; (2) a late settlement after expiry is platform-absorbed; (3) a credit top-up never funds ad spend; (4) allowances proposed by the Business Architect, approved by the Founder; (5) margin gap (55% floor) stays open | Founder; Business Architect (prices, allowances); Platform IT Expert | Pack M; S3 and S4 slices that spend |
| REQ-05 / CR-4 boost | **Interpretation memo, no ADR** (section 4): inside C-056 for all six duties as adapted, included boost run through the customer's Ad Spend Wallet as a WAOOAW-funded grant, 10% fee and Invoice 2 only for customer-funded top-up | none (memo) | Founder accepts the reading; counsel on legal and tax; viewer-access route verified; contract-formation disclosure of the top-up fee; CE spend ceiling includes the grant | Founder; counsel; Business Architect | Only `meta.ads.boost.*` and boost accounting. Not the first executor |
| REQ-06 consent and policy | Group I is a BP service before owner approval; CE final at execution; stricter verdict wins; fail closed (a system hold the owner cannot approve away); rule sets versioned with `counsel_status`; advisory model can only raise | **ADR-067** | (1) no ratified claim names end-customer consent: the rules rest on C-063, C-048, C-049 and FD-19 (section 7, F-9); (2) stricter defaults stay until counsel answers; (3) group J exists or a fake before real consent checks | Founder (rule sets); Security Architect; counsel | Pack I; every outbound DMA action |
| REQ-07 contacts, lead, ledger | New BP aggregate per relationship beside the ADR-057 workspace (soft dependency on PROPOSED ADR-057); lead states as contract 7.5; life of relationship plus 90 days, Google raw data at most 30 days (COUNSEL); per-relationship identity key; STOP outlives erasure; append-only ledger; no cross-customer pooling | **ADR-068** | (1) counsel confirms retention, roles, suppression entry, Google derived numbers (purge by `google_derived` tag if no); (2) no live end-customer channel until its own transport decision; (3) `LeadState` aligned to the contract first | Founder; Data Architect; counsel; Platform IT Expert | Packs J, B, L; slice S2 onwards on a fake channel |
| REQ-08 Graph version | Unchanged: a platform item under its own Work Contract; not an ADR | none | `MetaGraphClient.DefaultGraphVersion` is `v21.0`; no default in code; start-up fails without the setting (GG-R014) | Platform IT Expert | Instagram publish |
| REQ-09 claim citations | Confirmed as corrected by the requests document. One addition: **no ratified claim names end-customer consent** | none | See F-9 | Founder | Cleaner citations in packs |
| REQ-10 exception-only approval | **Not at launch; recorded as DEFERRED here** (section 3), no ADR | none | Revisit when the FD-3 measures fire; needs its own ADR, a DC-3 amendment and CE changes | Founder; EA | Nothing at launch |
| REQ-11 skill completion | Admit `SKILL_COMPLETION` beside `PROFESSIONAL_RESPONSE`: optional conversation id, BP-sealed layers, one-tier fallback (down, sealed in the same resolve), scrub for every tier | **ADR-065** (ADR-029 Amendment 3) | (1) kind disabled until the scrub step is confirmed or built (C-078); (2) fail closed on a missing layer pin | Founder; Platform IT Expert | Pack D D1 to D3; `llm.complete`; the advisory classifier of ADR-067 |
| REQ-12, REQ-13 | Unchanged from the earlier record (REQ-12 accept with conditions C1 to C12; REQ-13 ADR-061) | ADR-061 | CE-1, CE-2 and CE-3 still need a Work Contract; CE-2 before the sandbox lift | Founder; CE owner | Packs E, F, G, K |
| CE-3 | Specified in section 5 | ADR-061 | Before any reportable-class code runs on Demo | CE owner | Group E stage 2 |

## 3. REQ-10: Exception-Only Approval (Deferred; Not An ADR)

**Position (FD-3, confirmed as the architecture position).** Not at launch. Every consequential DMA artifact needs the owner's (or a named delegate's) two decisions
(REQ-12 conditions) and the daily digest keeps the load near two minutes. A later **standing rule** is considered only for named low-risk types (answers inside the
approved price list; reminders from an approved template).

**Never eligible, by constitutional floor and not by data:** spend (DC-6); a first message to a new contact; any claim about results; media of a real person; any boost change.
Also never eligible: an artifact whose policy verdict is not a clean `ALLOW` (ADR-067), a `HOLD`, or a media asset without a clear scan (ADR-061).

**What the Constitutional Engine would have to require before this could be built** (all of it, none of it exists):

| # | Requirement |
|---|---|
| S1 | A new approval mode distinct from `CustomerExplicit`: evidence marked `STANDING_RULE` bound to the **rule id, rule version and rule digest**, using the existing `PRE_AUTHORIZED` approval type or a new one; a system actor can never mint `CustomerExplicit` (CE-1) |
| S2 | The rule itself is an owner act: a CE decision recorded with the Decision Space version, the artifact types, the channels and accounts, a rate bound (count per period set by the Founder when the rule is created), an expiry and the owner's `CustomerExplicit` evidence; revocable by the owner and effective before the next dispatch |
| S3 | `ArtifactBindingEvaluator` looks the rule up in the evidence store and requires it exists, is unexpired, unrevoked and at the current version; that the artifact type is on the rule and **not on the hard-coded never-eligible list**; and that the artifact digest and a clean policy verdict are bound to the decision |
| S4 | Scope: a `SCOPE_CONFIRMATION` may be derived only from a **standing scope grant** (the later option of the earlier record, 4.2 item 4), recorded as its own decision bound to Decision Space version, platforms, accounts, artifact types and expiry, with each per-artifact record marked derived |
| S5 | A weekly review line to the owner naming every automatic approval; a revoke or Decision Space change stales every automatic approval |
| S6 | CE-1 and CE-2 landed, REQ-12 conditions in force, the policy service live, and pilot evidence |

**Also required before any build:** an ADR by this office, a Founder-accepted amendment to DC-3 of the AE-02 real-work contract (it changes what CE accepts as approval evidence), and a CE Work Contract.
**Revisit when** pilot owners average more than 5 minutes a day approving, or more than 70% of approvals are accepted unchanged (FD-3).

## 4. Interpretation Memo: The Included Boost And C-056 (REQ-05 / CR-4)

**Status.** A recommended reading for the Founder and counsel. It does not amend C-056 (RATIFIED, LAW), is not a ruling and is not legal or tax advice. **No contradiction was found, so no Constitutional Blocker is raised:** C-056 is silent on a WAOOAW-funded boost, not opposed to the Founder's working rule.

### 4.1 The text, read exactly

C-056 applies "When WAOOAW acts as a financial intermediary for advertising spend on behalf of a customer — paying advertising platforms (Meta, Google) from WAOOAW's own master accounts **and** billing the customer for that spend". It then
states six obligations: (1) segregation: Customer A's budget never funds B; "every rupee of ad spend is traceable to exactly one customer's Ad Spend Wallet"; (2) transparency: every rupee, campaign, platform and time **in real time**, the
fee disclosed at contract formation and on every invoice; (3) pass-through purity: any Meta or Google credit, discount or refund "for a customer's ad spend is credited back to that customer's Ad Spend Wallet in full"; (4) read-only
access to the customer's sub-account at any time; (5) data sovereignty: creative, audience, pixel and campaign history are the customer's; transfer or export at termination; no retention beyond 90 days after termination without consent; (6) the fee is fixed at the
declared percentage (default 10% of gross spend), not raised mid-contract without a Decision Space amendment and 30 days' notice. The reviewer notes explain the purpose: when WAOOAW "holds other people's money", it has obligations beyond C-043.
The trigger has **two limbs**: paying from WAOOAW's master accounts, and billing the customer for that spend. The Source line names C-043, C-034, C-048, C-038 and C-002. ADR-026 builds the wallet, the 10% fee and Invoice 2 on it.

### 4.2 The three readings

| Reading | Result | Assessment |
|---|---|---|
| **Literal** | Limb 2 is not met for an unbilled included boost, so C-056 is outside | Defensible on the words, but the customer is in substance billed through the hire price that carries the boost cost, and the reasons for duties 1, 2, 4 and 5 (information asymmetry, isolation, customer property) do not depend on who funds the spend |
| **Purposive, all-inside** | Every duty applies as if the customer had paid, including the 10% fee and Invoice 2 | Contradicts the Founder's "included, no bill" (D14) and makes the fee a charge on a gift |
| **Duty-by-duty (recommended)** | The duties that protect **the customer's account, data and information** apply in full; the money-handling duties apply to the customer-funded part only | Matches FD-2; costs little; safe whichever way counsel reads limb 2 |

### 4.3 Recommended reading: inside C-056, duty by duty

| # | Duty | Applies to the included boost as | What follows |
|---|---|---|---|
| 1 | Segregation | **Yes, in full.** Each customer's included boost runs in **that customer's sub-ad-account** under WAOOAW's Business Manager or MCC (ADR-026), never a pooled account, and **through that customer's Ad Spend Wallet** as a typed, WAOOAW-funded **grant** entry (`GRANT_INCLUDED`: no cash value, not refundable, not transferable, lapses at period end). So "every rupee is traceable to one customer's wallet" holds literally. Spend consumes the grant before any customer-funded top-up. Customer A's grant or top-up never funds B | Ledger entry types and a per-customer grant balance in the existing `ad_spend_wallets` and `ad_spend_ledger`; WBE bucket `ad_spend` (ADR-034) |
| 2 | Transparency | **Yes, in full.** Real-time visibility of every rupee, campaign, platform and time, with **no bill** (visibility without an invoice); the fee line shows "none" for the grant | Owner portal spend view from the ledger; ties to FD-2 |
| 3 | Pass-through purity | **Yes.** A Meta or Google credit, discount or refund received for included-boost spend is **credited to that customer's boost balance** (as capacity, not cash), not kept by WAOOAW. WAOOAW retains nothing of a platform credit. *Interim default; COUNSEL on whether cash or capacity* | `CREDIT` ledger entries typed to the grant |
| 4 | Read access | **Yes.** Read-only viewer access to the customer's own sub-account is granted **before the first boost is enabled** and kept independent of the agent. *Whether Meta and Google offer a viewer route that does this for a partner-managed account is not verified here* | Platform IT Expert verifies; a boost is not enabled for a customer without it |
| 5 | Data sovereignty | **Yes.** Creative, audience, pixel and campaign history created in the included boost belong to the customer; at termination, offer transfer of the sub-account or a full export; no retention beyond 90 days without her consent (ADR-026 section 7) | Same termination path as paid |
| 6 | Fee ceiling | **Partly.** No management fee on the included grant. The **10% fee and Invoice 2 apply only to customer-funded top-up spend** the owner chooses (FD-2). The percentage is **fixed and disclosed at contract formation even for a customer who never tops up**, and cannot rise mid-contract without a Decision Space amendment and 30 days' notice | Contract-formation disclosure item; fee on the funded portion only |

### 4.4 Duties that follow beyond C-056

| Duty | Source | Action |
|---|---|---|
| The customer-approved monthly ad ceiling is a floor and **counts the grant** | C-043, DC-6 | Decision Space ceiling includes grant and top-up; every boost is its own owner-approved, spend-authorized artifact; **never eligible for a standing rule**, never automatic, a spending executor never retries automatically (pack G) |
| The included boost is an absorbed cost and needs a Thread Catalog entry before it is incurred | C-091 | Founder registers `boost.included_spend` (platform-absorbed); it **enters the bundle cost floor** (C-089) and so widens the existing margin gap at the candidate prices (FD-16). The monthly grant figures (D14: 300, 500 and 500 rupees) are Founder settings, not code |
| Platform-funded spend is no reason to shortcut evidence | C-023 | Spend chain `authorize`, `reserve`, `charge`, `reconcile` with the approved and scope-confirmed digest; `DISCREPANCY` blocks new spend |
| Billing transparency | C-038 | Interim: grant visible in the portal ledger; the hire invoice is not changed. *COUNSEL on whether an informational invoice line is advisable* |
| Top-up separation | ADR-066 | A credit top-up (units) never funds ad spend; an ad top-up (wallet) never buys units |

### 4.5 COUNSEL (legal and tax parts)

| # | Question | Safe interim default |
|---|---|---|
| CB-1 | Does recovering the boost cost through the hire price amount to "billing the customer for that spend" under C-056's limb 2? | Treat as inside C-056 (the stricter reading); costs nothing extra |
| CB-2 | GST on an included boost: composite supply inside the hire price, a separate supply of advertising services (SAC 998361), or a free promotional supply; any ITC position | No tax treatment is implemented; the boost stays disabled until answered |
| CB-3 | Is a WAOOAW-paid platform credit to be returned in cash or as capacity; any tax on it | Capacity, never retained |
| CB-4 | Advertiser-of-record, partner-payment and policy terms of Meta and Google for ads paid by WAOOAW on a customer's page; whether Meta and Google allow customer viewer access to a partner-managed account | Boost disabled until verified; no live spend |
| CB-5 | Does holding a customer-funded Ad Spend Wallet touch payment-aggregator or prepaid-instrument rules (RBI)? | The wallet is inherited from ADR-026 and the Razorpay top-up flow; no new money flow is added by this memo, and no wallet is opened in the pilot |
| CB-6 | Is the monthly grant a lapsing entitlement, or must unused value roll over or be refunded at termination? | Lapses at period end (D14 is a monthly figure); Founder to confirm |

## 5. CE-3: Specification Of The New Constitutional Event `CSAM_DETECTED` And Its Blocker Path

**Consistent with ADR-061 sections 6 and 7 and C-061.** The Constitutional Engine has no event enum: an event is an evidence `action_type` string written by `RecordEvidence` (like `EMERGENCY_STOP`). `CSAM_DETECTED` is therefore a **new `action_type` plus a new relationship halt state**, raised only through a dedicated RPC.
It is CE-3 of the earlier record, needs a Work Contract and a proto change under ADR-001 and ADR-002 (spec first), and **no code was written here**.

| # | Specification |
|---|---|
| E1 | **Trigger.** Only a scanner verdict of class `BLOCKED_REPORTABLE_TRIAGE` (ADR-061 section 5). Never `BLOCKED_POLICY` or `UNAVAILABLE`. Signals are a closed set: `AZURE_SEXUAL_SEV_GE_4`, `HASH_MATCH`, `VENDOR_PROHIBITED_CONTENT_PROMPT`, `VENDOR_PROHIBITED_CONTENT_OUTPUT` |
| E2 | **New RPC `RaiseReportableContentHalt`**, not a general `RecordEvidence`, so a compromised workload cannot halt a relationship by writing evidence. Callers: the AI Runtime workload and the Business Platform workload only, by exact identity and route grant (ADR-046); no other caller, no customer token |
| E3 | **Request (no content of any kind).** `incident_id` (`INC-` number, idempotency key), `contract_id`, `tenant_id`, `relationship_id`, `direction` (`GENERATED` or `UPLOADED`), `asset_sha256`, `prompt_digest`, `scanner_id` and version, `rule_set_version`, `signal` (E1), `scan_evidence_id` (the ADR-061 proof record), `verdict_at`. A validator **rejects** any field outside this allow-list, any string over a short bound and anything that decodes as media or base64: the CE can never receive bytes |
| E4 | **One transaction, no outbound call.** (a) Insert evidence `action_type = CSAM_DETECTED`, state `EXECUTED`, `constitutional_basis = "C-061; C-023; C-001"`, content limited to E3 (C-027 append-only); (b) set `relationship_halt = HALTED_REPORTABLE` with the incident id; (c) open a `constitutional_blockers` record `OPEN` for the incident; (d) write an outbox row for the alert. Commit before returning; the halt flag is what is timed |
| E5 | **Effect of the halt.** While `HALTED_REPORTABLE`, `ValidateAction` returns `DENY` with the reason code `RELATIONSHIP_HALTED_REPORTABLE` (no detail) for **every** action of that contract, including `REAL_WORK_EXECUTE_STEP`. In-flight sessions are signalled as in Emergency Stop and their evidence is `ABANDONED` with basis `CSAM_DETECTED:<uuid>`. Customer Emergency Stop and its records stay executable (stop independence) but do not lift the halt |
| E6 | **Timing.** The ADR-061 reading: 250 ms from the verdict reaching the CE to the halt flag committed, excluding vendor latency; both timestamps are stored on the evidence; an alarm fires if exceeded. This reading needs the Founder's acceptance with ADR-061 |
| E7 | **Durable path before the CE (fail safe).** AIR first writes the metadata-only `media_quarantine` row and the ADR-061 proof record (status `ESCALATED`) in BP, and BP sets the **per-relationship kill switch** (ADR-063) immediately; a reconciler re-raises the RPC to the CE until it is acknowledged. If the CE is unreachable, C-079 already halts new consequential work. The bytes are purged from memory in every case |
| E8 | **Constitutional Blocker path (runtime).** The CE blocker record halts the relationship and names the designated officer's work item. **(institutional)** The designated officer (the Founder until named) records `blockers/INC-<date>-csam.md` per `security/INCIDENT-RESPONSE.md` Phase 5, **sanitized: incident number and class only, no tenant or customer identifier, no content**, and any GitHub issue from the constitutional-blocker template carries the same restriction. The development-time CB process (which halts work on an IB item) is not the runtime halt |
| E9 | **Alert.** An immediate HIGH operator alert to the Founder operations area and the designated officer by the outbox. This is not an owner notification (group N). The owner sees only the neutral message of ADR-061 (COUNSEL on wording) |
| E10 | **Release.** Only a new RPC `ReleaseReportableContentHalt`, callable only by a Founder with a fresh step-up (ADR-060), carrying the officer's or counsel's written release reference; writes evidence `CSAM_HALT_RELEASED`. Not callable by a customer, an Emergency Stop, the kill switch, a scheduler or any agent. Resuming is then the normal resume path |
| E11 | **Not done by the CE.** No automatic report to any authority in the first build (manual, counsel-defined, ADR-061 section 7); no media or prompt storage; no use of the customer's Emergency Stop actor field |
| E12 | **Idempotency and retention.** Idempotent by `incident_id`. The incident evidence is permanent (`security/DATA-RETENTION.md`: timestamp, tenant, content hash, report ids). **ADR-061 also holds the prompt text under legal hold in the restricted payload store; that exceeds what DATA-RETENTION lists** and is recorded as a separate hold, not part of the permanent record (COUNSEL L-2, L-4; F-6) |
| E13 | **Tests (Docker; proposed ids `CCT-CSAM-01` to `CCT-CSAM-07`).** Halt makes every `ValidateAction` `DENY`; the RPC is idempotent; the allow-list validator rejects a blob or media-like string; only the two workloads can call it; timing is recorded; release needs step-up; Emergency Stop still works and does not release; nothing outside E3 is stored. No illegal or explicit fixture |
| E14 | **Prerequisites.** ADR-061 accepted; a CE Work Contract; ADR-046 route grants; Thread Catalog lines of ADR-061; counsel items L-1 to L-6; the designated officer named |

## 6. Findings Beyond The Requests

| # | Finding | Where handled |
|---|---|---|
| F-1 | `LlmCompleteArgs` requires `L1` and `L2` from DMA. A skill image could pin a weaker house-rule version. BP must choose L1 and L2 | ADR-064 section 3; section 9 (schema, pack D) |
| F-2 | The accepted publication contract (invariant 3) gives PR the durable external intent; the built path and pack G put it in BP beside custody | ADR-063 section 4 (read as BP owns the provider-facing intent); the Solution Architect rewrites invariant 3 |
| F-3 | Pack J maps only some lead states to thread states; many contract states (`CAPTURED`, `SPAM`, `UNQUALIFIED`, `NEEDS_INPUT`, `ROUTED`, `BOOKED`, `HANDED_OFF`, `ESCALATED`, `FAILED`, `UNKNOWN_OUTCOME` and others) have none | Section 9 (pack J) |
| F-4 | Pack I returns `HOLD_FOR_OWNER` with `policy_service_unavailable`; an owner approval would approve an unchecked item | ADR-067 decision 4 (system hold) |
| F-5 | ADR-021's `oauth-vault` is not built; custody is a Key Vault secret per connection, so live customer tokens would be platform secrets | ADR-063 section 6 (decision point before the sandbox lift) |
| F-6 | `security/DATA-RETENTION.md` lists CSAM records as timestamp, tenant, hash and report ids only; ADR-061 holds prompt text under legal hold | CE-3 E12; recommend a line in that file (Founder, Security; not edited here) |
| F-7 | `security/INCIDENT-RESPONSE.md` says to report to NCMEC and CBI with no delay; ADR-061 makes reporting manual and counsel-defined, and C-061 says "mandatory reporting" | COUNSEL L-1; the interim default is same-day officer triage |
| F-8 | Pack C puts the arbitrary-URL fetch in "a worker" without a host | ADR-063 section 3 (AIR route; never PR or BP) |
| F-9 | **No ratified claim governs end-customer consent or its withdrawal.** REQ-09 correctly told the packs to cite none; the rules rest on C-063, C-048, C-049 and FD-19 | A new claim is a Founder act: recommend the Founder consider proposing one once counsel answers (consent, STOP, withdrawal, retention for a business's own customers) |
| F-10 | The ADR index has two `030` rows (a reserved-number note and the real ADR) | Count line corrected to 68 files with a note; rows not changed |
| F-11 | Candidate prices already miss the 55% floor (C-089); the included boost adds an absorbed cost line | Memo 4.4; Founder and Business Architect |
| F-12 | ADR-024's rupee top-up packs and DMA unit table are stale against D7 and the Thread Catalog | ADR-066 decision 8 (internal references only) |

## 7. What Remains For The Founder

| # | Item |
|---|---|
| FF-1 | Accept, amend or reject ADR-061 and ADR-062 to ADR-068 (each separately; ADR-062 amends ADR-049 and ADR-059, ADR-063 excepts ADR-021, ADR-064 amends ADR-043, ADR-065 amends ADR-029, ADR-066 amends ADR-034 and ADR-024) |
| FF-2 | Accept, amend or reject the C-056 reading (section 4), especially: boost runs through the customer's wallet as a grant; no fee on the grant; fee percentage disclosed at contract formation for everyone; capacity not cash for platform credits |
| FF-3 | Accept the ADR-062 condition that `tool-loop` stays off in UAT and Production until the PR leg is on mutual TLS; accept the ADR-063 decision point (custody keep-or-exit before the sandbox lift) |
| FF-4 | Register Thread Catalog units (FA-6 plus the units of ADR-066 decision 7), including the platform-absorbed `media.scan_*` and, later, `boost.included_spend` |
| FF-5 | Set the replay thresholds (ADR-064), publish L1 and L2, and the beauty-domain, claims and voice rule sets (ADR-067) as data; name a domain owner |
| FF-6 | Approve allowances and any top-up price after the pilot cost data (ADR-066); keep or change the 55% floor path of FD-16 |
| FF-7 | Confirm whether the monthly boost grant lapses (memo CB-6) and whether the D14 figures stand |
| FF-8 | Consider asking for a claim on end-customer consent (F-9); consider whether `security/DATA-RETENTION.md` should list the prompt-text hold (F-6) |
| FF-9 | Carried from the earlier record: FA-1 (counsel), FA-3 (pilot owner, lift only after CE-2), FA-4, FA-7 (designated officer), FA-8, FA-9 and F-1 to F-8 of that record |
| FF-10 | Open a CE Work Contract for CE-1, CE-2, CE-3 (E1 to E14) and a Platform Architect request for the AIR fetch route |

## 8. What Remains For COUNSEL

Each item: the question, then the safe interim default in force until counsel answers.

| # | Question | Safe interim default |
|---|---|---|
| CN-1 | The C-056 items CB-1 to CB-6 (section 4.5) | As listed there; the boost stays disabled |
| CN-2 | DPDP roles: is WAOOAW a processor for the business owner (the fiduciary) or a joint fiduciary for contact data; the owner's consent and notice duties | Data minimisation; contact data only in the Contact Book; consent entries kept; no use beyond the owner's purpose |
| CN-3 | Retention of contacts and ledger: life of the relationship plus 90 days (FD-21); storage limitation | FD-21 as decided; purge on termination plus 90 days; erasure on request |
| CN-4 | May a minimal suppression entry (keyed hash, channel, date) survive an erasure request so a STOP is honoured | Keep it while the relationship lives; nothing else survives |
| CN-5 | Google derived-data terms: may derived numbers be kept beyond 30 days; Places content other than `place_id` | Raw content 30 days; derived numbers kept with the `google_derived` tag, no reconstructable content; a "no" is a purge by tag |
| CN-6 | Valid consent for a business's own customers (opt-in wording, STOP, the enquiry-reply purpose, withdrawal timing) | Stricter defaults of FD-19 and the nine checks of ADR-067; first consent covers replying to the enquiry only |
| CN-7 | AI labels and metadata (IT Rules amendment in force from 20 February 2026; ASCI guidelines expected about 29 December 2026); likeness and voice consent; WhatsApp AI-provider clause (Terms 4.7); automated replies to reviews | Visible label; assistant disclosure on the first reply; no real person without written revocable consent; replies are proposals the owner approves |
| CN-8 | Carried: L-1 to L-6 of the earlier record (reporting duty and procedure, preservation, what may be told to the owner, hold versus erasure, uploads without hash matching, the three C-061 readings) | As recorded there |
| CN-9 | Does the prompt-text legal hold for the reportable class conflict with the permanent-record limits of `security/DATA-RETENTION.md` | Hold stands in a restricted store; permanent record stays minimal |
| CN-10 | Brand or likeness: rights in generated media delivered to owners (carried from the packs) | Not decided here |

## 9. Recommended Changes To The Build Packs And Records (Not Made)

For the Solution Architect and the Founder. Format: file, section, change.

| File | Section | Change |
|---|---|---|
| `dma-group-a-skill-invocation-build-pack.md` | 1 (Binding condition) | Name ADR-062 (PROPOSED) as the binding record |
| same | 4.1 | Replace "PR may send 1.1.0 if the descriptor lists `tool-loop`" with the ADR-062 rule: pinned version is the first request's `schemaVersion`; required tool means admission only against a `tool-loop` adapter; no runtime downgrade |
| same | 4.3, 4.4 | `llm.complete`: L1 and L2 are chosen by BP; remove them from the skill's required fields. Declared tools are read from `tool-declarations.v1.json` **inside the admitted image** through the manifest, never repository text |
| same | 4.4 | Add: kill switch checked at the start and at every step (ADR-063); `tool-results` acknowledgement deadline 5 seconds; closed catalogue, changes need an ADR-062 addendum |
| same | 9 (requirements) | Add: capability `tool-loop` refused in UAT and Production while the PR leg is not on mutual TLS; version-negotiation cases; kill-switch-per-step test |
| `agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml` and `schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json` | `LlmCompleteArgs.promptLayers` | Make `L1` and `L2` optional echoes that BP must equal; remove "candidate" on acceptance |
| `dma-group-c-observation-build-pack.md` | 4, 7 | Sources are provider-registry rows with `provider_kind: observation` and `source_policy` (ADR-063 section 2); the customer-named URL fetch runs in AIR behind a private route, never in PR or BP |
| `dma-group-d-inference-build-pack.md` | 4 (D1 to D3), 13 | Cite ADR-065; D3: BP chooses L1 and L2, L3 and L4 are pinned by the skill version; close 13.1; add that the kind stays disabled until the scrub step (13.4) is confirmed; L4 release needs the replay report (ADR-064) |
| `dma-group-g-executors-build-pack.md` | 1, 2, 3 | Cite ADR-063; correct "gateway tool" language; state the CTG-equivalent order and the contract test that no provider call runs without a CE decision id; the BP `publication_intents` is the provider-facing intent (invariant 3 reading); pre-flight 6 reads the kill switch fail-closed |
| same | 13, 14 | Add the custody decision point: keep-or-exit before `PublishSandboxOnly` is lifted |
| `dma-group-h-connections-build-pack.md` | 3 (custody row), 8 | Cite ADR-063 section 6; add the termination purge test and the swap-custody test |
| `dma-group-m-credit-guard-build-pack.md` | 4.4, 4.6, 6 | Cite ADR-066; late-settlement rule (platform-absorbed); top-up contents derived from price under C-089; add the unit list including `boost.included_spend`; state that a credit top-up never funds ad spend |
| `dma-group-i-consent-policy-build-pack.md` | 4.1, 4.2, 4.3, 8, 9 | Cite ADR-067; a `policy_service_unavailable` hold is a system hold the owner cannot approve (add `HOLD_SYSTEM` or equivalent); `ALLOW_WITH_CHANGES` at execution is not executable; rule sets carry `counsel_status`; classifier bound to the `policy.check` request; add the note that no ratified claim names consent |
| `dma-group-j-inbox-contact-build-pack.md` | 3 | Complete the thread-to-lead-state mapping for **every** contract 7.5 state |
| same | 4, 6 | Identity hash key derived **per relationship**; suppression entry survives erasure; state that WAOOAW's own ADR-053 numbers are never an end-customer channel; cite ADR-068 and the ADR-057 soft dependency |
| `dma-group-bl-context-and-ledger-build-pack.md` | 5.2, 6 | Append-only with deletion record for purge and erasure; `google_derived` tag and purge by tag; fixtures synthetic or consented only; cite ADR-068 |
| `dma-group-f-approvals-build-pack.md` | 5.1, 12.1 | Point to section 3 of this record (REQ-10 deferred, requirements S1 to S6) |
| `dma-group-e-media-build-pack.md` | 14 | Close with ADR-061; add the CE-3 specification reference (section 5) |
| `dma-mesh-decision-record.md` | FD-10 | Correct "executors are gateway tools" to "executors are `ICustomerConnectionInterface` operations in BP" (ADR-063) |
| same | FD-1, FD-12, FD-13, FD-14, FD-15, FD-17, FD-20 | Add the ADR numbers; FD-11: kill switch fails closed; FD-2: reading in section 4 of this record, pending Founder acceptance |
| `dma-platform-mesh-adr-requests.md` | requests list | Mark REQ-01 to REQ-04, REQ-06, REQ-07, REQ-11 answered by ADR-062 to ADR-068; REQ-05 by the memo; REQ-10 deferred |
| `dma-content-and-social-publication-solution-contract.md` | invariants 3, 5 | Invariant 3: PR owns coordination, BP owns the provider-facing intent; invariant 5: add a pointer to ADR-063 section 6 |
| `dma-platform-mesh-reference.md` | TB rules | Add pointers to ADR-062 (TB-1, TB-2) and ADR-063 (kill switch) |
| `security/DATA-RETENTION.md` (Founder, Security) | CSAM row | Add the prompt-text legal hold line once counsel confirms (F-6) |
| `adr/ADR-INDEX.md` | row 030 | Optional: merge the reserved-number note so the file count and rows agree |

## 10. Author Review

- Every ADR was drafted from the code and documents read this session (paths are in each Context); items not verified are marked (for example the scrub step in code, Meta and Google viewer access, hosting of the AIR route).
- No ADR is self-accepted; all carry "PROPOSED - Founder acceptance required". No existing ADR body, claim, build pack, decision record, `strategy/`, `constitution/`, `work-contracts/` or `ROADMAP.md` was edited. The index received only seven rows and the corrected count line.
- Decisions that look wider than the packs: ADR-062 decision 13 (capability off in UAT and Production), ADR-063 section 6 (custody decision point before the sandbox lift), ADR-064 L1 and L2 chosen by BP, ADR-067 decision 4 (system hold). Each closes a gap found in the repository, not a preference.
- Founder-only matters were not decided: prices, allowances, the pilot owner, the designated officer, counsel engagement, rule-set content, replay thresholds and the final C-056 reading.
- No code, spend, deployment, provider connection or customer traffic was started.
