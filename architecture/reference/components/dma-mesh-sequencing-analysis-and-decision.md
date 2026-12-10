# DMA Mesh: Sequencing Alternatives And The Decision

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (exception 5) |
| Status | **DECISION BY THE CHIEF SOLUTION ARCHITECT, for the Founder's review.** Documentation only. It supersedes the "Plan In One Screen" of [dma-mesh-mvp-and-work-contract-plan.md](dma-mesh-mvp-and-work-contract-plan.md) (posting-first); that plan's sections 6 (execution instructions), 7 (outside clocks) and 8 (simulation method) still stand |
| Why | The Founder: the plan paid attention to a small part (publishing) and not to the 42 skills, the blueprint and the classes already built as artifacts. A sequencing choice has to be argued against alternatives, not offered for approval |
| Method | The 42 skills, their services and their prerequisites come from `strategy/dma-brainstorm/skills-data.js` (`INV`, `USES`, `NEEDS`, `ANY`). A skill needs the API groups of the services it uses (the mesh blueprint's rule), plus the tool loop, context, inference, ledger and credit guard. **A skill is ready only when its groups are delivered and the skills it needs are ready** (`NEEDS`, and one of each `ANY` group). Row counts are pack requirement rows. The analysis ran in Docker (`node:22-alpine`) |
| Correction made while writing the skill packs | The first version of this analysis ignored the skill-to-skill prerequisites and claimed **19** skills ready after two contracts. The skill-pack session for wave 2 found that skills such as 10 (needs the website skill P7), 12, P4 (needs Google Business Profile, skill 6) and 9 (needs a connected channel skill) cannot be released that early. With the prerequisites counted the figure is **9**, and the best later order changed. Both are corrected below |
| Second correction, from the last four skill packs | Skills 15 (email) and B (feedback) send to the owner's customers, so they need consent, which arrives only with the inbox: they move from the publishing hands to the inbox step. Skill CMP needs a channel skill (4, 5, 11 or 15), so it moves to the pictures step. Result: 19 skills ready after the hands (not 22), 35 after pictures (not 37), 42 after the inbox. The order of steps is unchanged and still the best of the eight valid orders (2,001; the first drafts score 1,370) |
| Honest limits | The skill-to-group map is the Enterprise Architect's services map plus my rule and must be confirmed in each skill pack. "Ready" is platform readiness; the skill content is built from the skill packs (section 6) |

## 2. Decision

**Build the skill engine and the owner memory and loop first, then release the nine skills that depend on nothing else, then add the doing capabilities in the order that releases the most skills per row: trusted approval for publishing, rules and scheduler, publishing hands, pictures, conversations.** After two platform contracts (137 rows) **9 of the 42 skills are ready (7 of the 18 Starter skills)**, 8 of them needing nothing from an outside party beyond the owner and public data; after the publishing hands (238 rows) 19 are ready; after pictures 35; after the inbox all 42.

## 3. The Finding That Was Missing

| Fact | Source |
|---|---|
| Only **3 of 42 skills have code** (guard rails only), 4 have a contract, 19 a specification and 16 are proposals | `skills-data.js` status of each skill |
| The DMA image registers **9 operations** for three trial skills, drafts and a digest | `src/digital-marketing-agent/digital_marketing/adapter.py` `OPERATIONS` |
| The 13 build packs describe the **mesh**. **No pack yet specifies a skill**: its operations, tools, proposal types, prompt layers, goal measure and improve step | the packs, the handover |
| Skills depend on other skills: **38 of the 42** have a required prerequisite skill, and 12 also need one of a group (a connected channel skill, for example). Analytics (9) needs at least one of Instagram, Facebook, Google profile or WhatsApp in place | `NEEDS` and `ANY` in the skill data |
| 22 of 42 skills need no publishing, scheduling, media or inbox group, but only 9 of them have no prerequisite skill that needs one | analysis |
| **No common conversation layer exists.** The owner's conversation resolves to one skill or raises `CONVERSATION_SKILL_SELECTION_REQUIRED`; the voice is a prompt layer plus a late check; the Enterprise Architect's `lang` service (Marathi, Hindi, English) is mapped to no group. Without it 42 skills would each pick their own tone and none would know what the owner should do next. **Added by the Founder's direction as group O, built in the engine** ([pack O](dma-group-o-conversation-layer-build-pack.md)) | Founder, 2026-12-10; `ConversationService.ResolveChannelSkillAsync` |

The real roof is the skills, and the previous plan covered neither them nor the order in which they unlock.

## 4. Alternatives Analysed

Measure: **skills waiting.** For each contract in order, the number of skills already ready when it starts, multiplied by its rows, summed. Higher is better. Every skill needs the improvement ledger.

| # | Alternative | Order | Skills ready after each step | Score | Verdict |
|---|---|---|---|---|---|
| A | **Posting first** (my last plan) | Foundation, brain, trusted approval, posting, pictures, inbox, learning | 0 until the ledger lands last, then 42 | **0** | Rejected: every skill ends in Improve; Instagram cannot post without pictures; none of the skills is ready until the end |
| B | **One contract per delivery-path slice** (the first drafts) | Spine, know and set up, stay visible, enquiries | 0, 9, 35, 42 | **1,370** (credited with the ledger in the spine; as written 0) | Rejected: the spine carries the publishing machinery before any skill runs |
| C | **All 14 groups first, then skills** | Every group, then the skills | 0 until the end | **0** | Rejected: longest time to customer value |
| D | **One skill family at a time, end to end** | For example all of "Be found", then "Stay visible" | not scored | n/a | Rejected: families depend on each other (for example 9 needs a channel skill) and each rebuilds the shared parts |
| **E** | **Engine and memory first, the nine free skills, then the doing capabilities by skills released per row** | Engine, memory, trusted approval, rules and scheduler, hands, pictures, inbox | 0, **9**, 9, 9, **19**, **35**, 42 | **2,001** (best of the eight valid orders; worst 1,374) | **Chosen** (46 percent above the first drafts) |

Putting the rules and the publishing hands before pictures beats putting pictures first (2,001 against 1,907), because many skills need a connected channel skill (Google profile, Facebook, email) that only the publishing hands provide. Instagram itself needs pictures, so it is released with them; the pipeline is proven on Facebook text first.

## 5. What The Decision Delivers, Step By Step

Rows are pack requirement rows. "Newly ready" lists skills that become ready at that step (running total in brackets).

| Step | Platform contract | Stack | Rows | Skills newly ready |
|---|---|---|---|---|
| 1 | **Skill engine:** tool loop, governed inference, **the conversation layer (router, one voice, direction, language)**, credit guard, observation, settings, catalogue, fixtures, fetch worker | Python and Terraform | 89 | none (0) |
| 2 | **Owner memory and loop:** Graph version move, connection facts and Meta scope step, context read, the improvement ledger, owner digest, approval core | Business Platform .NET | 64 | **9 (9)**: 0, 1, 1b, 13, 18, P9, P10, TH, OFR |
| 3 | **Trusted approval for publishing:** engine hardening and the artifact, evidence and scope acts | .NET | 39 | none (9) |
| 4 | **Rules and scheduler:** policy checks, slot planning, the scheduler runtime | .NET and Python | 39 | none (9) |
| 5 | **Publishing hands:** the publish pipeline, Facebook first, the Google profile and booking executors | .NET | 23 | **10 (19)**: 21, 2, 6, P4, P8, 9, P1, 20, 19, AVL |
| 6 | **Pictures (studio):** media with the scanner, asset store, Instagram, the ads and boost executor | Python and Terraform | 28 | **16 (35)**: 4, 5, 8, P6, 10, 10b, P7, 11, 11b, 11c, 12, SP, SB, BR, PR, CMP |
| 7 | **Inbox and contact book** (the owner's customers' enquiries): inbox, contact book, lead case, the email and messaging executors, consent | .NET | 16 | **7 (42)**: 7, 7b, 16, P5, LDS, 15, B |

## 6. Skills: Specified In Three Packs, Delivered By Readiness

The skill packs follow the template [dma-skill-pack-template.md](dma-skill-pack-template.md). They are written in three files by family so each skill is specified once; **delivery follows readiness**, not the file.

| Skill pack file | Skills specified |
|---|---|
| [wave 1](dma-skills-wave-1-pack.md) (know where I stand) | 0, 1, 1b, 13, 21, P9, P10 |
| [wave 2](dma-skills-wave-2-pack.md) (see what works, and be found) | 9, P1, 12, 10, 10b, 20, P4 |
| [wave 3](dma-skills-wave-3-pack.md) (plan, offers, add-ons) | TH, SP, OFR, 18, 19 |
| [wave 4](dma-skills-wave-4-pack.md) (calendar, Google profile, email, feedback, booking, campaign, availability) | 2, 6, 15, B, P8, CMP, AVL |
| [wave 5](dma-skills-wave-5-pack.md) (Instagram, Facebook, website, ads, audiences, creative optimisation) | 4, 5, P7, 11, 11b, 11c |
| [wave 6](dma-skills-wave-6-pack.md) (video, creators, storyboard, brand kit, print) | 8, P6, SB, BR, PR |
| [wave 7](dma-skills-wave-7-pack.md) (WhatsApp, lead conversations, lifecycle, reputation, lead sources) | 7, 7b, 16, P5, LDS |
| [executors pack](dma-executors-pack.md) (Google profile, email, ads and boost, booking and payment, replies and WhatsApp; 73 requirements) | needed by the skills above |

| Delivered with | Skills | Packs available |
|---|---|---|
| WC-214, after the owner memory and loop | 0, 1, 1b, 13, 18, P9, P10, TH, OFR (**9**) | all specified |
| WC-217, the publishing hands | 21, 9, P1, 20, P4, 19, 2, 6, P8, AVL (**10**) | all specified; executors E1 Google profile and E4 booking specified |
| WC-218, pictures | 10, 10b, 12, SP, BR, SB, 8, P6, PR, 4, 5, P7, 11, 11b, 11c, CMP (**16**) | all specified; executor E3 ads and boost specified |
| WC-219, inbox | 7, 7b, 16, P5, LDS, 15, B (**7**) | all specified; executors E2 email and E5 messaging specified |

**All 42 skills are specified (608 requirements in seven skill packs) and five executors are specified (73 requirements); the Enterprise Architect and Business Architect decisions of 2026-12-10 are applied to them.** What remains owed is listed in section 11.

## 7. Contract List After The Decision

| # | Contract (one pull request) | Stack | Delivers |
|---|---|---|---|
| 1 | Skill engine, with the conversation layer | Python, Terraform | step 1 |
| 2 | Owner memory and loop | .NET | step 2 |
| 3 | First-release skills (nine) | DMA image | skills of step 2 |
| 4 | Trusted approval for publishing | .NET | step 3 |
| 5 | Rules and scheduler | .NET, Python | step 4 |
| 6 | Publishing hands, two executors and the 10 skills they release | .NET, DMA image | step 5 |
| 7 | Pictures, the ads executor and the 16 skills they release | Python, DMA image, Terraform | step 6 |
| 8 | Inbox and contact book, two executors, environment readiness and the 7 skills they release | .NET, Terraform, DMA image | step 7 |

Contracts 1 and 2 are sequential; 3 and 4 can follow contract 2 in parallel (different stacks and files). Contracts 6 to 8 contain rows blocked on owed skill packs; those rows are added to the ledger when the Founder accepts the pack. The Graph move is the first story of contract 2 and has the 2027-01-02 split rule. Every contract carries the Execution Instructions (analyse and club first, implement all stories, one Docker pass at the end, no local pre-checks, no watching).

## 8. Risks Of This Decision (and what I did about them)

| Risk | Treatment |
|---|---|
| The skill content (42 skills) is unplanned volume | All 42 skills are specified in seven packs (608 requirements) plus an executors pack (73), with the architect decisions applied; the work is now volume to build, not volume to design |
| Only nine skills are customer-visible after two contracts, and they give proposals only | Stated plainly; it is the cost of the dependency order. The nine are the on-ramp: profile, research, set-up, repair, competitor view, themes, offers |
| The approval split (core for advisory, publishing for artifacts) is my reading of pack F | Row classification in section 10; confirm at authorization |
| The skill-to-group map is derived | Checked per skill in the packs; the wave 2 session already found five groups the map omitted (H for some skills, I for claims) |
| Pictures come after the publishing hands but have the longest outside lead time | The outside clocks start now (plan section 7); the step order moves the score by about 9 percent |

## 9. The Skills, Release Step And Prerequisites

Release step is the step of section 5 at which the skill is ready. "Groups" are those beyond the always-on A, B, D, L, M and O (the conversation layer). "Needs" are skill prerequisites from the skill data (`any [..]` means one of the group).

| Step | Skill | Fam | Depth S/R/W | Groups | Needs | Gate class | Today |
|---|---|---|---|---|---|---|---|
| 2 | 0 Customer profiling | F1 | F/F/F | C, Fc, H, N | none | owner and public data | code |
| 2 | 1 Market research and maturity | F1 | F/F/F | C, Fc | 0 | owner and public data | code |
| 2 | 1b Account health and set-up | F1 | F/F/F | C, Fc, H | 0 | outside party | spec |
| 2 | 13 Competitive intelligence | F1 | N/N/F | C, Fc | 0, 1 | owner and public data | spec |
| 2 | 18 Agency operations | F8 | A/A/A | Fc, N | 0 | owner and public data | spec |
| 2 | P9 Presence builder | F2 | B/B/B | Fc, N | 0 | owner and public data | prop |
| 2 | P10 Presence repair | F2 | B/B/B | C, Fc, H | 0, 1b | owner and public data | prop |
| 2 | TH Campaign and theme engine | F3 | L/F/F | C, Fc | 0, 1 | owner and public data | spec |
| 2 | OFR Offer and pricing advisor | F4 | N/L/F | C, Fc | 0, 1 | owner and public data | prop |
| 5 | 21 Quarterly strategy review | F1 | N/N/F | Fc, N | 9 | owner and public data | spec |
| 5 | 2 Content calendar and production plan | F3 | L/F/F | Fc, Fp, G, I, K | 0, 1, TH, any 1b/P9/P10 | owner and public data | code |
| 5 | 6 Google Business Profile | F2 | L/F/F | C, Fc, Fp, G, H, I, K | 0, any 1b/P9/P10 | outside party | spec |
| 5 | P4 Listings and citations | F2 | N/L/F | C, Fc, H | 6 | outside party | prop |
| 7 | 15 Email marketing | F5 | N/L/F | Fc, Fp, G, I, J, K | 0 | owner and public data | spec |
| 7 | B Feedback and referral | F5 | N/N/F | Fc, I, J, N | 15, any 7/15 | owner and public data | spec |
| 5 | P8 Booking, payment and catalogue | F5 | N/N/A | Fc, Fp, G, H | 0 | outside party | prop |
| 5 | 9 Performance analytics | F6 | L/F/F | C, Fc, H, N | 0, any 4/5/6/7 | owner and public data | contract |
| 5 | P1 Revenue attribution | F6 | N/F/F | C, Fc | 9 | owner and public data | prop |
| 5 | 20 Crisis communications | F7 | A/A/F | C, Fc, N | any 4/5/6 | owner and public data | spec |
| 5 | 19 Multi-location management | F8 | A/A/A | Fc, H | 6 | owner and public data | spec |
| 6 | CMP Campaign manager | F4 | N/F/F | C, Fc, I, N | TH, any 4/5/11/15 | owner and public data | prop |
| 5 | AVL Availability and travel planner | F4 | N/L/F | Fc, Fp, G, H, K, N | 0 | owner and public data | prop |
| 6 | 4 Instagram content and publishing | F3 | L/F/F | E, Fc, Fp, G, H, I, K | 2, any 1b/P9/P10 | outside party | contract |
| 6 | 5 Facebook Page management | F3 | L/F/F | E, Fc, Fp, G, H, I, K | 2, any 1b/P9/P10 | outside party | contract |
| 6 | 8 Video and visual content | F3 | L/F/F | E, Fc, I | 2, SB, BR | outside party | contract |
| 6 | P6 Creator and referral engine | F3 | N/N/F | E, Fc, Fp, I, K | any 4/5 | owner and public data | prop |
| 6 | 10 Local SEO | F2 | N/L/F | C, Fc | 1, P7 | outside party | spec |
| 6 | 10b Generative engine optimisation | F2 | N/N/F | C, Fc | 10 | owner and public data | spec |
| 6 | P7 Website development | F2 | N/L/F | E, Fc, Fp, G | 0 | owner and public data | prop |
| 6 | 11 Paid advertising | F4 | L/F/F | E, Fc, Fp, G, H, I, K | 0, any 4/5, any 9/P1 | outside party | spec |
| 6 | 11b Customer match and audiences | F4 | N/N/F | Fc, H, I | 11 | owner and public data | spec |
| 6 | 11c Dynamic creative optimisation | F4 | N/N/F | E, Fc | 11 | owner and public data | spec |
| 6 | 12 Conversion optimisation | F6 | N/N/F | C, Fc | P7, 9 | owner and public data | spec |
| 6 | SP Screenplay and narration writer | F3 | N/F/F | Fc | TH, BR | owner and public data | prop |
| 6 | SB Storyboard and preview maker | F3 | B/F/F | E, Fc | SP | owner and public data | prop |
| 6 | BR Brand identity kit | F2 | B/F/F | C, E, Fc | 0 | owner and public data | prop |
| 6 | PR Print and offline collateral | F3 | N/L/F | E, Fc, Fp, G | BR, 0 | owner and public data | prop |
| 7 | 7 WhatsApp business engagement | F4 | N/F/F | Fc, Fp, G, H, I, J, K, N | 0, 1b | outside party | spec |
| 7 | 7b Lead conversation management | F4 | N/F/F | Fc, Fp, G, H, I, J, K, N | 7, any 4/7, any AVL/P8 | outside party | spec |
| 7 | 16 Customer lifecycle | F5 | N/N/F | Fc, Fp, G, I, J, K, N | 7 | owner and public data | spec |
| 7 | P5 Reputation management | F5 | N/F/F | Fc, Fp, G, H, I, J, K | any 6/7 | owner and public data | prop |
| 7 | LDS Local lead sources | F4 | N/L/F | Fc, Fp, G, H, I, J, N | 0, P4 | owner and public data | prop |

`Fc` is the core of approvals (a proposal becomes an item the owner approves); `Fp` is the publishing part (artifact, evidence, scope act and the engine hardening). "Gate class" is "outside party" when the skill's readiness gate names Meta, Google, WhatsApp, counsel, a vendor, a payment or ad account, or a search console.

## 10. How Pack F Was Split For This Analysis

| Part | Pack F rows | Needed by |
|---|---|---|
| Core: a proposal is stored as an item, the owner approves it, window setting, withdraw, owner-only access, plain timeline, approval push | `GF-R007`, `R008`, `R009`, `R011`, `R012`, `R014` (6) | every skill |
| Publishing: artifact digest, evidence, scope act, expiry at publish, publish guard | `GF-R001` to `R006`, `R010`, `R013`, `R015` to `R025` (19) | skills that publish or send |

## 11. What I Do Next, In Order

1. Contracts re-cut, the conversation layer added to the engine, all 42 skill packs and the executors pack written (done).
2. Done on 2026-12-10: the Enterprise Architect batch 3 ([record](dma-mesh-ea-batch-3-2026-12-10.md), ADR-069 to ADR-071) and the Business Architect batch 2 ([record](dma-mesh-ba-batch-2-2026-12-10.md)) decided the open questions and the decisions are applied. What remains is Founder-only or outside: counsel, spend, registrations, provider conversations (the handover memo, section 9).
3. Then the pull request for the documentation work, as the Founder directed, after the handover memo.
