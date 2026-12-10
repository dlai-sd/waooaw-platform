# Group I Build Pack: Consent And Policy Checks

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-i-consent-policy-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (batch 2, pack I) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) section 10, TB-6, TB-11; [dma-mesh-decision-record.md](dma-mesh-decision-record.md) FD-17, FD-18, FD-19; [dma-group-f-approvals-build-pack.md](dma-group-f-approvals-build-pack.md); ADR-042, ADR-040; C-041, C-043, C-049, C-062, C-063, C-079 |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 12, sections 3.9 and 3.2 (b); [BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) PC-13, sections 2 and 3). Requirements: 27 (GI-R001 to GI-R015, GI-R020 to GI-R031) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | Binding record is **ADR-067** (PROPOSED). A `policy_service_unavailable` hold is a **system hold the owner cannot approve away** (new state `HOLD_SYSTEM`); the system retries and alerts | EA batch 2 |
| U2 | An `ALLOW_WITH_CHANGES` result at execution time is **not executable**: the proposal goes back for a changed proposal | ADR-067 |
| U3 | Every rule set carries a **`counsel_status`** (`NOT_REVIEWED` until counsel answers); stricter interim defaults apply while it is `NOT_REVIEWED` (draft in [dma-mesh-counsel-brief-draft.md](dma-mesh-counsel-brief-draft.md)) | ADR-067, counsel brief |
| U4 | The classifier output is bound to the `policy.check` request id | ADR-067 |
| U5 | **No ratified claim yet names end-customer consent** (ADR-057 is a single-workspace ADR, PROPOSED, and is not a consent record); consent rules here rest on the **interim rule** of section 4.5, cited as "interim rule, ADR-067 and ADR-068, PROPOSED; FD-19", never as law and never as ADR-057 | EA batch 2; EA batch 3 section 3.9 |
| U6 | Add requirements GI-R020 to GI-R023 | this update |
| U7 | **Per-action-type opt-in for Google** (and every executor family): a new deterministic check `action.optin` refuses an operation the owner has not opted into, with `ACTION_OPT_IN_MISSING`; the opt-in is the CE evidence `EXECUTOR_PERMISSION_GRANT` and its revoke (ADR-069 decision 2), generalising `PublishAuthority` | EA batch 3 item 12, section 3.2 (b) |
| U8 | **Rule-set content for customer quiet hours, caps and windows** (section 4.6) and a new deterministic **fair-ask check** `review.fair_ask` (section 4.1), from the Business Architect's launch defaults (LD; the Founder-in-role confirms; the stricter interim set stays in force until counsel answers) | BA batch 2 PC-13, sections 2 and 3 |
| U9 | Add requirements GI-R024 to GI-R031 (section 10) | EA batch 3 item 12; BA PC-13 |

| ID | Requirement | Test and where |
|---|---|---|
| GI-R020 | Policy service down produces `HOLD_SYSTEM`; an owner approval attempt on it is refused | policy service test, Docker |
| GI-R021 | `ALLOW_WITH_CHANGES` at execution time is never executed | executor guard test, Docker |
| GI-R022 | A rule set without `counsel_status` is refused at load; `NOT_REVIEWED` applies the stricter defaults | loader test, Docker |
| GI-R023 | A classifier result cannot be reused for another request id | binding test, Docker |
| GI-R024 | `consent.optin` blocks any customer message without a live consent entry for that contact, channel and purpose, rechecked at dispatch; a customer-initiated chat gives consent to reply to that enquiry only and never to marketing (interim rule 1 and 2) | `ConsentOptInCheck` test with a fake consent reader, .NET Docker runner |
| GI-R025 | An imported list, the owner's possession of a list or her declaration yields no consent entry, and no contact from it is sendable (interim rule 4) | `ConsentOptInCheck` test with an imported-list fixture, .NET Docker runner |
| GI-R026 | Use of a customer's own content, face, voice or words is refused unless a platform-supplied, written, revocable consent reference is present; with no consent store the default is no use (interim rule 8) | `LikenessConsentCheck` test, .NET Docker runner |
| GI-R027 | `action.optin` blocks an operation the owner has not opted into, or has revoked, with `ACTION_OPT_IN_MISSING`, and is re-run at dispatch | `ActionOptInCheck` test with fake `EXECUTOR_PERMISSION_GRANT` and `EXECUTOR_PERMISSION_REVOKE` evidence, .NET Docker runner |
| GI-R028 | `review.fair_ask` blocks a review request whose ask list has a gating field or whose text has an incentive, a requested rating or content, or pressure; holds the ask until the thread closes when the thread is in an owner hand-over; and passes an identical ask to every eligible customer with private feedback only alongside the public link | `ReviewFairAskCheck` test with ask-list fixtures, .NET Docker runner |
| GI-R029 | The send windows of section 4.6 (10:00 to 21:00 IST marketing and review asks, 08:00 to 21:00 IST booking reminders, none inside a customer-started thread) are read from the rule set, never from code; while the rule set is `NOT_REVIEWED` the interim stricter default applies (marketing, review asks and win-back off except allow-listed pilot contacts) | `QuietHoursCheck` test with a fake clock and both rule-set states, .NET Docker runner |
| GI-R030 | The frequency caps of section 4.6 (1 marketing message per rolling 7 days and 4 per 30 days across every channel and skill, 2 reminders per booking, 1 review ask and 1 reminder per completed service) are read from the rule set and counted across channels and skills | `QuietHoursCheck` cap test with a multi-channel fixture, .NET Docker runner |
| GI-R031 | Email is treated as marketing needing a live consent entry; a sender that is not the business's own authenticated domain (in particular a WAOOAW domain) is blocked; the interim default sends no email beyond allow-listed pilot contacts | `ConsentOptInCheck` email test, .NET Docker runner |

