# DMA Skills Wave 4 Pack: Calendar, Google Profile, Email, Feedback, Booking, Campaigns And Availability

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-skills-wave-4-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Status | **CANDIDATE.** Documentation only; authorizes no implementation |
| Reader | Platform IT Expert (INST-010), who builds each skill from its section without asking a question |
| Template and rules | [dma-skill-pack-template.md](dma-skill-pack-template.md) (section headings, rules 1 to 12, requirement id `SK-<ID>-R###`) |
| Wave, step and contract | [dma-mesh-sequencing-analysis-and-decision.md](dma-mesh-sequencing-analysis-and-decision.md) sections 5 and 9: all seven skills are released at **step 5, the publishing hands**, by **WC-217** ([work-contracts/WC-217-publishing-hands-and-skills.md](../../../work-contracts/WC-217-publishing-hands-and-skills.md), which lists them as "packs owed"). Groups I, K and Fp are delivered before step 5 (steps 3 and 4); group J (consent, contact book) arrives only at step 7 (WC-219). **Exception: CMP is released at step 6 by WC-218, organic and owner-run first** ([BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) section 7, PC-20); the update of the sequencing table and of the WC-217 list is owed by the Chief Solution Architect |
| Source of the skill facts | [skills-data.js](../../../strategy/dma-brainstorm/skills-data.js) (`INV`, `NEEDS`, `ANY`, `LEARNS`, `USES`, `INPUTS`, `FULL` of skills 2 and 6, `GAPS`), [skills-full-b.js](../../../strategy/dma-brainstorm/skills-full-b.js) (`FULL['CMP']`), [skills-full-c.js](../../../strategy/dma-brainstorm/skills-full-c.js) (`FULL['AVL']`), [skills-full-d.js](../../../strategy/dma-brainstorm/skills-full-d.js) (`FULL` of 15, B, P8); walkthroughs [content-studio](../../../strategy/dma-brainstorm/content-studio-walkthrough.html), [campaign](../../../strategy/dma-brainstorm/campaign-walkthrough.html), [google-reputation](../../../strategy/dma-brainstorm/google-reputation-walkthrough.html), [lead-handling](../../../strategy/dma-brainstorm/lead-handling-walkthrough.html); [api-mesh-blueprint.html](../../../strategy/dma-brainstorm/api-mesh-blueprint.html) and contract pages [level 1](../../../strategy/dma-brainstorm/mesh-contracts-level-1.html), [level 2](../../../strategy/dma-brainstorm/mesh-contracts-level-2.html) (executor catalogue), [level 3](../../../strategy/dma-brainstorm/mesh-contracts-level-3.html); estimator volumes in [cost-model.js](../../../strategy/dma-brainstorm/cost-model.js) (`V`, used only to see which tiers and reads the estimator expects). The data is the Enterprise Architect's; this pack carries it over |
| Mesh packs it stands on | [A](dma-group-a-skill-invocation-build-pack.md) (nine tools, loop), [C](dma-group-c-observation-build-pack.md) section 4 (the only buildable sources), [D](dma-group-d-inference-build-pack.md) (layers, tiers), [B and L](dma-group-bl-context-and-ledger-build-pack.md) (context, provenance, ledger), [F](dma-group-f-approvals-build-pack.md) (proposal to item, approval windows), [G](dma-group-g-executors-build-pack.md) (executors; section 12 lists what is not built), [H](dma-group-h-connections-build-pack.md) (connections), [I](dma-group-i-consent-policy-build-pack.md) (policy checks), [J](dma-group-j-inbox-contact-build-pack.md) (contacts and consent, step 7), [K](dma-group-k-scheduler-build-pack.md) (publish slots), [M](dma-group-m-credit-guard-build-pack.md) (units), [N](dma-group-n-owner-notifications-build-pack.md) (owner alerts), [O](dma-group-o-conversation-layer-build-pack.md) (`OwnerMessage`, router, composer) |
| Binding memos | [dma-mesh-ea-batch-2-2026-12-10.md](dma-mesh-ea-batch-2-2026-12-10.md) section 4 (the included boost inside C-056: governs skill CMP), [dma-mesh-ea-batch-3-2026-12-10.md](dma-mesh-ea-batch-3-2026-12-10.md) (executors, closed vocabularies and stable ids, observation sources, the Google connection, approvals; ADR-069, ADR-070 and ADR-071 are **PROPOSED, taken in the Founder's role**, pending his confirmation), [dma-mesh-ba-batch-2-2026-12-10.md](dma-mesh-ba-batch-2-2026-12-10.md) (scores, customer-message rules, review-asking policy, units, merchant model, candidate acceptance; launch defaults the Founder-in-role confirms), [dma-mesh-decision-record.md](dma-mesh-decision-record.md) (FD-2, FD-3, FD-4, FD-17, FD-19, FD-22), [dma-mesh-counsel-brief-draft.md](dma-mesh-counsel-brief-draft.md) (no counsel is engaged) |
| Existing code read | [adapter.py](../../../src/digital-marketing-agent/digital_marketing/adapter.py) (`OPERATIONS`, `_handle`), [operation.py](../../../src/digital-marketing-agent/digital_marketing/operation.py), [skills.py](../../../src/digital-marketing-agent/digital_marketing/skills.py), [content.py](../../../src/digital-marketing-agent/digital_marketing/content.py), [content_service.py](../../../src/digital-marketing-agent/digital_marketing/content_service.py), [paid_demand.py](../../../src/digital-marketing-agent/digital_marketing/paid_demand.py), [employment.py](../../../src/digital-marketing-agent/digital_marketing/employment.py), [lead_management.py](../../../src/digital-marketing-agent/digital_marketing/lead_management.py), [evaluation.py](../../../src/digital-marketing-agent/digital_marketing/evaluation.py) (`DMA_RECIPES`), and the tests [test_wc174_operation.py](../../../src/digital-marketing-agent/tests/test_wc174_operation.py) and [test_dma_release_1_skills.py](../../../src/digital-marketing-agent/tests/test_dma_release_1_skills.py). Only skill 2 has any code in `OPERATIONS`; skills 6, 15, B, P8, CMP and AVL have none |
| Rupee rule | No rupee amount, rate, cap, threshold or allowance appears. The data and the campaign and lead walkthroughs carry invented figures (boost sizes, cost-per-enquiry limits, a message cap, price examples); none is carried. Every figure a skill needs comes from the owner or from a Founder setting the platform reads |
| Not authorized by this pack | Any file under `src/`, any runnable code, any change to `ROADMAP.md`, a Class 1 document, an ADR or another pack. **No executor is designed here**: the executors for the Google profile (E1), email (E2), the paid boost (E3) and booking and payment (E4) are designed in [dma-executors-pack.md](dma-executors-pack.md) (none is built). Building each skill needs its own Work Contract and the Founder's implementation authorization. CMP and AVL are **candidate** skills (data status `prop`): the Business Architect **ACCEPTED them WITH CONDITIONS** on 2026-12-10 ([BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) section 7.1); building them still needs the Founder-in-role's recorded confirmation (BA section 12 item 7) |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records |

## 2. The Seven Skills, Release Step, Contract And Prerequisites

Platform step, groups, prerequisites and gate class are from the sequencing analysis section 9 and the skill data. Groups are those beyond the always-on A, B, D, L, M and O. "Today" is the data's status word. `any [..]` means one skill of the group. Wire ids follow ADR-071 and [EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) section 3.4 (**PROPOSED, taken in the Founder's role**, pending his confirmation): 41 stable ids for 42 skills; skills 4 and 5 share `SOCIAL_CONTENT_CREATION_AND_PUBLISHING` with a required `channel`; a catalogue code (2, 6, 15, B, P8, CMP, AVL) is a label in `catalogueCodes[]`, never on the wire and never an alias; `legacyAliases` are read-only, written `<scheme>/<label>` (skill 2 keeps `content-v1/Skill 2`), and an alias never resolves a skill. Skill 2's id exists; the other six are proposed names carried by this pack.

| Skill | Name | Family | Depth S/R/W | Today | Step and contract | Groups | Needs (prerequisite skills) | Gate class | Wire id |
|---|---|---|---|---|---|---|---|---|---|
| 2 | Content calendar and production plan | F3 Stay visible | L/F/F | code | 5, WC-217 | Fc, Fp, G, I, K | 0, 1, TH, any [1b, P9, P10] | owner and public data | `CONTENT_STRATEGY_AND_CALENDAR` (exists) |
| 6 | Google Business Profile | F2 Be found | L/F/F | spec | 5, WC-217 | C, Fc, Fp, G, H, I, K | 0, any [1b, P9, P10] | outside party | `GOOGLE_BUSINESS_PROFILE` (proposed) |
| 15 | Email marketing | F5 Win and keep customers | N/L/F | spec | 5, WC-217 | Fc, Fp, G, I, K | 0 | owner and public data | `EMAIL_MARKETING` (proposed) |
| B | Feedback and referral (NPS, referral asks) | F5 | N/N/F | spec | 5, WC-217 | Fc, I, N | 15, any [7, 15] | owner and public data | `FEEDBACK_AND_REFERRAL` (proposed) |
| P8 | Booking, payment and catalogue | F5 | N/N/A | prop | 5, WC-217 | Fc, Fp, G, H | 0 | outside party | `BOOKING_PAYMENT_AND_CATALOGUE` (proposed) |
| CMP | Campaign manager (**candidate**, ACCEPT WITH CONDITIONS, BA 7.1) | F4 Get enquiries | N/F/F | prop | 6, WC-218 (organic and owner-run first; BA 7, supersedes step 5, WC-217) | C, Fc, I, N | TH, any [4, 5, 11, 15] | owner and public data | `CAMPAIGN_MANAGER` (proposed) |
| AVL | Availability and travel planner (**candidate**, ACCEPT WITH CONDITIONS, BA 7.1) | F4 | N/L/F | prop | 5, WC-217 | Fc, Fp, G, H, K, N | 0 | owner and public data | `AVAILABILITY_AND_TRAVEL_PLANNER` (proposed) |

Depth letters: F full, L lite, A add-on, N not in plan. Release order inside the wave follows the prerequisites: 2 after TH (wave 3) and one of 1b, P9, P10 (wave 1); 6 after one of 1b, P9, P10; B after 15; CMP after TH and one channel skill (see gap GCMP-5); 6, 15, B and AVL feed skills of later steps (6: P4, 19, P5, 9, 20; 15: B, CMP; AVL and P8: 7b). Section 5 lists where the groups and steps above disagree with the data and the other packs.

## 3. Conventions Used In Every Skill Section

The conventions of [wave 3 section 3](dma-skills-wave-3-pack.md) apply unchanged (source status words, honest phrase NEI, provenance `OWNER_SAID` / `OBSERVED` / `INFERRED`, proposal kinds, phases O I E S A M, tools, prompt ids, tiers, money, scope). What this wave adds or changes:

