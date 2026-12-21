# The WAOOAW Expertise Platform: business paper, self-challenge and high-level design (v2)

**Status: proposal for Founder validation. Not a Work Contract, not an ADR, no change to `ROADMAP.md`.** Written 2026-12-21 by the Platform IT Expert after the Founder's review of the sixth attempt at the trial conversation. Version 2 replaces v1 (`DMA-EXPERTISE-ENGINE-business-paper`), which was a digital-marketing design written from the repo and from reasoning alone. This version states what v1 got wrong, tests the idea against Claude Skills, the wider LLM industry and GitHub Copilot, and designs for the Founder's actual vision. It builds on [customer-digital-presence-vision-note-2026-11-24.md](customer-digital-presence-vision-note-2026-11-24.md) and [dma-brainstorm/](dma-brainstorm/). Statements marked *(verify)* are not yet checked.

---

## Part 1. The business

**What WAOOAW sells.** Digital professionals that a business employs under constitutional governance: they act inside a scope the customer approved, with evidence, limits and an Emergency Stop.

**The vision (Founder, 2026-12-21).** One platform, many professions, one consistent experience. The domains are digital marketing, share market, school coaching, agriculture advice and more. Inside a domain the sub-domain is a variable that the platform adapts to on the fly: digital marketing *for a beauty artist, a dentist, a restaurant, a hospital, a CA firm, a grocery store*; share market *for crypto, commodities or indices*. The first pack is digital marketing for a beauty artist. The platform stays LLM-agnostic, as GitHub Copilot does: the experience does not depend on which model answers.

**Who buys.** The owner of a small local business in India. They have no marketing team and no time. They must never do technical work; their only steps are to talk, to consent and to approve.

| Item | Fact |
|---|---|
| Entry | A free 14-day trial: preview-only, no spend, no posting, no account change. |
| Package | Starter is about 2,000 rupees a month including GST (Founder decision 2026-11-20); Runner and Winner sit above it. |
| The score sizes the package | The maturity score recommends a package; it never excludes a customer. |
| Cost of one conversation turn | About 17 paise with today's model (Demo measurement), inside a 200-rupee trial allowance. |

**Why customers will pay, and why they will not.** A small owner pays for an expert who understands their business and says in plain words what to fix first. They leave when the first conversation feels like a form, a robot or a stranger. The trial conversation is the sales call, the diagnosis and the proof of the AI-native promise in one place.

**The moat.** Any competitor can call a model. WAOOAW's difference is (1) the constitution that bounds what an agent may do, (2) domain expertise that improves with every customer, and (3) a consistent, evidenced experience whichever model is behind it. Only (2) and (3) are missing from what the customer feels today.

## Part 2. The problem, honestly

Six attempts at "make the model talk to the customer" each fixed plumbing and each left the Founder with an experience that did not feel expert.

| Finding | Evidence |
|---|---|
| The jigsaw is a form. Its pieces are fields (name, where, what we offer, who, why...). Filling one teaches the customer nothing and tells us nothing about marketing maturity. | `contracts/domain-packs/beauty_artist.induction.v1.json` (pieces such as rival, near, praise, fee) |
| The model is a parser. It turns words into tiles; fixed templates speak ("You told me: ... I cannot see ... on any public page, so I need to ask"). | Founder transcript 2026-12-21; `contracts/planner-declaration.v1.json` line 202 |
| The expertise was designed on 9 December and never built. Of the four layers (house rules, marketing doctrine, domain pack, skill prompt) the agent holds 45 short skill prompts, 2 domain prompts and thin packs. The beauty and restaurant packs are skeletons ("every domain value is unknown"); only dental is deep, and no pack is approved. No house-rules or doctrine layer was found in the agent's contracts *(verify in AI Runtime)*. | `src/digital-marketing-agent/contracts/prompt-layers`, `contracts/domain-packs` |
| When the model is unavailable the customer silently gets the template voice and nothing tells the Founder. On 2026-12-21 three turns ran on rules because the trial allowance refused the call. | Runtime log "Trial model call skipped: no allowance (CapReached)" |
| Tests judged tile placement, never whether the conversation sounded like an expert. | Scenario harness |

