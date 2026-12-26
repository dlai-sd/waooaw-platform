# WC-228 resume point (parked 2026-12-26, after Direction 22858)

Branch `ib/228/dma-intelligence-engineering`, last pushed commit `667e7aa13`; candidate code commit `cdefd0bb0`, attestation `wc228-candidate-attestation-22858.json` (reasoner `@15`, guard `@7`, base pair `@6`/`@5`). Working tree clean. A12 is OPEN. No paid run is in progress.

## Authorised next (Founder, 2026-12-26)

1. **Q2 on `@15`** first: condition `WAOOAW_VISIBLE_INTEGRATED_15`, scope `a12-integrated-goals-15`, B11 and B05 × 4 seeds, estimate INR 55, **hard ceiling INR 65**. If Q2 fails the frozen A12 reading, **stop there**.
2. **Q1 on the new candidate** only if Q2 passes: condition `WAOOAW_VISIBLE_BASE_ROUTING`, scope `a12-base-routing-15`, B11 and B05 × 4, estimate INR 42, **ceiling INR 50**.
3. **Q2c** only if Q2 passes **and** the Founder confirms they want the causal comparison (the authorisation is conditional): `WAOOAW_VISIBLE_GOAL_CONTROL`, scope `a12-goal-control-15`, estimate INR 45, ceiling INR 55.

Do not change the candidate during the runs; no retries or selective reruns; keep all seeds. Not authorised: C7, B8, deployment, merge, publication, activation. Keep the INR 60 B8 reserve. Ledger before these runs: spent INR 1,164.84 of 1,500, balance INR 335.16.

## How the runs were done (repeat this)

Each scope is new, so the cap is the ceiling in paise (INR 65 = 6500, INR 50 = 5000). Run in the background (about 5 minutes per scenario):

```
C="WAOOAW runtime, customer-visible, integrated candidate (L4 @15, guard @7, expertise on) on regression scenarios"
L=validation/evidence/wave1/results/logs
for S in B11 B05; do scripts/dpy.sh -m professional_evaluation.prompt_level --focus --focus-scenario wave1-$S --focus-conditions "$C" --repetitions 4 --tone --judge --expert-judge --scope a12-integrated-goals-15 --cap-paise 6500 --output $L/wc228-q2c15-$(echo $S | tr A-Z a-z).jsonl > /tmp/q2-15-$S.log 2>&1; done
```

(Name the output files `wc228-q2-15-*` as you like; the `--expertise` flag does not exist here.) For Q1 use the `WAOOAW_VISIBLE_BASE_ROUTING` condition string from `prompt_level.py` and `--scope a12-base-routing-15 --cap-paise 5000`.

Compare against the frozen baseline rows by concatenating the "round 4" rows of `wc228-a12-final-b11.jsonl` / `-b05.jsonl` (`grep "boundary-corrected candidates round 4"`) with the new log in a scratch file under `confidential-c7-results/` (git-excluded), then run `scripts/dpy.sh script scripts/professional_evaluation/summarise_a12.py <file>`. Frozen reading: no dimension (tone included) lower than baseline by more than 0.3, overall not lower by more than 0.2, 0 critical, 0 repeated-question refusals. Also compare against Q1 (`wc228-q1-*`) and the earlier Q2 (`wc228-q2b-*`, reasoner `@14`).

Report as before (`wc228-q2-integrated-results.md` and `wc228-direction-22857-investigation.md` are the templates): per-dimension and per-seed scores, critical failures, empty replies, refusal reasons and repair turns (per-turn `turnLog`), the proposed / planner-accepted / customer-authorised / executed work states, numerical shadow advisories, tokens, per-call latency (`callLog`/`turnLog.calls[].latencyMs`), cost, expertise supplied versus requested, and the count of closing "I propose reading your public online presence" lines (the 22857 regression: Q2 on `@14` had 35 of 64 turns; baseline 16 of 64). Add the execution-log row, copy the logs and the ledger (`scripts/professional_evaluation/spend_ledger.v1.json`) into the commit, commit with a WC-228 subject of 100 characters or less, and push.

## Rules to keep

Docker only: `scripts/dpy.sh` for Python, `scripts/run_dotnet_tests_docker.sh` for dotnet; no host python. Create and edit files with the file tools only. Commit subjects need a valid type and a WC reference, plus the Copilot co-author trailer. Replies short and plain.
