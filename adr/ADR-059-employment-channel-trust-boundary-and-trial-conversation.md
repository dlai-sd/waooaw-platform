# ADR-059 - Employment Channel Trust Boundary And Trial Conversation

**Status:** PROPOSED - awaiting Founder acceptance (the Founder reviews through the pull request)
**Date:** 2026-11-29
**Decision owner:** Enterprise Architecture (INST-004)
**Authorization:** Founder-requested focused architect call for WC-181 R001 and R002, 2026-11-29, after the second Demo Trial walk (deployment run 46234061899); WC-181 stop condition "a new trusted workload is added without an Enterprise Architect decision recorded here"
**Work Contract:** WC-181 (R001, R002); later steps may need their own contract
**Constitutional basis:** C-002, C-003, C-005, C-023, C-034, C-049, C-059, C-063, C-065
**Drivers:** AD-004 (Multi-Tenant Data Isolation), AD-009 (Security by Design), AD-013 (Conversational Configuration Completeness)
**Preserved decisions:** ADR-046 (and Amendment 1), ADR-049, ADR-051, ADR-052, ADR-057, ADR-058; `agent-experience-platform-architecture.md` sections 6.3, 6.6, 6.8
**Clarifies:** ADR-046 sections 3.2 and 12.2 D4, D5, D9; ADR-057 rule 3 (where the manifest comes from)

## Plain-language summary (for the Founder)

A customer who starts a Trial today gets no workspace and cannot send a first message, because the platform cannot reach the
marketing agent's description of itself, and nothing lets a Trial customer talk to the agent without first completing steps
that only a paid Hire can finish. This decision gives the platform one private, locked connection to the marketing agent, and
lets every Trial customer talk to the agent about their business and first goal, while anything that could post, spend or touch
their accounts still needs the customer's own approval.

## Context (verified in code on 2026-11-29)

R001 (no workspace) and R002 (cannot send) were reported with the causes below. Each was checked in the repository; **where
the code differs from the report it is stated**.

1. **Confirmed.** `src/business-platform/Program.cs` line 1056 reads `AgentAdapters:EmploymentBaseUrl`. No Terraform, compose
   or appsettings file sets it, so `IAdmittedExperienceManifestSource` and `IEmploymentCommandOwnerGateway` fall back silently to
   `Unconfigured*`. The command gateway also needs `BillingEngine:RelationshipWorkspaceBaseUrl`, which Terraform already sets for
   the Business Platform (the "WBE URL" is not missing).
2. **Confirmed.** `digital_marketing/service.py` builds `create_service_app()` with no `employment_semantics` and no
   `employment_authorizer`, so `/internal/v1/employment-interface/manifest` can only answer 503. **Added:** the app is plain
   HTTP uvicorn on 8443 (not the mutual TLS that ADR-049 describes), and `DmaEmploymentSemantics` needs four relationship-context
   providers (selected skills, plan context, material-change context, performance) that the adapter, which holds no relationship
   state, cannot supply. Only `manifest()` needs none of them.
3. **Confirmed.** `wid_workloads` in `workload-identity.tf` lists four workloads and the DMA container (`ca-demo-dma`, member
   `agent-runtime-adapter-digital-marketing`) has no credential, no private listener and trusts only the Professional Runtime
   through `X-WAOOAW-Workload-URI` plus a bearer secret. `require_employment_caller` in `runtime_contract/http.py` is defined and
   referenced by no route (confirmed unused). **Added:** the workload registry already has a server-only `domain-adapter-dma`
   identity, **and also a generic `domain-adapter` identity (`domain-adapter/generic`, audience `urn:waooaw:service:domain-adapter`)
   that carries all six employment route grants.** ADR-046 section 3.2 prohibits a generic "any domain adapter" audience or grant;
   the registry loader's guard (`identity_path.endswith("domain-adapter")`) does not catch `domain-adapter/generic`. The Business
   Platform calls the generic target today.
