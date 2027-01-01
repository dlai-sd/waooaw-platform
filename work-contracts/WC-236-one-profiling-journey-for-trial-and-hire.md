# WC-236 - One profiling journey for trial and hire: the same jigsaw, score and proposal (PROPOSED NUMBER)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010) prepares; the Founder accepts and merges |
| Status | **GROOMED (1 January 2027). IMPLEMENTATION NOT AUTHORISED; no WC-236 implementation starts without further Founder direction.** Opened on the Founder's direction of 31 December 2026 as the follow-on to WC-235 R004. Needs the Founder's approval of the number, the roadmap deviation and the design below |
| Number | WC-236 is the next unused number after WC-235. WC-168 to WC-173 stay reserved |
| Roadmap | Not listed in `ROADMAP.md`. The roadmap deviation needs the Founder's written approval (FR-006). `ROADMAP.md` is not edited |
| Upstream | WC-220 (AI-native trial), WC-228 and WC-229 (professional intelligence), WC-232 (native AI customer experience), WC-235 (defects and root causes) |

## Outcome

The trial is an envelope around a skill: customer profiling. A hired professional uses the same skill, jigsaw and conversation, in the same native workspace, until the profile yields a score and a proposal. For a hire, more profiling leads the score to a suggestion to the customer: upgrade, or stay with the current package (WC-232 S08, package fit). Profiling works the same whether it happens in a trial or after a hire; only the envelope differs.

## Founder decisions recorded (31 December 2026)
| Decision | Value |
|---|---|
| Hire profiling reuses the trial's profiling skill, jigsaw and planner | Yes |
| Allowance for a hired professional's profiling conversation | The per-hire setup grant (₹20 for 30 days, seeded) |
| Authority | Advice only: no actions, no approvals, no spend beyond the setup grant; goal verification and the mandate check for every other skill unchanged |
| Profiling sequence | The same for trial and hire, up to the score and the proposal |
| Profiling is a DMA professional skill, independent of the engagement wrapper (Founder direction, 1 January 2027) | Trial and employment supply commercial entitlement and authority only. The professional implementation is reused as it is; WC-236 adds no parallel intelligence path and no general platform enhancement |

## Verified findings (WC-235 R004 scoping, 31 December 2026)
Six coupling points tie profiling to the trial envelope. Each is a point where the envelope must be separated from the skill.
| # | Coupling | Evidence (source) | Proposed separation |
|---|---|---|---|
| 1 | The lifecycle check requires state `TrialActive` and an active trial binding, in the resolver and again inside the skill derivation | `ConversationSkillCatalogue.CheckTrialLifecycleAsync`; `DeriveTrialSkillsAsync` | Add an envelope parameter: a hire envelope checks state `Active` and not stopped, with no trial binding |
| 2 | The advisory mandate is built with engagement `TRIAL` and the trial profile digest, and the runtime recomputes the mandate digest | `OperationalMandateResolver.ResolveTrialAdvisoryAsync` | A named advisory profile for a hire, reviewed with the mandate schema and its digest rules in the Business Platform and the Professional Runtime |
| 3 | The Professional Runtime runs the profiling turn only for `engagement_mode == TRIAL` and `TRIAL_ACTIVE`, and the mandate model is a closed set | `conversation_execution.py`, `conversation_models.py` | Dispatch by envelope, not by trial state; extend the closed set deliberately |
| 4 | The model pass is minted for a live trial, under trial layers and the constitutional actions `TRIAL_MODEL_PASS_*` | `TrialModelPassService`; Constitutional Engine log | A hire-profiling engagement kind with its own constitutional action names, reviewed against the claims |
| 5 | Spend is reserved against the trial allocation, which becomes CONVERTED on hire activation | Billing Engine `trial/spend_routes.py`, `paid_activation.py` | Reserve against the per-hire setup grant |
| 6 | The planner's facts, the jigsaw and the planner hook are keyed to the trial relationship | `trial_planner_runtime.py` | Key them to the relationship, whichever envelope it is in |

