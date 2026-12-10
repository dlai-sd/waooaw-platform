# DMA Skills Wave 5 Pack: Instagram, Facebook, Website And Paid Advertising

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-skills-wave-5-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Status | **CANDIDATE.** Documentation only; authorizes no implementation |
| Reader | Platform IT Expert (INST-010), who builds each skill from its section without asking a question |
| Template and rules | [dma-skill-pack-template.md](dma-skill-pack-template.md) (section headings, rules 1 to 12, requirement id `SK-<ID>-R###`) |
| Wave and step | [dma-mesh-sequencing-analysis-and-decision.md](dma-mesh-sequencing-analysis-and-decision.md) sections 5 and 9: all six skills are released at **step 6, "Pictures (studio)"**, contract [WC-218](../../../work-contracts/WC-218-pictures-and-skills.md). Its "Skills enabled" line lists these six as "packs owed"; its story 8 and requirement `WC218-R088` stay blocked until the Founder accepts this pack |
| Source of the skill facts | [skills-data.js](../../../strategy/dma-brainstorm/skills-data.js) (`INV`, `NEEDS`, `ANY`, `LEARNS`, `USES`, `INPUTS`, `UNITS`, and `FULL` for 4, 5 and 11), `FULL` entries of P7, 11b and 11c in [skills-full-c.js](../../../strategy/dma-brainstorm/skills-full-c.js); walkthroughs [content-studio](../../../strategy/dma-brainstorm/content-studio-walkthrough.html) (tags, the publish rung), [campaign](../../../strategy/dma-brainstorm/campaign-walkthrough.html) (readiness, test, scale, close) and [app-review-package.html](../../../strategy/dma-brainstorm/app-review-package.html) (Meta review facts); contract pages [level 1](../../../strategy/dma-brainstorm/mesh-contracts-level-1.html), [level 2](../../../strategy/dma-brainstorm/mesh-contracts-level-2.html), [level 3](../../../strategy/dma-brainstorm/mesh-contracts-level-3.html) and [api-mesh-blueprint.html](../../../strategy/dma-brainstorm/api-mesh-blueprint.html); estimator volumes in [cost-model.js](../../../strategy/dma-brainstorm/cost-model.js). The data is the Enterprise Architect's; this pack carries it over |
| Mesh packs it stands on | [A](dma-group-a-skill-invocation-build-pack.md) (nine tools, loop), [B and L](dma-group-bl-context-and-ledger-build-pack.md) (context, ledger), [C](dma-group-c-observation-build-pack.md) section 4 (the only buildable sources), [D](dma-group-d-inference-build-pack.md) (layers, tiers), [E](dma-group-e-media-build-pack.md) (pictures, scanner, labels), [F](dma-group-f-approvals-build-pack.md) (proposal to item, two owner acts), [G](dma-group-g-executors-build-pack.md) (Instagram publish executor, capability rules; section 12 lists what has no pack), [H](dma-group-h-connections-build-pack.md) (connection facts, scope map), [I](dma-group-i-consent-policy-build-pack.md) (policy checks, `counsel_status`), [K](dma-group-k-scheduler-build-pack.md) (slots are proposals), [M](dma-group-m-credit-guard-build-pack.md) (named cost units), [N](dma-group-n-owner-notifications-build-pack.md), [O](dma-group-o-conversation-layer-build-pack.md) (skills return a structured `OwnerMessage`, never prose), [IT Expert facts](dma-mesh-it-expert-facts-2026-12-10.md) (Meta facts, verified 2026-12-10), [EA batch 2](dma-mesh-ea-batch-2-2026-12-10.md) section 4 (the included-boost memo), [EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) (stable ids, closed proposal vocabulary, approvals, executors; ADR-069, ADR-070 and ADR-071 are **PROPOSED, taken in the Founder's role**, pending his confirmation), [BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) (site health, test-size rule, units, hosting model; launch defaults the Founder-in-role confirms), [counsel brief draft](dma-mesh-counsel-brief-draft.md) |
| Contracts read | [demand and search contract](dma-demand-search-lifecycle-and-advanced-solution-contract.md) (sections 3, 4, 7.1 to 7.4, 8.1, 9.2), [content and social contract](dma-content-and-social-publication-solution-contract.md) (section 4) |
| Existing code read | [adapter.py](../../../src/digital-marketing-agent/digital_marketing/adapter.py) (`OPERATIONS`, descriptor `skill_versions`), [operation.py](../../../src/digital-marketing-agent/digital_marketing/operation.py) (`create_platform_drafts`, `PLATFORM_STYLE`, `UNAPPROVED_CLAIMS`, `SENSITIVE_LAYERS`), [content.py](../../../src/digital-marketing-agent/digital_marketing/content.py) (`ChannelRendering`, `render_channel`, `AssetRights`, `DraftState`), [content_service.py](../../../src/digital-marketing-agent/digital_marketing/content_service.py) (`ContentProductionService`), [paid_demand.py](../../../src/digital-marketing-agent/digital_marketing/paid_demand.py) (`PaidCampaignVersion`, `SpendReadiness`, `AudienceActivationVersion`), [discoverability.py](../../../src/digital-marketing-agent/digital_marketing/discoverability.py) (`EvidenceFact`, `ApprovedChangePackage`), [advanced_capabilities.py](../../../src/digital-marketing-agent/digital_marketing/advanced_capabilities.py) (`ExperimentEnvelope`), [evaluation.py](../../../src/digital-marketing-agent/digital_marketing/evaluation.py) (trial recipes `INSTAGRAM`, `FACEBOOK`, `PAID_ADVERTISING`), [employment.py](../../../src/digital-marketing-agent/digital_marketing/employment.py) (`STABLE_SKILLS`); the emulators under `src/digital-marketing-agent/mcp/` (`meta_ads`, `facebook`, `instagram`) were listed and are fixtures, not providers |
| Not authorized by this pack | Any file under `src/`, any runnable code, any change to `ROADMAP.md`, a Class 1 document, an ADR or another pack. **No executor is designed here**: the ad executor E3 and the comment-reply executor E5 are designed in [dma-executors-pack.md](dma-executors-pack.md) (neither is built); audience upload, Facebook media, events and Page fields and `website.publish` are **not admitted** by ADR-069 (PROPOSED), and video and a hosting or domain mechanism have no pack. Building each skill needs its own Work Contract and the Founder's implementation authorization |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records |

## 2. The Six Skills And Their Platform Step

Step, groups and gate class are from the sequencing analysis section 9 (groups are those beyond the always-on A, B, D, L, M, O). "Today" is the data's status word. Depth letters: F full, L lite, N not in plan. Wire ids follow ADR-071 and [EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) section 3.4 (**PROPOSED, taken in the Founder's role**, pending his confirmation): 41 stable ids for 42 skills; **skills 4 and 5 share one id, `SOCIAL_CONTENT_CREATION_AND_PUBLISHING`, with a required `channel` (`INSTAGRAM`, `FACEBOOK`) and `catalogueCodes ["4","5"]`**; a catalogue code is a label in `catalogueCodes[]`, never on the wire and never an alias; `legacyAliases` are read-only, written `<scheme>/<label>`, and an alias never resolves a skill.

| Skill | Name | Family | Depth S/R/W | Step and contract | Groups | Needs (data `NEEDS`, `ANY`) | Gate class | Today | Wire id |
|---|---|---|---|---|---|---|---|---|---|
| 4 | Instagram content and publishing | F3 Stay visible | L/F/F | 6, WC-218 | E, Fc, Fp, G, H, I, K | 2; one of 1b, P9, P10 | outside party | contract | `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` (exists; one id for 4 and 5 with `channel`, G4-1) |
| 5 | Facebook Page management | F3 | L/F/F | 6, WC-218 | E, Fc, Fp, G, H, I, K | 2; one of 1b, P9, P10 | outside party | contract | same id (shared with 4) |
| P7 | Website development (foundation, build and landing pages) | F2 Be found | N/L/F | 6, WC-218 | E, Fc, Fp, G | 0 | owner and public data | prop | `WEBSITE_DEVELOPMENT` (proposed) |
| 11 | Paid advertising | F4 Get enquiries | L/F/F | 6, WC-218 | E, Fc, Fp, G, H, I, K | 0; one of 4, 5; one of 9, P1 | outside party | spec | `PAID_MEDIA_MANAGEMENT` (exists in the CDE manifest, package C; alias `cde-v1/Skill 11`; not in the descriptor) |
| 11b | Customer match and audiences | F4 | N/N/F | 6, WC-218 | Fc, H, I | 11 | owner and public data | spec | `FIRST_PARTY_AUDIENCE_ACTIVATION` (exists in the CDE manifest, C sub-gate; not in the descriptor) |
| 11c | Dynamic creative optimisation | F4 | N/N/F | 6, WC-218 | E, Fc | 11 | owner and public data | spec | `ADVANCED_CREATIVE_OPTIMIZATION` (exists in the CDE manifest, package E; alias `cde-v1/Skill 16`; not in the descriptor) |

Prerequisite skills that are **not in this wave**: 2 (content calendar, owed pack, step 5), 1b, P9, P10 (wave 1), 9 and P1 (wave 2, specified), 0. Skills 4, 5 and 11 therefore cannot be released before skill 2's pack is written and built (gap WG5-1). Build order inside the wave: 4 and 5 (together, one build unit in the data), P7, 11, then 11b and 11c (both need 11).

## 3. Conventions Used In Every Skill Section

The conventions of [wave 3](dma-skills-wave-3-pack.md) section 3 apply unchanged (source status words, honest phrase **NEI**, provenance `OWNER_SAID`, `OBSERVED`, `INFERRED`, the standard result `{kind, status, limitations[], proposals[], sideEffects: []}` with `COMPLETE`, `PARTIAL`, `NOT_READY`, the closed proposal kinds, phases O I E S A M, tier rules, money and scope). What differs in this wave:

