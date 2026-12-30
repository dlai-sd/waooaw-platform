# WC-232 final closure report (candidate-bound)

**Code candidate:** `ee4405b8d58e1e228da15d8ac79860cb59e05e21` on branch `ib/232/native-ai-customer-experience` (base `origin/main` `fd68585bba63848e2049d3c3d30b3f37d2a1d253`, up to date). Later commits carry only evidence, the register, the ledger and the platform state refresh. This report supersedes `qualification.md` (kept as the earlier baseline). Nothing here is a Founder or institutional sign-off, and engineering gate success is not complete customer-experience qualification.

## 1. Engineering gates (Docker, existing images reused, none rebuilt)

| Gate | Commit it ran on | Result |
|---|---|---|
| Web gate (tsc, eslint 0 warnings, jest with coverage thresholds) | `ee4405b8d58e` | Passed: 349 suites, 3,369 tests; coverage statements 92.17, branches 84.32, functions 90.93, lines 93.95 |
| Business Platform .NET (`run_dotnet_test_gate.sh`) | `bb4b9ce34` (no Business Platform change since) | Passed: 7,827 tests; line coverage 90.06 percent, branch 81.03 percent |
| Strict .NET build, mypy strict, OpenAPI and forbidden-responses lint, pipeline contracts, WC-124 gate | `bb4b9ce34` | Passed |
| professional-runtime pytest; digital-marketing slice pytest | `4e7fbb6c266e` (no Python change since) | 2,909 passed, 14 skipped, 1 xfailed; 1,709 passed |
| Static preflight (biome, csharpier, ruff, ledger, commit subjects) | final head | Passed (see PR readiness) |

## 2. Experience qualification (isolated environment, switches on)

Run with the existing TypeScript image: production `next build` and `next start` with `WC232_EXPERIENCE_ENABLED=true` and `NEXT_PUBLIC_WC232_INTENT_FIRST=true` against a synthetic stub of the Business Platform, driven by Playwright (Chromium) at desktop and mobile, dark, two light skins and Urdu RTL, with axe-core. **245 checks, 241 pass, 4 fail**; the 4 failures are the legacy `scrollable-region-focusable` rule on the employment-workspace section (D5, existing component). Passing families: render, theme and RTL, axe contrast, 320 px reflow (6 of 6), 200 percent zoom, horizontal overflow at 390 px and desktop, reduced motion, keyboard and skip links, focus visibility, 44 px and 24 px target size (Emergency Stop stays 32 px by an earlier decision, WC-190 R006), and the pinned-tile contribution carrying its versioned subject. Defects found and fixed in this phase: D1 (pointed tile dropped from the send), D2 (no shell on the native page), D3 (Urdu overflow), D4 (target sizes), D6 (stylesheet not loaded on the native page), D7 (export link size), D8 (320 px reflow). Scripted mechanics only (not customers): at most 1 tap to the professional (target 2); review step 2 taps, median 393 ms, p90 439 ms over 10 runs.

**Not run, with the reason:** the journey acceptance pack with synthetic customers (the script targets the live Demo environment and needs an Azure login, Demo synthetic customers, Key Vault and provider credentials; it has no local-stack mode; the Business Platform image cannot be built here); a real Business Platform, Keycloak and Postgres; WhatsApp and real cross-device handoff; the on-screen mobile keyboard; manual assistive-technology review; live evaluated locale and code-switching runs; provider billing evidence for media delivery cost. Customer comfort and retention remain future validation activities as agreed.

**WP6 parity: NOT DEMONSTRATED for all three legacy paths** (`LEGACY_SKILL_SELECTOR`, `LEGACY_RELATIONSHIP_BODY`, `LEGACY_MATURITY_SCORE`): the journeys they carry are not all demonstrable without the real stack. `retirement.ts` stays at NOT_DEMONSTRATED; retirement is inactive and nothing is retired.

## 3. All 604 dispositions (`registers/controlling-acceptance-register.csv`)

| Disposition | Rows |
|---|---|
| **Pass** (automated test passing at the candidate: 195 bound by id, 186 existing tests bound, 86 tests added, 18 fixed with a test; plus 6 passed in the browser) | **491** |
| Design and process evidenced by a record (26) or a test (12) | 38 |
| **Partial, not proven** (the evidence-integrity audit downgraded bindings that did not prove the obligation; the register notes say what is missing) | 40 |
| Pending the synthetic-customer measurement run (CSA-A10-01..04, P08-02..09, ADD-35, ADD-41) | 14 |
| Pending manual assistive-technology review (M07-A16-05) | 1 |
| Browser or real-device evidence partial or pending (mobile keyboard, live locale runs, media cost and similar) | 10 |
| **Named follow-on obligations, not PASS** | 6 |
| **Deferred with Founder approval, not PASS** (P06-08 appeal route, ADD-30 explicit translation) | 2 |
| **Deferred by Founder exception, not PASS** (D12-04, COMP-07 attachment ingestion) | 2 |

