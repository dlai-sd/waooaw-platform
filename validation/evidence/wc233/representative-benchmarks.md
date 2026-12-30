# WC-233 representative benchmarks (measured and derived, kept apart)

Method. **Local** numbers are measured wall clock of `scripts/validate_candidate.sh` (cold, nothing reusable) in a scratch worktree on the
WC-233 branch head, with `WAOOAW_VALIDATE_BASE=HEAD` so the changed-file set is only the sample change; the scratch worktree is removed.
**Hosted** numbers are per-job durations measured on the full-impact run of PR #772 (CI run 52733855461, Code Quality run 52733855510) and
combined with the policy's selection for each change shape; they are **derived estimates, not separate hosted runs**. No extra pull requests
were opened. Sample size is 1 per shape (the contract asked for 10 or more observations; see section 4). Founder wait is reported separately.

## 1. Measured: local candidate validation (cold)

| Change shape | Nodes selected locally | Wall clock |
|---|---|---|
| Documentation-only (one work-contract record) | gitleaks, TypeScript dependency scan | **53 s** (executed 2, reused 0) |
| Single component (one `web/` test file) | gitleaks, TypeScript dependency scan, TypeScript quality, web tests | **4 m 49 s** (executed 4, reused 0) |
| Same web change, second run on the identical tree | 2 reused, the 2 never-reusable scans re-run | 53 s (warm) |
| Full-impact (PR #772 head, all nodes) | gitleaks, scripts quality, TypeScript scan, TypeScript quality, web tests | 9 m 37 s and 9 m 43 s |

Defect found and fixed by this measurement: `validate_candidate.sh` ignored `WAOOAW_VALIDATE_BASE` in the container (the first run of a
documentation-only change executed all 5 nodes, 4 m 59 s, against `origin/main`). It now forwards the variable. Default behaviour is unchanged.

Observation (not changed here): the local pre-check selection for a shared-dependency path such as `src/shared/InferenceWorkloadValidator.cs`
selects only gitleaks and the dependency scan locally, while hosted CI selects 45 gates. Hosted CI is authoritative, so this is a local
early-feedback gap, not a validation gap.

## 2. Derived: hosted PR critical path by change shape

Policy selection (computed with `classify_paths`) and the measured job durations of run 52733855461 and 52733855510. Start offsets follow the
measured graph: plan and runner supply finish about 110 s after the run starts, so every shape pays that fixed front.

| Shape | Gates selected | Image builds | Longest selected job (measured) | Derived hosted wall clock |
|---|---|---|---|---|
| Documentation-only | 5 admission gates | 0 | commit-message lint 72 s | about 3 min |
| Derived document | 6 (adds `quality:state`) | 0 | `quality:state` 61 s | about 3 min |
| Configuration-only (PR #771 shape) | 7 (adds `quality:settings`, `quality:state`) | 0 | `quality:state` 61 s, `quality:settings` 39 s | about 3 min |
| Single component, web | 9 | 1 | web tests 184 s | about 5.5 min |
| Single component, billing engine | 10 | 1 | CodeQL Python 295 s | about 6 min |
| Multi-component (web and billing) | 14 | 2 | CodeQL Python 295 s | about 6 min |
| Shared dependency | 45 | 7 | .NET job and CodeQL | like the full-impact run |
| Full-impact (PR #772, measured) | the full set | 7 | CodeQL Python 295 s, .NET tests 314 s | **8 m 12 s measured** (was 9 m 49 s) |

## 3. Accounting for the ten-minute objective (each execution counted once)

| Segment | Documentation or configuration | Single component (web) | Full-impact |
|---|---|---|---|
| Local candidate validation and preparation (measured) | 53 s plus body binding | 4 m 49 s plus body binding | 9 m 40 s |
| Hosted PR checks (derived; full-impact measured) | about 3 min | about 5.5 min | 8 m 12 s |
| `main` release (not yet measured with carry-forward; 12 m 49 s before) | unmeasured | unmeasured | unmeasured |
| Founder review and merge | reported separately | reported separately | reported separately |

Reading it honestly. For documentation and configuration changes the local plus hosted automated time is about 4 minutes before the `main`
release. For a single component it is about 10 minutes before the `main` release, which already uses the whole budget. The local segment is the
largest controllable duplicate: those gates run again on hosted CI. Eliminating it needs the V10 amendment in
`validation/evidence/wc233/decision-package-v7-v10.md`; under it the local segment would be about 53 s for every shape (derived).
The `main` segment cannot be stated until a `main` run with carry-forward exists, which happens only after the Founder's merge.

## 4. What is not claimed

- No hosted saving for routine shapes is claimed: those rows are derived from one full-impact run.
- Median and p90 need at least 10 observations per shape. n is 1 to 2. This is a deviation from the contract's benchmark requirement; the
  harness (`scripts/ci_metrics/baseline.py`) can collect more from ordinary pull requests after merge, and that is recorded as an obligation
  rather than created artificially now.
- Compute consumption: the full-impact run used 2298 job-seconds of CI and 1182 of Code Quality (measured sums, public repository, not billed).