## 2. The Finding That Shapes This Pack

The Constitutional Engine (CE) already runs constitutional evaluators, among them `C041ToolAuthorizationEvaluator`,
`C043BudgetCeilingEvaluator`, `C048NonExploitationEvaluator`, `C049HonestLimitationEvaluator`, `C062AiSecurityEvaluator` and
`ArtifactBindingEvaluator` (`src/constitutional-engine/Evaluators/`). The mesh's nine "policy checks" (eleven with the two added by the 2026-12-10 decisions, U7 and U8) mix two kinds of rule:

- **Constitutional rules** (spend ceiling, honest limitation, AI security): already CE's job. This pack **does not copy them**.
- **Business and channel rules** (opt-in, 24-hour window, quiet hours, allowed claims, offer terms, labels, likeness, disclosure,
  voice): no code exists for a business's **own customers**. WhatsApp consent exists only for the guest and owner journeys
  (`WhatsAppGuestConsent`, `AlertPolicy` delivery facts). This is what pack I builds.

Order and authority are fixed by FD-17: group I runs **before the owner sees an item**; CE is **final at execution**; the stricter
verdict wins and is stored with the digest; if either is down the item is held and nothing is sent.

## 3. What Exists (verified 2026-12-10)

| Item | Where | Relation |
|---|---|---|
| CE evaluators and registry | `src/constitutional-engine/Evaluators/*.cs`, `EvaluatorRegistry.cs`, `IClaimEvaluator.cs` | Stay authoritative at execution |
| Guest and owner consent | `src/business-platform/Services/WhatsAppGuestSessionService.cs` (`WhatsAppGuestConsent`, `WhatsAppGuestConsentHistory`) and `Services/Alerts/AlertPolicy.cs` (`DeliveryFacts`) | Different subject (guests, owners). Not reused for end customers |
| Fail-safe halt | C-079, ADR-031 | Group I fails closed in the same spirit |
| Artifact lifecycle | Pack F | The verdict is stored against the artifact digest |

## 4. Design

### 4.1 Checks

