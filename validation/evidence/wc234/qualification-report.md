# WC-234 engineering qualification report (31 December 2026)

Scope: Demo-only Synthetic Customer Sign-in (#774, `cc1bed460`), deployed to Demo by `deploy.yaml` run 52800454459.
Evidence is the live Demo browser run described below. No credential, one-time code, cookie or token appears in this file or in
any output kept. Customers A (`persistent05`) and B (`persistent01`, label C) are the existing persistent synthetic customers; no
trial, hire, payment or other lifecycle change was made, and no customer was created, changed or deleted.

## 1. Acceptance criteria (PIE-verified)

PASS means observed live on Demo or by an executed test. PARTIAL means some of the criterion was observed and the rest rests on inspection, unchanged code or a stand-in; it is not promoted to PASS on assumption. Result at 31 December 2026: PASS AC01, AC02, AC03, AC04, AC09; PARTIAL AC05, AC06, AC07, AC08, AC10, AC11, AC12.

| ID | Result | Evidence |
|---|---|---|
| AC01 | PASS | `/login` on Demo shows "Synthetic Customer Sign-in"; clicking it reaches the Keycloak form (both customers) |
| AC02 | PASS | Customer A signs in, lands on `/marketplace`; billing overview 0 hires; `/professionals/mine` shows no trial; not shown as a visitor; still eligible for a fresh trial |
| AC03 | PASS | Customer B signs in, lands on `/professionals/mine`; billing overview 1 hire, ACTIVE, relationship `a76d084c-5dc1-4982-a9ac-2d3ca6bddd0f` kept; workspace reachable |
| AC04 | PASS | Ordinary username and password entry in the browser; no console script, cookie transfer or engineer |
| AC05 | PARTIAL | Ordinary sign-in prompted no one-time code for either customer, which matches the design (the code is a step-up only). Step-up code is unchanged and covered by the existing step-up tests (258 jest tests across `app/api/auth`, `components/auth`, `lib/auth`, `lib/oidc` passed). A live step-up with the new entry was not exercised, so enforcement of MFA and step-up through this entry is not proved live |
| AC06 | PARTIAL | Live: a wrong password stays on the identity provider with an error and leaves no session; a `SYNTHETIC_LOGIN` start through a social provider is refused (400 `IDENTITY_ACTION_DENIED`); an unknown intent is refused (400). Unit and route tests: non-synthetic, malformed and absent identity claims fail closed. **Not exercised live:** a non-synthetic identity through this entry (no such account is available to PIE, and none was created) and an invalid step-up code (no step-up occurs in this entry) |
| AC07 | PARTIAL | The start is refused outside Demo and with an unknown environment (route tests for `uat`, `production`, unset); the callback fails closed. UAT and Production were deliberately not touched, so there is no live proof |
| AC08 | PARTIAL | Both customers: refresh, second tab and a new browser context holding only the persistent cookie (expires 30 days out) keep the session; with no session the API answers 401 `SIGN_IN_REQUIRED` and `/home` redirects to `/login`, which shows the synthetic entry; reauthentication works; the visible "Sign out" ends the session (API 401) and signing in again works. True idle (30 minutes) and absolute (8 hours) expiry were not waited for; cookie removal stands in for them, and refresh-token rotation after the 15-minute access token was not observed |
| AC09 | PASS | Existing authentication suites unchanged and passing (see AC05); hosted web gate reused on `main` |
| AC10 | PARTIAL | The synthetic safeguards live in the Business Platform, keyed on the tenant registry (`SyntheticDeliveryGate`: delivery to any recipient but a registered sandbox recipient is suppressed and recorded) and the existing trial, hire and billing controls. #774 changed no file under `src/`, `infrastructure/`, `.github/` or `scripts/`, so none of them changed. Nothing in the qualification initiated a payment or an external message, but no safeguard was exercised live (inspection and unchanged code only) |
| AC11 | PARTIAL | Failures carry a `correlationId` in the response body (checked on the start refusal), the server writes redacted structured records (`logServerFailure`, `identity.synthetic_sign_in.denied`, `identity.provider_start.protocol_incomplete`), and the Business Platform tags the trace id as `waooaw.correlation_id`. Retrieving the Demo log records themselves needs an Azure session and was not done |
| AC12 | PARTIAL | Keycloak form fields carry `autocomplete="username"` and `autocomplete="current-password"`, with a password-type field, standard for password managers. Actual password-manager entry is not verified; that is the Dot qualification (Q02) |

## 2. The 503 on a start without a CSRF token: expected

A POST to `/api/auth/signin/keycloak` without a valid CSRF token answers 503 `IDENTITY_DEPENDENCY_UNAVAILABLE` with a
`correlationId`. NextAuth refuses the start (no authorization URL), the route logs `identity.provider_start.protocol_incomplete`
with `csrfRejected`, and returns the generic code. The same code path serves Google and Facebook and was not changed by #774; the
existing harness retries it for exactly this reason. With a valid token the start returns 200 with an authorization URL (checked
for the existing `LOGIN` intent). The code name is misleading for a missing token (a client error shown as a dependency failure),
which is recorded as observation, not a defect, and is not changed here.

## 3. Technical debt recorded, not changed

1. Keycloak session lifetime: repository realm file 24 hours, live cookie 8 hours.
2. The Business Platform autonomous-event timing test is flaky and owned elsewhere.
3. The synthetic identity check is the reserved `@synthetic.waooaw.test` address plus an `acc-` username, not the Business Platform registry. A registry lookup needs new productive code and Founder approval.
4. The 503 code name for a missing CSRF token (section 2).
5. The Business Platform and web Container Apps moved revisions on the second Demo apply (web 0000203 to 0000204, business-platform 0000354 to 0000357) although the business-platform digest was carried; cause not investigated. **Carried into the future deployment optimisation investigation** (Founder, 31 December 2026), which is the owner of this item.
6. Root-workspace dev-tooling advisories (`ws`, `js-yaml` through jest, jsdom and commitlint) published after #774 now fail the dependency vulnerability scan (6 high) on every pull request, including evidence-only #775. Needs a Founder-approved dependency update; not changed.

## 4. Dot qualification (Founder-led, not PIE-verified)

Q01 to Q08 are the Founder's with `waooawSyntheticTester` and its 1Password integration. Nothing in this report is a Dot
capability. **Recurring autonomous testing is not declared operational: Q04 and Q05 have not passed.**

## 5. Engineering productivity (WC-234 as the first post-WC-233 benchmark; n is 1)

| Segment | WC-234 | Baseline (WC-233 report) | Note |
|---|---|---|---|
| Implementation, local tests, contract and ledger, PR preparation | about 7 min from 16:44 to PR open at 16:51 UTC (exploration was done earlier while WC-233 was pending) | not measured | Docker tests of web, lint, ai-runtime |
| PR preparation (V10) | 56 s; a first attempt failed in 4 s on biome | baseline about 9 m 40 s local full-impact | static preflight told me in 4 s |
| Hosted PR CI | 5 m 45 s (Code Quality 3 m 06 s in parallel) | 8 m 12 s to 8 m 49 s full impact; about 5.5 min single web component | one commit, web and a test change |
| Main CI plus release | 7 m 51 s | 12 m 49 s | V7 reused 3 of 7 gates; 6 of 7 images carried, `web` rebuilt; release qualification skipped as before |
| Demo deployment | 27 m 07 s (17:16:15 to 17:43:22) | 29 m 39 s (run 52717029847) | the apply is about 23 min; deployment engine is outside WC-233 |
| Total elapsed, PR open to Demo done | 51 m 45 s (16:51:37 to 17:43:22) | | |
| Automated execution in that span | 40 m 43 s (5:45 plus 7:51 plus 27:07) | | |
| Founder and other waiting | about 11 m: merge 36 s after green, about 10 m 20 s from `main` green to dispatch (after the earlier deployment attempt failed on the stale-main guard) | | |

**Benchmark programme (Founder, 31 December 2026, amended the same day).** Further CI optimisation and the D2 one-plan consolidation are deferred. #774 is the first post-WC-233 benchmark and the next **15** pull requests are observed (CodeQL time and critical path, eligible versus actual reuse, invalidation reasons, extra validation from rebases and concurrent merges, elapsed time) in `ci-observation-sample.md`, with pull requests processed concurrently as normal; nothing new is built to measure them.

Not delivered: a 10-minute end-to-end routine change. The validation segment (hosted PR CI plus `main`) is 13 m 36 s here, and
the deployment is 27 minutes on its own. The deployment engine and `deploy.yaml` are protected and were not changed, so the
remaining time sits outside the authority of WC-233. A single sample is not a distribution.