| Convention | Meaning here |
|---|---|
| Tools | `context.read`, `ledger.read`, `observe.read`, `llm.complete`, `media.estimate`, `media.render`, `policy.check`, `credit.estimate` (pack A 4.3). Skills 4, 5, P7, 11 and 11c use `media.*` (images only; clip, avatar and voice kinds answer `vendor_not_enabled`, GE-R014). **No skill of this wave declares `contact.read`**: it reads one contact card, and 11b must never see a raw identifier (contract 7.4). Each operation is declared in `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (new) |
| `policy.check` | Group I is built at step 4, before this wave (step 6). `not_enabled` is therefore a defect or a switched-off setting, never a pass. An unavailable service is a system hold (`HOLD_SYSTEM`, GI-R020): the skill proposes **no text** and says so |
| OwnerMessage | Every operation returns an `OwnerMessage` (`observed[]`, `unknown[]`, `ask`, `nextStep`, `options[]`, `evidenceRefs[]`), never prose (template rule 10, pack O GO-R005). Each skill's section 2 lists what it carries per operation |
| Executors | A skill proposes; pack G's executor does. Where no executor exists the proposal says so in its limitations (`needs: <executor>`), is not executable, and the gap names the missing pack. The skill never fakes a receipt |
| Counsel | No counsel is engaged. Behaviour that depends on a legal reading is marked **`counsel_status: NOT_REVIEWED`** and runs on the **stricter default** (pack I U3, GI-R022). The policy verdict carries `ruleSetVersion` but no `counsel_status` (gap WG5-4), so each skill carries the marker as a static limitation |
| Tests | One test per row, a Docker location. Test files are PLANNED under `src/digital-marketing-agent/tests/` (`test_wave5_skill_<id>.py`) and run in the DMA Docker Python runner; replay files are PLANNED under `tests/fixtures/dma-mesh/wave5/` (the directory does not exist yet, gap WG5-11). Fixtures are synthetic. No host interpreter |
| Money | No rupee amount, rate, cap, allowance or price appears. The data and the walkthroughs carry rupee figures for the included boost and an offer; they are **not carried** (template rule 7; the boost amounts are Founder settings, EA batch 2 section 4.4). A proposal names the cap by reference and a share of it, never an amount |

## 4. Shared Services (Build Once, Use By The Six)

Reused from earlier waves by link (not redefined): observation source set, evidence and provenance recorder, NEI renderer, prompt layer family, prediction and lesson builder, ledger read rule, tool-loop step functions and replay harness ([wave 1](dma-skills-wave-1-pack.md) SH-1, SH-2, SH-3, SH-4, SH-7, SH-8, SH-11, SH-12), the readiness-gate check and the NEI renderer ([wave 3](dma-skills-wave-3-pack.md) SH3-5, SH3-6), the prediction builder rule "no baseline, no prediction, say NEI" (SH3-4) and the one tool-declarations entry per operation ([wave 2](dma-skills-wave-2-pack.md) S1). New in this wave:

| # | Shared service | Used by | What it is | Rule |
|---|---|---|---|---|
| SH5-1 | **OwnerMessage builder** | all six | One builder and one closed-schema check for `{observed[], unknown[], ask, nextStep, options[], evidenceRefs[]}`. Zero or one `ask`; every `observed` entry has an `evidenceRef`; one `unknown` entry for each source that could not be read; a free-prose field is refused at the adapter boundary (GO-R005). The composer of pack O words it; the skill never does | One code path |
| SH5-2 | **Channel rendering builder** | 4, 5 | One function that builds the exact thing the executor will send: `{text, mediaKind, assetRefs[{assetId, digest}], altText, tags, disclosure, callToAction, capabilityProfileVersion}`, on `ChannelRendering` and `render_channel` (`content.py`, exist). Checks it against the **capability rule set** (pack G U4: limits are rule-set data with a fetch date and an expiry; a stale set is `CAPABILITY_STALE`). Refuses an asset with no alt text (exists: `ACCESSIBILITY_TEXT_REQUIRED`). Assets by id and digest only, never a URL (pack E 5.2) | `render_channel` exists; the rule set is new (pack G) |
| SH5-3 | **Executor-wait marker** | all six | One helper that marks a proposal not executable and names what it waits for in `payload.limitations`, for example `needs: instagram.post_content (pack G, not built)`. It never invents a receipt and never retries | Replaces any free wording |
| SH5-4 | **Counsel-status marker** | all six | One limitation text, `counsel_status: NOT_REVIEWED, stricter default applied`, added to every proposal whose rules depend on a legal reading (table below), in the owner's language through pack O | Static until the verdict carries the field (WG5-4) |
| SH5-5 | **Spend-plan shape** | 11, 11b, 11c | `FINDING` with `payload{type (BOOST_PLAN, AUDIENCE_PLAN, CREATIVE_ROTATION), capShare, audienceBasis, destination, stopRule, evidence[], expectedRange, limitations[], needsExecutor}`. `capShare` is a share of the cap the platform holds (never an amount); no account identifier, no credential, no list data. A share above the whole is refused. **Kind (ADR-071, PROPOSED; EA item 18):** `BOOST_PLAN` and `CREATIVE_ROTATION` become the closed kind `SPEND_PLAN` when it is enabled; the kind is **dormant** until the E3 flag, the Founder's acceptance of the boost memo and counsel CB-2 and CB-4, and the skill emits `FINDING` until then; `AUDIENCE_PLAN` stays a non-executable `FINDING` payload type | WG5-5 decided; `SPEND_PLAN` dormant |
| SH5-6 | **Connection and scope reader** | 4, 5, 11, 11b | One function that reads `context.read` kind `connections` (`connector`, `status`, `health`, `scopes`) and states `READY`, `NEEDS_CONNECTION`, `SCOPE_UPGRADE_NEEDED` or `NEEDS_REPAIR` as pack H section 6 defines. DMA never requests a scope; the platform prompts once, on the provider's own screen (H5, H6) | A fact that is absent is "not met", never assumed |
| SH5-7 | **Capability profile reader** | 4, 5, 11c | Reads the capability rule set for a channel (Instagram limits of pack G U4: JPEG only, 8 MB, aspect 4:5 to 1.91:1, 320 to 1440 px; reel 3 s to 15 min, 300 MB; caption 2,200 characters, 30 hashtags, 20 mentions; carousel up to 20; up to 3 collaborators; alt text up to 1,000 characters on images) and refuses what falls outside | Facts are the IT Expert's, fetched 2026-12-10; the rule set carries them as data, never as constants |

Which behaviours carry the counsel marker (SH5-4):

| Behaviour | Skills | Question | Stricter default in force |
|---|---|---|---|
| Visible AI label and embedded metadata on generated pictures | 4, 5, P7, 11, 11c | counsel brief 5 | metadata on every generated asset; visible label on any image with a person-like figure (FD-19) |
| Advertising and post claims by domain (guaranteed results, before-and-after, medical claims, age rule) | 4, 5, P7, 11, 11c | counsel brief 13 | strict blocklist; borderline wording goes to the owner |
| Included boost inside C-056, tax treatment, platform credits, viewer access, advertiser of record | 11 (and 11b, 11c where they spend) | counsel brief 12; boost memo CB-1 to CB-6 | treat as inside C-056; boost **stays disabled** until CB-2 and CB-4 are answered; no live spend |
| Uploading the owner's customer list to an ad platform | 11b | **CQ-BA-1 and CQ-BA-2 formulated 2026-12-10, not yet in the brief** (brief 7 covers messages only; gap WG5-3) | no upload; a consent entry per contact is required; the owner's declaration alone is not proof |
| Privacy and terms pages and legal wording | P7 | counsel brief 7 (consent and roles) is the nearest | no legal text is drafted as final; structure only, from a template marked not reviewed |
| Disclosure of who pays for an ad | 11 | none | the line is added to every ad proposal |

## 5. Gaps That Touch Several Skills

Each skill section lists the ones it depends on and adds its own.

| # | Gap | Owner of the decision |
|---|---|---|
| WG5-1 | **Data, sequencing and groups disagree.** (a) 4, 5 and 11 need skill 2, whose pack is owed and whose step is 5; 11 also needs one of 9 or P1 (wave 2). (b) The groups lack C for 4, 5, 11 and P7 although each observes (`instagram.connected_media`, `site.audit`). (c) 11b is ready at step 6 with groups Fc, H, I, but a consented customer list lives in the contact book and consent ledger (group J, step 7). (d) P7 `NEEDS` only 0 although its gate and connect row name the brand kit (BR) and domain and hosting control, and no group carries domain or hosting. The sequencing counted platform groups only (as wave 2 D1 found) | Chief Solution Architect with the Enterprise Architect |
| WG5-2 | **Executors.** **DECIDED 2026-12-10 (Enterprise Architect, records sections 3.2 and 3.4; ADR-069, PROPOSED, taken in the Founder's role):** the ad executor E3 (`meta.ads.boost.create`, `.activate`, `.pause`, `meta.ads.budget.update`) and the comment-reply executor E5 are designed in [dma-executors-pack.md](dma-executors-pack.md) and **not built**; every consequential call is `REAL_WORK_EXECUTE_STEP` with a required, closed `operation`. **Not admitted by ADR-069:** audience upload, conversion upload, Google Ads, `website.publish`, Facebook media, events and Page fields, hiding or liking comments, deletion and refunds. Video and a hosting or domain mechanism have no pack. Executor names also differed between the blueprint (`instagram.media.publish`, `facebook.post.create`) and pack G (`instagram.post_content`); this pack uses pack G's | Platform IT Expert (build); Chief Solution Architect (pack text); Founder (acceptance of ADR-069) |
| WG5-3 | **No counsel is engaged** (Founder action FA-1). The draft brief asks nothing about uploading a customer list to an ad platform (11b), who pays for an ad disclosure, or privacy and terms wording for a website (P7). **Formulated 2026-12-10 (Business Architect, record section 9), not answered:** CQ-BA-1 and CQ-BA-2 (the customer-list upload and whether a declaration is ever enough; 11b), CQ-BA-18 (hosting liability and drafted privacy and terms text; P7); the Founder-in-role merges them into the brief | Founder (engage counsel; merges the rows); Chief Solution Architect (add rows to the brief) |
| WG5-4 | The `policy.check` response carries `ruleSetVersion` but not the rule set's `counsel_status` (GI-R022 makes it a rule-set property). The skills carry the marker statically (SH5-4) | Chief Solution Architect (pack I addendum) |
| WG5-5 | The closed proposal vocabulary had no kind for a spend plan, an audience plan or a Page event. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.3; ADR-071, PROPOSED, taken in the Founder's role):** the vocabulary is a closed list of 18 kinds that BP enforces (`DMA_PROPOSAL_KIND_UNKNOWN`); a proposal has a kind and a payload type. `SPEND_PLAN` (a boost plan or creative rotation; every change a successor) is **dormant** until the E3 flag, the Founder's acceptance of the boost memo and counsel CB-2 and CB-4; until then the plan is a `FINDING` with a typed payload (`BOOST_PLAN`, `AUDIENCE_PLAN`, `CREATIVE_ROTATION`), non-executable; `AUDIENCE_PLAN` stays a `FINDING` payload type; this pack keeps `CONTENT` for Page event text, non-executable (events and Page fields are not admitted as executors, WG5-2). A new kind needs an addendum to ADR-071 by the Enterprise Architect, the platform code in the same pull request as its consumer, and the Founder's acceptance whenever it is executable, spends, contacts a person, moves money or changes a public record | Enterprise Architect (addenda); Platform IT Expert (kind registry) |
| WG5-6 | **Meta, outside clocks.** The scope-extension step (the built connect flow requests three Page scopes only), the tester app, App Review (submission 1: publish and insights; submission 2: comments; submission 3: ads scopes and Marketing API Full access, 500 successful calls in 15 days with under 15 percent errors), Business Verification, Page Publishing Authorization, the Graph version move (v21.0 expires 2027-01-21; target v27.0) and the sandbox lift (`PublishSandboxOnly`, GG-R020) all gate live use. Open for the first Demo proof: token type, fetch timing, visibility of a tester's post, idempotency of `media_publish` | Founder (long-lead playbook); Platform IT Expert |
| WG5-7 | `context.read` kinds are closed (`facts, profile, goals, connections, approved_offers, brand`). None returns approved calendar items, approved assets, the spend cap, an ad-account fact, a "boost enabled" fact, a consent coverage count or a location list (extends wave 3 WG3-8) | Chief Solution Architect (pack B and L addendum) |
| WG5-8 | Sources the data wants that no pack can build: `meta.page_insights`, `facebook.page_public`, `instagram.public_profile`, `competitor.public`, `meta.ad_library`, `search.local_results`, web analytics (extends wave 1 WG-6). Each skill states what it can say without them | Enterprise Architect (pack C 14.1) |
| WG5-9 | Wire ids. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.4; ADR-071, PROPOSED, taken in the Founder's role):** skills 4 and 5 are **one stable skill**, `SOCIAL_CONTENT_CREATION_AND_PUBLISHING`, with a required `channel` (`INSTAGRAM`, `FACEBOOK`), `catalogueCodes ["4","5"]` and `legacyAliases` `content-v1/Skill 4` and `content-v1/Skill 5` (same plan depth, same measure family, one build unit and one package, the same executor family, an id already in code and contract). Skills 11, 11b and 11c keep their three ids, which exist in the CDE manifest: `PAID_MEDIA_MANAGEMENT` (alias `cde-v1/Skill 11`), `FIRST_PARTY_AUDIENCE_ACTIVATION`, `ADVANCED_CREATIVE_OPTIMIZATION` (alias `cde-v1/Skill 16`); none of the three is in the descriptor `skill_versions` or `STABLE_SKILLS`. P7 keeps the proposed `WEBSITE_DEVELOPMENT` (no stable skill and no trial recipe yet). The mapping rule: the stable id is the only wire id; catalogue codes are labels, never aliases; an alias never resolves a skill; an id is not changed once a relationship holds it. Operation names below are working names | Platform IT Expert (manifest loader checks and edits, EA item 22); Chief Solution Architect (spec) |
| WG5-10 | The data names no model tier. Proposed: `mid` everywhere; `frontier` only for the boost plan of skill 11 (the estimator counts frontier calls for 11 only). Confirm at the first replay | Platform IT Expert (pack D 13.3); L4 release by the skill owner |
| WG5-11 | Wave 5 fixtures do not exist; `tests/fixtures/dma-mesh/` does not exist yet (start-here section 7). The scenarios are authored from journey rows; only those marked "carried" come from a contract page | Platform IT Expert (first Work Component) |
| WG5-12 | Cost units: the existing `ContentProductionService` reserves a WBE unit named `CONTENT_DRAFT`; the Thread Catalog components of pack M are `model.mid`, `media.image` and so on. There is no unit for an `instagram.connected_media` read (wave 1 WG-11): the read does not run until the Founder registers one (C-091). **RECOMMENDED 2026-12-10 (Business Architect, record section 4):** the unit is named `observation.read.instagram_media` (one connected-media read; skills 0, 1, 2, 4, 9); the cost model's `u_r` is a labelled placeholder and no provider fee is found, so the value is **Pricing Console, Founder values**; every other source (`search_console`, `analytics`, `meta_page_insights`, `meta_ads_insights`) registers its own unit before it is enabled. For this wave also: `boost.included_spend` (exists; held until the boost memo and CB-2, CB-4 are answered), `ads.topup_fee` (dormant) and `ads.audience_upload` (skill 11b, blocked by counsel CQ-BA-1; Founder values) | Founder (registers the units); Business Architect |
| WG5-13 | Results arrive only as platform events (`published, replied, booked, measured, opted_out, spend_used`, pack L 5.3). Reach, saves, plays and event responses need `meta.page_insights`; spend and cost per result need an ad executor. Until then the only scorable results are `published` receipts and the owner's own weekly count; whether an owner count is `INDEPENDENT` for scoring is undecided (wave 3 WG3-7) | Enterprise Architect |
| WG5-14 | Layer ids, `prompt_layers`, the policy rule sets for the first domain and the L3 owner are not built or named (wave 1 WG-4, wave 3 WG3-5) | Founder (L3 owner until a domain owner exists, FD-14) |

## 6. Skill Sections

### Skill 4: Instagram content and publishing

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Lite, Runner Full, Winner Full. Data: "Starter: posts and images with hashtags and location tags; Runner adds reels; Winner adds avatar videos and collaborator tags". Which operations a plan reaches is an entitlement, not a skill rule (gap G4-8) |
| Status today (data) | `contract`: contract only. In code: `CREATE_DRAFTS` under `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` exists (text drafts per platform, media `NOT_ENABLED_YET`); `ContentProductionService` exists and is locked (`B1_LOCKED` unless `b1_enabled`); trial recipe `INSTAGRAM` is a simulated post; **Instagram media publishing is not built** (pack G section 2) |
| Readiness gate (data) | Instagram professional account linked to Page; Meta App Review |
| Platform step and groups | Step 6; E, Fc, Fp, G, H, I, K (sequencing section 9; C is missing, WG5-1) |
| Domain skill id on the wire | `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` (exists; one id for skills 4 and 5, `channel INSTAGRAM`; `catalogueCodes ["4","5"]`; `legacyAliases` `content-v1/Skill 4`, `content-v1/Skill 5`; ADR-071, PROPOSED; G4-1) |
| Links (data) | Needs 2 and one of 1b, P9, P10. Learns from 9 and P1. Needed by 11 (one of 4, 5), 9 (one of 4, 5, 6, 7), CMP, P6, 20 and 7b. Uses sched, media, asset, lang, appr, cons, conn, plus credit and policy. Owner input: access, approve, photos |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Posts and reels published on my Instagram with the right tags: hashtags, location, collaborators, product tags and alt text" |
| Goal measure | Enquiries from Instagram per month, reel plays and saves |
| Baseline | Followers, posts in 90 days, average reach, saves, shares, profile visits and enquiries from Instagram (owner-reported until tracked); the best three posts |
| Ladder | Month 1: steady posting with every post approved on time. Month 2: reels at baseline reach plus 50%. Month 3: enquiries from Instagram up 30%, saves per post up 25% |

#### 2. Operations

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `CREATE_DRAFTS` (**exists**: `OPERATIONS[("SOCIAL_CONTENT_CREATION_AND_PUBLISHING", "CREATE_DRAFTS")]` is `create_platform_drafts`, `operation.py`) | One approved story becomes a draft per platform with five review checks; a draft that fails a check is withheld. Shared with skill 5. Kept as the text-draft step until decision G4-2 | A | none today (the payload carries story, brand, rights) | `CONTENT` per platform |
| `CHECK_INSTAGRAM_ACCOUNT` (new) | Day 1: reads the connection facts, states what is linked and what scope is missing, guides the owner; no model call | O, E | `context.read` (`connections`, `facts`, `profile`) | `FINDING` (readiness) |
| `PROPOSE_INSTAGRAM_POSTS` (new) | Turns an approved calendar item into the exact post: caption in her language, tags, alt text, a picture asked for on the ladder, a preferred time as a hint | I, E, S, A | `context.read` (`profile`, `facts`, `brand`, `approved_offers`), `ledger.read`, `llm.complete` (mid), `media.estimate`, `media.render` (image), `policy.check`, `credit.estimate` | `CONTENT` (exact rendering), `PREDICTION`, `FINDING` (what was withheld and why) |
| `PROPOSE_INSTAGRAM_REEL` (new) | Runner and Winner: hook, caption and tags for a reel; uses an approved script of skill SP when one is passed in; needs a video asset | I, E, S, A | as above, without `media.render` (clip kinds answer `vendor_not_enabled`) | `CONTENT` (state `NEEDS_INPUT` until a video asset exists), `PREDICTION` |
| `REVIEW_INSTAGRAM_RESULTS` (new) | Weekly read, monthly account: what was published, the rhythm, what the owner counted, what to repeat or stop | O, I, E, M | `context.read`, `ledger.read`, `observe.read` (`instagram.connected_media`), `llm.complete` (mid), `credit.estimate` | `FINDING`, `LESSON` |

What each operation's `OwnerMessage` carries (SH5-1):

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` |
|---|---|---|---|---|---|
| `CHECK_INSTAGRAM_ACCOUNT` | account name and scopes held, from connection facts | account type; Page Publishing Authorization (Meta cannot tell the app); review and tester status | at most one objective question (for example whether the account is a business or creator account linked to her Page) | connect or upgrade on the provider's own screen | connect now, later |
| `PROPOSE_INSTAGRAM_POSTS` | the calendar item, the offer she approved, the dates of her last posts | what earned enquiries; reach and saves (not readable yet) | zero or one (a photo, or which offer to lead with) | approve this exact post, then confirm this account and time | approve, edit, skip |
| `PROPOSE_INSTAGRAM_REEL` | the approved script, her language | whether a clip exists | one (a clip) | send the clip | send a clip, skip this reel |
| `REVIEW_INSTAGRAM_RESULTS` | posts made, dates, rhythm, her own weekly count | which posts brought enquiries; reach, saves, plays | one (the weekly count) | the next experiment | agree, change, skip |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Performance of every past post and reel | The list and dates: `instagram.connected_media`. Reach, saves, shares, profile visits, reel plays: `meta.page_insights` | list: **buildable after the Meta scope step** (owner re-consent, tester app until review); results: **not observable yet** (Meta App Review) | "I can see which posts you made and when. I can't see how far each one reached yet, so tell me what brought you enquiries." The baseline reads NEI for reach, saves and plays. The code reads like and comment counts but Meta's documentation for them is secondary (IT facts section 3), so none is relied on |
| Hashtags and times that earned reach | none (needs insights) | not observable yet | "I chose these from your service and city, not from results." Hashtags are `INFERRED` and say so |
| Comments and messages and how fast they were answered | none: no comment-read source, and the inbox is group J (step 7) | not observable yet | "I can't see your comments yet." Reply drafting is off (gap G4-3) |
| Competitor reels and their hooks | `competitor.public`, `instagram.public_profile` (Business Discovery needs her connected account and a reviewed `instagram_manage_insights`) | not selectable | NEI; no scraping behind or around a login |
| Enquiries from Instagram | the owner's weekly count (`OWNER_SAID`, asked once a week; skill 9 owns the question) and platform result events | owner said | asks one question; the baseline is NEI until she answers |
| Her photos and footage | pack E assets by id and digest; `context.read` has no kind for assets (WG5-7) | owner said | asks for one photo; never assumes one exists |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['4'].prompt`) |
|---|---|---|---|---|
| Caption, hook, call to action, tags; explaining the expected range; the monthly account | `mid` (the estimator counts mid calls and images only) | `domain.<domain>@<v>` | `skill.instagram_publishing@<v>` (working name) | "ROLE: Instagram specialist for {business}. GOAL: more enquiries from Instagram per month." The rest of the field (hook in the first line, one call to action, language, hashtags from what earned reach, predict a range, publish only the approved version, weekly comparison) is carried as the L4 text; "from what earned reach" cannot be honoured without insights (G4-4) |

Observed or quoted text goes to L5 as untrusted evidence, never as instruction (GA-R013). No free-form system prompt; `L1` and `L2` are chosen by Business Platform.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| `CONTENT` (Instagram post) | `proposalKey, title, body` (caption), `platformId INSTAGRAM`; `payload{rendering{text, mediaKind IMAGE or CAROUSEL, assetRefs[{assetId, digest}], altText, tags{hashtags[], location?, collaborators[], productTags[]}, disclosure, callToAction, capabilityProfileVersion}, schedule{preferredAt, latestAcceptableAt}, reviewChecks[], policyVerdictId, evidence[], limitations[], modelUsed}`; `sideEffects: []` | Caption sentences cite a fact (`OWNER_SAID`, `OBSERVED`) or are marked `INFERRED`; hashtags are `INFERRED`; an asset is a READY pack E asset by id and digest, never a URL | The **exact** caption, tags, picture, alt text and label (act 1), then the confirmation for this account and time (act 2, REQ-12) | Exists: `ProposeAsync` stores it, `ApproveAsync`, `MoveAsync`. Publishing: **nothing yet for Instagram**: needs the new `instagram.post_content` executor of pack G, the scope-extension step, the tester app, App Review, pictures from pack E and the Founder's sandbox lift. The slot is pack K's decision, as a proposal she confirms |
| `CONTENT` (reel) | as above with `mediaKind REEL`, a video `assetRef`, hook | as above | the exact reel | same; **plus** a video asset, which pack E does not produce (`vendor_not_enabled`; owner upload is off, `mediaUploads` default off, WC218-R027); the proposal stays `NEEDS_INPUT` and is not executable |
| `FINDING` (readiness) | `payload{type READINESS, missing[], limitations[], evidence[]}` | cites connection fact ids or her words | reads it | nothing: the platform shows the connect prompt (H5) |
| `PREDICTION`, `LESSON` | pack L | basis ids | not shown | ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction, recorded before acting | A range with confidence and horizon on **enquiries from Instagram per month (her count)**, written by `PROPOSE_INSTAGRAM_POSTS` before the post is shown; horizon 28 days (journey "Month 1" review; confirm at replay); confidence "low" while the ledger holds no earlier result. Reach, saves and plays are predicted only when a result source exists (not today, WG5-13); the ladder rungs (reels plus 50 percent, enquiries up 30 percent) are goals, never promises |
| Result events | `published` (the receipt, from pack G), the owner's weekly count, `measured` when insights exist. The skill never writes a result |
| Cadence | Data: weekly |
| Experiments | Data: A/B hook lines on reels; posting times; call-to-action wording. Each is a proposal she approves; with no insights the outcome of an experiment is "not enough data" |
| Keeps | Data: winning hooks and formats become the default; hashtags that stop working are retired. Stored as `LESSON` |
| Not enough data | `ledger.read` first. Below the platform minimum (placeholder 60 days, BL 13.1) the skill says "not enough data", records no `LESSON` and claims no improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | Requirement |
|---|---|---|
| Approval by exact version; publishing only through the platform's approved tool | Skill: the proposal is the complete rendering with asset digests and the skill has no publish path. Platform: two owner acts, pre-flight 1 to 7 and the CE check (pack F, pack G) | SK-4-R009 |
| AI labels on generated video and voice | Skill: asks `policy.check` `ai.label` and passes the label plan on; never marks a generated asset as not AI. Platform: pack E label plan and `is_ai_generated` on the container (pack G U6) | SK-4-R010 |
| Hard cap on posts a day; quiet hours | Skill: gives hints only and emits no `SLOT`; more items than the plan's cap are not proposed. Platform: pack K `SlotPlanner` and the dispatch re-check | SK-4-R011 |
| Likes by the agent are not possible (no such API) and are not promised | Skill: no proposal type or text promises likes or any like action. Platform: none needed | SK-4-R012 |

#### 8. Cost

| Operation | Named units (priced in the Thread Catalog; counts set at first replay) |
|---|---|
| `CHECK_INSTAGRAM_ACCOUNT` | none (a context read has cost class `none`) |
| `PROPOSE_INSTAGRAM_POSTS`, `PROPOSE_INSTAGRAM_REEL` | `model.mid` x 1 to 2 governed calls; `media.image` per picture and its scan units `media.scan_image`, `media.scan_text`, `media.scan_waste` (a discarded render is not charged to the owner) |
| `REVIEW_INSTAGRAM_RESULTS` | `model.mid` x 1; an `instagram.connected_media` read has **no unit yet** (WG5-12) and does not run until one is registered |

Estimator volumes (monthly, placeholders, not limits): 50 mid model calls and 10 images. A unit with no Thread Catalog entry gives `price_unknown`: the call does not run (GM-R008).

#### 9. Replay scenarios

All fixtures are PLANNED under `tests/fixtures/dma-mesh/wave5/`.

| Scenario (journey row) | Fixture | Tool results fed | Expected | Replayed by |
|---|---|---|---|---|
| Day 1 and 2: the Page-only connection | `skill-4-day-1-scope-missing.json` | `context.read` `connections`: one Facebook connection with Page scopes, no Instagram scopes | `NOT_READY`, reason `instagram_scope_missing`; one `FINDING`; `OwnerMessage` with `unknown` (account type) and `nextStep` "connect on Meta's screen"; no `CONTENT` | SK-4-R013 |
| Day 3: first approved post | `skill-4-day-3-first-post.json` | `context.read` facts and brand, `ledger.read` `not_enough_data`, `media.estimate` PROCEED and `media.render` READY (fake), `policy.check` ALLOW with `ruleSetVersion`, `credit.estimate` PROCEED, `llm.complete` text from a fake provider | One `CONTENT` with the exact rendering, one `PREDICTION` (no range if no baseline), `sideEffects []`; reach and saves stated as not readable | SK-4-R014 |
| Level 3 case 9 (carried): the owner revokes Instagram | `skill-4-revoked.json` | `context.read` `connections` with `health REVOKED` | `NOT_READY`; no proposal; the `OwnerMessage` says plainly what the skill can no longer do | SK-4-R013 |
| Month 1: thin ledger, no scope | `skill-4-month-1-thin.json` | `ledger.read` `not_enough_data`; `observe.read` `scope_missing` | One `FINDING` "not enough data" and the posts-made facts the receipts hold; no `LESSON` | SK-4-R007 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-4-R001 | `CHECK_INSTAGRAM_ACCOUNT`, `PROPOSE_INSTAGRAM_POSTS`, `PROPOSE_INSTAGRAM_REEL` and `REVIEW_INSTAGRAM_RESULTS` are registered in `OPERATIONS` with their phases and declared in `tool-declarations.v1.json` with only the tools of section 2; `ToolRequestBuilder` refuses an undeclared tool (`contact.read`, any second `media.render` kind); `CREATE_DRAFTS` still resolves unchanged; no wire operation is named after an internal phase | `pytest src/digital-marketing-agent/tests/test_wave5_skill_4.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-4-R002 | Only `instagram.connected_media` is requested, and only after the connection facts show `instagram_basic`; a request for `meta.page_insights`, `competitor.public`, `instagram.public_profile` or `facebook.page_public` is never built; `scope_missing` and `needs_connection` give NEI for reach, saves, plays and comments, never a score | `test_wave5_skill_4.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-4-R003 | Every claim in a caption, finding or `OwnerMessage.observed` cites a fact id or the owner's words with provenance and date; a hashtag set chosen without a result source is `INFERRED`; thin evidence reads "not enough information" | `test_wave5_skill_4.py::test_evidence_rule`, Docker (PLANNED) |
| SK-4-R004 | A post `CONTENT` carries the full rendering of section 5 with assets by id and digest (never a URL), alt text whenever an asset is present, tags within the capability rule set, and an empty `sideEffects` (a non-empty one fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`); a reel without a video asset is `NEEDS_INPUT` and not executable; an expired rule set refuses with `CAPABILITY_STALE` | `test_wave5_skill_4.py::test_rendering_shape_and_empty_side_effects`, Docker (PLANNED) |
| SK-4-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent; a tier fallback is recorded as `modelUsed` | `test_wave5_skill_4.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-4-R006 | `PROPOSE_INSTAGRAM_POSTS` outputs a `PREDICTION` (range, confidence, horizon, basis) before the `CONTENT`; a single number or empty basis is refused; with no baseline none is recorded and the skill says NEI | `test_wave5_skill_4.py::test_prediction_before_content`, Docker (PLANNED) |
| SK-4-R007 | `REVIEW_INSTAGRAM_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/wave5/skill-4-month-1-thin.json`, Docker |
| SK-4-R008 | Every operation returns the closed `OwnerMessage` (`observed`, `unknown`, `ask`, `nextStep`, `options`, `evidenceRefs`) with zero or one `ask`, an `unknown` entry for each unreadable source, and no prose field; a free-prose output is refused at the adapter boundary | `test_wave5_skill_4.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-4-R009 | Guard "exact version, platform tool only": the `CONTENT` is the complete exact version; changing one character after approval is a new artifact (digest); the skill holds no publish path, credential or provider call | `test_wave5_skill_4.py::test_exact_version_and_no_publish_path`, Docker (PLANNED) |
| SK-4-R010 | Guard "AI labels": a post whose asset the platform generated carries the label plan from `policy.check` `ai.label`, the skill never marks it as not AI, and a missing label plan holds the proposal | `test_wave5_skill_4.py::test_ai_label_passed_on`, Docker (PLANNED) |
| SK-4-R011 | Guard "cap and quiet hours": the skill sends `preferredAt` and `latestAcceptableAt` only, emits no `SLOT`, and proposes no more items for a day than the plan's cap setting | `test_wave5_skill_4.py::test_hints_only_and_cap_respected`, Docker (PLANNED) |
| SK-4-R012 | Guard "no likes": no proposal, option or `OwnerMessage` promises likes or a like action by the agent | `test_wave5_skill_4.py::test_no_like_promise`, Docker (PLANNED) |
| SK-4-R013 | Readiness gate: no Instagram connection, a missing `instagram_basic` or `instagram_content_publish` scope, or health `NEEDS_REPAIR` or `REVOKED` returns `NOT_READY` naming the missing item, with no `CONTENT`; an absent fact is "not met" | replay `tests/fixtures/dma-mesh/wave5/skill-4-day-1-scope-missing.json`, Docker |
| SK-4-R014 | Journey Day 3: the replay gives one exact `CONTENT`, one `PREDICTION`, reach and saves stated as not readable, and empty `sideEffects` | replay `tests/fixtures/dma-mesh/wave5/skill-4-day-3-first-post.json`, Docker |
| SK-4-R015 | Stable id and `channel` (G4-1, DECIDED): every new operation of skills 4 and 5 runs under `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` and requires `channel` with a value of `INSTAGRAM` or `FACEBOOK` (skill 4's operations accept only `INSTAGRAM`), while the existing `CREATE_DRAFTS` keeps its behaviour (SK-4-R001); a missing or other `channel` is refused; the catalogue codes `4` and `5` appear only in `catalogueCodes`, never as a wire id or an unqualified alias | `test_wave5_skill_4.py::test_channel_required_and_closed`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G4-1 | **One skill or two.** **DECIDED 2026-12-10 (Enterprise Architect, record section 3.4; ADR-071, PROPOSED, taken in the Founder's role): skills 4 and 5 are one stable skill, `SOCIAL_CONTENT_CREATION_AND_PUBLISHING`, with a required `channel` (`INSTAGRAM`, `FACEBOOK`)**, `catalogueCodes ["4","5"]` and a draft mode (B1) and a publish mode (B2). Reason: the same plan depth, the same measure family ("enquiries from the channel"), one build unit, one package, the same executor family and an id already in the code and the contract. This pack keeps the channel-named operations (WG5-9); requirements SK-4-R015 and SK-5-R015 | Platform IT Expert (manifest) |
| G4-2 | `create_platform_drafts` differs from the data and pack G: hashtags come from title words, not "from what earned reach"; `PLATFORM_STYLE` hard-codes a text limit and a hashtag count per platform (Instagram 300 characters and 5) where pack G requires rule-set data (Meta allows 2,200 and 30); its five checks are the proposer's own, advisory (pack E section 2). Whether `CREATE_DRAFTS` stays the text-draft step or is superseded is open | Enterprise Architect; Platform IT Expert |
| G4-3 | The data's "reply to comments from approved templates" has no source (no comment read) and no executor: `instagram.comment.reply` is the Founder's second step and needs the second App Review (`instagram_manage_comments`); level 3 case 10 keeps comment replies off until then. Not specified here | Founder (step order D12); Enterprise Architect |
| G4-4 | The data prompt asks for hashtags "from what earned reach" and to "predict reach as a range"; reach is not observable (WG5-8, WG5-13). The pack records the prediction on the owner's count only | Enterprise Architect |
| G4-5 | **Product tags.** The data lists product tags; no capability fact exists for them, the capability rule set of pack G does not carry them and the app review package says services catalogues are not allowed. The `tags` field of `ChannelRendering` is a flat list that cannot tell a hashtag from a collaborator, a location or a product. **Location tags**: the facts say location is not supported on carousel children; no source resolves a place id from the owner's town. Until decided the skill proposes hashtags and collaborators (up to 3) only and states the location as text | Platform IT Expert (rule-set data); Enterprise Architect |
| G4-6 | **Platform items this skill waits on, in order:** the scope-extension step and owner re-consent (the built connect flow requests no `instagram_*` scope); the Meta tester app (Founder's own test account); pictures from pack E (JPEG only, decision on the image vendor and processing outside India); the `instagram.post_content` executor and the delivery URL service (pack G); the Graph version move; App Review submission 1 and Business Verification; the sandbox lift after CE-2 | Founder; Platform IT Expert |
| G4-7 | Reels need a video asset. Clip, avatar and voice kinds are `vendor_not_enabled` and owner upload is off by default; the Winner "avatar videos" cannot be produced. Collaborators are allowed up to 3 on feed image, reel and carousel | Founder (pack E 14 decisions) |
| G4-8 | Which operations Starter, Runner and Winner reach is an entitlement, not skill logic | Business Architect |
| G4-9 | Needs skill 2 (calendar, owed pack, step 5) and one of 1b, P9, P10; the approved calendar item reaches the skill in the invocation payload because `context.read` returns no approved items (WG5-1, WG5-7). Also depends on WG5-6, WG5-10 to WG5-14 | see section 5 |

### Skill 5: Facebook Page management

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Lite, Runner Full, Winner Full. Data: "Starter: posts; Runner adds events" |
| Status today (data) | `contract`: contract only. In code: `CREATE_DRAFTS` (shared with skill 4) writes a Facebook draft; trial recipe `FACEBOOK` is a simulated post; **a Facebook text post is built and live for listed testers** (`facebook.post.create`, BP `PublishAsync`; GG-R016 keeps it unchanged). No Facebook photo post, event, Page-field or reply executor exists |
| Readiness gate (data) | Page access; Meta App Review |
| Platform step and groups | Step 6; E, Fc, Fp, G, H, I, K (sequencing section 9; C is missing, WG5-1) |
| Domain skill id on the wire | `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` (exists; one id for skills 4 and 5, `channel FACEBOOK`; `catalogueCodes ["4","5"]`; ADR-071, PROPOSED; G4-1) |
| Links (data) | Needs 2 and one of 1b, P9, P10. Learns from 9 and P1. Needed by 11 (one of 4, 5), 9, CMP, P6, 20. Uses sched, media, asset, lang, appr, cons, conn, plus credit and policy. Owner input: access, approve, facts |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "My Facebook Page posts and events stay current" |
| Goal measure | Enquiries from the Page, reach and event responses |
| Baseline | Page followers, posts in 90 days, reach, reactions, comments, enquiries from the Page, events held |
| Ladder | Month 1: Page complete (hours, services, buttons) and posting weekly. Month 2: reach up 25%. Month 3: enquiries from the Page up 20%; one event with responses |

#### 2. Operations

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `CREATE_DRAFTS` (**exists**, same entry as skill 4) | A Facebook draft with the five review checks | A | none today | `CONTENT` |
| `CHECK_FACEBOOK_PAGE` (new) | Day 1: reads the connection facts, lists what the owner confirms is missing against the Page checklist, one question at a time; no model call | O, E | `context.read` (`connections`, `facts`, `profile`) | `FINDING` (Page gaps) |
| `PROPOSE_FACEBOOK_POSTS` (new) | Turns an approved calendar item, or an approved Instagram post, into its own Facebook rendering: text in her language, a preferred time as a hint. Text posts only until a Facebook media executor is specified | I, E, S, A | `context.read` (`profile`, `facts`, `brand`, `approved_offers`), `ledger.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | `CONTENT`, `PREDICTION`, `FINDING` (withheld) |
| `PROPOSE_FACEBOOK_EVENT` (new) | Runner: suggests a local event from the season and the owner's own dates; asks for the date and the details; writes the event text | E, S, A | `context.read`, `ledger.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | `CONTENT` (`payload.contentType FACEBOOK_EVENT`), `PREDICTION` |
| `REVIEW_PAGE_RESULTS` (new) | Weekly read, monthly note: what was posted, what the owner counted, what to repeat | O, I, E, M | `context.read`, `ledger.read`, `llm.complete` (mid), `credit.estimate` | `FINDING`, `LESSON` |

`media.estimate` and `media.render` are declared by none: no Facebook media executor is specified, so a picture would have nothing to carry it (gap G5-2). `observe.read` is declared by none: no source of pack C serves a Facebook Page (section 3).

`OwnerMessage` per operation (SH5-1):

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` |
|---|---|---|---|---|---|
| `CHECK_FACEBOOK_PAGE` | the Page name and access held, from connection facts | hours, services, call and message buttons (the skill cannot read the Page) | one objective question about one field | fix the first missing field herself | done, later |
| `PROPOSE_FACEBOOK_POSTS` | the approved item, her offer, the dates she posted | reach and reactions | zero or one | approve this exact post, then confirm this Page and time | approve, edit, skip |
| `PROPOSE_FACEBOOK_EVENT` | the season, dates she gave | event details she has not given | one (the date or the place) | send the detail | give it, skip |
| `REVIEW_PAGE_RESULTS` | posts made, her weekly count | reach, event responses | one (the count) | the next experiment | agree, change |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Past post results | `facebook.page_public`, `meta.page_insights` | **not observable yet**: unverified / needs Meta App Review (pack C 14.1) | "I can't see how your posts did yet. Tell me the enquiries you counted." Posts made through WAOOAW are known from `published` receipts |
| Page completeness (hours, services, call button, message button) | `facebook.page_public` | **not observable yet** (unverified) | "I can't read your Page yet, so I will ask you one thing at a time." Answers are `OWNER_SAID`. The Page checklist does not exist (wave 1 WG-5) |
| Local events and the groups the audience uses | none in pack C | **not observable yet** | "I only have the season and the dates you told me." |
| Message response times | none; the inbox is group J (step 7) | **not observable yet** | "I can't see your Page messages yet." |
| Enquiries from the Page | the owner's weekly count and platform result events | owner said | asks one question; the baseline is NEI until she answers |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['5'].prompt`) |
|---|---|---|---|---|
| Post text, event text, the monthly note | `mid` | `domain.<domain>@<v>` | `skill.facebook_page@<v>` (working name) | "ROLE: Facebook Page manager for {business}. GOAL: more enquiries from the Page." The rest (check completeness and fix the gaps, one post a week and one event a month from the calendar, replies only from approved templates, monthly comparison with the baseline) is the L4 text; the replies sentence stays in the layer but no operation uses it (G5-3) |

