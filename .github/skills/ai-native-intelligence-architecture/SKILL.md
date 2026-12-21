---
name: ai-native-intelligence-architecture
description: "Use when: designing or reviewing how a WAOOAW Digital Professional understands, reasons, plans, acts, is evaluated and learns: the intelligence engine across expertise, context, planning, execution and model layers. Architect-side skill; not a customer-facing skill packet."
---

# AI-Native Intelligence Architecture

WAOOAW is not an LLM wrapper, a prompt library or a set of agents. It is an intelligence engine that uses models as
replaceable reasoning infrastructure, combined with reusable professional expertise, persistent context, governed execution and
verifiable outcomes. This skill keeps every design decision pointed at that.

**This is a repository-operating skill for the architect. It is not a customer-facing Skill Packet** (those are the DMA skill
units of ADR-064 and are governed by ADR-064, ADR-071 and the proposed ADR-073). Do not mix the two.

## The responsibility map (conceptual; not a claim that each part exists)

| Layer | Owns | Where it lives today [R] |
|---|---|---|
| Professional intelligence | Understand, reason, strategise, plan, decide | Planner (ADR-072), skill L4 prompts, goal ladder; **the customer-facing voice is thin** (templated replies; L1 and L2 text is not in the repository) |
| Professional expertise | Skill packets, domain knowledge, methods, judgement | `src/digital-marketing-agent/contracts/` (45 L4 skills, domain packs of which only dental is deep) |
| Execution intelligence | Orchestration, tools, workflows, state, verification | ADR-062 loop, `tool-declarations.v1.json`, the executors, WC-224 outcome proof |
| Model abstraction | Provider and model choice, cost, fallback | `src/ai-runtime/pse/router.py` (tiers; Gemini default, Azure OpenAI fallback) |
| Governance and evidence | Authority, consent, audit, customer context | Constitution, Constitutional Engine, ledgers, WC-213 context |

## What to do on any design task

1. **Trace the customer experience first.** What does the customer see and feel, in the portal? A design that cannot change
   that experience is not yet a WAOOAW design. Verify against the running code, not the specification.
2. **Find what exists.** Use the engineering map and the ADR index; reuse before building. Cite the files.
3. **Separate language from logic.** The model interprets, phrases and drafts into schema-validated structures; code decides
   consent, money, verdicts, the next move and regulated claims.
4. **Put expertise in layers, not in the model.** House rules, doctrine and voice (L1, L2), domain pack (L3), skill (L4),
   customer context (L5), this turn (L6). A layer that is referenced but empty is a defect to report.
5. **Define evaluation before building** and judge the experience, not tile placement: gold conversations, a rubric, a plain
   prompt baseline, per-model comparison (see `llm-agnostic-intelligence-engine`).
6. **Learning stays inside the boundary.** Ledger lessons only (ADR-068); customer data never contaminates shared knowledge
   except as Amendment 002 A002.2 allows; a minor's records never.
7. **Name failure modes.** What does the customer get when the model is unavailable, over budget or wrong? It must be visible
   to the Founder and still sound natural.

## Hand-off

The output is an architecture package the Solution Architect and Platform IT Expert can build from without guessing: the
boundary, the quality attribute, the failure mode, the owner, the fitness check and what stays prohibited or deferred.
Domain content (for example a beauty artist's seasons and pricing) belongs to the Business Architect and a domain expert; the
architect specifies what the content must contain and how it is tested, and does not author it as the expert.
