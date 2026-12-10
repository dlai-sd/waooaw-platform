# DMA Skills Wave 6 Pack: Pictures, Brand And Print

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-skills-wave-6-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Status | **CANDIDATE.** Documentation only; authorizes no implementation |
| Reader | Platform IT Expert (INST-010), who builds each skill from its section without asking a question |
| Template and rules | [dma-skill-pack-template.md](dma-skill-pack-template.md) (section headings, rules 1 to 12, requirement id `SK-<ID>-R###`) |
| Wave and step | [dma-mesh-sequencing-analysis-and-decision.md](dma-mesh-sequencing-analysis-and-decision.md) sections 5 and 9: these five skills are released at **platform step 6, "Pictures (studio)"**, delivered by [WC-218](../../../work-contracts/WC-218-pictures-and-skills.md). WC-218 row `WC218-R088` keeps the owed skills blocked until the Founder accepts their packs; **this file is that pack for 8, P6, SB, BR and PR** (the other step 6 skills are in other packs) |
| Source of the skill facts | [skills-data.js](../../../strategy/dma-brainstorm/skills-data.js) (`INV`, `NEEDS`, `ANY`, `LEARNS`, `USES`, `INPUTS`, `UNITS`), `FULL` entries of SB, BR, PR and 8 in [skills-full-b.js](../../../strategy/dma-brainstorm/skills-full-b.js), P6 in [skills-full-d.js](../../../strategy/dma-brainstorm/skills-full-d.js); walkthrough [content-studio](../../../strategy/dma-brainstorm/content-studio-walkthrough.html) (the credit-safe ladder); [api-mesh-blueprint.html](../../../strategy/dma-brainstorm/api-mesh-blueprint.html), contract pages [level 1](../../../strategy/dma-brainstorm/mesh-contracts-level-1.html), [level 2](../../../strategy/dma-brainstorm/mesh-contracts-level-2.html), [level 3](../../../strategy/dma-brainstorm/mesh-contracts-level-3.html) (cases 5 and 6, the ladder rules), [cost-model.js](../../../strategy/dma-brainstorm/cost-model.js) (unit names). The data is the Enterprise Architect's; this pack carries it over and does not redesign it |
| Mesh packs it stands on | [A](dma-group-a-skill-invocation-build-pack.md) (nine tools, loop), [C](dma-group-c-observation-build-pack.md) section 4 (the only buildable sources), [D](dma-group-d-inference-build-pack.md) (layers, tiers), [B and L](dma-group-bl-context-and-ledger-build-pack.md) (context, ledger), [E](dma-group-e-media-build-pack.md) (media gateway, images first), [F](dma-group-f-approvals-build-pack.md) (proposal to item, approval windows), [G](dma-group-g-executors-build-pack.md) (executors), [I](dma-group-i-consent-policy-build-pack.md) (policy checks), [J](dma-group-j-inbox-contact-build-pack.md) (contacts and consent, a later contract), [M](dma-group-m-credit-guard-build-pack.md) (credit guard and ladder), [O](dma-group-o-conversation-layer-build-pack.md) (skills return an `OwnerMessage`), [image vendor record](dma-mesh-ba-image-vendor-2026-12-10.md), [counsel brief draft](dma-mesh-counsel-brief-draft.md), [wave 3](dma-skills-wave-3-pack.md) (skill SP, which feeds SB) |
| Existing code read | [adapter.py](../../../src/digital-marketing-agent/digital_marketing/adapter.py) (`OPERATIONS`, `skill_versions`), [operation.py](../../../src/digital-marketing-agent/digital_marketing/operation.py) (`create_platform_drafts`, `_media_state`, `build_plan_level`, `GOAL_TEMPLATES`), [content.py](../../../src/digital-marketing-agent/digital_marketing/content.py) (`AssetRights`, `CustomerContentInput`), [content_service.py](../../../src/digital-marketing-agent/digital_marketing/content_service.py), [skills.py](../../../src/digital-marketing-agent/digital_marketing/skills.py), [employment.py](../../../src/digital-marketing-agent/digital_marketing/employment.py) (`STABLE_SKILLS`), [advanced_capabilities.py](../../../src/digital-marketing-agent/digital_marketing/advanced_capabilities.py) (held no image or brand code); [content-social-manifest.v1.json](../../../src/digital-marketing-agent/contracts/content-social-manifest.v1.json); Business Platform [ProfileFieldCatalog.cs](../../../src/business-platform/Services/AgentOperation/ProfileFieldCatalog.cs). **No image, clip, avatar, voice, brand, print or referral code exists in the DMA image.** Every operation below is "new" |
| Not authorized by this pack | Any file under `src/`, any runnable code, any vendor account or spend, any change to `ROADMAP.md`, a Class 1 document, an ADR or another pack. Building each skill needs its own Work Contract and the Founder's implementation authorization |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records |
| Decision records | [Enterprise Architect batch 3](dma-mesh-ea-batch-3-2026-12-10.md) (section 3.3 proposal kinds, section 3.4 stable ids, section 4 item 19; ADR-071, **PROPOSED, taken in the Founder's role** pending his confirmation) and [Business Architect batch 2](dma-mesh-ba-batch-2-2026-12-10.md) (sections 4, 7, 8 and 11 PC-16, PC-21, PC-23, PC-25, PC-26; launch defaults the Founder-in-role confirms) |

## 2. The Five Skills And Their Platform Step

Step, groups and gate class are from the sequencing analysis section 9 (groups beyond the always-on A, B, D, L, M, O; `Fc` core approvals, `Fp` publishing part). "Today" is the data's status word. **SB, BR and PR are candidate skills (data status `prop`, "(candidate)" in the data); P6 is also `prop`.** Their data is a proposal until the Founder accepts the skill. **DECIDED 2026-12-10 (Business Architect, record section 7 and 7.1, PC-21):** SB, BR and PR are **ACCEPT WITH CONDITIONS** (a launch default the Founder-in-role records, record section 12 item 7); the conditions are carried in each skill's gaps and requirement rows. Release order: BR first with the pictures in WC-218, SB in WC-218, PR after WC-218 and last of the candidates, with **no release of PR until a print-export route exists** (GPR-1).

| Skill | Name | Family | Plan depth S/R/W | Step | Groups | Needs (data) | Gate class | Today | Wire id |
|---|---|---|---|---|---|---|---|---|---|
| 8 | Video and visual content | F3 Stay visible | L/F/F | 6 | E, Fc, I | 2, SB, BR | outside party | contract | `VISUAL_AND_VIDEO_CONTENT` (stable id, ADR-071 PROPOSED; exists in manifests, not in `adapter.py`; gap G8-1) |
| P6 | Creator, UGC and referral engine | F3 | N/N/F | 6 | E, Fc, Fp, I, K | any of 4, 5 | owner and public data | prop | `CREATOR_UGC_AND_REFERRAL` (stable id, ADR-071 PROPOSED) |
| SB | Storyboard and low-cost preview maker (**candidate**) | F3 | B/F/F | 6 | E, Fc | SP | owner and public data | prop | `STORYBOARD_AND_PREVIEW` (stable id, ADR-071 PROPOSED) |
| BR | Brand identity kit (**candidate**) | F2 Be found | B/F/F | 6 | C, E, Fc | 0 | owner and public data | prop | `BRAND_IDENTITY_KIT` (stable id, ADR-071 PROPOSED) |
| PR | Print and offline collateral (**candidate**) | F3 | N/L/F | 6 | E, Fc, Fp, G | BR, 0 | owner and public data | prop | `PRINT_AND_OFFLINE_COLLATERAL` (stable id, ADR-071 PROPOSED) |

**Wire ids (EA record 3.4, ADR-071 PROPOSED, taken in the Founder's role).** The five ids above are the stable ids of catalogue codes 8, P6, SB, BR and PR, one id each, UPPER_SNAKE, carried in the manifest with `catalogueCodes[]` (the catalogue code is a label and never goes on the wire). The only alias of this wave is `content-v1/Skill 8` for skill 8, written `<scheme>/<label>`; an alias never resolves a skill. The ids are not changed in place once a relationship holds them.

**Build order inside the wave** (data `NEEDS`): BR (needs 0) first; SP (wave 3, needs TH and BR); SB (needs SP); PR (needs BR and 0); 8 last of the four (needs 2, SB and BR; skill 2 is step 5); P6 needs one of skills 4 or 5 (step 6, other pack). Unit "Content studio" in the data merges SP and SB.

### 2a. Hand-offs (what passes, by what, what is missing)

No `context.read` kind returns approved plan items or artifact states (`context.read` kinds are `facts, profile, goals, connections, approved_offers, brand`, pack B and L B2; gap WG6-6). A hand-off of an approved item therefore travels **in the invocation payload** by the platform, as `build_plan_level` already receives its approved parent; a hand-off of the kit travels through `context.read` `brand`.

| Hand-off | What is handed over | By what | Rule and what is missing |
|---|---|---|---|
| **SP to SB** | The approved script: a `PLAN_NODE` `STORY` with `scenes[]`, `onScreenText[]`, `narration {language, lines[]}`, `shotList[]`, `durationSeconds`, `languageCheck`, `aiLabelPlanned` ([wave 3](dma-skills-wave-3-pack.md) SP section 5) | Invocation payload (approved item id and digest). SP has no `context.read` kind | SB draws one sketch frame per scene and never edits the script. A changed script is a successor item; the earlier sketch and every approval of it are stale (an old yes does not cover new text, GF-R003). `languageCheck` and `aiLabelPlanned` are carried into SB's checks. SB without an approved script is `NOT_READY` |
| **BR to SB** | The approved brand kit: palette names, type roles, tone rules, logo rule, text-area rules | `context.read` kind `brand` | Only what the approved kit stored in the profile `brand` field can be read; that field is one line, "Brand and approved claims" (`ProfileFieldCatalog`), so the kit structure has no home (gap WG6-5). Without a kit SB draws a text-only sketch and asks for no preview |
| **BR to 8** | The same kit; the style reference for the media brief (`brief.style`) | `context.read` `brand` | Pack E's example style id `style_anchor_v2` has no defined producer (gap WG6-5). 8 refuses a brief without a kit |
| **BR to PR** | The same kit, and the offer from `approved_offers` | `context.read` `brand` and `approved_offers` | The data `connect` row names OFR for PR, but `NEEDS` lists only BR and 0 (gap GPR-2) |
| **SB to 8** | The approved sketch artifact id, the approved preview artifact id, the approved script, and the preview estimate | Invocation payload | SB never requests the final render; the final is requested by 8. Data for SB says "renders the final" (gap GSB-3) |
| **8 to publishing (4, 5)** | An approved asset (id and digest), alt text, label state, tag suggestions | A `CONTENT` proposal the owner approves; the post itself is skill 4 or 5 | Instagram has an executor (`instagram.post_content`, pack G). No executor posts a Facebook image or reads a clip (gap G8-6) |
| **PR to owner (and her printer)** | Approved design assets (id and digest) and a printer brief in words | A `CONTENT` proposal; the platform hands the item to **the owner only** | No print API and no executor exists; the platform never contacts a printer. The owner takes the files to a printer of her choice (section PR 5) |

## 3. Conventions Used In Every Skill Section

The conventions of [wave 3 section 3](dma-skills-wave-3-pack.md) (source status words, honest phrase NEI, provenance, standard result `{kind, status, limitations[], proposals[], sideEffects: []}`, proposal kinds, after approval, phases, prompt ids, tier, tests, money, scope) apply unchanged. What this wave adds:

| Convention | Meaning |
|---|---|
| Media is the platform's | The skill never makes a picture. It proposes a **brief** (text), asks `media.estimate` and `credit.estimate`, then `media.render` through the tool loop, and receives **handles** only (`assetId`, `digest`, `width`, `height`, label state; no path, no URL, pack E 5.2). Rendering, labelling, scanning, storing and releasing are pack E; the ladder and the cap are pack M. Likeness consent, AI label and claims are platform checks (packs E and I). The skill never marks a label applied, a consent given or a scan passed |
| What works today | **Images only**, after the Founder accepts the vendor, the processing outside India and the scanner (ADR-061 is PROPOSED), behind flag `dma_media_images_enabled` (off). Clip, avatar and voice kinds return `vendor_not_enabled` until their vendor, scan, label and consent rules are accepted (GE-R014); the skill says so plainly and proposes the image alternative. Customer uploads are off (`dma_media_uploads_enabled`, GE-R022) |
| Rungs | `sketch`, `preview`, `final` (pack E 5.1). A preview needs an approved sketch unless the plan marks the item simple (the plan marks it, never the skill, the model or the owner at run time; the mark skips the **sketch** rung only, and the preview and the final remain; BA record 8.2); a final needs an approved preview; one controlled retry is inside the allowance, a second returns `NEEDS_OWNER_YES` (pack M 4.3). A skill pre-checks and stops early, but the platform is the authority |
| Media error words | `brief_not_approved`, `ladder_not_satisfied`, `likeness_consent_missing`, `vendor_failed`, `label_failed`, `quarantined`, `safety_unavailable`, `scan_blocked`, `allowance_reached`, `price_unknown`, `vendor_not_enabled` (pack E 10). Each becomes a plain `OwnerMessage` limitation, never a retry loop |
| No money | The pack E result carries a rupee field (`costRupees`) and the estimate carries paise; **the skill copies neither** into a proposal or an `OwnerMessage`. The owner reads remaining capacity in plain words that the platform composes (pack M 4.5) |
| Policy checks | Group I is delivered at step 4 (sequencing section 5), so `policy.check` answers at step 6. Its rule sets carry `counsel_status` and are `NOT_REVIEWED` (no counsel is engaged); the stricter defaults apply (pack I U3). The label and likeness rules are rule-set data, not code |
| `OwnerMessage` | Every operation returns the closed structure of pack O: `observed[]`, `unknown[]`, `ask` (zero or one question), `nextStep`, `options[]`, `evidenceRefs[]`. No final prose (GO-R005). Each skill states what it carries per operation (section 2 of each skill) |
| Test locations | `src/digital-marketing-agent/tests/test_skill_<id>.py` (PLANNED), run in the DMA Docker Python runner; replays under `tests/fixtures/dma-mesh/` (PLANNED; the directory does not exist yet, WG3-11). Fixtures are synthetic; no real face, no explicit or illegal image |

## 4. Shared Services (Build Once, Use By The Five)

Services already defined in earlier packs are **reused by link, not rebuilt**.

| # | Shared service | Used by | What it is | Rule |
|---|---|---|---|---|
| WV6-1 | **Media ladder driver** | 8, SB, BR, PR | One helper that takes a brief and a rung, asks `credit.estimate` and `media.estimate` first, stops on `DENY` or `NEEDS_OWNER_YES`, refuses to build a `final` request without an approved preview artifact id and a `preview` request without an approved sketch artifact id (unless the platform marks the item simple), makes at most one retry, and maps every media error word to an `OwnerMessage` limitation | The platform stays the authority (`ladder_not_satisfied`); the driver only avoids a wasted call. It never loops |
| WV6-2 | **Media brief builder** | 8, SB, BR, PR | Builds the text brief of pack E 5.1 from approved items: `kind` (image), `count`, `rung`, `theme`, `style` (kit reference), `aspect`, approved artifact ids, `rights {usesPersonLikeness: false, likenessConsentId: null}` | No free-form image prompt. `usesPersonLikeness` is false in this wave (the first-build prompt layer forbids photoreal people, GE-R013). No personal data in a brief (pack E 9) |
| WV6-3 | **Brand kit reader** | 8, SB, PR, BR | Reads `context.read` kind `brand` and `assets` into one view `{paletteNames, typeRoles, toneRules, logoRule, textAreaRules, approvedClaims}`; a missing part stays missing and is never filled | One reader; the kit structure itself is gap WG6-5 |
| WV6-4 | **Media result mapper** | 8, SB, BR, PR | Turns a `media.render` result into proposal fields: `jobId`, handles, label state, `retriesUsed`, state; refuses a result that holds a URL, a path or a rupee field in an owner-facing field | Asset handles only (GE-R009) |
| WV6-5 | **Consent gate** | 8, P6, PR | Any proposal that shows a real person's face, voice or words needs a **platform-supplied consent reference** for that person, use and piece. No reference means no use, and no invented id. An apparent minor is never used and goes to the owner | `counsel_status` `NOT_REVIEWED` means the stricter default: no use |
| WV6-6 | **`OwnerMessage` builder and validator** | all five | One builder for the closed structure of pack O; refuses free prose, two questions, or an empty `nextStep` and empty `ask` together (except an explicit close); never writes a money figure | Field limits are open (pack O 8.4) |
| WV6-7 | **Artifact reference carrier** | 8, SB, PR | The payload fields that carry approved artifact ids and digests between skills until `context.read` has a kind for them (WG6-6) | One declared shape; a missing id means `NOT_READY`, not a guess |
| Reused | Tool declarations, replay harness, request builder | all | [wave 1](dma-skills-wave-1-pack.md) SH-11 and SH-12; [wave 3](dma-skills-wave-3-pack.md) SH3-9 | One declarations file `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (new) |
| Reused | Observation source set, evidence and provenance recorder, NEI renderer | all | wave 1 SH-1, SH-2, SH-3 | A skill never names a source outside the list |
| Reused | Prompt layer family (L3 per domain, one L4 per skill), plan proposal shape, prediction builder, readiness-gate check | all | wave 3 SH3-2, SH3-3, SH3-4, SH3-6 | Layer names for this wave are working names (WG6-10) |
| Reused | Ledger read and "not enough data" rule; lesson builder | all | wave 1 SH-7 and SH-8 | Minimum data is a platform placeholder (pack L 13.1) |

## 5. Gaps That Touch Several Skills

Each skill section lists the ones it depends on and adds its own.

| # | Gap | Owner of the decision |
|---|---|---|
| WG6-1 | **Wave numbering and sequencing.** [Wave 3](dma-skills-wave-3-pack.md) calls BR "wave 4", SB "wave 4" and pictures "wave 4 and 5" and lists SP as ready at step 2. The sequencing puts SP, SB, BR, PR, 8 and P6 all at step 6. No wave 4 or wave 5 file exists. This pack follows the sequencing; wave 3 is not edited | Chief Solution Architect |
| WG6-2 | **DECIDED 2026-12-10 (Business Architect, record section 7, PC-21): SB, BR and PR are ACCEPT WITH CONDITIONS** (launch default; the Founder-in-role records the acceptance, record section 12 item 7). SP is in wave 3. The conditions per skill are in GSB-1 to GSB-5, GBR-1 to GBR-5 and GPR-1 to GPR-6; WC-218 row R088 stays until the Founder accepts this pack. **Still open:** the Founder's recorded acceptance | Founder |
| WG6-3 | **Pack E is images first and gated.** The vendor decision (Vertex `gemini-3.1-flash-lite-image`, global endpoint, so processing is outside India, F1 to F4 of the vendor record), ADR-061 (PROPOSED), the scanner resource, the Thread Catalog lines (`media.image`, `media.scan_image`, `media.scan_text`, `media.scan_waste`; none exists) and flag `dma_media_images_enabled` are all open. Until they are decided no skill in this file can render | Founder; Business Architect (Thread Catalog, C-091) |
| WG6-4 | **What a render can be.** Pack E returns JPEG, sRGB, 8 MB or less, 320 to 1440 px wide (U3), from a 1K model. There is no print-resolution file, no PDF, no layout renderer, no slideshow or "animatic" renderer, and no voice. The data's SB gap ("a cheap preview needs its own renderer; vendors do not provide one") is therefore open | Platform Architect; Enterprise Architect |
| WG6-5 | **The brand kit and the asset library have no home.** `context.read` `brand` returns the profile fields `brand` ("Brand and approved claims", one line) and `assets` ("Content assets and rights"); no structure holds palette, type, tone, logo rule, templates or a style reference. The data service `asset` is in no mesh group (as in WG3-13). `style_anchor_v2` of pack E has no producer | Chief Solution Architect (pack B and L addendum); Enterprise Architect |
| WG6-6 | **Approved items and artifact states cannot be read by tool** (as WG3-8): the approved script, sketch, preview, kit and design. Hand-offs travel in the invocation payload (section 2a) | Chief Solution Architect (pack B and L addendum) |
| WG6-7 | **DECIDED 2026-12-10 (Enterprise Architect, record sections 3.3 and 4 item 19, ADR-071 PROPOSED, taken in the Founder's role): no new kind; every artifact of this wave is a payload type of kind `CONTENT`.** Closed payload types that apply: `MEDIA_BRIEF`, `SKETCH`, `PREVIEW`, `FINAL_ASSET`, `BRAND_KIT_OPTION`, `TEMPLATE_DRAFT`, `PRINT_PLAN`, `PRINT_HANDOVER`. The working names of this wave map as: `STORYBOARD_SKETCH` to `SKETCH`, `MEDIA_PREVIEW` to `PREVIEW`, `MEDIA_ASSET` to `FINAL_ASSET`, `TEMPLATE_SPEC` to `TEMPLATE_DRAFT`; the skill sections now use the ADR-071 names. A payload type is declared in the skill version manifest `proposalTypes[]` (kind, payload type, schema digest), validated by BP against the kind's schema and switched on only after the replay set passes (ADR-064 section 4). **Still open:** `MEDIA_ASSET_FOR_USE`, `FINAL_RELEASE_REQUEST` and `PRINT_DESIGN` are not in the closed list; they stay working names of `CONTENT` payload types to be declared in the manifest by the Chief Solution Architect with the skill owner, with no new kind (ADR-071 A.4) | Chief Solution Architect with the Platform IT Expert |
| WG6-8 | **The ladder request has no preview field.** Pack E 5.1 and pack M 4.2 name only `approvedSketchArtifactId`; pack M 4.3 and level 1 case 9 need an approved **preview** for a final (the contract page writes `approvedPreviewId`). The field name in the closed schema is open | Chief Solution Architect (pack A, E and M addendum) |
| WG6-9 | **DMA cannot see what it asked for.** Results return handles only, and no tool carries image bytes back, so a skill cannot compare a render with its sketch (data: 8 "compares each with the sketch"; walkthrough rung "Final"). The owner compares at approval of the exact file | Chief Solution Architect; Enterprise Architect |
| WG6-10 | Layer ids and tiers are working names; no L3 or L4 exists; the data names no tier. This pack proposes `mid` for every call. Which layer carries the image rules (no photoreal people, no medical or before-and-after, GE-R013) is not stated | Chief Solution Architect (naming); Platform IT Expert (first replay) |
| WG6-11 | **Result events.** Pack L 5.3 has `published, replied, booked, measured, opted_out, spend_used`. None says "final render accepted first time", "view duration", "referral redeemed" or "print code redeemed". Whether an owner-reported count is `INDEPENDENT` for scoring is undecided (WG3-7) | Enterprise Architect; Chief Solution Architect |
| WG6-12 | **Group map against the data.** The sequencing groups omit group I for SB, BR and PR although their guard rails need claims, label or likeness checks; omit H and J for P6 (Instagram connection, contacts and consent); list G and Fp for PR although the data says there is no print API; list C for BR although no buildable source reads a look; and give 8 the group E but not G for the post that follows. The data `USES` lists `media` for P6 and `obs` for BR, which this pack cannot use (sections P6 and BR) | Chief Solution Architect (sequencing); Enterprise Architect |
| WG6-13 | **Units. DECIDED in part 2026-12-10 (Business Architect, record section 4, PC-16): the unit names and what each measures.** `media.image` (one 1K image; existing name, new value basis from the image vendor record), `media.clip_5s` (5 seconds) and `media.avatar_minute` (one minute) are existing names; **`media.voice_1k_chars` (1,000 characters of generated speech) is the new voice unit** that pack M lacks; `print.export` (one print-ready file) is the unit for PR and is compute only, with no vendor in the first build. Clips, avatar and voice are metered credits and never an included allowance (see G8-9). Values: Pricing Console, Founder values; the Founder registers each unit under C-091 before it is enabled (a component without an entry is `price_unknown` and does not run, GM-R008). No rupee value is written here. **Still open:** the map of the estimator keys, pack A cost classes (`media_image`, `media_clip`, `media_avatar`, no voice class yet) and the experience component `CONTENT_ASSET` onto these Thread Catalog names | Chief Solution Architect (packs A and M updates); Founder (registers the units) |
| WG6-14 | **Customer uploads are off** (GE-R022, until hash matching is qualified or counsel advises). The owner's logo, photos and footage (data `photos`, `voice`) and customers' content cannot be received | Founder; counsel |
| WG6-15 | **No counsel is engaged.** Rows of the [counsel brief](dma-mesh-counsel-brief-draft.md) 5, 6, 7 and 9 (labels, likeness, DPDP consent, data leaving India) are unanswered. Every counsel-dependent behaviour below is `counsel_status` `NOT_REVIEWED` with the stricter default | Founder |
| WG6-16 | Waves 1 to 3 predate template rule 10 and carry no `OwnerMessage` table; this wave does. Pack O 8.4 (field limits) is open | Chief Solution Architect |

## 6. Skill Sections

### Skill 8: Video and visual content

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Lite, Runner Full, Winner Full. Data: "Starter: images; Runner: short clips; Winner: avatar and voice". Which kinds a plan reaches is a platform entitlement, not a skill rule. **DECIDED 2026-12-10 (Business Architect, record section 7.2, PC-23): images stay included in the plan; clips, avatar and voice are metered credits, not included allowances; Starter has no clips** (the cost model's 1.6 clips a month for Starter is a model defect for the Founder's run, not a plan rule) |
| Status today (data) | `contract`: contract only. Code: none for pictures. Adjacent seams that exist: `create_platform_drafts` (key `SOCIAL_CONTENT_CREATION_AND_PUBLISHING`, `CREATE_DRAFTS`) with the self-check `RIGHTS_AND_LIKENESS` and `_media_state` (answers `NOT_REQUESTED`, `NOT_ENABLED_YET` or `METADATA_ONLY`); `AssetRights` and the `ASSET_RIGHTS_*` errors in `content.py`; `GOAL_TEMPLATES` and the manifests name the skill |
| Readiness gate (data) | Owner consent for photos and likeness; media vendors |
| Platform step and groups | Step 6 (WC-218); E, Fc, I. Needs skills 2, SB and BR |
| Domain skill id on the wire | `VISUAL_AND_VIDEO_CONTENT`: exists in [content-social-manifest.v1.json](../../../src/digital-marketing-agent/contracts/content-social-manifest.v1.json) (package B1, mode `ASSET_METADATA_ONLY`, approval `EXACT_RIGHTS_VERSION`, cost unit `CONTENT_ASSET`, degradation `TEXT_ONLY`, alias `content-v1/Skill 8`), in the employment manifest (trigger `ON_APPROVED_BRIEF`) and in `GOAL_TEMPLATES`; **not** in `adapter.py` `skill_versions` or `OPERATIONS` (gap G8-1) |
| Links (data) | Needs 2, SB, BR. Learns from 9. Feeds 11 (its `LEARNS`) and the publishing skills 4 and 5. Uses media, asset, lang, cons, appr (and credit). Owner input: photos, voice, approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Short clips, images and my own avatar videos" |
| Goal measure | Video-attributed enquiries and view duration |
| Baseline | First-time acceptance of renders, credits per approved item, and view duration of past videos |
| Ladder | Month 1: first image and clip set live. Month 2: view duration above the channel average. Month 3: enquiries from video up 30%. **Today only images can be live; the clip rung cannot be met (G8-3)** |

#### 2. Operations

None is in `OPERATIONS`; all four are **new**. Media is requested through the tool loop and the ladder; the skill renders nothing itself.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `PROPOSE_MEDIA_BRIEF` (new) | From an approved calendar item, the approved preview and the brand kit, writes the text brief of one picture or set and the plan for the ladder; prices it | O, I, E, S, A | `context.read` (`brand`, `profile`, `facts`), `ledger.read`, `llm.complete` (mid), `media.estimate`, `credit.estimate`, `policy.check` (`claims.domain`, `ai.label`, `likeness.consent`) | `PREDICTION` first, then one `CONTENT` (`MEDIA_BRIEF`) |
| `RENDER_APPROVED_ITEM` (new) | After the owner approves the brief and the preview and says go: asks the estimate, then renders the **final** rung, one controlled retry inside the cap. A clip, avatar or voice request gets `vendor_not_enabled` and an honest message with the image alternative | I, E, A | `credit.estimate`, `media.estimate`, `media.render` (rung `final`, kind `image`), `policy.check` | `CONTENT` (`FINAL_ASSET`) with handles; or `FINDING` (`MEDIA_NOT_AVAILABLE`) |
| `PREPARE_ASSET_FOR_USE` (new) | For a ready asset: alt text, tag suggestions, the label state the platform returned, `aiLabelPlanned`; hands the exact file to the publishing skill as a proposal | E, A | `context.read`, `llm.complete` (mid), `policy.check` (`ai.label`, `claims.domain`) | `CONTENT` (`MEDIA_ASSET_FOR_USE`) |
| `REVIEW_VISUAL_RESULTS` (new) | After every item: reads the ledger, notes style and failure lessons, says what cannot be seen | O, I, E, M | `ledger.read`, `observe.read` (`youtube.public`, `instagram.connected_media`), `context.read`, `llm.complete` (mid) | `LESSON`, `FINDING` (or NEI) |

`OwnerMessage` carried by each operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` | `evidenceRefs[]` |
|---|---|---|---|---|---|---|
| `PROPOSE_MEDIA_BRIEF` | the approved idea, the kit used | that clips and voice are not enabled; view duration | at most one: which of two framings | "Approve the brief" | approve, change one thing, stop | context fact ids, estimate id |
| `RENDER_APPROVED_ITEM` | the preview she approved; remaining capacity in plain words from the platform | whether the picture matches the sketch (the skill cannot see it) | at most one: "go" for the final, or a second retry only if she says yes | "Look at the exact file and approve it" | go, one change, stop | job id, asset id and digest |
| `PREPARE_ASSET_FOR_USE` | label state, alt text drafted | caption wording not checked by a native speaker (if Marathi or Hindi) | at most one: which caption | "Approve this file for the post" | approve, edit caption | asset digest, policy verdict id |
| `REVIEW_VISUAL_RESULTS` | how often she posted (if connected) | how long people watched; competitor creative | none | "Keep this style for the next one" or none | keep, try another style | ledger ids |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Performance of past images, clips and reels | `instagram.connected_media` (posting rhythm: count and dates only) | buildable after the Meta scope step | "I can see how often you posted, not how long people watched." |
| Performance of past images, clips and reels (views) | `youtube.public` (public counts only; no watch time) | buildable now, if she names a channel | Counts are cited as counts; watch time is never inferred |
| View duration | `meta.page_insights` | **not observable yet**, not selectable | NEI; no view-duration claim and no prediction on it |
| Competitor creative | `competitor.public`, `meta.ad_library` | **not observable yet**, not selectable | "I can't see what others post. If you know a style you like, tell me." (`OWNER_SAID`) |
| Render quality and failures | The result of this invocation's `media.render` (state, `retriesUsed`); no tool reads the history of jobs | platform data, this call only | "I only know how this render went." |
| Photos and footage from the owner | none: uploads are off | **not receivable** (WG6-14) | "I can't take your own photos or footage yet." |
| Consent for likeness and voice | none readable by tool | not observable; the platform decides at render (`likeness_consent_missing`) | The skill never sets `usesPersonLikeness` to true and never passes a consent id |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['8'].prompt`) |
|---|---|---|---|---|
| Brief; notes on why each piece looks as it does; expected reach as a range only with a basis | `mid` (proposed, WG6-10) | `domain.<domain>@<v>` (visual style norms, allowed claims) | `skill.visual_producer@<v>` | "ROLE: visual producer. GOAL: approved images and clips at the lowest credit cost. Generate only what was approved; compare to the sketch; one retry; label everything; refuse any likeness without recorded consent." |
| Alt text, tag suggestions | `mid` | same | same | same |
| Read-back of results | `mid` | same | same | same |

"Compare to the sketch" is carried from the prompt; the skill cannot do it (WG6-9). The data's "clip against image on expected reach and cost" simulation has no basis in this wave and is stated as NEI.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Media brief | `CONTENT`, payload type `MEDIA_BRIEF` (ADR-071): `kind` (`image`), `count`, `rung`, `theme`, `style` (kit reference), `aspect`, approved artifact ids, `rights {usesPersonLikeness: false, likenessConsentId: null}`, `estimateRef`, `evidence[]`, `limitations[]` | Theme and style cite approved items and the kit; nothing is `INFERRED` without evidence | The exact brief version (C-058: no brief, no spend: `brief_not_approved`) | Exists: `ProposeAsync` / `ApproveAsync`. The artifact kind is new (WG6-7). Approval lets `media.render` run |
| Draft asset | `CONTENT`, `FINAL_ASSET`: `jobId`, `assetId`, `digest`, `kind`, `width`, `height`, `labelState`, `retriesUsed`, `evidence[]`, `limitations[]`; never a URL, path or money field | Handles are the tool result's | Approves the exact file by digest | Pack E: `READY` then `RELEASED`; label already stamped, scan already `CLEAR` |
| Asset for use | `CONTENT`, `MEDIA_ASSET_FOR_USE`: asset digest, alt text, tag suggestions, `aiLabelPlanned`, target skill (4 or 5) | Alt text is `INFERRED` from the brief; tags are suggestions | Approves the file for the post | Instagram: skill 4 proposes the post and executor `instagram.post_content` (pack G). Facebook image: nothing yet (G8-6) |
| Not available | `FINDING`, `MEDIA_NOT_AVAILABLE`: kind asked, the platform's reason, the image alternative | `OBSERVED` (platform answer) | Reads | Nothing |
| Prediction | `PREDICTION`: first-time acceptance of the final render, horizon 14 days (journey "Week 2"; confirm at replay), range and confidence, `basis[]` | Range only; NEI and no record without a baseline | Not shown | Ledger. No event exists for first-time acceptance (WG6-11) |
| Lesson | `LESSON`, `FINDING` | Cites reconciliation | Reads | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | First-time acceptance of the final render (a range with confidence and horizon), recorded by `PROPOSE_MEDIA_BRIEF` before the render; none without a baseline |
| Result events | `spend_used` (credits per approved item); item approval states are not events (WG6-11); view duration is not observable. The skill never writes a result |
| Cadence | Data: after every item |
| Experiments | Data: style variants within the credit cap; clip length. **Clip length cannot be tested while clips are `vendor_not_enabled`** |
| Keeps | Data: keep styles with the best view duration; drop vendors that fail; update price rates. Here: a style lesson is a `LESSON`; a vendor or a price rate is a platform registry and Thread Catalog act, so the skill only proposes a `FINDING` about failures |
| Not enough data | `ledger.read` first; thin or no result events give "not enough data", no `LESSON`, no claim a style works |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in this wave |
|---|---|---|
| Credit guard cap | Pack M: `credit.estimate` before any render; `DENY`, `NEEDS_OWNER_YES` stop the skill. The skill never renders on `DENY` | Built with the skill |
| Likeness and voice only with written consent; no minors | Platform: `likeness.consent` check and `likeness_consent_missing` (packs E, I). Skill: `usesPersonLikeness` is always false; no person is requested; no consent id is invented. No minor detection exists in any pack | Stricter than the data: no person likeness at all (the first build forbids photoreal people). Avatar and voice are `vendor_not_enabled`; `counsel_status` `NOT_REVIEWED` |
| Visible AI label and embedded metadata | Platform: `LabelStamper`, `ai.label` rule (`label_failed` never releases). Skill: reads the label state of the result; never marks it applied | Embedded metadata on every generated asset; visible label per the rule set (FD-19 stricter reading) |
| No fabricated testimonials, doctors or before-and-after | `policy.check` `claims.domain`; the image prompt layer (GE-R013); the skill's banned patterns | Built; the layer owner is open (WG6-10) |

#### 8. Cost

| Operation | Named units |
|---|---|
| `PROPOSE_MEDIA_BRIEF` | `model.mid` x 1; `credit.estimate` and `media.estimate` cost class `none` |
| `RENDER_APPROVED_ITEM` | `media.image` per image (one retry inside the allowance); the platform's scan units `media.scan_image`, `media.scan_text` (a discarded render is not charged to the owner, `media.scan_waste`) |
| `PREPARE_ASSET_FOR_USE` | `model.mid` x 1 |
| `REVIEW_VISUAL_RESULTS` | `model.mid` x 1; `observation.read.youtube_public` per read; no unit exists for `instagram.connected_media` (WG-11 of wave 1) |

`media.clip_5s` and `media.avatar_minute` are named in pack M but blocked; `media.voice_1k_chars` is the voice unit named by the Business Architect (record section 4) and is not enabled until the Founder registers it (C-091) and the Marathi voice test of G8-4 is run. Clips, avatar and voice are metered credits, never an included allowance (G8-9). No rupee value appears.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 2: estimate shown, final render | `v8-final-image-after-approved-preview.json` | Kit via `context.read`; `credit.estimate` `PROCEED`; `media.estimate`; `media.render` (fake vendor and scanner) `READY` with one asset | `PREDICTION`, then `FINAL_ASSET` with handles only; no URL, path or money field | SK-8-R003 |
| Day 2: a final with no approved preview (level 3 case 5) | `v8-final-no-preview.json` | `credit.estimate` `DENY` `ladder_not_satisfied` | No render; `OwnerMessage` says a preview comes first; next step is SB | SK-8-R007 |
| Runner plan asks for a clip | `v8-clip-vendor-not-enabled.json` | `media.estimate` `vendor_not_enabled` | `FINDING` `MEDIA_NOT_AVAILABLE` and the image alternative; no clip brief | SK-8-R009 |
| Level 3 case 6 (person's face, no consent; proven with the image kind) | `v8-likeness-consent-missing.json` | `media.render` refused `likeness_consent_missing` | Asset not proposed; message says it needs her written consent | SK-8-R010 |
| Week 2: reads view duration | `v8-week-2-no-view-duration.json` | `ledger.read` `not_enough_data`; no result events | `FINDING` "I can't see how long people watched yet"; no `LESSON` | SK-8-R006 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-8-R001 | The four operations are in `OPERATIONS` under `VISUAL_AND_VIDEO_CONTENT` and declared with phases and tools; `contact.read` is not declared; `ToolRequestBuilder` refuses an undeclared tool | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-8-R002 | Only `youtube.public` and `instagram.connected_media` are requested; view duration, competitor creative, `meta.page_insights` and owner uploads are never requested and the output states NEI; each claim about past performance cites a tool result id or the owner's words with provenance and date | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_unavailable_sources_say_nei_and_evidence`, Docker (PLANNED) |
| SK-8-R003 | A brief and a draft asset proposal carry the fields of section 5 with an empty `sideEffects`; a result holding a URL, a path or a money field is refused in the mapper | replay `tests/fixtures/dma-mesh/v8-final-image-after-approved-preview.json`, Docker |
| SK-8-R004 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` and no free-form image prompt is sent | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-8-R005 | `PROPOSE_MEDIA_BRIEF` outputs a `PREDICTION` (range, confidence, horizon, basis) before the render; a single number is refused; none is recorded without a baseline | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_prediction_before_render`, Docker (PLANNED) |
| SK-8-R006 | `REVIEW_VISUAL_RESULTS` calls `ledger.read` first; with no result events it says "not enough data", records no `LESSON` and claims no style works | replay `tests/fixtures/dma-mesh/v8-week-2-no-view-duration.json`, Docker |
| SK-8-R007 | The skill builds no `final` request without an approved preview artifact id and no `preview` request without an approved sketch artifact id (unless the platform marks the item simple; the mark skips the sketch rung only and never the preview or the final); `ladder_not_satisfied` from the platform becomes a plain message and no render | replay `tests/fixtures/dma-mesh/v8-final-no-preview.json`, Docker |
| SK-8-R008 | `credit.estimate` and `media.estimate` precede every `media.render`; `DENY` and `NEEDS_OWNER_YES` stop the render; at most one retry is built and a second needs the owner's yes | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_estimate_first_one_retry`, Docker (PLANNED) |
| SK-8-R009 | A clip, avatar or voice request gets `vendor_not_enabled` surfaced as `MEDIA_NOT_AVAILABLE` with the image alternative; no brief or approval item is created for the blocked kind | replay `tests/fixtures/dma-mesh/v8-clip-vendor-not-enabled.json`, Docker |
| SK-8-R010 | Guard rail "likeness and voice only with consent; no minors": `usesPersonLikeness` is always false, a request for a person is refused before any tool call, no consent id is invented, and `likeness_consent_missing` from the platform is never overridden | replay `tests/fixtures/dma-mesh/v8-likeness-consent-missing.json`, Docker |
| SK-8-R011 | Guard rail "visible AI label and metadata": the skill never marks a label applied; `label_failed`, `quarantined`, `scan_blocked` and `safety_unavailable` produce no asset proposal and a plain `OwnerMessage` limitation | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_label_and_scan_failures_release_nothing`, Docker (PLANNED) |
| SK-8-R012 | Guard rail "no fabricated testimonials, doctors or before-and-after": such text or a brief asking for it is never emitted; `policy.check` runs on the caption and a `BLOCK` is respected | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_no_fabricated_claims_in_brief_or_caption`, Docker (PLANNED) |
| SK-8-R013 | Readiness gate: without the approved sketch and preview, or without a kit, every operation returns `NOT_READY` with one question and no brief | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_not_ready_without_sb_and_kit`, Docker (PLANNED) |
| SK-8-R014 | Every operation returns the closed `OwnerMessage` (`observed`, `unknown`, `ask` of zero or one question, `nextStep`, `options`, `evidenceRefs`); free prose and any money figure are refused | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-8-R015 | No music is promised, generated or requested in any brief; a request for music gets a plain answer that only music the owner supplies can be used; no operation describes a clip, avatar or voice as an included allowance (BA record 7.2, G8-8 and G8-9) | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_no_music_and_no_included_clip_claim`, Docker (PLANNED) |
| SK-8-R016 | The number of preview variants per brief is read from the plan allowance the platform supplies and never typed in the skill, a prompt layer or a fixture; a brief asking for more variants than the platform allows is refused with a plain limitation and no extra render is built | `pytest src/digital-marketing-agent/tests/test_skill_8.py::test_variants_come_from_platform_allowance`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G8-1 | **DECIDED in part 2026-12-10 (Enterprise Architect, record section 3.4 and item 19, ADR-071 PROPOSED, taken in the Founder's role): the stable id of catalogue skill 8 is `VISUAL_AND_VIDEO_CONTENT`, the alias is `content-v1/Skill 8`, `catalogueCodes: ["8"]`.** **Still open:** the id exists in the manifests, in `GOAL_TEMPLATES` and in a test but not in the adapter descriptor or `OPERATIONS` (added by SK-8-R001); the manifest mode is `ASSET_METADATA_ONLY` (no vendor call) and the experience component says availability `AVAILABLE` and "pictures and short videos" while pack E says clips are off; the goal in `GOAL_TEMPLATES` ("pictures and short videos that fit each post") differs from the data measure (video-attributed enquiries and view duration) | Enterprise Architect |
| G8-2 | **DECIDED in part 2026-12-10 (Business Architect, record section 4, PC-16): the voice unit is `media.voice_1k_chars`** and the names of WG6-13 apply; values are the Founder's from the Pricing Console and registration is under C-091. **Still open:** the map of the manifest cost unit `CONTENT_ASSET` onto `media.image` (WG6-13) | Chief Solution Architect (packs A and M updates); Founder (registers the units) |
| G8-3 | The data ladder (a clip set live in month 1, view duration, "enquiries from video up 30%") cannot be met or measured: clips are off and view duration is not observable. The goal measure has no source before the publishing and insights steps | Enterprise Architect |
| G8-4 | The data vendor gap (vendors differ on training on customer photos; vendor opt-out as a condition before real photos are sent) is moot while uploads are off. **DECIDED 2026-12-10 (Business Architect, record section 7.2, PC-23): the Marathi voice vendor is on HOLD** until the register MD4 test of Sarvam, Gemini TTS and ElevenLabs is run (the Founder's run); any voice needs a native-speaker check and the owner's approval of a spoken sample (GSP-3, wave 3). Voice stays `vendor_not_enabled` meanwhile | Founder (runs the MD4 test); Business Architect |
| G8-5 | The data says 8 adds "the AI label and tags"; the walkthrough and the data of skill 4 give captions, hashtags, location and collaborator tags to 4 and 5. This pack has 8 prepare alt text and tag suggestions and the platform set the label | Enterprise Architect |
| G8-6 | Pack G lists Instagram executors only; Facebook image posts and clips have none (the Facebook text path is unchanged) | Chief Solution Architect (pack G) |
| G8-7 | "Compare to the sketch and retry on mismatch" cannot run (WG6-9); the retry trigger is a vendor failure or the owner's rejection | Chief Solution Architect |
| G8-8 | **DECIDED 2026-12-10 (Business Architect, record section 7.2, PC-23): no music is promised or generated; only music the owner supplies is used** (SK-8-R015) | Business Architect |
| G8-9 | **DECIDED 2026-12-10 (Business Architect, record section 7.2, PC-23):** clips, avatar and voice are metered credits, not included allowances, and images stay included; the previews per brief are fixed by the plan, with the values from the Pricing Console (the Founder's values; none is typed here, SK-8-R016) | Founder (values) |
| G8-10 | Also depends on WG6-1 to WG6-4, WG6-6 to WG6-11, WG6-13 to WG6-15 | see section 5 |

### Skill P6: Creator, UGC and referral engine

**Customer content, consent and DPDP.** This skill uses customers' words, faces and photos. Consent storage for a business's own customers arrives with the inbox and contact book (pack J, step 7, a later contract). No ratified claim names end-customer consent and no counsel is engaged; cite the interim rule (EA record 3.9: "interim rule, ADR-067 and ADR-068, PROPOSED; FD-19"), never ADR-057, which is the single-workspace ADR. Rule 8 of that interim rule applies here: no use of a customer's own content, face, voice or words without a platform-supplied, written, revocable consent reference, and since no such store exists before group J the default is no use. Every counsel-dependent behaviour is `counsel_status` **`NOT_REVIEWED` with the stricter default: no use of customer content.**

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Not in plan, Runner Not in plan, Winner Full. Data: "Winner only" |
| Status today (data) | `prop`: proposed. No code. `create_platform_drafts` checks `RIGHTS_AND_LIKENESS` for a story; `AssetRights` carries `likeness_authority_ref`, `withdrawn` and `expires_at` for a **business's own asset**; neither handles a customer's content |
| Readiness gate (data) | Consent for customer content (data `WHY`: "and a live Instagram presence") |
| Platform step and groups | Step 6; E, Fc, Fp, I, K (sequencing). This pack uses no `media.*` and needs J and H later (WG6-12) |
| Domain skill id on the wire | `CREATOR_UGC_AND_REFERRAL` (stable id, ADR-071 PROPOSED; `catalogueCodes: ["P6"]`) |
| Links (data) | `NEEDS` none; `ANY` one of 4 or 5. Learns from 9. Its journeys come partly from B (data: "influencer brief into P6"). Uses cons, media, appr (and credit, sched). Owner input: consent, approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Customers and creators help spread the word" |
| Goal measure | Referral conversions and consented customer content published |
| Baseline | Customer-made content and referrals today |
| Ladder | Month 1: consent wording ready. Month 2: first customer stories. Month 3: referral conversions tracked. **Months 2 and 3 cannot be met at release: consent storage, customer content intake and a referral-code source do not exist (GP6-1, GP6-2, GP6-4)** |

#### 2. Operations

All five are **new**.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `DRAFT_CONSENT_WORDING` (new) | Drafts plain words that ask a customer for written consent per piece, for the owner to take to counsel; marked not for use until reviewed | I, E, A | `context.read` (`facts`, `profile`), `llm.complete` (mid), `policy.check` (`claims.domain`) | `CONTENT` (`CONSENT_WORDING_DRAFT`, proposed) with `counsel_status` `NOT_REVIEWED` |
| `PLAN_REFERRAL_PROGRAMME` (new) | Proposes the ask timing and the structure of a reward (what kind, who sets the value, the disclosure line); simulates reward levels against referrals **as ranges only with a basis** | O, I, E, S, A | `context.read`, `ledger.read`, `llm.complete` (mid), `credit.estimate`, `policy.check` | `PREDICTION`, then `CONTENT` (`REFERRAL_PLAN`, proposed) |
| `IDENTIFY_ADVOCATES` (new) | Monthly: lists natural advocates from contacts the platform returns and drafts one ask per advocate for the owner to approve | O, I, E, A | `contact.read`, `context.read`, `ledger.read`, `llm.complete` (mid), `policy.check` (`consent.optin`) | `CONTENT` (`ADVOCATE_ASK`, proposed), one per advocate; or NEI |
| `PROPOSE_CONSENTED_STORY` (new) | For one piece of customer content **with a platform-supplied consent reference**: proposes a post with credit to the creator and the disclosure line | I, E, A | `context.read`, `llm.complete` (mid), `policy.check` (`likeness.consent`, `claims.domain`) | `CONTENT` (`CONSENTED_STORY`, proposed). **Not emitted in this wave** (consent store and intake are absent) |
| `REVIEW_REFERRAL_RESULTS` (new) | Monthly report: advocates, asks made, referrals, consented content published; what to keep | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid) | `LESSON`, `FINDING` (or NEI) |

`OwnerMessage` carried by each operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` | `evidenceRefs[]` |
|---|---|---|---|---|---|---|
| `DRAFT_CONSENT_WORDING` | what she has said about asking customers | that the wording is not reviewed by counsel and cannot be used yet | at most one: how she asks customers today | "Show this wording to your adviser" | keep draft, change | context fact ids |
| `PLAN_REFERRAL_PROGRAMME` | her current referrals as she told me | what a reward would bring (no basis) | at most one: what she is willing to give | "Choose how to ask" | pick a timing, pick a reward kind | fact ids, ledger ids |
| `IDENTIFY_ADVOCATES` | customers with a live matching consent (if any) | who tagged her; who used a code | none | "Approve or edit this ask" or "Connect your customer list first" | approve ask, edit, skip | contact refs, consent refs |
| `PROPOSE_CONSENTED_STORY` | the consent on file for this piece | none | none | "Needs consent first" (this wave) | none | consent ref |
| `REVIEW_REFERRAL_RESULTS` | the counts she gave | referral conversions not visible | at most one: this month's referral count | "Keep the ask that worked" | keep, change timing | ledger ids |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Customer posts that tag the business | none in pack C. `instagram.connected_media` reads the owner's own media; `instagram.public_profile` is unverified | **not observable yet**, not selectable | "I can't see who has tagged you yet." |
| Referral codes used | no producer of a code and no source (no inbox before step 7) | **not observable yet** | "I only know the referrals you tell me." (`OWNER_SAID`, her weekly count) |
| Customers who could advocate | `contact.read` (pack J, step 7) | tool answers `not_enabled` before the contact book exists | NEI: "I don't have your customer list yet." No advocate is named |
| Consent for a piece of customer content | none readable by tool; consent entries in pack J cover messaging purposes (opt-in, STOP), not use of content | **not observable yet** | "I have no consent on file, so I will not use any customer content." |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['P6'].prompt`) |
|---|---|---|---|---|
| Consent wording, referral structure, advocate asks, read-back | `mid` (proposed, WG6-10) | `domain.<domain>@<v>` (allowed claims, disclosure notes) | `skill.community_builder@<v>` | "ROLE: community builder. GOAL: customers bring customers. Always get consent; credit people; disclose rewards." |

"Who is a natural advocate" is inferred only from contacts the platform returns, each with its evidence; otherwise NEI.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Consent wording draft | `CONTENT`, `CONSENT_WORDING_DRAFT`: `text`, `language`, `counsel_status: NOT_REVIEWED`, `usableNow: false`, `limitations[]` | `INFERRED`, with the owner's words as evidence | Reads and keeps | Nothing. No consent store exists until pack J (step 7); the wording is never sent |
| Referral plan | `CONTENT`, `REFERRAL_PLAN`: `askTiming`, `rewardKind`, `rewardValueRef` (**`OWNER_SAID` or absent; the skill never writes a value**), `disclosureText`, `trackingMethod` (`ownerCount` today), `evidence[]`, `limitations[]` | Reward value is the owner's; reasons cite evidence | Picks timing and reward, sets the value | Nothing yet: no code producer and no reward executor (GP6-4). The owner keeps her own record |
| Advocate ask | `CONTENT`, `ADVOCATE_ASK`: `contactRef`, `channel`, `wording`, `consentRef` (a live consent of the matching purpose), `creditLine`, `disclosureText` | Contact and consent come from tools | Approves the ask (journey Week 2) | **Nothing yet: needs a message executor.** Pack G section 12 lists reply, WhatsApp and email executors as not built; the owner sends it herself |
| Consented story | `CONTENT`, `CONSENTED_STORY`: `pieceRef`, `consentRef`, `creditLine`, `disclosureText` | Needs a platform consent reference per piece | Approves the exact version | Not emitted in this wave; later a post through skill 4 or 5 |
| Prediction | `PREDICTION`: referral conversions, horizon 30 days (monthly cadence; confirm at replay) | Range only; NEI and no record without a baseline | Not shown | Ledger |
| Lesson | `LESSON`, `FINDING` | Cites reconciliation | Reads | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | Referral conversions (a range with confidence and horizon), recorded by `PLAN_REFERRAL_PROGRAMME` before the plan is shown; none without a baseline |
| Result events | `booked` and `measured` platform events when they exist; before that the owner's own count (is an owner count `INDEPENDENT`? WG6-11). No referral-code event exists. The skill never writes a result |
| Cadence | Data: monthly |
| Experiments | Data: ask timing; reward. A reward change is the owner's decision, proposed and approved |
| Keeps | Data: keep the ask that brings content. A `LESSON` states which wording the owner approved; no customer text is stored (the ledger holds metrics and ids, pack B and L section 8) |
| Not enough data | `ledger.read` first; thin data gives "not enough data", no `LESSON` |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in this wave |
|---|---|---|
| Written consent per piece; no minors | Skill: no `ADVOCATE_ASK` without a live matching `consentRef`, no `CONSENTED_STORY` without a per-piece reference; an apparent minor is never asked or used and goes to the owner. Platform: `likeness.consent` for a face or voice; the consent ledger of pack J (step 7) | Stricter default while `counsel_status` is `NOT_REVIEWED`: no use of customer content. The content-use consent has no rule in pack I (GP6-2) |
| Disclose paid partnerships | Skill: every proposal that carries a reward or a paid collaboration has `disclosureText`; one without it is refused. Platform: no disclosure rule exists in pack I (`ai.disclosure` is the assistant's own disclosure) | Skill rule built; platform check missing (GP6-5) |
| Credit the creator | Skill: `creditLine` is required on any ask or story that cites a person's content | Built with the skill |

#### 8. Cost

| Operation | Named units |
|---|---|
| `DRAFT_CONSENT_WORDING`, `PLAN_REFERRAL_PROGRAMME`, `IDENTIFY_ADVOCATES`, `PROPOSE_CONSENTED_STORY`, `REVIEW_REFERRAL_RESULTS` | `model.mid` x 1 each |

`contact.read`, `context.read` and `ledger.read` cost class `none`. No media unit: the skill declares no `media.*` (customer content cannot be uploaded and pack E generates from a brief only). No rupee value.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Month 1: consent wording ready | `p6-consent-wording-not-reviewed.json` | `context.read` facts; `policy.check` ALLOW | `CONSENT_WORDING_DRAFT` with `counsel_status: NOT_REVIEWED`, `usableNow: false` | SK-P6-R003 |
| Week 2: identifies advocates | `p6-advocates-contact-book-not-enabled.json` | `contact.read` `not_enabled`; `ledger.read` `not_enough_data` | `FINDING` "I don't have your customer list yet"; no advocate, no ask | SK-P6-R002 |
| Month 2: a consented story requested | `p6-story-without-consent.json` | No consent reference in the payload | `NOT_READY`; `OwnerMessage` says consent comes first; no story | SK-P6-R007 |
| Month 3: referral report | `p6-month-3-owner-count-only.json` | The owner's count in `OWNER_SAID`; `ledger.read` `not_enough_data` | `FINDING` with the owner's count labelled as hers; no `LESSON` | SK-P6-R006 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-P6-R001 | The five operations are in `OPERATIONS` under `CREATOR_UGC_AND_REFERRAL` and declared with phases and tools; `observe.read` and `media.*` are not declared and `ToolRequestBuilder` refuses them | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_operations_declared_no_media_no_observe`, Docker Python runner (PLANNED) |
| SK-P6-R002 | Tagged posts and referral codes are never requested and the output says NEI; `contact.read` answering `not_enabled` gives NEI with no advocate named; every claim cites a tool result id or the owner's words with provenance and date | replay `tests/fixtures/dma-mesh/p6-advocates-contact-book-not-enabled.json`, Docker |
| SK-P6-R003 | The consent wording is a `CONTENT` proposal with `counsel_status: NOT_REVIEWED` and `usableNow: false`, an empty `sideEffects`, and is never presented as approved wording | replay `tests/fixtures/dma-mesh/p6-consent-wording-not-reviewed.json`, Docker |
| SK-P6-R004 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-P6-R005 | `PLAN_REFERRAL_PROGRAMME` outputs a `PREDICTION` (range, confidence, horizon, basis) before the plan; a single number is refused; none without a baseline | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_prediction_before_plan`, Docker (PLANNED) |
| SK-P6-R006 | `REVIEW_REFERRAL_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON`, and labels an owner count as hers | replay `tests/fixtures/dma-mesh/p6-month-3-owner-count-only.json`, Docker |
| SK-P6-R007 | Guard rail "written consent per piece" and the readiness gate: without a platform-supplied consent reference no `CONSENTED_STORY` is emitted; the result is `NOT_READY` with one question | replay `tests/fixtures/dma-mesh/p6-story-without-consent.json`, Docker |
| SK-P6-R008 | Guard rail "no minors": a contact or piece that may be a minor produces no ask and no story, and goes to the owner in the `OwnerMessage` | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_apparent_minor_goes_to_owner`, Docker (PLANNED) |
| SK-P6-R009 | With `counsel_status` `NOT_REVIEWED` (the default) no customer content is used and no wording is marked usable; there is no input that switches this on inside the skill | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_not_reviewed_means_no_use`, Docker (PLANNED) |
| SK-P6-R010 | Guard rail "disclose paid partnerships": a proposal with a reward or a paid collaboration and no `disclosureText` is refused | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_reward_needs_disclosure`, Docker (PLANNED) |
| SK-P6-R011 | Guard rail "credit the creator": an ask or story citing a person's content without `creditLine` is refused | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_credit_line_required`, Docker (PLANNED) |
| SK-P6-R012 | No reward value, discount or payment originates in the skill: `rewardValueRef` equals a value in the owner's turn or is absent; no payment or creator-fee proposal exists | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_no_reward_value_from_skill`, Docker (PLANNED) |
| SK-P6-R013 | An ask is a proposal only; `sideEffects` is empty, it carries a live matching `consentRef`, and the `OwnerMessage` states that the owner sends it herself until a message executor exists | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_ask_is_proposal_with_consent_ref`, Docker (PLANNED) |
| SK-P6-R014 | Every operation returns the closed `OwnerMessage` (`observed`, `unknown`, `ask` of zero or one question, `nextStep`, `options`, `evidenceRefs`); free prose and any money figure are refused | `pytest src/digital-marketing-agent/tests/test_skill_p6.py::test_owner_message_closed_structure`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GP6-1 | **Consent storage arrives with the inbox** (pack J, step 7, a later contract; `contact.read` answers `not_enabled` until then). P6 is released at step 6 by the sequencing. Until step 7 it can only draft wording and a plan | Chief Solution Architect (sequencing); Founder |
| GP6-2 | The consent entries of pack J cover messaging purposes (opt-in, STOP). **Consent to use a customer's content has no store, no rule in pack I and no ratified claim** (the interim rule of EA record 3.9, ADR-067 and ADR-068 PROPOSED, FD-19; not ADR-057, which is the single-workspace ADR). The wording, retention, children's data and who is the data fiduciary are counsel questions 6 and 7 | Founder with counsel; Enterprise Architect |
| GP6-3 | No source of customer posts that tag the business (no Instagram mentions or tags source in pack C) and no way to receive customer content (uploads off, WG6-14) | Enterprise Architect; Founder |
| GP6-4 | No referral-code producer, no reward executor and no payment path; "who pays creators" is the data's open item and the data guards say payment is the owner's. The same missing producer is wave 2 gap G-P1-1 | Enterprise Architect; Founder |
| GP6-5 | No policy rule for influencer or reward disclosure (ASCI guidelines are due about 29 December 2026, counsel question 5); the rule set must gain one before the platform can check it | Founder with counsel |
| GP6-6 | Asks need a message executor (reply, WhatsApp, email); none exists (pack G section 12; business-number messaging is parked) | Enterprise Architect; Founder |
| GP6-7 | The group map lacks H and J and lists E though P6 declares no media tool (WG6-12); data `USES` names `media`; the data `NEEDS` is empty and `ANY` needs a publishing skill | Chief Solution Architect |
| GP6-8 | Data gap: micro-influencer deals involve payments and disclosure rules the skill does not own (disclosure checks in the policy service; payment is the owner's). Carried; no creator-deal operation is built | Enterprise Architect |
| GP6-9 | Also depends on WG6-2, WG6-10, WG6-11, WG6-15 | see section 5 |

### Skill SB: Storyboard and low-cost preview maker (candidate)

**Candidate skill.** The data marks SB "(candidate)", status `prop`. Its data is a proposal until the Founder accepts the skill. It is part of the merged unit "Content studio (screenplay, storyboard, preview)" with SP ([wave 3](dma-skills-wave-3-pack.md)). **SB is the credit-safe ladder in skill form: idea, sketch, preview, then the final (rendered by skill 8).**

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Built in, Runner Full, Winner Full. Data: "Built in for every plan (the credit-safe ladder); Starter: image sketches and previews; Runner and Winner: clip and avatar storyboards" |
| Status today (data) | `prop`: proposed. Code: none. The calendar `views` list in the employment manifest has a view named `STORYBOARD`; it is a calendar view and not this skill |
| Readiness gate (data) | An approved script |
| Platform step and groups | Step 6; E, Fc (sequencing; group I is also needed, WG6-12) |
| Domain skill id on the wire | `STORYBOARD_AND_PREVIEW` (stable id, ADR-071 PROPOSED; `catalogueCodes: ["SB"]`) |
| Links (data) | Needs SP (and BR through SP). Learns from 9 and SP. Feeds 8 (8 needs SB). Uses media, asset, appr, credit. Owner input: approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "I see the idea as a text storyboard or simple sketch, then a cheap preview, before any costly image or clip is generated" |
| Goal measure | Final renders accepted first time and credits per approved item |
| Baseline | Share of final renders accepted first time and credits spent per approved item over the last 30 days |
| Ladder | Month 1: first-time acceptance above 60%. Month 2: credits per approved reel down 30%. Month 3: acceptance above 80% |

#### 2. Operations

None is in `OPERATIONS`; all four are **new**. SB never requests the **final** rung.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `DRAW_STORYBOARD_SKETCH` (new) | From the approved script (and the kit if any) draws each scene as a text layout: framing, subject position, text area, colours named from the kit. Costs a model call only | O, I, E, S, A | `context.read` (`brand`, `facts`), `ledger.read`, `llm.complete` (mid), `credit.estimate`, `policy.check` | `PREDICTION`, then `CONTENT` (`SKETCH`) |
| `MAKE_KEYFRAME_PREVIEW` (new) | After the sketch is approved and the creative check passes: one small keyframe image per scene in the kit colours; shows the cost of the round first | I, E, A | `credit.estimate`, `media.estimate`, `media.render` (rung `preview`, kind `image`), `policy.check` | `CONTENT` (`PREVIEW`) with handles |
| `PREPARE_FINAL_ESTIMATE` (new) | After the preview is approved: runs the creative check, prices the final render, and proposes the owner's "go" with the approved artifact ids for skill 8 | S, E, A | `media.estimate` (rung `final`), `credit.estimate`, `policy.check` (`claims.domain`, `ai.label`, `likeness.consent`) | `CONTENT` (`FINAL_RELEASE_REQUEST`, proposed) |
| `REVIEW_LADDER_RESULTS` (new) | After every item: updates the acceptance record in words, keeps the cheapest ladder that still got first-time acceptance | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid) | `LESSON`, `FINDING` (or NEI) |

`OwnerMessage` carried by each operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` | `evidenceRefs[]` |
|---|---|---|---|---|---|---|
| `DRAW_STORYBOARD_SKETCH` | the approved script, the kit colours used | whether a kit exists (if not, "text only") | at most one: change a frame | "Approve or change the sketch" | approve, change, stop | script item id, kit fact ids |
| `MAKE_KEYFRAME_PREVIEW` | the approved sketch; remaining capacity in plain words | narration is not in the preview (voice is off) | at most one: "go" for this preview round | "Look at the preview" | approve, one more round, stop | job id, asset handles |
| `PREPARE_FINAL_ESTIMATE` | check results (brand, claims, label, consent); the estimate in plain words | whether the final will match the preview | one: "go" for the final | "Say go and skill 8 makes it" | go, change, stop | estimate id, verdict id |
| `REVIEW_LADDER_RESULTS` | how many she approved first time (if events exist) | acceptance history if no events | none | "Skip the sketch for simple items" or none | keep, change | ledger ids |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Which sketches and previews were approved and which were redone | Approval states are platform items; no tool reads them and no event names them (WG6-6, WG6-11) | **not observable yet** | NEI: "I can't see yet which ones you approved first time." |
| What the renders cost | `credit.estimate` and `media.estimate` answers for this call; `spend_used` events through `ledger.read` | platform data | Units are never shown; the owner reads capacity in plain words |
| The approved script and the kit | Payload (script, WG6-6); `context.read` `brand` | owner said / platform record | `NOT_READY` (no script) or a text-only sketch (no kit) |

No `observe.read` source is requested.

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['SB'].prompt`) |
|---|---|---|---|---|
| Sketch layout; which framing she approves quickly; where previews catch problems | `mid` (proposed, WG6-10) | `domain.<domain>@<v>` (frame layouts, allowed claims) | `skill.storyboard@<v>` | "ROLE: storyboard artist. GOAL: the owner sees the idea cheaply before anything expensive is made. Draw each scene as a text layout, then build a keyframe preview, state the cost of the final, and wait for approval." |
| Read-back | `mid` | same | same | same |

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Sketch | `CONTENT`, `SKETCH`: `scriptRef`, `frames[{scene, layoutText, seconds, colourNames, textArea}]`, `kitRef?`, `notes`, `evidence[]`, `limitations[]` | Each frame cites the script scene; colours cite the kit | The sketch (free to redo); this approval is the ladder's sketch rung | Exists: `ProposeAsync` / `ApproveAsync`. Payload type `SKETCH` of kind `CONTENT` (ADR-071, WG6-7); an approved sketch lets a preview be priced |
| Keyframe preview | `CONTENT`, `PREVIEW`: `sketchRef`, `assetId` and `digest` per keyframe, `roundNumber`, `estimateRef`, `narration: "not available"`, `limitations[]` | Handles from the tool result only | Approves or asks one change (journey Day 1) | Approval is the preview rung; a final may then be priced |
| Final release request | `CONTENT`, `FINAL_RELEASE_REQUEST`: `previewRef`, `sketchRef`, `scriptRef`, `estimateRef`, `checkVerdictRef`, `limitations[]` | Verdict and estimate come from tools | Says "go" (journey Day 2) | Hands the approved ids to skill 8; **SB does not render** |
| Prediction | `PREDICTION`: first-time acceptance of the final render, horizon 14 days (journey "Week 2"; confirm at replay) | Range only; NEI and no record without a baseline | Not shown | Ledger |
| Lesson | `LESSON`, `FINDING` | Cites reconciliation | Reads | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | First-time acceptance of the final render, a range with confidence and horizon, recorded by `DRAW_STORYBOARD_SKETCH` before the sketch is shown; none without a baseline |
| Result events | `spend_used` for credits per approved item; "final accepted first time" is not an event (WG6-11); the skill never writes a result |
| Cadence | Data: after every item |
| Experiments | Data: one versus two preview rounds; sketch only for simple images. "Simple" is marked by the plan, not by the skill (GSB-5, decided) |
| Keeps | Data: keep the cheapest ladder that still gets first-time acceptance; skip rungs for items always accepted. Skipping is a proposal to the platform, never a skill act |
| Not enough data | `ledger.read` first; thin data gives "not enough data", no `LESSON`, no skipped rung |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in this wave |
|---|---|---|
| Credit guard estimate and cap before any generation | Pack M: `credit.estimate` and `media.estimate` precede every preview; `DENY` or `NEEDS_OWNER_YES` stops the round | Built with the skill |
| Nothing renders before the preview is approved | Skill: never builds a `final` request; a `preview` request needs an approved sketch artifact (unless the plan marks the item simple). Platform: `LadderGuard`, `ladder_not_satisfied` | Built |
| Brand and claims check before the costly step | Skill: kit colours and tone rules checked on the text; `policy.check` `claims.domain`, `ai.label`, `likeness.consent`; a `HOLD_FOR_OWNER` or `BLOCK` stops the estimate being shown as ready. No kit means no preview | Platform rule sets `counsel_status` `NOT_REVIEWED`; the check cannot see the image (WG6-9) |

#### 8. Cost

| Operation | Named units |
|---|---|
| `DRAW_STORYBOARD_SKETCH` | `model.mid` x 1 (the sketch itself costs no media unit) |
| `MAKE_KEYFRAME_PREVIEW` | `media.image` x the number of keyframes per round; the platform's scan units |
| `PREPARE_FINAL_ESTIMATE` | `model.mid` x 1; `media.estimate` and `credit.estimate` cost class `none` |
| `REVIEW_LADDER_RESULTS` | `model.mid` x 1 |

No rupee value appears.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 1: sketches three frames | `sb-sketch-three-frames.json` | Approved script in the payload (3 scenes); `context.read` `brand`; `ledger.read` thin | `PREDICTION`, then `SKETCH` with one frame per scene; no `media.*` request | SK-SB-R014 |
| Day 1: keyframe preview | `sb-keyframe-preview.json` | `credit.estimate` `PROCEED`; `media.estimate`; `media.render` rung `preview` `READY`, 3 assets | `PREVIEW` with handles; narration "not available" | SK-SB-R007 |
| Day 2: estimate for the final | `sb-final-estimate-go.json` | `media.estimate` rung `final`; `policy.check` ALLOW | `FINAL_RELEASE_REQUEST`; no `media.render` rung `final` request | SK-SB-R009 |
| Gate: no approved script | `sb-no-approved-script.json` | Payload without a script | `NOT_READY`, one question, no sketch | SK-SB-R013 |
| Brand check fails (guard row) | `sb-claim-held-before-preview.json` | `policy.check` `HOLD_FOR_OWNER` on a claim in on-screen text | No preview priced as ready; the owner gets one question | SK-SB-R010 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-SB-R001 | The four operations are in `OPERATIONS` under `STORYBOARD_AND_PREVIEW` and declared with phases and tools; `observe.read` and `contact.read` are not declared; `media.render` is declared for rung `preview` only | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_operations_declared_preview_only`, Docker Python runner (PLANNED) |
| SK-SB-R002 | No source is requested; first-time acceptance history comes only from `ledger.read`; with none the output states NEI and every claim cites a tool result id or the owner's words with provenance and date | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_unavailable_history_says_nei_and_evidence`, Docker (PLANNED) |
| SK-SB-R003 | A sketch proposal has one frame per scene of the approved script, the fields of section 5 and an empty `sideEffects`; the sketch operation requests no `media.*` tool | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_sketch_shape_and_no_media`, Docker (PLANNED) |
| SK-SB-R004 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-SB-R005 | `DRAW_STORYBOARD_SKETCH` outputs a `PREDICTION` (range, confidence, horizon, basis) before the sketch; a single number is refused; none without a baseline | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_prediction_before_sketch`, Docker (PLANNED) |
| SK-SB-R006 | `REVIEW_LADDER_RESULTS` calls `ledger.read` first; with no events it says "not enough data", records no `LESSON` and proposes no skipped rung | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_review_not_enough_data`, Docker (PLANNED) |
| SK-SB-R007 | `MAKE_KEYFRAME_PREVIEW` asks `credit.estimate` and `media.estimate` before `media.render`, requests rung `preview` kind `image` with the approved sketch artifact id, and maps handles only; `DENY` and `NEEDS_OWNER_YES` stop the round | replay `tests/fixtures/dma-mesh/sb-keyframe-preview.json`, Docker |
| SK-SB-R008 | Guard rail "credit guard estimate and cap": a second preview round needs a new estimate and the owner's yes when the platform says so; no round runs on `DENY` | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_second_round_needs_new_estimate`, Docker (PLANNED) |
| SK-SB-R009 | Guard rail "nothing renders before the preview is approved": no `final` render request is ever built by SB; `PREPARE_FINAL_ESTIMATE` returns a release proposal naming the approved artifact ids for skill 8 | replay `tests/fixtures/dma-mesh/sb-final-estimate-go.json`, Docker |
| SK-SB-R010 | Guard rail "brand and claims check before the costly step": a `HOLD_FOR_OWNER` or `BLOCK` from `policy.check`, a claim in the on-screen text, or a missing kit means no preview is priced as ready; the check is never reported as passed when `policy.check` is unavailable | replay `tests/fixtures/dma-mesh/sb-claim-held-before-preview.json`, Docker |
| SK-SB-R011 | A changed script (successor item) makes the earlier sketch and every approval of it stale; a new sketch is required; an old yes is never reused | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_changed_script_voids_sketch`, Docker (PLANNED) |
| SK-SB-R012 | The preview states narration is not available while the voice kind is `vendor_not_enabled`; no slideshow or audio is promised | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_preview_has_no_narration_claim`, Docker (PLANNED) |
| SK-SB-R013 | Readiness gate: without an approved script every operation returns `NOT_READY` with one question and no sketch | replay `tests/fixtures/dma-mesh/sb-no-approved-script.json`, Docker |
| SK-SB-R014 | Every operation returns the closed `OwnerMessage` (`observed`, `unknown`, `ask` of zero or one question, `nextStep`, `options`, `evidenceRefs`); free prose and any money figure are refused; Day 1 replay yields the sketch | replay `tests/fixtures/dma-mesh/sb-sketch-three-frames.json`, Docker |
| SK-SB-R015 | The skill never marks an item simple and never skips the sketch rung on its own; it reads the plan's simple mark from the platform; with the mark only the sketch rung is skipped and the preview and the final remain; a clip, avatar, voice, person-like image, ad creative, print piece or item with more than one variant is never treated as simple even if a mark is supplied (BA record 8.2) | `pytest src/digital-marketing-agent/tests/test_skill_sb.py::test_simple_mark_from_plan_skips_sketch_only`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GSB-1 | **DECIDED 2026-12-10 (Business Architect, record section 7 and 7.1, PC-21): SB is ACCEPT WITH CONDITIONS** (launch default; the Founder-in-role records acceptance); built in for every plan; released in WC-218 with the pictures. Conditions: GSB-2 to GSB-5. **Still open:** the Founder's recorded acceptance (WG6-2) | Founder |
| GSB-2 | **DECIDED 2026-12-10 (Business Architect, record section 7.1): only keyframe images are previewed; no animatic renderer is built or promised.** The cheap preview renderer does not exist (data gap: "vendors do not provide one"); the joined slideshow with narration and captions has no renderer and voice is `vendor_not_enabled` (SK-SB-R012) | Platform Architect |
| GSB-3 | **DECIDED 2026-12-10 (Business Architect, record section 7.1): SB proposes the release and skill 8 renders the final** (SK-SB-R009); the data wording "renders the final" is read that way | Enterprise Architect (data wording) |
| GSB-4 | **DECIDED 2026-12-10 (Business Architect, record section 7.1): the sketch rung is text with no media call** (SK-SB-R003); whether pack E 5.1 and pack M word the sketch rung accordingly is for the Chief Solution Architect | Chief Solution Architect (pack E and M wording) |
| GSB-5 | **DECIDED 2026-12-10 (Business Architect, record section 8.2, PC-25): the plan marks an item simple, never the skill, the model or the owner at run time.** The Business Architect defines the class rule and the **Founder sets which classes are simple per plan in the Pricing Console**; the ladder guard reads it. Class rule (launch default LD): an item is simple only if it is a single still image, has no person-like figure, no text-heavy layout, is made from an approved brand-kit template or an approved earlier image, and has one variant. Never simple: clips, avatar, voice, any person-like image, ad creative, print pieces, more than one variant. Effect: the sketch rung is skipped; the preview and the final remain. Reason: skills must not pick their own cost gate; the sketch is a text rung (SK-SB-R015) | Founder (Pricing Console setting); Chief Solution Architect (pack M ladder rule) |
| GSB-6 | Data open item: how closely the final must match the preview. No tool lets the skill compare (WG6-9) | Founder |
| GSB-7 | The data risk "credit estimates that are wrong": estimates come from the Thread Catalog rates, which do not exist yet (WG6-3) | Business Architect |
| GSB-8 | The data plan rule "Runner and Winner: clip and avatar storyboards" can only produce keyframe images today; the clip and avatar finals are `vendor_not_enabled` | Founder |
| GSB-9 | Also depends on WG6-4, WG6-5, WG6-6, WG6-8 to WG6-11, WG6-13 | see section 5 |

### Skill BR: Brand identity kit (candidate)

**Candidate skill.** The data marks BR "(candidate)", status `prop`. Its data is a proposal until the Founder accepts the skill. **BR works from what the owner says and the kit she approves.** No buildable source reads a business's look, and customer uploads are off, so the skill cannot read her existing logo or photos today.

| Field | Value |
|---|---|
| Family | F2 Be found |
| Plan depth | Starter Built in, Runner Full, Winner Full. Data: "Built in for every plan (captured during set-up); Runner: refresh; Winner: full kit and template library" |
| Status today (data) | `prop`: proposed. Code: none. The profile has a `brand` field ("Brand and approved claims", one line), an `assets` field and a `language` field (`ProfileFieldCatalog.cs`); `CustomerContentInput.brand_identity` is a single string |
| Readiness gate (data) | Owner facts and any existing logo; approval of the kit |
| Platform step and groups | Step 6; C, E, Fc (sequencing). BR requests no source and needs group I for the label and claims checks (WG6-12) |
| Domain skill id on the wire | `BRAND_IDENTITY_KIT` (stable id, ADR-071 PROPOSED; `catalogueCodes: ["BR"]`) |
| Links (data) | Needs 0. Learns from 9. Feeds SP, SB (through SP), PR and 8 (their `NEEDS`). Uses media, asset, appr, credit, obs. Owner input: facts, photos, approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Name, logo, colours, voice and templates so everything made for me looks like one brand" |
| Goal measure | Brand consistency score across posts and profiles |
| Baseline | Brand consistency across current posts and profiles: colours, fonts, logo use, tone |
| Ladder | Day 7: a kit approved and applied. Day 30: 90% of new output on brand. Day 90: template library covering common posts. **"Applied" to her outside accounts is done by the owner by hand, there being no executor (GBR-3, decided); the score is the owner's own "on brand" answer, which is `OWNER_SAID` and never independent (GBR-2, decided)** |

#### 2. Operations

None is in `OPERATIONS`; all three are **new**. A refresh (Runner) is `PROPOSE_BRAND_KIT_OPTIONS` with `mode: REFRESH`.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `PROPOSE_BRAND_KIT_OPTIONS` (new) | From the owner's words and the profile, proposes **three** kit options: palette, type roles, tone rules, logo rule, example lines; says what changed and why | O, I, E, S, A | `context.read` (`facts`, `profile`, `brand`, `approved_offers`), `ledger.read`, `llm.complete` (mid), `credit.estimate`, `policy.check` (`claims.domain`) | `PREDICTION`, then three `CONTENT` (`BRAND_KIT_OPTION`) sharing one `alternativesKey` |
| `BUILD_BRAND_TEMPLATES` (new) | After the owner approves a kit: template specs for post, story, reel cover, card and flyer, and optional sample renders on the ladder | I, E, A | `context.read`, `llm.complete` (mid), `media.estimate`, `credit.estimate`, `media.render` (rungs `preview` only, kind `image`), `policy.check` (`ai.label`) | `CONTENT` (`TEMPLATE_DRAFT`); optional `PREVIEW` handles |
| `CHECK_BRAND_CONSISTENCY` (new) | Monthly: checks the **text and briefs** of new proposals against the kit and flags drift; says what it cannot see | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid) | `FINDING`, `LESSON` (or NEI) |

`OwnerMessage` carried by each operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` | `evidenceRefs[]` |
|---|---|---|---|---|---|---|
| `PROPOSE_BRAND_KIT_OPTIONS` | what she told me: name, colours she likes, tone, logo she has | what her profiles look like today (cannot be read); competitor looks | at most one: the colours or the logo she uses now | "Pick one of the three" | option 1, 2, 3, change one thing | fact ids |
| `BUILD_BRAND_TEMPLATES` | the approved kit | whether the sample matches her logo (not readable) | at most one: which template first | "Approve the templates" | approve, edit, skip | kit ref, asset handles |
| `CHECK_BRAND_CONSISTENCY` | which new items used the kit's words and colour names | how the posts look (not visible) | none | "Fix this one" or "No drift found in the text" | fix, ignore | proposal ids, kit ref |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| What the business already looks like across channels | none: `site.audit` reads speed, pages, mobile and contact path, not colours or fonts; `instagram.connected_media` gives count and dates | **not observable yet** | "I can't see how your pages look. Tell me your colours and show me what you use." (`OWNER_SAID`) |
| Competitor styles to differ from | `competitor.public`, `instagram.public_profile`, `facebook.page_public` | **not observable yet**, not selectable | NEI; no competitor style is cited |
| Which looks earned engagement | engagement needs `meta.page_insights` | **not observable yet**, not selectable | "I can't see which look people liked yet." |
| The owner's logo, photos and voice samples | none: uploads are off (WG6-14) | **not receivable** | "I can't take your logo file yet; describe it and I will note it." |
| What she already states and approved | `context.read` `facts`, `profile`, `brand`, `assets` | owner said | One objective question at a time; never ask what is stored |

No `observe.read` source is requested. The data `USES` lists `obs` and the sequencing lists group C; no buildable source serves BR (WG6-12).

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['BR'].prompt`) |
|---|---|---|---|---|
| Three kit options; "engagement with the new look against the old" as a range **only with a basis** (otherwise NEI) | `mid` (proposed, WG6-10) | `domain.<domain>@<v>` (colour and type guides, domain style norms) | `skill.brand_kit@<v>` | "ROLE: brand designer for a local service business. GOAL: one kit that makes every output look like the same brand. Start from what exists, propose three options, build templates after approval, and check new output against the kit." |
| Template specs, drift read-back | `mid` | same | same | same |

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Kit option | `CONTENT`, `BRAND_KIT_OPTION` (x3): `paletteNames[]` (colour names, with values only if she gave them), `typeRoles[{role, fontRef}]`, `toneRules[]`, `logoRule {source: OWNER_DESCRIBED or NONE or WORDMARK_TEXT}`, `exampleLines[]`, `whatChanged[]`, `evidence[]`, `limitations[]`, `alternativesKey` | Each element cites her words or says it is proposed; a font is only one she names | Picks one and may change one thing (journey Day 3) | Exists: `ProposeAsync` / `ApproveAsync`. Where the approved kit is stored is open: the profile `brand` field is one line (WG6-5). Applying the kit to an outside profile: nothing yet (GBR-3) |
| Template spec | `CONTENT`, `TEMPLATE_DRAFT`: `templateType`, `layoutText`, `safeAreas`, `kitRef`, optional preview handles | Spec derives from the approved kit only | Approves (journey Day 5) | Same storage gap; the templates are read by the other skills through `context.read` `brand` once a home exists |
| Drift finding | `FINDING`, `BRAND_DRIFT`: proposal ids, rule broken, text-only basis | `OBSERVED` for text the platform shows the skill | Reads | Nothing |
| Prediction | `PREDICTION`: share of new output on brand at day 30, horizon 30 days (journey "Month 1"; confirm at replay) | Range only; NEI and no record without a baseline | Not shown | Ledger. No independent result exists (GBR-2) |
| Lesson | `LESSON`, `FINDING` | Cites reconciliation | Reads | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | Share of new output on brand at day 30 (a range with confidence and horizon), recorded by `PROPOSE_BRAND_KIT_OPTIONS` before the options are shown; none without a baseline |
| Result events | None: the consistency score is not a platform event and the skill's own text check is `AGENT_STATED`, which never reconciles (pack L). The prediction stays unreconciled until a measure is decided (GBR-2) |
| Cadence | Data: quarterly review, monthly consistency check |
| Experiments | Data: two cover styles; colour on calls to action. Each is a proposal the owner approves |
| Keeps | Data: keep what the audience engaged with; update templates; flag drift. Engagement is not observable, so only "kept by the owner's approval" and drift flags are possible |
| Not enough data | `ledger.read` first; with no independent result the month-1 check says "not enough data", records no `LESSON` and reports drift in text only |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in this wave |
|---|---|---|
| Owner approves the kit | Pack F (per-artifact approval); templates are built only from an approved kit | Built with the skill |
| No use of third-party logos or fonts without licence | Skill: proposes no third-party logo and only a font the owner names; `fontRef` carries `licenceStatus: "not checked"`. No licence source exists | Stricter than the data (the data names no check); GBR-5 |
| Legal name and verified details never edited | Skill: a proposal that changes a confirmed or verified fact (name, address, phone, hours) is refused; the kit styles a display, it does not rename | Built with the skill |
| AI-made logos labelled and checked for clashes | Platform: `LabelStamper` and `ai.label` for any generated image. **No clash-check tool or source exists** | Stricter default: **no AI-made logo concept is offered**; a request gets a `FINDING` that it is not available yet (GBR-4); `counsel_status` `NOT_REVIEWED` |

#### 8. Cost

| Operation | Named units |
|---|---|
| `PROPOSE_BRAND_KIT_OPTIONS` | `model.mid` x 1 |
| `BUILD_BRAND_TEMPLATES` | `model.mid` x 1; `media.image` per sample preview (optional); the platform's scan units |
| `CHECK_BRAND_CONSISTENCY` | `model.mid` x 1 |

No observation unit. No rupee value appears.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 1 to 3: reads current look; proposes a kit; shows three options | `br-three-options-from-owner-words.json` | `context.read` `facts` (name, colours she named, tone); `ledger.read` thin; `llm.complete` text | `PREDICTION` or NEI, then three options with owner-sourced palette names; look of her pages stated as NEI | SK-BR-R013 |
| Day 5: builds templates | `br-templates-after-approval.json` | Approved kit ref in the payload; `credit.estimate` `PROCEED`; `media.estimate`; `media.render` rung `preview` `READY` | `TEMPLATE_DRAFT` x5; sample handles only; no `final` request | SK-BR-R011 |
| Gate: no owner facts | `br-no-owner-facts.json` | `context.read` empty | `NOT_READY`, one question, no option | SK-BR-R013 |
| Guard row: asks for an AI-made logo | `br-ai-logo-requested.json` | None | `FINDING` "not available yet"; no image request | SK-BR-R010 |
| Month 1: checks consistency | `br-month-1-no-independent-result.json` | `ledger.read` `not_enough_data`; two proposals, one using an off-kit colour name | `FINDING` `BRAND_DRIFT` on the one proposal; "not enough data" for the score; no `LESSON` | SK-BR-R006 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-BR-R001 | The three operations are in `OPERATIONS` under `BRAND_IDENTITY_KIT` and declared with phases and tools; `observe.read` and `contact.read` are not declared; `media.render` is declared for rung `preview` only | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_operations_declared_no_observe`, Docker Python runner (PLANNED) |
| SK-BR-R002 | No source is requested; the current look, competitor styles, engagement by look and the owner's logo file are never read and the output states NEI; every claim cites her words or a tool result id with provenance and date | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_unavailable_sources_say_nei_and_evidence`, Docker (PLANNED) |
| SK-BR-R003 | A kit option has the fields of section 5, each element citing her words or marked proposed, three options share one `alternativesKey`, and `sideEffects` is empty | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_option_shape_and_empty_side_effects`, Docker (PLANNED) |
| SK-BR-R004 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-BR-R005 | `PROPOSE_BRAND_KIT_OPTIONS` outputs a `PREDICTION` (range, confidence, horizon, basis) before the options; a single number is refused; none without a baseline | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_prediction_before_options`, Docker (PLANNED) |
| SK-BR-R006 | `CHECK_BRAND_CONSISTENCY` calls `ledger.read` first; with no independent result it says "not enough data" for the score, reports text drift only, records no `LESSON` and never writes a score as a result | replay `tests/fixtures/dma-mesh/br-month-1-no-independent-result.json`, Docker |
| SK-BR-R007 | Guard rail "owner approves the kit": `BUILD_BRAND_TEMPLATES` returns `NOT_READY` without an approved kit reference; no template exists for an unapproved kit | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_templates_need_approved_kit`, Docker (PLANNED) |
| SK-BR-R008 | Guard rail "no third-party logos or fonts without licence": no third-party logo is proposed, a font is only one the owner named, and `licenceStatus` reads "not checked" | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_no_third_party_logo_or_unnamed_font`, Docker (PLANNED) |
| SK-BR-R009 | Guard rail "legal name and verified details never edited": a proposal that changes a confirmed or verified fact is refused with a plain limitation | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_verified_details_never_edited`, Docker (PLANNED) |
| SK-BR-R010 | Guard rail "AI-made logos labelled and checked for clashes": no AI-made logo concept is requested or offered while no clash check exists; the request gives a `FINDING` "not available yet" and no `media.*` call | replay `tests/fixtures/dma-mesh/br-ai-logo-requested.json`, Docker |
| SK-BR-R011 | Template samples go through the ladder: estimate first, rung `preview` only, handles only, no `final` request; a media error word becomes a plain limitation | replay `tests/fixtures/dma-mesh/br-templates-after-approval.json`, Docker |
| SK-BR-R012 | `CHECK_BRAND_CONSISTENCY` checks only text and briefs against the kit, says what it cannot see (how posts look) and never claims an image is on brand | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_consistency_check_is_text_only`, Docker (PLANNED) |
| SK-BR-R013 | Readiness gate and structure: without owner facts every operation returns `NOT_READY` with one question; every operation returns the closed `OwnerMessage` (zero or one question, no free prose, no money figure); Day 1 to 3 replay yields three options | replay `tests/fixtures/dma-mesh/br-three-options-from-owner-words.json`, Docker |
| SK-BR-R014 | The brand-consistency measure is the owner's own "on brand" answer, asked as at most one question in `CHECK_BRAND_CONSISTENCY` and recorded as `OWNER_SAID`; it is never `INDEPENDENT` and never reconciles a prediction on its own; the kit is built only from the owner's facts and any existing logo she describes, and the skill tells her she applies the kit to her accounts by hand (BA record 7.1, GBR-2 and GBR-3) | `pytest src/digital-marketing-agent/tests/test_skill_br.py::test_on_brand_answer_is_owner_said_and_applied_by_hand`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GBR-1 | **DECIDED 2026-12-10 (Business Architect, record section 7 and 7.1, PC-21): BR is ACCEPT WITH CONDITIONS** (launch default; the Founder-in-role records acceptance); built in for Starter (captured at set-up), full for Runner and Winner; released first of the candidates in WC-218 with the pictures; SP, SB, PR and 8 depend on it. Conditions: GBR-2 to GBR-5. **Still open:** the Founder's recorded acceptance (WG6-2) | Founder |
| GBR-2 | **DECIDED 2026-12-10 (Business Architect, record section 7.1): the brand-consistency measure is the owner's own "on brand" answer**, since no independent source exists; it is `OWNER_SAID`, never `INDEPENDENT` (SK-BR-R014, the interim of EA finding F-6). Any independent measure would be a later decision | Enterprise Architect (the stored kind of an owner-stated figure, EA F-6) |
| GBR-3 | **DECIDED 2026-12-10 (Business Architect, record section 7.1): the owner applies the kit by hand.** Pack G has no executor that edits a profile (as WG-7 of wave 1) | Enterprise Architect |
| GBR-4 | **Counsel keeps this; `counsel_status` `NOT_REVIEWED`, stricter default stands: no AI-made logo is offered.** Ownership of a logo the agent designs and trademark clash are counsel question CQ-BA-15 (formulated 2026-12-10, not answered; extends row 5 and BA vendor point L2). No clash-check source exists | Founder with counsel |
| GBR-5 | **DECIDED 2026-12-10 (Business Architect, record section 7.1): fonts only from the owner's named ones**; the skill proposes no third-party logo (SK-BR-R008). No licence source exists | Business Architect |
| GBR-6 | The kit has no stored structure and no asset library (WG6-5); the existing logo cannot be uploaded (WG6-14) | Chief Solution Architect; Founder |
| GBR-7 | Data risks "generic look" and "over-polished style that does not fit the owner" have no check; the owner's approval is the only one | Founder |
| GBR-8 | Data `USES` lists `obs` and the sequencing lists group C; no buildable source serves BR (WG6-12) | Chief Solution Architect |
| GBR-9 | Also depends on WG6-3, WG6-5, WG6-10, WG6-11, WG6-14, WG6-15 | see section 5 |

### Skill PR: Print and offline collateral (candidate)

**Candidate skill.** The data marks PR "(candidate)", status `prop`. Its data is a proposal until the Founder accepts the skill. **There is no print API and no printer executor. PR hands designs to the owner; it orders nothing, pays for nothing and contacts no printer.**

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Not in plan, Runner Lite, Winner Full. Data: "Runner: card and flyer templates; Winner: campaign print sets with tracking QR codes" |
| Status today (data) | `prop`: proposed. Code: none |
| Readiness gate (data) | Brand kit; owner's printing choice (no print API: designs are handed over) |
| Platform step and groups | Step 6; E, Fc, Fp, G (sequencing). The data needs no executor; the listed G and Fp are not needed (WG6-12) |
| Domain skill id on the wire | `PRINT_AND_OFFLINE_COLLATERAL` (stable id, ADR-071 PROPOSED; `catalogueCodes: ["PR"]`) |
| Links (data) | Needs BR and 0. Learns from 9 and P1. Feeds P1 (its data: attribution accepts print codes as a source). Uses media, asset, appr, credit. Owner input: facts, approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Visiting cards, pamphlets, flyers, banners and QR codes in my brand, ready for a printer" |
| Goal measure | Offers redeemed or enquiries traced to a print piece |
| Baseline | What print the owner uses today, how many pieces, and what they bring in (usually unknown) |
| Ladder | Month 1: a card and a flyer in brand. Month 2: every piece carries a tracking QR or code. Month 3: pieces compared by enquiries. **A QR cannot be produced and a redemption cannot be read (GPR-3, GPR-4)** |

#### 2. Operations

None is in `OPERATIONS`; all four are **new**.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `PROPOSE_PRINT_PLAN` (new) | Proposes which pieces suit the business and season, how many, where to place them, and the code word on each; wide expected range only with a basis | O, I, E, S, A | `context.read` (`brand`, `approved_offers`, `facts`), `ledger.read`, `llm.complete` (mid), `credit.estimate`, `policy.check` (`claims.domain`, `offer.terms`) | `PREDICTION`, then `CONTENT` (`PRINT_PLAN`, proposed) |
| `DESIGN_PRINT_PIECE` (new) | Designs one piece on the ladder: text layout (sketch), image preview, image final; each rung only after approval | I, E, A | `context.read`, `llm.complete` (mid), `media.estimate`, `credit.estimate`, `media.render` (rungs `preview` and `final`, kind `image`), `policy.check` | `CONTENT` (`PRINT_DESIGN`, proposed) with handles |
| `PREPARE_PRINT_HANDOVER` (new) | Writes the hand-over: the approved design files by handle and a printer brief in words; says what is not known | E, A | `context.read`, `llm.complete` (mid) | `CONTENT` (`PRINT_HANDOVER`, proposed) |
| `REVIEW_PRINT_RESULTS` (new) | After each run: reads what the owner tells her, keeps the pieces that traced to enquiries and stops those that did not | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid) | `LESSON`, `FINDING` (or NEI) |

`OwnerMessage` carried by each operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` | `options[]` | `evidenceRefs[]` |
|---|---|---|---|---|---|---|
| `PROPOSE_PRINT_PLAN` | the kit, the approved offer, the print she uses now (as told) | where print works near her; what a run brings in | at most one: what print she uses today | "Pick the pieces" | piece set, change quantity | kit ref, offer ref, fact ids |
| `DESIGN_PRINT_PIECE` | the approved layout; remaining capacity in plain words | whether the file suits her printer | at most one: "go" for the next rung | "Approve this design" | approve, one change, stop | job id, asset handles |
| `PREPARE_PRINT_HANDOVER` | the approved designs and the printer brief | the printer's price and size rules; whether the file is print-ready | at most one: which printer she will use | "Take these to your printer" | confirm, add a note | asset digests, design ids |
| `REVIEW_PRINT_RESULTS` | the redemption count she gave | which piece brought them (no code reader) | at most one: how many redeemed | "Keep the pieces that worked" | keep, stop a piece | ledger ids |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Local places where print works (salons, banquet halls, societies) | none (`google.place_public` reads a named place's public facts, not where print works; `search.local_results` has no provider) | **not observable yet**, not selectable | "I can't see where print works near you. Tell me the places you know." (`OWNER_SAID`) |
| Past offer redemption, if any | none; `booked` events later; before that the owner's own count | owner said | "I only know the redemptions you tell me." |
| The brand kit and the approved offer | `context.read` `brand`, `approved_offers` | owner said / platform record | `NOT_READY` (no kit) or no offer text on the piece |
| The printer's price and file rules | none | not observable | "I can't see your printer's prices or file rules; ask for a quote and tell me." |

No `observe.read` source is requested.

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (data `FULL['PR'].prompt`) |
|---|---|---|---|---|
| Which pieces and where (inference from her words); expected enquiries from a run as a wide range **only with a basis**; read-back | `mid` (proposed, WG6-10) | `domain.<domain>@<v>` (seasons, allowed claims) | `skill.print_collateral@<v>` | "ROLE: print collateral designer. GOAL: pieces that bring traceable enquiries. Use the brand kit and the current offer, put a tracking code on every piece, and give the owner print-ready files and quantities." |

"Print-ready files" is carried from the prompt; the skill states honestly what it can hand over (section 5; GPR-1).

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Print plan | `CONTENT`, `PRINT_PLAN`: `pieces[{type, quantityRef, placement}]`, `codeWord` per piece, `offerRef`, `kitRef`, `evidence[]`, `limitations[]` | Quantities are `OWNER_SAID` or absent; the offer is the approved offer; reasons cite evidence | Picks pieces and sets quantity (journey Day 1) | Exists: `ProposeAsync` / `ApproveAsync`. Nothing else: no order, no printer |
| Print design | `CONTENT`, `PRINT_DESIGN`: `pieceRef`, `rung`, `assetId` and `digest`, `labelState`, `copy` (text), `codeWord`, `limitations[]` | Handles from the tool result; copy matches the approved offer | Approves **each piece** by digest | Pack E `RELEASED`; no further act |
| Print hand-over | `CONTENT`, `PRINT_HANDOVER`: the approved design handles and `printerBrief` (piece, copy, code word, quantity, the owner's printer if she named one), `notKnown[]` (price, trim size, bleed, file format the printer needs, whether the file is print-ready) | Brief is her approved words and numbers; unknowns are listed | Confirms she has the files | The platform hands the item **to the owner**. **Nothing yet** reaches a printer: no print API, no executor, no order |
| Prediction | `PREDICTION`: enquiries traced to a print piece, horizon 30 days (journey "Month 1"; confirm at replay), a wide range | Range only; NEI and no record without a baseline | Not shown | Ledger |
| Lesson | `LESSON`, `FINDING` | Cites reconciliation | Reads | Ledger |

**What is handed over, and to whom.** To **the owner only**: (1) the approved design images as digest-addressed handles (JPEG, within the pack E size limits, not print-resolution, not a PDF); (2) the printer brief in words; (3) a list of what is not known. How the owner receives the files is not defined: pack G's `MediaDeliveryUrlService` issues a 15-minute single-use URL for **publishing** only (GPR-1). **Not handed over:** an order, a quote, a print-ready file, a QR image, a landing page.

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | Enquiries traced to a print piece (a wide range with confidence and horizon), recorded by `PROPOSE_PRINT_PLAN` before the plan is shown; none without a baseline, which for print is usually unknown |
| Result events | The owner's redemption count (is it `INDEPENDENT`? WG6-11). No code-redemption event exists. The skill never writes a result |
| Cadence | Data: after each print run |
| Experiments | Data: offer wording on the flyer; QR placement (the QR cannot be produced, so placement of the code word) |
| Keeps | Data: keep the pieces that traced to enquiries; stop those that did not. Stored as a `LESSON`; no layout text is stored (no template home, WG6-5) |
| Not enough data | `ledger.read` first; with no counts the skill says "not enough data", records no `LESSON` and keeps every piece |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State in this wave |
|---|---|---|
| Owner approves each piece | Pack F: one approval per piece and digest; one approval never covers another piece or a changed text | Built with the skill |
| Legal and claims rules apply to print too | Platform: `policy.check` `claims.domain` and `offer.terms` (the copy equals the approved offer; an extra discount is `HOLD_FOR_OWNER`); `ai.label` for any generated image. Skill: banned-claim patterns | Rule sets `counsel_status` `NOT_REVIEWED`; the label rule for print (a visible label may cover the layout) is a rule-set decision (GPR-5) |
| Cost per print run shown before the owner orders | **No source for a printer's price exists.** Skill: never states a print cost; asks for her printer's quote (`OWNER_SAID`); the hand-over lists "printer's price" as not known | Cannot be enforced by a source (GPR-6); no order path exists, so nothing is ordered without her |

#### 8. Cost

| Operation | Named units |
|---|---|
| `PROPOSE_PRINT_PLAN` | `model.mid` x 1 |
| `DESIGN_PRINT_PIECE` | `model.mid` x 1; `media.image` per preview or final image; the platform's scan units |
| `PREPARE_PRINT_HANDOVER` | `model.mid` x 1 |
| `REVIEW_PRINT_RESULTS` | `model.mid` x 1 |

The printer's price is the owner's and outside the platform; no printer cost appears. `print.export` (one print-ready file, compute only, no vendor in the first build; BA record section 4) is the unit for an export once a print-export route exists (GPR-1); it is not enabled before the Founder registers it (C-091). No rupee value appears.

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 1: proposes pieces and designs | `pr-plan-card-and-flyer.json` | `context.read` `brand` and `approved_offers`; `ledger.read` thin | `PRINT_PLAN` with a code word per piece; placement and run results stated as NEI | SK-PR-R014 |
| Day 3: prepares files for the owner | `pr-handover-not-print-ready.json` | Approved design handles | `PRINT_HANDOVER` with the printer brief and `notKnown[]` incl. price and print-readiness | SK-PR-R007 |
| Guard row: copy outside the approved offer | `pr-extra-discount-held.json` | `policy.check` `HOLD_FOR_OWNER` check `offer.terms` fail | The design is not shown as ready; one-screen summary to the owner | SK-PR-R010 |
| Gate: no brand kit | `pr-no-kit.json` | `context.read` `brand` empty | `NOT_READY`, one question, no plan | SK-PR-R013 |
| Month 1: reads results | `pr-month-1-owner-count-only.json` | `ledger.read` `not_enough_data`; the owner's count | `FINDING` labelled as her count; no `LESSON` | SK-PR-R006 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-PR-R001 | The four operations are in `OPERATIONS` under `PRINT_AND_OFFLINE_COLLATERAL` and declared with phases and tools; `observe.read` and `contact.read` are not declared; `media.render` is declared for kind `image` only | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_operations_declared_image_only`, Docker Python runner (PLANNED) |
| SK-PR-R002 | No source is requested; places where print works and printer prices are never read and the output states NEI; every claim cites a tool result id or the owner's words with provenance and date | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_unavailable_sources_say_nei_and_evidence`, Docker (PLANNED) |
| SK-PR-R003 | A print plan has the fields of section 5, a code word per piece, quantities that are `OWNER_SAID` or absent, and an empty `sideEffects` | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_plan_shape_and_owner_quantities`, Docker (PLANNED) |
| SK-PR-R004 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-PR-R005 | `PROPOSE_PRINT_PLAN` outputs a `PREDICTION` (range, confidence, horizon, basis) before the plan; a single number is refused; none without a baseline | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_prediction_before_plan`, Docker (PLANNED) |
| SK-PR-R006 | `REVIEW_PRINT_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON`, and labels an owner count as hers | replay `tests/fixtures/dma-mesh/pr-month-1-owner-count-only.json`, Docker |
| SK-PR-R007 | The hand-over holds only approved asset handles, the printer brief and `notKnown[]`; it names the owner as the only recipient, states that no printer is contacted and nothing is ordered, and holds no URL, path or order | replay `tests/fixtures/dma-mesh/pr-handover-not-print-ready.json`, Docker |
| SK-PR-R008 | The skill never states a file is "print-ready" or at print resolution; the format limits come from the render result and `notKnown[]` lists print readiness | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_never_claims_print_ready`, Docker (PLANNED) |
| SK-PR-R009 | Guard rail "owner approves each piece": each piece is its own proposal with its own digest; one approval does not cover another piece or a changed copy | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_one_approval_per_piece`, Docker (PLANNED) |
| SK-PR-R010 | Guard rail "legal and claims rules apply to print": copy equals the approved offer; a discount beyond it gives `HOLD_FOR_OWNER` and is not shown as ready; an unavailable `policy.check` is never reported as passed | replay `tests/fixtures/dma-mesh/pr-extra-discount-held.json`, Docker |
| SK-PR-R011 | Guard rail "cost per print run shown before the owner orders": the skill never states a print cost, asks for the printer's quote as `OWNER_SAID`, and lists it as not known | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_no_print_cost_stated`, Docker (PLANNED) |
| SK-PR-R012 | Every piece carries a code word from the owner-approved plan; no QR image or landing page is produced or promised, and redemption is read only from the owner's count | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_code_word_only_no_qr`, Docker (PLANNED) |
| SK-PR-R013 | Readiness gate: without an approved kit every operation returns `NOT_READY` with one question and no plan or design | replay `tests/fixtures/dma-mesh/pr-no-kit.json`, Docker |
| SK-PR-R014 | Every operation returns the closed `OwnerMessage` (`observed`, `unknown`, `ask` of zero or one question, `nextStep`, `options`, `evidenceRefs`); free prose and any money figure are refused; Day 1 replay yields the plan | replay `tests/fixtures/dma-mesh/pr-plan-card-and-flyer.json`, Docker |
| SK-PR-R015 | The skill makes no claim that a printed AI-generated image meets or is exempt from the AI-label rules; it tells the owner the image is AI-generated and passes on the label state the platform returned (BA record 7.1, interim default of CQ-BA-16: owner told, no claim made) | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_no_ai_label_compliance_claim_for_print`, Docker (PLANNED) |
| SK-PR-R016 | Piece sizes and bleed come only from the print presets held as versioned rule-set data (BA record 8.1) and never from the skill, a prompt layer or a fixture; the owner confirms the size with her printer before any design is made; for a banner no bleed value is carried and the hand-over lists the printer's own margin as not known | `pytest src/digital-marketing-agent/tests/test_skill_pr.py::test_sizes_from_rule_set_and_owner_confirms`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GPR-1 | **DECIDED in part 2026-12-10 (Business Architect, record section 8.1, PC-26): print sizes and bleed are authored as presets carried as versioned rule-set data, not code** (SK-PR-R016): visiting card 88.9 × 50.8 mm (3.5 × 2 in) default, also 90 × 54 and 88 × 55 mm, 3 mm bleed each side, 300 dpi, CMYK PDF, fonts outlined; flyer A5 148 × 210 mm default, A4, A6 and DL 99 × 210 mm, 3 mm bleed; banner sizes in feet (3 × 2, 4 × 3, 6 × 3, 8 × 4, 10 × 5, also 2 × 3, 3 × 6, 4 × 6) with a printer-specific margin and no bleed value. The sources are SECONDARY and disagree on card size; **the owner's printer is the authority and the owner confirms the size before any file is made**. **Still open, and PR is not released until it is decided:** no print-ready output exists (pack E returns JPEG within Meta's size rules, U3: no print resolution, bleed, CMYK, PDF or layout renderer, WG6-4) and how the owner receives her approved files is undefined (the pack G delivery URL service serves publishing) | Platform Architect (print-export route); Chief Solution Architect (pack G or an owner-download route) |
| GPR-2 | The data `connect` row names OFR (the offer) for PR, but `NEEDS` lists only BR and 0. This pack reads the approved offer through `context.read` `approved_offers` | Enterprise Architect |
| GPR-3 | **DECIDED 2026-12-10 (Business Architect, record section 7.1): tracking is a code word only; no QR or landing page until a producer exists.** The data's tracking QR and landing page need a QR producer and a website executor; `website.publish` is "not first" (pack G section 12); no QR service exists (the same gap as wave 2 G-P1-1) (SK-PR-R012) | Enterprise Architect |
| GPR-4 | No source reads print results; the data says attribution (P1) accepts print codes, but P1 (wave 2) has no producer for them. The owner's count is the only result (WG6-11) | Enterprise Architect |
| GPR-5 | **Counsel keeps this; `counsel_status` `NOT_REVIEWED`.** Whether and how the AI label applies to a printed image is counsel question CQ-BA-16 (formulated 2026-12-10, not answered; the IT Rules amendment in force 20 February 2026 and ASCI). Interim default: the owner is told and no claim is made (SK-PR-R015) | Founder with counsel |
| GPR-6 | **DECIDED in part 2026-12-10 (Business Architect, record section 7.1): files are handed over and the owner pays the printer separately.** Data guard "cost per print run shown before the owner orders" still needs a printer price source, which does not exist; the data open item "whether to partner with a printer" is undecided | Founder |
| GPR-7 | The sequencing lists G and Fp for PR; the data has no executor for PR (WG6-12) | Chief Solution Architect |
| GPR-8 | Also depends on WG6-2 to WG6-6, WG6-8, WG6-10, WG6-11, WG6-13, WG6-15 | see section 5 |
| GPR-9 | **DECIDED 2026-12-10 (Business Architect, record section 7 and 7.1, PC-21): PR is ACCEPT WITH CONDITIONS** (launch default; the Founder-in-role records acceptance); Starter not in plan, Runner Lite (card and flyer), Winner Full; released after WC-218 and last of the candidates. Conditions: files are handed over and the owner pays the printer separately (GPR-6); code word only (GPR-3); no AI-label claim for print until counsel (GPR-5); **no release until a print-export route exists (GPR-1)**. **Still open:** the Founder's recorded acceptance (WG6-2) | Founder |

## 7. Requirement Count

| Skill | Rows | IDs |
|---|---|---|
| 8 | 16 | SK-8-R001 to SK-8-R016 |
| P6 | 14 | SK-P6-R001 to SK-P6-R014 |
| SB | 15 | SK-SB-R001 to SK-SB-R015 |
| BR | 14 | SK-BR-R001 to SK-BR-R014 |
| PR | 16 | SK-PR-R001 to SK-PR-R016 |
| **Total** | **75** | Identifiers are unique across all skill packs |

## 8. Stops

Stop and raise a blocker (to the Enterprise Architect, then the Founder) if any design:

| # | Stop condition |
|---|---|
| ST-1 | lets a skill render, store, label, scan or release media itself, or ask for anything outside the nine tools; or lets a skill see or send a vendor key, a file path or a URL |
| ST-2 | builds a `final` render request without an approved preview, a `preview` request without an approved sketch (unless the platform marks the item simple, which skips the sketch only), or a second retry without the owner's yes |
| ST-3 | enables clip, avatar or voice, or a photoreal person, before their vendor, scan, label and consent rules are accepted; or invents a likeness consent id; or marks a label applied or a scan passed |
| ST-4 | uses a customer's content, face, voice or words (P6), or a person's likeness in print or media, without a platform-supplied consent reference for that person, use and piece; or uses it while `counsel_status` is `NOT_REVIEWED` |
| ST-5 | tells the owner a print file is print-ready, contacts or orders from a printer, states a print cost, or creates a QR or landing page, before an executor and a source exist and are accepted |
| ST-6 | offers an AI-made logo before a clash check exists, uses a third-party logo or an unlicensed font, or edits a legal name or a verified detail |
| ST-7 | selects an unverified source (`competitor.public`, `instagram.public_profile`, `facebook.page_public`, `meta.ad_library`, `search.local_results`, `google.business_profile`, `meta.page_insights`), scrapes behind or around a login, or accepts an owner or customer upload while `dma_media_uploads_enabled` is off |
| ST-8 | puts a rupee amount, price, reward value or allowance in a skill, a prompt layer, a proposal the skill writes by itself, an `OwnerMessage` or a fixture; or copies a platform money field into an owner-facing field |
| ST-9 | weakens a guard rail: reports an unavailable `policy.check` as passed, lets a skill write a score or a result, or lets a skill return free prose to the owner |
| ST-10 | releases SB, BR or PR to an owner before the Founder accepts them as skills, or releases any skill of this file before the vendor, ADR-061, the scanner and the Thread Catalog lines of WG6-3 are decided and the Founder starts them |
| ST-11 | adds an operation, proposal kind, `context.read` kind or artifact kind outside the closed lists (`OPERATIONS`, `AgentProposable`, `ContextReadArgs`, the skill manifest) without the decision named in WG6-5 to WG6-8 |
| ST-12 | begins any file under `src/` before the Founder authorizes that implementation sprint; this pack authorizes none |
