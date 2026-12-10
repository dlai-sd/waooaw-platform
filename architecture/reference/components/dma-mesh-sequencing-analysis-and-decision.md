# DMA Mesh: Sequencing Alternatives And The Decision

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (exception 5) |
| Status | **DECISION BY THE CHIEF SOLUTION ARCHITECT, for the Founder's review.** Documentation only. It supersedes the "Plan In One Screen" of [dma-mesh-mvp-and-work-contract-plan.md](dma-mesh-mvp-and-work-contract-plan.md) (posting-first); that plan's sections 6 (execution instructions), 7 (outside clocks) and 8 (simulation method) still stand |
| Why | The Founder: the plan paid attention to a small part (publishing) and not to the 42 skills, the blueprint and the classes already built as artifacts. A sequencing choice has to be argued against alternatives, not offered for approval |
| Method | The 42 skills and their services come from `strategy/dma-brainstorm/skills-data.js` (`INV`, `USES`, `NEEDS`). Each skill needs the API groups of the services it uses (the same rule as the mesh blueprint), plus the tool loop, context, inference, ledger and credit guard for every skill. A skill is **platform-ready** when every group it needs has been delivered. Row counts are the pack requirement rows. The analysis was run in Docker (`node:22-alpine`) |
| Honest limits | The skill-to-group map is the Enterprise Architect's services map plus my rule; it must be confirmed skill by skill in the skill packs. "Platform-ready" does not mean built: the skill content itself is not in any pack yet (section 3) |

## 2. Decision

**Build the skill engine and the owner memory and loop first, then deliver the skills in waves, and add the doing capabilities (approval for publishing, pictures, scheduling, publishing, conversations) behind them.** After two platform contracts (137 rows) **19 of the 42 skills (10 of the 18 Starter skills) are platform-ready**, and 16 of those 19 need nothing from an outside party beyond the owner and public data. Posting is one of the last steps, not the first.

## 3. The Finding That Was Missing

| Fact | Source |
|---|---|
| Only **3 of 42 skills have code** (guard rails only), 4 have a contract, 19 a specification and 16 are proposals | `skills-data.js` status of each skill |
| The DMA image registers **9 operations** for three trial skills, drafts and a digest | `src/digital-marketing-agent/digital_marketing/adapter.py` `OPERATIONS` |
| The 13 build packs describe the **mesh** (how DMA and the platform talk). **No pack yet specifies a skill**: its operations, the tools each uses, the proposal types it returns, its prompt layers, its goal measure and its improve step | the packs, the handover |
| **22 of 42 skills need no publishing, scheduling, media or inbox** at all: they observe, infer, explain, simulate and propose, and the owner approves | analysis below |

So the real roof is the skills, and the previous plan covered neither them nor the order in which they unlock. The skill content is the largest unplanned piece of work.

## 4. Alternatives Analysed

Measure: **skills waiting.** For each contract in order, the number of skills already ready when it starts, multiplied by its rows, summed. Higher is better (more skills available sooner per row spent). The upper bound, if every skill were ready at the start, is 11,634.

| # | Alternative | How it orders the work | Skills ready after each step | Score | Verdict |
|---|---|---|---|---|---|
| A | **Posting first** (my last plan) | Foundation, brain, trusted approval, posting, pictures, inbox, learning | 0, 0, 0, 0, 0, 0, then 42 only when the learning loop lands last | **0** | Rejected. Every skill ends in Improve, so none is complete until the loop exists; and publishing needs pictures for Instagram, which sit behind a scanner |
| B | **One contract per delivery-path slice** (the first drafts) | Spine, know and set up, stay visible, enquiries | 9 at 148 rows, 19 at 174, 37 at 264, 42 at 280 (credited with the ledger in the spine, although the drafts put it last; as written it scores 0) | **2,536** | Rejected. The spine carries the whole approval and publishing machinery before any skill runs; the know-and-set-up step then delays owner messages and connections |
| C | **All 14 groups first, then skills** | Build every platform group before any skill | 0 until the last group, then 42 | **0** | Rejected. Longest time to any customer value and the most unused code |
| D | **One skill family at a time, end to end** | For example all of "Be found", then all of "Stay visible" | Not scored: each family needs approval, memory and executors, so the shared parts are rebuilt or contested per family | n/a | Rejected. It duplicates the shared foundation and makes every family wait on outside parties |
| **E** | **Engine and advisory skills first, doing capabilities behind them** | Skill engine, owner memory and loop, then three skill waves, then trusted approval, pictures, rules and scheduler, publishing, conversations | **19 at 137 rows**, 19 at 176, 22 at 204, 27 at 243, 37 at 266, 42 at 282 | **3,344** (the best order of the eight valid orders; the worst is 3,071) | **Chosen** |