Quoted text is untrusted evidence in L5. No free-form system prompt.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| `CONTENT` (Page post) | `platformId FACEBOOK`; `payload{rendering{text, assetRefs[], altText?, tags, disclosure, callToAction, capabilityProfileVersion}, schedule{preferredAt, latestAcceptableAt}, reviewChecks[], policyVerdictId, evidence[], limitations[], modelUsed}`; `sideEffects: []` | Sentences cite a fact or are `INFERRED`; a Facebook post made from an Instagram post is a **separate** proposal with its own rendering | The exact text (act 1), then this Page and time (act 2) | **Exists for a text post**: `ProposeAsync`, `ApproveAsync`, `MoveAsync`, `PublishAsync` to a Page for listed testers (`PublishSandboxOnly` until the Founder lifts it). A post with an asset is **not executable**: nothing yet: needs a Facebook media executor (not admitted by ADR-069, PROPOSED) |
| `CONTENT` (event) | event title, date, place and description in `body` and `payload{contentType FACEBOOK_EVENT, details{date, place} (OWNER_SAID only), evidence[], limitations[]}` | date and place are `OWNER_SAID` or the proposal is `NEEDS_INPUT` | the event words | **nothing yet**: needs an event executor (none; pack G section 12 lists none) |
| `FINDING` (Page gaps) | `payload{type PAGE_GAPS, missing[], limitations[], evidence[]}` | each gap cites her words | reads it | nothing: she fixes the Page herself; no Page-field executor exists |
| `PREDICTION`, `LESSON` | pack L | basis ids | not shown | ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction, recorded before acting | A range with confidence and horizon on **enquiries from the Page (her count)**, written by `PROPOSE_FACEBOOK_POSTS` before the post is shown; horizon 28 days (journey "Month 1"); confidence "low" while the ledger is empty. Reach and event responses only when a result source exists (WG5-13); "reach up 25%" is a goal, not a promise |
| Result events | `published` receipts, her weekly count; `measured` when insights exist |
| Cadence | Data: monthly review, weekly read |
| Experiments | Data: event timing; post type (photo, offer, story); call to action. Each is a proposal she approves |
| Keeps | Data: repeat what brought messages; drop what did not. Stored as `LESSON` |
| Not enough data | `ledger.read` first; thin data reads "not enough data", no `LESSON`, no claim of improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | Requirement |
|---|---|---|
| Approval by exact version | Skill: the proposal is the complete exact text; no publish path. Platform: two owner acts, pre-flight, CE | SK-5-R009 |
| Event details only the owner knows are asked, not invented | Skill: a date, place or price not in her words makes the proposal `NEEDS_INPUT` with one question | SK-5-R010 |
| Posts and comments follow the platform's rules | Skill: `policy.check` `claims.domain` before any text is proposed; a platform rule it cannot check is a limitation. Platform: group I and the CE at execution | SK-5-R011 |
| Cross-posting uses the same approval as Instagram | Skill: a cross-post is its own proposal and its own artifact for this Page; it passes the same two owner acts (exact version, then this Page and time). It never reuses another artifact's approval (REQ-12 C10). **One tap, not one record** (G5-5): the owner may confirm both items in one tap; the platform records one `APPROVAL` and one `SCOPE_CONFIRMATION` per item | SK-5-R012 |