4. **Confirmed, with detail.** No Python adapter verifies a workload-identity envelope. The Professional Runtime, billing engine
   and AI runtime each carry their own copy of `runtime_workload_credentials.py` and `mtls_protocol.py` (the AI runtime copy
   already differs).
5. **Manifest source.** `DomainAdapterExperienceManifestSource` caches only successful reads, and collapses every non-200
   (outage, wrong version, authorization failure) into "manifest unavailable". `EmploymentWorkspaceOptions.ResolveBinding` picks the
   highest bound manifest version; the "latest approved manifest wins" rule is a Founder decision recorded only in a code
   comment, not in ADR-057, which says only "derived from the admitted agent version's manifest". `appsettings.json` binds
   `DIGITAL_MARKETING_LOCAL_SERVICE` 1.0.0 to manifest 1.2.0, which the adapter's `MANIFEST_VERSION` matches.
6. **R002 is larger than reported.** Send is disabled without a skill (`ConversationExperience.tsx` line 795) and
   `GET /evaluation` lists only `RelationshipSkillConfigurations` rows. The only production writer found is
   `RelationshipConfigurationService.SaveSkillAsync`, called from the **Hire** setup endpoint; Trial admission
   (`RelationshipTrialService`, `CustomerEngagementAdmissionService`) writes none. **Even with a skill row, the send path would
   still fail:** `OperationalMandateResolver.ResolveCoreAsync` also requires an accepted contract, a Decision Space snapshot, an
   ACTIVE goal with a VERIFIED goal decision for that skill, a context confirmation, a skill-decision revision, an active runtime
   binding and an admitted skill-manifest entry. Trial admission seeds none of these (they are customer acts in the Hire setup).
   The Professional Runtime already has a deterministic, no-model, no-spend Trial reply (`trial_induction.py`, WC176-R009)
   for `TRIAL`/`TRIAL_ACTIVE` mandates with no conversation operation; nothing reaches it because no mandate can be issued.
   Tests seed messages with the invented skill id `INDUCTION`, which no admission declares.

## Decision (proposed)

### A. Trust boundary: Business Platform to domain adapter

1. **The Digital Marketing agent becomes a registered workload-identity workload, with one private mutual-TLS listener.**
   Identity `spiffe://<trust_domain>/workload/domain-adapter/dma`, audience `urn:waooaw:service:domain-adapter:dma` (registry
   entry `domain-adapter-dma`, server authentication only, not a delegation signer). The listener is a supervised second
   listener in the same container on internal port **8444**, exposed only inside the Container Apps environment by the existing
   additional-port mechanism (ADR-046 D5); the container exits if either listener stops. It loads its credential bundle from
   Key Vault with its own managed identity into memory and hot-reloads it (ADR-046 D4). The Business Platform reaches it as
   `https://ca-<env>-dma:8444`; the certificate is checked by exact URI SAN, never by host name.
2. **Verification inside the adapter (all before any protected lookup, ADR-046 sections 3.2, 3.3, 5.1):** the peer chains to the
   environment trust bundle and its URI SAN equals the Business Platform identity exactly; the envelope signature verifies
   against a chain-verified Business Platform delegation key; envelope issuer equals the peer; audience equals the adapter's own;
   method, route template, operation, contract major and request digest match a registry grant `business-platform ->
   domain-adapter-dma`; expiry is at most 60 seconds; the envelope id is single-use; the envelope relationship equals the path
   relationship and, for the manifest route, the envelope's `manifest` expected version equals the requested manifest version.
   Tenant, actor and role come only from the envelope; no header is authority. The adapter keeps no cross-tenant cache and
   keys any replay or idempotency state by (tenant, relationship, key).
