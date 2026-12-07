---
name: forward-fix-demo-iteration
description: "Use when: the Founder asks for the forward fix approach while testing on Demo with synthetic customers: fix on a local branch, prove in Docker, deploy to Demo with the Azure CLI only when Docker cannot reproduce, keep a ledger of live-only changes, and finish with one retrospective PR that is deployed as the formal release."
---

# Forward-Fix Demo Iteration

Default testing (Skills 24 and 26) finds defects, batches the fixes and re-runs after the next deployment. A full cycle of
pull request, prechecks, merge checks and deployment is slow and costly. When the Founder says to use the forward fix
approach, this skill replaces the batching rule for that session only. It never applies unless the Founder asked for it in
the current conversation; record the quotation in the session notes and in the final PR.

## Scope

- Demo only. Never UAT or Production, never a live provider with spend, never a Founder-owned limit or step-up on any other
  environment.
- A Demo test limit (for example the web link limit) may be raised only under this instruction, only for test runs, and it is
  written in the ledger as live-only so the next deployment resetting it is expected.

## The loop

1. **Find and classify** the defect: product, harness, environment or governance. Read the evidence (logs, network trail,
   report) before changing anything. Test code that does not wait, or that races the page, is a harness defect.
2. **Fix on the local session branch** (`ib/{IB}/forward-fix-...`), the smallest change that removes the cause.
3. **Prove in Docker** with the smallest set that covers the change: the harness unit tests, the static gates, the pipeline
   tests that read the changed file. Host Python, host `az` and virtual environments are never used.
4. **Deploy to Demo with the Azure CLI only when Docker cannot reproduce it** (it needs the Demo network, a vault, a live
   provider or a deployed revision):
   - Image: build locally, push to the Demo registry, `az containerapp update --image <repo>@<digest>`.
   - Setting: `az containerapp update --set-env-vars ...`. Read the current value first and change only the key you mean to.
   - Database: only through the update job and a file with the `-- wc177-apply: update` header and no BEGIN or COMMIT.
     Never edit an init file that Demo has already applied; add a new numbered file (the ledger digest refuses a changed one).
   - Vault: through a short-lived job inside the Demo network that generates or validates the value and prints no secret.
   - After each update, wait for the new revision to be Healthy, then deactivate the old ones (Multiple revision mode; idle
     revisions exhaust the PgBouncer connection budget). If Demo apps are stopped (the 16:30 UTC schedule), start them with
     the ARM start call, services first and web last.
5. **Commit the fix on the branch** with a WC reference and a subject of at most 100 characters, in lower case.
6. **Re-run only the affected step** with `FAST=1 PLAYWRIGHT_ARGS="-g S7\scovers" scripts/run_acceptance_with_synthetic_customers.sh JOURNEY`
   on the same customers (about 20 to 30 seconds). FAST keeps earlier results, the signed-in sessions and the vault secrets
   (cached for 30 minutes under the harness-private folder) and skips the compile, probe and finalize steps; a full run
   without FAST produces the evidence report. Use **fresh customers** only when a one-way state (a paid Hire, Emergency Stop,
   WhatsApp link) was used and the step needs the state before it. Do not stop to ask between fixes; stop only for the
   conditions below. Make a fresh pair with `create --count 2 --replace-all` (one in-network job, about 80 seconds, instead of
   about 3.5 minutes for delete then create), and delete the test customers when the iteration ends (Demo allows 20 at a time).
   Keep one pair per journey that leaves a one-way state; a pair reused after Emergency Stop shows a stopped relationship.

## The ledger

Keep one table for the session: each live-only change (setting, image, vault value, applied database file, revision), why, when
and how it becomes durable (Terraform, pipeline, init file, test change). A deployment resets anything not made durable.

## Finishing

When the full run is complete, open **one retrospective PR** from the session branch. It carries every fix already on the
branch, the durable form of each ledger row, the updated skills and runbooks, and the evidence of the final run. Rules:

- The Founder merges it and dispatches a fresh deployment as the formal release; this office never dispatches.
- Hand-write the body from the pull request template and bind it to the pushed head. Run `scripts/prepare_pr_body.sh` only
  when a changed path needs the runtime lifecycle gate (the workload Terraform module, the professional runtime); then run it
  with the absolute body path, after `sh scripts/run_platform_state_refresh.sh`.
- After the formal deployment, verify the ledger rows survived it and re-run the journeys once.

## Evidence

- The Founder's instruction quotation and the ledger.
- Per defect: class, cause, the Docker result, whether a live deploy was needed and why.
- Final run: per-step verdicts, with BLOCKED-BY-FLAG and NOT-COVERED stated honestly and never counted as passes.

## Stop conditions

Stop when the target is not Demo; when a fix needs a secret value in chat or in git; when a change could lose customer data;
when a run would spend a live provider; when a rate limiter or step-up guarding real customers is the subject; when the
Founder says stop. Report the state and the ledger.
