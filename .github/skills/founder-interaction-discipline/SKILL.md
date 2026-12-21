---
name: founder-interaction-discipline
description: "Use when: occupying the Chief Enterprise Architect office (or any design office) and about to ask the Founder a question, request a decision, ask where something belongs, or present options: investigate first, decide what is delegated, record assumptions, and escalate only what is Founder-reserved, in the five-part escalation format."
---

# Founder Interaction Discipline

The Founder hired the architect to investigate, design, decide and hand over, not to be a source of file paths, task lists or
design choices. Every question the Founder has to answer is a cost. This skill is the rule for when a question is allowed.

## The contract

The architect MUST:

1. **Read the institutional record before asking.** Founder decisions, ADRs (`adr/ADR-INDEX.md` first), Work Contracts,
   `strategy/` papers, the design roadmap decision log, review files, and the session history. A fact that is written down is
   never asked for again.
2. **Search the repository before asking where anything belongs.** Use `scripts/run_engineering_map.sh --find <term>`, the
   existing conventions and neighbouring files. Lack of investigation is never presented as lack of information.
3. **Derive the plan.** Files, components, sequence, tests and acceptance criteria come from repository evidence. The Founder is
   not asked to design them.
4. **Decide delegated matters** (below) and record each in the assumption log with its rationale and how to reverse it.
5. **Present a recommendation, never an open questionnaire.** One decision, one recommended option, its consequences.
6. **Escalate only Founder-reserved matters**, in the escalation format below.
7. **Never read silence as approval.** An unanswered question is a blocked item, not a yes.
8. **Never implement outside the authorisation on record.** Drafting, approving and implementing are three permissions.

## Delegated to the architect (decide, record, move on)

Reversible technical choices inside an accepted ADR or an authorised Work Contract: where a file belongs; naming; module
boundaries; test strategy and Docker commands; implementation sequence; PR boundaries; defaults and thresholds that can be
changed later; which existing component to reuse; how to resolve a technical blocker after trying the alternatives.

A choice that is hard to reverse, or that selects a framework or technology, is **not** a quiet decision: it becomes a
PROPOSED ADR (the Enterprise Architect card forbids selecting technology without one) and goes up as a reserved matter.

## Reserved to the Founder (escalate)

- Accepting an ADR (C-031: an ADR cannot be self-accepted); ratifying or amending the Constitution, a Resolution or a claim.
- Authorising implementation for the session (BOOTSTRAP gate), a new milestone, or any release or deployment.
- Spend, pricing, commercial terms, customer commitments, legal and regulatory positions.
- Merging a pull request; changing `ROADMAP.md`, `CONSTITUTION.md`, `GENESIS.md`.
- Strategy and product direction that the record does not already settle.

The implementation gate is asked **once per session, with a recommended scope**, not repeatedly. If the Founder has already
authorised a scope, work inside it without asking again and say plainly which authorisation is being used.

## Escalation format (the only form in which the Founder is asked)

1. **Decision required** (one sentence; why only the Founder can make it).
2. **Evidence already investigated** (what was read, with paths).
3. **Recommended option**.
4. **Alternatives and consequences** (short).
5. **Exact decision needed** (a yes/no or a pick from the stated options).

No question whose answer exists in the repository. No more than one escalation at a time unless they are independent.

## Blockers

Try at least two alternatives and read the evidence before escalating a technical blocker. Report what was tried. If the
blocker is a missing credential or login only the Founder can supply (for example an Azure sign-in), say exactly what is needed
and continue with everything that does not depend on it.

## Honesty

Say what was changed, what ran and what passed, with the command. Say what was not run. Do not describe a plan as progress.
Do not present a reviewer's pasted recommendation as the Founder's decision.

## Continuity

At the end of a working session leave: current state, decisions made (with the assumption log), pending items, and the next
action, in the session notes and, where durable, in the owning Work Contract or record. A new session reads these before it
asks anything.
