# WC-235 forward-fix ledger (Demo only)

**Authority:** Founder, 31 December 2026: "yes, i want to you to test completed stories and deploy on demo which will allow rerun of synthetic customer runs, shall unlock remaining stories in work contract which you can progress and do consolidated pr after confirmation."
**Scope:** Demo only. UAT and Production untouched. Customers A, B and C and D2 untouched. No `deploy.yaml` change and no workflow dispatch.
**Branch:** `ib/235/native-ai-unblock`, local commit `1156ef2c0` plus later work. No PR yet.

## Live-only changes

| # | Change | When (UTC) | Why | Becomes durable by |
|---|---|---|---|---|
| 1 | Database: published prompt layer `skill_trial_composer` v1 through `job-demo-wc124-database-update` (execution `job-demo-wc124-database-update-652wztp`, file `99zzzzzzzz-wc235-01-trial-composer-layer.sql`, header `-- wc177-apply: update`, login `database_updater`, applied once, login-owned objects 118 before and after) | 31 Dec 18:15 | The composer needs its layer in `business.prompt_layers` | The init file is in the retrospective PR; the formal deployment's update job skips it because the ledger already holds its digest |
| 2 | Professional Runtime image `professional-runtime@sha256:dcbfbdf0c38f6f7f81b43bc3e5bb572fca53fba1d1368838c86c5c7afff9f3aa`, revision `ca-demo-professional-runtime--0000191` (previous `--0000190` deactivated) | 31 Dec ~18:20 | Composer, text-gate check, declaration `composer` section and wording | Formal release builds the same source through CI |
| 3 | Web image `web@sha256:078aff06fd16f71ac27bd274a167bf1f3dfbe2b723a339d94af43443594f9be6`, revision `ca-demo-web--0000206` (previous `--0000205` deactivated) | 31 Dec ~18:20 | R001 not-ready notice, R002 hire redirect, R008 trial hire link, hire "what happens next" card | Formal release |
| 4 | Business Platform image `business-platform@sha256:fc8eb2fe4f2c4fceb37c3bf0205b5224655b16c899308c5a44d461ac8c43fca3`, revision `ca-demo-business-platform--0000366` (previous `--0000365` deactivated) | 31 Dec ~18:45 | R001 refusal mapping, composer layer pin, ceiling dependency check | Formal release. **Side effect:** the WhatsApp capability record binds the previous BP release digest, so WhatsApp fails closed on Demo until the formal release and its activation |

