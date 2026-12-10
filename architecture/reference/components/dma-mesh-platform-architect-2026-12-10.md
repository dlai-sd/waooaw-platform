# DMA Mesh: Platform Architect Decisions (Scheduler, Fetch Worker, Asset Store, Content Safety, Secrets, Settings, Sequencing), 2026-12-10

**Model recommendation:** a strong reasoning model (the picker's highest-capability option) for this single-pass architecture decision; a cheaper model is enough for the later documentation-only Work Contract drafting. Availability and cost of any picker option are unknown to this session and are not assumed (AI Resource Governance 2.1).

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md` |
| Authoring office | Platform Architect (the office card `.github/agent-context/office-platform-architect.md` numbers it Office 09; `constitution/AGENT-ENTRY.md` routes it as "Platform Architect"; the request's "Office 07" matches neither, so the office is named, not numbered). One single-pass session requested by the Founder on 2026-12-10, read and write access |
| Branch | `ib/210/dma-mesh-build-packs` (no commit, push, checkout, reset or stash) |
| Work Contract | WC-211 (pack K 15.3 and CR-22; start-here section 6 infrastructure list). No new Work Contract number is taken |
| Status | **PROPOSED, documentation only.** Nothing here is deployed, provisioned or paid for. It authorizes no spend, no deployment, no environment change and no implementation. Every item below needs a Founder-authorized Work Contract and, where it moves a network, identity or secret boundary, security acceptance (INST-007) before INST-010 builds it |
| Not legal advice | No legal question is answered. Counsel items stay with ADR-061 L-1 to L-6 and the Founder |
| Ran | Reads of the repository, web fetches and searches. **Nothing executable was run** (no host Python, no Terraform, no Docker) |
| Created / changed | This file only. No ADR, pack, decision record, Terraform, script, setting or `ROADMAP.md` is edited |

Fact status marks: **verified** = read in the repository or fetched from the vendor page on 2026-12-10 (repository facts are "verified, read"); **secondary** = a search result snippet or a third-party page; **unverified** = inference, memory or a gap that Platform IT Expert (INST-010) must confirm before relying on it.

## 2. Findings That Change The Plan

| # | Finding | Status | Consequence |
|---|---|---|---|
| P1 | The only Temporal worker in Professional Runtime (PR) is one in-process `Worker` on `conversation-execution-queue` (`src/professional-runtime/main.py` lines 98 to 106). Temporal exists in IaC **only for Demo** (`ca-demo-temporal`, 1 vCPU, 2 GiB, one replica, shared PostgreSQL through PgBouncer pool 8; `count = ... var.environment == "demo"`). **No Temporal Cloud wiring exists in Terraform** (no namespace, address or client certificate), although PR code supports it (`TEMPORAL_CLOUD_*`) and ADR-015 decides it for UAT and Production | verified, read | The scheduler is a Demo-only build until a separate Work Contract wires Temporal Cloud (request 1) |
| P2 | ADR-015 names "dev and QA" as self-hosted; the repository's environments are Demo, UAT and Production, and Demo is the self-hosted one | verified, read | ADR-015 needs an amendment note (EA) so the names match; no decision change |
| P3 | ADR-015 prices Temporal Cloud at about $25 per namespace per month. Current third-party price pages show Essentials from **$100 per month** (greater of $100 or 5% of usage, 1 million actions included) | secondary (two pages, crawled 2026-12-01 and 2026-12-05); not checked on temporal.io | Two namespaces are about $200 a month, roughly the whole INR 10,000 per-environment ceiling for UAT (ADR-027). ADR-015's cost premise is stale; EA and Founder decide before UAT |
| P4 | The repository's dev `infrastructure/temporal/dynamicconfig.yaml` sets `workflow.maxWorkflowExecutionTimeout: 24h`. Pack K waits for slots up to days away (`latestAcceptableAt` in the example is three days out). I could not confirm this is a real server key or that the Demo Container App uses the file | unverified | INST-010 must prove in Demo that a workflow sleeping 72 hours is not terminated, and set the workflow's own run timeout explicitly |
| P5 | Pack K says nothing about **fire time with a late or absent worker**: a timer wakes the workflow only when a worker polls; after an outage, due timers fire together | verified, read (pack K sections 6 and 7) | Dispatch must re-check the quiet window and the gap, not only binding, readiness and stop (request 1). Raised to the Solution Architect; pack K is not edited here |
| P6 | The environment's Network Security Group (NSG) is **one per subnet**; all PR, BP, AIR and CE apps share `snet-container-apps`, which allows `VirtualNetwork` and `Internet` 443 outbound. An egress-restricted worker cannot be made in that subnet | verified, read (`foundation/main.tf` lines 91 to 210) | The fetch worker needs its own Container Apps environment and subnet (request 2) |
| P7 | There is **no application storage account** in IaC (only the Terraform-state account owned by the runner stack, ADR-047), and the foundation Key Vault pattern (private endpoint, own private DNS zone, public access off) is the template to copy | verified, read | Asset store lives in the **foundation** module (survives workload teardown) with role grants in the **workload** module where the identities are (request 3) |
| P8 | `feature_settings` accepts only booleans, whole numbers and fixed word lists (`goal006_deployment_inputs.py` lines 55 to 66, 94 to 118). Six of the 26 new keys are lists, a time window or a string | verified, read | The validator and the Terraform object need new closed types before any list key exists (request 6) |
| P9 | FD-11 says the kill switch is "toggled from the Founder operations area" and "takes effect within one invocation". Start-here section 5 lists the two kill-switch keys as deployment settings. Settings policy S7 says a blob value changes only through the deployment path. The untracked, PROPOSED ADR-063 section 5 (same date, read) already decides the kill switch is **BP-owned data toggled from the Founder operations area**, and rejects "kill switch as an environment variable or flag in config" | verified, read | A deployment is not "one invocation". If ADR-063 is accepted the two kill-switch keys of start-here section 5 are **not created** (24 keys, not 26); the start-here page still lists them and needs the Solution Architect's correction. No infrastructure is needed for the BP toggle (request 6) |
| P10 | `ProviderConnections__Meta__GraphVersion = "v21.0"` is a **Terraform literal** (`provider-credentials.tf` about line 51), not a code default. Pack G 13.2 and the IT Expert facts record (`dma-mesh-it-expert-facts-2026-12-10.md`, section 1, marked verified there) give v21.0 ending 2027-01-21 | literal verified, read; expiry verified by the IT Expert facts record, not re-fetched here | The move also changes existing Demo Connect flows and is time-critical (about six weeks) regardless of pack G. Because UAT and Production settings stay `{}` (S5), the REQ-08 Work Contract must keep a Terraform default for the non-publishing Connect path or authorize a version value per environment (that record's G17) |
| P11 | Azure AI Content Safety states it **cannot detect illegal child-exploitation images** | verified, fetched 2026-12-10 (Learn overview, updated 2026-11-30) | Consistent with ADR-061 section 8 (prevention and rapid halt, not detection certainty). No infrastructure change |

## 3. Request 1: Scheduler Capacity (CR-22, Pack K 15.3)

**Decision: the scheduler gets its own Temporal task queue (`scheduler-queue`) and its own `Worker` object with its own concurrency limits, running in the existing Professional Runtime container app and image. It does not get a separate worker pool (container app) in the first build. A separate pool is a measured trigger, not a starting point.**

Reasons: a sleeping workflow costs no worker slot, so capacity is set by the moment timers fire, not by how many wait; but the dispatch activity is a provider call that can run for seconds and must never starve interactive conversation tasks, and its code must deploy, drain and be switched off independently of the conversation worker. A queue is free; a container app is a standing cost and a second deployment unit.

### 3.1 Sizing assumptions (stated, to be replaced by measured values after the first Demo run)

| Assumption | Value | Basis |
|---|---|---|
| One workflow per scheduled artifact (pack K K1) | 1 | Pack K section 4 |
| Posts per relationship per week | 5 to 7 expected; 21 absolute ceiling | Caps 2 Instagram and 1 Facebook a day (decision record 3.6) |
| Outstanding workflows per relationship | about 14 expected, 42 ceiling | Two-week horizon at the expected rate; 72-hour approval window for calendars |
| Active relationships | Demo and pilot 10 to 20; first Production slice at most 100; design check at 1,000 | Assumption; ADR-027 tier 3 starts at 100 customers |
| Timers per workflow | 2 to 3 (slot wait; retry delay of 5 minutes; optional re-check) | Pack K section 6 |
| Events in history per workflow lifecycle | about 25 to 45 | Start, 3 to 4 timers, 1 to 2 activities, 1 to 3 signals, each with workflow-task events |
| History size | well under 100 KB; limits are 51,200 events or 50 MB, warning at 10,240 events or 10 MB | Temporal limits, secondary (docs.temporal.io, crawled 2026-12-02). Payloads carry ids and digests only (2 MB per payload, 4 MB per message: verified, fetched 2026-12-10) |
| Billable actions per workflow | about 5 to 8 | Start, timers, activity attempts, signals |
| Monthly workflows at 1,000 relationships | about 30,000, so about 200,000 actions | 7 per week over 4.3 weeks; inside the 1 million actions an Essentials plan includes (secondary) |
| Peak minute | 3 posts per relationship at the same minute is the unrealistic ceiling; at 100 relationships that is 300 dispatches, at 1,000 it is 3,000 | The worst case sizes the guard, not the plan |
| Actions per second at that peak | 3,000 dispatches in 60 seconds is about 50 a second, about 4 actions each, so about 200 actions per second | The Temporal Cloud default is 500 actions per second per namespace (verified, fetched 2026-12-10); on-demand capacity scales above the floor |
| Dispatch activity duration | about 3 seconds (BP `publish-due` then the provider) | Assumption; measure in Demo |
| Dispatch worker slots | 10 concurrent activities per replica, so about 200 dispatches a minute per replica | 10 slots divided by 3 seconds |

### 3.2 Table

| # | Decision | Exact infrastructure items | Owner | Depends on | Risk |
|---|---|---|---|---|---|
| 1.1 | Own task queue `scheduler-queue`; the constant lives beside `TEMPORAL_TASK_QUEUE`; the queue is created implicitly by the first poll (no provisioning in Demo or Temporal Cloud) | None in Terraform. PR code: a second `Worker(task_queue="scheduler-queue", workflows=[SchedulerWorkflow], activities=[DispatchApprovedArtifact...], max_concurrent_workflow_tasks=20, max_concurrent_activities=10)` | INST-010 (build); Solution Architect (pack text) | Pack K accepted; WC for pack K | Low |
| 1.2 | No separate worker pool at first. Triggers for a dedicated container app `ca-<env>-scheduler-worker` (same image, `min_replicas` 2): more than 300 active relationships, **or** p95 schedule-to-start latency above 30 seconds over a day, **or** a dispatch backlog above 100 for more than 2 minutes, **or** a conversation-latency regression traced to scheduler tasks | None now. Later: one `azurerm_container_app` in the workload module reusing the `member` for_each pattern and the PR identity | Platform Architect (trigger review), INST-010 | Measured Demo data | Medium if triggers are not watched (see 1.8) |
| 1.3 | PR must keep at least one polling replica **whenever `dma_scheduler_enabled` is on**; scale-to-zero would silently delay publishing because a timer cannot wake PR. Demo already has `pr_min_replicas = 1` and UAT 1; Production has `pr_min_replicas > 0` validated. Production needs **two** replicas for the scheduler (one is a single point of failure for firing) | Demo: none. Production: `pr_min_replicas = 2` in `prod/workload` (variable validation `> 0` stays) | INST-010 | Founder authorization for Production later | Medium: a single replica in Demo means a restart delays slots by the restart time |
| 1.4 | **Dispatch activity has Temporal retries off** (`maximum_attempts = 1`); the one retry of pack K is a business decision after "failure without spend", made by the workflow. `publish-due` carries an idempotency key of booking id plus artifact digest so a duplicate call after a worker crash returns the same result (pack G idempotency) | None (code and test) | INST-010; Quality | Pack G idempotency key | **High if missed**: a Temporal default retry would double-publish |
| 1.5 | Failure and replay behaviour (below, 3.3) | Replay test in CI (Docker): captured histories replayed with the Temporal replayer on every change to `scheduler_workflow.py`; `workflow.patched` or Worker Versioning for any change while workflows sleep | INST-010; INST-015 (qualification) | Docker Temporal test environment (pack K Done Oracle) | **High**: a non-deterministic deploy strands every sleeping workflow |
| 1.6 | Explicit workflow run timeout of **15 days** (horizon 14 days plus margin); a slot beyond 14 days is refused by the planner; no continue-as-new | Workflow option in code; Demo proof for P4 | INST-010 | P4 proof | Medium until P4 is proven |
| 1.7 | **Demo (self-hosted):** capacity is the 1 vCPU, 2 GiB Temporal container and PgBouncer pool 8 (`waooaw_temporal` and `waooaw_temporal_visibility`, `pool_size=8`). At 20 relationships (about 280 open workflows, a handful of actions a second at most) this is ample. Do not run visibility searches on a schedule (visibility shares the same pool). Use the `schedule_bookings` table as the operational index, not Temporal visibility | None. Add to the Demo qualification: 300 synthetic sleeping workflows, one Temporal container restart and one PR restart, timers fire after each | INST-010; INST-015 | Demo Temporal healthy | Low |
| 1.8 | Alerts (Demo and later): schedule-to-start latency, dispatch backlog, `workflow task failed` count above zero for `SchedulerWorkflow` (a non-determinism signature), slips per day, lateness (receipt time minus `scheduledFor`) | Log Analytics alert rules in the workload module beside `whatsapp-monitoring.tf`; owner-visible slip already goes through pack N | INST-010 | Pack K section 11 spans | Medium |
| 1.9 | **UAT and Production (Temporal Cloud), ADR-015 consequences:** (a) namespaces `waooaw-uat` and `waooaw-prod` and the IaC wiring do not exist (P1): a new Work Contract wires `TEMPORAL_CLOUD_NAMESPACE`, address, and the client certificate and key; (b) the client certificate and key are Key Vault secrets with an expiry tracked in the secret catalog (section 7); (c) the queue needs no provisioning but the namespace needs **retention 7 days** set in the console (ADR-027 O-03; Cloud default is 30, range 1 to 90: verified, fetched 2026-12-10) and a console-set APS limit read-back; (d) price premise is stale (P3); (e) Cloud has a per-namespace 30 per second visibility limit (verified), another reason not to use search as an index; (f) slip evidence must live in the PR and BP databases and the timeline, never only in Temporal history, because history is deleted after retention | Terraform: Temporal Cloud connection settings per environment; Key Vault secrets `temporal-cloud-client-cert` and `temporal-cloud-client-key`; no Temporal Cloud resource is created by Terraform here (account and namespaces are Founder actions) | Founder (account, namespaces, spend); INST-010 (wiring); EA (ADR-015 amendment note) | Founder authorization; EA | **High** for UAT cost and certificate expiry |

### 3.3 Failure and replay behaviour (the contract)

| Situation | Behaviour |
|---|---|
| Worker crashes during dispatch | Activity start-to-close timeout (suggested 60 seconds) ends the attempt; no Temporal retry; the workflow moves to the pack K rule: first failure without spend retries once after the delay, an unknown outcome reconciles with the provider first and is never blindly retried |
| No worker polling at fire time (restart, deploy, scale-down) | The timer fires on the server; the workflow task waits in the queue; it resumes when a worker polls. On resume the workflow compares now with `latestAcceptableAt`: later than that is `SLIPPED` with `LATEST_PASSED`, never a late publish |
| Temporal server down (Demo self-hosted) | Nothing fires; history is in PostgreSQL; on recovery all due timers fire together |
| After either gap | **Recommended addition for pack K (Solution Architect):** the dispatch activity re-checks, besides binding, readiness and the stop fence, the publishing quiet window, the day's cap and the minimum gap, and either re-plans (`MOVED`) or slips; it also takes a per-relationship per-channel lock so a burst dispatches one at a time |
| Emergency stop | The authoritative control is the **stop fence read inside the activity** (DC-4); the signal is an optimization. A lost signal must not publish |
| Rollback (`dma_scheduler_enabled` off) | A workflow cannot read an environment setting deterministically, so the **activity** reads it at dispatch and returns `CANCELLED / SCHEDULER_DISABLED`; no workflow is killed by hand. Settings are read at process start, so a revision restart is part of rollback |
| Code change while workflows sleep | `workflow.patched` or Worker Versioning plus a replay gate (1.5); `workflow.now()` and `workflow.sleep()` only; no wall clock, random or network call inside the workflow |
| Stuck workflow | A failing workflow task repeats and blocks only that workflow; the alert in 1.8 catches it; a documented reset or cancel by id is the procedure |

Suggested added tests for the Solution Architect to place in pack K (not edited here): replay of a recorded history after a code change; late wake after quiet-window start; burst after outage respects the gap; duplicate `publish-due` returns the same result.

## 4. Request 2: Egress-Restricted Fetch Worker (Pack C SafeFetcher)

**Decision: an always-warm Azure Container Apps *app* (not a job) in its **own** Container Apps environment, on its own subnet in its own virtual network that has no peering and no private DNS zone link. PR reaches it only through a private endpoint placed in the platform's private-endpoint subnet, so connectivity is one-way by construction. The worker has no managed identity beyond an image-pull role, no secret and no inward route. Parsing stays in PR; the worker returns bounded bytes.**

**Alignment with ADR-063 (PROPOSED, section 3, read 2026-12-10):** it places the fetch of a customer-named URL in "AIR, behind a new private AIR route called by PR", leaves the hosting detail to this office, and says that if AIR cannot host it, it still does not move to PR or BP. **AIR cannot host it in its own app**: AIR carries the `provider-*` read grant, database credentials, and (once built) the asset-store write role and the Content Safety role, while pack C requires no secret and no route to the platform network. So the "AIR fetch route" is this separate, AIR-family worker (code owned with AIR, own image per ADR-045, own workload identity name, own registry grant PR to the worker). PR and BP never fetch a customer-named address.

Why an app and not a job: the request has a 10 second total budget and returns a body; jobs start in seconds, take no inbound request and would need a queue (another route). Why a separate environment: NSGs apply per subnet (P6), and a separate virtual network without private DNS links means private names cannot even resolve (Key Vault, PgBouncer, PostgreSQL, internal app names all resolve only through zones linked to the platform VNet).

### 4.1 Design

| Area | Design |
|---|---|
| Resources (foundation) | `vnet-waooaw-<env>-fetch` (address space proposed `10.70.0.0/24` Demo, `10.71.0.0/24` UAT, `10.72.0.0/24` Production, disjoint from `10.60/61/62.0.0/16`), subnet `snet-fetch` (/27 or larger, delegated `Microsoft.App/environments`), NSG `nsg-waooaw-<env>-fetch`, workload-profile Container Apps environment `cae-waooaw-<env>-fetch` (Consumption profile; the platform environment is already a workload-profile environment, verified, read, `workload_profile_name = "Consumption"`), logs to the existing `law-waooaw-<env>` |
| App (workload) | `ca-<env>-safe-fetch`: HTTP ingress, target port 8080, `min_replicas = 1` (only while the module switch is on), `max_replicas` 5, 0.25 vCPU, 0.5 GiB, scale rule 10 concurrent requests per replica, worker concurrency cap 20 per replica, non-root user, no volume mounts, no Dapr |
| Inbound | Environment public network access **Disabled** and one private endpoint (sub-resource `managedEnvironments`) in `snet-private-endpoints` of the platform VNet, DNS zone for the environment's private link linked to the **platform** VNet only. Private endpoint on workload-profile environments is documented (secondary, Learn networking page crawled 2026-12-09); whether `azurerm` 4.14.0 can create it or `azapi` 2.2.0 is needed is **unverified** |
| Outbound NSG (priority order) | 100 allow UDP and TCP 53 to `168.63.129.16`; 110 allow all to the fetch subnet itself; 120 allow TCP 443 to `MicrosoftContainerRegistry`, `AzureFrontDoor.FirstParty`, `AzureActiveDirectory`, `AzureMonitor`, `Storage.<region>`, `AzureContainerRegistry` (the documented workload-profile requirements, verified, fetched 2026-12-10); 200 deny `169.254.0.0/16`; 210 deny `168.63.129.16/32` all other ports; 220 deny `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `100.64.0.0/10`; 230 deny tag `VirtualNetwork`; 300 allow TCP **443** to tag `Internet`; 4096 deny all. Port 80 and any port other than 443 are not allowed (https only, pack C section 7) |
| Inbound NSG | Allow TCP 443 and 31443 only from the platform's private-endpoint subnet range as the documented rules require (the exact source for private-endpoint traffic is **unverified**); allow Azure Load Balancer probes `30000-32767`; deny the rest |
| DNS | Azure-provided DNS only (no custom DNS server, no private zone linked), so a private-link name resolves to its public CNAME chain and an internal app name does not resolve. Application layer (the real defence; NSG is the second layer): resolve once per hop with a 2 second timeout, **all** A and AAAA answers must be public, refuse otherwise; connect to the validated IP address with TLS server name and certificate checked against the hostname (pinning, so a second answer cannot be used); read the connected peer address after connect and refuse if it is not public; ignore DNS TTL (one resolution per hop, no cache); every redirect (at most 3) repeats this; refuse IP-literal hosts, decimal, octal and hex forms, user-info, ports other than 443, and the platform's own hostnames (configuration list, not a secret) |
| Metadata endpoint | Blocked three ways: NSG deny `169.254.0.0/16`; application denies link-local; the worker has **no identity to steal**. Whether Container Apps exposes an instance metadata endpoint to the app is **unverified** and is part of qualification |
| Identity and secrets | None except one dedicated **image-pull-only** user-assigned identity with `AcrPull` on the registry (a second `AcrPull` identity; the existing `image_pull` identity is not reused so its scope can differ later). No Key Vault reference, no environment secret, no connection string. It holds PR's **public** verification key as configuration (not a secret) |
| How PR calls it | `POST /v1/fetch` with `{requestId, url, maxBytes, timeoutMs, robots:true}`; PR attaches a PR-signed **asymmetric** service JWT (ADR-049 style): audience `urn:waooaw:service:safe-fetch-worker`, environment, tenant and relationship scope, URL digest, `jti`, lifetime at most 60 seconds and never past the request deadline. The worker verifies signature, audience, environment, expiry and `jti` (in-memory replay set per replica). Transport TLS is the environment's ingress TLS |
| Limits | GET only; `https` only; 10 second total; at most 3 redirects; body at most 2 MiB (placeholder, pack C 14.4); content types `text/html`, `text/plain`, `application/xml`, `text/xml` only; no cookies in or out; fixed User-Agent naming WAOOAW with a contact address; at most 1 request per host per second per replica; refusal reasons are a closed list (`target_forbidden`, `too_large`, `too_slow`, `bad_type`, `robots_disallowed`, `redirect_limit`, `tls_failed`) |
| Observability | Container console logs to the existing Log Analytics workspace; **no OTLP export** from inside the restricted network (an OTLP endpoint would need an egress allow rule). Logs hold host, URL path **hash**, status, bytes, duration and refusal reason; never a query string, body or header. Metrics: requests, refusals by reason, bytes, latency, replicas. **Alert on any spike of `target_forbidden`** (an attack or probe signal). Add virtual network flow logs for the fetch VNet to the workspace (NSG flow logs are being retired by Microsoft: **unverified**, INST-010 to confirm the current product) |
| Scaling | `min_replicas = 1` only while `site.audit` is an enabled source; capped by `max_replicas` and the ADR-027 limit of 10; PR-side limit per relationship comes from `ObservationCallLedger` (pack C), so the worker cannot be driven past a tenant's read budget |
| Egress identity | Default outbound is shared and may change; a **NAT Gateway** on `snet-fetch` gives one stable egress IP (site owners can identify the bot, abuse is attributable, the platform's other egress reputation is separate). Optional for the first Demo run; decide after the first qualification run. Cost is **unverified** (INST-010 to price). Azure is also retiring default outbound access for new virtual networks (**unverified**): the first apply must prove the egress path works |
| Cost | One private endpoint (about $0.01 an hour, **unverified**), one warm replica at 0.25 vCPU and 0.5 GiB, log volume. A Container Apps environment has no base fee (**unverified**). INST-010 prices all three before the Work Contract starts |

### 4.2 Table

| # | Decision | Exact infrastructure items | Owner | Depends on | Risk |
|---|---|---|---|---|---|
| 2.1 | Own environment, VNet, subnet and NSG; no peering; no DNS zone link | `azurerm_virtual_network`, `azurerm_subnet` (delegated), `azurerm_network_security_group` and association, `azurerm_container_app_environment` (workload profiles), all in the foundation module behind `dma_fetch_worker_enabled` (default false; validation allows `demo` only until authorized; the Demo foundation root sets it, following the `acceptance_enabled` precedent) | INST-010; INST-007 approves the NSG | Founder authorization; security acceptance | Medium: NSG rules and environment requirements must be proven (negative tests) |
| 2.2 | App with HTTP ingress through a private endpoint | `azurerm_container_app` `ca-<env>-safe-fetch` (workload module); private endpoint plus private DNS zone link to the platform VNet (foundation); image `safe-fetch-worker` built per ADR-045 (one Dockerfile, one runtime), promoted by digest through `image_digests` | INST-010 | 2.1; image published | Medium: provider support for the endpoint (unverified) |
| 2.3 | No secrets; PR-signed asymmetric JWT, public key as configuration | `image_pull`-style identity with `AcrPull` only; configuration value for the PR verification key (reuse the workload-identity signing key in Key Vault, `azurerm_key_vault_key.workload_identity`, public half only: **availability for this use is unverified**) | INST-010; Security Architect | ADR-046 key lifecycle | **Medium: deviation.** ADR-049 requires mutual TLS on protected routes. A server certificate private key is a secret, which breaks "no secret in its environment". JWT plus a one-way private endpoint is the proposed substitute; **a Security Architect and EA decision is required**, not made here |
| 2.4 | Application-level address validation is the primary defence; NSG and no-DNS-link are the second and third layers | Code in the worker image (`SafeFetcher`); the fixture matrix of GC-R008 runs in Docker | INST-010; Quality | Pack C accepted | **High** if only one layer is built |
| 2.5 | Qualification (negative tests) before any live fetch | From inside the worker: Key Vault name and private-endpoint IP unreachable; PgBouncer and a platform subnet IP unreachable; `169.254.169.254` unreachable; a public site on 443 succeeds; a hostname answering a private address is refused; a hostname that first answers public then private is refused; a caller without a valid JWT gets 401; no secret in the environment (secret-pattern scan) | INST-015 (independent), INST-010 | 2.1 to 2.4 | High if skipped |
| 2.6 | Observability and alerting as above | Alert rule on `target_forbidden` spikes; log retention follows the workspace (30 days, verified, `foundation/main.tf` line 662) | INST-010 | 2.2 | Low |

## 5. Request 3: Asset Store For Pack E

**Decision: one private Azure Blob container `media-assets` per environment in a new storage account in the foundation module, reached only through a private endpoint, Azure AD only (shared keys off, no SAS ever), AI Runtime (AIR) the only writer and deleter, Business Platform (BP) a reader. Deletion is final: blob soft delete, container soft delete and versioning are off. Retention and erasure are executed by the application from the database; lifecycle rules are only a backstop.**

### 5.1 Design

| Area | Design |
|---|---|
| Account | `st<waooaw><env>media<6 of subscription>` (3 to 24 lowercase characters), StorageV2, Standard, LRS in Demo (ZRS for Production is a Founder cost decision, **unverified** price), TLS 1.2 minimum, `shared_access_key_enabled = false`, `allow_nested_items_to_be_public = false`, `public_network_access_enabled = false`, `default_to_oauth_authentication = true`, network rules default Deny, no static website, no change feed, **no versioning, no blob or container soft delete** (a soft-deleted blob would survive a data-erasure request; INST-010 reads these back after apply and fails the run if any is on) |
| Container | `media-assets`, private. Created through the **control plane** (`azapi_resource` on `Microsoft.Storage/storageAccounts/blobServices/containers`), not `azurerm_storage_container`, because the data-plane route would need the private runner to reach this account with shared keys off. Names are `/{tenant}/{relationship}/{digest}` (pack E section 7), content-addressed, so no cross-tenant deduplication |
| Network | Private endpoint sub-resource `blob` in `snet-private-endpoints`; a **per-environment** `privatelink.blob.core.windows.net` zone linked to the environment VNet (the central zone of ADR-047 is for runner VNets and must not hold this account's record). A private endpoint costs about $0.01 an hour (**unverified**) |
| Access (workload module, where the identities are) | AIR identity: `Storage Blob Data Contributor` scoped to the **container** (it needs write, list and delete for retention and erasure). BP identity: `Storage Blob Data Reader` scoped to the container. PR, CE, DMA, the deployment identity, the verification identity and the Founder: no data-plane role. The private runner does not touch assets (S7 spirit: no account key, SAS, public toggle or ad hoc privileged job) |
| Delivery | A stored URL never exists. BP's `MediaDeliveryUrlService` (pack G section 5) reads the exact digest with its identity and **serves the bytes itself** at a 15-minute single-use random path on its existing public ingress; no SAS and no public blob. The token is random, stored hashed in the database, so no new Key Vault secret exists for it |
| Size | The scanner accepts images up to 4 MB (ADR-061 F1, verified). The rendered and labelled bytes that are stored must therefore be 4 MB or less, or the "scan the exact stored bytes" rule cannot hold. The job service enforces it and refuses larger |
| Diagnostics | Blob read, write and delete logs to the environment workspace (30 days). Names are pseudonymous ids and digests |
| Backup | None. An approved asset is regenerable only at cost; this is an accepted limit and is shown to the Founder |

### 5.2 Retention and erasure execution

| Rule | Authoritative mechanism | Backstop |
|---|---|---|
| Discarded draft deleted after 30 days (placeholder) | `media_assets.discard_after` (pack E data); a daily `MediaRetentionRunner` hosted service in AIR deletes the blob, then writes a deletion record (relationship, count, digests, time; no content). AIR already has `min_replicas` 1 in Demo | Lifecycle rule on blob index tag `class=draft` or `class=discarded`: delete 120 days after creation (a ceiling that is never earlier than policy; a leak catcher only) |
| Relationship life plus 90 days (FD-21) | BP knows the relationship end; it calls an AIR internal route (signed workload call) with the relationship id when end plus 90 days is reached; AIR deletes everything under `/{tenant}/{relationship}/`, lists the prefix to confirm it is empty, records the deletion. Blob lifecycle rules cannot see relationship end, so **no lifecycle rule deletes released assets** | An orphan reconciler in AIR (weekly) lists blobs and compares with `media_assets`; a blob with no row is deleted and counted |
| Erasure (data request, WC-176 `customer_data_requests`) | BP erasure step calls the same AIR route immediately; revokes any open delivery path; the deletion record is the evidence. A legal hold (reportable class, ADR-061 R9) applies to prompt text in the payload store, not to blobs: **no bytes are ever kept for a non-CLEAR verdict** | Same reconciler |
| Test | Fake clock retention test (GE-R011) in Docker with a blob emulator; a deployed read-back proves soft delete and versioning are off | |

Lifecycle-rule semantics (index-tag filters, last-modified behaviour when a tag changes) are **unverified**; the rules above use creation age so they do not depend on them.

### 5.3 Table

| # | Decision | Exact infrastructure items | Owner | Depends on | Risk |
|---|---|---|---|---|---|
| 3.1 | Storage account in foundation, not workload | `azurerm_storage_account`, `azapi_resource` container, `azurerm_storage_management_policy` (backstop), diagnostic setting; `prevent_destroy` lifecycle; variable `dma_media_store_enabled` (default false, `demo` only until authorized) | INST-010 | Founder authorization | Medium: data-bearing resource, teardown must not delete it |
| 3.2 | Private endpoint and per-environment DNS zone | `azurerm_private_endpoint` `pe-<name>-media`, `azurerm_private_dns_zone` `privatelink.blob.core.windows.net`, VNet link | INST-010; INST-007 | 3.1 | Low |
| 3.3 | Managed-identity access only | Two `azurerm_role_assignment` resources in the workload module (AIR contributor, BP reader) scoped to the container; outputs `media_container_resource_id` and `media_account_name` from foundation; env vars `MEDIA_STORE_ACCOUNT_URL` for AIR and BP (non-secret) | INST-010 | 3.1; identities exist | Low |
| 3.4 | Deletion is final | Soft delete, versioning and change feed off, read back after apply | INST-010; INST-015 | 3.1 | **High** if left at provider defaults |
| 3.5 | Retention and erasure by the application | AIR hosted service and internal route; BP erasure call; deletion record table (pack E build) | INST-010 | Pack E accepted | Medium |
| 3.6 | Docker stage uses an emulator | Azurite container in the Docker test profile (GE-R010) | INST-010 | None | Low |

## 6. Request 4: Azure AI Content Safety For ADR-061

**Decision: one Azure AI Content Safety account in `southindia` per environment that needs it (Demo first), pay-as-you-go tier S0, local key authentication disabled, a custom subdomain, public network access disabled and a private endpoint in the platform VNet (centralindia). AIR's managed identity holds `Cognitive Services User`. The account is created only after the Founder accepts ADR-061 and authorizes a small test spend.**

### 6.1 Facts

| Fact | Status |
|---|---|
| Content Safety supports Microsoft Entra ID and managed identity; grant users the `Cognitive Services User` and `Reader` roles | verified, fetched 2026-12-10 (Learn overview, updated 2026-11-30) |
| Query rates: F0 5 requests per second; **S0 1,000 requests per 10 seconds** for text and image moderation | verified, fetched 2026-12-10 |
| Image analysis is offered in `southindia`, not `centralindia`; images 4 MB, 50x50 to 7200x7200 px; no input stored or used for training; data stays in the chosen region | verified for ADR-061 on 2026-12-10 (F1, F2); not re-fetched here |
| Price about $0.75 per 1,000 images; text price not retrieved | ADR-061 F3: verified for image, text unverified |
| A private endpoint may be in a different region from the target resource; the endpoint must be in the same region and subscription as its virtual network | secondary (Learn private-endpoint overview snippet, crawled 2026-12-07) |
| Foundry Tools accounts use private endpoint sub-resource `account`, zone `privatelink.cognitiveservices.azure.com`, and private-endpoint calls need the custom subdomain endpoint | secondary (Microsoft `azure-skills` repository page, crawled 2026-11-30) |
| **Private endpoint support for the Content Safety account kind specifically** | **unverified.** The Content Safety how-to page I tried returned 404, and the network page lists other service names in its tag table. INST-010 confirms with a Demo `what-if` and one real call before the Work Contract is called done |
| Network rules (firewall plus VNet) are supported for Foundry Tools accounts in regions where the service exists | verified, fetched 2026-12-10 (cognitive-services-virtual-networks page, updated 2026-11-24), general to the family |
| Several Content Safety preview features retire 2027-04-30 (multimodal, custom categories rapid, containers, embedded SDK, groundedness) | verified, fetched 2026-12-10. ADR-061 uses only text and image analysis (GA); **no preview feature may be used** |

### 6.2 Design

| Area | Design |
|---|---|
| Resource | `azurerm_cognitive_account` kind `ContentSafety`, SKU `S0`, location `southindia`, `custom_subdomain_name = "cs-waooaw-<env>"`, `local_auth_enabled = false`, `public_network_access_enabled = false`, `network_acls` default Deny, system-assigned identity not needed |
| Placement | Account **and** private endpoint **and** DNS zone in the **foundation** module (a stateless account, but its network objects belong with the other private endpoints); the resource group is the environment's, so the account is a southindia resource inside a centralindia group, which is allowed; the Terraform variable `content_safety_location` (default `southindia`) is separate from `location` so an ADR-061 H2 region move is a variable change |
| Private endpoint | `pe-waooaw-<env>-content-safety` in `snet-private-endpoints`, sub-resource `account`, zone `privatelink.cognitiveservices.azure.com` linked to the platform VNet. Cross-region (centralindia endpoint to a southindia account) is expected to work (secondary above) and is proven in Demo |
| Access | Workload module: `Cognitive Services User` for the **AIR** identity scoped to the account. No other identity. The AIR environment variable `CONTENT_SAFETY_ENDPOINT` (non-secret) is set from a foundation output. No key exists anywhere; if a key ever became unavoidable it would live in Key Vault under ADR-014 and the registry row, never in a variable |
| NSG | The platform container-apps NSG already allows `VirtualNetwork` outbound (private endpoint traffic stays in-VNet); the private-endpoint subnet NSG denies outbound and needs no change. No new rule |
| Quota | S0 at 1,000 requests per 10 seconds is about 100 a second; the pack E worst case is 6 scans for a job of 3 previews and a final with retries (ADR-061 section 9). At 1,000 relationships posting 20 images a month the rate is far below the limit. **Back-pressure** is the circuit breaker and the preflight (GE-R016, GE-R017), not a bigger quota. A higher limit is requested only by email to Microsoft (verified procedure); F0 is not used because its monthly allowances are unverified and it has no uptime commitment stated |
| Regions and residency | Generation vendor region and scanner region are both recorded for the owner terms (pack E 9 and 14.2) |
| Preflight probe | AIR's health probe calls the account with a benign synthetic image (recorded, no illegal fixture, ADR-061 section 6) once a minute only while `dma_media_images_enabled` is on; the probe is metered as `media.scan_probe` under the platform-absorbed line (new unit; not in ADR-061, **a proposal for the Founder**) |

### 6.3 Thread Catalog cost lines (C-091)

| Step | Mechanism |
|---|---|
| Register the units before any scan | A database migration beside `infrastructure/postgres/init/99zzzzzzzz-wc136-08-thread-catalogue-pending.sql` inserts `media.scan_image`, `media.scan_text`, `media.scan_waste` (and `media.scan_probe` if adopted) into `institutional.thread_catalog` as `PENDING_FOUNDER_AUTH`, every cost 0, `is_platform_thread = TRUE`. **The unit id format is unverified**: existing ids use underscores (`stt_audio_minute`); pack E and ADR-061 use dots; the component id pattern allows dots (`business.component_unit_outbox`). The Billing Engine owner confirms one format |
| Enter the numbers | The Founder, through the Pricing Console, from ADR-061 F3 (about ₹0.07 an image at an assumed ₹90 per dollar) after re-checking the price page; nothing is hard-coded |
| Feed the lines | Every scan is a gateway tool call (`content_safety.scan`), so the reservation and the cost line are written by the existing gateway path (pack M `GM-R008`: no catalogue entry means `price_unknown`, no run). The scan is **platform-absorbed**: a separate cost line, never charged to the owner |
| Reconcile | Monthly: count of cost lines against Azure Cost Management for the resource (tagged `environment`, `release_system`). A gap above 5% is raised to the Founder. No customer billing ledger is used for infrastructure cost control (ADR-047) |

### 6.4 Table

| # | Decision | Exact infrastructure items | Owner | Depends on | Risk |
|---|---|---|---|---|---|
| 4.1 | S0 account in `southindia`, key auth off, custom subdomain | `azurerm_cognitive_account`; variables `dma_content_safety_enabled` (default false, `demo` only until authorized) and `content_safety_location` | INST-010 | ADR-061 accepted (Founder); spend authorized | Medium: kind-specific private-endpoint support unverified |
| 4.2 | Private endpoint and DNS | `azurerm_private_endpoint` (`account`), `azurerm_private_dns_zone` `privatelink.cognitiveservices.azure.com`, VNet link | INST-010; INST-007 | 4.1 | **Medium-High**: if unsupported the fallback is selected-networks (service endpoint) rules plus Entra only, which is a Founder and INST-007 decision |
| 4.3 | Managed identity only | One role assignment (AIR, `Cognitive Services User`); env var for the endpoint | INST-010 | 4.1 | Low |
| 4.4 | Thread Catalog lines | One SQL migration; Founder enters values | INST-010 (migration); Founder (values) | Pack M catalogue | Low |
| 4.5 | Quota and failure | No quota request now; breaker and preflight are code; alert on `UNAVAILABLE` rate and 429s | INST-010 | Pack E | Low |
| 4.6 | Fake first | Docker stage uses `FakeScanner`; nothing real before ADR-061, the resource and the catalogue lines | INST-010 | None | Low |

## 7. Request 5: Key Vault Secret Lifecycle

**Decision: follow the repository's provider-credential registry exactly (WC-148 and WC-149). The Founder enters a provider key in the registry screen; BP writes it to Key Vault as `provider-<name>`; each save is a new, immutable secret version recorded in `provider_credential_versions`; activation is a pointer to one version; the consumer resolves the **exact name and version** at call time (`ProviderCredentialResolver`), so no revision restart is needed. Terraform never holds a value and creates no placeholder secret.**

Placeholder semantics here are therefore: **absent version means not configured**. A provider row with no active version makes the source `source_not_enabled` (pack C GC-R002) and is never treated as a working key. A literal placeholder string in the vault is rejected. This differs from Terraform-created placeholder secrets (`ignore_changes = [value, ...]` in the foundation module); that pattern is for platform-owned secrets, not provider keys.

| Secret (vault name) | Purpose | Producer | Consumer and identity | Rotation | Environments |
|---|---|---|---|---|---|
| `provider-google-places` (provider name `google-places`; matches `^[a-z0-9-]{2,48}$`) | Places API key for `google.place_public` | Founder through the registry screen; BP writes | **BP** (its role already covers `provider-*`). The Places call runs in a new BP service beside `YouTubePublicReadService`; PR's `PlacesAdapter` calls a BP internal route. PR gets **no** vault grant, AIR is not involved | Class `provider-rotation`; at least every 90 days or on staff change. Rotate by saving a new version, then activating it. Key restrictions on the Google side: restrict the key to the Places API; an IP restriction is not possible with dynamic Container Apps egress (**unverified**, so a NAT Gateway egress IP would enable one) | Demo first; UAT and Production when authorized |
| `provider-<image-vendor>` (name decided after the vendor is re-confirmed, pack E 14.6) | Image generation | Founder; BP writes | **AIR** (existing reader grant on `provider-*`) | Same. A vendor service-account JSON key (FA-021 pattern) is a larger value; Key Vault accepts it. Prefer workload-identity federation if the vendor supports it (**unverified**; EA) | Demo |
| Content Safety | No secret. Managed identity, local auth off | | AIR identity | n/a | Demo |
| `temporal-cloud-client-cert`, `temporal-cloud-client-key` | Temporal Cloud mutual TLS (UAT and Production only) | Founder (certificates issued for the namespace) through the Key Vault administrator path | PR and BP workload identities, by secret reference | Certificate expiry is tracked in `secret-catalog.json` (class `versioned-90-day-overlap` or the provider's maximum; ADR-015 trade-off) | UAT, Production |
| Meta App secret, customer Instagram tokens | Existing (`customer-connection-<guid>`, Meta app entries) | | BP | Existing | Existing; **no new secret** for Instagram publishing |
| Fetch worker, delivery paths, asset store | **None.** Worker has no secret; delivery tokens are random and stored hashed; storage uses roles | | | | |

Rules applied (Secrets skill, ADR-014): inventory name, owner, consumer identity and version; independent write and read authorization (BP writer and reader are separate ABAC conditions in `provider-credentials.tf`, verified, read); never rotate as a side effect of a repair; reject unresolved placeholders, missing or disabled versions; record the resulting version and prove the consumer resolved it (the registry stores `VaultSecretVersion`); inspect only sanitized fields; no value in any result, log, prompt or image (pack C GC-R012, pack E GE-R012).

| # | Decision | Exact items | Owner | Depends on | Risk |
|---|---|---|---|---|---|
| 5.1 | Places key enters through the existing registry; one new provider row and one BP read service | Provider registry row `google-places` (migration beside `99zzzzzzzz-wc148-01-provider-credentials.sql`); no Terraform change; no new role | INST-010; Founder (key) | Founder FA for a Google Cloud key; pack C | Low. **Gap:** `PlacesAdapter` is placed in PR by pack C section 8; the call must be in BP to avoid a new grant. Solution Architect to align the pack |
| 5.2 | Image vendor key: same path, AIR reads | Provider row only | INST-010; Founder | Vendor re-confirmation | Low |
| 5.3 | Temporal Cloud certificate and key (UAT and Production) | Two Key Vault secret entries in `secret-catalog.json` (consumers `professional-runtime`, `business-platform`); two role assignments; env wiring | INST-010; Founder | Request 1.9 | Medium: expiry |
| 5.4 | Proof of consumption | Evidence per Secrets skill: version inventory, consumer identity, runtime resolution of the expected version | INST-015 | 5.1 to 5.3 | Low |

## 8. Request 6: Settings Keys And Terraform Changes (Policy S1 To S9)

There are **26 new `feature_settings` keys** in start-here section 5 (24 if ADR-063 section 5 is accepted; see P9). All are default-off or the stated launch default in code; UAT and Production files stay `{}` (S5). Values for Demo enter only in a pull request that quotes the Founder's authorization for that stage (S8); this document sets none.

### 8.1 The keys

| Key | Pack | Type (closed) | Code default | Consumer (env var; Python services upper snake, .NET `Dma__Section`) | Demo value when authorized | UAT, Production |
|---|---|---|---|---|---|---|
| `dma_tool_loop_skills` | A | list of skill ids from a closed set | `[]` | PR `DMA_TOOL_LOOP_SKILLS` (JSON) | skills named by pack A for stage 1 | `{}` |
| `dma_skill_completion_enabled` | D | bool | off | PR and AIR | on for stage 1 | `{}` |
| `dma_credit_estimate_enabled` | M | bool | off | PR, BP | on | `{}` |
| `dma_credit_ladder_enabled` | M | bool | off | PR | on | `{}` |
| `dma_reservation_expiry_enabled` | M | bool | off | BP, Billing Engine | on | `{}` |
| `dma_observation_sources` | C | list of source keys from the **verified** set (`youtube.public`, `instagram.connected_media`, `google.place_public`, `site.audit`); unverified sources are not in the allowed set (GC-R013) | `[]` | PR | per stage | `{}` |
| `dma_context_read_enabled` | B | bool | off | PR, BP | on | `{}` |
| `dma_improvement_ledger_enabled` | L | bool | off | BP | later | `{}` |
| `dma_approval_expiry_enabled` | F | bool | off | BP, PR | on | `{}` |
| `dma_approval_window_hours` | F | whole number 1 to 168 | 24 (and 72 for briefs and calendars) | BP | 24 / 72 | `{}` |
| `dma_connection_events_enabled` | H | bool | off | BP | on | `{}` |
| `dma_agent_declared_alerts_enabled` | N | bool | off | BP | on | `{}` |
| `dma_policy_checks_enabled` | I | bool | off | PR | on | `{}` |
| `dma_scheduler_enabled` | K | bool | off | PR (read by the dispatch activity at run time, request 1) | on | `{}` |
| `dma_daily_cap_instagram` | K | whole number 0 to 10 | 2 | PR | 2 | `{}` |
| `dma_daily_cap_facebook` | K | whole number 0 to 10 | 1 | PR | 1 | `{}` |
| `dma_publish_quiet_window` | K | string `HH:MM-HH:MM`, regex-validated; the time zone is **not** in the key (pack K 15.2 open) | `22:00-08:00` | PR | `22:00-08:00` | `{}` |
| `dma_post_gap_minutes` | K | whole number 0 to 240 | 30 | PR | 30 | `{}` |
| `dma_retry_delay_minutes` | K | whole number 1 to 60 | 5 | PR | 5 | `{}` |
| `dma_instagram_publish_enabled` | G | bool; **requires `graph_api_version` set** (cross-key validation) | off | BP | on only after CE-1 and CE-2 | `{}` |
| `graph_api_version` | G | string `^v[0-9]+[.][0-9]+$`; no code default; replaces the Terraform literal `"v21.0"` (P10) | none (required when publishing is on) | BP (`ProviderConnections__Meta__GraphVersion`), PR | the version chosen by the REQ-08 Work Contract | `{}` |
| `dma_media_images_enabled` | E | bool | off | AIR, PR | on only after request 3 and 4 items exist | `{}` |
| `dma_media_uploads_enabled` | E | bool; **module validation refuses `true` in `prod`** until hash matching is qualified or counsel advises (the `acceptance_synthetic_tenants_enabled` validation is the pattern) | off | AIR, BP | stays off | `{}` |
| `dma_inbox_enabled` | J | bool | off | BP | later | `{}` |
| `dma_kill_switch_skills` | FD-11 | list of skill ids | `[]` | PR | see P9 | `{}` |
| `dma_kill_switch_relationships` | FD-11 | list of UUIDs, at most 50 | `[]` | PR | see P9 | `{}` |

Two points need the pack owners, not this office: (1) `dma_approval_window_hours` is one key with two values; **recommendation**: two whole-number keys (24 and 72) or one object type, because the validator today holds one scalar per key. (2) Packs K and F say per plan; these keys are per environment. Per-plan values (caps, windows) stay plan data; the keys are the launch defaults.

### 8.2 Changes required by S6 (specification only)

| # | Change | File or place | Note |
|---|---|---|---|
| 6.1 | Add the 26 keys to the closed list with **new closed type handlers**: enumerated list, UUID list with a maximum length, string with a pattern, bounded whole number | `scripts/goal006_deployment_inputs.py` (`FEATURE_SETTING_TYPES`, `feature_settings_inputs`) | P8: today only bool, whole number at least 0, and word lists exist |
| 6.2 | Add each as an `optional(..., default)` attribute of the module variable with validations (ranges, regex, `dma_instagram_publish_enabled` requires `graph_api_version`, `dma_media_uploads_enabled` false in prod) | `infrastructure/terraform/phase2/modules/workload/feature-settings.tf` | Environment roots declare `feature_settings` as `type = any` (verified, read), so **no change in `demo`, `uat` or `prod` roots** |
| 6.3 | Map keys to service environment variables | `local.feature_settings_runtime` gains `professional-runtime`, `ai-runtime` and more `business-platform` entries; `main.tf` merges them into the PR and AIR blocks (lines about 605 and 618 today merge no feature settings) and the adapter if it consumes any | Lists are `jsonencode`d |
| 6.4 | Replace the literal `ProviderConnections__Meta__GraphVersion = "v21.0"` with the setting | `provider-credentials.tf` line 51 | Own Work Contract (REQ-08), before pack G |
| 6.5 | Contract test per key: default off or default value; present in validator, variable and runtime map; absent means off; UAT and Production `{}` load unchanged | `tests/pipeline/test_goal006_deployment_inputs.py` and a Terraform contract test | S6 requires a test; Docker runner only |
| 6.6 | `infrastructure/platform-settings/demo.json` gets values only in a Founder-authorized PR; `uat.json` and `prod.json` remain `{}` | settings files | S5, S8 |
| 6.7 | **Infrastructure switches are not feature settings.** `dma_media_store_enabled`, `dma_content_safety_enabled`, `dma_fetch_worker_enabled` are Terraform module variables (default false, validated to allow `demo` only until authorized), set in the Demo foundation root as `acceptance_enabled` is. They never enter `feature_settings` (S4: closed to two groups) | `modules/foundation/variables.tf` and `environments/demo/foundation/main.tf` | Matches the existing precedent; no environment-name conditional is added to code (S1) |

**P9 (kill switch):** a setting changed through the deployment path (S7) takes the length of a deployment, not "one invocation" (FD-11). **Recommendation: do not create `dma_kill_switch_skills` and `dma_kill_switch_relationships`.** ADR-063 section 5 (PROPOSED) makes the kill switch BP-owned data toggled from the Founder operations area, fail-closed, with CE evidence per toggle; it needs no infrastructure beyond BP's database. If the Founder rejects ADR-063 the two rows above are the fallback as a startup baseline only. The start-here page (section 5) and pack text need the Solution Architect's correction either way; not edited here. Time to effect of a deployment is **unverified**; measure it.

## 9. Request 7: Delivery Sequencing

Order follows the start-here build order (section 3). "Demo only" means the module switch is on in the Demo root and the validation refuses UAT and Production until the Founder authorizes them.

| Step | Infrastructure item | Needed before build-order row | Demo only? | Notes |
|---|---|---|---|---|
| I-0 | Settings machinery: validator types, module variable, runtime maps, contract tests (6.1 to 6.5, with the first keys) | 1 to 16 (first key that is not a bool) | Machinery: all environments (inert, default off). Values: Demo only | Smallest first Work Contract; no resource |
| I-1 | Thread Catalog migration: `media.*`, `observation.read.<source>`, credit units, all `PENDING_FOUNDER_AUTH` and 0 | 3 (M), 5 (C), 14 (E) | Database rows in every environment; values by the Founder | Founder enters values before any enable (C-091) |
| I-2 | Scheduler runtime: second `Worker` on `scheduler-queue`, replay gate, alerts, Demo qualification (request 1; P4 proof) | 11 (K) | Yes (Temporal exists only in Demo, P1) | Uses what exists; no new Azure resource. Needs `pr_min_replicas = 1` (already) |
| I-3 | Provider registry rows `google-places` (and the image vendor later); Founder enters keys through the screen | 5 (C stage 2), 14 (E stage 2) | Registry exists everywhere; keys Demo first | No Terraform |
| I-4 | Fetch worker environment, subnet, NSG, app, private endpoint, qualification (request 2) | 5 (C stage 2, live `site.audit`) | **Yes** | Stage 1 uses fixtures and needs none |
| I-5 | Asset store: storage account, container, private endpoint, DNS, two role assignments, soft-delete read-back (request 3) | 13 (delivery URLs serve from the store), 14 (E) | **Yes** | Docker uses Azurite until then |
| I-6 | Content Safety account, private endpoint, role, catalogue lines (request 4) | 14 (E stage 2) | **Yes** | After ADR-061 acceptance and spend authorization |
| I-7 | Graph API version move (REQ-08): literal to setting | 12 (before 13) and before **2027-01-21** | Demo, then all | Own Work Contract; also fixes the existing Connect flows |
| I-8 | Temporal Cloud wiring and certificates (request 1.9) | None in the Demo pilot; **before any UAT** | UAT and Production, not Demo | Cost premise stale (P3) |
| I-9 | Production hardening: `pr_min_replicas = 2`, ZRS decision, NAT Gateway decision, flow logs | Any Production start | Production, later | Founder |

**Dependencies in one line:** I-0 first; I-1 before any enable; I-2 with rows 7 and 11; I-4 before live `site.audit`; I-5 and I-6 together before the first real stored image (they are independent resources but pack E needs both); I-7 before row 13; I-8 before UAT.

**Cost check against ADR-027 (indicative, unverified):** three private endpoints for Demo (blob, Content Safety, fetch environment) at about $0.01 an hour each are roughly ₹2,000 a month at ₹90 per dollar; plus one warm 0.25 vCPU replica, storage and scan usage (scan about ₹0.07 an image). Demo's ceiling is ₹10,000. INST-010 prices each item before its Work Contract starts; no spend is authorized here.

## 10. Consolidated Infrastructure Work List And Work Contract Grouping (documentation only)

These are proposed groups for the Founder and Program Management Office to turn into Work Contracts. No number is assigned here and the reserved numbers WC-168 to WC-173 are not used.

| Group | Contents | Items | Founder authorization needed | Depends on |
|---|---|---|---|---|
| PI-A Settings machinery | Validator types, module variable, runtime maps, contract tests for the 26 keys; infrastructure switch variables (6.7) | 6.1 to 6.7 | None for inert code; Demo values per stage | None |
| PI-B Scheduler runtime | Second worker, replay gate, alerts, Demo qualification including P4; pack K text changes listed in 3.3 | 1.1 to 1.8 | Implementation session | Pack K accepted |
| PI-C Fetch worker | Environment, network, NSG, app, private endpoint, negative tests | 2.1 to 2.6 | Spend; INST-007 security acceptance; JWT-instead-of-mTLS decision | Pack C accepted |
| PI-D Asset store | Storage account, container, endpoint, DNS, roles, retention runner, erasure route | 3.1 to 3.6 | Spend | Pack E accepted |
| PI-E Content Safety | Account, endpoint, role, catalogue migration | 4.1 to 4.6 | ADR-061 acceptance; resource and small test spend | PI-D (same session of pack E) |
| PI-F Provider secrets | Registry rows; Founder key entry; secret catalog entries for Temporal Cloud | 5.1 to 5.4 | Google Cloud key (Founder action); vendor choice | Pack C; pack E vendor re-confirmation |
| PI-G Graph version | Literal to setting; Demo proof | I-7 | Founder (REQ-08) | None; date-critical |
| PI-H Temporal Cloud and UAT readiness | Namespaces, wiring, certificates, retention, cost decision | 1.9, I-8 | Founder (account, spend); EA (ADR-015 note) | Before any UAT |
| PI-I Production hardening | Replicas, ZRS, NAT Gateway, flow logs | I-9 | Founder | Production start |

## 11. What Remains

### 11.1 For the Founder (authorizations and actions; none is assumed)

1. Accept or amend ADR-061 (gates the Content Safety resource and any real stored asset).
2. Authorize each infrastructure group above separately, with its spend ceiling; authorize Demo values per stage in a pull request (S8). UAT and Production stay `{}`.
3. Decide the JWT-only authentication of the fetch worker (2.3) with the Security Architect and EA, or direct the mutual-TLS alternative.
4. Decide ZRS for Production assets, an optional NAT Gateway, and Production `pr_min_replicas = 2` (later).
5. Create the Google Cloud Places key and enter it through the registry; re-confirm the image vendor (pack E 14.6); decide the Temporal Cloud account and namespaces and accept the cost premise (P3).
6. Register Thread Catalog values from the Pricing Console before any enable.
7. Authorize the Graph API version move (REQ-08), date-critical.
8. Accept or reject ADR-063 (it carries the kill-switch delivery, P9, and names the fetch route this document hosts).

### 11.2 For the Platform IT Expert (INST-010), after a Founder start

Build each group in section 10; price every item first; prove P4 (no 24-hour cap on a sleeping workflow); confirm private-endpoint support for the Content Safety kind and for the Container Apps environment in the pinned `azurerm` 4.14.0 or by `azapi` 2.2.0; read back storage soft delete, versioning and change feed after apply; confirm the fetch egress path and the instance-metadata question; deliver negative-test evidence for INST-015; add the replay gate and alerts; keep every new switch default false and Demo-only by validation.

### 11.3 For other offices

| Office | Item |
|---|---|
| Solution Architect | Pack K: re-check quiet window, cap and gap at dispatch; Temporal retries off on dispatch; replay tests. Pack C: Places call in BP, not PR. Settings: the approval-window shape; per-plan versus per-environment. FD-11 delivery (P9) |
| Enterprise Architect | ADR-015 amendment note (environment names, Demo self-hosted, price premise, Cloud wiring absent); decision on JWT-only for a no-secret worker versus ADR-049 mutual TLS |
| Security Architect and INST-007 | Accept the fetch worker boundary and NSG; the private-endpoint fallback for Content Safety |
| INST-015 | Independent negative tests (2.5), soft-delete read-back (3.4), Temporal restart and replay (1.7) |
| Quality | Tests listed in 3.3 and the fixture matrix (GC-R008) |

## 12. Stops And Not Decided

Not decided here, by design: JWT-only versus mutual TLS for the fetch worker; the approval-window key shape; the per-unit id format in the Thread Catalog; ZRS; NAT Gateway; the exact private-endpoint sub-resource and DNS zone for the Container Apps environment; whether the Content Safety kind supports a private endpoint (unverified). The FD-11 kill-switch delivery is ADR-063's proposal, not decided here. Stop and raise a blocker if any build lets the fetch worker reach the platform network or a secret, stores or serves a blob without a private path and an identity role, leaves soft delete on for the asset store, creates a placeholder provider secret, uses a Content Safety preview feature, or turns a workflow retry on for a publishing activity.

## 13. Author Review

Checked: every request has a decision, exact items, owner, dependencies and risk; every web-derived fact carries a status and date; repository facts were read on 2026-12-10; no file other than this one was created or changed; no code, Terraform or setting was written; no branch operation, host Python, `pip`, `pytest` or `terraform` was run. Limits of this review: no Azure query was made, no price was checked on a vendor page except where marked verified, and no private-endpoint behaviour was exercised. Submitted for Founder review; no merge or deployment is implied.