Partial rows by story: S14 15, S15 5, S05 4, S13 4, S08 2, S11 2, S12 2, and one each in S02, S04, S07, S09, S10, S16. The largest group (S14) is exact-subject handoff rows proven only at service level.

Resolved in this closure: ADD-34 (the Founder's approval of the contract that enumerates J01 to J10), the copy rubric rows D06-01, D06-03, D06-04, J01-02 and D12-05 (copy edited where it failed, `capture/copy-rubric-assessment.md`), M07-A08-01 (locale header reaches the stored content block and the dispatch), M02-A05-04, D04-02, M03-A07-02 and P02-A05-01 (presenting data the producers already declare).

Named follow-on obligations (producer or capability does not exist; nothing invented): **NF-232-B1** the recommendation declaration carries no evidence references (M03-A05-03, J04-01); **NF-232-A1** no producer supplies suggested outcomes or their reasons (M01-03, BP03-07); **NF-232-A2** the stop route returns an identical 503 for every failure, so a pending reconciliation cannot be shown truthfully (P06-02); **NF-232-B2** the wallet read has no allocation of capacity to objectives (ADD-09).

## 4. Mandatory requirement outcomes (ledger `work-contracts/WC-232-requirements.yaml`)

PASS: **R017** (exact contract capture, one record per package and gap) and **R019** (all 604 rows reconciled with a recorded result). BLOCKED: **R005, R008, R013, R014, R015** (reasons in each row). PLANNED, not complete: R001, R002, R003, R004, R006, R007, R009, R010, R011, R012, R016, R018, R020, R021, R022, R023 (each has rows still partial or pending, listed in `story-rollup.csv` and the register). No mandatory requirement is waived and no unavailable, partial or pending state is treated as success.

## 5. Remaining genuine Founder decisions

1. **Manifest-id subject verification (J05-02, J05-03):** the server now verifies GUID subjects (relationship, artifact including superseded, profile observation) and refuses stale or foreign ones before any evidence or execution, and the owner decision binds exact artifact id, digest and version (tested). Tile and dimension ids come from the manifest and have no server-held version. Recommendation: accept this limitation for WC-232 and record a follow-on for the manifest owner to expose the admitted output version.
2. **WhatsApp fallback link (M06-A07-02):** the link now opens the current plan, not a single item. Recommendation: accept; a single-item link needs the handoff to carry a milestone id.
3. **Disposition of the 40 partial rows:** accept as proven-in-part with a named evidence follow-up, or require more tests before the PR (mostly exact-subject handoff and a few audit findings).
4. **Narrative copy for ten locales** stays English behind a stated fallback (151 keys); chrome and structured labels are translated (AI-written) and audited. Decide whether translating the remainder belongs in a follow-on.
5. **Environment:** authorise (or not) a real-stack qualification run (Azure login, Demo synthetic customers) for the journey pack, WhatsApp and parity; without it WP6 parity stays undemonstrated and retirement stays off.

## 5A. Runtime activation switches (added after the browser run; code candidate now `5b6c8d2891d9`)

On the Founder's instruction (30 December 2026) all five WC-232 switches are runtime settings through the existing mechanism, default off, so one immutable image is promoted across environments: `infrastructure/platform-settings/<env>.json` `feature_settings` keys `wc232_experience_enabled`, `wc232_intent_first_enabled`, `wc232_retire_legacy_skill_selector`, `wc232_retire_legacy_relationship_body`, `wc232_retire_legacy_maturity_score`, validated by `scripts/goal006_deployment_inputs.py`, mapped by `feature-settings.tf` to the web app's `WC232_*` environment variables, read per request and handed to the client through one provider. No environment JSON carries a value. The flags are presentation hints only: the Business Platform and Professional Runtime never read them, and server-side authority enforcement is unchanged (guard test `tests/pipeline/test_wc232_experience_switches.py`). Retirement still needs its parity record, which stays NOT_DEMONSTRATED. Validation: six pipeline test files 381 passed, Terraform 1.9.8 `fmt -check`, `init -backend=false`, `validate` and `terraform test` 25 of 25, web `tsc`, focused jest and biome clean. The browser results in section 2 were produced with the earlier build-time form of the same switches; the behaviour is now covered by the unit tests and is re-verified on Demo. Details and the exact Demo snippet: `capture/runtime-switches.md`.

## 6. PR readiness

Engineering-ready: all integrated gates pass on the candidate, the branch is up to date with main, the ledger validates against the contract digest, the platform state refresh is applied, and every new switch defaults off. **Not ready for a "complete" claim:** items in section 5 and the evidence still to be produced in section 2. On the Founder's instruction I will push, run `prepare_pr_body.sh`, and open the single PR with this report.