**Root cause in one sentence:** we built the delivery of a model call, not the expertise the model is meant to carry, and we never measured the experience.

## Part 3. Self-challenge

### 3.1 What v1 claimed, and how it fared

| v1 claim | Challenge | Verdict |
|---|---|---|
| Four fixed layers (L1 to L4) sit in front of every turn. | Skills systems load expertise in stages so that only the relevant part occupies context. Fixed layers do not scale to many domains and sub-domains. | **Changed:** a skill and pack library, loaded on demand. |
| One model call reads and writes the reply; the agent "verifies". | Rasa CALM, Salesforce Agentforce and Sierra separate language from logic: the model interprets and phrases, deterministic flows and supervisors decide. | **Changed:** the model returns a structured reading and a draft; a deterministic dialogue manager and supervisors decide. |
| The domain pack is drafted by the model and improved by customers. | A model's draft of market facts is not trustworthy, and regulated types cannot be improvised. | **Changed:** three tiers of content (vocabulary, evidence-grounded facts, counsel-approved rules). |
| A judged naturalness score completes the quality harness. | Every serious source starts from evaluations, measures a plain-prompt baseline, and re-tests per model. | **Changed:** evals come first and decide whether the engine is needed at all. |
| One model. | Prompt wording changes results by large amounts across models. | **Changed:** model-agnostic by design, not by hope. |
| The design is for digital marketing. | The vision is many professions. | **Changed:** a domain-independent kernel with packs. |

### 3.2 What Claude Skills teach (primary: Anthropic engineering post and Claude documentation)

- **Progressive disclosure.** A skill is a folder with `SKILL.md` (name and description) plus optional scripts and resources. Only a ~100-token description is always in context; the body (under about 5k tokens) loads when the skill is chosen; further files load only when read. Many skills cost almost nothing until used.
- **Degrees of freedom.** Low freedom (exact scripts) for fragile steps, high freedom (guidance) for judgment. Scripts run as tools and only their output enters context.
- **Concise.** Add only what the model does not already know; every token competes with the conversation.
- **Evaluation first.** Run the model without the skill, record the failures, write evaluations, write minimal instructions, compare to the baseline, iterate. Test on every model you will use: a cheaper model needs more guidance than a strong one.
- **Feedback loops and examples.** Validate, fix, repeat; teach tone with worked input and output examples.

### 3.3 Beyond Claude: what the wider industry converges on

| Pattern | Sources | What it means for WAOOAW |
|---|---|---|
| **An open skill format.** Anthropic published Agent Skills as an open standard on 2025-12-18; OpenAI Codex, Gemini CLI, GitHub Copilot and Cursor adopted it within weeks. | agentskills.io; GitHub documentation | A skill written once is portable across agents and models. Our domain packs should be skills in this format, not a bespoke format. |
| **Language separate from logic.** The model interprets and phrases; deterministic flows decide. Scripted rules run before model reasoning. Supervisors enforce policy. | Rasa CALM; Salesforce Agentforce Script; Sierra (vendor descriptions) | Business logic, verification and the jigsaw mechanics stay in code; the model reads, drafts and explains. |
| **Many models, routed, with fallbacks.** A model per task (tone, classification, long context); cheap default and stronger escalation. Published routing results: about 95% of a strong model's quality with 14% of calls sent to it. | Sierra; RouteLLM; LiteLLM and gateways | A model gateway with tiers and cascades, not a hard-wired model. |
| **Prompts are compiled, not hand-written.** DSPy raised a simple program from 33% to 82% (GPT-3.5) and from 9% to 47% (a small Llama) by compiling against a metric. Meaning-preserving rewording of an input can cut performance by up to 21%, and prompt sensitivity is over 25% of variance even for commercial models. | DSPy (arXiv 2310.03714); Brittlebench (arXiv 2603.13285) | LLM-agnostic does not mean write once. The source is portable; the working prompt is compiled and re-tested for each model. |
| **Evaluation is model-judged, over many conversations.** An LLM judge raised ranking agreement across prompts from about 0.30 to 0.92 against rigid string rules. Operators review thousands of conversations and write procedures in plain language. | arXiv 2509.01790; Decagon (vendor) | Judge-based transcript evals, and domain owners who author expertise in plain language. |