| Convention | Meaning |
|---|---|
| Standard result | `{kind, status, limitations[], proposals[], ownerMessage, sideEffects: []}`. `status` is `COMPLETE`, `PARTIAL` or `NOT_READY` (no proposal). `ownerMessage` is the closed `OwnerMessage` of pack O (template rule 10): `observed[]`, `unknown[]`, `ask` (zero or one question), `nextStep` (exactly one), `options[]`, `evidenceRefs[]`. A skill never returns final prose for the owner; the conversation layer composes it. Field limits are open (pack O decision 4, gap WG4-12) |
| Executors | Rule 11. A skill proposes; the doing is a platform executor. The executors E1 to E5 are designed in [dma-executors-pack.md](dma-executors-pack.md) and **none is built**. Under ADR-069 (PROPOSED, taken in the Founder's role) every consequential call is `REAL_WORK_EXECUTE_STEP` with a required, closed `operation` field; no executor has its own action type. Where the executor is **not built** (or no operation exists for the doing) the requirement that depends on it is **BLOCKED** (marked so in section 10) and a gap names what remains. Nothing here designs an executor |
| `policy.check` | Group I is built by step 4, before this wave is released, so the tool answers. Reuse the draft rule S11 of [wave 2](dma-skills-wave-2-pack.md): a text is proposed only after `ALLOW` or `ALLOW_WITH_CHANGES`; an unavailable check or source of truth (for example `consent.optin` before group J exists) gives `HOLD_FOR_OWNER`; a `not_enabled` answer is the limitation "not checked by the platform yet", never a pass |
| Counsel status | Where a behaviour depends on a legal reading (consent, review requests, rewards, receipts, refunds, automated replies, the boost) the proposal carries `counselStatus: "NOT_REVIEWED"` and the **stricter default applies**: no send, no reward, no payment request, no boost. Counsel is not engaged (counsel brief draft, Founder action FA-1) |
| Sources (this wave) | Buildable: `google.place_public` (skill 6 only), `instagram.connected_media` after the Meta scope step (skill 2 only: posting rhythm, count and dates). Not selectable, never built by a skill: `google.business_profile` (it becomes buildable only after the steps of WG4-2), `meta.page_insights`, `competitor.public`, `instagram.public_profile`, `facebook.page_public`, `meta.ad_library`, `search.local_results`. Pack C has **no** source for email delivery, a calendar, a map, a booking or a payment record: those read only through the owner's words |
| Tests | Test files PLANNED under `src/digital-marketing-agent/tests/test_skill_<id>.py` (the DMA Python Docker runner); replay files PLANNED under `tests/fixtures/dma-mesh/` (do not exist yet: gap WG3-11). Fixtures are synthetic. No host interpreter |

## 4. Shared Services (Build Once, Use By The Seven)

Reused by link, not copied: from [wave 1](dma-skills-wave-1-pack.md) SH-1 (source set), SH-2 (evidence recorder), SH-3 (NEI renderer), SH-4 (prompt layer family), SH-6 (goal-ladder recorder), SH-7 (prediction and lesson builder), SH-8 (ledger read and "not enough data"), SH-11 (tool-loop step functions), SH-12 (replay harness); from wave 2 S4, S5, S10, S11 and S8 (one owner-count input); from wave 3 SH3-3 (plan proposal shape), SH3-6 (readiness-gate check), SH3-8 (owner facts asked once), SH3-9. New in this wave:

| # | Shared service | Used by | What it is | Rule |
|---|---|---|---|---|
| SH4-1 | **OwnerMessage builder and validator** | all seven | One builder for `observed[]`, `unknown[]`, `ask`, `nextStep`, `options[]`, `evidenceRefs[]` and one validator against the closed schema of pack O (GO-R005). Refuses more than one question, an `observed` entry with no evidence ref, a question about a fact already in `context.read`, a missing or second `nextStep`, and any rupee amount | Waves 1 to 3 do not state it (gap WG4-12) |
| SH4-2 | **Executor-needed note** | all seven | Every proposal whose doing needs an executor that is not built adds the limitation "nothing is posted, sent, booked, paid or spent yet" and `payload.executorNeeded {operation, pack}`, where `operation` is a name of the closed list of ADR-069 (`gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`, `email.send`, `meta.ads.boost.create`, `.activate`, `.pause`, `meta.ads.budget.update`, `booking.hold`, `.confirm`, `.cancel`, `payment.link.create`) and `pack` is the section of [dma-executors-pack.md](dma-executors-pack.md). Where no operation exists (a write to the owner's own calendar: not integrated at launch, ADR-069 decision 5) the value is `none`. The `OwnerMessage.nextStep` says what the owner does by hand. Never a promise | Rule 11 |
| SH4-3 | **Consent and counsel carrier** | 6, 15, B, P8, CMP, AVL | A customer-facing text proposal carries `consent {state: "not checked", source: "contact book not built"}` and `counselStatus: "NOT_REVIEWED"` where counsel-dependent. The skill never decides consent; pack I `consent.optin` does, and returns `HOLD_FOR_OWNER` while group J does not exist | Stricter default: no send |
| SH4-4 | **Owner-figures-only rule** | 2, B, P8, CMP, AVL, 15 | Every price, deposit, reward, discount, cap, stop threshold, slot length, buffer and frequency in a proposal traces to an evidence id (`OWNER_SAID` or a Founder setting the platform passes). The builder refuses a literal figure with no trace | Rule 7; extends SH3-8 |
| SH4-5 | **Draft channel rule** | 2, 6, 15, B, CMP | A draft names its channel. Live executors exist for Facebook text (live for testers) and Instagram media (pack G) only. A draft for any other channel (Google profile, email, WhatsApp, YouTube, LinkedIn) is marked "plan only: executor not built" (SH4-2); E1, E2 and E5 are designed in the executors pack and not built. | Gap WG4-1 |
| SH4-6 | **L4 prompt layers** | all seven | Seven new L4 layers (working names `skill.content_calendar`, `skill.google_profile`, `skill.email_marketing`, `skill.feedback_referral`, `skill.booking_payment`, `skill.campaign_manager`, `skill.availability_planner`) with the SH-4 structure ROLE, GOAL, EVIDENCE RULES, OUTPUT, IMPROVE, pinned `name@version` (GD-R002). The L3 domain layers are those of wave 1 and 3 | An L4 is released only after its replay set passes (FD-14, ADR-064) |

## 5. Gaps That Touch Several Skills

Each skill section lists the ones it depends on and adds its own. Gaps already raised in earlier waves are cited, not repeated.

| # | Gap | Owner of the decision |
|---|---|---|
| WG4-1 | **Executors.** **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2; ADR-069, PROPOSED, taken in the Founder's role):** the executors E1 (Google profile), E2 (email), E3 (paid boost), E4 (booking and payment) and E5 (replies and messages) are designed in [dma-executors-pack.md](dma-executors-pack.md); **none is built**. No executor gets its own action type: every consequential call is `REAL_WORK_EXECUTE_STEP` with a required, closed `operation` (the names of SH4-2); the Constitutional Engine denies a missing or unlisted `operation` (CE-4). Effect classes are closed; a public reply counts for the addendum rule. Not admitted: deletion, refunds, audience upload, conversion upload, Google Ads, website publish, Facebook media, events and Page fields, hiding or liking comments. **Remaining open:** the owner's own calendar is not integrated at launch and no operation writes to it. Skills 2 (non-Facebook, non-Instagram channels), 6, 15, B, P8, CMP and AVL each keep a BLOCKED requirement until their executor is built and its production blockers (executors pack section 9) are cleared | Platform IT Expert (build); Chief Solution Architect (pack text); Founder (acceptance of ADR-069, decision 6 separately) |
| WG4-2 | **Google is not connected.** **DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** Google joins the connection interface as one connector family `GOOGLE` with separate scope groups (Business Profile, Search Console, analytics), each consented on Google's own screen and never silently; token custody is the Key Vault arrangement behind the family interface, with no member that returns a token; `invalid_grant` gives `NEEDS_REPAIR`. **The path built is per-customer OAuth** (answers D-GBP-1). The connection (OAuth flow, scope-map rows, family interface, token custody, readiness facts including review status per scope group, API access and a location reference per Google location) is the **first part of WC-217 story 2**. `google.business_profile` stays **not selectable** until: the connection is built; Google OAuth verification; Business Profile API Basic access on a pilot profile that is verified and 60 days or older (14-day review); its Thread Catalog unit; and the custody keep-or-exit decision, which comes **before any live Google token** (ADR-063 section 6: Google is the second connector family). It is then an owner-connected read run in BP, tagged `google_derived`, kept at most 30 days. Raised as D3 of wave 2 | Platform IT Expert (connection); Security Architect (custody decision); Founder (Google Cloud project, OAuth verification, pilot profile); counsel (CQ-GBP-1 to CQ-GBP-3) |
| WG4-3 | **Consent arrives after the skills that need it.** Consent entries and the contact book are pack J (WC-219, step 7). The sequencing releases 15, B, AVL and CMP at step 5 and gives none of them group J. Before step 7 `consent.optin` has no source of truth and returns `HOLD_FOR_OWNER`: **no skill here can send** to a customer. DPDP roles and consent wording are counsel brief row 7 (no counsel engaged; DPDP Rules expected about May 2027). **Interim rule the skills may rely on** (EA batch 3 section 3.9; cite as "interim rule, ADR-067 and ADR-068, PROPOSED; FD-19", never as law and never as ADR-057): no customer message without a live, purpose-specific consent entry rechecked at dispatch; a customer-initiated chat consents to replying to that enquiry only; STOP revokes all marketing within minutes and survives erasure as a keyed hash; an imported list or the owner's declaration is not consent; no automatic send; every consent-dependent rule carries `counsel_status NOT_REVIEWED` and the stricter default. No ratified claim names end-customer consent; whether to propose one after counsel's first answer is the Founder's | Founder (release order; the claim); Chief Solution Architect (sequencing correction); counsel |
| WG4-4 | `contact.read` reads **one** contact card (pack J 5.1); its example has Instagram and WhatsApp identities, no email identity, and there is **no list read**. Skills 15 and B need a recipient list and a consent state per recipient | Chief Solution Architect with the Platform Architect (pack J addendum) |
| WG4-5 | **Data against the sequencing.** (a) Data `USES` has no entry for CMP or AVL (nor TH, SP, SB, BR, PR) and `INPUTS` has none for CMP or AVL; their groups in the sequencing are derived. (b) `USES` of skill 2 lists `asset` and `bench`, which are in no mesh group (no asset library group; benchmarks have a route but no tool, WG3-10). (c) `USES` of 15 lists no `conn`, yet its connect row needs a sending domain; `USES` of P8 omits `lang`. (d) B has groups Fc, I, N: no group J or G although it asks customers. (e) CMP is ready at step 5 only through `any [15]` (4, 5 and 11 are step 6) | Enterprise Architect (data); Chief Solution Architect (sequencing) |
| WG4-6 | `context.read` kinds are closed (`facts, profile, goals, connections, approved_offers, brand`). None returns approved plan items (TH themes, a calendar), the owner's availability or bookings, a catalogue, or other running campaigns (WG3-8) | Chief Solution Architect (pack B and L addendum) |
| WG4-7 | **Results have no events.** Pack L 5.3 has `published, replied, booked, measured, opted_out, spend_used`. There is no event for an email opened or clicked, feedback received, a referral, a slot kept, a payment completed, or calls and directions. Until one exists those results are the owner's weekly count or "not enough data" (WG3-7: whether an owner count is `INDEPENDENT` is undecided) | Enterprise Architect; Chief Solution Architect |
| WG4-8 | **Policy checks missing.** Pack I has `consent.optin`, `channel.window`, `quiet_hours`, `claims.domain`, `offer.terms`, `ai.label`, `likeness.consent`, `ai.disclosure`, `voice.conduct`. None checks an email unsubscribe line, sender authentication, a fair (ungated) review or feedback request, a referral reward, a refund term or a payment receipt | Chief Solution Architect with the Business Architect (pack I rule sets) |
| WG4-9 | **Thread Catalog.** Pack M 4.1 lists observation reads, models, media, scans and WhatsApp templates. **RECOMMENDED 2026-12-10 (Business Architect, record section 4; the Founder registers under C-091, values only where sourced):** `email.message` (one email accepted by the provider for one recipient; E2; skills 15, 16, B, TH; value follows the Founder's provider choice, Founder values); `observation.read.google_business_profile` (one read of reviews or insights after Google access approval; skill 6; no per-call Google fee is recorded, Founder values); `observation.read.instagram_media` (skill 2; replaces the working name `instagram_connected_media`; the `u_r` placeholder, Founder values); `whatsapp.service_reply` (E5 and skill 7b; the Founder decides whether to register or absorb); `boost.included_spend` (exists; held until the boost memo and CB-2, CB-4 are answered); `ads.topup_fee` (dormant, not a free-standing price). **No unit** for E1 (Google profile post, hours, reply) or E4 (booking and payment): no per-call fee is recorded and the gateway fee sits on the owner's own merchant account. A component with no entry is `price_unknown`: the call does not run (GM-R008) | Founder (registers units); Business Architect |
| WG4-10 | Approval window class: FD-4 gives 24 hours for posts and replies and 72 hours for a campaign brief or content calendar. **DECIDED 2026-12-10 (Business Architect, record section 2; launch default, LD, the Founder-in-role confirms):** an email send has a **24-hour** window for every send; a Winner sequence plan keeps the 72-hour plan window, but each send is approved separately and re-checks the offer at dispatch (`offer.terms`); the interim stricter set sends only to allow-listed contacts; this supersedes the 72-hour working value of G15-7. **DECIDED (Enterprise Architect, record section 3.3 and item 10):** an offer takes the 24-hour class and a campaign brief the 72-hour class (FD-4) until the Founder names a window for an offer and for an email send (EA question Q4). **Still open (the records name no class):** a feedback or referral ask, a catalogue or price list, an availability plan. Old prices must not stand (WG3-12) | Business Architect (pack F 12.2) for the three open items; Founder (names the windows) |
| WG4-11 | **Exception-only approval.** **DECIDED 2026-12-10 (Enterprise Architect, record section 3.11a): the stricter reading is confirmed.** Skill 2's data promise "Winner: exception-only approval" cannot be built at launch: FD-3 and REQ-10 defer it and batch 2 section 3 lists the six things the Constitutional Engine would need (S1 to S6). Skill 2 proposes the calendar (a 72-hour plan approval, advisory, FD-4); **each post is its own item with both owner acts**, confirmed one at a time or in a batch tap from the digest that records one `APPROVAL` and one `SCOPE_CONFIRMATION` per item (REQ-12 C6). The note in the skill data is marked future, not launch behaviour, by the Enterprise Architect (EA item 30) | Enterprise Architect (the data file) |
| WG4-12 | **OwnerMessage.** Waves 1 to 3 were written before template rule 10 and state no `OwnerMessage`. Pack O decision 4 leaves field limits and closing phrases open. Item text (`title`, `body`, `reason` of a proposal) is item content, not the conversation message; whether the composer rewords it is open | Chief Solution Architect with the Platform IT Expert (plan time); Business Architect (voice) |
| WG4-13 | **Counsel questions not in the brief.** The 15 rows cover DPDP consent (7), automated replies (11), the boost (12) and claims (13). They did not cover referral rewards and their tax treatment, refund terms and payment receipts, whether handling the owner's payments touches payment-party rules, or review solicitation rules. **Formulated 2026-12-10 (Business Architect, record section 9), not answered:** CQ-BA-3 (referral rewards), CQ-BA-5 to CQ-BA-7 (booking tax, payment-party status, agent liability), CQ-BA-8 to CQ-BA-10 (email), CQ-BA-13 (identical review request); the Founder-in-role merges them into the brief. `counsel_status NOT_REVIEWED` and the stricter default stand | Founder (merges the rows; counsel brief); Business Architect |
| WG4-14 | Layer ids, tiers, test paths, fixtures, wire ids and goals: wave 3 gaps WG3-5, WG3-9, WG3-11, WG3-14 and WG3-15 apply (wire ids are DECIDED by ADR-071, PROPOSED: see section 2). `GOAL_TEMPLATES` in [operation.py](../../../src/digital-marketing-agent/digital_marketing/operation.py) holds five skill ids (two are not skills of the data); `propose_goals` and `build_digest` refuse any other id (`DMA_GOALS_SKILL_INVALID`, `DMA_DIGEST_GOAL_INVALID`), so the goals of 6, 15, B, P8, CMP and AVL cannot enter the digest. The estimator (`cost-model.js`) carries monthly frontier calls for skills 2, 6 and CMP; the data names no tier, so every call here starts at `mid` | Chief Solution Architect; Enterprise Architect; Platform IT Expert |

## 6. Skill Sections

### Skill 2: Content calendar and production plan

| Field | Value |
|---|---|
| Family | F3 Stay visible |
| Plan depth | Starter Lite, Runner Full, Winner Full. Data: "Starter: owner approves each item; Winner: exception-only approval" (gap WG4-11) |
| Status today (data) | `code`. Exists: `RESEARCH_CALENDAR_EVENTS`, `BUILD_PLAN_LEVEL` and the induction in `OPERATIONS`; `create_content_strategy` as the no-operation handler. Section 2 says exactly what; the rest is new |
| Readiness gate (data) | Profile, score and an approved theme |
| Platform step and groups | Step 5, WC-217; Fc, Fp, G, I, K. Needs 0, 1, TH, any of 1b, P9, P10 |
| Domain skill id on the wire | `CONTENT_STRATEGY_AND_CALENDAR` (exists in `OPERATIONS`, `STABLE_SKILLS`, `skill_versions`); `catalogueCodes ["2"]`, `legacyAliases ["content-v1/Skill 2"]` (ADR-071, PROPOSED) |
| Links (data) | Learns from 9, P1, 13, OFR. Feeds 4, 5 and 8 (their `NEEDS`). Uses asset, lang, appr, bench, cons. Owner input: approve, photos, facts |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "A calendar that turns each approved theme into dated posts, formats and tasks, and tracks what was approved and published" |
| Goal measure | Engagement per post and enquiries from social per month (`FULL['2'].goal`). The inventory row adds "posting rhythm kept" |
| Baseline | Last 90 days: posts per week, formats, engagement per post, reach, enquiries from social (owner-reported weekly until tracked), best and worst posts, and what the two nearest competitors posted |
| Ladder | Month 1: a steady rhythm the owner can sustain (for example 3 a week for a 2-hour-a-week owner). Month 2: engagement per post up 20% on baseline. Month 3: two reels a month at twice the baseline reach; enquiries from social up 30% |

#### 2. Operations

What exists, precisely: [adapter.py](../../../src/digital-marketing-agent/digital_marketing/adapter.py) `OPERATIONS` registers `("CONTENT_STRATEGY_AND_CALENDAR", "RESEARCH_CALENDAR_EVENTS")`, `("CONTENT_STRATEGY_AND_CALENDAR", "BUILD_PLAN_LEVEL")` and `("CONTENT_STRATEGY_AND_CALENDAR", "INDUCTION_TURN")`. With no `operation` in the payload `_handle` calls `create_content_strategy`. Drafting per platform, `create_platform_drafts`, is registered under a **different** skill id (`SOCIAL_CONTENT_CREATION_AND_PUBLISHING`, `CREATE_DRAFTS`; gap G2-2). All of it works from the invocation payload: no tool is declared and no model is called.

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `RESEARCH_CALENDAR_EVENTS` (**exists**: `operation.py` `research_calendar_events`) | Ranks candidate events the platform passes in the payload (`candidates`, `enabledLayers`, `window`); withholds layers the owner has off and dates outside the window; a sensitive layer (`RELIGION`, `POLITICS`) only when switched on | O, I (deterministic; no model) | none today (candidates arrive in the payload; their source is open, G2-5) | `EVENT` with `sourceRef` (https), `reason`, `confidence`; `withheld[]`; `sideEffects: []` |
| `BUILD_PLAN_LEVEL` (**exists**: `build_plan_level`) | Builds one level (`MASTER_THEME`, `WEEKLY_THEME`, `INDIVIDUAL_THEME`, `STORY`) **only under a parent marked approved** (`DMA_PLAN_PARENT_REQUIRED`, `DMA_PLAN_PARENT_NOT_APPROVED`). Titles come from event titles and fixed lines, not from evidence | A (template) | none today | `PLAN_NODE` (shape `_node`) |
| `INDUCTION_TURN` (**exists**: `induction_turn`) | The shared Trial induction turn registered under this id (WC176-R009). Not an operation of the data's skill; it passes through the conversation layer (GO-R015). **Unchanged by this pack** | n/a | none | induction reply |
| no operation name (**exists**: `create_content_strategy`) | Legacy handler: needs `profileRevision`, `researchRevision`, `researchStatus` REVIEWED or PARTIAL_REVIEWED, a flat `themes` list of strings and a start date; returns a 30-day `DRAFT` calendar, `PENDING_CUSTOMER_APPROVAL`, `publicationAllowed: False` | A | none | none (returns `calendar[]`) |
| `PROPOSE_CONTENT_CALENDAR` (**new**) | From the approved theme nodes, the profile, the ledger and the posting rhythm: the three or four content pillars with evidence; dated items per platform with copy, image brief and hashtags in her language; the effect range of 2, 3 or 5 posts a week and reels against static (or NEI) | O, I, E, S, A | `context.read` (`profile`, `facts`, `goals`, `connections`, `approved_offers`, `brand`), `ledger.read`, `observe.read` (`instagram.connected_media` only), `llm.complete` (mid), `policy.check`, `credit.estimate` | `PREDICTION` first; dated `PLAN_NODE` (`INDIVIDUAL_THEME`, `STORY`); `CONTENT` draft per item (shape of `create_platform_drafts`); `FINDING` when evidence is thin (working position, G2-2) |
| `REVIEW_CALENDAR_RESULTS` (**new**) | Weekly read, monthly review, quarterly reset: what was approved and published (platform events), rhythm kept, what the owner told of enquiries, compared with the prediction; proposes one experiment | O, I, E, M | `ledger.read`, `context.read`, `observe.read` (`instagram.connected_media` only), `llm.complete` (mid), `credit.estimate` | `LESSON`; `FINDING` (what worked, or NEI; or `payload.type EXPERIMENT`, one at most) |

`OwnerMessage` per new operation (the three existing operations return no owner message today; see WG4-12):

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` and `options[]` |
|---|---|---|---|---|
| `PROPOSE_CONTENT_CALENDAR` | The approved theme; posting rhythm read (count and dates); the season in the domain layer | Which posts earned saves or enquiries; what competitors post; city events; the photos she has | Zero or one: the missing photo or fact, one at a time | Approve the first week; options: approve, change an item, skip an item |
| `REVIEW_CALENDAR_RESULTS` | Rhythm kept; items published (events); the enquiry count she gave | Per-post results; competitor changes | One: this week's enquiry count | Agree or change one experiment; options: agree, change, not now |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Which past posts earned saves, shares, replies and enquiries, by format, theme and time | Rhythm (count and dates of posts): `instagram.connected_media`. Per-post engagement: `meta.page_insights`. Enquiries: platform events `booked`, `measured` and the owner's count | `instagram.connected_media`: **buildable after the Meta scope step and owner re-consent** (no connection: "not observed"); `meta.page_insights`: **not observable yet**; enquiries: owner said | "I can see how often and when you posted, not which posts brought saves or enquiries. Tell me the weekly enquiry count and I will keep it." Baseline reads NEI |
| What competitors post, how often, what wins for them | `competitor.public`, `instagram.public_profile`, `facebook.page_public` | **not observable yet**, not selectable | "I can't read competitors yet, so the calendar is not compared with theirs" |
| Season and festival calendar for the domain; local events; search trends | Seasons: the L3 domain layer ([wave 3 SH3-1](dma-skills-wave-3-pack.md)). Candidate events: platform-supplied (no pack C source). Local events: owner's `facts`. Trends: `search.local_results` | Seasons: pinned layer; events: owner said; trends: **not observable yet** | "I only have the season dates in my notes and the dates you told me; I have not checked city events or search trends" |
| The owner's photo library and what is missing (no reels, no faces, no process shots) | `context.read` `brand` and the owner's words. The asset library service is `prop` in the data and in no group | owner said | One objective question about what she can shoot |
| Approved theme nodes from TH | Not readable by tool (WG3-8); arrive in the invocation payload as `parent` | platform payload | "I do not have an approved theme yet" (gate) |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (`FULL['2'].prompt`) |
|---|---|---|---|---|
| Pillars with evidence; format and slot choice; item copy; effect range | `mid` (estimator carries a few frontier calls; use left to the first replay, WG4-14) | `domain.<domain>@<v>` (seasons, allowed and banned claims) | `skill.content_calendar@<v>` | "ROLE: senior content strategist for {business type} in {city}. GOAL: a 30-day calendar that raises engagement per post and enquiries from social against the baseline." |
| Weekly read-back and the one change | `mid` | same | same | same (the data prompt adds: IMPROVE after each week compare to the prediction, state why it differed, propose one change) |

The data prompt also says "NEVER publish; hand to the owner for approval". Observed text goes to L5 as untrusted evidence (GA-R013). The skill sends no free-form system prompt and never names L1 or L2.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Calendar event | `EVENT` (exists): `proposalKey, layer, title, startDate, sourceRef, reason, confidence, payload{observedAt, approvalGated}` | Source URL and date; sensitive layer approval-gated | Accepts or hides | Exists: `ProposeAsync`, `ApproveAsync`; nothing executes |
| Dated plan node | `PLAN_NODE` (exists builder `_node`), `levelId INDIVIDUAL_THEME` or `STORY`, `parentProposalKey` = the approved parent; `payload{evidence[], limitations[], expectedRange?, modelUsed, schedule?{channel, preferredAt, latestAcceptableAt}}`; `sideEffects: []` | Each reason cites an evidence entry; no evidence, no node | Approves each level (weekly, data) | Exists. `schedule` is a **hint** only (pack K 5.1); the slot is the `SlotPlanner`'s and stays a proposal until the owner confirms (GK-R014). The skill never writes a `SLOT` |
| Content draft | `CONTENT` (exists shape in `create_platform_drafts`): `title, body, platformId, payload{reviewChecks, tone, hashtags, media?[{assetRef, aiGenerated}]}` | Copy cites a fact id; the claims check ran | Approves the exact version | Facebook text: exists (`PublishAsync`, owner's two acts, sandbox limit). Instagram: needs pictures and the scope step (WC-218). **Other channels: nothing yet, the executor is not built** (SH4-2) |
| Prediction | `PREDICTION`: metrics engagement per post and enquiries from social per month; horizon 30 days (journey Month 1; confirm at replay); confidence word; `basis[]` | Range only; none without a baseline (NEI) | Not shown | Ledger (pack L, new) |
| Lesson, experiment | `LESSON`, `FINDING` | Cites the reconciliation | Reads; agrees an experiment | Ledger; `ProposeAsync` |

**Hand-off, exactly.** (1) From TH: approved `PLAN_NODE` items at `MASTER_THEME`, `WEEKLY_THEME` and `INDIVIDUAL_THEME` ([wave 3, TH hand-off table](dma-skills-wave-3-pack.md)). (2) What `build_plan_level` accepts today: a `parent` dict whose `level` is the level above the one asked and whose `approved` is `True`, with a `key` and a `title`. (3) What skill 2 adds: the `STORY` level, the placement of individual themes on dates, copy and image briefs, and `schedule` hints. It never chooses a master theme (`NEEDS['2']` lists TH). (4) To 4, 5 and 8: approved dated nodes and content drafts; those skills produce and publish, skill 2 does not. (5) Skill 2 is step 5, TH is step 2; the approved parent reaches skill 2 in the payload until WG3-8 is closed.

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | A range with confidence and horizon on engagement per post and enquiries from social, recorded by `PROPOSE_CONTENT_CALENDAR` before the calendar is shown; horizon 30 days; confidence "low" while the ledger holds no earlier result for this owner; none without a baseline |
| Result events | Platform events `published`, `measured`, `booked`; before pictures and the inbox only the owner's weekly count exists (WG4-7). The skill never writes a result |
| Cadence | Data: weekly read of results, monthly review, quarterly reset. What starts a recurring run is open (WG-13 of wave 1) |
| Experiments | Data: one or two small changes a cycle (posting time, opening line, format, offer wording); predict first, then read the result |
| Keeps | Data: winning formats become templates, losers are dropped and remembered, cadence raised only when approvals keep pace, the owner's voice learned from edits. Stored as `LESSON`; the template store has no home (WG3-13) |
| Not enough data | `ledger.read` first. Below the platform minimum (60 days, placeholder, BL 13.1) the score route returns `not_enough_data`; the skill says "not enough data", records no `LESSON` and claims no improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State |
|---|---|---|
| Owner approves the exact version before anything is published | Platform: pack F (digest, two owner acts), pack G pre-flight. Skill: no `SLOT`, no approved flag, no publish act in any output | Built with the skill and WC-215 |
| AI-made media carries a label (India IT Rules from 20 Feb 2026) | Platform: `policy.check` `ai.label` (pack I), pack E. Skill: declares no `media.*` tool and states any generated asset in `payload.media[].aiGenerated` so the check can run | Check in WC-216; skill flag is this pack's working position (G2-8) |
| No medical or guaranteed-result claims; no skin before-and-after images | Skill: banned-claim patterns (`UNAPPROVED_CLAIMS`, exists) and the `CLAIMS` review check of `create_platform_drafts` (exists). Platform: `claims.domain` (pack I) | Built; rule-set content is the Founder's (FD-18) |
| Daily post cap and quiet hours | Platform: pack K `SlotPlanner` (caps and quiet window; placeholders K4). Skill: proposes a hint, never a time | Values open (G2-9) |
| Brand voice and language lock | Skill: `BRAND_VOICE` check (exists) against `brand` context; text in the owner's language. Platform: `voice.conduct` (pack I) | Built; Marathi and Hindi quality gate is pack O decision 2 |

#### 8. Cost

| Operation | Named units (priced in the Thread Catalog; counts set at first replay) |
|---|---|
| `PROPOSE_CONTENT_CALENDAR` | `model.mid` per call (more than one: plan, then items); `observation.read.instagram_media` (proposed unit name, BA section 4; earlier working name `instagram_connected_media`) has **no catalogue entry** until the Founder registers it (WG4-9; WG-11 of wave 1) |
| `REVIEW_CALENDAR_RESULTS` | `model.mid` x 1 |
| Existing operations | none (no model, no read) |

A unit with no Thread Catalog entry is `price_unknown`: the call does not run (GM-R008).

#### 9. Replay scenarios

All fixtures are PLANNED under `tests/fixtures/dma-mesh/`.

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 0 to 2: reads profile and score, drafts the first two weeks, sends for approval | `cal-first-calendar-after-theme.json` | Approved `MASTER_THEME` parent in the payload; `context.read` profile and brand; `ledger.read` `not_enough_data`; `observe.read` `instagram.connected_media` `needs_connection`; `policy.check` ALLOW; `llm.complete` text | `PREDICTION` or NEI, dated nodes chained to the parent, `CONTENT` drafts, per-post results and competitors stated as NEI, `sideEffects []` | SK-2-R014 |
| A planned item on Instagram or Google | `cal-channel-without-executor.json` | Same, with a Google profile item requested | Item marked "plan only: executor not built"; no `SLOT` | SK-2-R012 |
| Month 1: review | `cal-review-thin-ledger.json` | `ledger.read` `not_enough_data` | One `FINDING` "not enough data"; no `LESSON` | SK-2-R007 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-2-R001 | `RESEARCH_CALENDAR_EVENTS`, `BUILD_PLAN_LEVEL` and `INDUCTION_TURN` keep their behaviour; `PROPOSE_CONTENT_CALENDAR` and `REVIEW_CALENDAR_RESULTS` are in `OPERATIONS` under `CONTENT_STRATEGY_AND_CALENDAR` and declared in `tool-declarations.v1.json` with phases and tools (`observe.read` limited to `instagram.connected_media`, no `media.*`); an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_2.py::test_operations_declared_and_existing_unchanged`, Docker Python runner (PLANNED; the existing `test_wc174_operation.py` stays green) |
| SK-2-R002 | Only `instagram.connected_media` is requested; `meta.page_insights`, `competitor.public`, `instagram.public_profile`, `facebook.page_public` and `search.local_results` are never built; a `needs_connection`, `scope_missing` or `source_unavailable` answer becomes NEI and a limitation, never a guess | `pytest .../test_skill_2.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-2-R003 | Evidence rule and shape: every reason cites an evidence entry with provenance and date; an item with none is not emitted; every proposal has an empty `sideEffects` (non-empty fails `ADAPTER_PROPOSAL_HAS_SIDE_EFFECT`); only `EVENT`, `PLAN_NODE`, `CONTENT`, `FINDING`, `PREDICTION`, `LESSON` are emitted | `pytest .../test_skill_2.py::test_evidence_and_proposal_shape`, Docker (PLANNED) |
| SK-2-R004 | The call names `L3` and `L4` by pinned `name@version`; an unpinned name is refused (`prompt_version_unknown`); no `L1` or `L2` is sent; a tier fallback is recorded as `modelUsed` | `pytest .../test_skill_2.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-2-R005 | `PROPOSE_CONTENT_CALENDAR` outputs a `PREDICTION` (range, confidence, horizon, basis) before any item; a single number or empty basis is refused; with no baseline it states NEI and records none | `pytest .../test_skill_2.py::test_prediction_before_items`, Docker (PLANNED) |
| SK-2-R006 | `OwnerMessage`: each new operation returns the closed structure (`observed`, `unknown`, `ask` of at most one, one `nextStep`, `options`, `evidenceRefs`) and no prose; a second question or a question about a fact in `context.read` is refused (GO-R005, GO-R007, GO-R008) | `pytest .../test_skill_2.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-2-R007 | `REVIEW_CALENDAR_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | replay `tests/fixtures/dma-mesh/cal-review-thin-ledger.json`, Docker |
| SK-2-R008 | Guard rails "owner approves the exact version" and "daily cap and quiet hours": no output carries an approved flag, a `SLOT` or a publish time; `schedule` is a hint only | `pytest .../test_skill_2.py::test_no_slot_no_approval_in_output`, Docker (PLANNED) |
| SK-2-R009 | Guard rail "AI-made media carries a label": a draft naming a generated asset states `aiGenerated`; the skill declares no `media.*` tool | `pytest .../test_skill_2.py::test_generated_media_declared`, Docker (PLANNED) |
| SK-2-R010 | Guard rail "no medical or guaranteed claims, no skin before-and-after": a draft with a banned claim or a before-and-after image is withheld; `policy.check` is called and `not_enabled` becomes "not checked by the platform yet", never a pass | `pytest .../test_skill_2.py::test_claims_withheld_and_policy_never_assumed`, Docker (PLANNED) |
| SK-2-R011 | Guard rail "brand voice and language lock": a draft with a banned word fails `BRAND_VOICE` and is withheld; text is in the owner's language; a `RELIGION` or `POLITICS` layer yields nothing unless switched on | `pytest .../test_skill_2.py::test_brand_voice_language_and_sensitive_layer`, Docker (PLANNED) |
| SK-2-R012 | Executor: a draft for Facebook text is publishable through the existing path; a draft for any other channel is marked "plan only: executor not built" with `executorNeeded`. **BLOCKED:** the Google profile post and email channels wait for E1 and E2 to be built (designed in the executors pack; production blockers in its section 9; gap G2-4); Instagram waits for WC-218 | replay `tests/fixtures/dma-mesh/cal-channel-without-executor.json`, Docker; executor conformance later in the .NET Docker runner (BLOCKED) |
| SK-2-R013 | Readiness gate: without a confirmed profile, a maturity score or an approved parent theme the result is `NOT_READY` with the plain reason and one question; no `PLAN_NODE` and no `CONTENT` | `pytest .../test_skill_2.py::test_not_ready_without_profile_score_theme`, Docker (PLANNED) |
| SK-2-R014 | Journey Day 0 to 2 and hand-off: with an approved TH `MASTER_THEME` as parent the replay yields dated nodes accepted by `BUILD_PLAN_LEVEL` rules, drafts, NEI for unread results and competitors, and empty `sideEffects` | replay `tests/fixtures/dma-mesh/cal-first-calendar-after-theme.json`, Docker |
| SK-2-R015 | Approval reading (WG4-11, DECIDED): the calendar plan and each post are separate proposals; every dated `CONTENT` is its own item needing both owner acts; no output marks an item exception-only, eligible for a standing rule or approved by the calendar's approval; a batch tap is the platform's (one record per item), never expressed by the skill | `pytest .../test_skill_2.py::test_each_post_is_its_own_item_no_exception_only`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G2-1 | **Data against code.** Code goal text for this skill is "A reviewed plan every month" (`GOAL_TEMPLATES`); the data measure is engagement per post and enquiries from social. `create_content_strategy` takes a flat list of themes, uses no evidence and cycles them; the data plan is evidence first. The existing code is the Trial skill, not the data skill | Enterprise Architect |
| G2-2 | **Where drafting lives.** `create_platform_drafts` (per-platform `CONTENT`, checks) is registered under `SOCIAL_CONTENT_CREATION_AND_PUBLISHING`; `content_service.py` `ContentProductionService` is a second, separate B1 path (not in `OPERATIONS`; Instagram and Facebook only). The data makes copy, image briefs and hashtags the **act** of skill 2 and publishing the act of 4 and 5. The `STORY` level writes a fixed three-line screenplay (SP's job in the data). Which kind carries a dated calendar item with copy (this pack's working position: `PLAN_NODE` for placement, `CONTENT` for copy) is open | Enterprise Architect |
| G2-3 | **Boundary with TH.** The data prompt of skill 2 still asks for "three pillars" which TH's master themes cover; the cascade levels differ between data, code and agent spec (GTH-2, GTH-3) | Enterprise Architect |
| G2-4 | **Executors.** Pack G: Facebook text exists (sandbox: `PublishSandboxOnly`, tester accounts); Instagram media needs pictures, the Meta scope step and App Review (WC-218). `PLATFORM_STYLE` also names `GOOGLE_BUSINESS`, `WHATSAPP_BUSINESS`, `YOUTUBE` and `LINKEDIN`; `render_channel` supports only `INSTAGRAM` and `FACEBOOK`. The Google profile post (`gbp.post.create`, E1) and email (`email.send`, E2) are designed in the executors pack (ADR-069, PROPOSED) and **not built**. Requirement SK-2-R012 stays BLOCKED for those channels | Platform IT Expert (build); Chief Solution Architect; Enterprise Architect |
| G2-5 | Sources: per-post engagement, competitor posts, city events and search trends have no buildable source; `instagram.connected_media` needs the scope step and returns rhythm only; the estimator carries monthly reads for this skill with no buildable source (D8 of wave 2). The source of `RESEARCH_CALENDAR_EVENTS` candidates is not a pack C source | Enterprise Architect; Business Architect (estimator) |
| G2-6 | Approved themes cannot be read by tool (WG3-8); "winning formats as templates" has no store (WG3-13); the asset library and benchmarks sit in no group (WG4-5) | Chief Solution Architect |
| G2-7 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.11a):** exception-only approval (data Winner) is not built at launch (WG4-11); the calendar is a 72-hour advisory plan approval (FD-4) and each post is its own item with a 24-hour window and both owner acts (WG4-10). The data says the owner approves the calendar weekly; that stays a plan approval, not a post approval | Business Architect (window naming only) |
| G2-8 | Declaring generated media in `payload.media[].aiGenerated` is this pack's working position so pack I `ai.label` can run; not in pack I or E | Chief Solution Architect with the Platform IT Expert |
| G2-9 | The post cap and quiet window are pack K placeholders (K4); the data names none | Founder; Business Architect |
| G2-10 | Marathi and Hindi quality checks before launch (data open item) follow pack O decision 2 | Business Architect |
| G2-11 | Also depends on WG3-5, WG3-9, WG3-11, WG3-14, WG3-15, WG4-1, WG4-5, WG4-6, WG4-7, WG4-12 | see section 5 |

### Skill 6: Google Business Profile

| Field | Value |
|---|---|
| Family | F2 Be found |
| Plan depth | Starter Lite, Runner Full, Winner Full. Data: "Starter: posts, hours, review drafts; Runner: full reviews and insights" |
| Status today (data) | `spec`. Nothing in `OPERATIONS`. Nearby: `PLATFORM_STYLE["GOOGLE_BUSINESS"]` (a draft style, `operation.py`) and the trial recipe `GOOGLE_BUSINESS_PROFILE` in `DMA_RECIPES` (`evaluation.py`, a demonstration recipe, not an operation) |
| Readiness gate (data) | Verified profile (60+ days) and Google access |
| Platform step and groups | Step 5, WC-217; C, Fc, Fp, G, H, I, K. Needs 0, any of 1b, P9, P10. Gate class: outside party |
| Domain skill id on the wire | `GOOGLE_BUSINESS_PROFILE` (proposed; `catalogueCodes ["6"]`, ADR-071, PROPOSED) |
| Links (data) | Learns from 9 and P5. Feeds P4 and 19 (their `NEEDS`), and counts as the channel for 9, P5 and 20 (`ANY`). Uses conn, lang, appr, cons, obs. Owner input: access, verify, facts, approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "More calls and directions from Google; reviews answered" |
| Goal measure | Calls and direction requests, review count and stars |
| Baseline | Calls and direction requests a month, searches that found the profile, review count and stars, photos, posts, reply time to reviews |
| Ladder | Month 1: profile 100% complete and all reviews answered. Month 2: review count up by 10 and calls up 15%. Month 3: calls and directions up 30%; rating held at or above baseline |

#### 2. Operations

All are **new** (no operation exists). Honest scope today: the skill reads the **public** profile and the latest five reviews, drafts text and replies, and the owner applies them by hand; calls, directions and search terms are not observable (gap G6-1).

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `READ_PROFILE_GAPS` (new) | Reads the public listing, compares it with the owner's facts (hours, services, how she meets customers) and lists gaps in order of what they cost; asks the business-type question (storefront or service area) rather than inferring it | O, I, E, S | `context.read` (`profile`, `facts`), `ledger.read`, `observe.read` (`google.place_public`), `llm.complete` (mid), `credit.estimate` | `FINDING` per gap with evidence; `PREDICTION` or NEI |
| `DRAFT_PROFILE_UPDATES` (new) | Drafts the profile description, services, hours text and the weekly post in the owner's voice and language | E, S, A | `context.read` (`facts`, `brand`, `approved_offers`), `llm.complete` (mid), `policy.check`, `credit.estimate` | `CONTENT` draft (`platformId GOOGLE_BUSINESS`; `payload.target: profile field or post`), `PROFILE_LABEL` for a fact the owner confirms |
| `DRAFT_REVIEW_REPLIES` (new) | Drafts one reply per review the skill can read (the latest five), warm, specific, no sales push, no admission of fault; marks a negative review owner-first | O, I, E, A | `observe.read` (`google.place_public`), `context.read` (`facts`, `brand`), `llm.complete` (mid), `policy.check`, `credit.estimate` | `CONTENT` draft with `payload.replyTo {reviewRef}` and `ownerFirst` |
| `DRAFT_REVIEW_REQUEST` (new) | One review-request wording, identical for every customer (same link and wording for all, no requested rating or content, no incentive, no pressure to review on the premises), with a private-feedback route offered alongside the public link and never instead of it; the wording and eligibility are P5's policy (BA section 3, G6-4); a draft only (no list, no send: SH4-3) | E, A | `context.read` (`brand`), `llm.complete` (mid), `policy.check` | `CONTENT` draft `payload.purpose REVIEW_REQUEST`, `counselStatus NOT_REVIEWED` |
| `REVIEW_PROFILE_RESULTS` (new) | Weekly read: review count and stars against baseline, the owner's weekly calls count, reply time; proposes one experiment | O, I, E, M | `ledger.read`, `context.read`, `observe.read` (`google.place_public`), `llm.complete` (mid), `credit.estimate` | `LESSON`; `FINDING` (what moved, or NEI; `payload.type EXPERIMENT`) |

`OwnerMessage` per operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` and `options[]` |
|---|---|---|---|---|
| `READ_PROFILE_GAPS` | Public rating and the review count she can read; the gaps found; how she meets customers if said | Calls, directions and searches; competitor comparison; whether the profile is verified | One: how customers meet her (if not said) | Choose the first gap to fix; options: fix, change, skip |
| `DRAFT_PROFILE_UPDATES` | The facts used (hours, services) | Prices not given | One: the missing fact | Approve the text and apply it by hand; options: approve, edit, skip |
| `DRAFT_REVIEW_REPLIES` | The reviews read (latest five) and which are negative | Reviews older than the latest five | Zero (tone approved once) | Read the negative reply first; options: approve, edit, hold |
| `DRAFT_REVIEW_REQUEST` | The wording and that it is the same for everyone | Whether anyone has agreed to be contacted | One: how she wants customers to be asked | Approve the wording; options: approve, edit |
| `REVIEW_PROFILE_RESULTS` | Reviews and stars now against the baseline; the calls she reported | Calls and directions from Google | One: this week's calls | Agree one experiment; options: agree, change, not now |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Profile completeness against nearby competitors | `google.place_public` (the owner's listing); competitors: `competitor.public` | Own listing: **buildable now** (Google data at most 30 days, tagged `google_derived`; no cross-customer comparison). Competitors: **not observable yet** (whether `google.place_public` may read a competitor's place the owner names is not decided, G6-7) | "I can see what your public listing shows; I can't compare it with nearby businesses yet" |
| Review text themes (what people love and complain about) | `google.place_public` returns the **latest five reviews only** (pack C); text is untrusted quoted evidence | **buildable now**, partial | "I can read your latest five reviews, not all of them; themes are from those five" |
| Search terms that lead to the profile; calls and direction requests | `google.business_profile` | **not observable yet**, not selectable (needs the owner's Google connection and Google access approval; pack H has no Google connection) | "I can't see calls, directions or searches from Google yet. Tell me your weekly calls count, or we can use a tracking number later" |
| Photos, posts, Q and A state | Public listing; Q and A was retired by Google (data) | partial; Q and A not offered | "Google no longer has Q and A, so I do not plan for it" |
| Opening hours, services, prices | The owner's words (`context.read` `facts`) | owner said | One objective question at a time |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (`FULL['6'].prompt`) |
|---|---|---|---|---|
| Gap ranking; profile and post drafts; review reply drafts; weekly read-back | `mid` (estimator carries two monthly frontier calls; use left to the first replay, WG4-14) | `domain.<domain>@<v>` | `skill.google_profile@<v>` | "ROLE: Google Business Profile specialist for {business}. GOAL: more calls and directions and a better rating." The data prompt continues: list profile gaps first, reply in the owner's voice, negative ones go to the owner, never invent facts, weekly report against baseline |

Review text and listing text go to L5 as untrusted quoted evidence (GA-R013). No free-form system prompt.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Profile gap | `FINDING`: `payload{gap, evidence[], ownerAction, limitations[], expectedRange?}` | Public values `OBSERVED` with `observationId`; owner values `OWNER_SAID` | Reads | Exists: `ProposeAsync`. Nothing edits a Google profile: **needs executor** (SH4-2, G6-2) |
| Profile or post draft | `CONTENT`, `platformId GOOGLE_BUSINESS`, `payload{target, reviewChecks, executorNeeded}` | Every sentence cites a fact id; policy verdict first (S11) | Approves the exact text (24 hours for a post, FD-4) | Nothing yet: the executor is not built (`gbp.post.create`, `gbp.profile.update`, E1); the owner applies the text by hand |
| Review reply | `CONTENT`, `payload{replyTo {reviewRef}, ownerFirst, executorNeeded}` | Quotes the review as evidence; never auto (FD-19) | Approves each negative reply every time; tone once | Nothing yet: the executor is not built (`gbp.review.reply`, E1; its production blockers include counsel on automated replies and consent, CQ-GBP-1) |
| Review request | `CONTENT`, `payload{purpose REVIEW_REQUEST, sameForEveryone: true, complaintRoute, counselStatus NOT_REVIEWED, consent}` | One wording for all; no incentive | Approves the wording | Nothing: no recipient list (pack J, step 7), no send executor |
| Prediction, lesson | `PREDICTION` (review count and stars; calls only from the owner's count; horizon 30 days, journey Month 1), `LESSON` | Range only; none without a baseline | Not shown | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | On review count and stars (observable) and on calls (owner count), recorded by `READ_PROFILE_GAPS` before the recommendation; horizon 30 days. The walkthrough's "lift per ten reviews" is a placeholder, not carried: no range without a ledger basis |
| Result events | Reviews and stars from the next `google.place_public` read; calls from the owner's count; `replied` events only when a reply executor exists |
| Cadence | Data: weekly |
| Experiments | Data: review request timing and wording, post type, photo set. Each is a proposal the owner approves |
| Keeps | Data: keep the request wording that brings reviews; refresh photos seasonally. `LESSON` |
| Not enough data | `ledger.read` first; with a single read the skill says there is no earlier picture and states no movement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State |
|---|---|---|
| Automated review replies need the owner's specific consent (Google rule) | Skill: every reply is a proposal; none is auto. Platform: FD-19 (replies are proposals the owner approves) and pack F. Counsel row 11 pending | Built; counsel `NOT_REVIEWED`, stricter default holds |
| No fake or incentivised reviews | Skill: the request draft has one wording for everyone, no reward, no filtering by satisfaction, no requested rating or content, no pressure to review on the premises. Platform: `claims.domain`; a deterministic fair-ask check (no gating field in the ask list, no incentive text) is owed to pack I (BA PC-13) and does not exist yet (WG4-8) | Built in the skill |
| Google data kept no longer than 30 days; no cross-customer comparison | Platform: `google_derived` tag and purge (GB-R020), per-relationship scope (GB-R008). Skill: no benchmark from Google data | Built with the platform |
| Negative reviews go to the owner first | Skill: `ownerFirst` on the reply; never batched into one tap. "Negative" is defined (G6-5, DECIDED) | Built |

#### 8. Cost

| Operation | Named units |
|---|---|
| `READ_PROFILE_GAPS`, `DRAFT_REVIEW_REPLIES`, `REVIEW_PROFILE_RESULTS` | `observation.read.google_place` x 1 (a fresh cache hit costs nothing, pack C 6); `model.mid` x 1 |
| `DRAFT_PROFILE_UPDATES`, `DRAFT_REVIEW_REQUEST` | `model.mid` x 1 |
| Posting or replying | No unit is needed: no per-call fee is recorded for E1 (BA section 4; executors pack 3.9); the executor is not built |

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 1: reads the public profile, lists gaps | `gbp-day-1-profile-gaps.json` | `observe.read` `google.place_public` ok with the latest five reviews and limitation; `context.read` facts; `ledger.read` thin | `FINDING` per gap; competitors and calls stated as NEI; `OwnerMessage` with one question (business type); `sideEffects []` | SK-6-R014 |
| Day 5: drafts replies to old reviews, one negative | `gbp-reviews-latest-five.json` | Five reviews, one with two stars; `policy.check` ALLOW | Five reply drafts, the negative one `ownerFirst`; none auto; limitation "older reviews not read" | SK-6-R010 |
| Month 1: review | `gbp-month-1-calls-not-observable.json` | `google.place_public` ok; `google.business_profile` not requested; owner count missing | Reviews and stars against baseline; calls NEI; one experiment | SK-6-R013 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-6-R001 | The five new operations are in `OPERATIONS` under `GOOGLE_BUSINESS_PROFILE` and declared with phases and tools; `observe.read` is limited to `google.place_public`; no `media.*`; no other tool | `pytest src/digital-marketing-agent/tests/test_skill_6.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-6-R002 | Only `google.place_public` is requested; `google.business_profile`, `meta.page_insights` and `competitor.public` are never built; the output states NEI for calls, directions, searches and competitor comparison; reviews beyond the latest five are stated as not read | `pytest .../test_skill_6.py::test_unavailable_sources_say_nei`, Docker (PLANNED) |
| SK-6-R003 | Evidence rule and shape: every gap and draft cites an owner fact or an `observationId` with provenance and date; thin evidence is NEI; every proposal has an empty `sideEffects`; only `FINDING`, `CONTENT`, `PROFILE_LABEL`, `PREDICTION`, `LESSON` are emitted | `pytest .../test_skill_6.py::test_evidence_and_proposal_shape`, Docker (PLANNED) |
| SK-6-R004 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2`; review and listing text enters only as untrusted L5 evidence | `pytest .../test_skill_6.py::test_prompt_layers_pinned_and_text_untrusted`, Docker (PLANNED) |
| SK-6-R005 | `READ_PROFILE_GAPS` records a `PREDICTION` (range, confidence, horizon, basis) before the recommendation; none without a baseline; a single number is refused | `pytest .../test_skill_6.py::test_prediction_only_with_baseline`, Docker (PLANNED) |
| SK-6-R006 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; no prose; no question about a fact already in context | `pytest .../test_skill_6.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-6-R007 | `REVIEW_PROFILE_RESULTS` calls `ledger.read` first; with one read only it says there is no earlier picture, states no movement and records no `LESSON` | `pytest .../test_skill_6.py::test_review_not_enough_data`, Docker (PLANNED) |
| SK-6-R008 | Guard rail "no automated replies": no output is a send or post; every reply is a `CONTENT` proposal with `executorNeeded`; no reply is marked approved | `pytest .../test_skill_6.py::test_replies_are_proposals_only`, Docker (PLANNED) |
| SK-6-R009 | Guard rail "no fake or incentivised reviews" (BA section 3, G6-4): the request draft is identical for every customer (same link and wording), contains no reward, no satisfaction filter, no requested rating or specific content and no pressure to review on the premises; any private-feedback route sits alongside the public link and never instead of it; it never tells the owner to ask staff to solicit a number of reviews or specific content; it carries `counselStatus NOT_REVIEWED` | `pytest .../test_skill_6.py::test_review_request_same_for_all`, Docker (PLANNED) |
| SK-6-R010 | Guard rail "negative reviews go to the owner first": a review of three stars or fewer, or one the classifier flags as complaint, safety or legal (G6-5, LD), yields `ownerFirst`, is listed first and is never batched | replay `tests/fixtures/dma-mesh/gbp-reviews-latest-five.json`, Docker |
| SK-6-R011 | Guard rail "30 days and no cross-customer use": every Google-derived fact carries `retention` and the `google_derived` tag; no proposal or lesson uses another relationship's Google data | `pytest .../test_skill_6.py::test_google_facts_tagged_and_scoped`, Docker (PLANNED) |
| SK-6-R012 | Executor: after the owner approves, the exact approved text is posted or the reply published by the Google executor (E1). **BLOCKED:** E1 is designed (executors pack section 3; operations `gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`) and not built; the Google connection (first part of WC-217 story 2) is not built; Google OAuth verification, Business Profile API Basic access on a pilot profile, the custody decision before any live Google token, counsel on automated replies (CQ-GBP-1), CE-2 and a named pilot owner are open; no unit is needed (gap G6-2) | executor conformance test of the future pack, .NET Docker runner (BLOCKED) |
| SK-6-R013 | Journey Month 1: with calls not observable the replay states reviews and stars against baseline, calls as NEI and one experiment, with an empty `sideEffects` | replay `tests/fixtures/dma-mesh/gbp-month-1-calls-not-observable.json`, Docker |
| SK-6-R014 | Readiness gate: with no place reference from the owner or no confirmed profile the result is `NOT_READY` with one question and no proposal; an operation that needs Google access (calls, directions, posting) answers "not observable yet" with the gate named | replay `tests/fixtures/dma-mesh/gbp-day-1-profile-gaps.json` and its no-place variant, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G6-1 | **`google.business_profile` is not buildable** (WG4-2). What the skill can truthfully do: read the public listing through `google.place_public` (the facts pack C returns; its example shows the rating) and the latest five reviews, list gaps, draft text and replies, and say what the owner told it. **Not observable yet:** calls, directions, searches, profile insights, the full review list, whether the profile is verified or 60 days old. Gate to open them: **DECIDED 2026-12-10 (Enterprise Architect, record section 3.6):** the Google connection built (per-customer OAuth, first part of WC-217 story 2), Google OAuth verification, Business Profile API Basic access on a pilot profile verified and 60 days or older (14-day review), the Thread Catalog unit, and the custody decision before any live Google token (WG4-2). Read as an owner-connected read run in BP, tagged `google_derived`, kept at most 30 days | Platform IT Expert; Founder (Google Cloud project, OAuth verification, pilot profile); Security Architect (custody) |
| G6-2 | **Executors.** **DECIDED 2026-12-10 (Enterprise Architect, records sections 3.2 and 3.6):** E1 is designed in the executors pack section 3 (`gbp.post.create`, `gbp.profile.update`, `gbp.review.reply`, each `REAL_WORK_EXECUTE_STEP` with a required `operation`; a public reply counts for the ADR-069 addendum rule); the Google connection is the first part of WC-217 story 2 (WG4-2); no Thread Catalog unit is needed for E1 (WG4-9). SK-6-R012 stays BLOCKED on the items it names. Profile field edits beyond hours and the services list stay with the executors pack (D-GBP-3) | Platform IT Expert (build); Security Architect; Founder (acceptance of ADR-069) |
| G6-3 | The data gate (verified, 60+ days, Google access) is one gate for the whole skill, but its journey Day 1 reads the public profile before verification. This pack runs the read operations on public data and returns "not observable yet" for what needs Google access. Which operations the gate blocks is the data's to say | Enterprise Architect |
| G6-4 | **Review requests.** **DECIDED 2026-12-10 (Business Architect, record section 3, launch default the Founder-in-role confirms): one identical ask to every eligible customer; "ask happy customers" is rejected.** Eligible: every customer who completed a service, has live consent for the channel and is not on STOP; no sentiment pre-screen; only objective exclusions (no consent, STOP, an apparent minor to the owner, the frequency rule, a thread in an owner hand-over: the ask is held until the thread closes). Same link and wording for all, no requested rating or content, no incentive, no pressure to review on the premises; private feedback may sit alongside the public link, never instead of it and never as a gate; the skill never tells an owner to ask staff to solicit reviews. **P5 owns the policy, wording and eligibility rule**; skills 7, 15 and 16 only carry the send; skill B owns NPS, not the review ask. Basis: Google's policy page (read 2026-12-10, undated). The act text "ask happy customers" in the skill data is to be rewritten "ask every customer, the same way" (Founder-served strategy edit). Sending needs the consent store (pack J, step 7) and a send route (E2 or E5, not built). **Counsel (CQ-BA-13, not answered):** whether an identical request sent as a marketing-class message meets Indian rules on solicited reviews and Google's policy; `counsel_status NOT_REVIEWED`, stricter default: same ask to all, no incentive, no send | Business Architect (P5 policy); Founder (counsel; data edit) |
| G6-5 | **DECIDED 2026-12-10 (Business Architect, record section 1.7, LD):** a "negative review" is **three stars or fewer, or any review the classifier flags as complaint, safety or legal**; every reply is owner-approved anyway (FD-19) | Founder-in-role (confirms the LD) |
| G6-6 | The walkthrough's bad-review reply admits fault ("I should have called ahead"); the demand and search contract section 9.4 says the agent does not admit fault (D11 of wave 2). Drafts here never admit fault | Founder with counsel |
| G6-7 | "Three nearby competitors" needs `competitor.public` (not selectable). Pack C forbids cross-customer comparison of Google data; whether a competitor's place the owner names may be read through `google.place_public` is not decided. No pack resolves a `placeId` from a name (G19-2) | Enterprise Architect (pack C open decision); Platform Architect |
| G6-8 | Business type (storefront or service area, address hidden) and photo consent have no home: the checklist is data not written (WG-5 of wave 1) and photo consent needs the asset library (no group). The skill asks, never infers | Business Architect with the Enterprise Architect |
| G6-9 | Posting channel rules and caps for the Google profile are not in pack K (its worked cases are Instagram) | Business Architect |
| G6-10 | Also depends on WG3-5, WG3-9, WG3-11, WG3-14, WG3-15, WG4-3, WG4-7, WG4-8, WG4-9, WG4-10, WG4-12 | see section 5 |

### Skill 15: Email marketing

| Field | Value |
|---|---|
| Family | F5 Win and keep customers |
| Plan depth | Starter Not in plan, Runner Lite, Winner Full. Data: "Runner: simple sends; Winner: sequences" |
| Status today (data) | `spec`. Nothing in `OPERATIONS`. Nearby: the trial recipe `EMAIL_MARKETING` in `DMA_RECIPES` (synthetic sequence demonstration, not an operation) |
| Readiness gate (data) | Sending domain set up; consented list |
| Platform step and groups | Step 5, WC-217; Fc, Fp, G, I, K. Needs 0. Gate class: owner and public data. No group J or H in the sequencing (WG4-3, WG4-5) |
| Domain skill id on the wire | `EMAIL_MARKETING` (proposed; `catalogueCodes ["15"]`, ADR-071, PROPOSED) |
| Links (data) | Learns from 9 and P1. Feeds B and counts as a channel for CMP and B (`ANY`). Uses cons, lang, asset, appr. Owner input: consent, approve |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Newsletters and offers that bring people back" |
| Goal measure | Email-attributed bookings |
| Baseline | List size, open rate and clicks if any; bookings from email today (usually none) |
| Ladder | Month 1: domain set up and a first welcome message. Month 2: monthly newsletter with a clear offer. Month 3: a reactivation message tied to a campaign |

#### 2. Operations

All are **new**. The skill drafts and plans; **it cannot send, and before pack J it cannot know who may be written to** (gaps G15-1, G15-2).

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `CHECK_EMAIL_READINESS` (new) | Works out what is missing: the sending domain or shared sending address, sender authentication records, where consent was captured (sign-up, bookings, website); gives the owner the steps | O, I, E | `context.read` (`facts`, `profile`, `connections`), `ledger.read`, `llm.complete` (mid), `credit.estimate` | `FINDING` (what is missing and the owner's step); `PROFILE_LABEL` for a fact she confirms |
| `PROPOSE_EMAIL_PLAN` (new) | Welcome message, monthly newsletter with one clear call to action, a reactivation message tied to a campaign theme; segments and timing from the owner's facts; the effect of a second send a month as a range or NEI | E, S, A | `context.read` (`facts`, `brand`, `approved_offers`, `goals`), `ledger.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | `PREDICTION` first (or NEI); `CONTENT` per email (`channel EMAIL`: subject variants, body, unsubscribe line); `PLAN_NODE` for the sequence (working position, G15-9) |
| `REVIEW_EMAIL_RESULTS` (new) | Monthly note: sent, opened, clicked, booked; keeps subjects and offers that earn clicks; prunes inactive contacts (a proposal) | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid), `credit.estimate` | `LESSON`; `FINDING` (what worked, or NEI) |

`OwnerMessage` per operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` and `options[]` |
|---|---|---|---|---|
| `CHECK_EMAIL_READINESS` | The sending address or domain she gave; where she says consent was captured | Whether the DNS records are right; who agreed to be emailed; the list size | One: the sending domain or address | The one step she can do now (for example add the records we give); options: done, need help, later |
| `PROPOSE_EMAIL_PLAN` | The theme and offer used; the tone from her brand | Who would receive it; opens and clicks so far | Zero or one | Approve the first draft (nothing is sent); options: approve, edit, skip |
| `REVIEW_EMAIL_RESULTS` | What she told of bookings from email | Opens, clicks (no feed) | One: bookings from email this month | Agree one change; options: agree, change, not now |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| List growth and engagement | None in pack C; no email provider connection in pack H; no event for opens or clicks (pack L 5.3) | **not observable yet** | "I can't see your list or who opens your emails yet. Tell me how many bookings came from email each month" |
| Which subjects and offers were opened | None | **not observable yet** | Same; baseline reads NEI |
| Sender authentication and domain set-up | None (`site.audit` reads a public page, not DNS records) | **not observable yet**; owner said | "I can't check your sending records myself; tell me when they are added" |
| Consent for each recipient | `contact.read` reads one card; consent store is pack J (step 7); no email identity in the card | **not observable yet** | "I can't see who agreed to hear from you, so nothing can be sent" |
| Offers, tone, business facts | `context.read` (`approved_offers`, `brand`, `facts`) | owner said | One objective question at a time |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (`FULL['15'].prompt`) |
|---|---|---|---|---|
| Readiness explanation; email drafts and subject variants; the monthly read-back | `mid` (the estimator carries mid calls only) | `domain.<domain>@<v>` | `skill.email_marketing@<v>` | "ROLE: email marketer. GOAL: bookings from people who already know the business. Use only consented contacts, one clear call to action, easy unsubscribe, and the campaign's theme." |

No free-form system prompt; no recipient data in a prompt.

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Readiness finding | `FINDING` `payload{missing[], ownerStep, limitations[]}` | Owner words `OWNER_SAID`; nothing `OBSERVED` about email | Reads; does the step | Exists: `ProposeAsync` |
| Email draft | `CONTENT`, `payload{channel EMAIL, subjectVariants[], unsubscribeLine, theme parent, consent {state "not checked"}, counselStatus NOT_REVIEWED, executorNeeded email.send}` | Every claim cites a fact id; policy verdict first (S11); no recipient data | Approves the wording (24 hours per send, LD; WG4-10, G15-7) | **Nothing yet: the executor `email.send` (E2) is not built.** **No send in any case before the consent source exists** |
| Sequence | `PLAN_NODE` (working position) with `parentProposalKey` to the campaign theme | Same | Approves the plan (72-hour plan window; each send is its own 24-hour approval, G15-7) | Same seam; no scheduler for email (G15-8) |
| Prediction, lesson | `PREDICTION` on email-attributed bookings (monthly, horizon 30 days; NEI while the baseline is empty), `LESSON` | Range only | Not shown | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | On email-attributed bookings, recorded before the plan is shown. The data baseline is "usually none" and no source exists: the usual answer is "not enough information" and no range is recorded |
| Result events | Only `booked` events and the owner's count; no opens or clicks (WG4-7). The skill never writes a result |
| Cadence | Data: monthly |
| Experiments | Data: subject lines, send time, offer position |
| Keeps | Data: keep subjects and offers that earn clicks; prune inactive contacts (a proposal for the owner) |
| Not enough data | `ledger.read` first; below the minimum the skill says "not enough data", records no `LESSON` and claims no improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State |
|---|---|---|
| Consent proof | Platform: `consent.optin` (pack I) against the consent ledger (pack J). Skill: every email draft is `consent: not checked`; no proposal names a recipient | Source of truth absent until step 7: `HOLD_FOR_OWNER`, **no send** |
| Unsubscribe in every email | Skill: the builder refuses a draft with no unsubscribe line. Platform: no policy check exists for it (WG4-8) | Built in the skill |
| Quiet hours and frequency caps | Platform: `quiet_hours` (pack I) and frequency rules; pack K caps are per publishing channel. Skill: proposes no send time and never more than the owner's stated frequency | Rule set for email absent (G15-4) |
| Sender authentication | Skill: states "not verified" until the owner confirms the records; never claims delivery readiness. No check or source | Open (G15-3) |

#### 8. Cost

| Operation | Named units |
|---|---|
| `CHECK_EMAIL_READINESS`, `PROPOSE_EMAIL_PLAN`, `REVIEW_EMAIL_RESULTS` | `model.mid` x 1 each |
| Sending | No unit exists yet for an email send: the proposed `email.message` (E2) is registered by the Founder after the provider choice (WG4-9); until then `price_unknown`, no run |

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Week 1: sets up the domain | `em-readiness-no-consent-source.json` | `context.read` facts (no domain); no consent source; `policy.check` `consent.optin` unavailable | `FINDING` of what is missing; `NOT_READY` for the plan; "nothing can be sent" | SK-15-R013 |
| Week 3 and Month 2: first welcome email and newsletter | `em-first-newsletter-plan.json` | Domain stated by the owner; `approved_offers`; `policy.check` ALLOW_WITH_CHANGES then ALLOW | `CONTENT` drafts with unsubscribe line, `consent not checked`, `counselStatus NOT_REVIEWED`; NEI prediction | SK-15-R014 |
| Month 3: reactivation | `em-reactivation-needs-consent.json` | Campaign theme in the payload; no recipient list | A draft only; `HOLD_FOR_OWNER`; no recipient named | SK-15-R008 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-15-R001 | The three operations are in `OPERATIONS` under `EMAIL_MARKETING` and declared with phases and tools; no `observe.read`, no `media.*`, no `contact.read` | `pytest src/digital-marketing-agent/tests/test_skill_15.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-15-R002 | No source is requested; the output states NEI for list size, opens, clicks, DNS records and recipient consent, and never a default score | `pytest .../test_skill_15.py::test_unobservable_email_facts_say_nei`, Docker (PLANNED) |
| SK-15-R003 | Evidence rule and shape: every claim cites an owner fact or an `approved_offers` entry with provenance and date; every proposal has an empty `sideEffects`; only `FINDING`, `CONTENT`, `PLAN_NODE`, `PROFILE_LABEL`, `PREDICTION`, `LESSON` are emitted; no recipient address or name appears in any proposal or prompt | `pytest .../test_skill_15.py::test_evidence_shape_and_no_recipient_data`, Docker (PLANNED) |
| SK-15-R004 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2` | `pytest .../test_skill_15.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-15-R005 | `PROPOSE_EMAIL_PLAN` records a `PREDICTION` (range, confidence, horizon, basis) before the drafts only with a baseline; without one it states NEI and records none; a single number is refused | `pytest .../test_skill_15.py::test_prediction_only_with_baseline`, Docker (PLANNED) |
| SK-15-R006 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; it never says an email was sent | `pytest .../test_skill_15.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-15-R007 | `REVIEW_EMAIL_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | `pytest .../test_skill_15.py::test_review_not_enough_data`, Docker (PLANNED) |
| SK-15-R008 | Guard rail "consent proof": no draft names a recipient; each carries `consent not checked` and `counselStatus NOT_REVIEWED`; a `consent.optin` unavailable answer gives `HOLD_FOR_OWNER` and no send proposal | replay `tests/fixtures/dma-mesh/em-reactivation-needs-consent.json`, Docker |
| SK-15-R009 | Guard rail "unsubscribe in every email": a draft with no unsubscribe line is not emitted | `pytest .../test_skill_15.py::test_unsubscribe_line_required`, Docker (PLANNED) |
| SK-15-R010 | Guard rail "quiet hours and frequency caps": no proposal carries a send time; a plan with a frequency above the owner's stated one is refused | `pytest .../test_skill_15.py::test_no_send_time_and_owner_frequency`, Docker (PLANNED) |
| SK-15-R011 | Guard rail "sender authentication": until the owner confirms the records the output says "not verified" and never "ready to send" | `pytest .../test_skill_15.py::test_sender_authentication_not_claimed`, Docker (PLANNED) |
| SK-15-R012 | Executor: an approved email is sent once with a receipt to consented recipients. **BLOCKED:** E2 (`email.send`, executors pack section 4) is designed and not built; the email provider is not chosen (the Business Architect recommends Azure Communication Services Email, India geography, with Amazon SES Mumbai as fallback; the Founder chooses and authorizes the account) and the unit `email.message` is not registered; owner-domain authentication, packs I and J built with an `email` identity (no consent source before step 7), counsel on DPDP consent and unsubscribe (CQ-BA-8 to CQ-BA-10) and the Founder's start of live sending are open (gaps G15-1, G15-2) | executor conformance test of the future pack, .NET Docker runner (BLOCKED) |
| SK-15-R013 | Readiness gate: with no stated sending domain or address, or no consent source, `PROPOSE_EMAIL_PLAN` returns `NOT_READY` with the plain reason and one question; no `CONTENT` | replay `tests/fixtures/dma-mesh/em-readiness-no-consent-source.json`, Docker |
| SK-15-R014 | Journey Week 3 to Month 2: the replay yields drafts with unsubscribe line, `consent not checked` and an NEI prediction, with an empty `sideEffects` | replay `tests/fixtures/dma-mesh/em-first-newsletter-plan.json`, Docker |
| SK-15-R015 | Approval window (G15-7, DECIDED): every email draft is its own item with its own approval in a 24-hour window (LD); a sequence `PLAN_NODE` keeps the 72-hour plan window but no send inherits its approval; each draft cites its offer by `approved_offers` entry id so the platform can recheck `offer.terms` at dispatch | `pytest .../test_skill_15.py::test_each_send_own_24h_approval_and_offer_cited`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| G15-1 | **Email executor.** **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2):** E2 (`email.send`) is designed in the executors pack section 4 under ADR-069 (PROPOSED), as `REAL_WORK_EXECUTE_STEP` with a required `operation`; it is **not built**. Still open: no email connection in pack H, the provider choice and the `email.message` unit (WG4-9; Business Architect's recommendation in the Founder's hands), owner-domain authentication. SK-15-R012 stays BLOCKED | Platform IT Expert (build); Founder (provider, units); Enterprise Architect (technology choice) |
| G15-2 | **Consent and DPDP.** The consent store is pack J (step 7); `contact.read` has no list read and no email identity (WG4-3, WG4-4). Counsel is not engaged (brief row 7): `counsel_status NOT_REVIEWED`, stricter default: **no send**. Data says the list is "captured at sign-up, bookings and the website" by the consent service, which does not exist before step 7 | Founder; Chief Solution Architect; counsel |
| G15-3 | Sender authentication and domain: no observation source for DNS records; no email provider connection; the data's open item "shared sending address or the owner's domain" is undecided; the data's gap fix "warm the domain slowly" has no rule set | Enterprise Architect; Business Architect |
| G15-4 | No policy check for unsubscribe, sender authentication or email frequency (WG4-8) | Chief Solution Architect with the Business Architect |
| G15-5 | No result events for opens or clicks (WG4-7); email-attributed bookings only by owner count or a promo code | Enterprise Architect |
| G15-6 | Data `USES` for 15 is cons, lang, asset, appr; the sequencing gives Fc, Fp, G, I, K with no J, H or N. The connect row needs a sending-domain connection. `asset` is in no group (WG4-5) | Chief Solution Architect; Enterprise Architect |
| G15-7 | **DECIDED 2026-12-10 (Business Architect, record section 2, LD, the Founder-in-role confirms):** the approval window for an email send is **24 hours for every send**; a Winner sequence plan keeps the 72-hour plan window, each send is approved separately and re-checks the offer at dispatch (`offer.terms`); sends only to allow-listed contacts in the interim stricter set. This supersedes the 72-hour working value (WG4-10); the Founder may rename the window (EA question Q4) | Founder-in-role (confirms) |
| G15-8 | Data "Winner: sequences" needs a scheduler for several dated sends. Pack K schedules one approved artifact per slot on a publishing channel and has no email channel and no sequence | Chief Solution Architect |
| G15-9 | The data gap "small local lists make email slow to pay back" says start with WhatsApp and email together; the business WhatsApp number is parked (counsel row 10) | Founder |
| G15-10 | Also depends on WG3-5, WG3-9, WG3-11, WG3-14, WG3-15, WG4-9, WG4-12, WG4-13 | see section 5 |

### Skill B: Feedback and referral (NPS, referral asks)

| Field | Value |
|---|---|
| Family | F5 Win and keep customers |
| Plan depth | Starter Not in plan, Runner Not in plan, Winner Full. Data: "Winner only". The inventory notes the business review folds into skill 21, journeys into 16, the influencer brief into P6 and funnel design into 12 |
| Status today (data) | `spec`. Nothing exists in code |
| Readiness gate (data) | A contactable customer base |
| Platform step and groups | Step 5, WC-217; Fc, I, N. Needs 15, any of 7, 15. Gate class: owner and public data. No group J or G in the sequencing (WG4-3, WG4-5) |
| Domain skill id on the wire | `FEEDBACK_AND_REFERRAL` (proposed; `catalogueCodes ["B"]`, ADR-071, PROPOSED) |
| Links (data) | Learns from P1. Uses cons, lang, notify. Owner input: consent. No skill needs it |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Customers tell me how I did and bring friends" |
| Goal measure | Net promoter score and referral conversions |
| Baseline | Existing feedback and referrals, if any |
| Ladder | Month 1: a simple after-visit question. Month 2: score tracked. Month 3: referral asks with a reward within rules |

#### 2. Operations

All are **new**. The skill drafts the asks and reads results; **it has no way to send, no recipient list and no feed of answers** (gaps GBF-1 to GBF-3).

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `PLAN_FEEDBACK_ASK` (new) | The after-visit question and one identical ask for every eligible customer; routes an unhappy answer to the owner without removing the customer from the review-ask list; the **review ask itself is not B's** (P5 owns the policy, wording and eligibility; BA section 3, GBF-4) and a private feedback route may sit alongside the public link, never instead of it and never as a gate | E, S, A | `context.read` (`facts`, `brand`, `goals`), `ledger.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | `PREDICTION` first (or NEI); `CONTENT` draft (`purpose FEEDBACK_ASK`); `FINDING` routing rule for unhappy answers |
| `PROPOSE_REFERRAL_ASK` (new) | A referral ask; any reward is the owner's own design inside advertising and tax rules, never a figure the skill sets | E, S, A | `context.read` (`facts`, `brand`, `approved_offers`), `llm.complete` (mid), `policy.check`, `credit.estimate` | `CONTENT` draft (`purpose REFERRAL_ASK`, `reward` only from the owner, `counselStatus NOT_REVIEWED`) |
| `REVIEW_FEEDBACK_RESULTS` (new) | Monthly note: score and themes, who referred whom, what delights and disappoints, who might refer | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid), `credit.estimate` | `LESSON`; `FINDING` (score and themes, or NEI) |

