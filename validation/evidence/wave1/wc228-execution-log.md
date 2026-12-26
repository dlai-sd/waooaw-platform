# WC-228 execution log

Append-only. Each entry: date, gate or story, what was done, evidence, status. Statuses: executed-pass, executed-fail, skipped, blocked, not run.

| Date | Item | Result | Evidence |
|---|---|---|---|
| 2026-12-25 | Branch `ib/228/dma-intelligence-engineering` created from `main` after PR #764 merged | done | git history |
| 2026-12-25 | Work Contract, requirement ledger (40 requirements), roadmap deviation row, Author Review | executed-pass | `work-contracts/WC-228-*`, `wc228-contract-author-review.md`, ledger validation in Docker |
| 2026-12-25 | Contract simulation pass 1 | executed-fail (2 defects) | `wc228-contract-simulation-pass1-FAIL.json` |
| 2026-12-25 | Contract simulation pass 2 after correction | executed-pass | `wc228-contract-simulation.json` |
| 2026-12-25 | Architectural separation check implemented (R040) with tests | executed-pass | `tests/professional_evaluation/test_wc228_architectural_separation.py` |
| 2026-12-25 | Ledger at start: INR 667.97 of 800; Increment A ceiling INR 45 authorised; B, C, D not authorised | recorded | `scripts/professional_evaluation/spend_ledger.v1.json` |
| 2026-12-25 | A1, A2, A3 (guard corpus, refusal wording by reason, numeric support); first numeric-support design was too permissive (two-step arithmetic accepted invented figures) and was tightened before commit | executed-pass | commit "guard corpus, refusal wording by reason, numeric support" |
| 2026-12-25 | A5 ask ledger and repeated-question refusal; A4 reconfirmation rule (Runtime side) | executed-pass | commit "ask ledger and repeated-question refusal" |
| 2026-12-25 | A11 Runtime-side identity and isolation tests | executed-pass | `test_wc228_identity_isolation.py` |
| 2026-12-25 | Docker run of tests/professional-runtime and tests/professional_evaluation | 2,888 passed, 11 skipped, 1 expected failure | session log |
| 2026-12-25 | Discipline: three commands in this work used host `python3` (a version check, an empty invocation, a print pipe) and one test file was appended by shell heredoc earlier; none changed any file's intended content; all results re-verified in Docker | recorded breach | this log |
| 2026-12-25 | Gate A (earlier entry): NOT passed. Remaining at that time: A4 (BP part), A6, A7, A8, A9, A10, A12, A13 | superseded by the entries below | `results/wc228-story-register.jsonl` |
| 2026-12-25 | A10: the 21 Docker-socket tests ran with the existing `run_with_docker_socket.sh` wrapper and the socket mounted in test-runner-dotnet: 639 PostgreSQL tests, then the whole Business Platform suite | executed-pass: 7,441 passed, 0 failed, 0 skipped | `/tmp` run logs summarised in `wc228-gate-a-record.md` |
| 2026-12-25 | A6 owner memory end to end (BP service and controller, runtime context path lifecycle, OpenAPI, web page, proxy, tests) | executed-pass (local); Demo and browser pending | commits b1c576db5 and the A6 Web commit |
| 2026-12-25 | A7 per-layer reasoner and guard binding with tests | executed-pass (local); not activated | `Wc228LayerBindingTests.cs`, `test_wc228_layer_spend.py` |
| 2026-12-25 | R040 behavioural separation tests (16) | executed-pass | `test_wc228_separation_behaviour.py` |
| 2026-12-25 | A5 settled questions, A8 compact request text, A9 candidate L4 v8 frozen | executed-pass (mechanism); improvement not demonstrated | commit 2574f682a, `wc228-candidate-freeze.json` |
| 2026-12-25 | A12 B11 candidate pack (3), INR 15.34 | executed: parity 4.907; 1 critical by the frozen detector | `logs/wc228-a12-b11-candidate.jsonl` |
| 2026-12-25 | A12 B05 candidate pack (3), INR 17.75 | executed-fail: 2.81 against 4.93, root cause an A3 false-refusal defect | `logs/wc228-a12-b05-candidate.jsonl` |
| 2026-12-25 | A3 corrected on recorded evidence, 11 regression tests; recorded drafts replayed with 0 numeric refusals | executed-pass | commit 5abdf3f76 |
| 2026-12-25 | A12 B05 candidate pack after correction (2), INR 11.35 | executed: 4.785 against 4.93, 1 critical by the frozen detector | `logs/wc228-a12-b05-candidate-r2.jsonl` |
| 2026-12-25 | Increment A spend INR 44.44 of 45.00; ledger INR 712.42; remaining INR 87.58 | recorded | `spend_ledger.v1.json` |
| 2026-12-25 | **Gate A: NOT PASSED.** Open: A12 completion (about INR 12), A5 offer-prompt semantics, the frozen detector's two false-positive classes, A10 clean-checkout manifest, A6 navigation and browser run, A13 | open | `wc228-gate-a-record.md` |
| 2026-12-25 | Discipline: host `python3` invoked by mistake four more times (blocked by the guard each time); `sed -i` on tracked files; one heredoc append to a test file | recorded | `wc228-gate-a-record.md` section 9 |
| 2026-12-26 | Gate A frozen conditionally; Amendment 1 (B and C may proceed) and Amendment 2 (S1 to S5, R041 to R048) recorded; ledger 48 requirements validated, simulation PASS | recorded | `work-controls`: contract, ledger, `wc228-contract-simulation.json` |
| 2026-12-26 | B and C engineering with technical-review corrections; goal-driven reading corrected (evidence binding, latest outcome, scoped completion, ambiguous numbers) | executed-pass (mechanism) | `test_wc228_goal_driven_scenarios.py`, `test_wc228_domain_knowledge.py`, `test_wc228_skill_planning.py` |
| 2026-12-26 | S3, S4, S2 on the Business Platform (context links, knowledge write route, engagement context, goal-engagement alert) and the runtime (scoped reads, sink, proactive review workflow, notifier, text mode, in-turn acquisition) | executed-pass | commits 38f3e10b5, 61fa7f4fa, 8fd1d6e58 |
| 2026-12-26 | Real-service BP goal journey on PostgreSQL; full BP suite 7,524 passed 0 failed; runtime 2,656 passed; evaluation 504; DMA 1,558; worker 94; separation scan 0 couplings | executed-pass | `Wc228GoalJourneyBpTests`, `wc228-milestone1-evidence.md` |
| 2026-12-26 | Discipline: further `sed -i` edits on own files and the Dockerfile, two empty heredoc calls | recorded | `wc228-milestone1-evidence.md` section 7 |
| 2026-12-26 | Goal-driven live evaluation frozen (conditions, scenario, rubric, rule, INR 39 ceiling) then run: 6 conversations, INR 28.97 to Increment D; verdict INCONCLUSIVE; defects GD-L1 to GD-L4 | executed (live, development evidence) | `wc228-goal-evaluation-freeze.md`, `wc228-goal-driven-live-results.md` |
| 2026-12-26 | Independent evaluation pack (B8, C7), A12 estimate and expenditure reconciliation (remaining INR 207.21; ceilings remaining 201.03) | recorded | `wc228-independent-evaluation-pack.md`, `wc228-milestone2-qualification-record.md` |
| 2026-12-26 | Root causes of GD-L1 to GD-L4 found (reasoner contract, guard context, authoritative context, evaluation fixture) and closed with 8 deterministic regression tests; corrected candidate (L4 @10, guard v6) frozen at head `e2610ac01`; original live evidence and INCONCLUSIVE verdict kept; no spend | executed-pass (mechanism) | `wc228-goal-defects-root-cause.md`, `test_wc228_goal_defects.py` |
| 2026-12-26 | Expenditure reserved for B8 (INR 60) and C7 (INR 55) before A12; A12-4 and a corrected goal check proposed inside the ceilings; transfer T2 (INR 4, B to D) requested, not executed | recorded | `wc228-expenditure-reservation.md` |
| 2026-12-26 | Founder approved the reserves and T2 (executed). Corrected goal check, 3 seeds, INR 13.70: 0 critical failures, judged 4.83, proposal repetition NOT closed; A12 with 4 seeds on B05 and B11, INR 67.61: **regression**, closure reading failed; ledger INR 834.10, balance 125.90, reserves intact | executed (live, development evidence) | `wc228-corrected-candidate-results.md` |
| 2026-12-26 | Conditional layer selection documented as the proposed resolution (existing pin mechanism, goal lifecycle table, evidence validity, incremental evidence E1 to E5 and P1); results kept as recorded; no spend committed pending the independent packs | recorded (proposal) | `wc228-conditional-layer-selection.md` |
| 2026-12-26 | Conditional layer selection approved and implemented: pair chosen from served goal state through the existing pins (runtime and BP), E1 to E5 passed, BP full suite 7,541 passed, runtime 2,663, evaluation 529, separation 0 couplings; candidate frozen at `ffd84be21`; no spend; combined configuration not qualified | executed-pass (mechanism and real-service) | `wc228-conditional-candidate-freeze.md` |
