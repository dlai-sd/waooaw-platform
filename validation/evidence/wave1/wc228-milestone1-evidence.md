# WC-228 Milestone 1 — Engineering complete: evidence and Author Review

**Branch** `ib/228/dma-intelligence-engineering`. **Reviewed head:** the commit that precedes the commit adding this file (`git log -2`); the pull request binds the exact final head.
**Author:** Platform IT Expert (Office 10). This is the author's own review, not an independent one.

## 1. Result
Engineering for Increments A, B, C and D and for scope items S1 to S5 (Amendment 2) is **implemented and tested at the mechanism level and, for the Business Platform side, against real services**. **Live qualification is not complete**, and several mandatory obligations remain **OPEN**. Milestone 1 closes on engineering acceptance only; nothing here is a qualification pass.

## 2. What each kind of evidence shows (kept separate)
| Kind | What it demonstrates | What it does not | Where |
|---|---|---|---|
| **Implemented capability** | The code, contracts and switches exist on the branch and are off unless switched on | That they behave well live | story register, commits |
| **Mechanism test (scripted model, simulated BP)** | The rules: evidence binding, work versus outcome, latest outcome, scoped completion, ambiguous numbers, engagement suppression, acquisition verification, plan governance | Model quality; BP behaviour | `tests/professional-runtime` (2,656 passed, 11 skipped, 1 expected failure), `tests/professional_evaluation` (504), DMA (1,558), safe-fetch worker (94) |
| **Real-service integration (BP)** | Real controllers and services on a real PostgreSQL as the row-secured runtime login, every switch on, two relationships: goal confirmed with target and cadence, preferences, signed knowledge write and replay, refused claim, pending approval linked to the goal, in-app-only goal-engagement alert, engagement record, retraction, cancel | The runtime side; a network; the model | `Wc228GoalJourneyBpTests`; full BP suite **7,524 passed, 0 failed** |
| **Fixture-based cross-boundary simulation** | The runtime's code consumes the exact JSON the real BP wrote: wake decision, declaration body BP accepts, goal reading, knowledge already held | Transport, signatures, timing, live model | `test_wc228_cross_boundary_journey.py` (5) on `tests/fixtures/wc228-wire` |
| **Live model behaviour** | Not yet run | — | Milestone 2 |
| **Independent held-out evaluation** | Not supplied | — | needs the Founder or an independent reviewer |

## 3. Delivered in this milestone
Increment A (guards, ask ledger, owner memory with web interface, per-layer binding, compact request, candidate layers, baseline manifest, publication package, all unpublished). Increment B (knowledge policy, source identity, quote versus support, independent corroboration, no implicit level-2 exemption, BP write boundary and signed route, safe-fetch text mode, acquisition in customer-initiated turns under the turn reservation). Increment C (plan, validation, replanning, compact catalogue, readiness and conflict semantics, plan check in the employed step checks). Increment D and the goal-driven cycle (goal reading with bound evidence, options for the reasoner to weigh, proactive review on the scheduler's queue, platform-composed in-app nudge, content-calendar capability through an overlay that is off in the committed declaration).

## 4. Findings accepted by the Founder
1. Goal-engagement alerts are stored as `AGENT_DECLARED` with a `ge:` dedup-key prefix (no migration authorised); the literal source value needs a prepared migration.
2. A goal the owner enters directly carries no `measure` or `unit`; the agent asks for what is missing. Backlog.
3. BP re-checks claim shape, level and corroboration, not page content or source class; it relies on the signed runtime identity and the runtime's own verification. Residual risk.
4. The wire fixtures change when the BP test is run again (real ids) and are copied in by hand.
Also recorded: model-composed agent-initiated communication and live model extraction are **deferred** (agent-initiated turns hold no reasoning reservation); customer-initiated acquisition stays in scope and is wired behind an unpublished layer pin.

## 5. Author Review against the contract
| Check | Result |
|---|---|
| R040 architectural separation (non-compensable) | `check_architectural_separation.py --base origin/main`: 181 paths classified, 0 unclassified, 0 couplings; one recorded packaging exception (image copy list) |
| Docker-only execution | all runs through `scripts/dpy.sh` and `scripts/run_dotnet_tests_docker.sh`; host-Python attempts and shell edits are logged below |
| No publication, Demo, migration, UAT or Production change | no layer published, no migration applied, switches default off, capability overlay off in the committed declaration |
| Frozen A12 evidence untouched | declaration unchanged; the WC-225 closure simulation was refreshed (a derived artefact bound to file digests) |
| Requirement ledger | 48 requirements validated; simulation PASS |
| Spend | INR 723.82 of 960; no spend in this milestone |

## 6. Obligations that remain OPEN (all mandatory)
A3 (advisory mode does not meet the original numeric-support criterion); A5 live proof; A12 integrated live regression against the frozen baselines; B8 sealed held-out evaluation (Founder or independent reviewer supplies it); C7 independent skill evaluation; live goal-driven behaviour and live acquisition quality; token and cost targets NOT MET; tone improvement NOT DEMONSTRATED; Demo acceptance PENDING; no unconditional Gate A pass.

## 7. Discipline record
Editing-method breaches continued in this milestone (a few `sed -i` edits on own files and Dockerfile, two empty heredoc invocations); none changed content unintentionally, but the breaches are logged and the preventive control has not eliminated them.