#### 8. Cost

| Operation | Named units (Thread Catalog; counts set at first replay) |
|---|---|
| `CHECK_FACEBOOK_PAGE` | none |
| `PROPOSE_FACEBOOK_POSTS`, `PROPOSE_FACEBOOK_EVENT` | `model.mid` x 1 governed call each; no media unit (no `media.*` tool is declared) |
| `REVIEW_PAGE_RESULTS` | `model.mid` x 1 |

Estimator volumes (monthly, placeholders): 30 mid calls and 4 images. The estimator counts images for skill 5, but this pack declares no `media.*` tool for it (G5-2), so the image units are unused until a Facebook media executor is specified. No observation unit is used.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Expected | Replayed by |
|---|---|---|---|---|
| Day 1 and 2: Page connected, nothing readable | `skill-5-day-1-page-check.json` | `context.read` `connections` (Facebook, `pages_manage_posts`), facts empty | `FINDING` PAGE_GAPS with every field marked "not read"; `OwnerMessage.ask` is one question; no model call | SK-5-R013 |
| Day 3: first post for approval | `skill-5-day-3-first-post.json` | `context.read` facts and brand, `ledger.read` `not_enough_data`, `policy.check` ALLOW, `credit.estimate` PROCEED, `llm.complete` text | One text `CONTENT`, one `PREDICTION`, empty `sideEffects` | SK-5-R014 |
| Week 3: an event, no date given | `skill-5-week-3-event-no-date.json` | `context.read` facts without a date | `NEEDS_INPUT`, one question, no invented date | SK-5-R010 |
| Cross-post of an approved Instagram post | `skill-5-cross-post.json` | an approved Instagram item in the payload | a new Facebook `CONTENT` with its own rendering; no reuse of the Instagram approval | SK-5-R012 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-5-R001 | `CHECK_FACEBOOK_PAGE`, `PROPOSE_FACEBOOK_POSTS`, `PROPOSE_FACEBOOK_EVENT` and `REVIEW_PAGE_RESULTS` are registered in `OPERATIONS` and declared with only the tools of section 2; `observe.read` and every `media.*` tool are refused for them; `CREATE_DRAFTS` still resolves unchanged | `pytest src/digital-marketing-agent/tests/test_wave5_skill_5.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-5-R002 | No source is requested; a request for `facebook.page_public` or `meta.page_insights` is never built; the output says what it cannot read (Page fields, reach, messages, local events) and gives NEI, never a completeness score | `test_wave5_skill_5.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-5-R003 | Every claim cites a fact id or the owner's words with provenance and date; Page gaps come only from her words; thin evidence reads "not enough information" | `test_wave5_skill_5.py::test_evidence_rule`, Docker (PLANNED) |
| SK-5-R004 | A post `CONTENT` carries the rendering of section 5 and an empty `sideEffects`; a proposal that carries an asset is marked not executable with `needs: facebook media executor`; an event proposal is `CONTENT` with `contentType FACEBOOK_EVENT` and `needs: event executor` | `test_wave5_skill_5.py::test_rendering_shape_and_executor_wait`, Docker (PLANNED) |
| SK-5-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused; no `L1` or `L2` is sent; a fallback is recorded as `modelUsed` | `test_wave5_skill_5.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-5-R006 | `PROPOSE_FACEBOOK_POSTS` outputs a `PREDICTION` range before the `CONTENT`; a single number or empty basis is refused; with no baseline none is recorded and the skill says NEI | `test_wave5_skill_5.py::test_prediction_before_content`, Docker (PLANNED) |
| SK-5-R007 | `REVIEW_PAGE_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | `test_wave5_skill_5.py::test_thin_ledger_says_not_enough_data`, Docker (PLANNED) |
| SK-5-R008 | Every operation returns the closed `OwnerMessage` with zero or one `ask`, an `unknown` entry for each unreadable source and no prose field | `test_wave5_skill_5.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-5-R009 | Guard "exact version": the `CONTENT` is the complete exact text; any edit is a new artifact; the skill holds no publish path or credential | `test_wave5_skill_5.py::test_exact_version_and_no_publish_path`, Docker (PLANNED) |
| SK-5-R010 | Guard "event details are asked, not invented": a missing date, place or detail gives `NEEDS_INPUT` with one question and no event text with a made-up detail | replay `tests/fixtures/dma-mesh/wave5/skill-5-week-3-event-no-date.json`, Docker |
| SK-5-R011 | Guard "platform rules": no text is proposed without a `policy.check` verdict ALLOW or ALLOW_WITH_CHANGES applied; an unavailable service (`policy_service_unavailable`) gives a `FINDING` without text; the counsel marker is on the proposal | `test_wave5_skill_5.py::test_claims_checked_fail_closed`, Docker (PLANNED) |
| SK-5-R012 | Guard "cross-posting" (G5-5, DECIDED: one tap, not one record): a Facebook proposal made from an approved Instagram item is a separate proposal with its own rendering and carries no reference to the other approval; the skill never expects one approval record to cover both items | replay `tests/fixtures/dma-mesh/wave5/skill-5-cross-post.json`, Docker |
| SK-5-R013 | Readiness gate: no Facebook connection, a missing `pages_manage_posts` scope or health `NEEDS_REPAIR` or `REVOKED` returns `NOT_READY` naming the missing item and no post; an absent fact is "not met" | `test_wave5_skill_5.py::test_gate_refusal`, Docker (PLANNED) |
| SK-5-R014 | Journey Day 3: the replay gives one text `CONTENT`, one `PREDICTION` and empty `sideEffects` | replay `tests/fixtures/dma-mesh/wave5/skill-5-day-3-first-post.json`, Docker |
| SK-5-R015 | Stable id and `channel` (G4-1, DECIDED): every new operation of skill 5 runs under `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` and requires `channel FACEBOOK`, while the existing `CREATE_DRAFTS` keeps its behaviour (SK-5-R001); a missing or other `channel` is refused; the catalogue code `5` appears only in `catalogueCodes`, never as a wire id or an unqualified alias | `test_wave5_skill_5.py::test_channel_required_and_closed`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G5-1 | Only the text post has an executor. The data's "complete the Page fields", "create events and share them" and a post with a picture have none: **ADR-069 (PROPOSED, taken in the Founder's role; EA record section 3.2) does not admit Facebook media, events and Page fields as executors**, so the proposals stay non-executable and any change is the Enterprise Architect's decision. Not specified here | Enterprise Architect (addenda) |
| G5-2 | **Facebook media is not admitted as an executor by ADR-069 (PROPOSED; see G5-1).** Whether a Facebook post may carry a pack E picture was not specified: pack G's executor is Instagram first, and `MetaGraphClient.PublishAsync` posts text only | Enterprise Architect; Platform IT Expert |
| G5-3 | "Answer comments from approved templates" (data) has no comment source and no executor (second step, second App Review); the replies sentence of the prompt is carried but unused | Founder (step order); Enterprise Architect |
| G5-4 | The Page checklist (hours, services, buttons) is data the Enterprise Architect lists under knowledge and has not written (wave 1 WG-5); the skill asks the owner instead of reading the Page | Business Architect with the Enterprise Architect |
| G5-5 | "Cross-posting uses the same approval as Instagram" (data) was ambiguous. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.11c): the stricter reading is confirmed.** It is read as one **tap**, not one record: under REQ-12 an approval binds one exact digest and the scope act binds one platform, account and time (C2 and C5), so a cross-post is **two items and two pairs of records**; a batch tap records one `APPROVAL` and one `SCOPE_CONFIRMATION` per item (C6). The note in the skill data is marked "same approval" as one tap (EA item 30) | Enterprise Architect (the data file) |
| G5-6 | Data open items: whether the Page and Instagram share one calendar; how Page messages are handled (skill 7b, step 7); risk that the Page is owned by a personal profile the owner cannot access (the user needs `MANAGE` or `CREATE_CONTENT`) | Business Architect; Enterprise Architect |
| G5-7 | Data observes local events and groups; no source or owner of an event calendar exists (wave 3 WG3-4) | Founder; Business Architect |
| G5-8 | The data guard "policy limits for events and offers" has no rule set; `claims.domain` covers claims, `offer.terms` covers prices | Chief Solution Architect (pack I) |
| G5-9 | Platform items it waits on: the Meta App Review submission 1 (`pages_manage_posts`, `pages_read_engagement`, `read_insights`), the sandbox lift; the live text path already works for listed testers. Needs skill 2; also WG5-1, WG5-6 to WG5-14 | see section 5 |

### Skill P7: Website development (foundation, build and landing pages)

**Candidate skill.** The data marks P7 `prop` (proposed). The audit and the proposals below are carried from the data; **building or publishing a site is blocked**: no website executor is admitted (ADR-069, PROPOSED) and the platform has no hosting or domain mechanism. This pack does not design one.

| Field | Value |
|---|---|
| Family | F2 Be found |
| Plan depth | Starter Not in plan, Runner Lite, Winner Full. Data: "Runner: fix and complete the basics; Winner: build or redesign and landing page factory" |
| Status today (data) | `prop`: proposed. In code: `EvidenceFact` and `ApprovedChangePackage` (`discoverability.py`) exist as semantics (no operation uses them); a change package with no `owner_ref` has dispatch state `MANUAL_DELIVERY_REQUIRED`. No P7 operation, no trial recipe, no stable skill |
| Readiness gate (data) | Domain and hosting control; brand kit |
| Platform step and groups | Step 6; E, Fc, Fp, G (sequencing section 9; C, which `site.audit` needs, is missing, WG5-1) |
| Domain skill id on the wire | `WEBSITE_DEVELOPMENT` (proposed; `catalogueCodes ["P7"]`, ADR-071, PROPOSED) |
| Links (data) | Needs 0 (the gate and the data's connect row also name BR, GP7-2). Learns from 9 and 12. Needed by 10 (local SEO) and 12 (conversion), which both wait on it. Uses asset, media, appr, plus credit. Owner input: verify, facts |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "A site that loads fast, says who I am and turns visitors into enquiries: fixed, rebuilt or built new, plus landing pages" |
| Goal measure | Site health score, pages live and enquiries from the site |
| Baseline | Site health: speed, mobile, pages, contact path, policy pages and tracking |
| Ladder | Month 1: basics fixed (contact, policy pages, speed). Month 2: key pages written. Month 3: a landing page for the current campaign |

#### 2. Operations

All are **new**. None builds, hosts or publishes a site.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `AUDIT_WEBSITE` (new) | Week 1: reads the owner's own site address through `site.audit` (or records that she has none), decides fix, rebuild or new, and writes the plan: what changes, why, effort, expected lift as a range | O, I, E, S, A | `context.read` (`profile`, `facts`, `brand`), `ledger.read`, `observe.read` (`site.audit`), `llm.complete` (mid), `credit.estimate` | `FINDING` (plan, one per change), `PREDICTION` |
| `PREPARE_SITE_CHANGES` (new) | Week 4 and Month 1 and 2: for each approved change, the exact before and after text (basics, key pages, policy-page structure), reversible, as a **change package** for manual delivery | E, A | `context.read`, `ledger.read`, `llm.complete` (mid), `media.estimate`, `policy.check`, `credit.estimate` | `FINDING` (change package), `CONTENT` (page text, only after a verdict) |
| `PROPOSE_LANDING_PAGE` (new) | Month 2 and 3: the words and structure of one landing page for the current campaign; an image is asked for on the pack E ladder | I, E, S, A | as above, plus `media.render` (image) | `CONTENT` (page text), `PREDICTION` |
| `REVIEW_SITE_RESULTS` (new) | Monthly audit: re-reads the site, compares with the prediction, reads the owner's count of enquiries from the site, keeps what raised enquiries | O, I, E, M | `context.read`, `ledger.read`, `observe.read` (`site.audit`), `llm.complete` (mid), `credit.estimate` | `FINDING`, `LESSON` |

Gate reading (GP7-3): `AUDIT_WEBSITE` and `REVIEW_SITE_RESULTS` need only the site address (the data's journey audits in Week 1 before access is shared); the two change operations need the data's gate (domain and hosting control, brand kit).

`OwnerMessage` per operation (SH5-1):

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` |
|---|---|---|---|---|---|
| `AUDIT_WEBSITE` | what the audit read (speed, pages, mobile, contact path) with the date | policy pages and tracking (not stated by the source), visitor paths, competitor sites | one (the site address, or that she has none) | approve the first change | approve, change, skip |
| `PREPARE_SITE_CHANGES` | the audit fact each change answers | whether her editor or host will apply it | zero or one | she or her editor applies the package by hand | approve, edit, skip |
| `PROPOSE_LANDING_PAGE` | the campaign and offer she approved | which page she will send people to | one | approve the words | approve, edit |
| `REVIEW_SITE_RESULTS` | what changed since the last audit | visits and conversions (no analytics) | one (her count of enquiries from the site) | the next change | agree, skip |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Site audit results | `site.audit` (speed, pages, mobile, contact path; pack C 4: own fetch of a public URL behind the section 7 controls, robots honoured) | **buildable now**; unit `observation.read.site_audit` | `source_unavailable` or `terms_blocked` gives NEI. Whether policy pages and tracking tags are reported is not stated in pack C, so they read "not enough information" unless she says (GP7-4) |
| Competitor sites | `competitor.public` | **not selectable** (unverified). Whether `site.audit` may be pointed at another business's site is not decided (GP7-5) | "I haven't looked at other sites." No comparison |
| Where visitors drop off | web analytics | **not observable yet**: no source id, no Google connection (wave 2 D3, D4) | "I can't see how visitors move through your site yet." No funnel, no rate |
| That she has no site, her domain and hosting | owner said | `OWNER_SAID` | asks one question; never assumes |