3. **Reuse of the bearer plus workload-URI route is rejected.** `X-WAOOAW-Workload-URI` is a caller-asserted claim, the bearer
   `PR_SERVICE_JWT_SECRET` is shared with the Professional Runtime (Business Platform holding it would let any holder impersonate
   the runtime to the adapter), and neither carries tenant, relationship, actor or purpose. ADR-046 section 8 and 12.1 items 1-3
   forbid exactly this on a governed route, and the manifest route is a governed route in the registry. An envelope without
   mutual TLS is also rejected (ADR-046 section 8, last row).
4. **Exact minimum, and nothing wider.** The Business Platform may call only these registry-granted routes on the adapter:
   `getEmploymentInterfaceManifest`, `getInductionRequirementSet`, `validatePlanCandidate`, `classifyMaterialChange`,
   `evaluateDependencyIsolation`, `getPerformanceAssessment`, the three domain-outcome routes already granted, and
   `probeServiceLink`. The six employment grants move from the generic `domain-adapter` entry to `domain-adapter-dma`; **the
   generic entry is deleted** and the registry guard is hardened to reject any identity path ending in `/generic` or a bare
   `domain-adapter`. A caller with a valid certificate gains no other route (default deny; reads do not imply commands).
5. **Employment routes are served only on the private listener.** A second application object holds only the employment router.
   The existing plain port keeps serving the Professional Runtime leg unchanged and serves **no** employment route (today it
   registers them behind an authorizer that is never supplied). The Professional Runtime leg staying on HTTP plus a shared
   bearer is a **recorded deviation from ADR-049** that this ADR does not widen and does not close; closing it needs a later
   contract and a second identity or listener.
6. **Routes that need relationship context.** In this decision only the manifest route is live. The other five employment routes
   are mounted but answer `503 DOMAIN_CONTEXT_UNAVAILABLE` (non-retryable, privacy-safe) until a later step defines how the
   Business Platform supplies the context, which must be inside the signed request (query or body bound by the envelope digest),
   never fetched or stored by the adapter. The Business Platform already maps owner failure to `UNKNOWN`, never success.
7. **Settings, in every environment definition (ADR-058 rule 5, contract-tested):**
   - Business Platform: `AgentAdapters__EmploymentBaseUrl = https://ca-<env>-dma:8444`; `BillingEngine__RelationshipWorkspaceBaseUrl`
     is already mapped. The Business Platform requests target `domain-adapter-dma` (a constant for the single admitted adapter;
     a per-agent-type target map is deferred until a second adapter is admitted).
   - Adapter: `WAOOAW_WID_SOURCE=keyvault`, `WAOOAW_WID_VAULT_URL`, `WAOOAW_WID_WORKLOAD=domain-adapter-dma`,
     `WAOOAW_WID_ENVIRONMENT`, `WAOOAW_WID_TRUST_DOMAIN`, `WAOOAW_WID_REFRESH_SECONDS=300`, `DMA_PRIVATE_PORT=8444`. The Business
     Platform identity is derived from the trust domain and registry; the `demo` default in `http.py` (`PR_WORKLOAD_URI`,
     `BP_WORKLOAD_URI`) is removed so a UAT or Production adapter cannot trust a Demo identity.
   - Terraform: `domain-adapter-dma` joins the issuer workload list through an explicit workload-to-member map (the member key
     stays `agent-runtime-adapter-digital-marketing`); the foundation module gains the empty `wid-bundle-domain-adapter-dma`
     slot; `wid_private_listeners` gains `8444`; the reader grants give the adapter's managed identity read on its own bundle and
     the trust bundle only. Business Platform owner-link probing adds the adapter.
8. **Start-up behaviour (ties to WC-181 R004, ADR-058 rule 4).**
   - A required address that is absent (`AgentAdapters:EmploymentBaseUrl` in any environment that offers Trial or Hire) **stops
     Business Platform start-up** and names the setting, never a value. A deterministic configuration error is not allowed to
     become a silent fallback.
   - An address that is present but whose peer is not reachable or whose credential is not yet loaded is a runtime state, not a
     start-up failure (the vault never gates start-up): the owner link reads `Unavailable`, health detail and the deployment
     verification say so, and the dependent family is `UNAVAILABLE` (ADR-046 D9).
   - The adapter exits at start-up if `WAOOAW_WID_SOURCE` is not `keyvault` in a cloud environment; with no loaded credential its
     private listener refuses every connection and its plain liveness stays up.
