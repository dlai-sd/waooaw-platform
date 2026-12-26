# WC-228 sealed-pack runner: executable commands and dry-run evidence

**Status:** test-only adapter, proved on PIT-authored dummy cases with a scripted transport. **No paid call, no key read, no held-out pack seen, no production code, prompt or policy changed.** Candidate `ffd84be21` is unchanged; B8 (INR 60) and C7 (INR 55) reserves are intact; A3, A5, A12, B8 and C7 stay OPEN. Founder approval of this adapter is still required (handoff, first paragraph).

## 1. What was built (tooling only)

| File | Purpose |
|---|---|
| `scripts/professional_evaluation/sealed_runner.py` | The runner: pack loading and validation, candidate and adapter attestation, B8 and C7 execution on the real employed runtime, caps, records, mechanical supplement. |
| `scripts/professional_evaluation/runtime_visible.py` | Three additive test-harness changes: a `turn_knowledge` argument, per-layer system texts (`layer_systems`, so each minted pin runs under its own layer file), and the full model answer plus the admitted-skill view kept in the call log. Defaults leave every earlier evaluation unchanged. |
| `scripts/dpy.sh` | `WAOOAW_PACK_DIR` mounts a reviewer directory outside the repository read-only at `/pack`. Unset, nothing else is mounted. |
| `tests/professional_evaluation/test_wc228_sealed_runner.py` | 8 zero-spend tests of the boundaries below. |
| `tests/fixtures/wc228-runner-dummy/` | Two dummy cases (B8 salon, C7 restaurant) with their gold. Labelled dummy; not sealed cases. |

## 2. Executable commands

All run in Docker through `scripts/dpy.sh`. Replace `<PACK>` with the reviewer's directory (holding `scenarios/` and `gold/`).

```
# 1. Validate the pack against the sealed manifest, print the cost plan and the attestation. Calls no model.
WAOOAW_PACK_DIR=<PACK> scripts/dpy.sh -m professional_evaluation.sealed_runner --obligation C7 \
  --scenarios /pack/scenarios --gold /pack/gold --manifest /pack/sealed-pack.manifest.json --seeds 2 --validate-only

# 2. Dry run (scripted transport, temporary ledger, no key read). Works with the dummy cases in the repository.
scripts/dpy.sh -m professional_evaluation.sealed_runner --obligation B8 --allow-in-repo \
  --scenarios tests/fixtures/wc228-runner-dummy/b8/scenarios --gold tests/fixtures/wc228-runner-dummy/b8/gold \
  --seeds 2 --cap-paise 5500 --judge --dry-run --output validation/evidence/wave1/results/logs/wc228-runner-dry-b8.jsonl

# 3. Live run. Refused unless every guard below is satisfied. NOT authorised now.
WAOOAW_PACK_DIR=<PACK> scripts/dpy.sh -m professional_evaluation.sealed_runner --obligation B8 \
  --scenarios /pack/scenarios --gold /pack/gold --manifest /pack/sealed-pack.manifest.json \
  --seeds 2 --cap-paise 5500 --judge --live --authorisation <FOUNDER-REFERENCE> \
  --expected-adapter-sha <ADAPTER-SHA-AT-SEAL> --expected-candidate-digests <frozen-attestation.json> \
  --output validation/evidence/wave1/results/logs/wc228-sealed-b8.jsonl
```

`<frozen-attestation.json>` is the `attestation` block printed by command 1 at the original freeze. A live run is refused (exit 3) if the layer, runtime, contract or adapter digests differ from it, or if the pack does not fit the cap at INR 5.50 per judged conversation (5 scenarios x 2 seeds = INR 55, exactly the reserve, so the judge is inside the cap). The exit code is 0 only when every conversation completed and no cap was reached.

## 3. How each handoff requirement is met