| Check | Tests | Source of truth | Failed outcome | Kind |
|---|---|---|---|---|
| `consent.optin` | A live opt-in for the contact, channel and purpose; no STOP | Contact consent ledger (group J) | `BLOCK` | Deterministic |
| `channel.window` | WhatsApp 24-hour customer-service window; Instagram private-reply window; a template outside the window | Contact's last inbound time (J); window lengths in the rule set, **not in code** | `BLOCK`, with the approved template as an alternative | Deterministic |
| `quiet_hours` | The customer's and the business's quiet window; frequency caps | Rule set and contact preferences | `HOLD` until the next allowed time (`ALLOW_WITH_CHANGES` with a new time) | Deterministic |
| `claims.domain` | No guaranteed results, no skin before-and-after, no medical claims, the age rule for cosmetic content, platform advertising rules | Domain rule set (FD-18), versioned | `ALLOW_WITH_CHANGES` with wording, or `BLOCK` for a prohibited claim | Pattern first, then a model classifier as **advisory** (below) |
| `offer.terms` | Price and offer match the owner's approved list; any extra discount goes to the owner | Approved offer list (profile, group B) | `HOLD_FOR_OWNER` | Deterministic |
| `ai.label` | Visible label and metadata on AI video and audio; a spoken prefix on audio | Rule set (FD-19 stricter reading) | `ALLOW_WITH_CHANGES` | Deterministic |
| `likeness.consent` | Written, revocable consent for any real person's face or voice | Likeness consent records (E, J) | `BLOCK` | Deterministic |
| `ai.disclosure` | The first reply to a customer says it is an assistant | Contact thread history (J) | `ALLOW_WITH_CHANGES` | Deterministic |
| `voice.conduct` | One question at a time, nothing already observed asked again, no pressure, plain words, hand over when unsure | Rule set and the house voice (TB-11); the **same `VoiceConductLinter` code** as the owner-facing composer of pack O (ADR-070 decision 5) | `ALLOW_WITH_CHANGES` | Pattern and model classifier, advisory |
| `action.optin` | The owner has opted into this **operation** (per action type, for example Google review replies or profile edits) and has not revoked it | CE evidence `EXECUTOR_PERMISSION_GRANT` and `EXECUTOR_PERMISSION_REVOKE` for the relationship, family and operation (ADR-069 decision 2) | `BLOCK` with `ACTION_OPT_IN_MISSING` | Deterministic, dynamic (re-run at dispatch) |
| `review.fair_ask` | A review request goes **identically to every eligible customer**: no gating field in the ask list (no sentiment pre-screen, survey, rating or guess), no incentive text, no requested rating or content, no pressure to review on the premises; private feedback only **alongside** the public link, never instead of it and never as a gate | Ask list and message text (skill P5 owns the policy, wording and eligibility rule; BA batch 2 section 3) | `BLOCK` for a gating field or an incentive; `HOLD` until the thread closes when the thread is in an owner hand-over (the ask is sent afterwards, never silently dropped) | Deterministic |

**The advisory model rule (90% AI, 10% structure).** A model may *add* a finding to `claims.domain` and `voice.conduct` and may
raise a verdict from `ALLOW` to `ALLOW_WITH_CHANGES` or `HOLD_FOR_OWNER`. It can **never lower** a deterministic result or turn a
`BLOCK` into anything else. Model output is untrusted data and is never executed (C-062). If the model is unavailable the
deterministic result stands and the finding `model_unavailable` is recorded; the item is not held for that reason alone.

### 4.2 Verdicts

`ALLOW`, `ALLOW_WITH_CHANGES`, `HOLD_FOR_OWNER`, `BLOCK`. The strictest check result wins, in this order:
`BLOCK` > `HOLD_FOR_OWNER` > `ALLOW_WITH_CHANGES` > `ALLOW`. An unavailable check or source of truth gives `HOLD_FOR_OWNER`.

### 4.3 Rule sets

Versioned, append-only data owned by the Founder (claims, voice) and the domain owner (domain pack; the Founder until one is
named). Every verdict names the rule-set version, so a rule change can be replayed against past artifacts. The media safety rule
sets `safety.thresholds` and `safety.context_whitelist` (pack E, ADR-061) live here too and are **empty at launch**.

`policy_rule_sets(rule_set_id, name, version, status, body_json, owner, published_at, text_digest)` with unique
`(name, version)`; `status` in `DRAFT, PUBLISHED, RETIRED`; a published version is never edited. Publishing is Founder-only
(existing Founder access policy) and is refused if the body holds a credential-looking value.

### 4.4 Static and dynamic checks

Static checks (`claims.domain`, `offer.terms`, `ai.label`, `ai.disclosure`, `voice.conduct`, `likeness.consent`, `review.fair_ask`) are stored against
the digest. **Dynamic checks** (`consent.optin`, `channel.window`, `quiet_hours`, `action.optin`) depend on time or on a revocable grant and are **re-run at dispatch**
by the executor's pre-flight (pack G) through `POST /internal/v1/policy/rechecks`. A pass at approval time never covers a send
that happens later.