9. **Failure behaviour (ADR-046 sections 5.1, 5.3, 6).** Authentication or authorization failure closes or answers with a
   stable class and a correlation id only. The Business Platform treats every non-success as "owner could not supply", creates
   no workspace content, never refuses the Trial for it (WC180-R012: only a proven `NotDeclared` refuses), logs once per
   relationship and reason per hour, and self-heals on the next read (ADR-057 rule 4). Emergency Stop never routes through this
   channel.

### B. Manifest source and version binding

1. **Served from the adapter** that owns it: the immutable manifest embedded in the admitted artifact (image digest), returned by
   `GET /internal/v1/employment-interface/manifest?agentType&agentVersion&manifestVersion` on the private listener. Mutable
   repository text is never read at action time (specification section 13.1).
2. **Binding.** The Business Platform binds (agent type, agent version) to manifest versions in `EmploymentWorkspace:AdmittedManifests`;
   **the highest bound manifest version wins** (the Founder decision of 2026-11-29, now normative). A newer manifest adds a
   workspace version; it never rewrites version 1 (ADR-057 rule 3).
3. **Unknown version.** The adapter returns `409 application/problem+json` with `DOMAIN_EMPLOYMENT_VERSION_UNSUPPORTED` when type,
   version or manifest version differ from the one it holds. The Business Platform source distinguishes this from an outage
   (`MANIFEST_VERSION_UNSUPPORTED` versus `MANIFEST_UNAVAILABLE`), logs a `configuration_gap`, creates no content, and does not
   refuse the Trial. Because this is a deployment defect, not a customer fault, the deployment verification reads the manifest
   for every bound version from the live adapter and fails the deployment on a mismatch (ADR-046 D9(c)).
4. A successful read is cached for the process lifetime (immutable by version); failures are never cached.

### C. Trial conversation (R002)

1. **Invariant.** In a Trial a customer can always talk to the agent about their business and first goal, and **no skill with an
   external effect (a tool, a post, a spend, a provider or account action) is accepted without the customer.**
2. **The Trial conversation skill is derived, never stored as an acceptance.** A skill is a Trial conversation skill for a
   `TRIAL_ACTIVE` relationship iff all of these hold, fail-closed on any unknown:
   (a) the manifest `cadence` declares it with a trigger beginning `ON_INDUCTION` (the agent names its own induction skill);
   (b) the admitted `skillManifest` lists that exact skill version with an active runtime binding;
   (c) it declares no tool and every constitutional action is classified advisory (no external effect, no spend) in the
   Decision Consequence Map the manifest references;
   (d) the Trial binding is `ACTIVE` and unexpired, and the relationship is not stopped.
   For Digital Marketing this is exactly `CUSTOMER_PROFILING` 1.0.0. `MARKET_RESEARCH_AND_MATURITY` (declares a tool),
   `CONTENT_STRATEGY_AND_CALENDAR`, publishing and every paid skill still need the customer's acceptance. If none qualifies, the
   conversation says so honestly ("this professional cannot take messages in your Trial yet", with a reason code) instead of
   showing a disabled Send with no explanation (C-049).
3. **No new database state.** The Trial conversation skills are computed by one Business Platform `ConversationSkillCatalogue`
   from the admission content, the manifest declaration and the lifecycle. The authoritative evaluation `skills` list stays the
   customer's decisions only, so Plan and Operations never read a default as an acceptance. A new field `conversationSkills`
   carries `{skillId, skillVersion, basis}` with `basis` of `CUSTOMER_ACCEPTED` or `TRIAL_ADVISORY_DEFAULT`; the web
   `skill-decisions` route returns the union to the composer. The WhatsApp skill resolution uses the same catalogue (one rule
   for every channel, ADR-052).
