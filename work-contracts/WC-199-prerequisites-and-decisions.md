# WC-199 Prerequisites Checklists, Operating Notes And Recorded Decisions

Companion to [WC-199](./WC-199-generic-social-platform-connections.md). It delivers WC199-R017 (a checklist per platform), records the WC199-R018 rule and the Founder decisions adopted for the build (D1 to D4, WC199-R020). The contract itself is not changed.

Provider facts below come from the author's knowledge and the research recorded in the contract; each marked *re-check* must be confirmed on the provider's own page before the step is relied on. Durations are rough and set by the provider, not by WAOOAW.

## What a customer does, on every platform

Press **Connect**, pick the account on the provider's own screen, click **Allow**. About one minute, no technical step. Everything below is one-time platform setup by the Founder or the implementing office.

## Redirect addresses (same pattern for every platform)

| Platform | Redirect address on Demo |
|---|---|
| Facebook and Instagram | `https://cp.demo.waooaw.com/api/provider-connections/meta/callback` |
| YouTube | `https://cp.demo.waooaw.com/api/provider-connections/youtube/callback` |
| LinkedIn | `https://cp.demo.waooaw.com/api/provider-connections/linkedin/callback` |

Production uses the same paths on the production customer address.

## Facebook and Instagram (Meta) - released by WC-149, read added by WC-199

| Item | Detail |
|---|---|
| App registration | One Meta developer app, already held as the `meta` provider credential (`{"appId","appSecret"}`) |
| Scopes today | `pages_show_list`, `pages_manage_posts`, `pages_read_engagement` |
| Needed for Instagram reads | `instagram_basic`, which the WC-149 connection did not request. Until it is added and approved, an Instagram test says so in plain words and never marks the Facebook connection broken. *re-check* |
| Needed for view counts | `read_insights`. Page posts show likes, comments and shares without it; views stay hidden (null, never zero) |
| Review | Meta App Review for any scope beyond the app's own admins and testers. *re-check* |
| Test accounts | A Founder-owned Facebook Page, and an Instagram business account linked to it |
| Expected duration | Days to weeks for review. *re-check* |

## YouTube (Google)

| Item | Detail |
|---|---|
| App registration | Google Cloud project `waooaw-project`: YouTube Data API v3 enabled, OAuth client of type Web application. Held as the `youtube` provider credential (`{"clientId","clientSecret"}`) |
| Scope | `youtube.readonly` only. Posting would be `youtube.upload`, a separate permission with its own verification and video |
| Public read | A WAOOAW API key held as the `youtube-api` provider credential (tested against `videoCategories` with the `x-goog-api-key` header) |
| Consent screen | Branding verified. Home page, privacy and terms currently point at the Demo site; Google's reviewers may prefer a public production address *re-check* |
| Verification | Submit with the scope justification, the privacy page Google section (2.4) and an unlisted demo video that shows the unverified-app screen, the consent screen with the client id in the address bar, Connected, Test connection, and Disconnect |
| Until verified | Customers outside the test list see Google's unverified screen and are capped (about 100 users in total) *re-check*. Set `ProviderConnections__YouTube__VerificationRecorded=false` to hide Connect for customers (the WC199-R016 gate) |
| Quotas | Default 10,000 units a day for the project; a read costs a few units, an upload costs about 1,600 *re-check*. The per-connection budget is 200 calls a day |
| Test accounts | A Founder-owned Google account with a YouTube channel that has at least one video |
| Expected duration | Weeks for sensitive-scope verification *re-check* |

## LinkedIn

| Item | Detail |
|---|---|
| App registration | A LinkedIn developer app, held as the `linkedin` provider credential (`{"clientId","clientSecret"}`) |
| Products | **Sign In with LinkedIn using OpenID Connect** and **Share on LinkedIn** (self-service). Scopes `openid`, `profile`, `w_member_social` |
| Not available | Reading post numbers needs LinkedIn partner programmes. The adapter therefore declares no read capability, and the card says so in plain words. Refresh tokens are partner-only; access lasts about sixty days, so the health job warns seven days ahead and asks for a Reconnect |
| Switch on | Set `ProviderConnections__LinkedIn__Offered=true` and `ProviderConnections__LinkedIn__RedirectUri` only after the products are approved on the app |
| Test accounts | A Founder-owned LinkedIn profile. Research the current LinkedIn product terms before release *re-check* |
| Expected duration | Share on LinkedIn is usually quick; partner programmes take much longer *re-check* |

## Settings on the Business Platform

| Setting | Default | Meaning |
|---|---|---|
| `ProviderConnections__YouTube__RedirectUri` | empty | Google redirect address |
| `ProviderConnections__YouTube__VerificationRecorded` | `false` | Offer YouTube Connect to customers |
| `ProviderConnections__LinkedIn__RedirectUri` | empty | LinkedIn redirect address |
| `ProviderConnections__LinkedIn__Offered` | `false` | Offer LinkedIn Connect to customers |
| `SocialConnections__HealthEnabled` | `true` | Daily renewal and check pass |
| `SocialConnections__HealthIntervalMinutes` | `360` | How often the pass runs (connections are checked about daily) |
| `SocialConnections__SnapshotRetentionDays` | `90` | Decision D2 |
| `SocialConnections__PublicReadsPerDay` | `30` | Public YouTube reads per customer per day |

## Third-party MCP servers (WC199-R018)

No third-party MCP server runs inside the WAOOAW trust boundary. WAOOAW's own adapters are the default. A third-party server may only ever sit behind the broker as one more adapter, and only after a recorded security review: where it runs, what data it sees, how the customer's credentials reach it, and its licence. None has been reviewed, so none is used.

## Decisions adopted for the build (Founder, 2026-12-06: "go full throttle")

These were adopted from the contract's own suggestions so the build was not blocked. The Founder may change any of them later.

| Id | Decision | Where it shows |
|---|---|---|
| D1 | Under Emergency Stop only posting is blocked; Disconnect and tests still work | Posting goes through the agent operation service, which already refuses a stopped relationship; the connection service's test and disconnect do not check it |
| D2 | Performance snapshots are kept 90 days, then deleted (not summarised) | `expires_at` on each snapshot and `business.social_purge_expired()` |
| D3 | YouTube public read is shown to customers, labelled "public numbers only" | The YouTube card's lookup |
| D4 | Platforms beyond the four are decided from customer demand | A new platform is one adapter and one registration |

## What the build does not do

- It does not post to YouTube.
- It does not read LinkedIn post numbers.
- It does not summarise old snapshots, only deletes them.
- Connect for Facebook and Instagram stays on the WC-149 flow; the shared service reads, tests, checks and posts through it.
- Nothing here was proved with a real provider other than the YouTube proof of concept on Demo; the rest is proved against fake providers until Founder-owned test accounts are used.
