# The DMA Expertise Engine: business paper, thinking and high-level design

**Status: proposal for Founder validation. Not a Work Contract, not an ADR, no change to `ROADMAP.md`.** Written 2026-12-21 by the Platform IT Expert after the Founder's review of the sixth attempt at the trial conversation. It builds on [customer-digital-presence-vision-note-2026-11-24.md](customer-digital-presence-vision-note-2026-11-24.md) and the 9 December pages in [dma-brainstorm/](dma-brainstorm/) (see `profiling-walkthrough.html`). Statements marked *(verify)* are not yet checked.

---

## Part 1. The business

**What WAOOAW sells.** Digital professionals that a business employs under constitutional governance: they act inside a scope the customer approved, with evidence, limits and an Emergency Stop. The first professional is the Digital Marketing Agent (DMA).

**Who buys.** The owner of a small local business in India: a beauty artist in Viman Nagar, a dentist, a restaurant owner, a cooperative bank branch. They have no marketing team and no time. They must never do technical work; their only steps are to talk, to consent and to approve.

**How the money works.**

| Item | Fact |
|---|---|
| Entry | A free 14-day trial. The trial is preview-only: no spend, no posting, no account change. |
| Package | Starter is about 2,000 rupees a month including GST (Founder decision 2026-11-20); Runner and Winner sit above it. |
| The score sizes the package | The maturity score recommends a package; it never excludes a customer. |
| Cost of one conversation turn | About 17 paise with today's model (Demo measurement), inside a 200-rupee trial allowance. |

**Why customers will pay, and why they will not.** A small owner pays for an expert who understands their business and tells them, in plain words, what to fix first. They leave when the first conversation feels like a form, a robot or a stranger. The trial conversation is therefore not a feature: it is the sales call, the diagnosis and the proof of the AI-native promise in one place.

**The moat.** Any competitor can call a model. WAOOAW's difference is (1) the constitution that bounds what the agent may do, (2) domain expertise that gets better with every customer of a domain, and (3) honest evidence. Only (2) is missing from the experience today, and it is the part the customer feels.

## Part 2. The problem, honestly

Six attempts at "make the model talk to the customer" each fixed plumbing and each left the Founder with an experience that did not feel expert. What the evidence shows:

| Finding | Evidence |
|---|---|
| The jigsaw is a form. Its pieces are fields (name, where, what we offer, who, why...). Filling a field teaches the customer nothing and tells us nothing about marketing maturity. | `contracts/domain-packs/beauty_artist.induction.v1.json` (pieces such as rival, near, praise, fee), the tile list in the conversation scenarios |
| The model is used as a parser. It turns words into tiles; fixed templates speak ("You told me: ... I cannot see ... on any public page, so I need to ask"). | Founder transcript 2026-12-21; `planner-declaration.v1.json` line 202 |
| The expertise layers designed on 9 December were never built. Of the four layers (house rules, marketing doctrine, domain pack, skill prompt) the agent holds 45 short skill prompts, 2 domain prompts (beauty, agency) and four thin domain packs (beauty, dental, restaurant, general). No house-rules or doctrine layer was found in the agent's contracts *(verify in AI Runtime)*. | `src/digital-marketing-agent/contracts/prompt-layers`, `contracts/domain-packs` |
| When the model is unavailable the customer silently gets the template voice, and nothing tells the Founder. The 2026-12-21 conversation ran on rules for three turns because the trial's allowance refused the call. | Runtime log "Trial model call skipped: no allowance (CapReached)" |
| Tests judged tile placement, never whether the conversation sounded like an expert. | Scenario harness |

**Root cause in one sentence:** we built the delivery of a model call, not the expertise the model is meant to carry.

## Part 3. High-level thinking

1. **Expertise is acquired by conditioning, not by training.** A video generator is one strong general model steered by a description of what to make. The DMA is the same: one general model, steered by layered expertise. We do not train a model per business type; we write, generate and improve the steering.
2. **The maturity model is the spine.** The nine dimensions of the 24 November note (profile, posting rhythm, content performance, enquiries, booking readiness, website and local SEO, reviews, monitoring, AI-search readiness), each 0 to 5 with evidence, confidence and a correction path. The conversation exists to place the business on that map.
3. **Domain conditioning.** What "good" looks like differs: a beauty artist wins on portfolio, trust, bridal seasons and word of mouth; a restaurant on discovery, reviews and peak hours; a cooperative bank on trust, rules and member retention. Each business type gets a domain pack: vocabulary, seasons, price bands, channels, rivals, allowed claims and benchmark levels. The model drafts a pack for a new type, grounds it in public evidence, deterministic checks validate it, and every customer in that domain corrects it.
4. **Investigate, do not interrogate.** Observe the public footprint first. Then ask the question that most reduces uncertainty about a maturity gap, and say what we now believe ("You look strong on trust and weak on being found; is that right?"). The customer confirms or corrects. Only exceptions are asked about.
5. **Gap to plan.** The gap is the distance from the customer's level to the domain's benchmark. The plan is the few moves with the best impact for the least effort, tied to the owner's goal and capacity. A first plan sketch appears early; it is the reward that makes the owner finish the picture.
6. **Gamification that lasts.** Self-determination research: competence (I learn something about my business), autonomy (I choose the next piece) and relatedness (I feel understood) sustain engagement; points and badges erode it. A jigsaw piece reveals an insight, shows progress toward a plan, costs one small answer, and is easy to correct. The model phrases each question as a move in the game.
7. **Token economy.** Static layers (house rules, doctrine, domain pack, skill prompt) come first and are cached; the per-turn brief is small (only what is missing, doubtful or just said, plus the last few messages); one model call writes the reply and reads the facts; a second call runs only for an exception. A trivial turn ("yes") needs no call.
8. **Never fail silently.** Every turn records whether the model or the rules answered, and why. A degraded conversation is visible to the Founder and honest to the customer, and its wording is still natural.