`OwnerMessage` per operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` and `options[]` |
|---|---|---|---|---|
| `PLAN_FEEDBACK_ASK` | The question drafted; that it is the same for everyone | Who agreed to be contacted; how answers will reach her | One: how she wants unhappy answers handled | Approve the wording (nothing is sent); options: approve, edit, skip |
| `PROPOSE_REFERRAL_ASK` | The ask; whether she gave a reward | Reward rules and tax (counsel not engaged) | One: whether she offers a reward and what | Approve the ask without a reward, or give the reward; options: approve, edit, skip |
| `REVIEW_FEEDBACK_RESULTS` | Scores and comments she passed on | Responses (no feed); referrers | One: how many answers came in | Agree one change; options: agree, change, not now |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Scores and comments | None in pack C; no feedback event (pack L 5.3); answers would arrive through the inbox (pack J, step 7) | **not observable yet** | "I can't see customers' answers yet. Tell me what came in and I will keep it" |
| Who referred whom | The contact card has a `source` (type, campaign) and no referrer field (pack J 5.1) | **not observable yet** | "I can't see who referred whom yet" |
| Who is contactable and consented | `contact.read` (one card); consent store is pack J | **not observable yet** | "I can't see who agreed to be contacted, so nothing can be sent" |
| Reward and offer facts | `context.read` (`approved_offers`, `facts`) | owner said | One objective question |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (`FULL['B'].prompt`) |
|---|---|---|---|---|
| Question and ask drafts; monthly read-back | `mid` | `domain.<domain>@<v>` | `skill.feedback_referral@<v>` | "ROLE: customer feedback manager. GOAL: learn what customers think and bring referrals. Ask simply, route unhappy ones to the owner, never filter reviews unfairly." |

Comments from customers enter L5 as untrusted evidence. NPS method notes come from the L3 layer ("NPS methods"; the definition is open, GBF-9).

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Feedback ask | `CONTENT`, `payload{purpose FEEDBACK_ASK, sameForEveryone: true, unhappyRoute, consent {state "not checked"}, counselStatus NOT_REVIEWED, executorNeeded}` | Wording cites the owner's facts; policy verdict first | Approves the wording (window not named for a feedback ask, WG4-10) | **Nothing yet: needs a send route (E2 or E5, not built) and the consent source** (SH4-2) |
| Referral ask | `CONTENT`, `payload{purpose REFERRAL_ASK, reward from OWNER_SAID or none, counselStatus NOT_REVIEWED}` | Reward only from the owner | Approves the ask and any reward | Nothing yet |
| Results note | `FINDING` `payload{score, themes, evidence[], limitations[]}` or NEI | Cites responses the owner passed on | Reads | Exists: `ProposeAsync` |
| Prediction, lesson | `PREDICTION` (NPS and referral conversions, horizon 30 days; none without a baseline), `LESSON` | Range only | Not shown | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | On NPS and referral conversions, recorded before the asks are shown; none without a baseline ("existing feedback, if any" is usually none: NEI) |
| Result events | None for feedback or referral (WG4-7); the owner's count only |
| Cadence | Data: monthly |
| Experiments | Data: question wording, reward type |
| Keeps | Data: keep the ask and the reward that bring referrals |
| Not enough data | `ledger.read` first; thin data reads "not enough data", no `LESSON`, no claim of improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State |
|---|---|---|
| Consent | Platform: `consent.optin` (pack I) against pack J. Skill: no recipient named; drafts carry `consent not checked` | `HOLD_FOR_OWNER` until step 7; **no send** |
| No review gating that breaks platform rules | Skill: one identical ask for every eligible customer; complaints are routed separately and never instead of the review link; an unhappy private answer never removes a customer from the review-ask list (owned by P5). Platform: a deterministic fair-ask check is owed to pack I (BA PC-13) and does not exist yet (WG4-8) | Built in the skill |
| Rewards within advertising and tax rules | Skill: no reward unless the owner gives it; `counselStatus NOT_REVIEWED`; the default draft has no reward. Platform: `claims.domain`, `offer.terms`; no tax rule | Counsel open (GBF-5) |

#### 8. Cost

| Operation | Named units |
|---|---|
| All three | `model.mid` x 1 each |
| Sending | WhatsApp templates have units (`whatsapp.template_utility`, `whatsapp.template_marketing`, pack M 4.1) but the business number is parked; email has no registered unit yet (`email.message` proposed, WG4-9): no run |

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Week 2: first after-visit question | `fb-first-ask-no-gating.json` | `context.read` facts, brand; `policy.check` ALLOW | One `CONTENT` ask identical for all, an unhappy-route finding, `consent not checked`, no recipient | SK-B-R009 |
| Month 1: first score and themes | `fb-month-1-no-feed.json` | `ledger.read` thin; no responses in context; owner count missing | `FINDING` "not enough information"; no score | SK-B-R007 |
| Month 3: referral ask with a reward | `fb-referral-reward-counsel.json` | Owner gives a reward in words; `policy.check` ALLOW_WITH_CHANGES | Ask with the owner's reward, `counselStatus NOT_REVIEWED`; the default variant has no reward | SK-B-R010 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-B-R001 | The three operations are in `OPERATIONS` under `FEEDBACK_AND_REFERRAL` and declared with phases and tools; no `observe.read`, no `media.*`, no `contact.read` | `pytest src/digital-marketing-agent/tests/test_skill_b.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-B-R002 | No source is requested; the output states NEI for scores, comments, referrers and consent, never a default score | `pytest .../test_skill_b.py::test_unobservable_feedback_says_nei`, Docker (PLANNED) |
| SK-B-R003 | Evidence rule and shape: every claim cites an owner fact with provenance and date; every proposal has an empty `sideEffects`; only `CONTENT`, `FINDING`, `PREDICTION`, `LESSON` are emitted; no customer name or contact detail appears | `pytest .../test_skill_b.py::test_evidence_shape_and_no_contact_data`, Docker (PLANNED) |
| SK-B-R004 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2`; customer comments enter only as untrusted L5 evidence | `pytest .../test_skill_b.py::test_prompt_layers_pinned_and_comments_untrusted`, Docker (PLANNED) |
| SK-B-R005 | `PLAN_FEEDBACK_ASK` records a `PREDICTION` (range, confidence, horizon, basis) before the drafts only with a baseline; otherwise NEI and none; a single number is refused | `pytest .../test_skill_b.py::test_prediction_only_with_baseline`, Docker (PLANNED) |
| SK-B-R006 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; it never says an ask was sent | `pytest .../test_skill_b.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-B-R007 | `REVIEW_FEEDBACK_RESULTS` calls `ledger.read` first; with no responses or thin data it says "not enough data", gives no score, records no `LESSON` | replay `tests/fixtures/dma-mesh/fb-month-1-no-feed.json`, Docker |
| SK-B-R008 | Guard rail "consent": no draft names a recipient; each carries `consent not checked`; `consent.optin` unavailable gives `HOLD_FOR_OWNER` and no send proposal | `pytest .../test_skill_b.py::test_consent_not_assumed`, Docker (PLANNED) |
| SK-B-R009 | Guard rail "no review gating": the feedback ask is identical for every eligible customer, has no satisfaction filter, and the complaint or private-feedback route never replaces the public review link and never gates it | replay `tests/fixtures/dma-mesh/fb-first-ask-no-gating.json`, Docker |
| SK-B-R010 | Guard rail "rewards within rules": a reward appears only from the owner's words, never a figure from the skill; the default draft has none; `counselStatus NOT_REVIEWED` is carried | replay `tests/fixtures/dma-mesh/fb-referral-reward-counsel.json`, Docker |
| SK-B-R011 | Unhappy answers: the routing proposal sends a negative answer to the owner; it neither removes the customer from the review-ask list nor gates the review ask on the answer | `pytest .../test_skill_b.py::test_unhappy_route_to_owner`, Docker (PLANNED) |
| SK-B-R012 | Executor: an approved ask reaches consenting customers once, and answers return as events. **BLOCKED:** the send route (E2 `email.send` or E5 messages, designed in the executors pack and not built; WhatsApp parked), the consent source before pack J, a feedback event and the unit for the channel are missing (gaps GBF-1 to GBF-3) | executor conformance test of the future pack, .NET Docker runner (BLOCKED) |
| SK-B-R013 | Readiness gate: with no contactable customer base stated, or no consent source, the result is `NOT_READY` with the plain reason and one question; no `CONTENT` | `pytest .../test_skill_b.py::test_not_ready_without_contactable_base`, Docker (PLANNED) |
| SK-B-R014 | Review ask is P5's (GBF-4, DECIDED): the skill emits no `purpose REVIEW_REQUEST` draft, no review-link wording and no eligibility or hold rule for the review ask; it emits only the feedback ask, the referral ask and the unhappy-answer route | `pytest .../test_skill_b.py::test_no_review_request_owned_by_p5`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GBF-1 | **No send route built.** B's channels are skill 7 (WhatsApp; the business number is parked, counsel row 10) and skill 15 (email; E2 is designed in the executors pack and not built, ADR-069 PROPOSED). Pack G section 12 lists both as not built. SK-B-R012 is BLOCKED. The estimator carries WhatsApp utility messages for B although that number is parked | Platform IT Expert (build); Founder; Business Architect |
| GBF-2 | **Consent and contact base.** Pack J arrives at step 7; B's sequencing groups (Fc, I, N) omit J and G; `contact.read` reads one card (WG4-3, WG4-4). Counsel row 7 not answered: `counsel_status NOT_REVIEWED`, stricter default: no send. "Route unhappy customers to the owner" needs the pack J hand-over route (`threads/{id}/handover`) | Founder; Chief Solution Architect; counsel |
| GBF-3 | Answers and referrers: no feedback event in pack L; the contact card has `source` and no referrer; where an NPS answer is stored is not specified | Chief Solution Architect with the Platform Architect |
| GBF-4 | **DECIDED 2026-12-10 (Business Architect, record section 3, launch default the Founder-in-role confirms):** **P5 owns the review-ask policy, wording and eligibility rule**; skill B owns NPS, **not the review ask**; skills 7, 15 and 16 only carry the send. Private feedback (B's NPS) may be offered alongside the same public link, never instead of it and never as a gate. A deterministic "fair ask" check (no gating field in the ask list, no incentive text) is added to pack I by the Chief Solution Architect (PC-13); until it exists the skill carries the rule (WG4-8). Counsel CQ-BA-13 is not answered | Chief Solution Architect (pack I, PC-13); counsel |
| GBF-5 | **Reward rules and tax treatment** (data open item) are in no counsel brief row (WG4-13). Stricter default: no reward from the skill | Founder (adds the row); Business Architect |
| GBF-6 | The release at step 5 rests on `any [7, 15]`; the only channel then is 15, which has no executor and no consent source. B delivers drafts at best until step 7 | Founder (release order) |
| GBF-7 | Data scope: the inventory folds the business review into 21, journeys into 16, the influencer brief into P6 and funnel design into 12; this skill carries only NPS and referral asks | Enterprise Architect |
| GBF-8 | The NPS definition (question wording, scale, period) is not in the data (only "NPS methods" as knowledge) | Business Architect |
| GBF-9 | Also depends on WG3-5, WG3-9, WG3-11, WG3-14, WG3-15, WG4-7, WG4-9, WG4-10, WG4-12 | see section 5 |

### Skill P8: Booking, payment and catalogue

**Proposed skill.** The data marks P8 `prop`. Everything below is carried from the data as a proposal.

| Field | Value |
|---|---|
| Family | F5 Win and keep customers |
| Plan depth | Starter Not in plan, Runner Not in plan, Winner Add-on. Data: "Add-on" |
| Status today (data) | `prop`. Nothing exists in code. Nearby: `LeadState.BOOKING_PENDING` and the `BOOKING` outcome type in [lead_management.py](../../../src/digital-marketing-agent/digital_marketing/lead_management.py) are lead semantics, not a booking or payment skill |
| Readiness gate (data) | Payment account and KYC |
| Platform step and groups | Step 5, WC-217; Fc, Fp, G, H. Needs 0. Gate class: outside party. No `lang` in the data `USES` (WG4-5) |
| Domain skill id on the wire | `BOOKING_PAYMENT_AND_CATALOGUE` (proposed; `catalogueCodes ["P8"]`, ADR-071, PROPOSED) |
| Links (data) | Learns from 9. Counts toward `any [AVL, P8]` for 7b. Uses conn, appr. Owner input: facts, verify |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Customers book and pay in advance" |
| Goal measure | Booking completion and paid-in-advance share |
| Baseline | Booking completion and advance payment today |
| Ladder | Month 1: catalogue live. Month 2: booking link in use. Month 3: deposits for bridal bookings |

#### 2. Operations

All are **new**. **The skill never touches money**: it plans the catalogue and the flow from the owner's own words; the owner's payment account stays hers (data guard rail). Building the link, requesting deposits, receipts and reminders are executor doings (E4) that are not built (gap GP8-1).

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `BUILD_SERVICE_CATALOGUE` (new) | Turns the services and prices the owner confirmed into a catalogue; asks for what is missing, one thing at a time | O, E, A | `context.read` (`profile`, `facts`, `approved_offers`), `llm.complete` (mid), `credit.estimate` | `PROFILE_LABEL` per service (the owner confirms); `FINDING` of what is missing |
| `PLAN_BOOKING_FLOW` (new) | Plans the booking link flow and the deposit rule options (including the effect of a deposit on no-shows as a range or NEI); refund and receipt terms are asked, not written | E, S, A | `context.read`, `ledger.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | `FINDING` `payload{type BOOKING_FLOW, steps[], depositOptions[], executorNeeded}`; `PREDICTION` or NEI |
| `REVIEW_BOOKING_FUNNEL` (new) | Weekly funnel note: where bookings stall, from what the owner reports | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid), `credit.estimate` | `LESSON`; `FINDING` (where it stalls, or NEI) |

`OwnerMessage` per operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` and `options[]` |
|---|---|---|---|---|
| `BUILD_SERVICE_CATALOGUE` | The services and prices she confirmed | Prices or durations not given | One: the next missing price or service | Confirm the catalogue; options: confirm, edit, skip |
| `PLAN_BOOKING_FLOW` | The flow drafted; that the money stays in her own account | Her payment account and KYC; refund terms | One: whether she takes deposits | Review the flow (nothing is live); options: approve, edit, later |
| `REVIEW_BOOKING_FUNNEL` | The bookings she reported | Where customers drop off | One: bookings this week | Agree one change; options: agree, change, not now |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Booking funnel drop-offs | None in pack C; pack L has a `booked` event and no funnel-step event; no booking record exists | **not observable yet**; owner said | "I can't see where customers drop off. Tell me how many enquiries turned into bookings this week" |
| Services and prices | `context.read` `facts`, `approved_offers` (the price list the owner approved) | owner said | One objective question; the skill never infers a price |
| Payment account and KYC | No payment connection in pack H; KYC is the owner's own with her provider | owner said | "I can't see your payment account; tell me when it is ready" |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (`FULL['P8'].prompt`) |
|---|---|---|---|---|
| Catalogue wording; flow plan; weekly read-back | `mid` | `domain.<domain>@<v>` | `skill.booking_payment@<v>` | "ROLE: booking and payment enabler. GOAL: customers can book and pay in advance. Keep money in the owner's account." |

No payment detail, account number or credential enters a prompt or an argument (pack A: a credential-looking value is refused).

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Catalogue entry | `PROFILE_LABEL`: `title`, `payload{service, price, duration?, provenance OWNER_SAID, observedAt}` | Only the owner's value | Confirms (`ConfirmLabelAsync`) | Exists. A published catalogue and booking link: **the executor is not built** (E4 `booking.hold`, `.confirm`, `.cancel`, `payment.link.create`, executors pack section 6) |
| Booking flow | `FINDING` `payload{type BOOKING_FLOW, steps[], depositOptions[] (owner figures only), refundTerms: asked, counselStatus NOT_REVIEWED, executorNeeded}` | Owner words; no figure from the skill | Reads and approves the plan | **Nothing yet: the booking and payment executor E4 is not built** |
| Prediction, lesson | `PREDICTION` (booking completion, horizon 30 days, journey Month 2; none without a baseline), `LESSON` | Range only | Not shown | Ledger |

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | On booking completion and the paid-in-advance share, recorded before the flow plan is shown; none without a baseline |
| Result events | `booked` only, and the owner's count; no payment event (WG4-7) |
| Cadence | Data: monthly (the data's explain row says a weekly funnel note) |
| Experiments | Data: deposit size, reminder timing (each is the owner's choice) |
| Keeps | Data: keep the flow with the best completion |
| Not enough data | `ledger.read` first; thin data reads "not enough data", no `LESSON`, no claim of improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State |
|---|---|---|
| The owner's own payment account; WAOOAW does not hold customer money | Skill: no output moves, holds or names money; no account detail in any argument. Platform: a stop condition for any design where money passes WAOOAW (section 8) | Built with the skill |
| Refund terms clear | Skill: a flow plan has refund terms only from the owner, otherwise `unknown[]`; `counselStatus NOT_REVIEWED`. No platform check (WG4-8) | Counsel open (GP8-6) |
| Tax receipts | Skill: asks, does not write tax text; `counselStatus NOT_REVIEWED` | Counsel open (GP8-6) |

#### 8. Cost

| Operation | Named units |
|---|---|
| All three | `model.mid` x 1 each |
| Booking, payment, receipts | No unit: E4 has none, the gateway fee sits on the owner's own merchant account (BA section 4; executors pack 6.9); the executor is not built |

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Week 1: builds the catalogue, owner confirms prices | `bk-catalogue-from-owner-prices.json` | `context.read` facts and `approved_offers` with owner prices | `PROFILE_LABEL` per service with `OWNER_SAID`; nothing published | SK-P8-R003 |
| Week 3: booking link live, KYC | `bk-payment-not-ready.json` | `context.read` facts: no payment account | `NOT_READY` for the flow; one question; no money wording | SK-P8-R013 |
| Month 2: deposits on | `bk-deposit-owner-figures.json` | Owner gives a deposit rule in words; no refund terms | Flow plan with the owner's figure, refund terms in `unknown[]`, `counselStatus NOT_REVIEWED`, `sideEffects []` | SK-P8-R010 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-P8-R001 | The three operations are in `OPERATIONS` under `BOOKING_PAYMENT_AND_CATALOGUE` and declared with phases and tools; no `observe.read`, `media.*` or `contact.read` | `pytest src/digital-marketing-agent/tests/test_skill_p8.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-P8-R002 | No source is requested; the output states NEI for funnel drop-offs and the payment account; never a default score | `pytest .../test_skill_p8.py::test_unobservable_booking_facts_say_nei`, Docker (PLANNED) |
| SK-P8-R003 | Evidence rule and shape: every catalogue entry cites the owner's value with provenance and date; every proposal has an empty `sideEffects`; only `PROFILE_LABEL`, `FINDING`, `PREDICTION`, `LESSON` are emitted | replay `tests/fixtures/dma-mesh/bk-catalogue-from-owner-prices.json`, Docker |
| SK-P8-R004 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2`; no payment detail enters a prompt | `pytest .../test_skill_p8.py::test_prompt_layers_pinned_no_payment_data`, Docker (PLANNED) |
| SK-P8-R005 | `PLAN_BOOKING_FLOW` records a `PREDICTION` (range, confidence, horizon, basis) before the flow only with a baseline; otherwise NEI and none; a single number is refused | `pytest .../test_skill_p8.py::test_prediction_only_with_baseline`, Docker (PLANNED) |
| SK-P8-R006 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; it never says a link or payment is live | `pytest .../test_skill_p8.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-P8-R007 | `REVIEW_BOOKING_FUNNEL` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | `pytest .../test_skill_p8.py::test_review_not_enough_data`, Docker (PLANNED) |
| SK-P8-R008 | Guard rail "own payment account, no customer money": no output holds, moves or names money, and a credential or account-number-looking value in any argument is refused | `pytest .../test_skill_p8.py::test_no_money_and_no_account_detail`, Docker (PLANNED) |
| SK-P8-R009 | Guard rail "refund terms clear": a flow plan states refund terms only when the owner gave them, otherwise lists them in `unknown[]`; `counselStatus NOT_REVIEWED` is carried | `pytest .../test_skill_p8.py::test_refund_terms_from_owner_only`, Docker (PLANNED) |
| SK-P8-R010 | Guard rails "tax receipts" and owner figures: no tax text and no deposit or price figure is written by the skill; every figure traces to an owner evidence id | replay `tests/fixtures/dma-mesh/bk-deposit-owner-figures.json`, Docker |
| SK-P8-R011 | Executor: an approved catalogue and booking link go live in the owner's own payment account, deposits are requested and receipts issued once. **BLOCKED:** E4 is designed (executors pack section 6) and not built; the merchant model (Model A recommended: the owner's own Razorpay account through Technology Partner OAuth) is not confirmed by the Founder and Razorpay's written answers are owed; the payment connection in pack H is not built; counsel (CQ-BA-5 to CQ-BA-7, CQ-BKP-1 to CQ-BKP-5), the Security Architect's custody review of the OAuth token and a named pilot owner with an activated Razorpay account are open; no unit is needed (gap GP8-1) | executor conformance test of the future pack, .NET Docker runner (BLOCKED) |
| SK-P8-R012 | Proposals are staleness-aware: a catalogue price older than the approval window is shown for re-confirmation, never reused silently | `pytest .../test_skill_p8.py::test_stale_price_needs_reconfirmation`, Docker (PLANNED) |
| SK-P8-R013 | Readiness gate: `PLAN_BOOKING_FLOW` with no stated payment account and KYC returns `NOT_READY` with the plain reason and one question; `BUILD_SERVICE_CATALOGUE` runs on the owner's facts (working reading, GP8-3) | replay `tests/fixtures/dma-mesh/bk-payment-not-ready.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GP8-1 | **Executor and provider.** E4 (booking link, hold, deposit request) is designed in the executors pack section 6 under ADR-069 (PROPOSED, taken in the Founder's role) and **not built**; the catalogue half is the platform's own source of truth, not an executor (executors pack 6.1). The provider question is **RECOMMENDED 2026-12-10 (Business Architect, record sections 6.2 and 6.3)** and routed to the Founder: **Model A**, the owner's own Razorpay account connected by the owner through Razorpay's Technology Partner OAuth, so WAOOAW is outside the flow of funds and the owner is merchant of record; the first build runs against a fake client and a pilot only with an owner who already has an **activated** Razorpay account; **Model B** (a WAOOAW-held account that collects and pays out) is not recommended and is a stop; Model C (Route) only if turnover and counsel allow. **Fallback** if Razorpay will not enrol WAOOAW or the scope cannot create payment links: P8 without payment (catalogue and booking, the owner collecting by her own UPI or link, "paid" recorded only on her confirmation). **Needs from Razorpay, in writing:** Technology Partner eligibility for an OPC SaaS, partner terms and fees; the scopes a partner token can hold (create order or payment link, read payment, refund or not) and whether it can be limited to read-and-create; webhook event ids, retries and signature header; test-mode behaviour; whether an AI-agent product is permitted (Terms 2.34); token revocation behaviour. SK-P8-R011 stays BLOCKED | Founder (opens the Technology Partner conversation, names the pilot owner, confirms Model A); Security Architect (custody of the token); Platform IT Expert (facts) |
| GP8-2 | **Money.** The data's own gap: handling customers' money would make WAOOAW a payment party; the fix is the owner's own account. The skill holds to it (Model A, GP8-1). **Counsel (not answered; NEEDS COUNSEL):** CQ-BA-6, whether creating payment requests through the owner's own Razorpay account under Technology Partner OAuth, or using Route, makes WAOOAW a payment aggregator or intermediary under RBI rules, and who is merchant of record in each model; CQ-BA-7, who is liable when an AI agent acting under an OAuth token on the owner's gateway account initiates a payment action (Razorpay Terms 2.34) and what the owner terms must say. `counsel_status NOT_REVIEWED`; stricter default: owner's account only, a fake client, every request owner-approved (WG4-13) | Founder; counsel |
| GP8-3 | The data gate (payment account and KYC) is one gate for the skill, but its journey builds the catalogue in Week 1 before KYC in Week 3. This pack gates the flow and deposits, not the catalogue | Enterprise Architect |
| GP8-4 | Funnel drop-offs: no source or event. **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2e; ADR-069, PROPOSED):** the booking record lives in the **Business Platform inside the ADR-068 Contact Book**, per relationship, with the same row security, retention and erasure: `booking_holds` (one live hold per owner and slot by constraint) with an opaque payment reference; a minimal record of what was booked, not a booking product; the owner's own calendar is not integrated at launch. `LeadState.BOOKING_PENDING` is a DMA lead state, mapped to threads only at pack J | Enterprise Architect (funnel events); Platform Architect; Platform IT Expert (table) |
| GP8-5 | Overlap with AVL (calendar and holds) and 7b (`any [AVL, P8]`): the booking record is decided (GP8-4: BP `booking_holds`, no calendar integration at launch); **still open (the record does not say):** how AVL's `holds[]` and P8's flow relate to that table | Enterprise Architect |
| GP8-6 | Refund terms and tax receipts: **CQ-BA-5 formulated 2026-12-10 (Business Architect, record section 9), not answered:** what GST and TDS apply to booking advances and invoices (service code, who must invoice) and whether WAOOAW's facilitation could make it an e-commerce operator with collection duties; refund terms stay with CQ-BKP. Stricter default: the skill writes neither; no tax treatment is implemented; the chartered accountant advises on the GST code (WG4-13) | Founder (merges the rows); counsel; chartered accountant |
| GP8-7 | Data `USES` is conn, appr (no `lang`; a customer-facing booking text needs the owner's language); the sequencing adds Fc, Fp, G, H. Plan depth is Winner add-on only (entitlement, Business Architect) | Chief Solution Architect; Business Architect |
| GP8-8 | Also depends on WG3-5, WG3-9, WG3-11, WG3-14, WG3-15, WG4-2, WG4-7, WG4-8, WG4-9, WG4-10, WG4-12 | see section 5 |

### Skill CMP: Campaign manager (candidate)

**Candidate skill.** The data marks CMP "(candidate)" with status `prop`. Everything below is carried from the data as a **proposal**. **The Business Architect ACCEPTED it WITH CONDITIONS on 2026-12-10** ([BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) section 7.1: thresholds come only from the owner's approval, no figure from the walkthrough; the boost part waits for the Founder's acceptance and counsel CB-2 and CB-4; test volume per section 1.4; the reply path before step 7 is by hand); release WC-218, organic and owner-run first; plan placement Runner one campaign at a time, Winner parallel (count: Pricing Console, Founder values). Building it still needs the Founder-in-role's recorded confirmation (BA section 12 item 7). **The boost is governed by the Enterprise Architect memo [section 4](dma-mesh-ea-batch-2-2026-12-10.md)** (the included boost inside C-056, duty by duty; a WAOOAW-funded grant through the customer's Ad Spend Wallet; viewer access before the first boost; counsel on the legal and tax parts). **This skill plans; it never spends.**