## Billing findings carried from WC-235 (Founder-accepted, 1 January 2027)
Found while correcting the composer reservation incident. They are architectural, were not implemented under WC-235, and the hire's setup-grant spend (R002) depends on them, so they are carried here. Evidence is in `validation/evidence/wc235/incident-composer-reservation-2160-paise.md`.
| # | Finding | Evidence | Principle to apply |
|---|---|---|---|
| B1 | A kept or unknown trial wallet hold has no automatic recovery. The ledger expires only unspent lot value, the balance counts `RESERVED` and `UNKNOWN` holds, `mark_unknown` has no caller and no route, and no worker sweeps trial wallet reservations | `wallet/ledger.py` (`_LOT_COLUMNS`, `expire`, `mark_unknown`) | Financial exposure is not actual consumption: keep them separate, with an identifiable reconciliation obligation for every uncertain hold |
| B2 | Two pricing calculations: the Professional Runtime's `TRIAL_MODEL_*_PAISE_PER_MILLION` and AI Runtime's approved rate artifact. The conversation result carries no cost | `trial_measure.py`; `conversation_generation.py`; `inference.py` (`costRupees` defaults to 0.0) | One authoritative pricing and settlement basis |
| B3 | An uncertain outcome settles the whole reserve as final consumption, and a missing rate falls back to an upper-bound price (92 paise for the composer's real call, capped at the reserve) | `trial_planner_runtime.py` `_complete`; `paise_from_tokens` | A missing price configuration must fail visibly and never silently inflate a customer charge; an upper bound is exposure, not consumption |
| B4 | The live Professional Runtime has `TRIAL_MODEL_PASS_ENABLED=false` in its environment while passes work through the runtime switch override | Demo container env | The effective runtime configuration must be distinguishable from superseded static configuration |

## What customers will not yet receive in full after PR 802 (Founder feedback, 1 January 2027)
| # | Gap, in the customer's words | Why it remains after WC-235 | Carried by |
|---|---|---|---|
| G1 | "I hired a professional and it started working with me straight away, whether or not my goal was ready." | A hired professional without a verified goal gets guidance ("What happens next") and a named refusal, not a conversation. Every employed reply needs the verified goal, and the profiling skill is bound to the trial envelope | WC236-R001, R003, **R010** |
| G2 | "The professional knows me the same way whether I started with a trial or hired directly." | Trial and direct hire run different paths; facts told in a trial are not carried once into a hire; six coupling points tie profiling to the trial | WC236-R001, R005 |
| G3 | "The professional is expert in my field and gets better at it." | The broader DMA expertise and skill competency upgrade is not part of WC-235 | **WC236-R011** (scope decision below) |
| G4 | "What I was charged is exact, and a held amount is never lost." | A kept or uncertain hold has no automatic recovery, two pricing calculations exist, and a missing rate inflates a charge; the ₹21.60 incident stays open | WC236-R007, R008, R009 (B1 to B4) |

## Requirements
| ID | Requirement |
|---|---|
| WC236-R001 | A hired professional without a verified goal runs the same profiling skill, jigsaw and planner as the trial, in the native workspace |
| WC236-R002 | The hire's profiling is bounded by the setup grant and refuses to spend beyond it; the trial path is unchanged |
| WC236-R003 | The hire envelope has its own advisory mandate profile and constitutional action names; every other skill still requires the verified goal, Decision Space and accepted contract |
| WC236-R004 | When profiling yields a score, a hire sees a package-fit suggestion: upgrade or stay, with the reason, from the existing authoritative producers; no frontend scoring |
| WC236-R005 | Continuity: facts told in a trial are carried into the hire once, custody-safe, and never asked again (WC-232 S04) |
| WC236-R006 | The trial's behaviour, spend and tests are unchanged (regression proof) |
| WC236-R007 | Every uncertain or kept trial wallet hold carries an identifiable reconciliation obligation and is recovered or resolved by a mechanism; reports distinguish exposure (held) from consumption (settled) (B1, B3) |
| WC236-R008 | One authoritative pricing and settlement basis for a call's cost across AI Runtime, the Business Platform and the Professional Runtime; a missing price configuration fails visibly and never silently raises a customer charge (B2, B3) |
| WC236-R009 | The effective runtime configuration of a switch or setting is distinguishable from superseded static configuration, so an operator can tell which value is in force (B4) |
| WC236-R010 | A direct hire is greeted by a professional induction and advisory conversation at once, irrespective of goal readiness: the professional introduces itself, reads what it can observe, asks only what it cannot see, and leads the customer to the verified goal. It is the same DMA skill as the trial's profiling, inside the hire's advice-only authority (G1) |
| WC236-R011 | The DMA professional's expertise and skill competency are raised as one measured upgrade of the existing skill (not a second intelligence path): a competency baseline and target per skill, measured on the synthetic customers, with the result shown to the Founder (G3). **Scope needs the Founder's direction before any design**, because WC-235 excluded general platform enhancements |

## Proposed sequencing (for the Founder's approval; nothing starts until authorised)
Grouped by component so that each group is built once and qualified once in one Docker run, then proved live on Demo through the customer UI.
| Group | Requirements | Component | Depends on | Exit evidence |
|---|---|---|---|---|
| A. Financial foundation | R007, R008, R009 | Billing Engine, AI Runtime, Professional Runtime, Founder switch view | None. Goes first because R002's setup-grant spend relies on one pricing basis | Cross-service pricing parity test; missing-rate refusal; an unknown hold is marked, reported and resolved; effective switch source shown |
| B. One profiling path | R001, R003, R005, R006 | Business Platform resolver, Professional Runtime dispatch, planner keys | A | Trial regression unchanged; a hire runs the same jigsaw, score and proposal; facts carried once |
| C. Hire induction | R010, R002, R004 | Web native workspace, Business Platform, DMA skill | B | A direct hire is greeted and advised at once with no goal; spend bounded by the setup grant; package-fit suggestion after the score |
| D. DMA competency | R011 | DMA skill and evaluation | Founder scope decision; B | Baseline and target per skill, measured; no second intelligence path |

## Design questions to settle at the start of implementation
Where to hold the envelope name so that the mandate digest stays stable; whether the closed engagement set grows or a profile field carries the envelope; how the setup grant is shown to the customer; which constitutional action names the hire profiling uses. For the induction (R010): what a hire with no verified goal may be told and asked inside advice-only authority, and how the same conversation later hands over to the verified goal without asking again. For the financial foundation (R007 to R009): which service owns the price of a call, and how a held amount is resolved without a second ledger. For competency (R011): the Founder's scope and the measure. Each is answered in the design section before code.

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC236-R001 | |
| 2 | The agent decides | WC236-R001 | |
| 3 | Observe before asking | WC236-R001 | |
| 4 | Speak the owner's language | WC236-R004 | |
| 5 | Simulate | WC236-R004 | |
| 6 | Act inside the Decision Space | WC236-R003 | |
| 7 | Improve | EXEMPT | No learning change; WC-231 owns it |
| 8 | Two windows, one channel | WC236-R001 | |
| 9 | The WAOOAW factor | WC236-R004 | |
| 10 | The constitutional shell holds | WC236-R003 | |

## Definition Of Done
Each requirement passes at the exact candidate commit through one consolidated Docker qualification and a live Demo journey through the customer UI only (no API, database or state shortcut), with Demo deployed through `deploy.yaml`. The trial's regression evidence is part of the proof. Author review and Founder handoff.

## Stop Conditions
Stop and report if a change would weaken step-up, the mandate check, the Constitutional Engine decision, consent or isolation; if the trial path regresses; if the hire's profiling cannot be bounded by the setup grant; or if any change needs `deploy.yaml`, new infrastructure, UAT or Production.