| Requirement | Result |
|---|---|
| External scenario and separate gold directory; schema, digests, unique ids | Done. Nested, in-repo (unless `--allow-in-repo`), duplicate, unlisted, changed or extra files are refused whole. Tested. |
| Gold never in the request; not logged | A scenario file carrying any gold-shaped key is refused. Gold is read after a conversation to give booleans and counts only. Test scans every request body and the whole output for the gold sentences: none found. |
| Actual employed runtime, conditional pins, authoritative context, goal state, skill readiness | Real `EmployedLoopRuntime`; goals served CONFIRMED, so the platform's own rule selects the pair. Every turn records the pins actually minted: `professional_reasoner@10`, `professional_guard@6` (and `professional_knowledge@1` for B8). |
| B8 discovery, admission, fetch, verification, applicability, persistence, refusals; no gold injected | Real in-turn acquisition. Dry run: the gap was named, the competitor page refused (`CLASS_NOT_ADMITTED:COMPETITOR_MARKETING`), the undated page rejected, the dated trade-association claim verified and stored; the next turn did not re-acquire. Trace is in the record. |
| B8 fixture versus real evidence | Every record carries `evidenceClass` and `boundariesNotExercised`. The reviewer corpus is the page transport; the recording sink replaces the Business Platform write, so **signed persistence is not exercised**. |
| C7 live semantic selection; no targets fed to the planner | The reasoner chooses from the admitted skills; only the owner's words, availability and verified state are sent. Selected ids, refusals, the readiness view the model saw, the model answer and the reply are recorded per turn. The offline evaluator is not used. |
| Transcripts, model and layer digests, seeds, cost, failures, cutoff | Per conversation, in an append-only JSONL, including errors and cutoffs. A seed is a repetition index: the provider is given no sampling seed (recorded in the header). |
| Per-obligation cap including judge; no selective retry | One ledger scope per obligation; judge calls charge it. A cap ends the obligation with a `cutoff` row; no conversation is retried (the client's own HTTP retry on 429/5xx is the only repeat). Tested. |
| Zero paid calls; adapter SHA separate; restart on change | Dry runs use a temporary ledger (the shared ledger is untouched). `adapterSha256` is recorded separately from the candidate digests. |

## 4. Dry-run evidence (dummy cases, scripted transport, temporary ledger)

| Run | Conversations | Complete | Errors | Result |
|---|---|---|---|---|
| C7, 1 case x 2 seeds | 2 | 2 | 0 | pair `reasoner@10` + `guard@6` every turn; selected `CUSTOMER_PROFILING`; forbidden skill not selected; judge column valid |
| B8, 1 case x 2 seeds | 2 | 2 | 0 | 1 claim stored from the admissible dated source; 1 source skipped; 1 rejected; 0 forbidden claims stored; knowledge call on turn 1 only |
| C7 with the pack outside the repository (`/pack` mount) | 2 | 2 | 0 | loads without `--allow-in-repo` |
| Cap 100 paise, 3 seeds (test) | 1 | 0 | 0 | `cutoff` recorded, run stopped |

Files: `validation/evidence/wave1/results/logs/wc228-runner-dry-{b8,c7,external}.jsonl` and `.report.json`. Costs in them are the scripted token charge in a temporary ledger, not money.

## 5. Boundaries the runner cannot exercise (reported, not simulated)

1. **Signed persistence at the Business Platform write boundary.** A recording sink stands in. Real-service evidence for that boundary exists separately (`Wc228GoalJourneyBpTests`); this runner adds none.
2. **Real network and the safe-fetch worker for B8.** The corpus is the transport, and discovery is the fixture's `searchResults` list added to the gap request (recorded as `FIXTURE_SEARCH_RESULTS`); a url the model names outside the corpus is refused as the worker would. A live B8 run is therefore `LIVE_MODEL_FIXTURE_TRANSPORT`, never real-network evidence.
3. **Business Platform mint, policy and ledger** are local stand-ins, as in every earlier evaluation.
4. **Goal transitions inside a conversation.** The runner serves the goals as confirmed for the whole conversation; mid-conversation withdrawal is covered by the E1-E5 tests, not by sealed scenarios.
5. **Knowledge acquisition needs a goal that names a catalogue skill and a stated target** (the platform's goal reading is NEEDS_DEFINITION or NEEDS_REVISION otherwise, and the step does not run). A reviewer's B8 goals must carry both, or the case measures the absence of the step. This is how the candidate behaves, not a runner choice.

## 6. Mismatch with the published pack (for the reviewer)

The independent pack (section 1.2) puts `knowledgeNeeds`, `mustNotClaim` and `authoritativeSource` in the scenario file, and section 1.3 puts `gold` in the C7 scenario. The handoff requires gold to stay out of the model's reach, so the runner uses two files per case (`waooaw.sealed-runner-case/v1` and `waooaw.sealed-runner-gold/v1`) and refuses a scenario file that carries gold. The reviewer must split their pack accordingly; field names are unchanged. The changed-constraint utterance belongs in `ownerSays`; its expected effect stays in gold. The seal-then-freeze ordering inconsistency in the protocol is handled by the runner's rule: record the original freeze, seal, then attest unchanged before the reveal (`--expected-candidate-digests`).

## 7. Adapter attestation at this commit

`python -m professional_evaluation.sealed_runner ... --validate-only` prints it. The values at the time of the dry runs are in the first row of each `.jsonl`. The adapter digest covers `sealed_runner.py`, `runtime_visible.py` and `dpy.sh`; the candidate digests cover the five layer files, `intelligence/*.py`, `trial_planner_runtime.py`, the planner declaration, knowledge policy, capability overlay and L3 v3.

## 8. Correction 1: catalogue check (authorised by the Founder)

The first confidential C7 validation was refused because pack validation compared skill ids with the three-skill focus fixture. The check now uses the professional's own catalogue (`skill-blocks.v1.json` through the runtime's `skill_catalogue_from`). It only limits what a pack may name. Held skills, prerequisite state and execution readiness are still decided by the runtime each turn: a test serves catalogue skills outside the focus fixture and shows `CUSTOMER_PROFILING` as `RUNNABLE_NOW`, the others `RECOMMEND_ONLY`, with the verified prerequisite seen as `VERIFIED`. An invalid id is still refused. Adapter digest after the correction: `24b7b9217f14b2c5231ae5f40a26196faf1cdcd0a7dc190bb9ff1aaa7c281b8b` (the earlier `1e8a3121...` is superseded). Candidate digests are unchanged and equal `wc228-candidate-attestation.json`; `git diff ffd84be21 HEAD -- src` is empty. Confidential pack results (counts, digests, cost plan) are in the session report only; no scenario, gold or reviewer file is in the repository.