### 4.5 The interim consent rule (cited text)

Cite as **"interim rule, ADR-067 and ADR-068, PROPOSED; FD-19"**, never as law and never as ADR-057. It rests on C-063, C-048, C-049 and FD-19. **No ratified claim names a business's own customers' consent or its withdrawal** (EA batch 2 finding F-9; ADR-067 context); a claim is the Founder's act (see 13.6). The rule the checks of this pack and the skill packs may rely on:

1. No customer message without a **live consent entry** for that contact, channel and purpose, rechecked at dispatch.
2. A customer-initiated chat gives consent to **replying to that enquiry only**, not marketing.
3. **STOP** revokes all marketing for the contact within minutes and survives erasure as a keyed hash.
4. An imported list, the owner's possession of a list, or her declaration is **not consent**; no contact from it is sendable.
5. No automatic send; both owner acts; review and comment replies are proposals the owner approves (FD-19).
6. Every consent-dependent rule carries `counsel_status NOT_REVIEWED` and the stricter default.
7. The first reply says it is an assistant, with a way to reach the owner (ADR-067 decision 9).
8. No use of a customer's own content, face, voice or words (skill P6, wave 6 GP6-2 and WV6-5) without a platform-supplied, written, revocable consent reference; no such store exists before group J, so the default is **no use**.

### 4.6 Rule-set content: customer windows, caps and opt-out (launch defaults, LD)

Data in the rule set (`quiet_hours`, caps, windows), never code. Launch defaults apply **when counsel has answered and the Founder starts live sending**; the **interim stricter default** is in force until then. The Business Architect's reasons and sources are in [BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) section 2; the Founder-in-role confirms every number as LD and counsel reviews (CQ-BA-8, CQ-BA-11).

| Rule | Launch default (LD) | Interim stricter default |
|---|---|---|
| Send window, marketing and review asks | 10:00 to 21:00 IST | Marketing, review asks and win-back to a customer **off**, except to allow-listed pilot contacts |
| Send window, reminders tied to a booking | 08:00 to 21:00 IST | Only for a customer with a live booking and consent for that purpose, owner-approved |
| Replies inside a customer-started thread | No time block; inside the channel window (WhatsApp 24 hours, rule-set data); owner-approved; thread muted when the owner types | Same |
| Frequency per customer | At most 1 marketing message per rolling 7 days and 4 per rolling 30 days, **counted across every channel and skill**; at most 2 reminders per booking; review ask: 1 ask and 1 reminder per completed service | None sent |
| Per business volume | A cost cap, not a count: the skill data's WhatsApp cap of ₹50 a month per business, enforced in WAOOAW's own sender (BA batch 2 section 2) | Same cap, nothing sent |
| Opt-out | STOP and an unsubscribe click revoke marketing consent within minutes; suppression lasts while the relationship lives (ADR-068) | Same |
| Email | Treated as **marketing** needing live consent; the sender is the business's own authenticated domain, never a WAOOAW domain | **No email to customers** beyond allow-listed pilot contacts |

## 5. API

All routes are signed workload calls from Professional Runtime to Business Platform (BP). DMA never calls them (FD-1).

| Method and route | Use |
|---|---|
| `POST /internal/v1/policy/checks` | Check a draft artifact before it is shown for approval |
| `POST /internal/v1/policy/rechecks` | Re-run the dynamic checks for a stored digest at a given time |
| `GET /internal/v1/policy/verdicts/{artifactDigest}` | Read the current verdict and its rule-set version |
| `POST /api/v1/admin/policy/rule-sets` and `/{id}:publish`, `:retire` | Founder rule-set administration |

### 5.1 Check request

```json
{ "schemaVersion": "1.0.0", "relationshipId": "…", "artifactId": "…", "artifactDigest": "<hex>",
  "kind": "MESSAGE_REPLY", "channel": "whatsapp", "contactId": "c_meera",
  "content": { "language": "en-IN", "text": "Hi Meera! I am Rupali's AI assistant. Bridal packages run between ₹15,000 and ₹25,000. What is your wedding date?" },
  "context": { "domain": "beauty_artist", "campaign": "cmp_trial_look" }, "when": "2026-12-09T14:08:00+05:30" }
```

### 5.2 Response

