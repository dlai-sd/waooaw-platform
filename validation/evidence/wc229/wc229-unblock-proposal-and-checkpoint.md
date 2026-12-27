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
- **Exact next actions (updated after commit `d25d94442`; S03, S04, P1.9 applicability, P6.11 arithmetic, the P6.8 in-process spike, the WC-231 DB migration and the Founder decision records are done):**
  1. WC-231 C# in `src/business-platform`: a payload writer and per-payload eraser for lesson text, hypothesis and outcome (`Infrastructure/PayloadStoreDbContext.cs` maps `payload_store.operational_payloads`; lessons are written at `Services/Ledger/LedgerStores.cs` around the `INSERT INTO business.ledger_lessons`), erasure events, export, whole-relationship cleanup of erasure events, tests in `tests/business-platform.Tests` using the existing `WC213MemoryDatabase` fixture (it applies migrations; add `99zzzzzzzz-wc231-01-*.sql` to its list). The BP image restore can run out of memory: use the dotnet test runner image, not an image build.
  2. WC-231 consent READ GATE: ADR-068 Amendment 1 is accepted; the gate waits only for the counsel consent wording, because missing consent state must fail closed without breaking relationships that predate the gate (decide the default for existing relationships with the Founder when counsel answers).
  3. Wire `meter/capacity_state.py` into reserve and settle (ADR-066 Addendum 1 is accepted; the in-process spike passed; prove Postgres concurrency in the consolidated programme), then P6.1, P6.7, P6.11 production work and the margin floor read from `bundle_profiles.minimum_margin_pct` (no literal 60 in code).
  4. Wire `intelligence/expertise_applicability.py` into `skill_expertise.py`; author the permitted expertise content under the registers.
  5. WC230-S06 platform-fault suspension credit, S07 (amounts counsel-gated, keep disabled), S08 notice and S10 rollback fence (additive migration).
  6. Open the implementation draft PR when the consolidated Docker programme (T1 to T4) is ready; regenerate `tests/fixtures/professional-evaluation/closure-simulation-results.v1.json` after adding scripts; run `scripts/professional_evaluation/wc229_run_all.sh --check`.
  7. Python tests for the professional runtime need `-e PYTHONPATH=/workspace/src/professional-runtime:/workspace/scripts`.
- **Never:** merge, deploy, spend, bypass a gate, or record a Founder decision.
