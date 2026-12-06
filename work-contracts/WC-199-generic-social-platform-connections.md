# WC-199 - Generic Social Platform Connections: Connect, Test, Fetch, Keep, Post, Measure

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-199 |
| Office | Platform IT Expert (INST-010), authoring |
| Status | **IMPLEMENTED IN FORWARD-FIX MODE, AWAITING FOUNDER REVIEW AND MERGE.** Written on the Founder's direction of 2026-12-06. The Founder authorized implementation in the implementing session ("go full throttle and implement as per strategy and story ladder", 2026-12-06) and chose forward-fix mode with a retrospective pull request. Decisions D1 to D4 were adopted from the author's suggestions so the build was not blocked and stay open to Founder change; see [WC-199-prerequisites-and-decisions.md](./WC-199-prerequisites-and-decisions.md). Not built: posting to YouTube, summarising old snapshots, an agent tool that reads stored numbers. Live proof on Demo exists for YouTube only |
| Founder assignment | Current conversation, 2026-12-06: "persisting login ... is key success in waooaw - without which anything we do in waooaw's DMA offering is pain in ass for customer"; "DMA understand business, creates themes, creates posts, create schedule, get it all approved from customer as per governance, now disruption is in posting and collecting insights performance metrics to act upon without involving a customer"; "I will connect to youtube using customer's google account, test connection, on success fetch latest 10 posts and performance as indication that it works, save record, logout and login and do same fetch calls on latest 10 posts"; "Customer will repeat for facebook, insta, linkedin etc ... easy to use interface and save credentials in customer safe / vault as per waooaw design and constitution"; "dont ask me to do any tech stuff, i am founder" |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). `ROADMAP.md` is not edited |
| Baseline | Branch `ib/199/forward-fix-wc195-198-demo-testing`, built on `main` at WC-198 |
| Related contracts | WC-149 (Meta account connection, Key Vault custody, `/connections` page), WC-174, WC-195 to WC-198 (workbench, Our Business, platform rows), ADR-021 (external platform OAuth token management), ADR-042 (provider registry and constitutional tool gateway), ADR-029 (provider strategy) |
| Requirement ledger | [WC-199-requirements.yaml](./WC-199-requirements.yaml) |
| Constitutional basis | C-023, C-042, C-048, C-049, C-059, C-063, C-083, C-084 |

## Why This Contract Exists

The digital marketing professional can already learn a business, propose themes, draft posts and a calendar, and ask the customer to approve. The break is the last mile: posting, and reading back how each post performed, without calling the customer in each time. That needs one durable, revocable permission per customer per platform, kept safely and renewed without the customer, and one governed way for the agent to use it.

Today each platform would need its own one-off code. This contract defines a single, reusable connection service so that the next platform is one adapter, not a new project.

## What Exists Today (verified in the repository)

| Area | Fact | Source |
|---|---|---|
| Meta connection | The customer connects a Facebook Page by authorization code flow; the Page token is written to Key Vault as `customer-connection-{id}` and read back only inside the publish call; statuses are CONNECTED, NEEDS_REPAIR and REVOKED; one text post can be published after an explicit approval | `src/business-platform/Services/ProviderConnectionService.cs`; WC-149 |
| Customer page | A `/connections` page with a same-origin proxy exists | `web/app/(application)/connections` |
| Operation hooks | The operation service lists connections and publishes through a connection interface; `platforms/{id}/test` exists as an operation route | `AgentOperationService.cs`, `AgentOperationController.cs` |
| Our Business rows | Each social platform has a present/not-present row only; nothing there connects or tests an account | `web/lib/workbench/model.ts` |

Gaps this contract closes: no reading of posts or performance, no renewal or health check, no relogin proof, no YouTube or LinkedIn, no platform-neutral adapter, no connection step inside Our Business, and no broker rule for the agent.

## Research Findings (read on 2026-12-06)