The later order matters little (3,071 to 3,344, about 9 percent): what decides the outcome is putting the engine, the owner memory and loop (including the ledger and the core of approvals) before everything else, and splitting the approval work into the part advisory skills need now and the part only publishing needs. The order of the last five steps is then set by outside lead times, not by score.

## 5. What The Decision Delivers, Step By Step

Rows are pack requirement rows. "Skills ready" counts skills that are platform-ready; the skill content for each comes in a skill wave (section 6).

| Step | Platform contract | Stack | Rows | Skills newly ready (running total) |
|---|---|---|---|---|
| 1 | **Skill engine:** tool loop, governed inference, credit guard, observation, settings and catalogue plumbing, fixtures, fetch worker | Python (PR, DMA, AIR, WBE) and Terraform | 73 | 0 (0) |
| 2 | **Owner memory and loop:** Graph version move, connection facts and the Meta scope step, context read, the improvement ledger, owner digest, proposal mapping and the owner's approval of proposals | Business Platform .NET | 64 | **19 (19)** |
| 3 | **Trusted approval for publishing:** the engine hardening (CE-1, CE-2, CE-3) and the artifact, evidence and scope acts | .NET (engine and Business Platform) | 39 | 0 (19) |
| 4 | **Studio:** pictures with the safety scanner, asset store | Python AIR and Terraform | 28 | 3 (22) |
| 5 | **Rules and scheduler:** policy checks, slot planning, the scheduler runtime | .NET and Python | 39 | 5 (27) |
| 6 | **Publishing hands:** the publish pipeline, Facebook first, then Instagram | .NET | 23 | 10 (37) |
| 7 | **Conversations:** inbox, contact book, lead case | .NET | 16 | 5 (42) |

## 6. Skills, In Waves, Each Tied To The Platform It Needs

The skill packs are **owed** (they are the next artifacts I write). Each wave is one or two contracts: a skill-content contract in the DMA image, paired with its platform step when the stack allows.

| Wave | Skills (id, name) | Ready after step | Outside party needed |
|---|---|---|---|
| 1 Know where I stand | 0 profiling, 1 market research and maturity, 1b account health, 13 competitive intelligence, 21 quarterly strategy review, P9 presence builder, P10 presence repair | 2 | 1b needs the owner's grants |
| 2 See what works, and be found (analysis) | 9 performance analytics, P1 revenue attribution, 12 conversion optimisation, 10 local SEO, 10b generative engine optimisation, 20 crisis communications, P4 listings and citations | 2 | 10, P4 need Google or Search Console access |
| 3 Plan, offers and add-ons | TH campaign and theme engine, SP screenplay writer, OFR offer and pricing advisor, 18 agency operations, 19 multi-location | 2 | none |
| 4 Pictures and previews | SB storyboard and preview, BR brand kit, 11c creative optimisation | 4 | none |
| 5 Campaign thinking and the rules | 8 video and visual, P6 creator and referral, 11b audiences, B feedback and referral, CMP campaign manager | 5 | 8 needs vendor accounts and counsel on likeness |
| 6 Visible and found, in action | 2 content calendar, 4 Instagram, 5 Facebook, 6 Google Business Profile, P7 website, 11 paid advertising, 15 email, P8 booking and payment, PR print, AVL availability | 6 | Meta review, Google verification, ad and payment accounts |
| 7 Win and keep customers | 7 WhatsApp, 7b lead conversations, 16 lifecycle, P5 reputation, LDS local lead sources | 7 | Meta messaging review, WhatsApp partner, counsel |

Waves 1 to 3 are 19 skills that need no publishing and no outside party except the owner, public data and, for three of them, her own account access. They are the first customer value, and they are the work the EA already designed in the walkthroughs (profiling, content, campaign, Google and reputation, lead handling, cost). The full per-skill table (platform groups, plan depth, gate, status) is in section 9.

## 7. Contract List After The Decision