4. **Trial advisory mandate.** For a `TRIAL_ACTIVE` relationship and a Trial conversation skill, the mandate resolver issues a
   mandate in a distinct `TRIAL_ADVISORY` profile: mode `TRIAL`, permitted actions only the skill's advisory actions, every
   other action excluded, and the existing requirement for a Constitutional Engine decision and evidence per send unchanged. It
   does **not** require the contract, Decision Space, verified goal or skill decision that only the customer's Hire setup
   creates, and it never fabricates them (revision counters are honestly zero). A goal stated in conversation stays a proposal
   with provenance `INFERRED_PENDING_CONFIRMATION` (specification section 5.3); it never becomes a goal decision. The profile is
   unavailable for `ACTIVE` (Hire) relationships, for a skill that is not a Trial conversation skill, and after the Trial ends
   or is stopped.
5. **What Send requires.** A non-empty draft and one selected conversation skill (preselected when there is exactly one); the
   server re-derives the skill and refuses a skill the client names that is not in the derived set. Layered containment already
   present: the mandate carries advisory actions only, the billing engine's Trial grant is free local classification only, the
   Professional Runtime Trial path is deterministic with no model and no paid call, and the adapter's induction turn declares no
   side effects.
6. **What the customer still must accept** (unchanged): the contract, the Decision Space and budget, the verified goal, every
   skill with a tool or effect, credentials and integrations, and every plan and publication approval.

## Alternatives Considered

| Alternative | Decision |
|---|---|
| A1. Adapter as a workload-identity workload with a private mutual-TLS listener | Accepted: the only option that meets ADR-046 sections 3 and 8 |
| A2. Reuse the bearer plus `X-WAOOAW-Workload-URI` route for the Business Platform | Rejected: caller-asserted identity and a shared secret on a governed route (ADR-046 12.1) |
| A3. Verify only the signed envelope, no mutual TLS | Rejected: ADR-046 section 8 (envelope becomes a bearer token) |
| A4. Business Platform calls the adapter through the Professional Runtime | Rejected: makes the execution owner a proxy for relationship and manifest truth (ADR-051 section 6) and a confused deputy |
| A5. Keep the generic `domain-adapter` identity | Rejected: ADR-046 section 3.2 prohibits generic adapter audiences and grants |
| A6. Copy the manifest into Business Platform configuration | Rejected: the adapter owns the manifest; a copy drifts from the admitted artifact |
| C1. Write an `ACCEPTED` skill row at Trial admission | Rejected: a platform default would read as a customer acceptance everywhere that table is read; needs a migration |
| C2. Let the Trial customer pick any skill, or accept all skills at admission | Rejected: accepts effects without the customer |
| C3. Seed contract, Decision Space and goal for the Trial | Rejected: fabricates customer acts and weakens governance |
| C4. Remove the skill requirement from Send | Rejected: the skill binds mandate, evidence and cost; the requirement stays, the Trial gets a legitimate skill |
| C5. Use the invented skill id `INDUCTION` | Rejected: not an admitted skill; no runtime binding |

## Consequences

**Positive:** a Trial customer gets a workspace and a first conversation without any customer act that belongs to Hire;
adapter calls become attributable to an exact workload and tenant-bound; the same rule serves web, WhatsApp and mobile.
**Negative:** a fourth copy of the credential-verification code unless the extraction below is done; the adapter container now
runs two listeners and a credential holder; the Trial advisory profile is a new, narrow authority path that must be proven
unusable for Hire.