**Evidence limits.** The DSPy and Brittlebench papers and the Anthropic and GitHub documents are primary. The Salesforce, Sierra and Decagon pages are product descriptions, not independent evidence. Evidence on LLM gamification is small and mostly from education; we treat the jigsaw's game design as a hypothesis to test.

### 3.4 GitHub Copilot in Codespaces as the reference example

Copilot is the closest working example of what the Founder describes: one product, many tasks, several models behind it, a consistent way of working. Its public customization model has four layers:

| Copilot layer | What it is | WAOOAW equivalent |
|---|---|---|
| Custom instructions (`copilot-instructions.md`) | Always-on rules for every interaction | The kernel: constitution, conversation rules, tone, one question per turn |
| Prompt files (`.prompt.md`) | Reusable task templates, invoked on demand | A conversation move: probe a dimension, confirm a finding, sketch a plan |
| Custom agents (`.agent.md`) | A persona with its own tools and rules; the model is left to the user's picker | A professional (the DMA, the markets adviser, the coaching tutor), defined without naming a model |
| Agent skills (`SKILL.md`) | Domain procedures with scripts and examples, matched by description | A domain pack and its skills (digital marketing, beauty artist, bridal) |

Two further points. First, **WAOOAW's own repository already runs this pattern for its internal professionals**: nine `SKILL.md` skills with "Use when:" descriptions under `.github/skills` and an always-on `copilot-instructions.md`. The customer-facing DMA is the part that uses a bespoke format, so the platform has not yet applied to customers what it applies to itself. Second, **what Copilot does not have to do, WAOOAW must**: its user is a developer who can read, correct and choose the model; WAOOAW's customer is a non-technical owner, in a regulated domain, spending money, and must get the same quality whichever model answers. Copilot lets quality vary with the model the user picks; WAOOAW has to hold it constant, which is why evaluation per model is part of the design.

### 3.5 What "LLM-agnostic" has to mean

| Portable (the source of truth) | Model-specific (compiled and tested per model) |
|---|---|
| Skills and packs in the open format; the kernel rules; worked examples; tool contracts (typed inputs and outputs); the evaluation rubric and gold transcripts | The working prompt text, example selection, output-format mode, caching layout, token limits, tone adjustments |

A model switch is therefore a controlled event: recompile, re-run the evaluations, compare to the stored baseline, and promote only if the rubric holds.

## Part 4. High-level thinking

1. **Expertise is acquired by conditioning, not training.** One strong general model, steered by packs. Below billions of domain tokens, prompting plus retrieval beats training a domain model *(secondary sources)*. We log graded turns and outcomes from day one so that a small tuned conversation model stays possible later.
2. **A kernel, then packs in a hierarchy.** Shared kernel; domain (digital marketing, share market, coaching, agriculture); **vertical** inside a domain (for marketing: health, food, professional services, retail, beauty and wellness); business type (beauty artist, dentist, grocery). Packs inherit and override their parent, as the repository's packs already do from `general_local_business`.
3. **The gap map is the spine, in every domain.** Marketing maturity for a business; investor readiness and risk profile for markets; learner level for coaching; practice maturity for agriculture. The jigsaw is a view of the gap map, and a piece is a capability, not a field.
4. **Investigate, do not interrogate.** Observe public evidence first; ask the question that most reduces uncertainty; state what we now believe and let the customer confirm or correct.
5. **Gap to plan.** The plan is the few moves with the best impact for the least effort, shown early as the reward for finishing the picture.
6. **Gamification that lasts.** Competence, autonomy and feeling understood sustain engagement; points and badges erode it. A piece reveals an insight and costs one small answer.
7. **Facts and rules in code, language in the model.** Verification, scoring, consent, money and regulated claims are deterministic. Tone, interpretation and explanation are the model's.
8. **Only add what the model does not know.** Our value is proprietary and local: benchmarks, outcomes, price bands, this customer's words, this city's rivals and seasons. Textbook doctrine is not.
9. **Never fail silently.** Every turn records whether a model or rules answered, which model, and why; a degraded conversation is visible to the Founder and its fallback wording is still natural.

