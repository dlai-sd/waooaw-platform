# Engineering Delivery Process (authoritative)

Status: authoritative for every office, agent and session that changes this repository. Owner: Platform IT Expert.
Origin: WC-233. Policy rules live in [CI-VALIDATION-SPEED-POLICY.md](CI-VALIDATION-SPEED-POLICY.md); the validation catalogue
`validation/engineering-validation.yaml` is the only definition of which gates run. Other instruction files point here and do not
restate the procedure. If one disagrees with this file, this file wins and the other file is a defect.

**Validate once. Build once. Verify evidence. Promote by digest. Deploy with authority.**

## Session start and after a deploy: findings from independent testing

The customer's experience, the professional's intelligence and business value come first; this step exists to serve them, not to add process.
Independent testers (waooawSyntheticTester) report each finding as one GitHub issue labelled `synthetic-finding`; the issue is the only record of the finding,
the engineering response and the retest (`validation/synthetic-testing/README.md`, "Findings live in GitHub Issues").

- **At the beginning of every engineering session**, before new work: `gh issue list --label synthetic-finding --state open`. Triage what is waiting (reply `CONFIRMED`, `NEED_INFO` or `NOT_A_DEFECT`, add a `priority:*` and a `component:*` label), and tell the Founder the count and the top item in one line. **Triage is investigation only** (reproduce, diagnose, record). Do not implement a product change for a finding unless the Founder has authorised that finding in its issue; until then it carries `awaiting:founder-approval`, and a pull request already prepared for it stays open and untouched.
- **After deploying an authorised fix**, in the issue: remove `status:*`, add `awaiting:dot-retest`, and comment the pull request, merged commit, deployment run and, in plain words, what to retest and what the customer should now see.
- **Never close a finding on your own check.** The Dot's `RETEST_PASSED` comment closes it; your own check is a separate `PIE_VERIFIED` comment. A `RETEST_FAILED` returns it to `status:in-progress`.
- **Autonomous testing is not authority to change the product.** Every class of finding, including an `ACCEPTANCE_DEFECT`, needs the Founder's explicit authorisation in the issue before implementation; an authorised `ACCEPTANCE_DEFECT` is fixed under its own work contract. The exception is a correction necessary to keep the authorised synthetic testing setup itself working.

## The path from edit to merge (the only supported path)

| Step | Command (Docker only; never host Python) | What it does |
|---|---|---|
| 1. Fast check | `scripts/preflight_changed.sh` | Seconds (about 10 s measured): the static gates' own tools on the files you changed |
| 2. State refresh | `sh scripts/run_platform_state_refresh.sh`, then stage the result | Derived documents and the ledger are never edited by hand. Do this **before** validation: it changes the staged tree, and validation evidence is bound to the exact tree |
| 3. Stage and validate | `git add <files>` then `scripts/validate_candidate.sh --expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)"` | **Local admission only (policy V10, ratified 30 December 2026):** the secret scan on the staged candidate, bound to `origin/main`, plus the checks above; seconds, not minutes. Heavy gates are authoritative on hosted CI for the exact head and are mandatory before merge. To run one locally as developer testing, set `WAOOAW_DEVELOPER_PRECHECKS=1`; that result is never a substitute for the hosted one. Refuses unless worktree, HEAD and staged tree match git itself |
| 4. Commit | `git commit -S` (conventional subject, a WC or IB reference) | Commit-msg hook checks the message; nothing else runs on commit. A signature that shows `E` in `git log --format=%G?` is only an unverifiable local key; the commit is still signed |
| 5. Push the branch, prepare and bind | Work on a **named branch** (not a detached HEAD). `git push -u origin <branch>` (no pull request exists yet, so nothing runs). Fill `.github/pull_request_template.md` into `$PWD/test-results/pr-body.md` (documentation-only change with no issue: `Closes #` stays empty, use your own WC as the traceability reference), then `scripts/prepare_pr_body.sh --body-file "$PWD/test-results/pr-body.md" --base origin/main --expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)"` | The one preparation path: reuses valid exact-head evidence, runs only what is missing, writes the PR body bound to the head. The preparer needs the branch to exist on `origin`. Preparing before the PR is opened means the C-065 gate passes on its first look instead of waiting |
| 6. Open the PR | `gh pr create --body-file "$PWD/test-results/pr-body.md"` | For a later commit on an open PR: prepare with `--allow-unpushed-head --update-pr N` (the body is read from the PR), then push |
| 7. Founder review and merge | The Founder only | You never merge your own PR |