| Risk | Control |
|---|---|
| Verification code drifts from the Professional Runtime copy | The adapter-side library is extracted unchanged into `runtime_contract`; a contract test compares it with the runtime copy; consolidating the existing copies is a named later step |
| Trial advisory profile used outside a Trial | Profile gated on `TRIAL_ACTIVE` plus an active unexpired Trial binding; negative tests for Hire, expired and stopped |
| An advisory classification is wrong (an effect classed advisory) | Fail closed on unknown; classification comes from the manifest-referenced consequence map; a fitness check lists the derived set per agent |
| Process-local replay store with several adapter replicas | The routes served first are idempotent reads of immutable data; a shared replay store is required before any state-changing adapter route is enabled |
| The Professional Runtime leg stays on HTTP plus a bearer | Recorded deviation from ADR-049; not widened; follow-up contract |
| First deployment has no credential yet | The leaf issuer runs every 30 minutes; the owner link reads `Unavailable` and the workspace self-heals; deployment verification states the order (ADR-046 D9) |
| Start-up refusal on a missing address takes the platform down | Deterministic and found by the contract test and the release gate before deployment, never discovered live |

## Architecture Fitness Checks

| ID | Check |
|---|---|
| F1 | The adapter refuses an employment call with: no client certificate; a Professional Runtime certificate; a wrong URI SAN; a bearer plus workload-URI header only; a wrong audience, route, operation, digest or relationship; an expired or replayed envelope |
| F2 | The adapter's plain port serves no employment route |
| F3 | The registry contains no identity whose path ends in `/generic` or is a bare `domain-adapter`; every employment grant targets `domain-adapter-dma` |
| F4 | Every Business Platform address read from configuration is mapped in every environment; `AgentAdapters__EmploymentBaseUrl` is mapped and leaves the known-gap list |
| F5 | Starting the Business Platform without the employment address fails, naming the setting and no value; with it set and the adapter down, the owner link reads `Unavailable` and start-up succeeds |
| F6 | After a Trial admission with the adapter reachable, workspace version 1 exists (ADR-057 F1) and the manifest was read through the private listener |
| F7 | An unsupported manifest version yields `MANIFEST_VERSION_UNSUPPORTED`, no content, the Trial intact, and a failed deployment verification |
| F8 | For Digital Marketing the derived Trial conversation set is exactly `CUSTOMER_PROFILING`; a skill with a tool is never derived; a Hire relationship never receives the advisory profile |
| F9 | A Trial customer can send a first message and read the reply; no external-effect row, spend, publication or provider call results |
| F10 | Two tenants never see each other's workspace, skills or messages through this channel |

## Implementation Sequence (each step independently testable, Docker only)

1. **Registry.** Re-target the six employment grants to `domain-adapter-dma`, add `probeServiceLink`, delete the generic entry,
   harden the loader guard. Test: registry loader unit tests including a `domain-adapter/generic` rejection; existing issuer tests.
2. **Adapter verification library** in `runtime_contract` (peer authentication, envelope verification, hot-reload credential
   holder, mutual-TLS protocol), extracted unchanged from the Professional Runtime, with a drift test. Test: positive and the F1
   negative matrix using the repository's fixture credentials.
3. **Adapter employment application and entrypoint.** A second application with only the employment router and
   `DmaEmploymentSemantics` (manifest live, other routes `503 DOMAIN_CONTEXT_UNAVAILABLE`); remove the `demo` URI defaults;
   `cryptography` pinned in the image; supervised two-listener entrypoint. Test: F1, F2, container start with and without
   credentials.
4. **Business Platform source and start-up.** Target `domain-adapter-dma`; the manifest source distinguishes outage,
   authorization failure and unsupported version; required-address start-up check; add the adapter to owner-link probing. Test:
   unit tests for each outcome (F5, F7) against a fake adapter.
5. **Terraform, compose and contract test.** Workload-to-member map, foundation slot, listener port, adapter environment,
   `AgentAdapters__EmploymentBaseUrl`, compose parity, deployment verification (link probe plus manifest read per bound version).
   Test: the configuration contract test (F4), `terraform validate` and plan in Docker, and a fault-injection run (omit the
   address, omit the slot, wrong version) that must fail visibly.