| # | Contract (one pull request) | Delivers | Stack |
|---|---|---|---|
| 1 | Skill engine | step 1 | Python, Terraform |
| 2 | Owner memory and loop | step 2 | .NET |
| 3 | Skills wave 1: know where I stand (7 skills) | skill content, replay tests | DMA image |
| 4 | Skills wave 2: see what works, and be found (7 skills) | same | DMA image |
| 5 | Skills wave 3: plan, offers and add-ons (5 skills) | same | DMA image |
| 6 | Trusted approval for publishing | step 3 | .NET |
| 7 | Studio, with skills wave 4 | step 4 and 3 skills | Python, DMA image |
| 8 | Rules and scheduler, with skills wave 5 | step 5 and 5 skills | .NET, Python |
| 9 | Publishing hands, with skills wave 6 | step 6 and 10 skills | .NET, DMA image |
| 10 | Conversations, with skills wave 7 | step 7 and 5 skills | .NET, DMA image |

Contracts 1 and 2 are sequential; 3 to 5 follow contract 2 and can run in parallel with contract 6 (different stacks and files). The Graph move is the first story of contract 2 and has the 2027-01-02 split rule. Every contract carries the Execution Instructions of the previous plan (analyse and club first, implement all stories, one Docker pass at the end, no local pre-checks, no watching).

## 8. Risks Of This Decision (and what I did about them)

| Risk | Treatment |
|---|---|
| The skill content (about 42 skills) is unplanned volume | The skill packs are the next artifact; the number of rows is unknown until each skill is specified. A template of operations, tools, proposal types, prompt layers L3 and L4, goal measure, improve step and replay scenarios is used for each |
| The advisory skills give proposals only; the owner acts by hand until the doing capabilities arrive | Stated plainly to the Founder; this is the cost of putting 19 skills before any publishing |
| The approval split (core for advisory, publish for artifacts) is my reading of pack F | Row classification is in section 10; confirm against pack F when the contract is authorized |
| The skill-to-group map is derived | Checked per skill when its pack is written |
| Studio before rules and scheduler follows the score, but studio has the longest outside lead time (scanner, vendor, spend) | The order of steps 4 to 6 may change with the outside clocks; it moves the score by at most about 9 percent |

## 9. The Skills, Platform Steps And Gates

Format: step at which the skill is platform-ready | skill | family | plan depth Starter/Runner/Winner (F full, L lite, B built in, A add-on, N not in plan) | groups beyond the always-on A, B, D, L, M | gate class | status today.