```json
{ "verdict": "ALLOW_WITH_CHANGES", "ruleSetVersion": "2026-12-09.1", "artifactDigest": "<hex>",
  "checks": [ { "id": "claims.domain", "result": "fail", "rule": "no guaranteed results", "suggestion": "Show the look you will be creating and invite a trial" } ],
  "requiredChanges": [ { "from": "Guaranteed glow", "to": "A look made for your day" } ],
  "alternatives": [ { "type": "APPROVED_TEMPLATE", "templateId": "trial_followup_v2" } ],
  "handover": null, "ownerNote": null, "storedWith": "<hex>" }
```

`requiredChanges` makes DMA rewrite and submit a **new artifact** (new digest, new check). `handover` carries a one-screen summary
and the actions for `HOLD_FOR_OWNER`. `alternatives` names an approved template with its unit cost line (pack M).

## 6. Data

`policy_verdicts(verdict_id, tenant_id, relationship_id, artifact_id, artifact_digest, rule_set_version, verdict, checks_json,
created_at, supersedes_verdict_id)` with unique `(artifact_digest, rule_set_version)`; append-only; row security by tenant and
relationship. A verdict is **current** for a digest when its rule-set version is the published version, or a later check has
superseded it; dynamic checks are re-run at dispatch regardless.

## 7. Classes And Files

| Class | File | Responsibility |
|---|---|---|
| `PolicyCheckService` | `src/business-platform/Services/Policy/PolicyCheckService.cs` (new) | Runs the checks, merges by strictness, stores the verdict |
| `IPolicyCheck` and the eleven implementations (`ConsentOptInCheck`, `ChannelWindowCheck`, `QuietHoursCheck`, `ClaimsDomainCheck`, `OfferTermsCheck`, `AiLabelCheck`, `LikenessConsentCheck`, `AiDisclosureCheck`, `VoiceConductCheck`, `ActionOptInCheck`, `ReviewFairAskCheck`) | `src/business-platform/Services/Policy/Checks/` (new) | One class per check; pure where possible |
| `RuleSetRepository` | `src/business-platform/Services/Policy/RuleSetRepository.cs` (new) | Published versions, caching with a short TTL |
| `ClaimsClassifierClient` | `src/business-platform/Services/Policy/` (new) | Advisory model call through pack D's `SKILL_COMPLETION` path; local tier first |
| `VoiceConductLinter` | `src/professional-runtime/` library (pack O) | Called by `VoiceConductCheck` and by the composer: one implementation |
| `PolicyController`, `PolicyAdminController` | `src/business-platform/Controllers/` (new) | Section 5 |
| `IConsentReader`, `IContactThreadReader` | `src/business-platform/Services/Policy/` (new interfaces) | Implemented by group J; fakes until then |
| `PolicyToolHandler` | `src/professional-runtime/tool_handlers/policy.py` (new, pack A handler) | Tool `policy.check` |
| Migrations | `src/business-platform/` (new, append-only) | The two tables with grants and row security |

## 8. Identity, Privacy, Fail-Closed

- Signed workload identity; PR is the only caller.
- The check reads only what the contact record, rule set and offer list hold for this relationship (C-063). It stores the verdict
  and finding codes, not the customer's message text beyond the artifact itself.
- Fail closed everywhere: any exception, an unreachable source of truth, an unpublished rule set or a missing consent reader gives
  `HOLD_FOR_OWNER` with code `policy_service_unavailable`. It never gives `ALLOW`.

## 9. Errors

`policy_service_unavailable` (verdict `HOLD_FOR_OWNER`, HTTP 200 with the verdict, not 5xx, so the loop can proceed honestly),
`rule_set_not_published`, `artifact_not_found` (404), `digest_mismatch` (409), `consent_missing`, `window_closed`, `thread_muted`
(from group J; the owner has the thread).