## Part 4. Very high-level design

```
                       ┌─────────────────────────────────────────────┐
  Expertise Compiler   │ L1 House rules  (constitution, fixed)       │
  (offline, versioned) │ L2 Marketing doctrine (fixed, cached)       │
                       │ L3 Domain pack  (drafted by model, grounded,│
                       │    validated, improved per customer)        │
                       │ L4 Skill prompt (task, questions, outputs)  │
                       └──────────────────────┬──────────────────────┘
                                              │ cached prefix
  Customer ── message ─▶ Conversation Engine (per turn)
                          1 Observe    public evidence, what is already known
                          2 Believe    maturity state: dimension, level, confidence
                          3 Choose     next move by value of information and effort
                          4 Compose    ONE model call: reply + facts + concerns
                          5 Verify     agent checks facts (place, name, evidence)
                          6 Record     ledger, model-or-rules marker, cost
                                              │
              Maturity and Plan engine ◀──────┘  gap vs benchmark, ranked moves,
                          │                       package sizing (Starter/Runner/Winner)
                          ▼
              Jigsaw: a view of the maturity state (a piece is a capability, not a field)
```

| Part | New or reused | Note |
|---|---|---|
| Constitutional shell, spend allowance, signed model pass, evidence | Reused (WC-221 to WC-223) | Unchanged. |
| Skill prompts, domain packs, benchmarks, goal ladder | Reused and deepened | 45 skill prompts and four packs exist; they are thin and not driven by one engine. |
| Maturity model and score | Designed (11-24 note), partly built | Becomes the spine of the conversation. |
| L1 house rules, L2 doctrine | New | Fixed and cached; changed only by the constitutional process. |
| Expertise Compiler for new business types | New | Drafts a pack from model knowledge plus observed public evidence; deterministic validation; replay against synthetic customers before it goes live. |
| Conversation Engine (one reply-and-read call, value-of-information choice) | New | Replaces the template voice. The agent keeps all verification authority. |
| Quality harness | New | Replays whole transcripts per domain with synthetic customers; a judged naturalness score; asserts the model answered each turn. |

## Part 5. How we will know it works

| For the customer | For the Founder |
|---|---|
| Within five turns the owner hears a view of their business that they recognise or correct. | A trial-to-hire conversion figure per domain. |
| No question comes back in the same words; no complaint is filed as a fact. | The share of turns answered by the model, with the reason for every miss. |
| An early plan sketch appears before the picture is complete. | Cost per conversation against the allowance, per domain. |
| The owner can finish in one sitting without feeling interrogated. | A new business type goes live from a drafted pack in days, not a build. |

## Part 6. Risks and open decisions

- **Invented expertise.** A drafted domain pack can be confidently wrong. Mitigation: grounding in observed evidence, deterministic validation, benchmark checks, replay, and the correction path. Who owns a domain pack's approval is a Founder decision *(verify against the 9 December rule-set ownership decision)*.
- **Cost.** A richer first call costs more tokens; caching the static layers and keeping the brief small keeps a turn near today's cost *(verify by measurement)*.
- **Scope.** This is a redesign of the conversation, not a patch. It needs its own Work Contract, and it touches the agent, the Professional Runtime and the web board.
- **Decisions needed.** (1) Approve the maturity model as the jigsaw's spine. (2) Approve the Expertise Compiler's validation and ownership rule. (3) Choose the first three domains (suggestion: beauty artist, dental clinic, restaurant). (4) Confirm the trial allowance policy for Founder test accounts.

## Part 7. Proposed next step

On the Founder's approval, groom this into a Work Contract with a thin first slice: the beauty artist domain end to end (L1 to L4, one model call per turn, maturity state, plan sketch, quality harness), proven with synthetic customers before any other domain. No implementation code is written until the Founder authorises it for the session.