6. **Conversation skill catalogue** with the derivation rule (C.2). Test: unit tests for the F8 cases and for each failed
   condition (no declaration, tool present, unknown action, expired Trial, stopped relationship, no binding).
7. **Trial advisory mandate profile.** Test: a Trial mandate with advisory actions only; Hire, expired Trial, a non-derived
   skill and a missing Constitutional Engine decision are refused; the Professional Runtime accepts the profile (contract test
   against its mandate validation). If the runtime requires non-zero revisions, the profile is adjusted without fabricating
   customer evidence.
8. **Evaluation field, web route and composer.** `conversationSkills`; the web route returns the union; the composer shows the
   honest empty state; server re-derivation on send. Test: controller tests, the existing `relationship-skill-decisions` route
   test, composer component tests.
9. **End-to-end Trial test** (below) in the acceptance harness.
10. **Founder-started Demo deployment and live read-back** (below).
11. **Later, named, not part of this decision:** relationship-context routes (step 6 of section A), the Professional Runtime
    leg to mutual TLS (ADR-049), a per-agent-type adapter target map, consolidation of the Python verification copies.

## Acceptance Tests That Model The Live Scenario

| Test | Fails unless |
|---|---|
| Trial end to end (real Business Platform, Professional Runtime, adapter, Postgres) | a synthetic customer registers, starts a Trial, a workspace version 1 exists, the conversation reads as empty (R003), `conversationSkills` is `[CUSTOMER_PROFILING]`, a first message is **sent and a reply from the adapter's induction turn is stored and visible**; this test fails if the skill list is empty or Send is disabled |
| Same journey in the browser harness (ADR-054, three-witness oracle) | the screen shows Send enabled and the reply; the platform record shows a message with skill `CUSTOMER_PROFILING` and Trial mode; the sandbox witness shows no provider call, no spend, no publication |
| Trial cannot take effect | selecting `MARKET_RESEARCH_AND_MATURITY` or any skill outside the derived set is refused by the server |
| Hire isolation | a Hire relationship without its own acceptances gets no advisory profile |
| Channel trust | the F1 matrix against the real private listener, including a plaintext attempt and a Professional Runtime certificate |
| Tenant isolation | tenant B never sees tenant A's workspace, skills, messages or adapter replies (F10) |
| Start-up | F5 both ways |

## Needs A Founder-Started Deployment To Prove

- The leaf issuer publishes a bundle for `domain-adapter-dma` and the adapter loads it (`source=keyvault`, at least 16 hours remaining).
- The additional internal port on the adapter app is applied and the Business Platform link probe succeeds.
- The Business Platform reads the manifest through the private listener (adapter log `service_auth decision=allow`), and a new
  throwaway Trial customer gets workspace version 1 with no `employment_workspace_not_created` warning.
- The first message is sent and answered on Demo with a synthetic customer, then the customer is deleted.
- The first deployment may leave the adapter link `Unavailable` for up to 30 minutes until the first leaf issuance; this is the
  expected ordering, not a failure.

## Reversibility

Before acceptance this ADR may be rejected or amended with no runtime effect. After acceptance, the adapter listener and the
derived Trial skill are additive; removal returns to the current state (no employment channel, no Trial conversation) and
requires a superseding ADR naming the customers affected.

## Decisions Not Made Here

How the Business Platform supplies relationship context to the five context-bearing adapter routes; the Professional Runtime leg
to the adapter (ADR-049 conformance); the shared replay store; consolidation of the Python verification copies; Hire pricing
publication (WC-181 R009); advisory classification of skills for agents other than Digital Marketing (each agent's consequence
map supplies it).

## Implementation Boundary

This ADR authorizes no code, configuration, Terraform, secret or deployment change. Implementation requires the WC-181 contract
(R001, R002) and a Founder-started deployment for live proof. It adds no constitutional state to C-034 and weakens no trust rule.
