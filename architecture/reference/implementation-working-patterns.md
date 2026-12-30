# Implementation Working Patterns For The Platform IT Expert

## Record Control

| Field | Value |
|---|---|
| Authoring office | Platform IT Expert (Office 10, INST-010), 2026-12-11 |
| Purpose | A fresh session per work contract starts fast and cheap: read this note, the engineering map, `constitution/PROJECT_STATE.md` and the one contract, and nothing else first |
| Authority | Records working practice only. It grants no authority and changes no rule; the work contract, the standards and the Founder's instructions govern |
| Keep current | Every run that learns a new pattern or a new slip adds one line here |

## Start of a session

1. Read `architecture/reference/ENGINEERING-MAP.md`; find code with `sh scripts/run_engineering_map.sh --find <term>` (Docker) and open only the files it names.
2. Read `constitution/PROJECT_STATE.md` (one table of the mesh contracts) and the one contract and its ledger (`work-contracts/WC-NNN-*.md`, `WC-NNN-requirements.yaml`).
3. Branch from `origin/main`: `ib/NNN/<slug>`. Pull request rules: lower-case conventional commit subjects ending `(WC-NNN)`, body lines of 100 characters or fewer, the `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>` trailer.
4. Work order: implement all stories, then one Docker pass, fix by requirement id, then fill the ledger.

## Standing rules (every contract)

- Docker only: no host Python, `pip`, `pytest`, `mypy` or `ruff`, not even a one-line `print`. Gate scripts such as `run_python_test_gate.sh` also run **inside** the runner image, never on the host.
- File changes with the edit or create tools only; no `sed -i`, no shell heredocs for file content.
- No credential in DMA or in any result, log or database row an agent can read; DMA returns proposals only; no new tool beyond the nine of pack A; every switch defaults off; no setting value in the demo, UAT or Production JSON; `PublishSandboxOnly` is never lifted by an implementer.
- Never edit ADRs, `ROADMAP.md`, Class 1 documents or the contract; never merge; do not watch CI after pushing.
- Platform code (`src/business-platform`, `src/professional-runtime`) names no agent: no whole-word "DMA" or "digital marketing".

## Commands

| Need | Command (always inside Docker) |
|---|---|
| Python gate | `docker run --rm -u $(id -u):$(id -g) -v "$PWD":/workspace -w /workspace -e HOME=/tmp -e PYTHONDONTWRITEBYTECODE=1 -e PYTHONPATH=/workspace waooaw-platform-test-runner-python:local sh scripts/validation_control/run_python_test_gate.sh <svc> <src> <mypypath> <tests...>`; the arguments per service are in `validation/engineering-validation.yaml` (`test-professional-runtime`, `test-digital-marketing-agent`, `test-ai-runtime`) |
| Python test groups | Run professional-runtime, ai-runtime and DMA tests in separate pytest invocations; combined runs show order-dependent failures |
| .NET build and test | `docker run --rm --network host -u 0:0 -e HOME=/tmp -e DOTNET_CLI_HOME=/tmp -e GITHUB_WORKSPACE=/workspace -e TESTCONTAINERS_RYUK_DISABLED=true -v /var/run/docker.sock:/var/run/docker.sock -v /tmp/art-X:/art -v "$PWD":/workspace -w /workspace waooaw-platform-test-runner-dotnet:local dotnet test tests/business-platform.Tests/business-platform.Tests.csproj --nologo -v q -warnaserror --artifacts-path /art --settings tests/coverage.runsettings --collect:"XPlat Code Coverage" --results-directory /art/cov`; gate is 90% line and 80% branch; one docker .NET command at a time per artifacts directory |
| Ledger | `python scripts/validate_requirement_ledger.py --ledger work-contracts/WC-NNN-requirements.yaml --contract work-contracts/WC-NNN-<slug>.md` in the Python runner |
| Postgres init chain | `scripts/wc124_init_chain_lint.py`; update-class files start `-- wc177-apply: update`, no BEGIN/COMMIT; an enum owned by another schema must be found through a column |
| Format | csharpier through the `waooaw-validation-runner-dotnet` image; biome through `waooaw-validation-runner-typescript` |
| Secrets scan | `docker run --rm -v "$PWD":/repo -w /repo zricethezav/gitleaks:latest git /repo --log-opts="origin/main..HEAD" --no-banner --redact -v`; fake test credentials get a `.gitleaksignore` fingerprint that names the original commit |
| State refresh | `sh scripts/run_platform_state_refresh.sh` before the last commit, then `git checkout goals logs CSharpier` |
| Docker daemon died | `sudo -A /usr/local/share/docker-init.sh true` |

## Pull request

The authoritative procedure is `standards/ENGINEERING-DELIVERY-PROCESS.md`; this section lists only repository-specific habits.

1. Push the branch, then `scripts/prepare_pr_body.sh --body-file "$PWD/test-results/pr-body-NNN.md" --base origin/main --expected-worktree "$PWD" --expected-head "$(git rev-parse HEAD)"` (absolute body path; log to `/tmp`; worktree must be committed). Run `scripts/validate_candidate.sh` first on the staged tree so preparation reuses its evidence.
2. `gh pr create` with the repository template, then the comment `@dlai-sd Ready for Founder review and merge. PR is complete.`
3. `PROJECT_STATE.md` must stay under 200 lines (`tests/platform/test_platform_state_derivation.py`); keep one table row per contract.
4. Never `git add -A` while scratch files sit in `test-results/` or `/tmp` copies of the tree; check `git status` first.

## Sub-agent packages (only with the Founder's agreement; they cost real money)

- Write one shared brief per contract (repo, contract, rule list above, closed settings keys, who owns which shared file) and one package per stack and component. Give every package its own artifacts directory and its own new files; the lead alone edits `Program.cs`, the skill registry, the two skill manifests, the ledger and the status pages.
- A skill package exports `OPERATIONS`, `STEPPED_OPERATIONS`, `PAYLOAD_TYPES`, a fragment with `__DIGEST__:<TYPE>` placeholders, payload schemas (`<TYPE>.schema.json`), a draft `.l4.md` layer, tests named as the rows say and fixtures named `skill-<id>-<case>.json`. Merge fragments with a short Docker script (digest is the sha256 of the schema file bytes), then delete the fragments folder.
- Cost: parallel packages cost roughly 1.3 to 1.8 times a sequential run (each re-reads the brief and packs); a budget cut-off forces relaunches, so keep packages small.

## Slips and lessons (do not repeat)

- Host `python3` calls, even empty ones, and running a gate script on the host; scratch matrix files committed by mistake.
- Services that consume the scoped `IExecutorPreflight` must be scoped or the host fails to start.
- The owner-prose guard rejects output strings of four or more words (underscores split words); a payload type's digest must match its schema file.
- Internal routes need a workload grant in `infrastructure/workload-identity/registry.yaml`, and the grouped grant secret has a 4 KiB headroom rule: add a grant only together with its first caller, and keep route and operation names short until a more compact format exists.
- The Founder's own statement of a decision (option, name, authorization) is quoted in the PR; open decisions are listed in the PR body and never invented.