| Step | Skill | Fam | Depth | Groups needed | Gate | Today |
|---|---|---|---|---|---|---|
| 2 | 0 Customer profiling | F1 | F/F/F | C, Fc, H, N | owner and public data | code |
| 2 | 1 Market research and maturity | F1 | F/F/F | C, Fc | owner and public data | code |
| 2 | 1b Account health and set-up | F1 | F/F/F | C, Fc, H | outside party | spec |
| 2 | 13 Competitive intelligence | F1 | N/N/F | C, Fc | owner and public data | spec |
| 2 | 21 Quarterly strategy review | F1 | N/N/F | Fc, N | owner and public data | spec |
| 2 | P4 Listings and citations | F2 | N/L/F | C, Fc, H | outside party | prop |
| 2 | 10 Local SEO | F2 | N/L/F | C, Fc | outside party | spec |
| 2 | 10b Generative engine optimisation | F2 | N/N/F | C, Fc | owner and public data | spec |
| 2 | 9 Performance analytics | F6 | L/F/F | C, Fc, H, N | owner and public data | contract |
| 2 | P1 Revenue attribution | F6 | N/F/F | C, Fc | owner and public data | prop |
| 2 | 12 Conversion optimisation | F6 | N/N/F | C, Fc | owner and public data | spec |
| 2 | 20 Crisis communications | F7 | A/A/F | C, Fc, N | owner and public data | spec |
| 2 | 18 Agency operations | F8 | A/A/A | Fc, N | owner and public data | spec |
| 2 | 19 Multi-location management | F8 | A/A/A | Fc, H | owner and public data | spec |
| 2 | P9 Presence builder | F2 | B/B/B | Fc, N | owner and public data | prop |
| 2 | P10 Presence repair | F2 | B/B/B | C, Fc, H | owner and public data | prop |
| 2 | TH Campaign and theme engine | F3 | L/F/F | C, Fc | owner and public data | spec |
| 2 | SP Screenplay writer | F3 | N/F/F | Fc | owner and public data | prop |
| 2 | OFR Offer and pricing advisor | F4 | N/L/F | C, Fc | owner and public data | prop |
| 4 | 11c Dynamic creative optimisation | F4 | N/N/F | E, Fc | owner and public data | spec |
| 4 | SB Storyboard and preview | F3 | B/F/F | E, Fc | owner and public data | prop |
| 4 | BR Brand identity kit | F2 | B/F/F | C, E, Fc | owner and public data | prop |
| 5 | 8 Video and visual content | F3 | L/F/F | E, Fc, I | outside party | contract |
| 5 | P6 Creator and referral engine | F3 | N/N/F | E, Fc, Fp, I, K | owner and public data | prop |
| 5 | 11b Customer match and audiences | F4 | N/N/F | Fc, H, I | owner and public data | spec |
| 5 | B Feedback and referral | F5 | N/N/F | Fc, I, N | owner and public data | spec |
| 5 | CMP Campaign manager | F4 | N/F/F | C, Fc, I, N | owner and public data | prop |
| 6 | 2 Content calendar and production plan | F3 | L/F/F | Fc, Fp, G, I, K | owner and public data | code |
| 6 | 4 Instagram content and publishing | F3 | L/F/F | E, Fc, Fp, G, H, I, K | outside party | contract |
| 6 | 5 Facebook Page management | F3 | L/F/F | E, Fc, Fp, G, H, I, K | outside party | contract |
| 6 | 6 Google Business Profile | F2 | L/F/F | C, Fc, Fp, G, H, I, K | outside party | spec |
| 6 | P7 Website development | F2 | N/L/F | E, Fc, Fp, G | owner and public data | prop |
| 6 | 11 Paid advertising | F4 | L/F/F | E, Fc, Fp, G, H, I, K | outside party | spec |
| 6 | 15 Email marketing | F5 | N/L/F | Fc, Fp, G, I, K | owner and public data | spec |
| 6 | P8 Booking, payment and catalogue | F5 | N/N/A | Fc, Fp, G, H | outside party | prop |
| 6 | PR Print and offline collateral | F3 | N/L/F | E, Fc, Fp, G | owner and public data | prop |
| 6 | AVL Availability and travel planner | F4 | N/L/F | Fc, Fp, G, H, K, N | owner and public data | prop |
| 7 | 7 WhatsApp business engagement | F4 | N/F/F | Fc, Fp, G, H, I, J, K, N | outside party | spec |
| 7 | 7b Lead conversation management | F4 | N/F/F | Fc, Fp, G, H, I, J, K, N | outside party | spec |
| 7 | 16 Customer lifecycle | F5 | N/N/F | Fc, Fp, G, I, J, K, N | owner and public data | spec |
| 7 | P5 Reputation management | F5 | N/F/F | Fc, Fp, G, H, I, J, K | owner and public data | prop |
| 7 | LDS Local lead sources | F4 | N/L/F | Fc, Fp, G, H, I, J, N | owner and public data | prop |

`Fc` is the core of approvals (a proposal becomes an item the owner approves); `Fp` is the publishing part (artifact, evidence, scope act and the engine hardening). "Gate class" is "outside party" when the skill's readiness gate names Meta, Google, WhatsApp, counsel, a vendor, a payment or ad account, or a search console.

## 10. How Pack F Was Split For This Analysis

| Part | Pack F rows | Needed by |
|---|---|---|
| Core: a proposal is stored as an item, the owner approves it, window setting, withdraw, owner-only access, plain timeline, approval push | `GF-R007`, `R008`, `R009`, `R011`, `R012`, `R014` (6) | every skill |
| Publishing: artifact digest, evidence, scope act, expiry at publish, publish guard | `GF-R001` to `R006`, `R010`, `R013`, `R015` to `R025` (19) | skills that publish or send |

## 11. What I Do Next, In Order

1. Write the skill pack template, then the skill packs of waves 1 to 3 (19 skills), reading each skill's journey in `skills-full-a.js` to `skills-full-d.js`, the walkthrough pages, and the prompt stacks. Each skill pack carries its operations, tool use, proposal types, goal measure, improve step and replay scenarios, with one test per requirement.
2. Re-cut the contracts and ledgers from section 7 (replacing the nine drafts and the posting-first plan) and update the handover memo.
3. Then the packs of waves 4 to 7 as their platform steps approach.
