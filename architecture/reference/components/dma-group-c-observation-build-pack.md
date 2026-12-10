# Group C Build Pack: Observation (`observe.read`)

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-c-observation-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (batch 2, pack C) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) section 8.1, TB-2, TB-12; [dma-mesh-decision-record.md](dma-mesh-decision-record.md) FD-10, FD-15, FD-19, FD-21, FD-22; [dma-group-a-skill-invocation-build-pack.md](dma-group-a-skill-invocation-build-pack.md); ADR-042; WC-199 |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | **`instagram.connected_media` is not reachable today.** The read code exists, but the Meta connect flow requests only three Page scopes (`MetaConnectionOptions.Scopes`, `src/business-platform/Services/MetaGraphClient.cs` line 17) and never `instagram_basic`, so no stored connection carries it. Treat the source as **"read code exists; needs the scope-extension step, owner re-consent and the tester app"**. Section 4 row corrected below. The extra permissions are `pages_read_engagement` or `pages_show_list`, plus `ads_management` or `business_management` when the Page role came through a Business Manager; Advanced Access needs App Review and Business Verification | IT Expert facts C1, C2 |
| U2 | **Business Discovery is an official route** for other professional accounts, but not a no-login read: it needs the owner's connected professional account and a reviewed `instagram_manage_insights`. No-login public reads and `facebook.page_public` stay unverified. 14.1 is answered in part | IT Expert facts C3, C4 |
| U3 | **The customer-named URL fetch runs in an AI Runtime route behind a private endpoint, never in PR or BP**, in an **egress-restricted app in its own Container Apps environment and subnet** (the shared subnet's network rules allow Internet outbound and cannot be restricted). It has no secrets; address validation lives in the app and the network rules are the backstop. Authentication from PR is a signed token, which departs from ADR-049's mutual TLS and needs the Enterprise Architect and Security Architect to accept it | ADR-063 section 3; Platform Architect request 2 |
| U3b | The Places call runs in Business Platform, not PR; the key is the registry row `provider-google-places` | Platform Architect 11.3 |
| U4 | Sources are provider-registry rows with `provider_kind: observation` and a `source_policy` | ADR-063 section 2 |
| U5 | GC-R015 passes against a fake client; the live path waits for the scope step | IT Expert facts C5 |
| U6 | Add requirement GC-R016: a registry row without the `instagram_basic` scope returns `scope_missing`, and the scope-extension step (own Work Component) is a prerequisite for any live Instagram read | this update |

## 2. The Finding That Shapes This Pack

Two parts of the mesh's "observation gateway" already exist, and one risk was missing.

- **The gateway already prices and reserves every external call.** `ConstitutionalToolGateway.call` in
  `src/trust-layer/ctg/gateway.py` refuses to run unless an `offering_authorizer` returns a Billing Engine reservation
  (`state: RESERVED`, `reservationId`, `requestDigest`), then runs `CE.ValidateAction`, writes evidence and translates errors.
  So the credit check of group M and the constitutional check are **already in the pipeline**; the observation tool only plugs in.
- **A public-read pattern already exists.** `YouTubePublicReadService` (WC-199) reads a public channel with the platform's own
  key from Key Vault, needs no sign-in, keeps nothing and cannot post, and `SocialCallLedger` counts every call against a daily
  budget and **refuses before the provider is contacted**.
- **New risk: server-side requests to addresses a customer gave us.** `site.audit` and competitor reads fetch URLs the owner or
  DMA names. Without controls that is a server-side request forgery path into the platform's own network. This pack closes it.

## 3. What Exists (verified 2026-12-10)

| Item | Where | Use here |
|---|---|---|
| Gateway pipeline | `ConstitutionalToolGateway.call(tool_name, args, session_ctx)` | The one way `observe.read` runs |
| Provider registry | ADR-042; BP `provider_configs` | One row per source |
| Public read with platform key | `src/business-platform/Services/YouTubePublicReadService.cs` (`IYouTubePublicReadService.ReadAsync`) | Reference implementation; becomes source `youtube.public` |
| Call ledger and budget | `src/business-platform/Services/SocialCallLedger.cs` | Reused for read counting and the per-tenant public budget |
| Public enrichment in DMA | `enrich_public_footprint` in `digital_marketing/operation.py` | Receives `facts` with `basis` in `PUBLIC_PAGE, GOOGLE_LISTING, REGISTRY, OPEN_DATA`; unchanged, now fed by this tool |
| Emulators | `src/digital-marketing-agent/mcp/discoverability`, `instagram`, `facebook`, `platform_analytics` | Replay fixtures only; not production sources |

## 4. Sources And Their Honest Status

The mesh reference lists nine sources. Only what can be built **without an outside gate** is in the first build. The status is from
the Go / No-Go register and the repository, not from the brainstorm.

| Source | Status | First build? | Note |
|---|---|---|---|
| `youtube.public` | Exists (WC-199) | Yes, wrap the existing service | Platform key; public counts only |
| `instagram.connected_media` | **Read code exists (WC-199); not reachable until the scope-extension step** (section 1a U1): `InstagramAdapter.ReadLatestAsync` and `IMetaGraphClient.ReadInstagramMediaAsync` read the media of the business account the **owner connected**; needs the `instagram_basic` scope (the tester app for named testers until Meta review) | Yes, wrap the existing adapter | This is how the Instagram posting rhythm of the profiling case is observed in the pilot: from the owner's own connection, not from a public read. Without a connection the rhythm is "not observed", never guessed |
| `google.place_public` | GO in the register (Places API with an API key) | Yes | Store `place_id` long-term; other content at most 30 days; no cross-customer comparison |
| `site.audit` | Feasible; own fetch of a public URL | Yes, behind the section 7 controls | Speed, pages, mobile, contact path; respects robots rules |
| `google.business_profile` | Needs the owner's connection and Google access approval | No | After Google review and a pilot profile older than 60 days |
| `meta.page_insights` | Needs the owner's connection and Meta App Review | No | Same |
| `instagram.public_profile`, `facebook.page_public`, `competitor.public` | **Unverified.** No official no-login read of an Instagram or Facebook profile is confirmed in the register | No | No scraping behind or around a login. Build only after a permitted official route is verified |
| `meta.ad_library` | Unverified (identity verification required for the Ad Library API) | No | Verify first |
| `search.local_results` | No provider chosen; a search data vendor is a technology choice with no ADR | No | Stop condition: Enterprise Architect decision before any build |

## 5. The Tool

### 5.1 Request (inside `ToolRequestV1.args`)

```json
{ "source": "google.place_public",
  "target": { "placeId": "ChIJ_rupali" },
  "question": "rating_and_reviews",
  "window": { "days": 90 },
  "freshness": { "maxAgeHours": 24 },
  "purpose": "customer_profiling" }
```

`source` is a registry key. `target` is validated per source (a place id, a handle, a public `https` URL). `purpose` is a
closed list recorded with the read.

### 5.2 Result (inside `ToolResultV1.data`, `untrusted: true`)

```json
{ "status": "ok", "observationId": "obs_4c1e", "observedAt": "2026-12-09T09:10:00Z", "fromCache": false,
  "facts": [ { "key": "rating", "value": 4.6, "provenance": "OBSERVED", "evidence": "places:ChIJ_rupali#rating",
               "retention": { "days": 30, "reason": "Google-derived data" } } ],
  "limitations": ["Reviews beyond the latest five are not returned"],
  "cost": { "rupees": 0.0, "reads": 1 } }
```

`status` is one of `ok`, `partial`, `needs_connection`, `source_unavailable`, `rate_limited`, `terms_blocked`, `read_budget_reached`. Facts are
small and tagged; a page is never returned whole. Free text from a page (a review, a bio) is returned as quoted evidence
with `untrusted: true` and never as an instruction (TB-12).

## 6. Behaviour Rules

| Rule | Value |
|---|---|
| Partial is honest | A down source returns what was read plus a limitation; DMA says "not enough information" and never guesses |
| One read, many skills | Results cached per relationship, source, target and parameters; a fresh cache hit costs nothing and says `fromCache: true` |
| Cost counted | Each read writes a cost line; the unit `observation.read.<source>` **must have a Thread Catalog entry before the source is enabled** (C-091, FD-15) |
| Read budget | Monthly per plan, from the reverse-journey estimate plus 50% (D6). The per-read rupee figure in the estimator is a **placeholder**; no default is set in code |
| Retention | Each fact carries its source's retention (Google-derived data 30 days; others per the registry row); an expired fact is not returned (`retention_expired`) |
| No cross-customer use | A competitor read is stored against the requesting relationship only, and the competitor's name is never shown to another customer (FD-22) |
| Terms | A read that would break a source's terms returns `terms_blocked` |
| Prompt-injection | Quoted text is delimited and flagged; the prompt composer (pack D) never places it in layers L1 to L4 |

## 7. Safe Fetching Of Customer-Named Addresses (site.audit, public URLs)

| Control | Rule |
|---|---|
| Scheme | `https` only; `http` is upgraded or refused |
| Address check | Resolve the host and **refuse private, loopback, link-local, multicast and cloud-metadata ranges** (including IPv6 and IPv4-mapped forms); re-check the address at connect time (no DNS rebinding) |
| Redirects | At most 3, each re-validated against the same rules |
| Limits | Body at most 2 MiB (placeholder), total time 10 seconds, no cookies sent, no credentials, fixed `User-Agent` naming WAOOAW with a contact address |
| Robots | Fetch `robots.txt` first and honour it |
| Egress | The fetcher runs in a worker with an egress policy that blocks the platform's private network; it has no secret in its environment |
| Content | Only text and HTML are parsed; scripts are never executed; at most 200 facts are returned |

## 8. Classes And Files

| Class | File | Responsibility |
|---|---|---|
| `ObservationToolHandler` | `src/professional-runtime/tool_handlers/observation.py` (new, pack A handler) | Validates `args`; checks cache; calls the gateway with tool `observe.read` |
| `ObservationSourceRegistry` | `src/professional-runtime/observation/registry.py` (new) | Reads registry rows: source key, access, cache TTL, retention, terms, status, Thread Catalog unit |
| `SourceAdapter` (Protocol) and adapters `PlacesAdapter`, `SiteAuditAdapter`, `YouTubePublicAdapter` | `src/professional-runtime/observation/adapters/` (new) | One per source; each returns normalized facts |
| `SafeFetcher` | `src/professional-runtime/observation/safe_fetch.py` (new) | Section 7 |
| `FactNormalizer` | `src/professional-runtime/observation/facts.py` (new) | Builds `facts[]`, retention, evidence reference |
| `ObservationCache` | BP table via internal route | Per relationship, source, target hash, `expires_at` |
| `YouTubePublicReadService` | `src/business-platform/Services/YouTubePublicReadService.cs` | Unchanged; adapter calls its internal route |
| `ObservationCallLedger` | `src/business-platform/Services/` (new, beside `SocialCallLedger`) | Counts reads per relationship and source against the plan's read budget; refuses before the provider |

Data (BP, row security by relationship): `observations(observation_id, tenant_id, relationship_id, source, target_hash, purpose,
observed_at, expires_at, status, cost_rupees)` and `observation_facts(observation_id, key, value_json, provenance, evidence_ref,
retention_days, expires_at)`; a purge job removes expired rows (as `SocialConnectionHealthRunner` purges snapshots).

## 9. Identity, Security And Privacy

Signed workload calls only. Source keys are platform-owned and live in Key Vault behind the registry; DMA never sees one. Reads of
Google-derived content follow the 30-day limit. No personal data beyond what the public source shows; nothing is read about an
individual who is not the business or a named competitor. Logs hold source, target hash, status and cost, never page content.

## 10. Errors

`needs_connection`, `source_unavailable`, `rate_limited`, `terms_blocked`, `read_budget_reached`, `retention_expired`,
`target_invalid` (422), `target_forbidden` (address check failed), `source_not_enabled` (the Thread Catalog or registry
row is missing).

## 11. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GC-R001 | `observe.read` runs only through `ConstitutionalToolGateway`; no source adapter can run without a `RESERVED` receipt | gateway test, Python Docker |
| GC-R002 | A source with no registry row or no Thread Catalog unit is `source_not_enabled` and makes no call | registry test, Docker |
| GC-R003 | A fresh cache hit returns `fromCache: true`, cost 0, and makes no call | handler test, Docker |
| GC-R004 | A down source returns `partial` or `source_unavailable` with a limitation and no invented fact | adapter test with a failing fake, Docker |
| GC-R005 | The read budget refuses before the provider is contacted and returns `read_budget_reached` | `ObservationCallLedger` test with PostgreSQL in Docker |
| GC-R006 | A Google-derived fact older than 30 days is not returned (`retention_expired`) and is purged | retention and purge test, Docker |
| GC-R007 | A competitor read is stored only against the requesting relationship; another relationship cannot read it | row-security test, Docker |
| GC-R008 | `SafeFetcher` refuses private, loopback, link-local, metadata and IPv4-mapped addresses, and a hostname that resolves to one, including after a redirect | fixture matrix test, Docker |
| GC-R009 | `SafeFetcher` enforces scheme, redirect count, size and time limits and honours robots rules | local test server in Docker |
| GC-R010 | Page text is returned as quoted evidence with `untrusted: true`; an injected instruction in a fixture page does not reach layers L1 to L4 | prompt-injection fixture test (C-062), Docker |
| GC-R011 | `site.audit` returns facts only (no page body) and at most 200 facts | adapter test, Docker |
| GC-R012 | The tool result and logs contain no key, token or vault path | secret-pattern scan, Docker |
| GC-R013 | Sources marked unverified in section 4 are not selectable in any environment | registry test, Docker |
| GC-R014 | Profiling replay: public presence read (Places and site audit fixtures) feeds `enrich_public_footprint`, and a Said-versus-Observed gap appears with both facts | acceptance replay, Docker |
| GC-R015 | `instagram.connected_media` reads only the owner's connected account, returns `needs_connection` without one and `scope_missing` without `instagram_basic`, and returns posting rhythm facts (count and dates) tagged `OBSERVED` | adapter test with a fake Graph client, Docker |
| GC-R016 | A connection without the `instagram_basic` scope returns `scope_missing`; the scope-extension step is a prerequisite for any live Instagram read | adapter test, Docker |

## 12. Conformance Cases Carried Unchanged

Level 1 cases 1 (owner says weekly, the read shows 3 posts in 90 days: both facts stored, tagged Said and Observed), 2
(competitor profile is private: partial result with a limitation, no guess) and 3 (Google data older than its retention limit:
expired and not returned) are GC-R014, GC-R004 and GC-R006. Cases 1 and 2 use fixtures until a permitted source for those
profiles is verified.

## 13. Rollout And Rollback

Setting `dma_observation_sources` (the list of enabled sources, empty by default). Stage 1 on Demo with fixtures and fakes. Stage 2 with live `google.place_public`
and `site.audit` on a pilot owner's own business, only after the Founder starts it and the Thread Catalog units exist.
Rollback: flag off per source; cached rows expire by retention; no migration needs undoing.

## 14. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 14.1 | Which permitted official route exists for Instagram and Facebook public reads (and competitor reads)? Until verified they are not built | Enterprise Architect with the Founder's long-lead playbook |
| 14.2 | Search data vendor for `search.local_results`: a technology choice with no ADR | Enterprise Architect |
| 14.3 | Per-read cost and the monthly read budget per plan | Business Architect from the estimator; not set in code |
| 14.4 | Fetch size, time and fact limits are placeholders | Platform IT Expert after the first fixture run |

Stop and raise a blocker if a design scrapes behind a login, fetches an unvalidated address, lets page text act as an
instruction, or reads another customer's data.

## 15. Done Oracle

Pack C is built when GC-R001 to GC-R014 pass in Docker at the recorded head, the `SafeFetcher` matrix is green, no unverified
source is selectable, the Thread Catalog units exist for the enabled sources, and a profiling replay shows Said and Observed
facts side by side. Nothing is deployed without a separate Founder start.