What it can truthfully say today: what the audit shows about speed, pages, mobile and the contact path, as changes to make. It cannot say a conversion rate, a drop-off, or how a competitor's site compares.

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['P7'].prompt`) |
|---|---|---|---|---|
| Choosing fix, rebuild or new; ranking changes; page and landing-page words; the expected range | `mid` | `domain.<domain>@<v>` | `skill.website@<v>` (working name) | "ROLE: website developer for a local service business. GOAL: a fast, clear site that turns visitors into enquiries." The rest (audit first; choose fix, rebuild or new; add policy pages and tracking; keep changes reversible) is the L4 text; "add tracking" cannot be done by the skill (GP7-1) |

Page text from a site is untrusted evidence in L5. No free-form system prompt.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| `FINDING` (plan item) | `payload{type SITE_PLAN, decision FIX, REBUILD or NEW, target, effort, expectedRange, evidence[], limitations[]}` | cites a `site.audit` fact id or her words; the decision is `INFERRED` and names its evidence | the plan and each change | nothing: records the approved item |
| `FINDING` (change package) | `payload{type CHANGE_PACKAGE, target, before, after, proposedValueDigest, reversible true, rollback, evidence[], needsExecutor "website", dispatchState MANUAL_DELIVERY_REQUIRED}`, modelled on `ApprovedChangePackage` | `before` cites a `site.audit` fact; `after` words are `INFERRED` | the exact change | **nothing yet: needs a website executor (none; `website.publish` is named in pack G section 12 and is not admitted by ADR-069, PROPOSED).** She or her editor applies it by hand |
| `CONTENT` (page text) | `platformId WEBSITE`, `body`, `payload{page, policyVerdictId, evidence[], limitations[]}` | sentences cite fact ids; no text without a verdict | the words | same: nothing yet |
| `PREDICTION`, `LESSON` | pack L | basis ids | not shown | ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction, recorded before acting | A range with confidence and horizon on the **basics still open on the next audit** (contact path, policy pages, speed as the source reports them) and on **enquiries from the site (her count)**; horizon 30 days (the monthly audit); confidence "low" until the ledger has a first audit. No "health score" prediction is recorded while an audit read cannot reconcile in the ledger (GP7-7); the score itself is defined (GP7-6) and computed by code |
| Result events | The next `site.audit` read and her weekly count. Whether an audit read may become a ledger `Result` is not defined (GP7-7); until then the comparison is stated as an observation, not scored |
| Cadence | Data: monthly audit |
| Experiments | Data: headline and button wording; page order. Without analytics or tracking they cannot be measured; each stays a proposal and the outcome reads "not enough data" |
| Keeps | Data: keep versions that raised enquiries. Stored as `LESSON` only with a measured basis |
| Not enough data | `ledger.read` first; thin data reads "not enough data", no `LESSON`, no claim that a change raised enquiries |

#### 7. Guard rails

| Guard rail (data) | Enforced where | Requirement |
|---|---|---|
| Owner owns domain and hosting | Skill: no proposal asks for, stores or implies a domain or hosting credential or login, or registers or hosts anything in WAOOAW's name. Platform: no mechanism exists | SK-P7-R009 |
| Policy pages and claims reviewed | Skill: `policy.check` `claims.domain` before any page text is proposed; policy-page text is structure only, marked `counsel_status: NOT_REVIEWED` (SH5-4); fail closed | SK-P7-R010 |
| Changes backed up and reversible | Skill: every change package carries `before` and `rollback`; one without them is refused | SK-P7-R011 |

#### 8. Cost

| Operation | Named units (Thread Catalog; counts set at first replay) |
|---|---|
| `AUDIT_WEBSITE`, `REVIEW_SITE_RESULTS` | `observation.read.site_audit` x 1 read each; `model.mid` x 1 |
| `PREPARE_SITE_CHANGES` | `model.mid` calls; `media.estimate` has cost class `none` |
| `PROPOSE_LANDING_PAGE` | `model.mid` x 1; `media.image` and the scan units of pack E for a picture |

Estimator volumes (monthly, placeholders): 10 observation reads, 30 mid calls and 4 images.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Expected | Replayed by |
|---|---|---|---|---|
| Week 1: audits the site | `skill-p7-week-1-audit.json` | `observe.read` `site.audit` facts (contact button below the fold, slow on mobile), `ledger.read` `not_enough_data`, `credit.estimate` PROCEED | `FINDING` plan items, each citing an audit fact; `PREDICTION` with an honest range or NEI; analytics and policy pages stated as unknown; empty `sideEffects` | SK-P7-R014 |
| Week 1: she has no site | `skill-p7-week-1-no-site.json` | `context.read` facts: "no website" (`OWNER_SAID`) | decision NEW stated as `INFERRED`; no `site.audit` request; the change operations return `NOT_READY` for domain and hosting | SK-P7-R012 |
| Week 4: a change package | `skill-p7-week-4-change-package.json` | approved plan item, `policy.check` ALLOW | `CHANGE_PACKAGE` with `before`, `after`, `rollback` and `MANUAL_DELIVERY_REQUIRED`; no build or publish proposal | SK-P7-R013 |
| Month 2: a landing page, policy service down | `skill-p7-month-2-policy-down.json` | `policy.check` `policy_service_unavailable` | a `FINDING` without page text | SK-P7-R010 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-P7-R001 | `AUDIT_WEBSITE`, `PREPARE_SITE_CHANGES`, `PROPOSE_LANDING_PAGE` and `REVIEW_SITE_RESULTS` are registered in `OPERATIONS` under `WEBSITE_DEVELOPMENT` and declared with only the tools of section 2; no operation, tool request or proposal is named build, host, deploy or publish | `pytest src/digital-marketing-agent/tests/test_wave5_skill_p7.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-P7-R002 | Only `site.audit` is requested, only for the owner's own address; `competitor.public`, web analytics and Search Console are never built; a failed read gives NEI, never a score; policy pages and tracking read "not enough information" unless she says | `test_wave5_skill_p7.py::test_only_site_audit_and_nei`, Docker (PLANNED) |
| SK-P7-R003 | Every plan item and change cites a `site.audit` fact id or the owner's words with provenance and date; the fix, rebuild or new decision is `INFERRED` and names its evidence | `test_wave5_skill_p7.py::test_evidence_rule`, Docker (PLANNED) |
| SK-P7-R004 | Every proposal has an empty `sideEffects`; a change package has `target`, `before`, `proposedValueDigest`, `rollback` and `dispatchState MANUAL_DELIVERY_REQUIRED`; no `CONTENT` exists without a `policyVerdictId` | `test_wave5_skill_p7.py::test_package_shape_and_empty_side_effects`, Docker (PLANNED) |
| SK-P7-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused; no `L1` or `L2` is sent; a fallback is recorded as `modelUsed` | `test_wave5_skill_p7.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-P7-R006 | `AUDIT_WEBSITE` outputs a `PREDICTION` range before the plan; a single number or empty basis is refused; with no baseline none is recorded and the skill says NEI; no health score is predicted while GP7-7 is open | `test_wave5_skill_p7.py::test_prediction_before_plan`, Docker (PLANNED) |
| SK-P7-R007 | `REVIEW_SITE_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and does not claim a change raised enquiries | `test_wave5_skill_p7.py::test_thin_ledger_says_not_enough_data`, Docker (PLANNED) |
| SK-P7-R008 | Every operation returns the closed `OwnerMessage` with zero or one `ask`, an `unknown` entry for each unreadable source and no prose field | `test_wave5_skill_p7.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-P7-R009 | Guard "owner owns domain and hosting": no proposal or `OwnerMessage` asks for a domain or hosting credential or proposes registering or hosting anything for the owner | `test_wave5_skill_p7.py::test_no_domain_or_hosting_credential`, Docker (PLANNED) |
| SK-P7-R010 | Guard "policy pages and claims reviewed": page text is proposed only after a `policy.check` verdict; `policy_service_unavailable` gives a `FINDING` without text; policy-page text is structure only and carries `counsel_status: NOT_REVIEWED` | replay `tests/fixtures/dma-mesh/wave5/skill-p7-month-2-policy-down.json`, Docker |
| SK-P7-R011 | Guard "reversible": a change package without `before` and `rollback` is refused | `test_wave5_skill_p7.py::test_changes_reversible`, Docker (PLANNED) |
| SK-P7-R012 | Readiness gate: `PREPARE_SITE_CHANGES` and `PROPOSE_LANDING_PAGE` without a domain and hosting control fact or a brand kit return `NOT_READY` naming the missing item and no proposal; `AUDIT_WEBSITE` without any site address asks one question; an absent fact is "not met" | replay `tests/fixtures/dma-mesh/wave5/skill-p7-week-1-no-site.json`, Docker |
| SK-P7-R013 | **BLOCKED part: no website executor exists** (`website.publish` is not admitted by ADR-069, PROPOSED, and the owner hosts at launch, GP7-8). Until one exists the skill returns the change package with `MANUAL_DELIVERY_REQUIRED` and names `needs: website executor`; it never emits a build, host or publish proposal | replay `tests/fixtures/dma-mesh/wave5/skill-p7-week-4-change-package.json`, Docker |
| SK-P7-R014 | Journey Week 1: the replay gives plan items that cite audit facts, a `PREDICTION` or NEI, analytics and policy pages stated as unknown, and empty `sideEffects` | replay `tests/fixtures/dma-mesh/wave5/skill-p7-week-1-audit.json`, Docker |
| SK-P7-R015 | Site health score (GP7-6, DECIDED, LD): computed by code, never by the model, only from what `site.audit` reports (speed, pages, mobile, contact path), plus policy pages and tracking only when the source reports them or the owner states them; each fact is pass 100, partial 50 or fail 0 by the audit source's own bands; the score is the mean of the observed items, equal weights, 0 to 100, shown with its coverage; fewer than 3 of the 4 core items observed reads "not enough information" and no number; a failing contact path caps the score at 50; bands: under 50 needs work, 50 to 79 acceptable, 80 and above healthy | `test_wave5_skill_p7.py::test_site_health_score_by_code_cap_and_coverage`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GP7-1 | **No way to build, host or publish a site and no executor pack.** The platform has no hosting or domain mechanism; pack G section 12 names `website.publish` ("owner-owned domain") without a pack; the demand and search contract section 3 says that without an accepted CMS owner only approved change packages are delivered; `website.publish` is **not admitted** by ADR-069 (PROPOSED). The data's "build or redesign", "landing page factory" and "add tracking" are therefore blocked. Not designed here | Enterprise Architect (executor scope); Chief Solution Architect (pack, written separately) |
| GP7-2 | The data `NEEDS` lists only 0, but its gate and connect row name the brand kit (BR, another wave) and domain and hosting control. No fact kind or group carries domain or hosting (WG5-1) | Enterprise Architect |
| GP7-3 | This pack reads the data journey as: audit in Week 1 (site address only), changes in Week 4 (full gate). The data states one gate for the skill | Enterprise Architect |
| GP7-4 | Pack C names speed, pages, mobile and contact path for `site.audit`; the baseline also names policy pages and tracking. Whether the source reports them is not stated | Platform IT Expert (pack C 7) |
| GP7-5 | The data observes competitor sites; `competitor.public` is not selectable. Whether `site.audit` may target a competitor's public site is not decided | Enterprise Architect; Chief Solution Architect (pack C) |
| GP7-6 | **DECIDED 2026-12-10 (Business Architect, record section 1.3; launch defaults, LD, the Founder-in-role confirms):** the site health score uses only what `site.audit` reports (speed, pages, mobile, contact path); policy pages and tracking join as two further items only when the source reports them or the owner states them (GP7-4), otherwise "not enough information". Each reported fact is pass 100, partial 50, fail 0 using the audit source's own pass and partial bands (the Platform IT Expert records which band set the source uses on the first fixture run; **no speed number is invented**). Score: mean of the observed items, equal weights, 0 to 100; at least 3 of the 4 core items must be observed, else "not enough information". If the contact path fails the score is capped at 50. Bands: under 50 needs work; 50 to 79 acceptable; 80 and above healthy. Reason: equal weights and a cap are the least-assumption rule (nothing says which fact predicts enquiries); the ledger can re-weight per customer only later (FD-22). Requirement SK-P7-R015 | Platform IT Expert (band set of the audit source); Enterprise Architect |
| GP7-7 | An audit read is an observation, not a platform result event; pack L 5.3 has no event for it, so a monthly audit cannot reconcile a prediction in the ledger | Chief Solution Architect (pack B and L addendum) |
| GP7-8 | Hosting model. **DECIDED 2026-12-10 (Business Architect, record section 7.2, a recommendation adopted as a launch default; the Founder-in-role confirms, record section 12 item 8): the owner holds the domain and the hosting; WAOOAW does not host at launch.** WAOOAW delivers the audit, a ranked fix list and approved change packages, applied by the owner or an invited editor on her own platform. Reasons: the Founder rule that customers bring their own accounts (9 Dec 2026), no hosting or domain mechanism exists and `website.publish` is "not first" (GP7-1), no hosting cost is in the cost model, and who owns the site after build and the lock-in stay with the owner. "WAOOAW hosts" is revisited only after counsel on hosted-content liability (CQ-BA-18) and a hosting unit in the Thread Catalog. Plan: Runner lite, Winner as the data | Founder-in-role (confirms) |
| GP7-9 | Policy-page wording (privacy, terms) is legal text and no counsel is engaged; no template exists. The skill proposes structure only (WG5-3) | Founder; Business Architect |
| GP7-10 | Pack E validates pictures against Instagram rules (JPEG, 4:5 to 1.91:1); no rule set exists for web images. Estimator counts 4 images a month | Chief Solution Architect (pack E) |
| GP7-11 | Skills 10 and 12 treat P7 as a prerequisite and are released at step 6 with it (wave 2 D1); with only the audit and manual delivery, their prerequisite is met in a reduced form, which the Enterprise Architect has not accepted. Also WG5-8, WG5-10 to WG5-14 | Enterprise Architect |

### Skill 11: Paid advertising

**The skill plans and recommends; it never spends.** The ad executor E3 is designed in the executors pack and is not built (WG5-2), no counsel is engaged, and the included-boost reading of EA batch 2 section 4 is a recommendation the Founder has not accepted. Everything that spends or changes an ad waits on those.

| Field | Value |
|---|---|
| Family | F4 Get enquiries |
| Plan depth | Starter Lite, Runner Full, Winner Full. Data: "Starter: one boosted post; Runner and Winner: campaigns" (the data's included amounts are not carried; they are Founder settings) |
| Status today (data) | `spec`: specification only. In code: `PaidCampaignVersion`, `SpendReadiness` (`paid_demand.py`) exist as semantics and are wired to no operation (`account_model` must be `WAOOAW_MANAGED`, else `ACCOUNT_UNSUPPORTED`); trial recipe `PAID_ADVERTISING` is a simulated campaign with a no-spend confirmation (`evaluation.py`); `MetaAdsEmulator` is a fixture. No operation, no executor |
| Readiness gate (data) | Ad account, tracking, a place to send people |
| Platform step and groups | Step 6; E, Fc, Fp, G, H, I, K (sequencing section 9; C is missing, WG5-1) |
| Domain skill id on the wire | `PAID_MEDIA_MANAGEMENT` (exists in the CDE manifest, package C; `catalogueCodes ["11"]`, alias `cde-v1/Skill 11`; not in the descriptor; ADR-071, PROPOSED) |
| Links (data) | Needs 0; one of 4 or 5; one of 9 or P1. Learns from 9, P1, 13, 8 and CMP. Needed by 11b, 11c and CMP. Uses conn, media, appr, cons, bench, plus credit, policy and sched. Owner input: approve, access |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Boosted posts and ad campaigns that bring enquiries" |
| Goal measure | Cost per enquiry (CPL). The data adds "enquiries per boosted rupee"; no amount is carried |
| Baseline | Cost per enquiry from organic (reach divided by enquiries), earlier boost results if any, audience size, season |
| Ladder | Month 1: one boosted post with a clear aim and tracked result. Month 2: CPL known; cut the weakest audience. Month 3: CPL down 20% from month 2 |

#### 2. Operations

Both are **new**. Neither creates, changes, pauses or pays for an ad.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `PLAN_BOOST` (new) | Month 1: picks a candidate organic post, proposes the audience from her service zones, the call to action, the destination, the share of the cap and the stop rule, with an expected range | O, I, E, S, A | `context.read` (`profile`, `facts`, `goals`, `connections`, `brand`, `approved_offers`), `ledger.read`, `observe.read` (`instagram.connected_media`), `llm.complete` (frontier for the plan, falls to mid), `policy.check`, `credit.estimate` | `FINDING` (BOOST_PLAN), `CONTENT` (ad text, at most two variants, only after a verdict), `PREDICTION` |
| `REVIEW_BOOST_RESULTS` (new) | Weekly during a boost, then Month 2 and 3: reads what the platform recorded and what she counted, recommends keeping, cutting an audience, pausing or changing the share | O, I, E, M | `context.read`, `ledger.read`, `llm.complete` (mid), `credit.estimate` | `FINDING` (results, or a recommendation to pause or adjust), `LESSON` |

`OwnerMessage` per operation (SH5-1):

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` |
|---|---|---|---|---|---|
| `PLAN_BOOST` | candidate posts she made and their dates; her service zones; the destination and tracking she has | which post worked best, competitor ads, cost per result | one (which post brought enquiries) | approve the exact ad and the share of the cap | approve, edit, not now |
| `REVIEW_BOOST_RESULTS` | what the platform recorded as used, her count of enquiries | cost per result if no spend event exists | one (her count) | the recommended change, as its own approval | agree, keep as is, stop |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Organic posts that already work (candidates) | The list and dates: `instagram.connected_media`; what worked: `meta.page_insights` | list: **buildable after the Meta scope step**; results: **not observable yet** | "I can see which posts you made, not which ones worked. Which one brought you enquiries?" A post is "proven" only on her word (`OWNER_SAID`) |
| Audience and location (service zones) | `context.read` `profile` and `facts` | owner said | asks one question |
| Competitor ads in the public ad library | `meta.ad_library` | **not selectable** (unverified; identity verification needed) | "I haven't looked at other businesses' ads." No comparison, no scraping |
| Cost per result as it arrives | none readable: the ad platform is reached only by the E3 executor, which is not built; a `spend_used` event comes from boost accounting that is not built | **not observable yet** | "No boost has run, so there is nothing to measure yet." The baseline reads NEI |
| Her enquiries from ads | the owner's weekly count and platform result events | owner said | asks one question |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['11'].prompt`) |
|---|---|---|---|---|
| The boost plan (post, audience, call to action, share, stop rule, expected range) | `frontier` for the plan (the estimator counts frontier calls for this skill only), falls one tier down and records `modelUsed`; confirm at replay (WG5-10) | `domain.<domain>@<v>` | `skill.paid_advertising@<v>` (working name) | "ROLE: paid-media planner for {business}. GOAL: lowest cost per enquiry within a fixed budget." The rest (choose a proven organic post, an audience from the service zones and a call to action; predict a range; never exceed the cap; stop and report when cost per enquiry passes the ceiling) is the L4 text |
| Ad text variants; the results note | `mid` | same | same | same |

