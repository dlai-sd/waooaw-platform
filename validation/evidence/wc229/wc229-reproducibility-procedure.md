# WC-229 reproducibility procedure (closes IR3-45, IR3-48)

Preparation only. Docker only (C-080): no host Python.

## Inputs (all committed)

- `validation/evidence/wc229/research/DMA-PIT-Handover-v69.zip` and `.sha256`. `scripts/professional_evaluation/wc229_research.py` verifies the archive checksum, extracts to a temporary cache and verifies every member against the bundle's own `SHA256SUMS.txt`. No temporary path is needed from the reviewer.
- The three contracts, their ledgers, the specification and the generators.

## Procedure on a clean checkout

1. `git clone --branch ib/229/dma-professional-competency-preparation https://github.com/dlai-sd/waooaw-platform.git` and check out the reviewed commit.
2. Build or pull the Docker test runner image `waooaw-platform-test-runner-python:local` (docker compose profile `test-python`).
3. Run `scripts/professional_evaluation/wc229_run_all.sh --check`. It runs, in the runner image: the generator checks (traceability, CSA register, CBA model, workstream map, dependency graph, Founder package), the contract simulation, the consistency check, the financial-state reference model, and the requirement-ledger validator for WC-229, WC-230 and WC-231. Exit 0 and the line `WC-229 reproducibility: PASS` mean every register is current and every check passes.
4. To regenerate after an edit: `scripts/professional_evaluation/wc229_run_all.sh --write`, then recompute each contract's `sha256sum`, update `contract_digest` in its ledger, and rerun with `--check`.

## Generator restoration review (IR3-48)

At commit `ffd89cd09` the file `wc229_csa_register.py` had been truncated in the working tree and restored from git. The complete diff against the CSA commit `8dfb2e2` (`git diff 8dfb2e2..ffd89cd09 -- scripts/professional_evaluation/wc229_csa_register.py`) is 15 insertions and 3 deletions: the import of the acceptance-extension module, the 25 percent reallocation correction (replacing 20 percent) in two lines, the extension fixtures, and the extra trace rows and story binding. Nothing else changed. During the session several edits were made with shell tools (`sed -i` and a heredoc append) against the rule that files are changed only with the editing tools; the results were re-read and the generators regenerate identical output. The sources of every change are visible in the diff and the generators are deterministic.

## Verification results

Recorded in `wc229-final-author-review.md` (section Verification) for the closing commit, including a clean-clone run.