| 5 | Professional Runtime env `TRIAL_COMPOSER_RESERVE_PAISE=0` (revision 0000192) then removed | 31 Dec ~19:00 | **Stop-loss:** the first composer call kept failing and charging its full reserve | Withdrawn by row 6 |
| 6 | Professional Runtime image `professional-runtime@sha256:ae33e19de2561ec54a040443c1257eb14798c3805464735f0ee2671707f4ff88` (revision 0000193; 0000191 and 0000192 deactivated) with the composer's own pass step | 31 Dec ~19:02 | Fix: the composer shared the reader's pass step, so AI Runtime refused one key bound to two requests (409) and the runtime charged the whole reserve | Source in the retrospective PR (`COMPOSER_STEP_INDEX`) |
| 7 | Professional Runtime env `TRIAL_COMPOSER_RESERVE_PAISE=70` (revision `ca-demo-professional-runtime--0000194`; 0000193 deactivated) | 31 Dec ~19:06 | A 60-paise reserve was refused (`TRIAL_PASS_CEILING_EXCEEDED`: one call's worst case is about 65 paise); 70 clears it | The declaration `composer.reservePaise` is 70 in source; the env var can then be removed |

## Test customer and spend (forward-fix session)
| Item | Value |
|---|---|
| Temporary customer | `s123110c3` (E1), relationship `4629a425-ed72-42e1-8407-de14c9f62b2a`, trial, registered and labelled. D2 and Customers A, B and C untouched |
| Measured spend by source (`trial.measure`, 3 hours) | planner 39 calls, 195 paise; reader 6 calls, 89 paise; **composer 6 calls, 2,167 paise** (4 failed calls at 540 paise each from the key collision, 1 refused at 0, 1 successful at 7) |
| Session total | **₹24.51**; QX-1 total with earlier measured spend about ₹27.9 of ₹30. The overrun risk is mine and is stopped |
| Verified live on E1 | R005 composed reply to a direct advice question (7 paise) |

## Not deployed live, and why
| Item | Reason |
|---|---|
| DMA adapter image (R007 fix in `understanding.py`, the wording change in the DMA contracts) | The DMA image digest is pinned in Business Platform configuration, the DMA app and the admission records; a live swap would break the professional's admission. It goes out with the formal release |
| Wording "I have not seen X yet" (R006) | **Correction:** the customer still read the old wording on Demo, so the reply text is built from the DMA image's copy of the declaration and is not live through the Professional Runtime image. It ships with the DMA image in the formal release |

## Harness and environment findings
| Finding | Class | Evidence |
|---|---|---|
| The Business Platform Dockerfile runs `dotnet restore` without `-p:DeclaredDataRoot=...`, so the project's `$(DeclaredDataRoot)**/` globs resolve to `/**/` and MSBuild walks the whole container filesystem (including `/proc`); memory grows past 17 GB and the kernel kills it (exit 143) | Environment and build defect | Failed builds 1 and 2; build 3 with `-p:DeclaredDataRoot=/declared/` on `restore` finished in under three minutes. The build used a temporary copy of the Dockerfile outside the repository (`test-results/`, untracked). The repository fix is one flag on that line and is proposed for the retrospective PR |
| Docker disk was at 88 to 89 per cent | Environment | Removed unused local images (pgvector, openapi-generator) |

## Reconciliation against the versioned release (Founder task 3, 1 January 2027)
| Live change | Versioned form on the branch | After the formal deployment, verify |
|---|---|---|
| Composer layer `skill_trial_composer` v1 (row 1) | `infrastructure/postgres/init/99zzzzzzzz-wc235-01-trial-composer-layer.sql` (idempotent, `-- wc177-apply: update`), same text as `skill_trial_composer.v1.l4.md`; a test compares them | The layer row still exists and the update job reports the file already applied, with no second publish |
| `TRIAL_COMPOSER_RESERVE_PAISE=70` on Professional Runtime (row 7) | The declaration `composer.reservePaise` is 70 in `planner-declaration.v1.json`; the setting is redundant | The release revision carries no override and the composer still reserves 70 (a `trial.measure` line shows `reserved_paise:70`) |
| Images by digest: Business Platform, Professional Runtime, Web (rows 2 to 4, 6) | The release builds replace them from the branch (includes the Dockerfile `DeclaredDataRoot` fix) | Running digests equal the release manifest; no live-only digest remains |
| DMA adapter image and admission digest | Never swapped live; the release carries the new DMA digest and its admission record together | Admission and the app digest agree; R006 wording and R007 become testable |
| WhatsApp capability binding to the previous Business Platform digest | The release activation binds the capability to the new Business Platform digest | WhatsApp activation succeeds (it fails closed on Demo until then) |
| Business Platform without the billing ops token | Workload module: role, secret block and `BillingEngine__OpsAuthToken` for the business-platform identity only (commit `e1b6e7ea0`); Terraform format, validate and 25 native tests pass | Hire readiness returns a hire step instead of `STATUS_UNREADABLE` (R008) |
| A conflicting replay charged the full reserve | AI Runtime raises `GENERATION_IDEMPOTENCY_BINDING_CONFLICT` only before dispatch; the planner keeps the hold (no release, no settle) and logs `REFUSED_HOLD_KEPT`. Other failures stay uncertain and settle at the reserve as an upper bound. Limitation: no automatic recovery of a kept trial wallet hold (see the incident record) | No `UNKNOWN` composer measure with 0 tokens; any `REFUSED_HOLD_KEPT` line is reconciled by reservation id |

## Additional test customers
E2 `s1231d705` (trial `1c0783af-c029-4325-8506-55e5d3fdd7aa`) was created with E1 for the capped run. E1, E2, D2 and Customers A to C are preserved. Incident: `incident-composer-reservation-2160-paise.md`.

## After the formal deployment
Verify: the layer row `skill_trial_composer` v1 remains; the new revisions are replaced by the release builds; the WhatsApp activation succeeds; re-run the journeys once.
