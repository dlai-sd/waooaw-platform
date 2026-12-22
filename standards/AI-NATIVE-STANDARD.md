# AI-Native Standard

**Owner:** Enterprise Architect  
**Authority:** Founder decisions D6 and D8 of WC-220, 2026-12-17; ADR-072, accepted by the Founder 2026-12-17  
**Basis:** C-001, C-031, C-048, C-049, C-059, C-063, **C-101 (AI-Native Operation, ratified by the Founder's merge of the pull request that carries it)**; AI Resource Governance (standards/AI-RESOURCE-GOVERNANCE.md)  
**Status:** ACCEPTED under the Founder's delegation (2026-12-17: "rest is with you", given with the approval of ADR-072). The standard takes effect for the institution only through the process-control pull request of WC-220 story 0B (R041, R043, R046), which the Founder reviews and merges  
**Applies to:** Every agent, every skill, and every customer touchpoint; every Work Contract and pull request that touches one

## 1. Definition

An AI-native WAOOAW agent **decides for itself what to observe, ask and do next, within constitutional limits. It explains why, learns from every outcome, and the customer only confirms.** It goes beyond the obvious at every interaction (the WAOOAW factor) and reuses what is delivered before building anything new.

AI-enabled is not enough: an agent that fills fixed steps with a model call is AI-enabled. AI-native means the agent chooses the steps from the evidence.

## 2. Architecture in one paragraph

One shared, bounded planner chooses among governed capabilities (the delivered skills). The planner is platform-generic and declared by each agent's manifest as data. A constitutional shell surrounds everything and cannot be switched off: Decision Space, Evidence First, Emergency Stop (C-001), honest limitation (C-049), non-exploitation (C-048), the credit guard, step and tool limits, and the untrusted-input rule. The customer sees two windows (a conversation and an output) and never sees skills, fields or jargon. (ADR-072.)

## 3. The six tests

A skill or touchpoint is AI-native to the degree that it passes each test. Each test has a **meaning**, a **pass check** and, where available, a **measurement**.

| # | Test | Meaning | Pass check | Measurement v1 (declared-tool proxy) |
|---|---|---|---|---|
| 1 | Observe | Gathers evidence by itself, with source and date, and says what is still unknown | A replay shows a read of public or owner data before any question; every fact carries a source | Skill declares `observe.read` |
| 2 | Infer | Reasons from evidence to findings and ranges, never a single-number promise | A replay shows a finding that cites evidence; a range with basis | Skill declares `llm.complete` |
| 3 | Explain | Says it in the owner's language with the reason, and reads back for confirmation | The owner-facing output carries its source, a "why this fits us" line and passes the vocabulary linter | Not measured until a replay shows the output carries source and a why line |
| 4 | Simulate | Shows what changes if something changes, within the package | A replay calls the goal calculator and shows a what-if | Not measured until a skill calls `goal.calculate` in a replay |
| 5 | Act | Chooses its own next action inside its limits; irreversible acts wait for an explicit confirmation turn | The planner's turn record shows the skill chosen by the planner, within limits | Not measured until the planner's trajectory shows it |
| 6 | Improve | Records the outcome and changes its behaviour next time, treating owner edits as signals | A replay shows an owner edit changing the next draft; the "What I learned" output | Skill declares `ledger.read` |

`policy.check` is reported as a **floor** (a guard), not as one of the six. A declared tool is a proxy, not proof of behaviour: it can be gamed by declaring a tool the skill never calls. The scorecard therefore shows the proxy and the behaviour check as separate columns and never mixes either with the customer-facing goal range.

Baseline (2026-12-17, 41 skills, 130 operations): observe 20 of 41 skills (33 of 130 operations); infer 41 of 41 (117 of 130); improve 41 of 41 (104 of 130). The other three tests are not yet measured.

## 4. The ten conformance rules

| # | Rule |
|---|---|
| 1 | **Reuse first.** Cite the delivered capability, tool, component or policy reused; a new capability states why nothing delivered fits. |
| 2 | **The agent decides.** No fixed form or step list where evidence could settle the next action; the planner or a declared capability chooses within limits. |
| 3 | **Observe before asking.** Ask only what cannot be observed, with the reason, what it unlocks, how little effort and a skip. |
| 4 | **Speak the owner's language.** The vocabulary linter passes; domain words and the owner's language are used. |
| 5 | **Simulate.** A goal or plan shows what changes if something changes; ranges with basis, never a single-number promise. |
| 6 | **Act inside the Decision Space.** Approvals as designed; an explicit confirmation turn naming the exact item for anything irreversible, costly or customer-facing; no external action where the contract says none. |
| 7 | **Improve.** Every skill records its outcome to the ledger and treats owner edits as learning signals. |
| 8 | **Two windows, one channel.** Outputs come from the vetted catalogue; no model-written code is rendered; no action buttons in the output window; everything the owner does is a conversation turn. |
| 9 | **The WAOOAW factor.** Each touchpoint names its delight moment (noticing, remembering, foreseeing, showing ahead, protecting or celebrating), evidence-backed. |
| 10 | **The constitutional shell holds.** Evidence First, claims check, injection control, step and credit limits, quiet hours and the Emergency Stop are exercised by a test. |

## 5. The check for a customer touchpoint

A touchpoint (a screen, a message, an alert, an output, a conversation turn) passes when: it is decided or composed by the agent from evidence (rule 2); it asks only what is unobservable (3); it passes the vocabulary linter in the owner's language (4); any goal or plan is a range with its basis (5); any act inside it respects the Decision Space and names the exact item for confirmation (6); it records its outcome (7); it is drawn from the catalogue in the two-window pattern (8); it names its delight moment with evidence (9); and a test exercises the shell (10). The owner-facing text never contains the banned terms (SWOT, CTR, CPV, ROAS, impressions, regression, negative keywords, OAuth, scope, percentage probabilities).

## 6. The check for a skill

A skill passes when it declares only the tools it uses (rule 2, 10), is reachable by the planner through its declaration (5), records to the ledger (7), has a replay in which each test it claims is shown, and appears in the scorecard with its proxy and behaviour columns.

## 7. How the standard is enforced (WC-220 story 0B)

A mandatory **AI-Native Conformance** section in every Work Contract that touches a customer touchpoint or an agent skill, validated by the ledger validator; a continuous-integration gate (the ratchet) that fails when the coverage proxy falls, an undeclared tool appears, a customer-facing string fails the linter, an output component outside the catalogue or with an action button is added, or a new skill lacks the declarations it needs; a conformance line in the pull request, bound to the exact head commit; executable fitness checks; and a register of delivered capabilities that new work must cite.

## 8. Exemptions

An exemption states the rule, the reason and the owner, is recorded in the Work Contract's conformance section, and expires with the contract. A rule that protects the shell (rules 6 and 10) cannot be exempted.

## 9. Changes

This standard changes only by Founder approval. Measurement v1 is replaced as replay evidence replaces the proxy, never silently.
