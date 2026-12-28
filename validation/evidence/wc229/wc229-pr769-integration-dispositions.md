# WC-229 PR #769 integration: disposition of the 12 divergent commits

Merge-base of the PR branch and the WIP branch: `63ae54469`. The PR branch held 12 commits the WIP branch
did not hold by hash. Each commit was compared by stable patch-id and by file against the WIP head.

Finding: every one of the 12 commits is patch-identical (git patch-id --stable, confirmed by git cherry) to a WIP
commit. They are earlier copies of the same changes under different hashes; none carries behaviour absent from the
WIP tree, which also holds all later work (R1 to R8, G-30 to G-34, candidates 1 to 3).

Disposition: DUPLICATE-OF-WIP (same patch), kept in history (not discarded). The PR branch is advanced by a normal
fast-forward integration commit whose tree is the WIP tree; PR history is preserved and no force-push is used.

| PR #769 commit | files | WIP twin | Disposition |
|---|---|---|---|
| `b07278a61` feat(wc229): T6 capability inventory and capacity plan validation (P1. | 16 | `fde98f629` | duplicate, history preserved |
| `086441721` feat(dma): declare 17 of the 26 target employed capabilities (default  | 9 | `2c7767cee` | duplicate, history preserved |
| `66a8d26cb` feat(wc229): assignment composition recovery with no false receipt (P1 | 6 | `6793f3ca2` | duplicate, history preserved |
| `0a3448e86` feat(wc229): refuse causal claims from observation in performance repo | 6 | `b4cf3c195` | duplicate, history preserved |
| `ef0421d50` feat(dma): experiment brief payload and verdict with no metric switchi | 10 | `77ff7144f` | duplicate, history preserved |
| `cf9e58662` fix(dma): quarterly review pairs predictions with results only when co | 7 | `b1da5d728` | duplicate, history preserved |
| `a9db8dbe1` feat(dma): economics envelope with the fee inside the budget and no pr | 10 | `d76797263` | duplicate, history preserved |
| `f215b1869` feat(dma): customer contribution margin in the envelope; record WD-53 | 8 | `3d5688b56` | duplicate, history preserved |
| `813860d64` fix(dma): ledger free text cannot reach report comparison rows (P6.5) | 5 | `c953fc2b3` | duplicate, history preserved |
| `198c23c3b` feat(wc229): enforce separation of commercial and customer economics ( | 6 | `7a1778b95` | duplicate, history preserved |
| `9a945c2c5` docs(wc229): record final-candidate verification at 198c23c3b | 1 | `c0546e65b` | duplicate, history preserved |
| `089efa7d9` chore(wc229): platform state refresh | 4 | `c8c0291dd` | duplicate, history preserved |

Compliance: the WIP history contains one commit whose subject fails commitlint
(`docs(wc229): G-31 decision items and G-32 restated`). It is not brought into the PR history. The integration commit
carries a compliant subject, and the original WIP head, the three closure tags and the WIP branch stay unchanged
as the traceability source.
