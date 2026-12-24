<!-- Implements: work-contracts/WC-227-wave1-s-pit-execution-contract.md Increment 2 (finding D-005); Founder direction 2026-12-24 17:29Z -->
<!-- Constitutional basis: C-059 (Implementation Traceability) -->
# Finding D-005: WAOOAW has no verified, reproducible local integration environment

**Status:** recorded, not corrected. It is kept apart from the WC-227 intelligence evaluation and adds no WC-227 implementation scope. Evidence is the
2026-12-24 attempt to boot the existing Docker stack from PR-2. No fake Azure infrastructure, security weakening or standing workaround is proposed.

## What was tried and what happened

| Core | Local result | Evidence |
|---|---|---|
| Constitutional Engine | healthy from the existing image | `docker compose ps` |
| Business Platform | image cannot be built (`dotnet restore --runtime linux-musl-x64` grew past 18 GB, exit 143); ran only from the test-runner build | `/tmp/bp-build2.log` |
| Professional Runtime | healthy after the workload credentials and `PR_PRIVATE_LISTENER=1` were supplied | compose logs |
| AI Runtime | starts, stays unhealthy: its switch poll to Business Platform has nowhere to connect | `runtime switches unavailable: ConnectError` |
| Billing Engine | started only after six separate settings were supplied (below) | compose logs |
| Web App | not attempted | n/a |

## Gap matrix

| # | Area | Affected | Observed root cause | Recommended permanent correction | Acceptance test |
|---|---|---|---|---|---|
| G1 | Mandatory configuration completeness | Billing, compose | Settings require `BILLING_CONTRACT_ID`, `CONSTITUTIONAL_ENGINE_ADDRESS`, `OPS_AUTH_TOKEN`; compose supplies none, so the service exits. Its `DATABASE_URL` default password (`changeme`) does not match the init-chain role password. Nothing compares compose to each service's Settings. | One committed local profile whose environment is checked against every service's required Settings. | A test that loads each service's Settings from the profile and fails on any missing or defaulted secret; `docker compose --profile local-integration up --wait` reaches healthy. |
| G2 | Image build portability | Business Platform | The musl restore consumes unbounded memory on a 32 GB machine; no image is produced. The cause inside the restore graph is not yet isolated. | Isolate the project or package; use locked restore (`packages.lock.json`) and a build memory budget. | The image builds on a 16 GB runner within a stated time and peak memory in CI and locally. |
| G3 | Identity provider startup | Keycloak, compose | `infrastructure/keycloak` holds a realm and a non-realm fragment; import fails on `Unrecognized field "schema"`. | Separate the realm file from the provisioning fragment. | Keycloak healthy from a clean checkout with no override. |
| G4 | Workload identity and mutual TLS | BP, PR, AIR, Billing | BP opens its private inbound listener only when the credential source is `keyvault` with a `*.vault.azure.net` host (`WorkloadInboundListener.cs`); the `directory` source never serves AIR or PR. The generator accepts only `development` or `ci`. Generated keys are mode 0600, unreadable by the container users. Compose mounts no credentials. | Give the directory source the same inbound listener and the same peer verification as the vault source, behind the existing trust checks; document the mount and permissions. This needs architectural approval. | With directory credentials, AIR polls BP switches successfully and an employed pass is minted and authorised over mutual TLS; a peer with the wrong identity is refused. |
| G5 | Startup dependencies and health | Compose, PR, AIR, Billing | PR and AIR declare `depends_on` BP healthy, so nothing starts without the BP image. Billing's healthcheck probes plain port 8140 while the private listener binds 5444, so it reports unhealthy while serving. PR reports 503 until CE and Temporal answer. | Health checks that match each service's listener mode; a dependency graph that states real requirements. | `compose up --wait` returns only when every core's health reflects its serving listener. |
| G6 | Synthetic billing and payment | Billing, BP | Billing refuses to start unless `WAOOAW_ENVIRONMENT` is `demo`, `uat` or `production` (default `production`) and the payment mode matches; compose uses `development`. The pricing unit, catalogue and allowance seeds are prepared files outside the init chain, so a local database has no price and no allowance. | A local synthetic-commerce profile: environment `demo`, `RAZORPAY_PAYMENT_MODE=TEST`, simulated confirmation, seeds applied by the same update mechanism. | A reservation is reserved, settled and released against the local seeds; live payment mode is refused locally. |
| G7 | Telemetry compatibility | Billing | With an OTLP endpoint set (compose sets one), `FastAPIInstrumentor.instrument_app()` raises `TypeError` for `server_response_hook` under the pinned `opentelemetry-instrumentation-fastapi==0.66b2`, so the app cannot be created. | Align the pinned versions or guard the argument. | An app-factory test with the endpoint set starts and emits a span. |
| G8 | Local, CI and Demo differences | All | Identity source (directory against Key Vault), environment name (`development` against `demo`), service names (`ca-<env>-<name>` in Demo), secrets (compose defaults against Key Vault), switches (polled from BP), image (musl release against Debug build), and Demo apps are Stopped by default and start only through the ARM `start` action. The only local chain CI exercises is a narrow slice (`run_goal006_runtime_lifecycle_gate.sh`: PR with a CE health fixture and Temporal). | A written parity table owned by one document and checked in CI; widen the CI slice to the same compose profile. | CI runs the local-integration profile and one governed turn with a scripted model on every change to a core. |

## Consequences for WC-227

- The governed chain (employed pass, billing reservation, Constitutional Engine, AIR) cannot be run locally today, so it is evaluated on Demo.
- Local evaluation is limited to prompt-level intelligence evidence, labelled "prompt-level, not governed", and never counts toward Demo qualification.
- Nothing here changes a WC-227 requirement, threshold or scope. A correction of G1 to G8 needs its own approval and Work Contract.