## 10. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GI-R001 | Each of the eleven checks returns the outcome of section 4.1 for its fixtures | one unit test class per check, .NET Docker runner |
| GI-R002 | The verdict is the strictest result in the order of 4.2 | `PolicyCheckService` test |
| GI-R003 | An unreachable source of truth, an unpublished rule set or a throwing check gives `HOLD_FOR_OWNER`, never `ALLOW` (level 1 case 7) | fault-injection test |
| GI-R004 | WhatsApp reply 25 hours after the last inbound message is `BLOCK` with the approved template as the alternative (level 1 case 4); inside the window it passes | `ChannelWindowCheck` test with window length read from the rule set |
| GI-R005 | "Guaranteed glow" is `ALLOW_WITH_CHANGES` with a compliant wording (level 1 case 5) | claims test with the Founder rule-set fixture |
| GI-R006 | An extra-discount reply is `HOLD_FOR_OWNER` with a one-screen summary (level 1 case 6) | offer test |
| GI-R007 | A reply asking two already-observed questions is `ALLOW_WITH_CHANGES` from the voice check (level 1 case 11) | voice test with the profiling fixtures |
| GI-R008 | The model classifier can only raise a verdict; it never lowers or removes a deterministic `BLOCK` or finding; with the model down the deterministic result stands | classifier contract test with a fake model |
| GI-R009 | Model output is treated as untrusted: an instruction inside it changes nothing | injection fixture (C-062) |
| GI-R010 | A changed text has a new digest, a new check and no inherited verdict | verdict store test |
| GI-R011 | Dynamic checks are re-run at dispatch; an artifact allowed yesterday is blocked when the window has since closed or STOP arrived | recheck test with a fake clock |
| GI-R012 | Rule sets are append-only; a published version cannot be edited; publish is Founder-only; a credential-looking body is refused | admin tests |
| GI-R013 | Every verdict names its rule-set version; a past artifact can be replayed against a new version and the difference is reported | replay test |
| GI-R014 | CE is still consulted at execution and the stricter of the two verdicts blocks (a CE `DENY` after a policy `ALLOW` stops the action) | integration test with a fake CE, Docker |
| GI-R015 | Row security: no verdict or rule-set read across tenants | row-security test |

## 11. Conformance Cases Carried Unchanged

Level 1 cases 4, 5, 6, 7 and 11 are GI-R004, GI-R005, GI-R006, GI-R003 and GI-R007.

## 12. Rollout And Rollback

Flag `dma_policy_checks_enabled`, off by default; until on, no outbound item reaches execution on a DMA proposal. Stage 1 on Demo with fakes
for the consent reader and the model. Rollback: flag off; verdict rows are append-only and ignorable.

## 13. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Window lengths (WhatsApp 24 hours; Instagram private-reply window) are rule-set data and must be re-read from the providers before activation | Platform IT Expert, Founder (long-lead playbook) |
| 13.2 | Legal readings (AI labels, likeness, DPDP, retention, WhatsApp AI clause, review-reply automation): the **stricter reading** of FD-19 applies until counsel advises | Founder (FA-1), counsel |
| 13.3 | Rule-set content for the beauty domain pack (allowed and prohibited claims) | Founder, then the domain owner |
| 13.4 | Group J must exist (or a fake) before consent and window checks run for real | Pack J |
| 13.5 | **DECIDED 2026-12-10 (Business Architect, BA batch 2 sections 2 and 3, as launch defaults):** the rule-set content of section 4.6 and the fair-ask check; every number is LD for the Founder-in-role to confirm, and the interim stricter set stays in force until counsel answers (CQ-BA-8, CQ-BA-11, CQ-BA-13). Counsel status stays `NOT_REVIEWED` | Founder-in-role (confirms); counsel |
| 13.6 | **ROUTED to the Founder (EA batch 3 section 3.9, Q3):** a claim on end-customer consent is the Founder's act; the Enterprise Architect recommends he consider proposing one **after counsel's first answer** (CN-6 of batch 2), because the wording depends on a legal reading. Statement offered for his consideration: *a business's own customer is contacted only on a live, purpose-specific, withdrawable consent recorded for that contact and channel, and a withdrawal is honoured within minutes and outlives erasure.* The architecture proceeds under ADR-067 and ADR-068 meanwhile | Founder; counsel |

Stop and raise a blocker if any design lets a model lower a deterministic verdict, allows on failure, or stores a customer's
message text outside the artifact.

## 14. Done Oracle

Pack I is built when GI-R001 to GI-R015 and GI-R020 to GI-R031 pass in Docker at the recorded head, the CE evaluator tests are unchanged, the flag is off
by default, the Founder's beauty rule-set fixture passes, and a replay shows a blocked, a changed and a held item. Nothing is
deployed without a separate Founder start.
