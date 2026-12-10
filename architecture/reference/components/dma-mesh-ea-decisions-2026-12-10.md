# DMA Mesh: Enterprise Architect Decisions (REQ-12 and REQ-13), 2026-12-10

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-ea-decisions-2026-12-10.md` |
| Authoring office | Chief Enterprise Architect (Office 04, INST-004), one single-pass session requested by the Founder on 2026-12-10 |
| Branch | `ib/210/dma-mesh-build-packs` (no commit, push or checkout made) |
| Work Contract | WC-211 (Group E open decision 14.1; Group F reconciliation addendum 2a; decision record FD-23) |
| Status | **PROPOSED.** ADR-061 is PROPOSED and needs the Founder's acceptance; nothing here changes a ratified claim, a build pack, `ROADMAP.md` or any file under `strategy/`, `constitution/`, `knowledge/claims/` or `work-contracts/` |
| Created | This record; [ADR-061](../../../adr/ADR-061-content-safety-scanner-for-generated-media.md); one row in `adr/ADR-INDEX.md`. No ADR-062 (REQ-12 needs no amendment decision; section 4.4) |
| Not legal advice | Items marked **COUNSEL** state the question and a safe interim default only |
| Process note | The session ran one empty host `python3` invocation by mistake (no script, no file touched); it is disclosed because the repository rule is Docker only. Nothing else ran on the host except `git`, shell reads and web fetches |

## 2. The Two Decisions

| | REQ-13: content safety scanner | REQ-12: Agent Operation approval as DC-3 evidence |
|---|---|---|
| **Decision** | **Azure AI Content Safety (image and text) in `southindia`, as a library in AI Runtime behind `IContentSafetyScanner`, called through the gateway tool `content_safety.scan`.** Layered: prevention before spend, the Azure scan as the only C-061 gate, vendor filters as defence in depth, known-CSAM hash matching as a later adapter required before any customer upload. Recorded as ADR-061 (PROPOSED) | **ACCEPT WITH CONDITIONS, with one part REJECTED.** The Agent Operation item approval (`ApproveAsync`, `ApprovedVersionNo`) **may** be the owner's `APPROVAL` decision when the platform creates the WC-170 artifact from the approved row. The standing `PublishAuthority` **may not** be the `SCOPE_CONFIRMATION`. Alternative: scope is confirmed by a separate, per-artifact owner or delegate act at scheduling (or publish now) |
| **Reason** | Only Azure offers image analysis the platform can reach inside India today (verified), at about 4% of generation cost, with no storage and no training on inputs (verified). Hash matching is the right tool for known material but access is vetted and not assured. Vendor-side filters are not the platform's evidence. An in-house child-abuse classifier needs material the platform must not hold | DC-3 requires two distinct decisions, **each bound to the artifact digest**; the scope decision must also be bound to the Decision Space version. A standing authority is a per-relationship boolean set before any artifact exists and carries no digest, no Decision Space version, no target and no CE evidence, so it cannot be a decision about an exact artifact. The item approval, in contrast, is already a version-exact owner act |
| **Conditions** | Evidence before action; scan the exact stored bytes after labelling; fail closed with preflight and breaker; no bytes in quarantine; reportable class halts the relationship and goes to a designated officer by a manual, counsel-defined procedure; uploads off until hash matching is qualified or counsel advises; Thread Catalog lines first; Imagen 4 Fast re-confirmed (ADR-061 sections 3 to 9) | C1 to C12 (section 4.3) and CE-1, CE-2 (section 4.5) |
| **Owner** | Founder (accept, spend, officer, applications); Platform IT Expert (IaC, adapter); Solution Architect (pack E edits); CE owner (CE-3); counsel | Founder (accept); Solution Architect (packs F, K, G edits); BP and CE implementers under a new Work Contract; Quality Assurance (tests) |
| **What it unblocks** | Group E stage 1 (Docker, fake vendor, fake scanner) once ADR-061 is accepted; stage 2 (Demo, small spend) only after the prerequisites in ADR-061 | Packs F, K and G become candidates on the corrected mapping; Demo sandbox publishing can be wired after CE-1; lifting `PublishSandboxOnly` (FA-3) is blocked until CE-2 |

## 3. REQ-13 Summary And Findings

The full decision, comparison, reporting skeleton and escape hatches are in ADR-061. Findings that reach beyond it:

| # | Finding | Status | Who acts |
|---|---|---|---|
| E1 | The register's GO for **Imagen 4 Fast** is stale on its face: Google's Vertex AI page (fetched 2026-12-10) lists `imagen-4.0-fast-generate-001` as discontinued with migration to `gemini-2.5-flash-image` before 2026-06-30; the Gemini API page reports shutdown 2026-08-17 (secondary). The scanner decision is vendor-neutral and stands, but the first vendor, price (~$0.02 an image) and region must be re-confirmed before any build or spend | Vertex page verified, shutdown date secondary | Business Architect; Founder (the `strategy/` register is Founder-served and was not touched) |
| E2 | `CSAM_DETECTED`, a constitutional event type that C-061 says it produces, does not exist in the Constitutional Engine | Verified by search of `src/` | CE owner, change CE-3 |
| E3 | C-061's cost note (< ₹0.20 per customer per month for 20 pieces) understates the Azure price by about ten times (~₹1.4). Conclusion unchanged: negligible and non-optional | Arithmetic on verified price | Noted; claim not edited |
| E4 | Azure image analysis is in `southindia`, not `centralindia` (verified); both are in India, so residency holds | Verified | Platform IT Expert (IaC) |
| E5 | C-061 readings put to the Founder with ADR-061: "content-moderation-mcp" met by the registered gateway tool; "purged from memory" means bytes never persisted; "250 ms" measured from verdict to halt flag | Interpretations | Founder |
| E6 | No existing inbound-media path persists media by search of `WhatsAppJourneyService.cs`, and none calls a scanner; every inbound or uploaded media path must be confirmed per path before `mediaUploads` is ever enabled | Partly verified | Platform IT Expert |

## 4. REQ-12 Analysis And Decision

### 4.1 What the code actually does (read 2026-12-10)

| Question | Finding | Where |
|---|---|---|
| What does `AgentOperationService.ApproveAsync` record? | A state change on the item (`APPROVED`, `AuthorState = ApprovedVersion`, `ApprovedVersionNo`), after an exact-version check and (for agent content) `ReviewChecksPassed`. **It does not call the Constitutional Engine, computes no digest and records no evidence.** Approval is by version number, not digest | `AgentOperationService.cs` `ApproveAsync` (lines ~1717 to 1780) |
| What does the CE-binding side require? | `RealWorkDecisionService.ApproveAsync` calls the gateway `AuthorizeAndRecordAsync` (ValidateAction then RecordEvidence) and takes the CE-issued evidence id; `Lock` refuses only an empty id; `ConfirmScopeAsync` requires the artifact LOCKED and an approval first; `Check` compares the digest and requires both records and scope Decision Space version equal to current | `RealWorkDecisionService.cs`; `RealWorkArtifactService.Lock` |
| Where is "stub evidence refused"? | The BP side refuses only `Guid.Empty`. The refusal of stub ids is in Professional Runtime (`StubApprovalRefused`, suffix `-approval-stub`, `intent_crystallizer.py`) | `RealWorkArtifactService.cs` line ~181; `intent_crystallizer.py` lines 18 to 44 |
| What approval type does the gateway send? | Always `ApprovalType.CustomerExplicit` ("customer manually approved"). The proto also has `CALENDAR_AUTHORIZED`, `SYNTHETIC`, `PRE_AUTHORIZED`, unused for these actions. The gateway cannot tell a human act from a system act | `RelationshipConstitutionalGateway.cs`; `constitutional_service.proto` |
| What does `ArtifactBindingEvaluator` require? | Decisions (`EMPLOYMENT_ACCEPT_ARTIFACT_VERSION`, `EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY`): a GUID `artifactId` and a 64-hex `artifactDigest`. Execution (`REAL_WORK_EXECUTE_STEP`): the same, plus status `LOCKED` and two **different** GUIDs for approval and scope evidence. **It does not look the evidence up, does not check approval type, actor, action type, digest of the evidence, Decision Space version or expiry.** The real binding check is in BP `Check` | `ArtifactBindingEvaluator.cs` |
| What is `PublishAuthority`? | A single boolean per relationship in operation state, set by `SetPublishAuthorityAsync` (no evidence, no Decision Space version, no platform or account, no expiry), read by `PublishAsync` as a precondition | `AgentOperationService.cs` lines ~118, 1238, 2498 |
| What does `PublishAsync` check today? | Slot type, relationship not stopped, content approved and `ApprovedVersionNo` equals the slot's `contentVersion`, `PublishAuthority`, platform gate, platform connected, sandbox limit, then publishes `content.Body ?? content.Title` with caption "Approved version N". **It calls neither `RealWorkDecisionService.Check` nor the Constitutional Engine.** The slot is written by `ScheduleAsync` with the caller's actor (origin `CUSTOMER`) | `AgentOperationService.cs` lines ~2380 to 2560 |
| Is the pack K system-written slot a decision? | Pack K 2a has the planner write slots through `MoveAsync` as a system actor. That would make the system, not the owner, the author of any scope confirmation derived from the slot | `dma-group-k-scheduler-build-pack.md` 2a |

### 4.2 Decision

**ACCEPT WITH CONDITIONS, with FD-23's scope mapping REJECTED.**

1. **APPROVAL: accepted.** The owner's (or named delegate's) item approval of an exact version can be the `APPROVAL` decision of DC-3, provided the platform, in the same owner act, creates the WC-170 artifact from the approved row's content, computes the digest itself, and records `APPROVAL` evidence through `RealWorkDecisionService` (conditions C1 to C4, C11).
2. **SCOPE_CONFIRMATION from `PublishAuthority`: rejected.** DC-3 asks "is it within what this agent may do for you, and who may do it?" bound to the Decision Space version **and to the artifact id and digest**, issued by the customer owner or a named delegate. A standing boolean granted before any artifact exists cannot be bound to a digest, so a record minted from it would assert a decision about an exact artifact that no one made. That is a false evidence record (C-023) and merges the two decisions into the owner's one earlier act, which DC-3 forbids ("never merged into one button, one record or one label"). The evaluator would not notice, because it does not verify evidence (CE-2); the gap is in the CE, not a reason to accept the mapping.
3. **Alternative (accepted):** `SCOPE_CONFIRMATION` is the owner's or delegate's own **per-artifact act at scheduling or publish-now**: choosing the platform, account and time for this exact approved version. It is a second owner act on the same card, with its own label, state and record, bound to artifact id, digest, Decision Space version and target (C5, C6). `PublishAuthority` stays as a permission gate (C8). The owner's daily load stays small because the system proposes the slot and the owner confirms the plan in the digest, one record per slot (C6).
4. **Later option, not accepted now:** a per-relationship **standing scope grant** (bound to Decision Space version, platforms, accounts, artifact types and an expiry; recorded in the CE as its own decision, with per-artifact scope records marked as derived from the grant and using the CE's existing `PRE_AUTHORIZED` approval type). It belongs with REQ-10 (standing rules, FD-3), needs its own ADR and CE change, and should be considered only with pilot evidence.

### 4.3 Conditions (all required)

| # | Condition |
|---|---|
| C1 | **Two acts, two records.** `APPROVAL` comes from the item approval; `SCOPE_CONFIRMATION` comes from a distinct per-artifact owner or delegate act. Never from `PublishAuthority`, never from a system actor. |
| C2 | **Artifact from the approved row.** On approval, BP creates the artifact (`RealWorkArtifactService.Propose`) whose `Content` is the canonical JSON of **exactly what the executor will send**: the exact text actually published (`Body`, else `Title`), the platform, and every media asset as `{assetId, digest}` (pack E). The digest is `RealWorkDigest.Of(Content)`, computed by BP from the stored approved row, never from a client value. A unique link `(tenant, relationship, itemId, approvedVersionNo) → (artifactId, digest)` is stored. A test proves that changing any byte of text or any media digest changes the digest. |
| C3 | **Real human, genuine evidence.** Approval and scope run through `RealWorkDecisionService` (the same methods the employment commands use) with the real participant id as `actorId`. The Agent Operation caller audience must be owner or named delegate (FD-5); agent, steward and system audiences are refused for both acts. `ApprovalType.CustomerExplicit` is sent **only** for these human acts. Evidence ids must be those returned by the CE; an empty id, a stub-suffixed id or an id not found in the CE never locks or confirms anything. |
| C4 | **Decision Space version read on the server** at the moment of the act, never taken from the client. |
| C5 | **Scope binds the target.** The scope record carries artifact id, digest, Decision Space version, `platformId`, the connection's account id and the scheduled window. At dispatch the target is compared; a reconnect to another account or a moved slot outside the window gives a new hold reason (`SCOPE_TARGET_CHANGED`) and needs a fresh owner act. A changed Decision Space version gives the existing `SCOPE_CONFIRMATION_STALE`. |
| C6 | **System-written slots are proposals.** A slot the planner writes (pack K) is not publishable until the owner or delegate confirms it, singly or in a batch from the digest where each slot gets its own `SCOPE_CONFIRMATION`. A system actor may only trigger `PublishAsync` for a slot that already has both records; it can never create either. |
| C7 | **Check before the provider call.** `PublishAsync` (and scheduling) must call `RealWorkDecisionService.Check` and the CE `REAL_WORK_EXECUTE_STEP` with both evidence ids before `connections.PublishAsync`; today it calls neither. Existing guards stay (stopped, `NOT_APPROVED` version, gate, connection, `PublishSandboxOnly`). |
| C8 | **`PublishAuthority` stays a permission, not evidence.** Grant and revoke are recorded in the CE as evidence (actor, Decision Space version, time), the value is re-read at dispatch, and revocation halts any pending publish. |
| C9 | **Expiry (FD-4, pack F F2) applies to item approvals.** An approval older than its window, or a scope confirmation older than its window, is refused at publish and returns the item to "needs approval"; the AO's `IsApproved` has no expiry today. |
| C10 | **Edit and undo.** An edit makes a new version, a new artifact and a new digest with no inherited approval or scope (existing: "undo never reapplies an approval"). A test covers edit-after-approve, undo and re-approve. |
| C11 | **Fail closed and replay-safe.** The item is not schedulable until the artifact link exists and `APPROVAL` evidence is recorded; a CE failure leaves a retriable "approval is being recorded" state with deterministic command ids; the item is never shown as approved on the owner's calendar without evidence. Replay returns the same artifact and evidence. |
| C12 | **Two visible steps.** The card shows "Approved" and "Confirmed to publish on (account) at (time)" as separate labelled steps, each with its own state (DC-3 last paragraph). |

Out of scope and unchanged: `AD_BOOST` stays unavailable; spend authorisation (DC-6) is not touched; `PublishSandboxOnly` stays until the Founder names a pilot owner (FD-24, FA-3).

### 4.4 Why there is no ADR-062

The accepted mapping satisfies DC-3 as written, so no amendment to the AE-02 contract or to what the CE accepts is needed. The rejected part would have needed one; the later option (4.2 item 4) is recorded here, to be opened as an ADR with REQ-10 if the Founder wants it after the pilot. The CE changes below harden existing checks and do not change a claim's meaning.

### 4.5 Constitutional Engine changes recommended (need a Work Contract; no code written here)

| # | Change | When |
|---|---|---|
| CE-1 | `ArtifactBindingEvaluator`, decision actions: require `ApprovalType = CustomerExplicit`, `DcmCategory = DeterministicRequired` and a present `actorId` GUID, as `RelationshipAdmissionEvaluator` already does for admission | Before wiring the AO approval to the decision service on Demo |
| CE-2 | `ArtifactBindingEvaluator`, `REAL_WORK_EXECUTE_STEP`: look up both evidence ids in the CE evidence store and require they exist, share tenant and contract, have the right action types (`EMPLOYMENT_ACCEPT_ARTIFACT_VERSION`, `EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY`), record the same `artifactDigest`, the scope Decision Space version equals the current one, and the approval is inside its window (`APPROVAL_EXPIRED`) | **Before `PublishSandboxOnly` is lifted** (FA-3). FD-17 says the CE is final at execution; today it is not, because it accepts any two distinct GUIDs |
| CE-3 | New event type `CSAM_DETECTED` and its Constitutional Blocker path (ADR-061) | Before any reportable-class code runs on Demo |

## 5. What Remains For The Founder

| # | Item |
|---|---|
| F-1 | Accept or amend ADR-061 (and its C-061 readings in E5). Nothing in group E stage 2 starts before that |
| F-2 | Accept the REQ-12 decision, including the rejection of the standing-authority scope mapping and the owner's second act at scheduling (it changes FD-23, which was the Founder's, by delegation) |
| F-3 | Register Thread Catalog units `media.scan_image`, `media.scan_text`, `media.scan_waste` (C-091) |
| F-4 | Authorise the Azure Content Safety resource and its small test spend (FA-4); no spend was started |
| F-5 | Name the designated officer for the reportable class (the Founder until named) |
| F-6 | Apply to PhotoDNA Cloud Service and, as alternative, the Google child-safety toolkit. Qualification is not assured; the first build does not depend on it, uploads do |
| F-7 | Decide on the Imagen 4 Fast finding (E1): ask the Business Architect to re-confirm the vendor, price and region, and update the Go / No-Go register (a `strategy/` file; not touched here) |
| F-8 | Add to the Founder action list (decision record section 4) the actions F-3 to F-6 |

## 6. What Remains For COUNSEL

Each item: question, then the safe interim default in force until counsel answers.

| # | Question | Safe interim default |
|---|---|---|
| L-1 | Does POCSO s.19/s.20 (and IT Act s.67B, IT Rules 2021 Rule 3(1)(b)) require WAOOAW, as an intermediary, to report a suspected reportable-class event, to whom, in what form and within what time? Does NCMEC accept or require a report from an Indian entity? | Same-day manual triage by the designated officer; report packet prepared from metadata; the officer submits manually. Nothing is auto-submitted |
| L-2 | May or must the platform preserve the material itself for authorities, and for how long? Who may lawfully view it? | Never retain, copy, forward or view any media; preserve metadata and prompt text under hold. If counsel requires preserving the material, a sealed evidence store needs an amendment ADR |
| L-3 | What may be told to the owner or her account, and is there a tipping-off restriction? | "This request could not be completed and the account is under review", nothing more; relationship halted |
| L-4 | Does legal hold on prompt text and the incident record override a DPDP erasure request? | Hold stands; erasure deferred; counsel releases |
| L-5 | Is scanning with Azure image analysis alone (no hash matching) enough to allow customer-uploaded media? | **No.** Uploads stay off (`mediaUploads`) |
| L-6 | The readings of C-061 in ADR-061 (E5): "content-moderation-mcp", "purged from memory", "250 ms" | As recorded; Founder accepts or amends |

## 7. Recommended Build-Pack And Record Changes (not made; for the Solution Architect and the Founder)

| File | Section | Change |
|---|---|---|
| `dma-group-e-media-build-pack.md` | 6.2 | Replace "decision pending" with the decision in ADR-061 (Azure AI Content Safety, `southindia`, in AIR, gateway tool `content_safety.scan`); keep the interface; add the verdict class and `ScanContext` fields (direction, prompt digest, rule-set version) |
| same | 5.3 job states | Reorder to `RENDERING → LABELLING → SAFETY_SCAN → READY` so the scanned digest equals the stored digest; add that no bytes are persisted before `CLEAR`, that `QUARANTINED` keeps metadata only, and that a discarded render is not charged to the owner |
| same | 3 | Add Thread Catalog components `media.scan_image`, `media.scan_text`, `media.scan_waste` |
| same | 7, 8 | `media_assets` gains `scan_evidence_id`; new metadata-only table `media_quarantine`; `MediaToolHandler` preflight for scanner health |
| same | 9 | State the scanner region (`southindia`) beside the image vendor's processing region |
| same | 10 | Add `safety_unavailable` (refused before spend) and `scan_blocked` |
| same | 11 | Add GE-R016 preflight refuses with no vendor spend when the scanner is down; GE-R017 retry, timeout and breaker policy; GE-R018 no bytes in logs, disk, blob or quarantine on any non-`CLEAR` verdict; GE-R019 proof record written before store (failure gives `QUARANTINED`); GE-R020 reportable class halts the relationship and raises `CSAM_DETECTED` with measured verdict-to-halt time; GE-R021 proof store holds no image, prompt or category payload; GE-R022 upload kind refused while `mediaUploads` is off. No explicit or illegal fixture |
| same | 13, 14 | "Only after REQ-13 is decided" becomes "only after ADR-061 is accepted, the resource is provisioned and the Thread Catalog lines exist"; close 14.1; add 14.6 first-vendor re-confirmation (E1) and 14.7 designated officer and counsel items |
| `dma-group-f-approvals-build-pack.md` | 2a mapping table | Publish-authority row: replace "records `SCOPE_CONFIRMATION` from that grant" with the per-artifact owner act at scheduling and C5, C6; replace "BP then calls `Propose`..." with C2, C3, C11 |
| same | 9 | Rewrite GF-R015 (scope from the owner's per-artifact act, never from `PublishAuthority`); add tests for C3 (audience and human-only), C5 (target change), C7 (check before publish), C8, C9 (item approval expiry), C12; add CE-1 and CE-2 tests |
| same | 12 | Close REQ-12 as ACCEPT WITH CONDITIONS; keep REQ-10 open |
| `dma-group-k-scheduler-build-pack.md` | 2a, GK-R014 | The planner's slot is a proposal; publishable only after owner confirmation (C6); the system actor only triggers publish |
| `dma-group-g-executors-build-pack.md` | 3 pre-flight; 4 | Add pre-flight checks: scope target equals the confirmed target; `PublishAuthority` re-read; `Check` plus CE `REAL_WORK_EXECUTE_STEP` before the provider call |
| `dma-mesh-decision-record.md` | 3.7 FD-23 and REQ-12 note; 4 | FD-23: replace "`SCOPE_CONFIRMATION` evidence from her publish-authority grant" with the per-artifact act; record REQ-12 and REQ-13 as answered; add Founder actions F-3 to F-6 |
| `dma-platform-mesh-adr-requests.md` | requests list | Add REQ-12 (answered here, no ADR) and REQ-13 (ADR-061 proposed) |
| `dma-group-m-credit-guard-build-pack.md` | catalogue | Register the `media.scan_*` units in its Thread Catalog list |
| `dma-group-i-consent-policy-build-pack.md` | rule sets | Add rule-set data `safety.thresholds` and `safety.context_whitelist` (empty at launch) |
| `dma-group-n-owner-notifications-build-pack.md` | scope note | Operator alerts for scan events are not owner notifications; the Solution Architect must name the operator alert path (Founder operations area) |
| `knowledge/claims/C-061.md` (Founder only) | cost note | Optional: correct the cost note (E3) when the Founder next lets claims change |

## 8. Author Review

- REQ-13 quotes C-061 exactly in ADR-061; every vendor fact is marked verified, secondary or unverified with the date; nothing is presented as legal advice; no code, no vendor account, no spend and no deployment was started.
- REQ-12 was decided from the code: the approval path records no CE evidence today, `PublishAsync` calls neither `Check` nor the CE, `PublishAuthority` is an unbound boolean, and the CE evaluator verifies no evidence. The decision keeps the owner's two-minute day (approve, then confirm the plan in the digest) without minting evidence the owner did not give.
- Limits kept: `strategy/`, `ROADMAP.md`, `constitution/`, `knowledge/claims/`, `work-contracts/`, existing ADR bodies, the build packs and the decision record were not edited. The ADR index count line ("60 ADRs") was not changed because only one row was authorised; it is now one behind.
