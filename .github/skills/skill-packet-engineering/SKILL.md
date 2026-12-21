---
name: skill-packet-engineering
description: "Use when: defining, packaging, loading, executing or evaluating a WAOOAW customer-facing Skill Packet (a DMA skill unit): extend ADR-064, ADR-071 and the proposed ADR-073; use the open Agent Skills format for export; never create a competing packet framework."
---

# Skill Packet Engineering

The Skill Packet is the unit of reusable professional capability. It is the ADR-064 skill unit, not a new framework.

## Rules

1. **Extend, do not compete.** Authoring source is the skill manifest (`contracts/skill-blocks.v1.json`) with its layers.
   Identity and closed vocabularies follow ADR-064 and ADR-071. Portability and model conformance follow ADR-073 (PROPOSED:
   until the Founder accepts it, treat it as direction and cite it as proposed).
2. **Read a packet as five parts:** judgement (L4), knowledge with provenance and freshness (L3 pack and evidence lines),
   action (declared operations and tools), proof (replay set and outcome evidence), wording (`*.wording.json`).
3. **One source, generated forms.** An open-format `SKILL.md` export and a per-model compiled profile are build artefacts,
   regenerated and never hand-edited. If a hand-edited copy exists it is a defect.
4. **Progressive disclosure.** A one-line description is always loaded; the body loads when the skill is chosen; resources load
   when read. Only the output of a deterministic script enters the model's context.
5. **Degrees of freedom.** Fragile steps are scripts or code; judgement is guidance. Add only what the model does not already know:
   local, proprietary and evidenced knowledge.
6. **Evaluation first.** Run a plain-prompt baseline, record the failures, write the evaluations, then write the minimal packet,
   compare, iterate. A packet that adds nothing over a plain prompt is reported as such.
7. **Skills never name a model.** Model choice stays with the registry and the router.
8. **Do not mix** these customer-facing packets with the repository-operating skills in `.github/skills` (those serve the
   internal offices).

## Packet readiness checklist (report each line with evidence)

- Manifest entry, closed vocabulary codes, prerequisites and proposal payload schemas present and digest-bound.
- L3 pack depth: is every domain value known and sourced, or "unknown" (a skeleton)? Skeleton packs are not ready.
- Replay set passes; gold conversations and rubric exist; deterministic checks (schema, forbidden claims, invented facts) pass.
- A model profile exists and has passed the conformance gate for each model that may serve it.
- Outcome proof is defined where the packet claims a result (WC-224 pattern).

## Scope

Domain content (the expertise itself) is authored by the Business Architect with a domain expert and approved per vertical;
this skill defines what the content must contain and how it is verified.