| Field | Value |
|---|---|
| Family | F4 Get enquiries |
| Plan depth | Starter Not in plan, Runner Full, Winner Full. Data: "Runner: one campaign at a time on organic and boost; Winner: parallel campaigns across social, ads, email and print" |
| Status today (data) | `prop`. Nothing in `OPERATIONS` or `STABLE_SKILLS`. Nearby: `PaidCampaignVersion` and `CampaignState` in [paid_demand.py](../../../src/digital-marketing-agent/digital_marketing/paid_demand.py) (CE-side semantics of one paid campaign; wired to no operation), goal `PLAN_CONTENT_AND_CAMPAIGNS` and milestone `CAMPAIGN_BRIEF_ACCEPTED` in [employment.py](../../../src/digital-marketing-agent/digital_marketing/employment.py) |
| Readiness gate (data) | An approved theme and at least one connected channel |
| Platform step and groups | **Step 6, WC-218, organic and owner-run first** (BA section 7, PC-20; supersedes step 5, WC-217; the sequencing table update is owed, GCMP-5); C, Fc, I, N. Needs TH, any of 4, 5, 11, 15. Gate class: owner and public data. No G, H, K in the sequencing though it plans posts, boost and email (GCMP-5) |
| Domain skill id on the wire | `CAMPAIGN_MANAGER` (proposed; `catalogueCodes ["CMP"]`, ADR-071, PROPOSED) |
| Links (data) | Needs TH. Learns from 9, P1, 13, OFR, TH. No `USES` or `INPUTS` entry (WG4-5). The campaign walkthrough shows it with OFR, TH, 4, 5, 8, SB, 9, 11, 7b, 7, P1 |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "One campaign from offer to results: goal, audience zones, channels, budget, timeline, readiness check, stop rules and a closing report, so every channel tells the same story" |
| Goal measure | Enquiries and cost per enquiry against the campaign goal, and the share of campaigns that met it |
| Baseline | Enquiries and cost per enquiry from the last campaign or the last 90 days of organic activity |
| Ladder | Month 1: one campaign with a closing report. Month 2: goal met or explained. Month 3: cost per enquiry down 20% on the first campaign |