| Topic | Finding | Source and strength |
|---|---|---|
| YouTube public data | Public video data (titles, dates, view, like and comment counts) can be read with an API key and no customer sign-in | Google, YouTube Data API authorization guide - primary |
| YouTube private data and posting | Anything that changes data, and private analytics, needs OAuth with the channel owner's consent. Multi-factor sign-in on our side does not replace that consent | Same guide - primary |
| YouTube service accounts | Service accounts are not supported for the YouTube Data API; the owner must grant access | Third-party upload guides - secondary |
| Durable access | A refresh token (requested with offline access) lets the server obtain new short-lived access tokens without the customer; tokens must be stored securely; a user can revoke at any time | Google guide - primary |
| Verification | The YouTube read and upload scopes are sensitive; until Google verifies the app, an external app in Testing is limited to about 100 listed users and its authorizations expire after seven days | Third-party summaries - secondary; the 100-user and seven-day limits were not confirmed on a Google page and must be re-checked at implementation |
| Upload privacy | Videos uploaded from unverified API projects are no longer forced to private (change dated 2 November 2026) | Google YouTube Data API revision history - primary |
| Upload quota | An upload may have its own daily bucket separate from the general quota | Third-party guide dated 26 November 2026 - secondary, unconfirmed |
| MCP servers | Community YouTube MCP servers exist (for example about 40 tools covering upload, analytics and comments). They still need the owner's own Google credentials, so they save code but not the approval step. None was tested | GitHub listings - secondary |
| Facebook, Instagram, LinkedIn | Not researched in this contract. Facebook and Instagram follow WC-149 and ADR-021; LinkedIn access rules, which are expected to need partner approval, must be researched first in the implementing session | Honest gap (C-049) |

## Authority And Scope

### In scope

1. A platform-neutral **connection service** in the Business Platform with one adapter interface and a registry of adapters, extending the WC-149 connection records and Key Vault custody.
2. A generic **connect, test, verify-again, renew, disconnect** lifecycle with plain-words screens.
3. **Reading** the latest posts with their performance numbers, and **keeping** normalized snapshots for the agent's performance digests.
4. **Posting** through the broker with approval, idempotency and evidence.
5. A **broker rule** so the agent and any model never hold a token (ADR-042).
6. A **Connect your social accounts** section in Our Business, placed above Help me understand our business.
7. Phases: Facebook and Instagram first, then YouTube public read, then YouTube authorized, then LinkedIn.
8. A written **prerequisites checklist** per platform for the Founder to review.

### Out of scope

WhatsApp Business connections (WhatsApp has its own contracts); paid advertising accounts; customer-owned ad accounts (ADR-026 keeps WAOOAW-managed accounts as the only accepted paid-account model); running any third-party MCP server inside the platform; routing chat by the model registry; changing approval policy.

## Design Summary