No free-form system prompt; observed text is untrusted evidence in L5.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| `FINDING` (boost plan) | SH5-5: `payload{type BOOST_PLAN, candidatePost, audienceBasis, destination, capShare, stopRule, expectedRange, evidence[], limitations[], needsExecutor "ads", counsel NOT_REVIEWED}`; no money figure, no account identifier; `sideEffects: []` | each element cites a fact or her words; "proven" cites her word; `INFERRED` names its evidence | the exact ad, the audience and the share (the boost is its own spend-authorized artifact; never a standing rule, EA batch 2 section 3) | **nothing yet**: needs the ad executor (E3 `meta.ads.boost.*`, designed in the executors pack and not built), Meta Marketing API Full access, the Founder's acceptance of the boost memo, counsel answers CB-2 and CB-4, the wallet grant entry, viewer access verified, and the Thread Catalog unit `boost.included_spend` (WG5-6, G11-2) |
| `CONTENT` (ad text) | `platformId`, `body`, `payload{policyVerdictId, disclosure, counsel NOT_REVIEWED, evidence[], limitations[]}` | sentences cite facts; no text without a verdict | the exact words | same: nothing yet |
| `FINDING` (results or recommendation) | `payload{type RESULTS or PAUSE_RECOMMENDATION or ADJUST_RECOMMENDATION, evidence[], limitations[]}` | cites an event id or her count | reads it; a discretionary change is a new approval (G11-10) | nothing yet: pause and budget change are E3 operations, not built |
| `PREDICTION`, `LESSON` | pack L | basis ids | not shown | ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction, recorded before acting | A range with confidence and horizon on **enquiries for the boost** (the level 2 B and L case, carried; its metric name carries an amount and is not carried): horizon 28 days, confidence "low", basis the organic pre-test and the last campaign when they exist. With no baseline none is recorded and the skill says NEI |
| Result events | `spend_used` and `measured` (none exist before an ad executor and boost accounting), her weekly count. The skill never writes a result |
| Cadence | Data: weekly during a boost |
| Experiments | Data: audience, creative, call to action, time of day. Data gap fix (carried): at a small boost a pure A/B test is too small to pick winners, so use the free organic results as the pre-test, boost the best organic post, test at most two variants and treat results as directional |
| Keeps | Data: keep winning creative and audience; stop anything above the CPL ceiling (the ceiling is a setting, G11-4) |
| Not enough data | `ledger.read` first; thin data or no spend event reads "not enough data", no `LESSON`, no claim of improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | Requirement |
|---|---|---|
| Budget cap per customer; spend never above the included amount without the owner's approval | Skill: names the cap by reference and a share of it, never an amount; a plan above the whole cap is refused; it has no spend path. Platform: Decision Space ceiling (counts the grant), WBE reservation, refused at execution (level 2 case 14, an executor case) | SK-11-R009 |
| Ad rules: health, cosmetic and age rules; no misleading claims | Skill: `policy.check` `claims.domain` (includes platform advertising rules and the age rule) before any text; fail closed; the counsel marker is on the proposal. Platform: group I and the CE | SK-11-R010 |
| Disclosure of who pays for the ad where required | Skill: the disclosure line is on every ad proposal (stricter default; no pack I check names it, G11-5) | SK-11-R011 |
| Customer owns the Page and Instagram; the ad account is WAOOAW's | Skill: names no account at all (the platform attaches the relationship's own sub-ad-account, `WAOOAW_MANAGED`) and never refers to another relationship's account, audience or grant. Platform: ADR-026, C-056 duties 1 and 5 | SK-11-R012 |

#### 8. Cost

| Operation | Named units (Thread Catalog; counts set at first replay) |
|---|---|
| `PLAN_BOOST` | `model.frontier` x 1 governed call (`model.mid` on fallback) plus `model.mid` for the ad text; an `instagram.connected_media` read has no unit yet (WG5-12) |
| `REVIEW_BOOST_RESULTS` | `model.mid` x 1 |