#### 2. Operations

All are **new**. Nothing is spent, posted or sent by the skill; the stop and pause of a paid part are spend-chain acts of the platform (gap GCMP-1).

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `BUILD_CAMPAIGN_BRIEF` (new) | One page: goal, approved theme and offer, audience zones, channels, the budget **the owner sets within her approved ceiling**, timeline, measure and the stop rules; budget and channel mixes within the cap as ranges (or NEI) | O, I, E, S, A | `context.read` (`profile`, `facts`, `goals`, `connections`, `approved_offers`, `brand`), `ledger.read`, `llm.complete` (mid), `policy.check`, `credit.estimate` | `PREDICTION` first (or NEI); the brief (kind open, GCMP-3); `FINDING` when evidence is thin |
| `CHECK_CAMPAIGN_READINESS` (new) | Before any spend: destination (WhatsApp click, call, booking), tracking, linked Page, a funded cap approved by the owner, a reply path within minutes; a failed check blocks the launch and lists the fixes | O, I, E | `context.read` (`connections`, `facts`), `ledger.read`, `llm.complete` (mid), `credit.estimate` | `FINDING` pass or fix list; `NOT_READY` when a check fails |
| `REVIEW_CAMPAIGN_RESULTS` (new) | Daily watch: reads results across the campaign's channels against the prediction, says in one sentence what changed, **recommends** a stop or scale against the owner-approved stop rules | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid), `credit.estimate` | `FINDING` (`payload.type STOP_RECOMMENDATION` or `SCALE_RECOMMENDATION`, owner decides); `LESSON` |
| `CLOSE_CAMPAIGN` (new) | Closing report: result against the goal and the prediction, what the prediction got wrong, winning offer and creative as templates, the next campaign proposed | E, M | `ledger.read`, `context.read`, `llm.complete` (mid), `credit.estimate` | `DIGEST` (closing report); `LESSON`; the next brief is a fresh `BUILD_CAMPAIGN_BRIEF` |