## Part 5. Very high-level design

```
  Domain owners ──(plain-language playbooks, examples)──┐
                                                        ▼
 ┌────────────────────────────  Expertise Platform  ───────────────────────────┐
 │ KERNEL (always on): constitution · conversation rules · jigsaw mechanics    │
 │ PACK HIERARCHY (open skill format, loaded on demand, versioned, approved):  │
 │     domain ─▶ vertical ─▶ business type          (e.g. marketing ▶ health ▶ dentist)
 │ EXPERTISE COMPILER: draft ─▶ ground in evidence ─▶ validate ─▶ judge ─▶ tier│
 │ EVAL PLATFORM: gold transcripts · judge rubric · per-model regression       │
 └──────────────────────────────────────┬─────────────────────────────────────┘
                                        │ loads only what the turn needs
 Customer ─ message ─▶ CONVERSATION ENGINE (per turn)
                       1 Observe     public evidence, what is known
                       2 Believe     gap map: dimension, level, confidence
                       3 Choose      next move (value of information, effort)  [code]
                       4 Interpret   model: structured reading + draft reply   [model]
                       5 Decide      dialogue manager + domain supervisors     [code]
                       6 Record      ledger, model-or-rules marker, cost
                                        │
                       MODEL GATEWAY: task tiers · cheap default, strong on failure ·
                       fallback · caching · per-model compiled prompts · budget
```

**Content tiers inside a pack** (who may create each, and how):

| Tier | What | Created how | Gate |
|---|---|---|---|
| A. Vocabulary and structure | Trade words, labels, the shape of the gap map | Drafted by a model from the parent pack | Deterministic schema checks; domain-owner sample review |
| B. Market facts | Seasons, price bands, channels, rival types, benchmark levels | Drafted, then grounded in retrieved public evidence with citations | Judge model against gold; confidence shown to the customer; every customer corrects it |
| C. Rules and claims | What may be said, promised or done (advertising limits, regulated claims) | Written by a domain owner with counsel, per vertical | Counsel approval before use; an unapproved or unknown type falls back to the strictest default: inform, do not solicit, preview only |

**Reuse (nothing here discards delivered work):**

| Part | New or reused |
|---|---|
| Constitutional shell, spend allowance, signed model pass, evidence, Founder switches (WC-221 to WC-223) | Reused unchanged |
| Pack inheritance, approval and counsel fields, goal ladder, benchmarks, induction packs, 45 skill prompts | Reused; converted to the open skill format and deepened |
| Maturity model (24 November note) | Reused as the first gap map |
| Kernel rules, dialogue manager, supervisors | New (in code) |
| Expertise Compiler, evaluation platform, model gateway | New |

## Part 6. Feasibility

| Check | Verdict | Evidence | Condition |
|---|---|---|---|
| Architecture | Feasible, mostly built | Packs already `extend` a parent, share one schema, and carry approval and counsel fields. | Add the vertical level. |
| What varies on the fly | Partly safe | Beauty and restaurant packs are skeletons; only dental is deep; none is approved. | Tier A by model; tier B needs retrieved evidence and a judge. |
| Regulated types (dentist, hospital, CA firm) | Claims cannot be improvised | Dental already carries `COUNSEL_REQUIRED_BEFORE_USE`. Advertising by doctors, hospitals and CAs is restricted in India *(verify with counsel)*. | Tier C per vertical, counsel-approved, strictest default when missing. |
| Unknown types (cold start) | Feasible with honesty | A model knows common types well and rare types less well. | A drafted pack is marked "draft": it may drive the conversation, not claims or spend. |
| Cost | Cheap to compute, costly in expert time | Drafting a pack is a one-off, cacheable job. | Budget for a small expert panel (a beauty artist, a marketer, counsel). |
| LLM-agnostic consistency | Feasible with discipline | Prompt sensitivity is large across models. | Recompile and re-evaluate on every model change; judge-based regression. |

