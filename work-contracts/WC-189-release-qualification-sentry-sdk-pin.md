# WC-189 - Release Qualification Must Not Fail On An Unpinned Transitive Dependency

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-189 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-139 (CI validation speed and stability) |
| Status | BUILT and tested in Docker; no live step is needed (test runner only) |
| Founder assignment | Current conversation, 2026-12-01: "fix https://github.com/dlai-sd/waooaw-platform/actions/runs/46600427223 workflow failure and give new pr for same." |
| Baseline | `origin/main` at `97d08257` (merge of PR #680), run 46600427223 |
| Constitutional basis | C-023, C-059, C-065 |

## Why This Contract Exists

The push run on `main` after the merge of PR #680 failed in the "Release qualification" job and, through the roll-up, in "Test Champion QA Campaign". The first lane, `preflight`, stopped in two seconds with `TypeError: Unknown option 'profiles_sample_rate'` raised from `deepeval/telemetry.py` while pytest collected the DeepEval tests.

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC189-R001 | The full test runner resolves a `sentry-sdk` that the installed `deepeval` can import, so the release qualification preflight lane collects its tests again. |
| WC189-R002 | A test pins the rule so the constraint cannot be dropped while `deepeval` is installed. |

## Evidence And Root Cause

| Item | Evidence |
|---|---|
| Failure | Run 46600427223, job "Release qualification", lane `preflight`: `TypeError: Unknown option 'profiles_sample_rate'` at `deepeval/telemetry.py:89` (`sentry_sdk.init(...)`) |
| Cause | `requirements-test.txt` has `deepeval>=1.0` and no `sentry-sdk` constraint. The runner image built in that run resolved `deepeval-2.9.3` and `sentry-sdk-3.0.2`. `sentry-sdk` 3.0.2 was released on 2026-11-30; version 3 no longer accepts `profiles_sample_rate`, which `deepeval` 2.9.3 still passes. The image was built in that run (runner-supply), so it picked up the new release |
| Reproduction | In the Docker full runner, `sentry-sdk==3.0.2` with `deepeval` 2.9.3: `import deepeval.telemetry` raises the same `TypeError`; with the runner's `sentry-sdk` 2.75.0 it imports |
| Why it did not show on PR #680 | The release qualification lane runs only on `main` or with Release Qualification ON |

## What Was Built

| Requirement | Change |
|---|---|
| WC189-R001 | `requirements-test.txt`: `sentry-sdk<3`. A full dry-run resolve of the file in Docker succeeds and selects `deepeval-2.9.3` with `sentry-sdk-2.77.0` |
| WC189-R002 | `tests/pipeline/test_wc189_test_runner_dependency_pin.py` |

## Authority And Scope

In scope: the one constraint and its test. Out of scope: upgrading `deepeval` (its newer versions need other changes), loosening any gate, skipping the preflight lane.

## Stop Conditions

- The pin would make the dependency resolver fail or select an older `deepeval` than today.
- The preflight lane fails for a different reason after the pin.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-01 | Reproduction | Failure reproduced in Docker with `sentry-sdk==3.0.2`; absent with 2.75.0 |
| 2026-12-01 | Build | R001, R002 |
| 2026-12-01 | Open | The full proof is the next push run on `main` after the merge: the runner image is rebuilt and the preflight lane collects the DeepEval tests |
