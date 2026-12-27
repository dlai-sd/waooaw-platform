# WC-229 preparation PR: independent review disposition and carried-forward obligations

Preparation only. This records the independent review outcome and what the preparation pull request does and does not claim.

## 1. Independent review disposition

- **Reviewed candidate:** `4e96d5241be4296c6abc1d2bf2646fec5751bcb2` on `ib/229/dma-professional-competency-preparation`. Outcome: passed for **preparation pull request creation**, not for merge or implementation. RC-01 to RC-07 are closed for preparation; RC-08 is accepted as an explicit EM-1a dependency.
- **Review limitations (as stated by the reviewer):** it inspected the relevant contract sections, the residual register, the financial reference model, the dependency generator and the coverage report. It did not independently run Docker and did not exhaustively audit every acceptance row.
- **Preserved disclosures:** the editing deviations recorded in `wc229-final-author-review.md` (shell edits against the editing-tool rule) and the existing mypy YAML-stub note in `wc229_contract_simulation.py`.

## 2. Commit message rewrite (tree unchanged)

The static preflight (`scripts/preflight_changed.sh`, commitlint as CI runs it) rejected capitalised acronym subjects on 8 commits. To pass it, commit **messages only** were reworded and a `Work Contract: WC-229` body line was added. The reviewed tree is byte-identical: tree `2884afa33c41a865200890bfda9da0ce60dc5fd6` before and after. Because messages changed, every commit SHA changed; the reviewed SHA `4e96d5241be4296c6abc1d2bf2646fec5751bcb2` is retained locally as `backup/wc229-4e96d5241` and is content-equivalent to the PR head apart from this disposition file and the commit messages. No file content was altered by the rewrite.

## 3. What the pull request contains

69 stories (47 WC-229, 10 WC-230, 12 WC-231) and 77 requirements (55, 10, 12); 384 acceptance rows, **not all executable** (AC001 to AC013 OPEN_UNBOUND, AC059 to AC062 REPLACED, 14 candidate mappings pending); 211 atomic obligations (155 bound, 42 `EM1_PENDING_FAILURE_SPEC`, 14 governance evidence); all 52 IR3 dispositions (`registers/independent-review-r3-disposition.csv`) with 10 gated findings preserved; the eight residual dispositions (`registers/independent-review-r3-rc-disposition.csv`); the 44 Founder dispositions and the complete DMA target unchanged. No productive code.

**Story-level adequacy does not imply atomic completeness.** A story marked ADEQUATE has at least one positive and one failure case; only atomic obligations marked BOUND have an obligation-level case.

## 4. Documentation clarification (not a new review cycle)

The coverage report previously described the 42 obligations as "BOUND with a story-level failure case"; the register status is `EM1_PENDING_FAILURE_SPEC` and they are **not** fully covered. The wording is aligned; no new review is requested.

## 5. Implementation acceptance obligations carried forward (not production-readiness claims)

The financial reference model and the dependency graph are specification checks, not production code. The strategic plan (EM-1) must validate before the affected implementation: dependency gate applicability; lot consumption and refund bounds and conflicting replay; period-specific cost authority; migration and consent safety; and complete the 42 obligation-specific failure specifications before productive implementation of the affected obligations (EM-1a).

## 6. Open gates

All release gates stay open: implementation authorisation, P6.8 spike authorisation, ADR acceptance per ADR, margin and Thread Catalog Founder Actions, counsel and tax advice, measured costs, reviewers and sealed set, evaluation expenditure, vendor, sandbox lift, deployment, admission and activation (`registers/dependency-and-gate-register.csv`). **WC-230 and WC-231 numbers are free on `origin/main` but unconfirmed: Founder confirmation is required before merge.**