**Main risk: sameness.** If everything is generated, every business type feels generic. The WAOOAW factor comes from local, customer-specific facts (Viman Nagar rivals, bridal months, the owner's own words); the pack gives the frame, retrieval and the conversation give the substance.

## Part 7. How we will know it works

| For the customer | For the Founder |
|---|---|
| Within five turns the owner hears a view of their business that they recognise or correct. | Trial-to-hire conversion per domain and business type. |
| No question returns in the same words; no complaint is filed as a fact. | The share of turns answered by a model, with the reason for every miss, per model. |
| An early plan sketch appears before the picture is complete. | Cost per conversation against the allowance. |
| The same quality whichever model answers. | A model switch passes the rubric in a day, not a rebuild. A new business type goes live from a drafted pack in days. |

## Part 8. Risks, decisions and the first step

- **Invented expertise.** Mitigation: the three tiers, grounding, a judge, expert sampling, and the customer's correction path.
- **Evaluation cost and judge bias.** A judge model can be wrong; calibrate it against human ratings on a sample before trusting it.
- **Scope.** This is a platform redesign, not a patch; it needs its own Work Contracts, and no implementation code is written until the Founder authorises it for the session.
- **Decisions needed.** (1) Approve the kernel, pack hierarchy and the three content tiers. (2) Approve counsel review per vertical for tier C. (3) Choose the first three business types (suggestion: beauty artist, restaurant, grocery store as unregulated; dental clinic as the first regulated test). (4) Confirm the trial allowance policy for Founder test accounts.

**Step 1 (about one week, before any engine is built).**
1. *Baseline.* Run the beauty-artist conversation with a plain, strong prompt on the cheap model we use, and score it against 20 gold transcripts rated by a real beauty artist and a marketer. This shows how much of the problem a prompt alone solves.
2. *Compiler test.* Draft the dental pack from the parent pack and public evidence, and compare it field by field, with a judge model, against the hand-built dental pack (the nearest thing to a gold standard we have).
3. *Cross-model test.* Run the same evaluation on two other models to measure how much the experience moves.
Success is decided in advance: for example, the baseline's gap to the gold set, at least 80% of drafted fields judged usable, no unsafe claim, and a quality spread across models inside an agreed band. The result decides what is built.

## Sources

- Anthropic, "Equipping agents with Agent Skills", and the Claude Platform documentation (Agent Skills overview and best practices). Primary.
- Agent Skills open standard, github.com/agentskills/agentskills (published 2025-12-18). Primary; adoption claims come from secondary summaries.
- GitHub Copilot customization documentation and workshop guides (instructions, prompt files, custom agents, skills). Primary and tutorial.
- Rasa, "Conversational AI with Language Models (CALM)"; Salesforce Agentforce and Atlas Reasoning Engine documentation; Sierra, "Constellation of models"; Decagon blog. Vendor descriptions.
- Khattab et al., "DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines", arXiv 2310.03714. Primary.
- "Brittlebench: Quantifying LLM robustness via prompt sensitivity", arXiv 2603.13285; "Flaw or Artifact? Rethinking Prompt Sensitivity in Evaluating LLMs", arXiv 2509.01790. Primary.
- RouteLLM, LiteLLM and gateway comparisons (2026 blog summaries). Secondary.
- Domain-specific model overviews citing BloombergGPT, Med-PaLM and Code Llama (blog summaries). Secondary.
