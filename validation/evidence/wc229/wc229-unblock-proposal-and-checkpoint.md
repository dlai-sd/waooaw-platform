# WC-229, WC-230 and WC-231: unblock proposal and continuation checkpoint

Written 2026-12-27 by the Platform IT Expert. Branch `ib/229/dma-professional-competency-implementation`; main baseline `c9dc123400d2b7faf73650ec307ca53ad1cf27b4`.

## 1. Founder-style unblock proposal (decisions that release the most work for the least risk)

The Founder asked what would unblock progress. Every item is a recommendation; none is assumed, signed or recorded. Order is by how much work each releases.

| # | Decision | Recommendation | What it releases | Cost and risk |
|---|---|---|---|---|
| 1 | **Accept ADR-068 Amendment 1** (lesson storage, chain, matching) with the exact text in `wc229-adr-amendment-texts-for-review.md` | Accept as written. It restates ADR-068 decision 7 and the Constitutional Analyst determination | WC231-S01, S02, S03, S07, S10, S12 and P4.6, P4.7: the whole learning chain | No spend. Reversible: additive migrations behind a flag |
| 2 | **Accept ADR-066 Addendum 1** (pooled capacity, exposure, lots, late success) | Accept as written | P6.8 follow-on, P6.1, P6.7, P6.11, WC230-S05: the whole commercial core | No spend. Starter and prices stay inactive |
| 3 | **Accept ADR-069 Addendum 1** (consent) and **ADR-074 Amendment 1** (planning) | Accept both; consent wording still goes to counsel | WC231-S04 consent gate, P3.4 format rules, P1.7, P6.9 | No spend |
| 4 | **Engage counsel once** for one bounded written opinion covering refund period and cooling-off, the keep-to-period-end election, credit-claim period, old-rule remedy, consent wording and digest as personal data; and the tax adviser for GST on refunds | Approve one bounded engagement with a stated fee ceiling | Turns every counsel-BLOCKED operation in WC-230 and WC-231 into buildable work and lets the policy text be published (WC230-S09) | A fee you set. Without it those operations stay BLOCKED and customers keep the lawful immediate-termination rights only |
| 5 | **Issue the 60% margin Founder Action (I-2)** with the exact cost-floor text | Issue as drafted; keep Starter blocked | Release of package authorisation work; the margin floor becomes enforceable code | No spend; no price registered by it |
| 6 | **Authorise the first evaluation budget and name two reviewers** (one domain expert, one independent) | Approve a small first run: appointment services only, one archetype | Starts qualification (T5), which is the only way to claim professional quality | A fee ceiling you set; nothing is claimed until reviewers pass it |
| 7 | **Choose the video, voice and avatar vendor route** or confirm the deferral | Keep deferral until the first customers use image and text work | Phase 2 and 3 media. Disclosure to prospects already protects honesty | Deferral costs nothing; choosing costs a vendor contract |
| 8 | **Confirm WC-230 and WC-231 numbers** | Treat the merge as confirmation | Registry entries | None |

Items 1 to 3 cost nothing and release most of the engineering. Doing them first lets the build proceed without any default-off workaround.

## 2. Reconciliation of implementation against the plan

| Scope | State |
|---|---|
| Plan, traceability (69 stories, 77 requirements), 42 failure specifications | Done and pushed |
| WC230-S01 immediate termination, second-precision pro rata | Core implemented behind `WC230_LIFECYCLE_CONFORMANCE` (default off); 57 tests passed in a scoped Docker run |
| WC230-S02 election | Service parameter only; API deferred (counsel) |
| Everything else (66 stories) | Not started |

Work that is dependency-cleared and still to do, in consolidated order: WC-230 S03, S04, S06, S07 (shared credit and cost-record code in `payment/lifecycle.py` and `invoicing/hooks.py`); WC-230 S08, S10 (migration notice and rollback fence); one WC-231 additive migration series (payload reference, erasure events, consent events with epoch) as the shared foundation SF-3 behind a default-off flag; the P6.8 synthetic schema-copy spike (tests CT-C01 to CT-C09); then WS-5 and WS-9 expertise infrastructure (asset lifecycle, applicability, precedence, freshness). WC231 S01 to S03 and S12 are built behind a flag even though ADR-068 is unaccepted, and are not claimed accepted.

## 3. Durable continuation checkpoint

- **Branch and commit:** `ib/229/dma-professional-competency-implementation`, commit recorded in git after this file (see `git log -1`).
- **Read first:** `wc229-strategic-implementation-plan.md`, `registers/strategic-plan-traceability.csv`, `wc229-implementation-progress.md`, this file.
- **Rules to keep:** edit with the editing tools only (no `sed -i`, no `rm`); do not run `ruff format` on whole existing files (it reflowed `payment/lifecycle.py` and had to be reverted; run `ruff check --select F,E9,I001` and fix import order only); the repo test settings stub `config.settings` as a `MagicMock`, so read flags as `getattr(settings, "NAME", False) is True`; moving untracked files makes the tree dirty for the AI-native ratchet, so use `.git/info/exclude` instead; after adding scripts regenerate `tests/fixtures/professional-evaluation/closure-simulation-results.v1.json` with `python -m professional_evaluation.closure_simulation --write`; run `scripts/professional_evaluation/wc229_run_all.sh --check` before a push.
- **Exact next actions (updated after commit `5a55143f6`; S03, S04, P1.9 applicability and P6.11 arithmetic are done):**
  1. WC230-S06 platform-fault suspension credit beyond 24 hours; WC230-S07 credit-note linkage and cost record (amounts counsel-gated); WC230-S08 notice and S10 rollback fence (both need an additive migration).
  2. WC231 migration `infrastructure/postgres/init/99zzzzzzzz-wc231-01-*.sql` (additive; follow the `-- wc177-apply: update` header and `SET LOCAL ROLE bp_owner` convention of `99zzzzzzzz-wc213-04`), validated in a throwaway Postgres container before commit; the consent read gate waits for ADR-069 and counsel wording because missing consent state must fail closed without breaking existing relationships.
  3. Wire `intelligence/expertise_applicability.py` into `skill_expertise.py` and `meter/capacity_state.py` into reserve and settle once ADR-066 is accepted and the P6.8 spike has run.
  4. P6.8 spike harness under `tests/billing-engine/` on a schema copy.
  5. Python tests for the professional runtime need `-e PYTHONPATH=/workspace/src/professional-runtime:/workspace/scripts`.
  6. Then one consolidated Docker programme (T1 to T4), root-cause classification, final regression, and the implementation PR.
- **Never:** merge, deploy, spend, bypass a gate, or record a Founder decision.
