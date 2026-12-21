---
name: llm-agnostic-intelligence-engine
description: "Use when: deciding how a WAOOAW capability works across Claude, OpenAI, Gemini or other models, adding or switching a model, designing model routing, per-model prompts or fallbacks, or judging whether a design is tied to one provider."
---

# LLM-Agnostic Intelligence Engine

Models are replaceable reasoning infrastructure. The customer's experience, the skills and the governance must not depend on
which model answers. LLM-agnostic does not mean write once: the source is portable; the working prompt is compiled and tested
per model (paper Part 3.3; primary sources DSPy and Brittlebench on prompt sensitivity).

## Portable versus model-specific

| Portable (source of truth) | Model-specific (compiled, tested, never hand-edited) |
|---|---|
| Skills and packs; house rules and voice; worked examples; tool contracts; output schemas; the evaluation rubric and gold conversations | The working prompt text, example selection, output-format mode, caching layout, token limits, tone adjustments |

## Rules

1. **No provider in a skill, a pack, a contract or a customer-visible string.** Model identifiers appear only in the registry
   and router (`src/ai-runtime/pse/router.py` today: tiered, Gemini default, Azure OpenAI fallback) and in compiled profiles.
2. **Route by task, capability, cost, latency and quality**; cheap default, stronger model on failure; fallback is visible and
   still sounds natural (never a silent template).
3. **Schema-validated output.** A model returns a structure that code validates; invalid output fails closed to the
   degradation profile and is recorded.
4. **A model switch is a controlled event:** recompile, re-run the conformance gate, compare with the stored baseline and a
   plain-prompt baseline, promote only if the rubric holds (ADR-073, proposed).
5. **Evaluate the experience, not the plumbing:** gold conversations judged by a model-judge plus a human domain sample, with
   deterministic checks for invented facts, forbidden claims and credentials.
6. **Hold quality constant.** Copilot lets quality vary with the user's model choice; a WAOOAW customer is a non-technical owner
   spending money, so quality must not vary.
7. **Measure cost per turn and per outcome**; a model that wins on quality but breaks the spend allowance is reported with the
   numbers, not hidden.

## Evidence discipline

Distinguish primary sources (papers, vendor documentation) from vendor marketing and from secondary summaries; say which a
claim rests on. Do not assert a current model capability or price without checking the current source.

## Hand-off

Name what the Platform IT Expert builds (export, compiler, conformance runner), what the Business Architect supplies (gold
conversations, rubric), and what the Founder reserves (accepting ADR-073, the first business types, the thresholds).