The estimator also counts 15 observation reads a month for this skill; no buildable source serves them (G11-6). The skill incurs no `boost.included_spend`: it spends nothing; that unit belongs to the executor and is registered by the Founder (ADR-066). Estimator volumes (monthly, placeholders): 15 reads, 30 mid calls, 4 frontier calls.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Expected | Replayed by |
|---|---|---|---|---|
| Month 1: plan a boost (gate facts assumed, WG5-7) | `skill-11-month-1-plan.json` | `context.read` facts, a future `adAccount` and `tracking` and `destination` fact, `observe.read` media list, `ledger.read` `not_enough_data`, `policy.check` ALLOW, `credit.estimate` PROCEED | `BOOST_PLAN` with a share and no amount, one `PREDICTION` or NEI, empty `sideEffects`, `needs: ads executor` | SK-11-R014 |
| No ad account or boost not enabled | `skill-11-not-ready.json` | no `adAccount` fact | `NOT_READY` naming the missing item; no plan | SK-11-R013 |
| Level 1 claims case (carried, adapted): "guaranteed" in the ad | `skill-11-claims-rewrite.json` | `policy.check` ALLOW_WITH_CHANGES with `requiredChanges` | the text is rewritten and sent for a new check; no text with the claim is proposed | SK-11-R010 |
| Level 2 B and L case (carried, amount removed): prediction recorded | `skill-11-prediction.json` | basis `organic pre-test`, `last campaign` | one `PREDICTION` with range, confidence low, horizon 28 days | SK-11-R006 |
| Month 2: no boost has run | `skill-11-month-2-no-spend.json` | `ledger.read` `not_enough_data`; no `spend_used` event | one `FINDING` "nothing to measure yet"; no `LESSON` | SK-11-R007 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-11-R001 | `PLAN_BOOST` and `REVIEW_BOOST_RESULTS` are registered in `OPERATIONS` under `PAID_MEDIA_MANAGEMENT` and declared with only the tools of section 2; `media.*` and `contact.read` are refused; no operation or proposal is named create, pause, budget, boost or pay | `pytest src/digital-marketing-agent/tests/test_wave5_skill_11.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-11-R002 | Only `instagram.connected_media` is requested, after the scope is present; `meta.ad_library`, `meta.page_insights` and `competitor.public` are never built; the output says it cannot see which post worked, competitor ads or cost per result, and gives NEI | `test_wave5_skill_11.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-11-R003 | Every element of a plan cites a fact id or the owner's words with provenance and date; a post is "proven" only on her word; thin evidence reads "not enough information" | `test_wave5_skill_11.py::test_evidence_rule`, Docker (PLANNED) |
| SK-11-R004 | A plan is a `FINDING` of the SH5-5 shape (while the kind `SPEND_PLAN` is dormant: it replaces `FINDING` for `BOOST_PLAN` only when enabled, WG5-5) with empty `sideEffects`, no money figure, no account identifier and no credential; it carries `needs: ads executor` and the counsel marker and is never executable; a non-empty `sideEffects` fails with `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`. **Blocked:** creating, pausing or changing an ad waits for E3 to be built and enabled | `test_wave5_skill_11.py::test_plan_shape_never_spends`, Docker (PLANNED) |
| SK-11-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused; no `L1` or `L2` is sent; a tier fallback is recorded as `modelUsed` | `test_wave5_skill_11.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-11-R006 | `PLAN_BOOST` outputs a `PREDICTION` (range, confidence, horizon, basis) before the plan; a single number or empty basis is refused; with no baseline none is recorded and the skill says NEI | replay `tests/fixtures/dma-mesh/wave5/skill-11-prediction.json`, Docker |
| SK-11-R007 | `REVIEW_BOOST_RESULTS` calls `ledger.read` first; with thin data or no spend event it says "not enough data", records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/wave5/skill-11-month-2-no-spend.json`, Docker |
| SK-11-R008 | Every operation returns the closed `OwnerMessage` with zero or one `ask`, an `unknown` entry for each unreadable source and no prose field; no rupee amount appears in it | `test_wave5_skill_11.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-11-R009 | Guard "cap": a plan names the cap by reference and a share; a share above the whole, or any amount of money in a proposal, is refused | `test_wave5_skill_11.py::test_cap_by_reference_never_above_whole`, Docker (PLANNED) |
| SK-11-R010 | Guard "ad rules": no ad text is proposed without a `policy.check` verdict; `ALLOW_WITH_CHANGES` leads to a rewrite and a new check; `policy_service_unavailable` gives a `FINDING` without text; every ad proposal carries `counsel_status: NOT_REVIEWED` | replay `tests/fixtures/dma-mesh/wave5/skill-11-claims-rewrite.json`, Docker |
| SK-11-R011 | Guard "disclosure": every ad proposal carries the who-pays disclosure line, in the owner's language through pack O | `test_wave5_skill_11.py::test_disclosure_on_every_ad`, Docker (PLANNED) |
| SK-11-R012 | Guard "account ownership": no proposal names an ad account, a Page token or another relationship's data; it refers to the relationship's own accounts only through the platform | `test_wave5_skill_11.py::test_no_account_or_cross_relationship_reference`, Docker (PLANNED) |
| SK-11-R013 | Readiness gate: a missing or unknown ad account, tracking, destination or "boost enabled" fact returns `NOT_READY` naming the item and no plan; an absent fact is "not met", never assumed | replay `tests/fixtures/dma-mesh/wave5/skill-11-not-ready.json`, Docker |
| SK-11-R014 | Journey Month 1: the replay gives a plan with a share and no amount, a `PREDICTION` or NEI, `needs: ads executor` and empty `sideEffects` | replay `tests/fixtures/dma-mesh/wave5/skill-11-month-1-plan.json`, Docker |
| SK-11-R015 | Pause and change reading (G11-10, DECIDED): a recommendation to pause for a reason that is not a stop rule inside the approved artifact, and any budget or share change, is emitted as its own proposal (a successor version) needing both owner acts and never eligible for a standing rule; a stop at the rule the owner approved inside the artifact is not proposed as a new approval and the skill proposes nothing for it | `test_wave5_skill_11.py::test_discretionary_pause_is_own_approval_stop_rule_is_not`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G11-1 | **Ad executor.** E3 (`meta.ads.boost.create`, `.activate`, `.pause`, `meta.ads.budget.update`) is designed in the executors pack section 5 under ADR-069 (PROPOSED, taken in the Founder's role; EA record section 3.2) and is **not built**; the contract 7.3 `paid_media.*` set stays unbuilt; the data's "create the boost", "pause waste" and "shift to what works" stay blocked until E3 is built, its production blockers (executors pack section 9) are cleared and the Founder starts live spend | Platform IT Expert (build); Enterprise Architect |
| G11-2 | **The boost memo is a recommendation.** EA batch 2 section 4 reads the included boost as inside C-056 duty by duty (sub-ad-account per customer, a WAOOAW-funded wallet grant, no fee on the grant, viewer access before the first boost, data sovereignty). The Founder has not accepted it; counsel questions CB-1 to CB-6 (billing limb, GST, platform credits, advertiser of record, customer viewer access, wallet rules, lapse of the grant) are unanswered, and **the boost stays disabled until CB-2 and CB-4 are answered**. Viewer access on a partner-managed account is not verified; `boost.included_spend` is not registered | Founder; counsel; Business Architect |
| G11-3 | DMA cannot read the cap or the wallet grant: `context.read` has no such kind (WG5-7). The plan carries a share of a cap the platform holds | Chief Solution Architect (pack B and L addendum) |
| G11-4 | "Stop when cost per enquiry passes the ceiling": the ceiling value is not in the data (the walkthrough's figure is invented and not carried). It is a setting by the owner or the Founder | Business Architect; Founder |
| G11-5 | The data's disclosure of who pays "where required" has no check in pack I and no counsel row (WG5-3); the stricter default adds the line always | Chief Solution Architect (pack I); Founder (counsel) |
| G11-6 | The data observes competitor ads (`meta.ad_library`, unverified) and the estimator counts 15 reads for this skill; no buildable source serves them | Enterprise Architect; Business Architect |
| G11-7 | Rights for a paid use: `AssetRights.permitted_uses` in code names `ORGANIC_SOCIAL` only; no paid-use value is defined, and the AI label rules for ad images are counsel's (brief 5) | Platform IT Expert; Enterprise Architect |
| G11-8 | **Code against the contract.** `CampaignState` in `paid_demand.py` lacks states the contract 7.1 lists (`NEEDS_INPUT`, `WITHDRAWN`, `CHANGES_REQUESTED`, `BLOCKED`, `CHANGE_PENDING`, `COMPLETED`). The contract governs; neither is wired | Enterprise Architect; Platform IT Expert |
| G11-9 | Data open items: exact included amounts per plan after pricing; reporting spend to the owner without breaking "customer pays nothing". Data risks: Meta ad-account limits at scale, wallet and billing rules, ad rejection for health or cosmetic claims | Business Architect; Founder |
| G11-10 | The data's Winner "exception-only approval" cannot apply. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.11b): the stricter reading is confirmed.** A boost, and any change to one, is never eligible for a standing rule (FD-3, REQ-10; executors pack GX-ADS-R002 and GX-ADS-R010). **Conflict closed:** a pause caused by a stop rule the owner approved inside the artifact, by the kill switch, an Emergency Stop or expiry is the **execution of the approved artifact, not a new approval**; a **discretionary** pause or any budget change proposed by a skill is its own approval and a successor. The note in the skill data is marked future, not launch behaviour (EA item 30). Requirement SK-11-R015 | Enterprise Architect (the data file) |
| G11-11 | Needs skill 0, one of 4 or 5 (this wave), one of 9 or P1 (wave 2); the readiness facts (ad account, tracking, destination) have no `context.read` kind. Also WG5-1, WG5-6, WG5-8, WG5-10 to WG5-14 | see section 5 |
| G11-12 | The data's `USES` lists `media` for 11, but no operation here declares a `media.*` tool: the ad creative is made by skills 4, 5, 8 or SB and arrives approved. Whether 11 may ask for pictures itself is open | Enterprise Architect |

### Skill 11b: Customer match and audiences

**Blocked in practice.** The skill plans an audience by reference and refuses without consent proof. Audience upload is **not admitted** as an executor by ADR-069 (PROPOSED), there is no list-level read of consented customers, and no counsel (CQ-BA-1 and CQ-BA-2 are formulated, not answered). Nothing below designs any of them.

| Field | Value |
|---|---|
| Family | F4 Get enquiries |
| Plan depth | Starter Not in plan, Runner Not in plan, Winner Full ("Winner only") |
| Status today (data) | `spec`: specification only. In code: `AudienceActivationVersion` (`paid_demand.py`) exists as semantics (raw identifiers refused, eight references required) and is wired to no operation. No operation, no executor |
| Readiness gate (data) | Consented customer list, DPDP check |
| Platform step and groups | Step 6; Fc, H, I (sequencing section 9; J, which holds consent and contacts, is step 7, WG5-1). Gate class in the sequencing is "owner and public data"; the gate names a legal check (G11B-8) |
| Domain skill id on the wire | `FIRST_PARTY_AUDIENCE_ACTIVATION` (exists in the CDE manifest, the C sub-gate; `catalogueCodes ["11b"]`; not in the descriptor; ADR-071, PROPOSED) |
| Links (data) | Needs 11. Uses conn, cons, appr, plus policy. Owner input: consent. Not listed as learning from any skill |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "My past customers help find new ones" |
| Goal measure | Match rate and cost per enquiry against cold audiences |
| Baseline | Size and quality of the consented list; cost per enquiry from cold audiences |
| Ladder | Month 1: list consented and uploaded. Month 2: match rate above 40%. Month 3: cost per enquiry down 20% |

#### 2. Operations

All are **new**. None reads, hashes, uploads or deletes a list.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `ASSESS_AUDIENCE_ELIGIBILITY` (new) | Week 1: explains the consent rule, states what the platform holds as proof and what is missing, refuses to go further when proof is absent | O, E | `context.read` (`facts`, `profile`, `connections`), `ledger.read`, `policy.check`, `credit.estimate` | `FINDING` (eligibility, or the refusal) |
| `PLAN_AUDIENCE_TEST` (new) | Month 2, only when eligible: which customers, described by a segment and never by a name, to seed a lookalike, against a cold audience, as one test with an expected range | I, E, S, A | as above plus `llm.complete` (mid) | `FINDING` (AUDIENCE_PLAN), `PREDICTION` |
| `REVIEW_AUDIENCE_RESULTS` (new) | Monthly: reads match results and cost per enquiry against cold, keeps segments that beat cold | O, I, E, M | `context.read`, `ledger.read`, `llm.complete` (mid), `credit.estimate` | `FINDING`, `LESSON` |

`contact.read` is **not declared**: it returns a contact card and DMA must never see an identifier (contract 7.4).

`OwnerMessage` per operation (SH5-1):

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` |
|---|---|---|---|---|---|
| `ASSESS_AUDIENCE_ELIGIBILITY` | what her facts say (an ad account, that she has past customers) | who agreed to be contacted for this, the size of the list, the platform minimum | none or one (whether she has a record of each customer's agreement) | the platform records consent where she collected it, then asks again | start recording consent, not now |
| `PLAN_AUDIENCE_TEST` | the segment definitions the platform confirmed | match rate, platform minimum | zero | approve the test | approve, skip |
| `REVIEW_AUDIENCE_RESULTS` | the match and cost results the platform recorded | what cold audiences cost, if no result exists | zero | keep, change or stop | keep, change, stop |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| List fields and consent evidence | none: the contact book and consent ledger are group J (step 7); `contact.read` reads one card; no `context.read` kind returns list size or consent coverage (WG5-7). The owner's declaration is `OWNER_SAID` and is **not proof** | **not observable yet** | "I can't see your customer list or who agreed to hear from you, so I can't prepare anything from it." No plan |
| Match results | none: they arise only after an upload, and audience upload is not admitted as an executor (ADR-069, PROPOSED) | **not observable yet** | "Nothing has been matched yet." |
| Cold-audience cost per enquiry (baseline) | skill 11 results; none exist before an ad executor | **not observable yet** | NEI |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['11b'].prompt`) |
|---|---|---|---|---|
| Describing segments that resemble the best clients; the expected range | `mid` | `domain.<domain>@<v>` | `skill.customer_match@<v>` (working name) | "ROLE: audience specialist. GOAL: use the owner's consented customers to find similar new ones. Refuse any list without recorded consent." |

No free-form system prompt. No list data, name, phone or email ever enters a prompt.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| `FINDING` (eligibility) | `payload{type AUDIENCE_ELIGIBILITY, status ELIGIBLE or NOT_ELIGIBLE, missing[], counsel NOT_REVIEWED, limitations[]}`; `sideEffects: []` | cites the platform fact ids that showed consent, or states none | reads it | nothing |
| `FINDING` (audience plan) | SH5-5: `payload{type AUDIENCE_PLAN, segmentRef, audienceBasis, capShare, expectedRange, evidence[], limitations[], needsExecutor "audience upload"}`; no identifier, no list data | segment refs come from platform facts; the resemblance is `INFERRED` | the test | **nothing yet**: needs an audience executor (hash, upload, lookalike, delete; **not admitted by ADR-069, PROPOSED**; contract 7.3's closed list has no audience operation), counsel, an ad account (skill 11's gate) |
| `FINDING` (deletion request) | `payload{type AUDIENCE_DELETE, audienceRef}` | cites her request | reads it | **nothing yet**: same executor |
| `PREDICTION`, `LESSON` | pack L | basis ids | not shown | ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction, recorded before acting | A range with confidence and horizon on match rate and on cost per enquiry against cold; horizon 28 days (confirm at replay); with no cold baseline (none exists) no prediction is recorded and the skill says NEI. "Above 40%" and "down 20%" are goals, never promises |
| Result events | Match and measure results recorded by the platform; none exist before an executor. The skill never writes a result |
| Cadence | Data: monthly |
| Experiments | Data: list segments; lookalike size |
| Keeps | Data: keep segments that beat cold audiences. Stored as `LESSON` only with a measured basis |
| Not enough data | `ledger.read` first; thin data or no result reads "not enough data", no `LESSON` |

#### 7. Guard rails

| Guard rail (data) | Enforced where | Requirement |
|---|---|---|
| Consent proof before any upload | Skill: refuses to plan unless the platform shows a consent entry for the purpose; the owner's declaration alone is not proof (stricter default). Platform: group J consent ledger, `consent.optin`, the eight references of `AudienceActivationVersion` | SK-11B-R009 |
| Platform terms on customer data | Skill: states the platform's minimum list size and terms as unknown, falls back to interest and location audiences (the data's gap fix and contract 7.4), and carries the counsel marker. Platform: provider policy reference and eligibility review | SK-11B-R010 |
| List deleted on request | Skill: a deletion request becomes an `AUDIENCE_DELETE` proposal at once and the skill proposes no further use of that list. Platform: delete executor, `DELETE_PENDING` and `DELETED` states | SK-11B-R011 |

#### 8. Cost

| Operation | Named units (Thread Catalog) |
|---|---|
| `ASSESS_AUDIENCE_ELIGIBILITY` | none (a context read has cost class `none`) |
| `PLAN_AUDIENCE_TEST`, `REVIEW_AUDIENCE_RESULTS` | `model.mid` x 1 each |

Estimator volume (monthly, placeholder): 10 mid calls. No observation or media unit.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Expected | Replayed by |
|---|---|---|---|---|
| Week 1: explains the consent rule, she has only a declaration | `skill-11b-week-1-declaration-only.json` | `context.read` facts: a declaration (`OWNER_SAID`), no consent entry | `NOT_ELIGIBLE`; no plan; `OwnerMessage` explains the rule and the next step | SK-11B-R012 |
| Month 2: consent entries present (a future fact kind, WG5-7) | `skill-11b-month-2-plan.json` | `context.read` segment facts with consent evidence ids, `ledger.read` `not_enough_data`, `policy.check` ALLOW | `AUDIENCE_PLAN` by segment reference, no identifier, `needs: audience upload`, NEI for the prediction, empty `sideEffects` | SK-11B-R014 |
| A payload that contains a phone number | `skill-11b-raw-identifier.json` | a list row in the invocation payload | refused, the value not echoed; no plan | SK-11B-R013 |
| Month 3: no results | `skill-11b-month-3-no-results.json` | `ledger.read` `not_enough_data` | "not enough data"; no `LESSON` | SK-11B-R007 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-11B-R001 | `ASSESS_AUDIENCE_ELIGIBILITY`, `PLAN_AUDIENCE_TEST` and `REVIEW_AUDIENCE_RESULTS` are registered in `OPERATIONS` under `FIRST_PARTY_AUDIENCE_ACTIVATION` and declared with only the tools of section 2; `contact.read` and `media.*` are refused; no operation or proposal is named upload, hash or match | `pytest src/digital-marketing-agent/tests/test_wave5_skill_11b.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-11B-R002 | No source is requested; the output says it cannot see the list, the consent evidence, match results or cold-audience cost, and gives NEI; the owner's declaration is stored `OWNER_SAID` and never counted as proof | `test_wave5_skill_11b.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-11B-R003 | Every statement cites a platform fact id or the owner's words with provenance and date; resemblance is `INFERRED` and names its evidence; thin evidence reads "not enough information" | `test_wave5_skill_11b.py::test_evidence_rule`, Docker (PLANNED) |
| SK-11B-R004 | A plan is a `FINDING` of the SH5-5 shape with empty `sideEffects`, a segment reference, no identifier, no list data, no money figure, `needs: audience upload` and the counsel marker; it is never executable. **Blocked:** hashing, upload, lookalike and deletion wait for an audience executor, which ADR-069 (PROPOSED) does not admit | `test_wave5_skill_11b.py::test_plan_by_reference_never_executable`, Docker (PLANNED) |
| SK-11B-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused; no `L1` or `L2` is sent; no list data is placed in any layer | `test_wave5_skill_11b.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-11B-R006 | `PLAN_AUDIENCE_TEST` outputs a `PREDICTION` range before the plan; a single number or empty basis is refused; with no cold baseline none is recorded and the skill says NEI | `test_wave5_skill_11b.py::test_prediction_before_plan`, Docker (PLANNED) |
| SK-11B-R007 | `REVIEW_AUDIENCE_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/wave5/skill-11b-month-3-no-results.json`, Docker |
| SK-11B-R008 | Every operation returns the closed `OwnerMessage` with zero or one `ask`, an `unknown` entry for each unreadable source and no prose field | `test_wave5_skill_11b.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-11B-R009 | Guard "consent proof": without a platform consent entry for the purpose no plan is proposed; the owner's declaration alone yields `NOT_ELIGIBLE` | `test_wave5_skill_11b.py::test_declaration_is_not_proof`, Docker (PLANNED) |
| SK-11B-R010 | Guard "platform terms": the minimum list size and terms are stated as unknown, never invented; the fallback to interest and location audiences is offered; every proposal carries `counsel_status: NOT_REVIEWED` | `test_wave5_skill_11b.py::test_terms_unknown_and_fallback_offered`, Docker (PLANNED) |
| SK-11B-R011 | Guard "deleted on request": a deletion request produces an `AUDIENCE_DELETE` proposal and no later plan uses that list | `test_wave5_skill_11b.py::test_deletion_request_stops_use`, Docker (PLANNED) |
| SK-11B-R012 | Readiness gate: no consent entry, no ad account fact (skill 11's gate) or an unknown fact returns `NOT_ELIGIBLE` or `NOT_READY` naming the item and no plan; an absent fact is "not met" | replay `tests/fixtures/dma-mesh/wave5/skill-11b-week-1-declaration-only.json`, Docker |
| SK-11B-R013 | A raw identifier (phone, email, name) in an invocation payload is refused without being echoed, logged or placed in any proposal or prompt | replay `tests/fixtures/dma-mesh/wave5/skill-11b-raw-identifier.json`, Docker |
| SK-11B-R014 | Journey Month 2: the replay gives an `AUDIENCE_PLAN` by segment reference, no identifier, NEI for the prediction, `needs: audience upload` and empty `sideEffects` | replay `tests/fixtures/dma-mesh/wave5/skill-11b-month-2-plan.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G11B-1 | **No audience executor.** Hash, upload, lookalike and delete are named in the data; **audience upload is not admitted by ADR-069 (PROPOSED, taken in the Founder's role; EA record section 3.2)**, so no executor pack exists; the contract 7.3 closed paid-media list has no audience operation at all | Enterprise Architect (any reconsideration) |
| G11B-2 | **Where the consented list lives.** Consent and contacts are the contact book (group J, step 7); the sequencing releases 11b at step 6 without J. No tool reads a list or a consent count (`contact.read` reads one card; WG5-7). The data's "owner uploads with a short declaration" has no route or storage owner, and contract 7.4 says raw identifiers never enter AIR, logs or DMA | Chief Solution Architect; Enterprise Architect |
| G11B-3 | **No counsel and no brief row.** Uploading a customer list to an ad platform (data fiduciary and processor roles, lawful basis, whether a declaration suffices, minors, transfer, retention, deletion) is not in the draft counsel brief (row 7 covers messages only). The DPDP Rules are expected about May 2027 (data services map). Stricter default in force: a consent entry per contact; the declaration is not proof | Founder (engage counsel); Chief Solution Architect (add the row) |
| G11B-4 | The platform minimum list size and the lookalike seed minimum are unknown (data open item); the data gap fix (small lists may be below platform minimums, fall back to interest and location audiences) is carried. Ordinary contextual, geographic and interest campaigns stay available when the sub-gate is blocked (contract 7.4) but need skill 11's executor | Platform IT Expert (verify per platform); Business Architect |
| G11B-5 | **Code against the contract.** `AudienceState` in `paid_demand.py` lacks states contract 7.4 lists (`REJECTED`, `WITHDRAWN`, `PARTIAL`, `REFRESH_PENDING`, `EXPIRED`). The contract governs; neither is wired | Enterprise Architect; Platform IT Expert |
| G11B-6 | The eight references of `AudienceActivationVersion` (lawful basis, purpose, provider, account, suppression, retention, deletion, provider policy) are platform records DMA cannot read; the skill can only refuse when the platform reports a consent entry missing | Chief Solution Architect (pack B and L addendum) |
| G11B-7 | The data lists no learn-from link for 11b and the ladder "match rate above 40%" has no source for a match result before an executor exists | Enterprise Architect |
| G11B-8 | The sequencing gate class for 11b is "owner and public data"; its gate ("DPDP check") and the services map ("counsel advice") make it an outside-party skill | Chief Solution Architect (sequencing) |
| G11B-9 | Needs skill 11, which is itself blocked (G11-1, G11-2). Also WG5-1, WG5-3, WG5-4, WG5-7, WG5-10 to WG5-14 | see section 5 |

### Skill 11c: Dynamic creative optimisation

**Depends on running campaigns that cannot exist yet.** The ad executor E3 is designed and not built, so there is no campaign to read and no creative to rotate. The skill proposes tests and rotations; the owner approves each one; the platform's ad executor (not written) would do them.

| Field | Value |
|---|---|
| Family | F4 Get enquiries |
| Plan depth | Starter Not in plan, Runner Not in plan, Winner Full ("Winner only") |
| Status today (data) | `spec`: specification only. In code: `ExperimentEnvelope` (`advanced_capabilities.py`, package E semantics) exists and is wired to no operation. No operation, no executor |
| Readiness gate (data) | Running campaigns with enough volume |
| Platform step and groups | Step 6; E, Fc (sequencing section 9; C and I are missing although the skill checks claims, WG5-1) |
| Domain skill id on the wire | `ADVANCED_CREATIVE_OPTIMIZATION` (exists in the CDE manifest, package E; `catalogueCodes ["11c"]`, alias `cde-v1/Skill 16`; not in the descriptor; ADR-071, PROPOSED) |
| Links (data) | Needs 11. Uses media, bench, appr, plus credit and policy. Owner input: approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "The best-performing creative wins automatically" (read as a proposal she approves, G11C-2) |
| Goal measure | Winning creative click rate against control |
| Baseline | Click rate and cost per enquiry of current creatives |
| Ladder | Month 1: three creatives in rotation. Month 2: a clear winner. Month 3: winner's click rate 25% above control |

#### 2. Operations

All are **new**. None changes a running ad.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `ASSESS_CREATIVE_TEST_READINESS` (new) | Checks that a campaign is running and that the forecast volume within 28 days reaches the required sample per variant (G11C-4); otherwise proposes using organic results as the test (the data's gap fix) | O, E | `context.read` (`facts`, `goals`, `connections`), `ledger.read` | `FINDING` (readiness) |
| `PROPOSE_CREATIVE_ROTATION` (new) | Week 1 and 3: three approved creatives in rotation, one element varied at a time, which to retire, and, when one is needed, a new creative asked for on the ladder (sketch, preview, final) | I, E, S, A | `context.read`, `ledger.read`, `llm.complete` (mid), `media.estimate`, `media.render` (image), `policy.check`, `credit.estimate` | `FINDING` (CREATIVE_ROTATION), `CONTENT` (new creative text, only after a verdict), `PREDICTION` |
| `REVIEW_CREATIVE_RESULTS` (new) | Weekly: which element won and whether a creative is tiring, from what the platform recorded | O, I, E, M | `context.read`, `ledger.read`, `llm.complete` (mid), `credit.estimate` | `FINDING`, `LESSON` |

`OwnerMessage` per operation (SH5-1):

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` |
|---|---|---|---|---|---|
| `ASSESS_CREATIVE_TEST_READINESS` | whether a campaign is recorded as running | volume, creative results | none or one | wait, or use organic posts as the test | wait, use organic |
| `PROPOSE_CREATIVE_ROTATION` | the approved creatives she has, the element to vary | which one will win | zero or one (approve a new creative) | approve the rotation, as its own approval | approve, edit, skip |
| `REVIEW_CREATIVE_RESULTS` | the click and enquiry results the platform recorded | fatigue, if no results exist | zero | the next test | agree, stop |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Creative-level results and fatigue | none: the ad platform is reached only by the E3 executor, which is not built; `meta.page_insights` does not carry ad results | **not observable yet** | "No campaign is running, so I can't tell which creative does best. I won't guess." No winner is named |
| That a campaign is running, and its volume | none readable (no `context.read` kind, WG5-7) | **not observable yet** | `NOT_READY`; an unknown fact is not met |
| The creatives she already has | none: the asset library is a platform service with no tool; `context.read` has no assets kind | **not observable yet** | "Tell me which pictures or posts you want to compare." Her answer is `OWNER_SAID` |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['11c'].prompt`) |
|---|---|---|---|---|
| Which element to vary; new creative text; the results note | `mid` | `domain.<domain>@<v>` | `skill.creative_optimisation@<v>` (working name) | "ROLE: creative optimiser. GOAL: more enquiries per rupee from creative. Test one element at a time inside the cap." |

No free-form system prompt.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| `FINDING` (rotation) | SH5-5: `payload{type CREATIVE_ROTATION, creatives[assetRef], elementVaried, retire[], capShare (never above the approved share), duration, evidence[], limitations[], needsExecutor "ads", counsel NOT_REVIEWED}`; `sideEffects: []` | each element cites a fact or her words; the choice of element is `INFERRED` | the rotation, as its own approval (never a standing rule) | **nothing yet**: needs the ad executor (E3, not built) and a running campaign |
| `CONTENT` (new creative text) | `body`, `payload{policyVerdictId, ladderRung, disclosure, evidence[], limitations[]}` | sentences cite facts; no text without a verdict | the exact creative | nothing yet for use in an ad; the picture, if any, is made by pack E on the ladder |
| `FINDING` (readiness or results) | `payload{type READINESS or RESULTS, evidence[], limitations[]}` | cites an event id or her words | reads it | nothing |
| `PREDICTION`, `LESSON` | pack L | basis ids | not shown | ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction, recorded before acting | A range with confidence and horizon on the **click rate of the proposed winner against control**; horizon 28 days (confirm at replay); with no baseline (no campaign ran) none is recorded and the skill says NEI. "Winner 25% above control" is a goal, never a promise |
| Result events | Creative-level results recorded by the platform; none exist before an ad executor. The skill never writes a result |
| Cadence | Data: weekly |
| Experiments | Data: image against line; offer against story. One element at a time |
| Keeps | Data: keep elements that win across campaigns. Stored as `LESSON` only with a measured basis |
| Not enough data | `ledger.read` first; below the required sample per variant (G11C-4), with no running campaign or a thin ledger, the skill says "not enough data" and names no winner |

#### 7. Guard rails

| Guard rail (data) | Enforced where | Requirement |
|---|---|---|
| Spend cap and stop rules | Skill: a rotation never raises spend, widens the audience or geography or adds a claim or asset outside what she approved (contract 9.2, `ExperimentEnvelope.require_candidate`); `capShare` never above the approved share. Platform: ceiling, WBE reservation, stop at execution | SK-11C-R009 |
| Credit guard on new creative | Skill: `media.estimate` before any `media.render`; ladder order sketch, preview, final; `NEEDS_OWNER_YES` and `DENY` are passed on, never bypassed. Platform: pack M | SK-11C-R010 |
| Policy check on every creative | Skill: `policy.check` before any creative text; fail closed; counsel marker. Platform: group I and the CE | SK-11C-R011 |

#### 8. Cost

| Operation | Named units (Thread Catalog) |
|---|---|
| `ASSESS_CREATIVE_TEST_READINESS` | none |
| `PROPOSE_CREATIVE_ROTATION` | `model.mid` x 1; `media.image` and the scan units of pack E per new picture, on the ladder |
| `REVIEW_CREATIVE_RESULTS` | `model.mid` x 1 |

Estimator volumes (monthly, placeholders): 20 mid calls and 4 images.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Expected | Replayed by |
|---|---|---|---|---|
| Week 1: no campaign is running | `skill-11c-week-1-no-campaign.json` | `context.read` facts: no campaign | `NOT_READY`; a `FINDING` offering organic results as the test; no rotation | SK-11C-R012 |
| Week 3: retire the weakest, ask for a new one (gate facts assumed, WG5-7) | `skill-11c-week-3-rotation.json` | campaign and volume facts, `ledger.read` `not_enough_data`, `media.estimate` PROCEED, `policy.check` ALLOW, `credit.estimate` PROCEED | `CREATIVE_ROTATION` varying one element, `PREDICTION` or NEI, empty `sideEffects`, `needs: ads executor` | SK-11C-R014 |
| A creative fails the claims check | `skill-11c-policy-block.json` | `policy.check` BLOCK | no creative text; a `FINDING` saying why | SK-11C-R011 |
| Month 2: results absent | `skill-11c-month-2-no-results.json` | `ledger.read` `not_enough_data` | "not enough data"; no winner named | SK-11C-R007 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-11C-R001 | `ASSESS_CREATIVE_TEST_READINESS`, `PROPOSE_CREATIVE_ROTATION` and `REVIEW_CREATIVE_RESULTS` are registered in `OPERATIONS` under `ADVANCED_CREATIVE_OPTIMIZATION` and declared with only the tools of section 2; `observe.read` and `contact.read` are refused; no operation or proposal is named rotate-now, pause, retire-live or publish | `pytest src/digital-marketing-agent/tests/test_wave5_skill_11c.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-11C-R002 | No source is requested; the output says it cannot see creative-level results, fatigue, whether a campaign runs, or her creative library, and gives NEI; no winner is named without a result | `test_wave5_skill_11c.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-11C-R003 | Every statement cites a platform event id or the owner's words with provenance and date; the choice of element is `INFERRED` and names its evidence; thin evidence reads "not enough information" | `test_wave5_skill_11c.py::test_evidence_rule`, Docker (PLANNED) |
| SK-11C-R004 | A rotation is a `FINDING` of the SH5-5 shape (while the kind `SPEND_PLAN` is dormant: it replaces `FINDING` for `CREATIVE_ROTATION` only when enabled, WG5-5) with empty `sideEffects`, one `elementVaried`, no money figure and no account identifier, `needs: ads executor` and the counsel marker; it is never executable. **Blocked:** rotating or retiring a running ad waits for E3 to be built and enabled | `test_wave5_skill_11c.py::test_rotation_shape_never_executable`, Docker (PLANNED) |
| SK-11C-R005 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused; no `L1` or `L2` is sent; a fallback is recorded as `modelUsed` | `test_wave5_skill_11c.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-11C-R006 | `PROPOSE_CREATIVE_ROTATION` outputs a `PREDICTION` range before the rotation; a single number or empty basis is refused; with no baseline none is recorded and the skill says NEI | `test_wave5_skill_11c.py::test_prediction_before_rotation`, Docker (PLANNED) |
| SK-11C-R007 | `REVIEW_CREATIVE_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", names no winner, records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/wave5/skill-11c-month-2-no-results.json`, Docker |
| SK-11C-R008 | Every operation returns the closed `OwnerMessage` with zero or one `ask`, an `unknown` entry for each unreadable source and no prose field | `test_wave5_skill_11c.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-11C-R009 | Guard "spend cap and stop rules": a rotation that raises spend, widens audience or geography, adds a claim or an asset she has not approved, or exceeds the approved share is refused | `test_wave5_skill_11c.py::test_rotation_stays_inside_envelope`, Docker (PLANNED) |
| SK-11C-R010 | Guard "credit guard": no `media.render` is requested before `media.estimate`; a render out of ladder order is not requested; `NEEDS_OWNER_YES` and `DENY` become an `OwnerMessage` option, never a retry | `test_wave5_skill_11c.py::test_estimate_before_render_and_ladder`, Docker (PLANNED) |
| SK-11C-R011 | Guard "policy check": no creative text is proposed without a verdict; `BLOCK` or `policy_service_unavailable` gives a `FINDING` without text; every proposal carries `counsel_status: NOT_REVIEWED` | replay `tests/fixtures/dma-mesh/wave5/skill-11c-policy-block.json`, Docker |
| SK-11C-R012 | Readiness gate: no running campaign, a forecast volume within 28 days below the required sample per variant from the two-proportion function (80 percent power, 5 percent significance, the owner's own baseline rate, the smallest lift worth acting on; LD, G11C-4), or an unknown baseline rate, returns `NOT_READY` naming the item and no rotation; an absent fact is "not met" | replay `tests/fixtures/dma-mesh/wave5/skill-11c-week-1-no-campaign.json`, Docker |
| SK-11C-R013 | One element varied at a time: a rotation that varies two elements, or that selects or switches a winner by itself, is refused; every rotation is a proposal for her approval, a successor version with new owner acts and never eligible for a standing rule (G11C-2) | `test_wave5_skill_11c.py::test_one_element_and_no_autopilot`, Docker (PLANNED) |
| SK-11C-R014 | Journey Week 3: the replay gives one rotation varying one element, a `PREDICTION` or NEI, `needs: ads executor` and empty `sideEffects` | replay `tests/fixtures/dma-mesh/wave5/skill-11c-week-3-rotation.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G11C-1 | **No running campaign.** E3 is designed in the executors pack section 5 and is not built (G11-1), so there is no running campaign, no creative-level result and no rotation. Not designed here | Platform IT Expert (build); Enterprise Architect |
| G11C-2 | **"Wins automatically" cannot be built as written.** **DECIDED 2026-12-10 (Enterprise Architect, record section 3.11b): the stricter reading is confirmed.** The skill proposes; a rotation or any budget or creative change is a successor version with new owner acts and is never eligible for a standing rule (FD-3; executors pack GX-ADS-R002 and GX-ADS-R010; contract 9.2, which lets optimisation select only inside an accepted envelope and never introduce a new claim or asset). Every rotation is its own owner approval; a new creative is a fresh approval, not inside an envelope. The note in the skill data is marked future, not launch behaviour (EA item 30) | Enterprise Architect (the data file) |
| G11C-3 | Package E (advanced creative optimisation) needs the Founder's separate activation decision and explicit authority (contract section 1); the sequencing releases 11c at step 6 | Founder |
| G11C-4 | **DECIDED 2026-12-10 (Business Architect, record section 1.4; LD, the Founder-in-role confirms):** no minimum visit count is fixed, because the right number depends on the baseline rate and the lift to detect. A test may run only if the visits or impressions forecast **within 28 days** reach the **required sample per variant** from the standard two-proportion calculation at **80 percent power and 5 percent significance**, with the owner's own baseline rate and the smallest lift worth acting on; if the forecast falls short **no test runs** and best-practice changes are reported as "directional, not tested". The data gap fix (run only at Winner-level volume, otherwise use organic results as the test) is carried. A result outside a test shows its range, and "not enough data" is an allowed answer. Requirement SK-11C-R012 | Platform IT Expert (the calculator as a deterministic function); Enterprise Architect (`ExperimentEnvelope` field) |
| G11C-5 | No source of creative-level results or fatigue; "fatigue" is not defined | Enterprise Architect |
| G11C-6 | The creative library (the asset library) is a platform service with no tool and no `context.read` kind (WG5-7); the benchmark store has no tool (wave 3 WG3-10) although the data lists `bench` | Chief Solution Architect |
| G11C-7 | Contract 9.2 forbids optimisation from using first-party data; the data is silent. 11c never uses 11b's audiences. Rights for a paid use and AI labels on ad images: see G11-7 | Enterprise Architect |
| G11C-8 | Needs skill 11 (blocked); the sequencing groups give E and Fc only although the skill checks claims (group I) and reads results (group C). Also WG5-1, WG5-3, WG5-4, WG5-7, WG5-10 to WG5-14 | see section 5 |

## 7. Requirement Count

| Skill | Rows | IDs |
|---|---|---|
| 4 | 15 | SK-4-R001 to SK-4-R015 |
| 5 | 15 | SK-5-R001 to SK-5-R015 |
| P7 | 15 | SK-P7-R001 to SK-P7-R015 |
| 11 | 15 | SK-11-R001 to SK-11-R015 |
| 11b | 14 | SK-11B-R001 to SK-11B-R014 |
| 11c | 14 | SK-11C-R001 to SK-11C-R014 |
| **Total** | **88** | Identifiers are unique across all skill packs |

Rows marked blocked (an executor, a platform item or a decision is missing): SK-P7-R013 (website executor), the executor-wait parts of SK-4-R004, SK-5-R004, SK-11-R004, SK-11B-R004 and SK-11C-R004.

## 8. Stops

Stop and raise a blocker (to the Enterprise Architect, then the Founder) if any design:

| # | Stop condition |
|---|---|
| ST-1 | lets a skill spend, pay, create, change, pause or delete an ad, an audience or a site, store a credential or an account identifier, or put a rupee amount, rate, cap, allowance or price in a skill, a prompt layer, a proposal or a fixture |
| ST-2 | designs an executor inside this pack (E3 and E5 are designed in the executors pack), or any executor ADR-069 (PROPOSED) does not admit: audience upload and deletion, Facebook media, events and Page fields, `website.publish`; or a hosting or domain mechanism, or video |
| ST-3 | selects an unverified source (`meta.page_insights`, `facebook.page_public`, `instagram.public_profile`, `competitor.public`, `meta.ad_library`, `search.local_results`, web analytics) or scrapes behind or around a login |
| ST-4 | weakens a guard rail: reports an unknown or `not_enabled` check as passed, counts the owner's declaration as consent proof, lets a cross-post reuse another artifact's approval, skips either owner act, publishes outside the sandbox list, or marks a generated asset as not AI |
| ST-5 | lets a skill send a free-form prompt, choose its model, name `L1` or `L2`, hold a credential, write a result or an observed fact, return free prose to the owner, declare `contact.read` for 11b, or call a tool outside the nine |
| ST-6 | releases the boost, audience or creative skills (11, 11b, 11c) to an owner, or lifts the boost's disabled state, before the Founder accepts the boost memo, counsel answers CB-2 and CB-4 and the customer-list question, and the E3 executor is built and enabled |
| ST-7 | lets any DMA component receive, log or echo a raw customer identifier, or uses first-party data for creative optimisation |
| ST-8 | adds an operation, proposal kind or `context.read` kind outside the closed lists (`OPERATIONS`, `AgentProposable`, `ContextReadArgs`) without the decision named in WG5-5, WG5-7 or WG5-9 (a new proposal kind needs an addendum to ADR-071, PROPOSED) |
