# DMA Mesh: Enterprise Architect Session Record, Batch 3 (REQ-14, Executors, Vocabularies, Sources, Google, Tenancy, Lead States, Consent, Wallet, Approvals, Open Items), 2026-12-10

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-ea-batch-3-2026-12-10.md` |
| Authoring office | Chief Enterprise Architect (Office 04, INST-004), one single-pass session requested by the Founder on 2026-12-10, read and write within the limits below |
| **Model recommendation** | **A strong reasoning model for the ADR text and the cross-document reconciliation; a smaller model is enough for the mechanical pack edits of section 4.** The picker was not changed by this office; account availability and cost of any model were not verified |
| Branch | `ib/211/dma-skill-packs-batch-2`. No add, commit, checkout, stash or reset was made |
| Work Contract | WC-211 |
| Status | **PROPOSED.** ADR-069, ADR-070 and ADR-071 are PROPOSED and need the Founder's acceptance (this office cannot self-accept, C-031). Nothing here changes a ratified claim, a Class 1 document, `ROADMAP.md`, `knowledge/claims/`, a build pack, a skill pack or a work contract |
| Created | This record; ADR-069 (executors addendum to ADR-063); ADR-070 (conversation layer, REQ-14); ADR-071 (closed vocabularies: proposal kinds and stable skill ids); three rows and the count line (now 71) in `adr/ADR-INDEX.md` |
| Earlier records | [batch 2](dma-mesh-ea-batch-2-2026-12-10.md) (ADR-062 to ADR-068, the boost memo); [batch 1](dma-mesh-ea-decisions-2026-12-10.md) (REQ-12, ADR-061) |
| Read | The sequencing decision; the ADR requests; batch 2; pack O; the executors pack (sections 2 to 13); the shared gaps, every "Gaps and open decisions" table and the stops of waves 1 to 7 (skill 5's and P9's headers were read with the table; the data files under `strategy/` were not read, only what the packs quote from them); ADR-015, 026, 031, 043, 063 to 068; C-079; the register `go-no-go.html` rows named; the manifests under `src/digital-marketing-agent/contracts/`; `ArtifactBindingEvaluator.cs`; `AgentOperationModels.cs`; `lead_management.py`; `employment.py`; WC-213 and WC-217 story tables; the Platform Architect record (fetch worker, Temporal) |
| Not legal advice | Items marked **COUNSEL** state the question and a safe interim default only |
| Process note | No code or test was run; documents only. No interpreter, package manager or virtual environment was used. **Two deviations from the session rules, disclosed:** one early read-only `wc -c` through bash to size files (the instruction was no bash except `git log` and `git status`), and one web fetch of `temporal.io/pricing` to check a price premise (section 3.12). `git status` was read once |

## 2. Every Request: Outcome

| # | Request | Outcome | ADR | Owner of the next act |
|---|---|---|---|---|
| 1 | REQ-14 conversation layer | **DECIDED**: accept as an extension of ADR-043 and TB-11; the router has its own operation kind, not `SKILL_COMPLETION` | ADR-070 | Founder (accept); Chief Solution Architect (pack O, D, A) |
| 2 | Executors E1 to E5 | **DECIDED** (a to e); the pause carve-out (c) is severable and needs the Founder | ADR-069 | Founder; Platform IT Expert; Security Architect |
| 3 | Closed proposal vocabulary | **DECIDED**: 18 kinds, kind plus payload type, governance of additions | ADR-071 | Founder (accept); Chief Solution Architect |
| 4 | Skills 4 and 5; stable ids and aliases | **DECIDED**: one id for 4 and 5; 41 ids for 42 skills; alias rule | ADR-071 | Chief Solution Architect; Platform IT Expert |
| 5 | Observation sources | **DECIDED** per source (buildable now, after a named step, not buildable) | none | Platform IT Expert; Business Architect; Founder |
| 6 | Google connection | **DECIDED**: Google joins the connection interface; belongs to WC-217 story 2; `google.business_profile` stays not selectable until named steps | none (ADR-069 d8) | Platform IT Expert; Security Architect; Founder |
| 7 | Tenancy for 18 and 19 | **DECIDED** (rule); invitation, roles, roll-up reach and white-label stay undecided | none | Founder (FD-5); Enterprise Architect later |
| 8 | Lead states | **DECIDED**: contract 7.5 governs; code aligns; the two outcome names stay with defined meanings | none (ADR-068 d4) | Platform IT Expert; Chief Solution Architect |
| 9 | End-customer consent | **DECIDED** (interim rule) and **ROUTED to the Founder** (claim) | none | Founder |
| 10 | Boost wallet model | **DECIDED** (one model, contingent on FF-2) and **ROUTED to the Founder** (one confirmation) | none | Founder |
| 11 | Approvals | **DECIDED**: the stricter reading is confirmed for 2, 5, 11 and 11c | none | Chief Solution Architect |
| 12 | Fetch worker authentication; ADR-015 note | (a) **ROUTED to the Security Architect** with this office's position; (b) **DECIDED**: the note text is in 3.12, it does not block UAT, Cloud wiring and the Founder's authorization do | none | Security Architect; Founder; Platform IT Expert |

## 3. The Twelve Answers

### 3.1 REQ-14: the conversation layer

**DECISION: accept** as an extension of ADR-043 and TB-11, recorded as **ADR-070**. **The routing classification does not use `SKILL_COMPLETION`; it has its own operation kind `CONVERSATION_SERVICE`** (purposes `ROUTE` and `COMPOSE`, conversation id required, no skill block) on the same governed chain.

*Reason.* ADR-065 admits `SKILL_COMPLETION` only as "a governed action declared by the admitted skill version" and requires a `skillCompletion` block with invocation id, step number, tool request id, skill id, skill version and operation (decisions 1 and 2). The router chooses the skill and the composer writes after the skill has returned, so neither has any of those; a synthetic skill would repeat what ADR-065 rejected for a synthetic conversation id. Pack O fixes the parts (router, `OwnerMessage`, composer, linter, planner, language, continuity) and leaves decision 3 (the kind) to this office (pack O section 8; WC-213 open decisions 1 and 3). ADR-043 sections 3 and 6 are not replaced: BP still pins skills at assignment, session open still resolves them, and the crystallizer still locks an artifact before a tool. The extension to TB-11 (mesh reference, "one conversational voice") is that every message an owner reads is composed by the platform and a skill returns structure only. Customer messages are not composed here (wave 7 section 3a, WG7-5): they stay skill-authored proposals under L3 and L4, checked by group I with the same `VoiceConductLinter`, because the audience, consent and risk differ. The journey planner reads prerequisites from the **admitted manifest** (ADR-071 adds the block), not from `skills-data.js`, and treats a prerequisite as met only on a BP fact `skill_outcome_ready`; that also answers the part of WG-14 that asks how completion is read (the completion rule per skill is for the Chief Solution Architect to declare).

*What changes where (Chief Solution Architect applies).* Section 4 items 1 to 5 and 25.

*Who else must act.* Founder (accept ADR-070); Business Architect (owns the conversation layer text and rubric; the Founder publishes); AI Architect (replay set, ADR-064 section 4); Platform IT Expert (admit the kind in `ConversationInferenceOwner`, confirm or build the scrub step, which keeps the kind disabled, C-078).

### 3.2 Executors E1 to E5: the ADR-063 addendum

**DECISION: ADR-069.** One addendum covers all five. Answers:

| Question | Decision | Basis |
|---|---|---|
| (a) Sandbox allow-list beyond Instagram and Facebook (XD-3) | One `SandboxGuard.Check(family, targetKind, targetRef)` at pre-flight 5 of every executor; families `META_PUBLISH` (today's `PublishSandboxOnly` and `SandboxAccountIds`, aliased), `GOOGLE_PROFILE` (location), `EMAIL` (recipient domain or address hash), `ADS` (ad account), `PAYMENT` (payee account, test mode only), `MESSAGING` (account or number). On by default per family and environment; absent or unreadable means on; entries are opaque ids or hashes; Founder-only changes with CE evidence; the lift is per family, per relationship, per environment, after CE-2, the custody decision and a named pilot owner (FA-3); spend and payment also stay in provider test mode until the Founder starts live | Executors pack section 2 and XD-3; ADR-063 context and section 6 |
| (b) CE action type names (XD-5) | **No executor gets its own action type.** Every consequential call is `REAL_WORK_EXECUTE_STEP` with a required, closed `operation` field (the names of the pack: `gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`, `email.send`, `meta.ads.boost.create`, `.activate`, `.pause`, `meta.ads.budget.update`, `booking.hold`, `.confirm`, `.cancel`, `payment.link.create`, `instagram.comment.reply`, `facebook.comment.reply`, `meta.private_reply.send`, `instagram.dm.reply`, `facebook.messenger.reply`, `whatsapp.session.reply`, `whatsapp.template.send`). The owner acts keep `EMPLOYMENT_ACCEPT_ARTIFACT_VERSION` and `EMPLOYMENT_CONFIRM_SCOPE_BOUNDARY`. New evidence-only names: `EXECUTOR_PERMISSION_GRANT`, `EXECUTOR_PERMISSION_REVOKE`, `KILL_SWITCH_SET`, `KILL_SWITCH_CLEAR`, `SPEND_HALT_RECORDED`. CE change CE-4: deny a missing or unlisted `operation` | `ArtifactBindingEvaluator.cs` returns Allow ("Outside artifact binding scope") for any other action type, so a per-executor type would run unbound |
| (c) Pause or stop while CE is unavailable | **Yes, narrowly, and severable.** Only `meta.ads.boost.pause` at the provider and local cancellation of queued sends; only when the trigger is already latched in BP (customer Emergency Stop, Founder kill switch, a stop rule inside the approved artifact, approval expiry, revoked connection or access, spend discrepancy, the fail-safe halt itself); a discretionary owner pause is not included (she has the Emergency Stop); the pause cites the CE decision id of the approved create, can only set paused, and writes a **durable** BP journal row before the call; `SPEND_HALT_RECORDED` goes to CE on recovery in order; the provider-side cap stays the last line; one named test exception. If the Founder declines, the stricter rule stands | C-079 text (queued stop requests are recorded locally); ADR-031 (Emergency Stop local halt, recorded later with `ce_delay_ms`); executors pack 5.5 and D-ADS-3 |
| (d) One interface or one per executor (XD-1) | **One per family, over one custody component.** A swap of custody is then proved family by family, and a payment or ads credential never shares a type with a social token; a reflection test over the connections namespace proves no member returns a key, token, vault path or webhook secret | ADR-063 section 6; pack G GG-R013 |
| (e) Where booking storage lives (D-BKP-3) | **BP, inside the ADR-068 Contact Book**, per relationship, same row security, retention and erasure: `booking_holds` (one live hold per owner and slot by constraint), with an opaque payment reference. A minimal record of what was booked, not a booking product; the owner's own calendar is not integrated at launch | ADR-068 decisions 1 and 6; contract section 3 "no generic ... booking product may be invented" and `providerAdoptionStops.booking` `NOT_CONFIGURED` |

Also decided in ADR-069: effect classes are closed (`PUBLIC_POST`, `PUBLIC_RECORD_EDIT`, `PUBLIC_REPLY`, `DIRECT_MESSAGE`, `SPEND`, `MONEY_REQUEST`, `RESERVATION`); **a public reply counts** for the addendum rule (XD-4), so E1 is included; deletion, refunds, audience upload, conversion upload, Google Ads, website publish, Facebook media, events and Page fields, and hiding or liking comments are **not admitted**; no payment credential is held by WAOOAW (a stop if the only design needs one); connected reads are not executors.

*What changes where.* Section 4 items 6 to 9 and 13.

*Who else must act.* Founder (accept; decision 6 separately); CE owner (CE-4); Platform IT Expert (guard, interfaces, journal, contract tests); Security Architect (custody class for any payment credential; swap tests); Founder (Thread Catalog units before enablement).

### 3.3 The closed proposal vocabulary (`AgentProposable`)

**DECISION: ADR-071.** A proposal has a **kind** (what the platform does with it) and a **payload type** (what the skill put in it). The kinds are closed; BP refuses any other (`DMA_PROPOSAL_KIND_UNKNOWN`). Source of the current list: `OperationVocabulary.Kinds.AgentProposable` (`AgentOperationModels.cs`). The closed list, one line each:

| Kind | One line |
|---|---|
| `EVENT` | A dated happening on the calendar (existing) |
| `PLAN_NODE` | A node of the plan; carries payload types `MASTER_THEME`, `THEME_LEVEL`, `STORY` (script) (existing) |
| `CONTENT` | Copy or an asset for approval; carries `POST`, `PROFILE_FIELD_CHANGE`, `LISTING_CHANGE_DRAFT`, `HOLDING_STATEMENT`, `SITE_CHANGE_PACKAGE`, `MEDIA_BRIEF`, `SKETCH`, `PREVIEW`, `FINAL_ASSET`, `BRAND_KIT_OPTION`, `PRINT_PLAN`, `PRINT_HANDOVER`, `TEMPLATE_DRAFT` (existing) |
| `PROFILE_LABEL` | A line about the business (existing) |
| `FINDING` | An observation with evidence; carries `LISTING_AUDIT`, `PLAN_CHANGE_SUGGESTION`, `BOOST_PLAN` and `AUDIENCE_PLAN` while those are non-executable (existing) |
| `DIGEST` | The owner digest (existing) |
| `GOAL` | A goal with a baseline (existing) |
| `PREDICTION` | Expected range before acting; ledger only (ADR-068) |
| `LESSON` | What was learned after a read-back; ledger only (ADR-068) |
| `MESSAGE_REPLY` (new) | An answer to an inbound message, comment or review; customer reply; both owner acts; 24-hour class |
| `MESSAGE_OUTBOUND` (new) | First message, follow-up, reminder, review request, feedback or referral ask, reactivation, email; purpose-specific consent; never a standing rule |
| `OFFER` (new) | An offer or price structure; on approval it becomes an `approved_offers` entry (the base of `offer.terms`) |
| `CAMPAIGN_BRIEF` (new) | A brief other items follow; 72-hour class (FD-4) |
| `SPEND_PLAN` (new, **dormant**) | A boost plan or creative rotation; spend; every change a successor; dormant until the E3 flag, the Founder's acceptance of the boost memo and counsel CB-2 and CB-4 |
| `BOOKING_REQUEST` (new, **dormant**) | A slot hold and optional payment request; dormant until the E4 flag and the merchant-account decision |
| `HANDOVER` (new) | "I must not answer this": what was said and the options; mutes the thread |
| `LEAD_TRANSITION` (new) | A proposed lead state from contract 7.5; BP `LeadCaseService` validates; internal only |
| `CONTACT_FACT` (new) | A fact the contact said, with provenance; the platform writes the field |

Not kinds: theme and script (payload types of `PLAN_NODE`), listing change (a `CONTENT` draft the owner applies; a kind only with a directory executor addendum), profile-field change, crisis statement, website change, media artifacts, template draft, plan-change suggestion, audience plan.

*Who governs additions.* A **new kind**: an addendum to ADR-071 by the Enterprise Architect, the platform code in the same pull request as its consumer, the pack update by the Chief Solution Architect, and the Founder's acceptance whenever the kind is executable, spends, contacts a person, moves money or changes a public record. A **new payload type**: declared in the skill version's manifest (`proposalTypes[]`), validated by BP against the kind's schema, owned by the Chief Solution Architect and the skill owner, switched on only after the replay set passes (ADR-064 section 4).

*Reason.* The wave 7 working names (`MESSAGE_FOLLOWUP`, `MESSAGE_REMINDER`, `REVIEW_REQUEST`, `REVIEW_REPLY`, `MESSAGE_TEMPLATE`) differ by content, not by what the platform does, so they fold into `MESSAGE_REPLY` and `MESSAGE_OUTBOUND` (the consent class differs: a reply is customer-initiated, an outbound needs a purpose-specific entry). A kind is added only when the platform behaves differently: a different consumer (ledger, lead case, contact book), an executable artifact, or a different approval class. Cross-posting is two items (REQ-12 C2, C5, C6); a batch tap records one record per item.

*What changes where.* Section 4 items 3, 10, 16, 18 and 20. *Who else.* Founder; Platform IT Expert (kind registry and refusal codes).

### 3.4 Skills 4 and 5, and the stable wire ids

**DECISION: ADR-071.** **Skills 4 and 5 are one stable skill, `SOCIAL_CONTENT_CREATION_AND_PUBLISHING`**, with a required `channel` (`INSTAGRAM`, `FACEBOOK`) and `catalogueCodes: ["4","5"]`.

*Mapping rule (ADR-071 B).* (1) The stable id is the only wire id: UPPER_SNAKE, unique across the union of all manifests, the `skill_id` of the BP copy. (2) One catalogue skill, one id, except where skills share the measure family, the plan-depth entitlement, the readiness gate and the authority package and differ only by channel. (3) Catalogue codes (0, 1b, P9, ...) are labels in `catalogueCodes[]`, never on the wire, never aliases. (4) `legacyAliases` are a read-only bridge written `<scheme>/<label>`; an alias never resolves a skill; the loader refuses an unqualified numeric alias, an alias under two ids, and two ids for one catalogue code. (5) Trial recipe keys, platform ids (`WHATSAPP_BUSINESS`) and package names are other namespaces. (6) An id is not changed in place once a relationship holds it.

*Reason.* Skills 4 and 5 have the same plan depth (Starter Lite, Runner Full, Winner Full), the same measure family ("enquiries from the channel", wave 5 section 4 and 5 goal rows), one build unit in the data, one package in the content manifest (B1 and B2), the same executor family, and an id already in the code, the contract and `legacyAliases ["Skill 4","Skill 5"]` (`content-social-manifest.v1.json`). Skills 10 and 10b differ in measure (local-pack appearances against AI-answer mentions, wave 2 goal rows), in entitlement (Runner Lite against not in plan) and in readiness (no source for 10b), so they are **two ids**; the solution contract section 4 puts "Local SEO, traditional search, GEO/AEO" under one `SEARCH_DISCOVERABILITY` and needs a clarification. Skill 9 has **two** stable ids today (`MARKETING_PERFORMANCE_AND_IMPROVEMENT` in the content manifest, the descriptor, the employment manifest cadence and the experience components; `MARKETING_PERFORMANCE` in the CDE manifest and contract section 4): the wired one wins and the other becomes an alias. The CDE manifest aliases "Skill 12" (lead management), "13" (lifecycle), "15" (multi-location), "16" (creative optimisation) and "18" (crisis) **collide with the catalogue numbers** of conversion optimisation, competitive intelligence, email, lifecycle and agency; scheme-qualifying them removes the collision. Wave 3's `MULTI_LOCATION_MANAGEMENT` is dropped for the registered `MULTI_LOCATION_OPERATIONS` (it stays a trial recipe key).

**The ids to use (41 ids for 42 skills).** "Exists" means in the descriptor, `OPERATIONS`, `STABLE_SKILLS` or a manifest; "proposed" is a working name carried by the pack.

| Catalogue | Stable id | State | Legacy aliases to keep (scheme-qualified) |
|---|---|---|---|
| 0 | `CUSTOMER_PROFILING` | exists | |
| 1 | `MARKET_RESEARCH_AND_MATURITY` | exists | |
| 1b | `ACCOUNT_SETUP_AND_HEALTH` | proposed | |
| 13 | `COMPETITIVE_INTELLIGENCE` | proposed | |
| 21 | `QUARTERLY_STRATEGY_REVIEW` | proposed | |
| P9 | `PRESENCE_BUILDER` | proposed | |
| P10 | `PRESENCE_REPAIR` | proposed | |
| 9 | `MARKETING_PERFORMANCE_AND_IMPROVEMENT` | exists (content manifest, descriptor) | `content-v1/Skill 9`, `cde-v1/Skill 9`, `cde-v1/MARKETING_PERFORMANCE` (the CDE id retires to an alias; spend and outcome reporting arrives as a major version) |
| P1 | `REVENUE_ATTRIBUTION` | proposed | |
| 12 | `CONVERSION_OPTIMISATION` | proposed | |
| 10 | `SEARCH_DISCOVERABILITY` | exists (CDE manifest) | `cde-v1/Skill 10` |
| 10b | `GENERATIVE_ENGINE_OPTIMISATION` | proposed (new; split out of the contract's one id) | |
| 20 | `CRISIS_COMMUNICATIONS` | exists (CDE manifest, package E) | `cde-v1/Skill 18` |
| P4 | `LISTINGS_AND_CITATIONS` | proposed | |
| TH | `CAMPAIGN_THEME_ENGINE` | proposed | |
| SP | `SCREENPLAY_AND_NARRATION` | proposed | |
| OFR | `OFFER_AND_PRICING_ADVISOR` | proposed | |
| 18 | `AGENCY_OPERATIONS` | proposed (also a trial recipe key, a different namespace) | |
| 19 | `MULTI_LOCATION_OPERATIONS` | exists (CDE manifest) | `cde-v1/Skill 15` |
| 2 | `CONTENT_STRATEGY_AND_CALENDAR` | exists | `content-v1/Skill 2` |
| 6 | `GOOGLE_BUSINESS_PROFILE` | proposed | |
| 15 | `EMAIL_MARKETING` | proposed | |
| B | `FEEDBACK_AND_REFERRAL` | proposed | |
| P8 | `BOOKING_PAYMENT_AND_CATALOGUE` | proposed | |
| CMP | `CAMPAIGN_MANAGER` | proposed | |
| AVL | `AVAILABILITY_AND_TRAVEL_PLANNER` | proposed | |
| 4, 5 | `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` | exists | `content-v1/Skill 4`, `content-v1/Skill 5` |
| P7 | `WEBSITE_DEVELOPMENT` | proposed | |
| 11 | `PAID_MEDIA_MANAGEMENT` | exists (CDE manifest, package C) | `cde-v1/Skill 11` |
| 11b | `FIRST_PARTY_AUDIENCE_ACTIVATION` | exists (CDE manifest, C sub-gate) | |
| 11c | `ADVANCED_CREATIVE_OPTIMIZATION` | exists (CDE manifest, package E) | `cde-v1/Skill 16` |
| 8 | `VISUAL_AND_VIDEO_CONTENT` | exists (content manifest) | `content-v1/Skill 8` |
| P6 | `CREATOR_UGC_AND_REFERRAL` | proposed | |
| SB | `STORYBOARD_AND_PREVIEW` | proposed | |
| BR | `BRAND_IDENTITY_KIT` | proposed | |
| PR | `PRINT_AND_OFFLINE_COLLATERAL` | proposed | |
| 7 | `WHATSAPP_BUSINESS_ENGAGEMENT` | proposed (not the platform id `WHATSAPP_BUSINESS`) | |
| 7b | `LEAD_MANAGEMENT` | exists (CDE manifest, package C) | `cde-v1/Skill 12` |
| 16 | `CUSTOMER_LIFECYCLE` | exists (CDE manifest, package D) | `cde-v1/Skill 13` |
| P5 | `REPUTATION_AND_RESPONSE` | exists (CDE manifest, package D) | `cde-v1/Legacy Skill 14 Reputation` |
| LDS | `LOCAL_LEAD_SOURCES` | proposed | |

Not in the catalogue and not part of the 41: `INSTITUTIONAL_MARKETING` (WAOOAW's own marketing under its own relationship) and `ADVANCED_MULTI_CLIENT_INTELLIGENCE` (see finding F-1).

*What changes where.* Section 4 items 15, 16, 17, 18, 19, 20, 21, 22. *Who else.* Chief Solution Architect (spec); Platform IT Expert (manifest loader checks and edits); Founder (package gates unchanged).

### 3.5 Observation sources

**DECISION per source.** Status words: **now** = buildable on the first build; **after** = buildable after the named step; **no** = not buildable. Base facts: pack C section 4 and 14, register rows GP1, GB5, GB7, GB8, executors pack facts, wave 2 D3 and D4, wave 1 WG-6. The "process" column says whether a technology-choice ADR unlocks it.

| Source | Status | Reason and conditions | Unlocking process |
|---|---|---|---|
| Competitor read through `google.place_public` against a place the owner names | **now**, with conditions | The register grades Places lookups GO with an API key and no customer consent (GP1). The 30-day limit and the no-comparison rule of GB5 concern the **owner's own Business Profile data**, and a competitor is not a WAOOAW customer. Conditions: the owner names or confirms each place (G13-5); the count per plan is the Business Architect's (G13-4); stored against the requesting relationship only, never shown to another customer (pack C section 6, FD-22); 30 days with the `google_derived` tag; never aggregated across customers; the platform supplies the permission as a source-policy target class, not a payload flag typed by a skill; a one-time terms check by the Platform IT Expert for a named third-party place, with `terms_blocked` if it fails (the register records no competitor-specific term) | None. A process step: terms check; Thread Catalog unit exists (`observation.read.google_place`) |
| Competitor read through `site.audit` against a site the owner names | **after** the fetch worker (I-4) and its qualification; fixtures before | Public URL, robots honoured, facts only (speed, mobile, pages, contact path), no page text kept beyond facts, one request per host per second (Platform Architect 4.1); the no-copy guard stays with the claims check (G13-3); same ownership and retention conditions | I-4 in its own Work Contract; the authentication decision of 3.12. No ADR |
| Search Console and web analytics | **after** named steps | Official APIs through the owner's own connection (contract section 3 already says "adopt official Search Console/Business Profile/analytics APIs"). Steps: Google joins the connection interface with a scope group each (3.6); Google OAuth verification for those scopes (4 to 6 weeks, GB7; whether they are sensitive is UNVERIFIED); a connected-read source row and a Thread Catalog unit; a terms check of storage periods for these two APIs (the register's 30-day limit is recorded for Business Profile and Places only: UNVERIFIED); the owner must have a property. Until then the owner may give figures as `OWNER_SAID` (answers G10-3: allowed, labelled, never `INDEPENDENT`) | Connection story (3.6); no ADR |
| AI-answer sampling | **no** | No agreed fair and cheap method, no assistant list, no source (G10B-1); consumer chat interfaces are not scraped | Platform IT Expert and Business Architect run a bounded evidence study (candidate official assistant APIs, whether grounded answers match what customers see, terms on automated querying, cost per probe, a sampling method); then this office writes a **technology-choice ADR**; the Founder sets terms and registers the unit |
| `search.local_results` | **no** | No provider chosen; the contract says a paid SEO data provider is a separate adopt or ADR decision (section 3); pack C 14.2 | Vendor evaluation (terms on search results, coverage of Indian localities, price per call) by the Platform IT Expert and Business Architect, then a **technology-choice ADR**. An official, narrower substitute can be evaluated first: Places text search through the API the platform already uses, as a new source `google.place_search` labelled "place search order, not the local pack" (whether its order is useful is UNVERIFIED); that is **after** a pack C row, a unit and a terms check |
| Directories: Justdial, IndiaMART, Sulekha | **no** | No verified API (G-P4-1, G-LDS-1); no scraping; any contact to a directory lead needs the end-customer transport decision (ADR-068 decision 3) | Business Architect: per-directory terms and intake route; then a **technology-choice ADR** for the intake route (an owner-forwarded email, a partner API or manual entry). LDS and P4 stay on the fake channel and synthetic data meanwhile |
| Meta page insights (`meta.page_insights`) | **after** | Owner-connected read in BP. Steps: the scope-extension step (WC-213 story 2); the tester app now and App Review submission 1 (publish and insights) for other owners (wave 5 WG5-6); a Thread Catalog unit; Business Verification is recorded as done (executors pack fact 3) | No ADR |
| `facebook.page_public`, `instagram.public_profile` | **no** | No official no-login read is verified (pack C U2); no scraping behind or around a login | Platform IT Expert verifies a permitted official route (pack C 14.1). The one official route found is Instagram Business Discovery through the owner's connected professional account with a reviewed `instagram_manage_insights` (pack C U2): a different source (`instagram.business_discovery`), **after** the Meta scope step and review. No ADR unless a vendor is proposed |

*What changes where.* Section 4 items 11, 14, 15. *Who else.* Platform IT Expert; Business Architect; Founder (units, terms).

### 3.6 The Google connection

**DECISION: Google joins the connection interface.** It is one connector family `GOOGLE` with **separate scope groups** (Business Profile, Search Console, analytics), each consented on Google's own screen and never silently; token custody is the Key Vault arrangement behind the family interface (ADR-063 section 6, ADR-069 decision 4), with no member that returns a token; `invalid_grant` gives `NEEDS_REPAIR` (register GB8). **The path built is per-customer OAuth** (answers D-GBP-1): GB8 is GO; the manager-invitation route (GB3) is unverified and a client who invites a personal account may block it. Connection facts (pack H) gain: the scope groups granted; **review status per scope group** (`NOT_SUBMITTED`, `IN_REVIEW`, `VERIFIED`, `TESTING_ONLY`, because testing-mode tokens expire in 7 days and an unverified app is capped at 100 users, GB7); **API access** for Business Profile (`QUOTA_0`, `APPROVED`, GB2); and a location reference per Google location (the `SandboxGuard` target kind `GBP_LOCATION` needs it, and skill 19 needs it).

**Status of `google.business_profile`:** not selectable now, as pack C section 4 says. It becomes buildable **after**: the connection built; OAuth verification; Business Profile API Basic access on a pilot profile that is verified and 60 days or older (14-day review, GB2); the Thread Catalog unit; and the custody decision below. It is then an owner-connected read run in BP (ADR-069 decision 8), tagged `google_derived`, kept at most 30 days.

**Custody trigger.** ADR-063 section 6 says the keep-or-exit decision on Key Vault custody comes to the Founder "on a second connector family". Google Business Profile is that second family (YouTube is read-only and exists). The decision therefore comes **before any live Google token**, not only before the sandbox lift; this office with the Security Architect brings it.

**Work Contract story: WC-217 story 2** ("Google Business Profile executor"). That story lists "the owner's Google connection and Google verification (Founder)" as a need but **no story builds the connection** (finding F-3), so the connection (OAuth flow, scope-map rows, family interface, token custody, readiness facts) becomes the first part of story 2. WC-213 story 2 is the precondition only in one respect: its scope map and readiness machinery must be provider-neutral data so that Google rows are data, with no live Google token in step 2. Reason for WC-217 and not WC-213: the first need for Google writes is E1 at step 5, a second connector family should not carry live tokens before its custody decision, and the verification clock (4 to 6 weeks) is best started when the connection is demonstrable on Demo (the register says to start a sensitive scope's review when its feature is production-ready, GB7).

*What changes where.* Section 4 items 8, 24, 25 and 6. *Who else.* Platform IT Expert; Security Architect (custody decision); Founder (Google Cloud project, OAuth verification, pilot profile); counsel (CQ-GBP-1 to CQ-GBP-3).

### 3.7 Tenancy for skills 18 (agency) and 19 (multi-location)

**DECISION (rule).** **One relationship per business, never one per location.** Skill 19: an owner of several locations is **one relationship**; a location is a versioned reference inside it (contract section 3, "no tenant or employment per location unless separately decided"; section 8.3; ADR-057 says several playgrounds per customer would be a design flaw). Skill 18: **each client business is its own relationship** (own workspace, contact book, ledger, consent, kill switch and Emergency Stop); the agency is a **principal that holds membership grants in several relationships**, not the owner of their data and not a relationship that contains clients. **An agency therefore owns no relationship's data but may hold grants in several.** A portfolio view is a **Business Platform composed view**, built by an explicit per-relationship loop under the principal's grants and showing counts, coverage and status only (no contact data, no content, ADR-068 decision 8 allows a loop that names each relationship); **no skill receives another relationship's data**, so skill 18 works on the agency's own operating relationship plus BP-supplied facts about its own work.

*Reason.* Putting clients under the agency's relationship would place many businesses' customers in one Contact Book with no sub-scope (a location has `LocationBinding`; a client has none, wave 3 D-18-1) and breaks C-034, ADR-068 decisions 1 and 8, pack B and L B5 (`scope_denied`) and FD-22. Franchise (locations with different owners) is the same case as an agency: separate relationships.

**Stays undecided.** How an agency is invited, what its staff may do, and whether one named delegate (FD-5) is enough (Founder; D-18-2); white-label and reseller terms (C-075 is named in the ADR-026 amendment and the agent spec; this office did not read C-075 for this record) and agency pricing (D-18-4); who holds the employment contract when an agency hires for a client; the definition of "portfolio delivery score" (Business Architect, D-18-5); whether any DMA skill may ever receive a summary derived from another relationship (not at launch); brand-level approval across franchisees (D-19-2); per-location approver, per-location hold and a platform source for `stopped_locations` (D-19-3: the Emergency Stop stays per relationship); per-location budget (D-19-4); the account mode values (D-19-5). These wait for ADR-057 to be accepted, then an addendum to it carries the principal and grant model.

*What changes where.* Section 4 items 16, 21; a new `context.read` kind `locations` is accepted in principle (pack B and L addendum by the Chief Solution Architect, an ADR-062 addendum for the closed argument schema). *Who else.* Founder (FD-5); Chief Solution Architect; Business Architect.

### 3.8 Lead states: code against contract

**DECISION: the contract governs; the code aligns.** Section 7.5 of the accepted solution contract defines the machine; ADR-068 decision 4 and pack J GJ-R001 already say so. Verified: the contract lists 27 names; `LeadState` in `lead_management.py` has 22. The coded enum uses `UNKNOWN_OUTCOME` and not `OUTCOME_UNKNOWN`; the contract uses both.

| Item | Ruling | Who aligns |
|---|---|---|
| Six missing states (`ACKNOWLEDGEMENT_PENDING`, `ESCALATED`, `EXPIRED`, `NURTURE_PENDING`, `FAILED`, `OUTCOME_UNKNOWN`) | Add to the code | Platform IT Expert, first task of pack J |
| `EXISTING_CUSTOMER` (code only) | Remove from `LeadState`; it is a fact of the contact (an existing customer), not a stage of an enquiry. If the Business Architect wants it as a state, the contract is amended first | Platform IT Expert; Business Architect |
| Transitions the code allows and the contract does not (`CAPTURED` to `ACKNOWLEDGED` directly; `QUALIFIED` to `BOOKING_PENDING` and `NURTURING`) | Remove; an unlisted transition is illegal | Platform IT Expert |
| `OUTCOME_UNKNOWN` against `UNKNOWN_OUTCOME` | **Keep both and define them; do not merge.** `OUTCOME_UNKNOWN` is operational: what the routing or booking step did cannot be proven (the same word as the platform effect state; reconcile, never retry blind). `UNKNOWN_OUTCOME` is commercial: the enquiry ended and nobody knows whether it was won (missing conversion stays unknown, contract 7.5). A paragraph is added to section 7.5 | Chief Solution Architect (contract text) |
| Takeover class `UNSUPPORTED` against "unsupported-domain" | Machine value `UNSUPPORTED_DOMAIN`, following the rule that the other classes already follow (upper-snake of the contract words) | Platform IT Expert |
| States with no exit in the contract (`ESCALATED`, `EXPIRED`, `FAILED`, `HUMAN_TAKEOVER`, `NEEDS_INPUT`, `UNQUALIFIED`, `OUTCOME_UNKNOWN`) | Until the contract lists exits the code allows none. **Recommended exits for the contract owner and the Business Architect to confirm, not decided here:** `NEEDS_INPUT` to `QUALIFICATION_PENDING`, `UNQUALIFIED` or `EXPIRED`; `HUMAN_TAKEOVER` to `ROUTED`, `BOOKING_PENDING`, `HANDED_OFF`, `WON`, `LOST`, `NO_RESPONSE` or `SUPPRESSED`; `ESCALATED` to `HUMAN_TAKEOVER` or `EXPIRED`; `FAILED` to `ROUTING_PENDING` (owner-approved retry) or `HUMAN_TAKEOVER`; `OUTCOME_UNKNOWN` to `ROUTED`, `BOOKED` or `FAILED` after reconciliation; `UNQUALIFIED` to `NURTURE_PENDING`, `LOST` or `SUPPRESSED` | Chief Solution Architect (contract amendment); Business Architect |

*What changes where.* Section 4 items 9, 20, 21, 23. *Who else.* Founder only if the contract amendment needs his acceptance under his own rule for accepted contracts.

### 3.9 End-customer consent

**DECISION and ROUTE.** ADR-057 is the single-workspace ADR, PROPOSED, and is not a consent record; wave 7 WG7-3 already corrects the brief that named it. No ratified claim governs a business's own customers' consent or its withdrawal (batch 2 finding F-9; ADR-067 context). **Recommendation: both paths, in order.** (1) The architecture proceeds under **ADR-067 and ADR-068** (PROPOSED), which rest on C-063, C-048, C-049 and FD-19; no further ADR is needed for the skill packs. (2) A **claim** is the Founder's act. This office recommends the Founder consider proposing one **after counsel's first answer** (CN-6 of batch 2), because the wording (valid consent, STOP, withdrawal timing, retention for a business's own customers) depends on a legal reading. A one-sentence statement for the Founder's consideration: *a business's own customer is contacted only on a live, purpose-specific, withdrawable consent recorded for that contact and channel, and a withdrawal is honoured within minutes and outlives erasure.*

**The interim rule the skill packs may rely on** (cite as "interim rule, ADR-067 and ADR-068, PROPOSED; FD-19", never as law and never as ADR-057):

1. No customer message without a **live consent entry** for that contact, channel and purpose, rechecked at dispatch.
2. A customer-initiated chat gives consent to **replying to that enquiry only**, not marketing.
3. **STOP** revokes all marketing for the contact within minutes and survives erasure as a keyed hash.
4. An imported list, or the owner's possession of a list, or her declaration, is **not consent**; no contact from it is sendable.
5. No automatic send; both owner acts; review and comment replies are proposals the owner approves (FD-19).
6. Every consent-dependent rule carries `counsel_status NOT_REVIEWED` and the stricter default.
7. The first reply says it is an assistant, with a way to reach the owner (ADR-067 decision 9).
8. No use of a customer's own content, face, voice or words (skill P6, wave 6 GP6-2 and WV6-5) without a platform-supplied, written, revocable consent reference; no such store exists before group J, so the default is no use.

*What changes where.* Section 4 items 12 and 20. *Who else.* Founder (the claim); counsel; Business Architect (rule-set wording).

### 3.10 The boost wallet model

**DECISION: one model, contingent on the Founder's acceptance of the batch 2 reading (FF-2); one confirmation is routed.**

The records, read exactly. ADR-026 (Accepted) builds a customer-funded Ad Spend Wallet, Invoice 2 and a 10% fee. C-056 (RATIFIED) applies to an intermediary that pays platforms **and** bills the customer, and its six duties follow. The register (2026-12-09) grades the customer-funded wallet and Invoice 2 NO for the "customer pays nothing" promise and says "retire the customer-funded wallet and Invoice 2; included boost budget as a package cost line; amend spec section 5 and ADR-026 after Founder decision (W5)" (rows A4 and E; the heading of its first card says "replace only the customer-funded wallet"), and notes that top-ups were parked by the 2026-11-24 pricing pivot. FD-2 (2026-12-10) keeps the wallet for a top-up the owner chooses. My batch 2 memo runs the included boost through the customer's wallet as a WAOOAW-funded `GRANT_INCLUDED` entry (duty 1) while its counsel row CB-5 says "no wallet is opened in the pilot". ADR-066 decision 8 says ad spend is the Ad Spend Wallet.

**The model.**

1. The customer's Ad Spend Wallet **record** (`ad_spend_wallets`, `ad_spend_ledger`, bucket `ad_spend`) stays as the C-056 segregation instrument: every unit of ad spend is traceable to one customer's wallet.
2. The included boost is **typed WAOOAW-funded grant entries** (`GRANT_INCLUDED`: no cash value, not refundable, not transferable, lapses at period end), spent first, with no fee and no invoice. Real-time visibility and read access follow batch 2 section 4.3.
3. The **customer-funded top-up, Invoice 2 and the 10% fee are dormant**: not offered, not opened, not enabled, until the Founder decides after the chartered accountant's and counsel's advice (W5, CB-5). ADR-026 sections 2 to 4 stay accepted text and are amended then.
4. Until then the wallet record holds **no customer money**, which meets the register's concern (holding customer money and onward payment) and keeps C-056 duty 1 literally true.
5. The register's "retire the wallet" is read as "retire the **customer-funded** wallet and Invoice 2", which is compatible with 2 and 3 and is its own heading's wording.
6. A credit top-up never funds ad spend, and ad spend never buys units (ADR-066 decision 8) in every case.

**The apparent conflict inside batch 2** (duty 1 against CB-5) is a wording error of mine: CB-5 meant "no customer-funded balance is opened", not "no ledger". The record is not edited here; the correction is owed (section 4, item 29).

**Question for the Founder (one):** confirm that the customer-funded top-up, Invoice 2 and the 10% fee stay **dormant** (neither retired nor offered) until the accountant's and counsel's advice, with the included boost run as grant entries in the customer's wallet record. If the Founder prefers to retire the top-up outright, ADR-026 sections 2 to 4 are superseded by an amendment and the model above still stands for the grant.

*What changes where.* Section 4 items 6, 13, 26, 29. *Who else.* Founder; counsel and the chartered accountant (CB-1 to CB-6); Business Architect (`GRANT_INCLUDED`, `boost.included_spend`).

### 3.11 Approvals: skills 2, 5 and 11c

**DECISION: the stricter reading is confirmed.** (a) **Skill 2 "Winner: exception-only approval"** cannot be built at launch: FD-3 and REQ-10 defer it, and batch 2 section 3 lists the six things CE would need (S1 to S6). Skill 2 proposes the calendar (a 72-hour plan approval, advisory, FD-4); **each post is its own item with both owner acts**, confirmed one at a time or in a batch tap from the digest that records one `APPROVAL` and one `SCOPE_CONFIRMATION` per item (REQ-12 C6). (b) **Skill 11c "wins automatically"** cannot be built: a rotation or any budget or creative change is a successor version with new owner acts and is never eligible for a standing rule (FD-3; executors pack GX-ADS-R002 and R010; wave 5 G11C-2; contract 9.2). (c) **Skill 5 "cross-posting uses one approval"** is read as one **tap**, not one record: an artifact binds one platform, account and time (REQ-12 C2 and C5), so a cross-post is two items and two pairs of records (wave 5 G5-5).

**A conflict closed.** Wave 5 G11-10 says "every pause or budget change is its own approval"; the executors pack 5.5 lets a pause run when a stop rule holds. Reading: **a pause caused by a stop rule that the owner approved inside the artifact, by the kill switch, an Emergency Stop or expiry is the execution of the approved artifact, not a new approval**; a **discretionary** pause or any budget change proposed by a skill is its own approval and a successor.

*What changes where.* Section 4 items 17, 18, 30. *Who else.* Chief Solution Architect; Enterprise Architect (the data file, section 4 item 30).

### 3.12 Still open from earlier

**(a) The fetch worker authentication: ROUTED to the Security Architect, with this office's position.** The problem: Platform Architect 2.3 proposes a PR-signed asymmetric service JWT over a one-way private endpoint, because ADR-049 requires mutual TLS on protected routes and a server certificate's private key would be a secret in a worker that must hold none (pack C U3; CR-44). **This office's position:** (1) before accepting a deviation, **verify a cheaper route**: whether Container Apps ingress can require a client certificate presented by PR, validated by the worker against a public trust anchor held as configuration, with the platform-managed server certificate terminating TLS (this office believes the ingress has a client-certificate mode but did **not verify** it; the Platform IT Expert and Security Architect check before the infrastructure Work Contract starts); if it works, the worker needs no secret and ADR-049 is met with mutual TLS plus the JWT, and the deviation disappears. (2) If it does not, **accept JWT-only as a bounded exception for the safe-fetch worker only**, on conditions: the Security Architect accepts in writing; the one-way private endpoint, no DNS link, no identity and no secret are proven by the negative tests of Platform Architect 2.5 by an independent tester before any live fetch; the JWT carries audience, environment, tenant and relationship scope, URL digest, `jti` and a lifetime of at most 60 seconds; the in-memory `jti` set per replica is accepted as weak across replicas and restarts, the harm bounded by the URL-digest binding and the lifetime; the exception is recorded as an addendum to ADR-049 (to be written after the Security Architect's view; no number is reserved). Nothing blocks stage 1 (fixtures); only the live fetch waits.

**(b) The ADR-015 amendment note: DECIDED; does not block UAT by itself.** The note is this office's to make (WC219-R044; Platform Architect P2 and P3). It is not applied here because this session may not edit ADR-015; the text is below and is owed. **UAT is blocked by two other things**: the Cloud wiring is absent from Terraform (Platform Architect P1: namespaces, address and client certificate; `TEMPORAL_CLOUD_*` exist in PR code only; item I-8, WC219-R044), and the Founder's account, namespace and spend authorization. The scheduler is a Demo-only build until then (pack K U1).

*Text of the amendment note (proposed, to be appended to ADR-015 by this office):* **Amendment 1 (2026-12-10).** (1) Environment names: read "dev and QA" as "Demo and local Docker". The environments are Demo, UAT and Production; Demo runs self-hosted Temporal (`ca-demo-temporal`); UAT and Production use Temporal Cloud namespaces `waooaw-uat` and `waooaw-prod`. (2) Cost premise: "about $25 per namespace per month" is not what Temporal's own pricing page shows. Read on 2026-12-10 (`temporal.io/pricing`): the self-signup plan is "from $0 a month" with no base fee, billed on Actions and Storage, support at 10 percent of usage and a 99.9 percent SLA with 99.99 percent options; a Business plan starts at $500 a month. The secondary-source figure of a $100 minimum (pack K U4; Platform Architect P3) was **not** confirmed on the primary page. The premise becomes: usage-based; the Platform Architect recomputes UAT and Production from expected Actions (scheduler timers and signals included) and the Founder accepts the figure before the first namespace is created; whether a minimum applies at sign-up is unverified. (3) The 99.99 percent SLA statement applies to the HA option; the standard plan states 99.9 percent. (4) Consequences added: the wiring is not in Terraform; client certificate and key are Key Vault secrets with expiry tracked in the secret catalog; namespace retention is set in the console (ADR-027 O-03); slip evidence lives in the PR and BP databases and the timeline, never only in Temporal history. (5) The decision (self-hosted in Demo, Cloud in UAT and Production) is unchanged.

*What changes where.* Section 4 items 11, 27, 28. *Who else.* Security Architect (INST-007); Platform IT Expert (qualification, wiring); Founder (account, spend, premise).

## 4. Changes Required To Packs, Contracts And Code (Not Made)

For the Chief Solution Architect unless another owner is named. Format: file, section, change. **30 items; items 28 to 30 are owed by this office.**

| # | File | Section | Change |
|---|---|---|---|
| 1 | `dma-group-o-conversation-layer-build-pack.md` | 1, 3, 6, 8 (decisions 1 and 3) | Cite ADR-070; close decisions 1 and 3 (own kind `CONVERSATION_SERVICE`, purposes `ROUTE` and `COMPOSE`); add rows for the planner reading manifest `prerequisites` and the `skill_outcome_ready` fact; state that customer messages are not composed here (WG7-5) |
| 2 | `dma-group-d-inference-build-pack.md` | 4 (D1 to D3), 13 | Admit the third kind; same layers and chain as ADR-065; disabled until the scrub is confirmed; requirement rows for the kind |
| 3 | `dma-group-a-skill-invocation-build-pack.md` and `schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json` | result schema; manifest block | `OwnerMessage` object in the result; refuse free owner prose; skill block gains `catalogueCodes`, `prerequisites`, `proposalTypes[]`, scheme-qualified `legacyAliases` |
| 4 | `dma-platform-mesh-reference.md` | TB-11 and pointers | Reword TB-11 per ADR-070 decision 1; pointers to ADR-069, 070, 071 |
| 5 | `dma-platform-mesh-adr-requests.md` | section 3 status line | REQ-14 answered by ADR-070; point to this record |
| 6 | `dma-executors-pack.md` | 1, 2, 5.5, 10, 3.12, 4.12, 5.12, 6.2, 6.12 | Cite ADR-069; close XD-1, XD-3, XD-4, XD-5, D-ADS-1 (3.10), D-ADS-3 (ADR-069 decision 6), D-BKP-3, D-GBP-1 (3.6); add the `operation` names, effect class per operation and `SandboxGuard`; pause row per decision 6 and 3.11 |
| 7 | `dma-group-g-executors-build-pack.md` | GG-R011, GG-R018, GG-R020, section 2 | `SandboxGuard` generalisation; `operation` field and the CE-4 test; family interfaces; the named pause exception to the contract test |
| 8 | `dma-group-h-connections-build-pack.md` | 3 (custody), scope map, readiness | Add the `GOOGLE` family with three scope groups; `reviewStatus` and `apiAccess` facts; location reference per Google location; custody class per family; no live token before the custody decision |
| 9 | `dma-group-j-inbox-contact-build-pack.md` | 3, tables | `booking_holds` in the Contact Book; thread mapping for **every** contract 7.5 state; routes for `HANDOVER`, `LEAD_TRANSITION`, `CONTACT_FACT` |
| 10 | `dma-group-f-approvals-build-pack.md` | 4.1, 12 | Artifact types and approval classes per the ADR-071 kinds; a cross-post is two items; a batch tap records one record per item; 24-hour class for `OFFER` and email until the Founder names a window |
| 11 | `dma-group-c-observation-build-pack.md` | 1a U3, 4, 14.1, 14.2 | Source status per 3.5; the competitor-read rule; the optional `google.place_search` row; connected reads run in BP (ADR-069 decision 8); U3 marked pending the Security Architect |
| 12 | `dma-group-i-consent-policy-build-pack.md` | consent rule sets, citations | State the interim consent rule of 3.9 as the cited text; per-action-type opt-in check for Google (`ACTION_OPT_IN_MISSING`); note that no claim names end-customer consent |
| 13 | `dma-group-m-credit-guard-build-pack.md` | 4.1, GM-R022 | Unit notes for the Founder to register (`email.message`, Google connected reads); `GRANT_INCLUDED` entries in `ad_spend_ledger` per 3.10; no customer-funded entry enabled |
| 14 | `dma-skills-wave-1-pack.md` | G13-1, WG-6 | Competitor reads allowed per 3.5; the permission is a source-policy target class |
| 15 | `dma-skills-wave-2-pack.md` | D3 to D6, 3b, G10-1 to G10B-1, wire id rows | Ids per 3.4 (9, 10b, P1, 20); source statuses per 3.5; interim owner-supplied Search Console figures as `OWNER_SAID` |
| 16 | `dma-skills-wave-3-pack.md` | WG3-3, section 2, D-18-x, D-19-x | `OFFER` kind; `MULTI_LOCATION_OPERATIONS`; the tenancy rule of 3.7 and what stays undecided; the `locations` context kind |
| 17 | `dma-skills-wave-4-pack.md` | WG4-1, WG4-11, G2-7, G6-1, G6-2, section 2 | Executor packs E1, E2, E4 now exist; approval reading of 3.11; Google connection per 3.6; ids |
| 18 | `dma-skills-wave-5-pack.md` | G4-1, G5-5, G11-10, G11C-2, WG5-5, WG5-9, SH5-5 | One id with `channel`; confirm the stricter cross-post reading; the pause rule of 3.11; `SPEND_PLAN` replaces `FINDING` when enabled; ids |
| 19 | `dma-skills-wave-6-pack.md` | G8-1, WG6-7 | Id and alias; artifact kinds as `CONTENT` payload types |
| 20 | `dma-skills-wave-7-pack.md` | WG7-3, WG7-4, WG7-5, WG7-6, WG7-11, G7b-1 | Consent interim rule and the right citation; kinds folded into ADR-071; customer composer not built; lead states per 3.8; ids and aliases |
| 21 | `dma-demand-search-lifecycle-and-advanced-solution-contract.md` | 3 (booking row), 4, 7.5 | Booking reading of ADR-069 decision 7; split `SEARCH_DISCOVERABILITY` and add `GENERATIVE_ENGINE_OPTIMISATION`; `MARKETING_PERFORMANCE` to an alias; define the two outcome names; confirm the exits of 3.8; `UNSUPPORTED_DOMAIN`; mark `ADVANCED_MULTI_CLIENT_INTELLIGENCE` not admitted (F-1) |
| 22 | `src/digital-marketing-agent/contracts/cde/cde-manifest.v1.json`, `content-social-manifest.v1.json` | `skills[]` | Scheme-qualified aliases; one id for skill 9; a new id for 10b; `catalogueCodes`. Platform IT Expert applies after the Chief Solution Architect specifies |
| 23 | `src/digital-marketing-agent/digital_marketing/lead_management.py` | `LeadState`, transitions, takeover class | Align to contract 7.5 as 3.8 rules. Platform IT Expert, first task of pack J |
| 24 | `work-contracts/WC-217-publishing-hands-and-skills.md` | story 2 | Add the Google connection as the first part of story 2; start of Google verification when it is demonstrable on Demo |
| 25 | `work-contracts/WC-213-owner-memory-and-loop.md` | stories 2 and 6 | Provider-neutral scope map and readiness data; router per ADR-070 |
| 26 | `dma-mesh-decision-record.md` | FD-2, FD-3, FD-4 | Record the one model of 3.10 once the Founder answers; windows for offers and email; the pause carve-out when decided |
| 27 | `dma-mesh-platform-architect-2026-12-10.md` | 2.3, P3, 1.9 | Point 2.3 to the position of 3.12(a); correct P3 against the primary pricing page (3.12(b)) |
| 28 | `adr/ADR-015-temporal-deployment-strategy.md` | amendment note | **Owed by this office:** append the text of 3.12(b) |
| 29 | `dma-mesh-ea-batch-2-2026-12-10.md` | 4.5 CB-5 | **Owed by this office:** correct "no wallet is opened" to "no customer-funded balance is opened" |
| 30 | `strategy/dma-brainstorm/skills-data.js` | notes for skills 2, 5, 11, 11c | **Owed by this office (data):** mark "exception-only approval" and "wins automatically" as future, not launch behaviour; "same approval" as one tap |

## 5. Questions Routed To The Founder

| # | Question |
|---|---|
| Q1 | Accept, amend or reject ADR-069 (decision 6, the safe-direction pause while CE is unavailable, separately), ADR-070 and ADR-071, each on its own. |
| Q2 | Confirm that the customer-funded top-up, Invoice 2 and the 10% fee stay dormant until the accountant's and counsel's advice, with the included boost as grant entries in the customer's wallet record (3.10, with FF-2 of batch 2). |
| Q3 | Consider proposing a claim on end-customer consent after counsel's first answer (3.9). |
| Q4 | Name the approval window for an offer and for an email send; this office proposes the 24-hour class until you do (FD-4). |
| Q5 | Say whether one named delegate (FD-5) is enough for an agency's staff, or keep skill 18 out of the launch (3.7). |
| Q6 | Authorize the Google Cloud project and the OAuth verification to start when the Google connection is demonstrable on Demo, and the custody keep-or-exit decision before any live Google token (3.6). |
| Q7 | Authorize the Temporal Cloud account and namespaces and accept the usage-based premise before UAT (3.12(b)). |

## 6. Other Findings

| # | Finding | Action |
|---|---|---|
| F-1 | Contract section 4 lists `ADVANCED_MULTI_CLIENT_INTELLIGENCE` (package E, "thresholded, privacy-preserving aggregate learning"). ADR-068 decision 8 forbids cross-customer pooling "not even anonymised or aggregated" (FD-22). The package is default-off and not in the 42 skills | ADR-068 prevails; the skill is not admitted; the Chief Solution Architect marks the contract row (item 21); any reconsideration is a Founder decision |
| F-2 | `ArtifactBindingEvaluator` returns Allow for any action type it does not know, so an unknown action type is unbound | ADR-069 decision 2 and CE-4 |
| F-3 | WC-217 story 2 needs "the owner's Google connection" and no story builds it | 3.6, item 24 |
| F-4 | The contract says no booking product may be invented; ADR-068 and ADR-069 store a minimal booking record | Reading recorded in ADR-069 decision 7; item 21 |
| F-5 | The Platform Architect's price finding for Temporal Cloud (a $100 minimum) came from secondary pages; the primary page read on 2026-12-10 shows a self-signup plan with no base fee | 3.12(b) |
| F-6 | Owner-reported counts (wave 1 WG-8, wave 2 G9-1, wave 3 WG3-7) have no stored kind and no ledger derivation value, and every skill that measures results depends on this | **Not decided here** (not asked). Interim: an owner-stated figure is `OWNER_SAID`, never `INDEPENDENT`, never reconciles. Recommended for the next Enterprise Architect session |
| F-7 | The second connector family (Google) triggers the ADR-063 custody decision point | 3.6, Q6 |

## 7. Author Review

- Every ADR was drafted from the documents and code read this session; paths are in the ADRs and in 1. Facts not verified are marked: the ingress client-certificate mode (3.12), the sensitivity of Search Console and analytics scopes, Places terms for a named third-party place, whether Places text search order is useful, and the content of C-075. The data files under `strategy/` (for example `skills-data.js`) were read only through what the packs quote.
- No ADR is self-accepted; all carry "PROPOSED - Founder acceptance required". ADR-069 decision 6 is severable. No existing ADR body, claim, Class 1 document, build pack, skill pack, work contract, `ROADMAP.md` or file under `strategy/` was edited. The index received three rows and the corrected count line.
- Decisions that look wider than the requests: ADR-069 decision 2 (a single execution action type), decision 6 (a narrow carve-out from the CE-unavailable halt, resting on the Emergency Stop precedent and severable), ADR-071 rule 7 (splitting 10 and 10b against one contract id), and 3.4 (retiring `MARKETING_PERFORMANCE` to an alias). Each closes a gap found in the repository.
- Founder-only matters were not decided: acceptance of the ADRs, the pause carve-out, the wallet confirmation, the claim, windows, FD-5, Google verification, Temporal spend, counsel engagement. No code, spend, deployment, provider connection or customer traffic was started.