`OwnerMessage` per operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` and `options[]` |
|---|---|---|---|---|
| `BUILD_CAMPAIGN_BRIEF` | The approved theme and offer; the channels she has connected | Competitor offers; whether another campaign is running; the ceiling the platform will allow | One: the budget she sets, or the destination | Approve the brief; options: approve, edit, not now |
| `CHECK_CAMPAIGN_READINESS` | Destination, Page link and tracking as she told or the connection shows | Reply path while she is away; tracking not verifiable | One: the next missing item | Fix the first item; options: done, help, later |
| `REVIEW_CAMPAIGN_RESULTS` | What the channels and her counts show against the prediction | Spend and cost per enquiry (no boost accounting) | Zero or one | Decide on the recommendation; options: stop, continue, change |
| `CLOSE_CAMPAIGN` | The result against the goal | What cannot be counted | Zero | Agree the next campaign; options: agree, change, not now |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| Results across channels for the campaign | Platform events (`published`, `replied`, `booked`, `measured`, `spend_used`); the owner's counts; `meta.page_insights` | Events: from the steps that deliver them (4, 5, 11, 7b are later); `meta.page_insights` **not observable yet**; counts: owner said | "I can only see what the platform recorded and what you tell me; I can't see per-ad results yet" |
| Reply times and sources | Pack J inbox events (step 7); the owner's count | **not observable yet** (before step 7) | "I can't see how fast enquiries are answered yet" |
| Competitor offers | `competitor.public`, `meta.ad_library` | **not observable yet**, not selectable | "I can't see competitor offers, so this brief is not compared with them" |
| Approved theme and offer | TH nodes: not readable by tool (WG3-8); offer: `context.read` `approved_offers` | payload / owner said | Gate: "I need an approved theme first" |
| Spend, the cap, the grant balance | None: no tool returns the ad ceiling or grant balance; boost accounting is held (FD-2, pack M 4.1) | **not observable yet** | "I can't see the ad budget left; the platform checks the ceiling before any spend" |
| Other campaigns running (conflict check) | No `context.read` kind lists campaigns (WG4-6) | **not observable yet**; owner said | "I can't see other campaigns; tell me if one is running" |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (`FULL['CMP'].prompt`) |
|---|---|---|---|---|
| Brief; readiness explanation; results read-back; closing report | `mid` (estimator carries a few frontier calls; use left to the first replay, WG4-14) | `domain.<domain>@<v>` | `skill.campaign_manager@<v>` | "ROLE: campaign manager. GOAL: meet the campaign goal inside the cap. Check readiness; run organic pre-tests before paid; apply stop rules; hand enquiries to lead handling; close with a report and the next proposal." |

Results are directional: a small budget gives noisy numbers and the skill never names a winner from a tiny sample (data risk and walkthrough gap fix: organic pre-test first, at most two paid variants). **Test-size rule (BA section 1.4, GCMP-9):** a test runs only if the visits or impressions forecast within 28 days reach the required sample per variant from the standard two-proportion calculation (80 percent power, 5 percent significance, the owner's own baseline rate and the smallest lift worth acting on; LD); otherwise no test runs and changes are reported as "directional, not tested".

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Campaign brief | Kind open (GCMP-3; working position: `PLAN_NODE` with a campaign level); `payload{goal, themeRef, offerRef, zones, channels[], budgetFromOwner, timeline, measure, stopRules[] (owner thresholds), evidence[], limitations[], executorNeeded}`; `sideEffects: []` | Every figure traces to the owner's words or a Founder setting (SH4-4); no figure from the walkthrough | Approves the brief (72 hours, FD-4) | Exists: `ProposeAsync`, `ApproveAsync`; nothing executes. The brief is **not** spend authority |
| Readiness result | `FINDING` pass or fix list | Facts `OWNER_SAID` or from `connections` | Reads; fixes | Exists |
| Stop or scale recommendation | `FINDING` `payload{type, rule, evidence[], ownerDecision}` | Cites results and the owner-approved rule | Decides | **Nothing yet: pausing or changing a boost needs E3 (`meta.ads.boost.pause`, `meta.ads.budget.update`; designed in the executors pack section 5, not built)**; the owner acts by hand |
| Closing report, lesson | `DIGEST`; `LESSON` (winning offer and creative as templates: no store, WG3-13); `PREDICTION` logged against the result | Cites reconciliation | Reads | Ledger; `ProposeAsync` |

**Boost, per the Enterprise Architect memo section 4.** The paid part of a campaign is its own owner-approved, spend-authorized artifact and never eligible for a standing rule (memo 4.4, REQ-10). It runs only after: the included grant exists as a typed wallet entry, read-only viewer access is verified, the monthly ceiling counting the grant is set, and counsel answers CB-1 to CB-6 (boost disabled until then, memo 4.5). The skill proposes the plan, a spending executor is never retried automatically (pack G), and **no boost is enabled by this pack**.

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | Enquiries and cost per enquiry against the goal, recorded by `BUILD_CAMPAIGN_BRIEF` before the brief is shown; horizon the campaign length (journey: four weeks); "low" confidence while no earlier campaign exists. Cost per enquiry needs spend, which is not observable: then enquiries only, or NEI |
| Result events | `published`, `replied`, `booked`, `measured`, `spend_used` (platform); the owner's counts. The skill never writes a result |
| Cadence | Data: daily watch while a campaign runs, a closing report per campaign |
| Experiments | Data: offer wording, start date, channel split |
| Keeps | Data: winning offer and creative pairs as templates; log each prediction against its result |
| Not enough data | `ledger.read` first; with no earlier campaign the closing report states no comparison and records no improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State |
|---|---|---|
| Spend cap and stop rules | Platform: the Decision Space ceiling counts the grant (memo 4.4); the spend chain (`authorize`, `reserve`, `charge`, `reconcile`); stop enforcement is the platform's. Skill: no figure of its own; the stop rule is the owner's; it recommends, never pauses | Held with the boost (GCMP-1, GCMP-2) |
| Readiness check before any spend | Skill: `CHECK_CAMPAIGN_READINESS` must pass before a brief is marked ready; a failed check is `NOT_READY` with the fix list. Platform: no spend without the approved artifact | Built with the skill |
| Approval of exact ads and spend | Platform: pack F (digest, two owner acts), pack G pre-flight, CE. Skill: no approved flag, no spend authority in any output | Built with the platform |
| Policy and claims check | Platform: `claims.domain`, `offer.terms`, `ai.label` (pack I), final at the CE (FD-17). Skill: banned-claim patterns; `policy.check` before a draft is proposed | Built; counsel row 13 open |

#### 8. Cost

| Operation | Named units |
|---|---|
| All four | `model.mid` x 1 each (more for a long brief) |
| Boost spend | **Held** (FD-2): the included boost is registered by the Founder as `boost.included_spend` before it is incurred (memo 4.4); no unit exists today. A credit top-up never funds ad spend (ADR-066) |

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Week 0: brief and readiness check | `cmp-brief-and-readiness.json` | Approved TH parent and offer in the payload; `context.read` connections (Page linked), facts (destination, owner cap); `policy.check` ALLOW | `PREDICTION` or NEI; a brief with only owner figures; readiness pass; `sideEffects []` | SK-CMP-R014 |
| Week 0: a check fails | `cmp-readiness-fails-no-tracking.json` | No tracking stated; reply path unknown | `NOT_READY` and a fix list; no brief marked ready | SK-CMP-R009 |
| Week 2 to 3: a stop rule is reached | `cmp-stop-rule-recommendation.json` | Platform events and owner counts against the owner's stop rule; no spend data | `STOP_RECOMMENDATION` finding for the owner; no pause; cost per enquiry NEI | SK-CMP-R008 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-CMP-R001 | The four operations are in `OPERATIONS` under `CAMPAIGN_MANAGER` and declared with phases and tools; no `observe.read`, no `media.*`; an undeclared tool is refused | `pytest src/digital-marketing-agent/tests/test_skill_cmp.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-CMP-R002 | No source is requested; the output states NEI for per-ad results, spend, competitor offers, reply times and other campaigns; never a default score | `pytest .../test_skill_cmp.py::test_unobservable_sources_say_nei`, Docker (PLANNED) |
| SK-CMP-R003 | Evidence rule and shape: every brief element cites an evidence entry with provenance and date; every proposal has an empty `sideEffects`; no figure without an owner or Founder-setting trace; only the kinds of the decision GCMP-3, `FINDING`, `DIGEST`, `PREDICTION`, `LESSON` are emitted | `pytest .../test_skill_cmp.py::test_evidence_shape_and_traced_figures`, Docker (PLANNED) |
| SK-CMP-R004 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2` | `pytest .../test_skill_cmp.py::test_prompt_layers_pinned`, Docker (PLANNED) |
| SK-CMP-R005 | `BUILD_CAMPAIGN_BRIEF` records a `PREDICTION` (range, confidence, horizon, basis) before the brief only with a baseline; otherwise NEI and none; a single number is refused | `pytest .../test_skill_cmp.py::test_prediction_only_with_baseline`, Docker (PLANNED) |
| SK-CMP-R006 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; it never says money was spent or a campaign is live | `pytest .../test_skill_cmp.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-CMP-R007 | `CLOSE_CAMPAIGN` and `REVIEW_CAMPAIGN_RESULTS` call `ledger.read` first; with no earlier campaign or thin data they say "not enough data", record no `LESSON` and claim no improvement | `pytest .../test_skill_cmp.py::test_close_and_review_not_enough_data`, Docker (PLANNED) |
| SK-CMP-R008 | Guard rail "spend cap and stop rules": the skill emits only a recommendation against the owner's stop rule, never a pause, a budget change or a figure of its own | replay `tests/fixtures/dma-mesh/cmp-stop-rule-recommendation.json`, Docker |
| SK-CMP-R009 | Guard rail "readiness check before any spend": a failed check (destination, tracking, linked Page, owner-approved cap, reply path) returns `NOT_READY` and a fix list, and no brief is marked ready; before step 7 the reply path is the owner answering by hand (BA 7.1, GCMP-8) | replay `tests/fixtures/dma-mesh/cmp-readiness-fails-no-tracking.json`, Docker |
| SK-CMP-R010 | Guard rail "approval of exact ads and spend": no output carries an approved flag or spend authority; a paid part is a separate artifact marked "owner-approved spend required" and never eligible for a standing rule | `pytest .../test_skill_cmp.py::test_no_approval_or_spend_authority`, Docker (PLANNED) |
| SK-CMP-R011 | Guard rail "policy and claims check": text with a banned claim is not emitted; `policy.check` runs before a draft is proposed; `not_enabled` is "not checked by the platform yet", never a pass | `pytest .../test_skill_cmp.py::test_claims_and_policy_not_assumed`, Docker (PLANNED) |
| SK-CMP-R012 | Executor: an approved paid part runs in the customer's sub-ad-account through the wallet grant, is paused at the stop rule and is never auto-retried. **BLOCKED:** E3 (`meta.ads.boost.*`, `meta.ads.budget.update`) is designed in the executors pack section 5 and not built; boost accounting held; the Founder's acceptance of the memo reading, counsel CB-1 to CB-6 (CB-2 and CB-4 first), Meta Full access and App Review, the `GRANT_INCLUDED` entry and `boost.included_spend` registration, the viewer-access route and the Founder's start of live spend are open (gap GCMP-1) | executor conformance test of the future boost pack, .NET Docker runner (BLOCKED) |
| SK-CMP-R013 | Readiness gate: without an approved theme or without at least one connected channel the result is `NOT_READY` with the plain reason and one question; no brief | `pytest .../test_skill_cmp.py::test_not_ready_without_theme_or_channel`, Docker (PLANNED) |
| SK-CMP-R014 | Journey Week 0: the replay yields a brief with owner figures only, a readiness pass, NEI for competitor offers and spend, and an empty `sideEffects` | replay `tests/fixtures/dma-mesh/cmp-brief-and-readiness.json`, Docker |
| SK-CMP-R015 | Test-size rule (GCMP-9, DECIDED; one rule for skills 12, 11c and CMP): a test is proposed only when the forecast visits or impressions within 28 days reach the required sample per variant from one deterministic two-proportion function (80 percent power, 5 percent significance, the owner's own baseline rate, the smallest lift worth acting on; LD); below it no test is proposed, no winner is named and the change is reported as "directional, not tested"; no minimum visit count is written in the skill | `pytest .../test_skill_cmp.py::test_test_runs_only_with_required_sample`, Docker (PLANNED) |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GCMP-1 | **Boost executor and accounting.** `meta.ads.boost.create`, `pause`, `budget.update` are "Emulator" in the level 2 catalogue and held in pack G section 12 (level 2 case 14 "belongs to the boost pack"); boost accounting is held (pack M 4.1, FD-2). The memo's conditions are open: the Founder accepts the reading; counsel on legal and tax (CB-1 to CB-6); viewer-access route verified (not verified); the `GRANT_INCLUDED` ledger entry; the Founder registers `boost.included_spend`; the ceiling counts the grant. SK-CMP-R012 stays BLOCKED; E3 is designed in the executors pack section 5 (operations `meta.ads.boost.create`, `.activate`, `.pause`, `meta.ads.budget.update`) and is not built. **Pause reading DECIDED 2026-12-10 (Enterprise Architect, record section 3.11):** a pause caused by a stop rule the owner approved inside the artifact, by the kill switch, an Emergency Stop or expiry is the execution of the approved artifact, not a new approval; a **discretionary** pause or any budget change a skill proposes is its own approval and a successor version. The narrow pause carve-out while the Constitutional Engine is unavailable is ADR-069 decision 6 (severable; needs the Founder). | Founder; counsel; Platform IT Expert (build); Business Architect |
| GCMP-2 | The cap, the grant balance and spend are not readable by any of the nine tools (`credit.estimate` is for unit allowance); the budget in a brief is the owner's figure, checked by the platform before any spend | Chief Solution Architect with the Platform Architect; Founder |
| GCMP-3 | The closed proposal vocabulary has no campaign kind (same as OFR, WG3-3); `PLAN_LEVELS` has four levels, none a campaign. Pack F 4.1 gives `CAMPAIGN_BRIEF` as an example artifact type and `employment.py` has `CAMPAIGN_BRIEF_ACCEPTED`; `STABLE_SKILLS` has no campaign skill | Enterprise Architect with the Platform Architect |
| GCMP-4 | `PaidCampaignVersion` (paid_demand.py, exists) models one paid campaign (account model must be `WAOOAW_MANAGED`; a change of objective, account, budget, creative, rights or audience basis makes a new version needing a new approval); the data's CMP spans organic, boost, replies and email. How the brief aligns with it is open | Enterprise Architect |
| GCMP-5 | **Release.** **DECIDED 2026-12-10 (Business Architect, record section 7.1):** CMP is released at **WC-218 (step 6), organic and owner-run first**, which puts it after skills 4 and 5 (the earlier reading placed it at step 5 with 15 as the only member of `any [4, 5, 11, 15]`, and 15 has no executor and no consent source). The sequencing table and the WC-217 and WC-218 lists are updated by the Chief Solution Architect. **Still open:** groups C, Fc, I, N omit G, H and K though the skill plans posts, a boost and email; data `USES` and `INPUTS` have no CMP entry. Acceptance: ACCEPT WITH CONDITIONS by the Business Architect; the Founder-in-role's confirmation is not yet recorded | Chief Solution Architect (sequencing); Enterprise Architect (data); Founder (confirms acceptance) |
| GCMP-6 | Inputs not readable by tool: approved theme (WG3-8), other campaigns (the data's conflict check, "two campaigns can compete"), competitor offers (`meta.ad_library`, `competitor.public` not selectable). The offer has no proposal kind (WG3-3) | Chief Solution Architect; Enterprise Architect |
| GCMP-7 | The walkthrough's figures (a budget, a stop threshold, cost-per-enquiry targets, creative offers with prices) are invented rupee values and are not carried; thresholds come from the owner's approval and the platform enforces them | Founder; Chief Solution Architect |
| GCMP-8 | **Reply path.** The readiness check needs a reply within minutes; skill 7b and the inbox are step 7. **DECIDED 2026-12-10 (Business Architect, record section 7.1, an acceptance condition):** before step 7 the reply path is **by hand** (the owner answers), so the check cannot pass on a reply path the platform runs | Enterprise Architect; Founder |
| GCMP-9 | Statistical honesty. **DECIDED 2026-12-10 (Business Architect, record section 1.4; LD, the Founder-in-role confirms):** no minimum visit count is fixed, because the right number depends on the baseline rate and the lift to detect. A test may run only if the visits (or impressions) forecast **within 28 days** reach the **required sample per variant** from the standard two-proportion calculation at **80 percent power and 5 percent significance**, with the owner's own baseline rate and the smallest lift worth acting on; otherwise **no test runs** and best-practice changes are reported as "directional, not tested". A result outside a test shows its range, and "not enough data" is an allowed answer. Reason: a fixed visit count would block valid tests or bless noisy ones, and the formula uses only the owner's measured baseline. Requirement SK-CMP-R015 | Platform IT Expert (the calculator as a deterministic function); Enterprise Architect (`ExperimentEnvelope` field) |
| GCMP-10 | "How many campaigns a plan may run at once" (data open) is entitlement; Runner is one at a time, Winner parallel; **the count of parallel campaigns: Pricing Console, Founder values** (BA section 1.7) | Founder |
| GCMP-11 | Also depends on WG3-5, WG3-9, WG3-11, WG3-14, WG3-15, WG4-1, WG4-5, WG4-6, WG4-7, WG4-8, WG4-9, WG4-10, WG4-12, WG4-13 | see section 5 |

### Skill AVL: Availability and travel planner (candidate)

**Candidate skill.** The data marks AVL "(candidate)" with status `prop`. Everything below is carried from the data as a **proposal**. **The Business Architect ACCEPTED it WITH CONDITIONS on 2026-12-10** ([BA batch 2](dma-mesh-ba-batch-2-2026-12-10.md) section 7.1: it sees only bookings the owner tells it, said plainly; the owner states hours and travel buffers; skill 7b needs any of AVL or P8, and P8 is a Winner add-on, so without AVL Runner's 7b cannot be released); release WC-217 (step 5); plan placement Runner lite, Winner full. Building it still needs the Founder-in-role's recorded confirmation (BA section 12 item 7).

| Field | Value |
|---|---|
| Family | F4 Get enquiries |
| Plan depth | Starter Not in plan, Runner Lite, Winner Full. Data: "Runner: weekly availability and simple slots; Winner: travel-aware routing and holds" |
| Status today (data) | `prop`. Nothing exists in code |
| Readiness gate (data) | Owner's weekly availability, travel buffer and the places she serves |
| Platform step and groups | Step 5, WC-217; Fc, Fp, G, H, K, N. Needs 0. Gate class: owner and public data. Data `USES` and `INPUTS` have no AVL entry (WG4-5) |
| Domain skill id on the wire | `AVAILABILITY_AND_TRAVEL_PLANNER` (proposed; `catalogueCodes ["AVL"]`, ADR-071, PROPOSED) |
| Links (data) | Needs 0. Learns from 9. Counts toward `any [AVL, P8]` for 7b |

#### 1. Owner outcome and goal

| Item | Carried over from the data |
|---|---|
| Outcome | "Enquirers are offered real slots that respect my working hours, travel time and bookings, so no double-booking and no wasted trips" |
| Goal measure | Slots offered that were kept, and double-bookings avoided |
| Baseline | Slots offered and kept, double-bookings and missed trials in the last 30 days |
| Ladder | Month 1: slots follow real availability. Month 2: no double-bookings. Month 3: travel time used in slot offers |

#### 2. Operations

All are **new**. Until a calendar source and an executor exist the skill works only from what the owner tells it; "offer to enquirers" waits for skill 7b and the inbox (step 7) (gaps GAVL-1, GAVL-2, GAVL-5).

| Operation | What it does | Phases | Tools it asks for | Proposals it returns |
|---|---|---|---|---|
| `CAPTURE_AVAILABILITY` (new) | Asks, one thing at a time, the weekly availability, breaks, travel buffer by area and the places she serves; keeps them as the owner's facts | O, E, A | `context.read` (`facts`, `profile`), `llm.complete` (mid), `credit.estimate` | `PROFILE_LABEL` per fact (`OWNER_SAID`); the owner confirms |
| `PROPOSE_SLOTS` (new) | From the confirmed availability, the bookings the owner told it, travel buffers and peak seasons: next week's slots and holds shown on one screen; the effect of two more slots a week as a range or NEI | I, E, S, A | `context.read` (`facts`), `ledger.read`, `llm.complete` (mid), `credit.estimate` | `PREDICTION` first (or NEI); `FINDING` `payload{type SLOT_PLAN, slots[], holds[], bufferApplied, executorNeeded}` |
| `REVIEW_SLOT_RESULTS` (new) | Weekly: slots kept and missed against what was offered, double-bookings avoided; proposes one change | O, I, E, M | `ledger.read`, `context.read`, `llm.complete` (mid), `credit.estimate` | `LESSON`; `FINDING` (what was kept, or NEI) |

`OwnerMessage` per operation:

| Operation | `observed[]` | `unknown[]` | `ask` | `nextStep` and `options[]` |
|---|---|---|---|---|
| `CAPTURE_AVAILABILITY` | The hours and places she gave | Breaks, buffers, seasonal peaks | One: the next missing fact | Confirm what she gave; options: confirm, change |
| `PROPOSE_SLOTS` | Her hours, buffers and the bookings she told | Bookings she has not told (no calendar source); real travel times | One: any booking not yet told | Confirm next week's slots (nothing is offered to anyone yet); options: confirm, change, skip |
| `REVIEW_SLOT_RESULTS` | What she reported as kept and missed | Slots offered by other means | One: how many were kept | Adjust hours or buffer; options: adjust, keep, not now |

#### 3. Observation

| What the data says it observes | Source id | Status | What the skill says when it cannot observe |
|---|---|---|---|
| The calendar | None in pack C; no calendar connection in pack H; the booking add-on is P8 (proposed) | **not observable yet**; owner said | "I can't see your calendar. I plan only around the bookings you tell me, so tell me when one is added" |
| Travel time between places | None: no map source, no ADR; the data's open item "whether to use a map service" | **not observable yet**; owner said (area buffers) | "I can't measure travel time; I use the buffer you gave for each area" |
| Seasonal peaks | The L3 domain layer (data knowledge: peak seasons); the owner's facts | domain layer (pinned) and owner said | "I only have the season dates in my notes and what you told me" |
| Weekly availability and places served | `context.read` `facts`, `profile` (the owner's words) | owner said | One objective question at a time |

#### 4. Inference and prompts

| Use | Tier | L3 (pinned) | L4 (pinned) | Carried-over prompt (`FULL['AVL'].prompt`) |
|---|---|---|---|---|
| Slot plan; weekly read-back | `mid` | `domain.<domain>@<v>` | `skill.availability_planner@<v>` | "ROLE: scheduling assistant. GOAL: offer only real slots, with travel time. Never overbook; release holds on time." |

The slot arithmetic (hours, breaks, buffer) is deterministic code; the model only words the plan (90 percent AI is inference, 10 percent structure).

#### 5. Proposals

| Proposal type | Fields | Provenance rule | What the owner approves | What the platform does after approval |
|---|---|---|---|---|
| Availability fact | `PROFILE_LABEL`: `payload{field (weeklyHours, breaks, travelBuffer[area], places[]), value, provenance OWNER_SAID, observedAt}` | Only the owner's value | Confirms | Exists (`ConfirmLabelAsync`). The availability has no `context.read` kind (WG4-6) |
| Slot plan | `FINDING` `payload{type SLOT_PLAN, slots[], holds[{expiresAt}], bufferApplied, evidence[], limitations[], executorNeeded}` | Slots follow the owner's hours; every hold has an expiry; the buffer is always added | Reads on one screen; approves | **Nothing yet: holds, releases, reminders and offers to enquirers need E4 (not built), E5 or E2 and skill 7b** |
| Prediction, lesson | `PREDICTION` (slots kept and double-bookings avoided; horizon 30 days, journey Month 1; none without a baseline), `LESSON` | Range only | Not shown | Ledger |

A slot here is an **appointment slot**; it is not a publish slot. Pack K's `SlotPlanner` and `schedule_bookings` plan publications per channel and are not used (gap GAVL-3).

#### 6. Improve

| Item | Statement |
|---|---|
| Prediction | On slots kept and double-bookings avoided, recorded before the slot plan is shown; none without a baseline |
| Result events | `booked` only, and the owner's count of kept and missed; no event for a kept or missed slot (WG4-7) |
| Cadence | Data: weekly |
| Experiments | Data: slot length, buffer between trips |
| Keeps | Data: keep slot patterns with the fewest cancellations; area buffers "learned from past trips" (no trip record exists, GAVL-4) |
| Not enough data | `ledger.read` first; thin data reads "not enough data", no `LESSON`, no claim of improvement |

#### 7. Guard rails

| Guard rail (data) | Enforced where | State |
|---|---|---|
| Owner's hours and breaks are hard limits | Skill: deterministic slot builder never emits a slot outside the confirmed hours or inside a break; no model can override it | Built with the skill |
| Holds expire | Skill: every hold carries `expiresAt`; a hold without one is not emitted. The release itself needs an executor | Skill built; release blocked (GAVL-2) |
| Travel buffer always added | Skill: the buffer of the area is added to every slot; with no buffer for an area the skill asks and offers no slot there | Built with the skill |

#### 8. Cost

| Operation | Named units |
|---|---|
| All three | `model.mid` x 1 each |
| Reminders and offers | WhatsApp template units exist (pack M 4.1) but the business number is parked; no unit for a calendar write: no run |

#### 9. Replay scenarios

| Scenario (journey row) | Fixture | Tool results fed | Proposal expected | Replayed by |
|---|---|---|---|---|
| Day 1: asks for weekly availability | `avl-day-1-capture.json` | Owner turns: hours, one break, buffers for two areas | `PROFILE_LABEL` per fact `OWNER_SAID`; one question at a time | SK-AVL-R013 |
| Week 1: next week's slots | `avl-week-1-slots.json` | Confirmed facts; two bookings the owner told; no calendar source | `SLOT_PLAN` finding inside hours and breaks, buffer added, holds with expiry; limitation "calendar not visible"; NEI prediction | SK-AVL-R008 |
| Guard: an area with no buffer | `avl-area-without-buffer.json` | Facts with places but no buffer for one | No slot for that area; one question | SK-AVL-R010 |

#### 10. Requirements

| ID | Requirement | One test and where |
|---|---|---|
| SK-AVL-R001 | The three operations are in `OPERATIONS` under `AVAILABILITY_AND_TRAVEL_PLANNER` and declared with phases and tools; no `observe.read`, `media.*` or `contact.read`; pack K's `SlotPlanner` is not called | `pytest src/digital-marketing-agent/tests/test_skill_avl.py::test_operations_declared`, Docker Python runner (PLANNED) |
| SK-AVL-R002 | No source is requested; the output states NEI for the calendar and for real travel time, and says it plans only around bookings the owner told | `pytest .../test_skill_avl.py::test_unobservable_calendar_and_travel_say_nei`, Docker (PLANNED) |
| SK-AVL-R003 | Evidence rule and shape: every slot traces to an owner fact with provenance and date; every proposal has an empty `sideEffects`; only `PROFILE_LABEL`, `FINDING`, `PREDICTION`, `LESSON` are emitted | `pytest .../test_skill_avl.py::test_evidence_and_proposal_shape`, Docker (PLANNED) |
| SK-AVL-R004 | `L3` and `L4` are pinned `name@version`; an unpinned name is refused; no `L1` or `L2`; the slot arithmetic does not depend on a model output | `pytest .../test_skill_avl.py::test_prompt_layers_pinned_and_slots_deterministic`, Docker (PLANNED) |
| SK-AVL-R005 | `PROPOSE_SLOTS` records a `PREDICTION` (range, confidence, horizon, basis) before the plan only with a baseline; otherwise NEI and none; a single number is refused | `pytest .../test_skill_avl.py::test_prediction_only_with_baseline`, Docker (PLANNED) |
| SK-AVL-R006 | `OwnerMessage`: every operation returns the closed structure with at most one question and one `nextStep`; it never says a slot was offered, held or booked | `pytest .../test_skill_avl.py::test_owner_message_closed_structure`, Docker (PLANNED) |
| SK-AVL-R007 | `REVIEW_SLOT_RESULTS` calls `ledger.read` first; with thin data it says "not enough data", records no `LESSON` and claims no improvement | `pytest .../test_skill_avl.py::test_review_not_enough_data`, Docker (PLANNED) |
| SK-AVL-R008 | Guard rail "hours and breaks are hard limits": no slot falls outside the confirmed hours or inside a break, whatever the model text says | replay `tests/fixtures/dma-mesh/avl-week-1-slots.json`, Docker |
| SK-AVL-R009 | Guard rail "holds expire": a hold without `expiresAt` is not emitted; an expired hold is not shown as held | `pytest .../test_skill_avl.py::test_holds_carry_expiry`, Docker (PLANNED) |
| SK-AVL-R010 | Guard rail "travel buffer always added": every slot carries its area buffer; an area with no buffer yields no slot and one question | replay `tests/fixtures/dma-mesh/avl-area-without-buffer.json`, Docker |
| SK-AVL-R011 | Executor: holds are recorded, released on time and moved on cancellation as `booking_holds` rows in the Business Platform Contact Book (the owner's own calendar is not integrated at launch, ADR-069 decision 5, PROPOSED), and slots reach enquirers through skill 7b. **BLOCKED:** E4 (`booking.hold`, `.cancel`; executors pack section 6) is designed and not built; the `booking_holds` table (group J) is not built; offers to enquirers wait for the inbox (step 7), consent and a send route (gaps GAVL-1, GAVL-2, GAVL-5) | executor conformance test of the future pack, .NET Docker runner (BLOCKED) |
| SK-AVL-R012 | Appointment slots are not publish slots: no output carries `SLOT`, `preferredAt` or a channel, and `SlotPlanner` is never invoked | `pytest .../test_skill_avl.py::test_not_a_publish_slot`, Docker (PLANNED) |
| SK-AVL-R013 | Readiness gate: with no availability, no buffer or no places the result is `NOT_READY` with the plain reason and the first question; `CAPTURE_AVAILABILITY` is the operation that collects them and is not gated | replay `tests/fixtures/dma-mesh/avl-day-1-capture.json`, Docker |

#### 11. Gaps and open decisions

| # | Gap | Owner |
|---|---|---|
| GAVL-1 | **No calendar source.** Pack C has none; pack H has no Google Calendar connector; the booking add-on is P8 (proposed). **DECIDED 2026-12-10 (Business Architect, record section 7.1, an acceptance condition; Enterprise Architect, record section 3.2e):** the skill sees only the bookings the owner tells it, and says so plainly, so "no double-booking" holds only for those; the owner's own calendar is not integrated at launch and the booking record is BP `booking_holds` (GP8-4) | Enterprise Architect |
| GAVL-2 | **Executor.** E4 (`booking.hold`, `.confirm`, `.cancel`) is designed in the executors pack section 6 under ADR-069 (PROPOSED) and not built; no operation writes to the owner's own calendar. SK-AVL-R011 stays BLOCKED. Reminders go out only through E5 or E2 with consent. No Thread Catalog unit is needed for E4 (WG4-9) | Platform IT Expert (build); Enterprise Architect |
| GAVL-3 | The sequencing lists group K for AVL. Pack K plans publish slots per channel (`SlotPlanner`, `schedule_bookings`, publishing caps and quiet window); no pack defines an appointment slot or a hold object (where holds live is decided: BP `booking_holds`, GP8-4) | Chief Solution Architect with the Platform Architect |
| GAVL-4 | Travel time: no map source and no ADR; the data's open item "whether to use a map service" is undecided; the data's fix "area-based buffers learned from past trips" needs trip records no pack stores (the ledger keeps metrics, not trips). This pack uses the owner's stated buffer per area; **DECIDED 2026-12-10 (Business Architect, record section 7.1, an acceptance condition):** the owner states her hours and travel buffers | Enterprise Architect (technology choice); Business Architect |
| GAVL-5 | The data journey "Week 1: offers slots to enquirers" needs skill 7b and the inbox (step 7), consent and a send route; at step 5 the slot plan reaches the owner only. Reminders need consent (WG4-3) | Founder (release order); Enterprise Architect |
| GAVL-6 | Data `USES` and `INPUTS` have no AVL entry; the sequencing groups (Fc, Fp, G, H, K, N) are derived. `context.read` has no availability kind (WG4-6) | Enterprise Architect; Chief Solution Architect |
| GAVL-7 | No event for a slot kept or missed (WG4-7); `booked` only | Enterprise Architect |
| GAVL-8 | Candidate skill: **ACCEPT WITH CONDITIONS by the Business Architect on 2026-12-10** (BA section 7.1; the conditions are GAVL-1 and GAVL-4 and the 7b dependency on `any [AVL, P8]`); the Founder-in-role's confirmation is not yet recorded. The data risk "owner forgets to update" has a platform answer in pack N (`NUDGE`), not in the skill | Founder (confirms); Business Architect |
| GAVL-9 | Also depends on WG3-5, WG3-9, WG3-11, WG3-14, WG3-15, WG4-1, WG4-3, WG4-5, WG4-9, WG4-12 | see section 5 |

## 7. Requirement Count

| Skill | Rows | IDs | Blocked rows |
|---|---|---|---|
| 2 | 15 | SK-2-R001 to SK-2-R015 | R012 (executors for non-Facebook channels; Instagram waits for WC-218) |
| 6 | 14 | SK-6-R001 to SK-6-R014 | R012 (Google profile executor E1, Google connection and verification) |
| 15 | 15 | SK-15-R001 to SK-15-R015 | R012 (`email.send` executor E2, provider, consent source) |
| B | 14 | SK-B-R001 to SK-B-R014 | R012 (send route, consent source, feedback event) |
| P8 | 13 | SK-P8-R001 to SK-P8-R013 | R011 (booking and payment executor E4, merchant model, counsel) |
| CMP | 15 | SK-CMP-R001 to SK-CMP-R015 | R012 (boost executor E3 and accounting) |
| AVL | 13 | SK-AVL-R001 to SK-AVL-R013 | R011 (hold executor E4, `booking_holds`, inbox) |
| **Total** | **99** | Identifiers are unique across all skill packs | 7 blocked |

## 8. Stops

Stop and raise a blocker (to the Enterprise Architect, then the Founder) if any design:

| # | Stop condition |
|---|---|
| ST-1 | lets a skill post, reply, send, book, take or hold a payment, hold customer money, or spend (including the boost), or designs an executor inside a skill; or lets money pass through WAOOAW for the owner's customers |
| ST-2 | enables any boost, or lets CMP pause, change or authorize ad spend, before the Founder accepts the reading of C-056 (memo section 4), counsel answers CB-1 to CB-6, viewer access is verified, the ceiling counts the grant and the E3 executor is built and enabled; or makes a boost eligible for a standing rule |
| ST-3 | sends, or proposes a send, to a customer with no live consent entry; or treats a missing consent source as consent (the default is `HOLD_FOR_OWNER`, no send) |
| ST-4 | puts a rupee amount, price, discount, deposit, reward, cap, stop threshold, slot length, buffer or frequency in a skill, a prompt layer, a fixture or a proposal that the owner or a Founder setting did not give |
| ST-5 | selects an unverified source (`google.business_profile`, `meta.page_insights`, `competitor.public`, `instagram.public_profile`, `facebook.page_public`, `meta.ad_library`, `search.local_results`), or scrapes behind or around a login, or invents a calendar, map, email, booking or payment source |
| ST-6 | weakens a guard rail: automates a review reply, gates or incentivises a review or feedback ask, omits an unsubscribe line, claims sender readiness the owner has not confirmed, offers a slot outside the owner's hours or without a buffer, reports a `not_enabled` policy check or an unavailable consent source as passed, or marks a counsel-dependent behaviour reviewed |
| ST-7 | lets a skill send a free-form prompt, choose its model, name `L1` or `L2`, hold a credential or an account number, write a result or an observed fact, return final prose to the owner instead of an `OwnerMessage`, return a non-empty `sideEffects`, or call a tool outside the nine |
| ST-8 | releases CMP or AVL to an owner before the Founder accepts them as skills, or releases any skill of this wave to an owner for a behaviour whose gap names a missing executor, consent source or Google gate without the decision named there |
| ST-9 | adds an operation, proposal kind or `context.read` kind outside the closed lists (`OPERATIONS`, `AgentProposable`, `ContextReadArgs`) without the decision named in WG3-3, WG3-8 or GCMP-3 (a new proposal kind needs an addendum to ADR-071, PROPOSED), or uses pack K's publish `SlotPlanner` for an appointment slot |