`scripts/prepare_pr_body.py`, `scripts/precheck_orchestrator.py` and `scripts/validation_control/run_staged_prechecks.py` are
implementation of steps 3 and 5, not entry points. Do not call them directly, do not pass evidence-file flags by hand, do not run
the lifecycle gate yourself and never bypass `.githooks/pre-push` with `--no-verify`.

## Things that surprise a first-time author

- A new `work-contracts/WC-NNN-*.md` needs `work-contracts/WC-NNN-requirements.yaml` (copy the ledger shape from
  `work-contracts/IMPLEMENTATION-WORK-CONTRACT-TEMPLATE.md`; contract numbers from WC-221 also need the AI-native marker, and
  `scripts/validate_requirement_ledger.py` is the check). The 5-second preflight does not look for a missing ledger; preparation does.
- The state refresh (step 2) normally rewrites `README.md`, `SPRINT-REGISTRY.md` and `constitution/AGENT-ENTRY.md`, even for a
  one-file documentation change. That is expected; stage and commit them with the change.
- The first validation of a new tree has nothing to reuse and pays every selected gate once. Preparation then reuses that evidence for the
  same tree; only the scans that are never reusable run again.
- Fill the PR template by replacing its placeholders; delete sections that do not apply (the Agent Lifecycle Gate when no agent spec is
  touched, the Spec-Code Traceability matrix when no `src/` file is touched). Keep every field name the preparer reads.
- The diff is the whole branch against `origin/main`, so gate selection covers every commit on the branch, not only your last one.

## Evidence rules

- Evidence is bound to the exact tree or head, the base, the changed-file set, the gate configuration and the runner. Anything that
  differs is not reused. Stale or foreign evidence never passes; it is re-run.
- gitleaks and the TypeScript dependency scan are never reused (security freshness).
- Local pre-checks are the admission set only (V10). Hosted CI is authoritative for every heavy gate on the exact pull request head.
- On `main`, a heavy test gate (`test-dotnet:*`, `test-python:*`, `test-web`) is skipped only when its pull request result is verified
  equivalent by `scripts/main_evidence_reuse.py` (V7, ratified 30 December 2026): attested evidence from a successful same-repository pull
  request run of the merged head, equal gate inputs, runner digest, validation configuration, dependencies and environment, not stale. Anything
  unmet runs the gate in full. Security scans, builds, release qualification and the nightly full run are never reused.
- Hosted CodeQL is the only authoritative CodeQL result. There is no mandatory local CodeQL; a local run is a diagnostic.
- Hosted CI selects gates from the catalogue by changed paths and configuration keys. An unknown path or key runs everything.

## Release and deployment

- `main` CI builds the exact-seven release. An unchanged member (same input fingerprint, fresh, attestation and exact-digest scan
  verified) is carried forward with its original build identity; the signed manifest admits all seven and marks each built or
  carried-forward. Any doubt rebuilds. See `scripts/component_fingerprint.py` and `scripts/release_carry_forward.py`.
- `.github/workflows/deploy.yaml` is the sole deployment mechanism for Demo, UAT and Production. It, the deployment engine,
  `scripts/goal006_*`, `infrastructure/` and deployment configuration change only through a deployment Work Contract. The
  protected-boundary record `validation/evidence/wc233/protected-deployment-boundary.json` is verified with
  `python scripts/ci_metrics/protected_boundary.py verify`.

## Governance that does not move

Founder-only: merge, V7 amendment, security settings, spend, deployment authority. Process-control digests
(`validation/process-control.yaml`) are refreshed only in their own Founder-merged step (`verify_process_control.py --refresh`).