1. **One lifecycle, many adapters.** Each adapter declares the capabilities it supports: connect, read posts, read performance, publish, renew, revoke. The screen, vault, health job, approvals and evidence code are shared and never change when a platform is added.
2. **Custody.** A token lives only in Key Vault, one secret per connection, read only inside the broker call, and never returned, logged, stored in the database, or shown to the agent or a model. A renewal writes a new secret version.
3. **Durable by design.** A scheduled job renews tokens before they expire and runs a light daily check. If authorization is gone, the connection becomes NEEDS_REPAIR and the customer gets one alert per connection per day with a single Reconnect button. Nothing is shown when all is well.
4. **Proof the customer can see.** Test shows the latest ten posts with date, a short excerpt and the numbers the platform gives. Verify again, after sign-out and sign-in, runs the same read and records that it worked without a new connect.
5. **Governed action.** Posting needs the customer's approval record, an idempotency key and the relationship not being under Emergency Stop. Every broker call is evidenced and counted against a per-connection budget that respects the platform's own quotas before the provider is called.
6. **Third parties.** WAOOAW's own adapter is the default. A third-party MCP server may only be an adapter behind the broker after a security review.
7. **Phases, each shippable alone.** P1 Facebook and Instagram on the WC-149 connection; P2 YouTube public read from a channel link using WAOOAW's own API key; P3 YouTube authorized for posting and private analytics once Google's app verification is recorded (until then the Connect button is absent, not broken); P4 LinkedIn when access is obtained.

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC199-R001 | One adapter interface declares the capabilities (connect, read posts, read performance, publish, renew, revoke) and a registry resolves an adapter by platform; adding a platform adds one adapter and changes no screen, vault, health, approval or evidence code |
| WC199-R002 | The connection record carries platform, account display name, granted capabilities, status (PENDING, CONNECTED, EXPIRING, NEEDS_REPAIR, REVOKED), last verified time and last failure code, and no secret; it is tenant-isolated like the WC-149 records |
| WC199-R003 | A credential is written only to Key Vault as one secret per connection, read only inside a broker call, and never appears in a response, log, database row, agent-visible object or model prompt; a renewal writes a new version |
| WC199-R004 | Connect is one flow for every platform: the customer sees in plain words what will be allowed, goes to the provider's own consent screen, returns through a same-origin callback with a single-use state, and the connection becomes CONNECTED |
| WC199-R005 | Test reads the account's latest ten posts with date, a short excerpt and the performance numbers the platform provides, shows them, and records the verified time; an authorization failure shows a plain reason and sets NEEDS_REPAIR |
| WC199-R006 | Verify again after the customer signs out and in repeats the read for the same connection without a new connect, and records the result as evidence |
| WC199-R007 | A scheduled job renews tokens before expiry and runs a light daily check; a failure sets NEEDS_REPAIR and raises at most one alert per connection per day; success shows nothing |
| WC199-R008 | Disconnect deletes the secret version, asks the provider to revoke where its API allows, marks the connection REVOKED, and lets the customer connect again |
| WC199-R009 | Posting goes through the broker with the customer's approval record and an idempotency key, returns the provider's post identifier, writes evidence, and is refused when approval is missing or the relationship is under Emergency Stop |
| WC199-R010 | A performance read returns normalized snapshots per post (never the provider's raw payload), stored in a bounded table with fetch time and retention, for the agent's digests |
| WC199-R011 | The digital marketing agent and any model reach a platform only through broker tools declared in its admission; each call is evidenced and counted against a per-connection budget |
| WC199-R012 | A per-platform quota guard refuses a call that would exceed the platform's published limit, before calling the provider, with a plain reason |
| WC199-R013 | Our Business shows a Connect your social accounts section above Help me understand our business, with one card per platform showing status, Connect, Test, Disconnect, last verified time and the latest ten posts; it works on a phone, is keyboard and screen-reader usable, and uses no technical words |
| WC199-R014 | The platform order is Facebook and Instagram, then YouTube public read, then YouTube authorized, then LinkedIn; each phase can be released and used alone |
| WC199-R015 | YouTube public read takes a channel link or handle, shows the latest ten public videos with public counts using WAOOAW's own API key from Key Vault, is labelled as public numbers only, and cannot post |
| WC199-R016 | YouTube authorized uses OAuth with offline access for posting and private analytics, keeps the refresh token in Key Vault, follows Google's quotas, and is offered only after Google's app verification is recorded as done |
| WC199-R017 | For each platform the author produces a written prerequisites checklist (app registration, verification or review, scopes, redirect addresses, test accounts, expected duration) for the Founder to review; implementation never depends on the Founder doing a technical step |
| WC199-R018 | No third-party MCP server runs inside the WAOOAW trust boundary unless it has passed a recorded security review and sits behind the broker as an adapter |
| WC199-R019 | Every adapter has unit tests against a fake provider; the Demo proof uses Founder-owned test accounts: connect, read ten posts, sign out and in, read again; no real customer account is used, and what is not proven is listed |
| WC199-R020 | The Emergency Stop behaviour for connections is recorded as a Founder decision before build: publishing is blocked, and the decision states whether reads, tests and disconnect still work |

## Inputs

- WC-149 connection tables, `ProviderConnectionService`, Key Vault secret naming `customer-connection-`, the Meta app held under the `meta` provider.
- ADR-021 and ADR-042 for token handling and the tool gateway.
- A Google Cloud project with the YouTube Data API enabled and an API key held in Key Vault (WAOOAW-owned, prepared by the implementing office).
- Provider test accounts owned by the Founder for the Demo proof.
- Production Key Vault access only through the existing private-network deployment path; nothing is entered by hand.

## Decisions For The Founder (before build)

| Id | Decision | Author's suggestion |
|---|---|---|
| D1 | Under Emergency Stop, may reads, tests and Disconnect continue? (R020) | Block posting only; allow Disconnect and tests |
| D2 | How long are performance snapshots kept? (R010) | 90 days, then summarized |
| D3 | Is YouTube public read shown to customers (P2), or used only as a quick proof? | Show it, labelled public numbers only |
| D4 | Which platforms beyond the first four are wanted, in what order? | After LinkedIn, decide from customer demand |

## Stop Conditions

- A change would store, log, return or display a token, refresh token, app secret or API key.
- A change would let the agent or a model call a provider without the broker, an approval record or an evidence record.
- A requirement would post anything without the customer's approval, or while the relationship is under Emergency Stop.
- A provider's terms or review requirements are not met for the phase being released.
- A customer or Founder would be asked to perform a technical step.
- Any real customer account would be used for testing.

## Definition Of Done

Docker web gate, Business Platform tests, and adapter tests against fake providers pass at the head recorded in the pull request body; the init files pass the idempotent init-chain lint and run; the Demo proof of R019 is recorded for the phase being released with Founder-owned accounts; the prerequisites checklists of R017 are delivered; author review at the exact head; Founder handoff. Implementation begins only after the Founder authorizes it in the current session and the requirement ledger validates against this file's digest.
