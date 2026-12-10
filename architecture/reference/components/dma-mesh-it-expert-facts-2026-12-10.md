# DMA Mesh: Platform IT Expert Verified Facts and Findings (2026-12-10)

**Office:** Platform IT Expert (Office 10, INST-010). **Session:** one pass, documents only, Founder-requested 2026-12-10.
**Fetch date for every outside fact below:** 2026-12-10 (UTC). **Branch:** `ib/210/dma-mesh-build-packs`. Nothing was committed, no code written,
no pack or record edited. This file answers review item CR-21 and feeds the two draft contracts beside it.

**Status labels.** VERIFIED: read on Meta's own current developer documentation on the fetch date. SECONDARY: stated on a Meta page that
is not the owning reference, or by a non-Meta source. UNVERIFIED: not found, or Meta's pages disagree; it needs a Demo proof or a Meta answer.
CODE: read in this repository on the fetch date.

**Session note (honesty).** One no-op host command `python3 -c "print(1)"` was run by mistake while probing a download; it touched nothing
and no host Python tooling was used for any check. No test was run (documents-only session).

## 1. Graph API versions (VERIFIED)

Sources: `developers.facebook.com/documentation/development/graph-api/changelog` (the old `/docs/graph-api/changelog/versions` page is a stale
copy that still lists v26.0 as latest), `.../changelog/version27.0`, `.../changelog/version26.0`, `/docs/graph-api/guides/versioning`.

| Version | Released | Available until | Note |
|---|---|---|---|
| v27.0 | 2026-11-04 | TBD (two years after v28.0 is released) | **Latest.** Meta's current examples use it |
| v26.0 | 2026-07-29 | TBD (rule gives 2028-11-04, derived, not stated) | |
| v25.0 | 2026-02-18 | 2028-07-29 | |
| v24.0 | 2025-10-08 | 2028-02-18 | |
| v23.0 | 2025-05-29 | 2027-10-08 | |
| v22.0 | 2025-01-21 | 2027-05-20 | Meta's table; the two-year rule from v23.0 would give 2027-05-29 |
| **v21.0** | 2024-10-02 | **2027-01-21** | **42 days after the fetch date.** The handover's date is correct |
| v20.0 | 2024-05-21 | 2026-09-24 | Already expired |

- **Rule (VERIFIED):** each version is guaranteed two years from release and "will no longer be usable two years after the date that the
  subsequent version is released". v21.0 = v22.0 release (2025-01-21) + 2 years = 2027-01-21.
- **After expiry (VERIFIED, quoted):** calls to an expired version "will be defaulted to the next oldest, usable version". Missing the date is
  therefore a silent behaviour change, not a hard outage, but it must be treated as a deadline. Meta's wording is odd ("next oldest");
  which version it picks is UNVERIFIED.
- **Unversioned calls (VERIFIED):** use the version set in the App Dashboard "Upgrade API Version" card. The repository versions its own calls.
- **Old versions (VERIFIED):** an app can call an older version only if it has called it before. A rollback target must be a version the app has used or a newer one.
- **Right version to move to: `v27.0`.** Reason: the newest version always has the longest life (it lives until two years after its successor),
  Meta's current Instagram publishing examples and limits are written against it, and the v26.0 and v27.0 changelogs read today contain no change to
  the calls the repository makes (oauth dialog, `oauth/access_token`, `me/accounts`, `{page}/posts`, `{page}/feed`, `{ig}/media` read). **Not
  verified:** the v22.0 to v25.0 changelogs were not read; the draft contract A has a requirement for that review. Fallback if the Founder wants
  an older, longer-settled line: `v25.0` (fixed end 2028-07-29). v27.0 is five weeks old; the Demo tester proof in contract A is the gate.
- **Other Graph pins found in the repository (CODE):** `infrastructure/terraform/phase2/modules/workload/provider-credentials.tf:52`
  hard-codes `"v21.0"` (so the C# default is not even the live value); `web/lib/marketing-server.ts:111` hard-codes
  `graph.facebook.com/v21.0/{pixel}/events` (Conversions API); `tests/pipeline/test_goal006_terraform_foundations.py:1821` asserts the literal.
  WhatsApp uses `Binding.ApiVersion` from its provider-binding secret (`WhatsAppCloudProviderAdapter.cs:486`); its value is UNVERIFIED (secret not read)
  and is outside contract A. The legacy trust-layer token URLs are unversioned.
- **Verify the pin that matters (CODE):** `MetaConnectionOptions.DefaultGraphVersion = "v21.0"` (`MetaGraphClient.cs:13`); `From()` silently falls back
  to it when the configured value is missing or malformed (`:29-42`); the setting key today is `ProviderConnections:Meta:GraphVersion`.

## 2. Instagram content publishing (Instagram API with Facebook Login, host `graph.facebook.com`)

Sources (all VERIFIED unless stated): `.../instagram-platform/content-publishing`, `.../instagram-graph-api/reference/ig-user/media`, `.../ig-user/media_publish`,
`.../ig-user/content_publishing_limit`, `.../ig-container`, `/docs/permissions` (reference page).

### 2.1 Flow and status

| Fact | Status | Detail |
|---|---|---|
| Create container | VERIFIED | `POST /{ig-user-id}/media` with `image_url` (image), `video_url` + `media_type=REELS` (reel), `media_type=CAROUSEL` + `children` (carousel). Returns `{id}` |
| Publish | VERIFIED | `POST /{ig-user-id}/media_publish` with `creation_id`. Returns `{id}` (media id). May also return `config_issue` (`CAPTION_NOT_ATTACHED`, `USER_TAGGING_FAILURE`) or `caption_add_on_attachment_status`: the post is live but part of the request was dropped; Meta says to reconcile, not treat as an error |
| Container status | VERIFIED | `GET /{container-id}?fields=status_code,status`. Values: `EXPIRED` (not published within 24 h), `ERROR` (`status` then holds the error subcode), `FINISHED`, `IN_PROGRESS`, `PUBLISHED`. Meta recommends polling once a minute for at most 5 minutes |
| Container lifetime | VERIFIED | Containers expire after 24 hours |
| Video is asynchronous | VERIFIED | A container id does not mean the upload worked; require `FINISHED` before publish |
| Is `media_publish` idempotent? | UNVERIFIED | Not stated. Keep the pack's "read status first; never call publish twice" rule |
| Permalink | UNVERIFIED | `media_publish` returns only the media id; permalink needs a follow-up read of the IG Media `permalink` field (not fetched today) |

### 2.2 Media rules

| Fact | Status | Detail |
|---|---|---|
| Image format | VERIFIED | **JPEG only** (MPO and JPS unsupported). Max 8 MB. Aspect ratio within **4:5 to 1.91:1**. Width 320 to 1440 px (scaled). sRGB (others converted) |
| Reel video | VERIFIED | MOV or MP4, no edit lists, moov atom first. H.264 or HEVC, progressive, closed GOP, 4:2:0. AAC audio. 23 to 60 fps. Max 1920 px wide. Aspect 0.01:1 to 10:1 (9:16 recommended). Video bitrate 25 Mbps max. Duration **3 s to 15 min**. File **300 MB** max. Reel cover: JPEG, 8 MB |
| Standalone feed video | UNVERIFIED | The publishing guide says `media_type` can be `VIDEO`; the `/media` reference lists only `CAROUSEL`, `REELS`, `STORIES`. Plan on `REELS` |
| Carousel | VERIFIED | Up to **20** images or videos. Children are containers created with `is_carousel_item=true`. Images are cropped to the first item's ratio (default 1:1). Reels cannot be carousel items. **Caption, location and user tags are not supported on children**: set caption on the carousel container |
| Caption | VERIFIED | Max **2,200 characters, 30 hashtags, 20 @ mentions** |
| Alt text | VERIFIED | Images only, up to 1,000 characters (single image or an image child) |
| AI disclosure | VERIFIED | `is_ai_generated=true` on the container (for a carousel only on the carousel container; on a child it errors). Relevant to platform-generated images |
| Stories | VERIFIED | Image or video, expire 24 h; not first scope |
| Collaborators | VERIFIED | Up to 3 usernames (feed image, reel, carousel) |
| URL rules | VERIFIED | ASCII-only standard URLs ("strongly recommended", else the request may fail) |

### 2.3 Limits

| Fact | Status | Detail |
|---|---|---|
| Posts per account per rolling 24 h | VERIFIED, **Meta pages disagree** | `media_publish` reference and the live `content_publishing_limit` example (`quota_total`) say **50**. The publishing guide says 100 in its "Rate Limit" section and 50 in its carousel section. Use 50 as the rule-set value and read `GET /{ig-user-id}/content_publishing_limit?fields=config,quota_usage` before publishing |
| Carousel counts as | VERIFIED | One post |
| Containers per account per rolling 24 h | VERIFIED | **400** |
| Pack cap `dma_daily_cap_instagram` | CODE | 2 (launch default) is far inside every figure above |

### 2.4 Must `image_url` be public, and for how long?

- **VERIFIED:** "We cURL media used in publishing attempts, so the media must be hosted on a publicly accessible server at the time of the attempt."
  The same sentence applies to `video_url` and `cover_url`. There is no upload path for images; only video has a resumable upload to
  `rupload.facebook.com` (from a local file or a public `file_url`), and only for apps using Facebook Login for Business.
- **UNVERIFIED:** how long it must stay fetchable; whether Meta fetches at container creation, at publish, or both; whether it retries or fetches more
  than once; whether the fetch comes from a fixed address range. Meta states none of these.
- **Consequence:** a URL that is "single use" and "expires in 15 minutes" (pack G section 4.3 step 2 and section 5) is an unproven assumption. See the corrections.

### 2.5 Permissions and access

| Fact | Status | Detail |
|---|---|---|
| Publish permissions | VERIFIED | `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`. Dependencies listed on the permissions page: `instagram_content_publish` needs `instagram_basic`, `pages_read_engagement`, `pages_show_list`; `instagram_basic` needs `pages_read_user_content`, `pages_show_list` |
| If the Page role came through a Business Manager | VERIFIED | Also `ads_management` or `ads_read` |
| User task on the Page | VERIFIED | The token's user must be able to `MANAGE` or `CREATE_CONTENT` on the Page linked to the Instagram professional account |
| Page Publishing Authorization (PPA) | VERIFIED | If the linked Page requires PPA, publishing fails until PPA is done; the app cannot detect it, so advise owners to complete it. A Page that requires two-factor needs the user to have done it |
| Token type | UNVERIFIED | The guide's table says a **Page** access token for Facebook Login; the reference pages say a **User** access token. The platform stores a Page token only (WC-149). Prove with a tester |
| `instagram_content_publish` App Review screencast | VERIFIED | Show creating a new photo post and publishing it to the business user's feed |
| What the platform requests today | CODE | `MetaConnectionOptions.Scopes` = `pages_show_list`, `pages_manage_posts`, `pages_read_engagement` only. **No `instagram_basic`, no `instagram_content_publish`.** `ProviderConnectionService.cs:304` stores exactly those three, so `ProviderCustodyConnectionInterface` (`AgentOperationPorts.cs:286` and `:321-327`; the file is under `Services/AgentOperation/`, not `Services/`) can never report `META_INSTAGRAM` for a connection made through the built flow |

## 3. Reading the business account's own media, and Business Discovery

| Fact | Status | Detail |
|---|---|---|
| Own media | VERIFIED | `GET /{ig-user-id}/media`: needs `instagram_basic` and (`pages_read_engagement` or `pages_show_list`); plus `ads_management` or `business_management` if the Page role came through a Business Manager. Returns at most the 10,000 most recent items; stories are not included (separate `/stories` edge). `media_url` is omitted for some videos (copyrighted audio) |
| Repository fields `id,caption,timestamp,like_count,comments_count` | SECONDARY | `like_count` and `comments_count` appear in Meta's Business Discovery examples; `caption` and `timestamp` were not re-read on the IG Media reference today. Hidden-like posts may omit `like_count` (not verified) |
| `{page}?fields=instagram_business_account` | SECONDARY | Standard way to find the linked account; not re-fetched today |
| Business Discovery | VERIFIED | Reads **other** Instagram professional accounts' public metadata and media through the owner's own Instagram account id and token: `GET /{owner-ig-id}?fields=business_discovery.username(x){followers_count,media_count,media{comments_count,like_count}}`. Permissions: `instagram_basic`, `instagram_manage_insights`, `pages_read_engagement` (+ `ads_management`/`business_management` for Business Manager roles). Age-gated accounts return nothing; personal accounts are out. Returned media cannot be read directly. It is **not needed for the owner's own media** |
| So is a "no-login" public read possible? | VERIFIED | **No.** Business Discovery needs the owner's connected professional account and a reviewed `instagram_manage_insights`. It is an official, permitted route for competitor and public-profile facts about other professional accounts only |

## 4. App Review and the tester app (VERIFIED)

- Business apps get **Standard Access** to all permissions automatically. Standard Access can be requested only from users who have a **role** on the app
  (Administrator, Developer, Tester) or are **Authorized App Testers** (a Facebook user without a role, invited by the app, who must be an employee or under an agreement and
  accepts the Platform Terms). While the app is in development, these users can grant any permission and all features are active for them.
- **App Review is required only if anyone without a role will use the app.** For that, **Advanced Access** per permission and feature, **Business Verification** (required for
  Advanced Access), possible data-handling questions, and an annual Data Use Checkup. A permission unused for 90 days must be re-granted by the user.
- **Tester limits:** most apps up to 50 testers; an app linked to a Business Manager with Business Verification up to a combined 500 analytics users and testers.
- **Submission limits:** 3 submissions in progress per developer and per business portfolio; 15 (developer) or 30 (portfolio) per rolling 30 days. Combine the permissions one use case needs into one submission.
- **Tester-app behaviour for publishing:** named testers can connect and grant `instagram_basic` and `instagram_content_publish` under Standard Access. UNVERIFIED: whether a post
  published by a development-mode app is visible publicly (assume yes and use only the Founder's own test account); that the tester's Instagram account must be a professional account linked to a
  Page (stated on Meta's overview, not re-read today).
- Permissions the first two executors need for general availability: `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement` (`pages_read_user_content` as the dependency of
  `instagram_basic`); for competitor reads also `instagram_manage_insights`; for comment replies `instagram_manage_comments`; for deletion `instagram_manage_contents` (whether single-media deletion works through the API is UNVERIFIED).

## 5. Pack statements checked against the verified facts

Format: file, section, statement, verdict, change to make (not made here).

### 5.1 `dma-group-g-executors-build-pack.md`

| # | Section | Statement | Verdict | Change |
|---|---|---|---|---|
| G1 | 2, "Not built" | Instagram media publishing not built; `InstagramAdapter` reads only; `IMetaGraphClient.PublishAsync` posts text only | **Confirms** (CODE: `MetaSocialAdapter.cs` Instagram capabilities are Connect, ReadPosts, ReadPerformance; `MetaGraphClient.PublishAsync` posts to `{pageId}/feed`) | None |
| G2 | 2, last bullet | `ProviderCustodyConnectionInterface` "already reports a `META_INSTAGRAM` connection when the scope `instagram_content_publish` is granted" | **Corrects** (true of the code, unreachable in practice): the connect flow requests and stores only three Page scopes (`MetaConnectionOptions.Scopes`, `ProviderConnectionService.cs:304`), so the scope is never stored | Add: "no connect step requests `instagram_basic` or `instagram_content_publish` today; a scope-extension step, owner re-consent and the tester app are required before the interface can report `META_INSTAGRAM`". Add a requirement and a file (`MetaConnectionOptions.Scopes` or a separate publish scope set) |
| G3 | 3, check 4 | Connection `READY` with the `forPublish` scopes | **Confirms**, incomplete | Name the set: `instagram_basic`, `instagram_content_publish`, `pages_read_engagement`, `pages_show_list`; add `ads_management` or `ads_read` when the Page role came through a Business Manager; and the user must hold `MANAGE` or `CREATE_CONTENT` on the Page |
| G4 | 4.3 step 1 | Limits are rule-set data re-read at build time | **Confirms**; values now known | Seed the rule set from section 2 of this file (JPEG, 8 MB, 4:5 to 1.91:1, 320 to 1440 px; reel 3 s to 15 min, 300 MB; caption 2,200, 30 hashtags, 20 mentions; carousel 20; 50 posts per 24 h) with the fetch date, and add a rule-set expiry so a stale limit raises `CAPABILITY_STALE` |
| G5 | 4.3 step 2 and 5 | Delivery URL "expires within 15 minutes and is single use", revoked on settle | **Unverifiable and risky**: Meta says only "public at the time of the attempt"; number of fetches, retries and timing are unstated | Replace with: unguessable HTTPS path, ASCII only, digest-checked, **multi-fetch allowed**, valid from container creation until status `FINISHED` or `PUBLISHED` or failure (never past the 24 h container life), revoked on settle. Mark "single use and 15 minutes" as a hypothesis to be proven on Demo with the tester account. GG-R010 changes the same way |
| G6 | 4.3 step 3 | Store the container id before anything else | **Confirms** (containers live 24 h; creation counts against 400 per 24 h) | Add the 24 h life: after `EXPIRED` a resume must create a new container and a new intent step, not retry the old id |
| G7 | 4.3 step 4 | For video, poll until `FINISHED` or a bounded timeout, then `RECONCILING` | **Confirms** | Add cadence "once a minute, at most five minutes" and the status set (`IN_PROGRESS`, `FINISHED`, `ERROR` with subcode in `status`, `EXPIRED`, `PUBLISHED`). Read status for images too before publish (unproven that images are always instant) |
| G8 | 4.3 step 5 | Read container status first; if already `PUBLISHED`, do not publish again | **Confirms** (`PUBLISHED` is a documented `status_code`); idempotency of `media_publish` itself is UNVERIFIED | Keep the rule; note the reason |
| G9 | 4.3 step 6 | Record media id, **permalink**, verified time | **Corrects**: `media_publish` returns the media id only | Add a follow-up read of the media (`permalink`, `timestamp`) and treat `config_issue` (`CAPTION_NOT_ATTACHED`, `USER_TAGGING_FAILURE`) as `RECONCILING` with the reason shown, not as plain success |
| G10 | 4.1 | `instagram.delete_content` "when supported" | **Leaves unverifiable** (permission `instagram_manage_contents` exists; single-media delete not verified) | Keep `DELETE_UNSUPPORTED` as a first-class result; add the permission and a second App Review item |
| G11 | 4.3 (absent) | No rule for Page Publishing Authorization or two-factor | **Gap** | Add a failure mapped to `ACCOUNT_UNSUPPORTED` with an owner message "complete Page Publishing Authorization" and a test |
| G12 | 4.3 (absent) | No AI disclosure | **Gap** | Add `is_ai_generated=true` on containers whose assets the platform generated (carousel: on the carousel container only); decide policy with the Founder |
| G13 | 4.3 step 1 / pack E | Image format | **Gap**: Meta accepts **JPEG only**. Pack E states 4:5 and 1080x1350 (inside Meta's range) but no format | `dma-group-e-media-build-pack.md`: render output JPEG, sRGB, 8 MB or less; validate in the pre-flight |
| G14 | 13.1 | Re-read limits at build time | **Done in part** (this file) | Mark answered with the fetch date; record the 50 versus 100 disagreement |
| G15 | 13.2 | Default in code is `v21.0`, expires 21 January 2027; move under its own Work Contract | **Confirms** the date (VERIFIED). **Corrects** "default in code": the live value is set in Terraform (`provider-credentials.tf:52`), and two more pins exist (`web/lib/marketing-server.ts:111`, the Terraform test); `From()` also falls back silently | Name the target (v27.0), the three pins, and the silent default-after-expiry behaviour; point to draft contract A |
| G16 | 13.3 | Live publishing needs `instagram_content_publish` through App Review; testers until then | **Confirms**; add: `instagram_basic` also needs review; Advanced Access needs **Business Verification**; tester limit 50 or 500; submission limits 3 in progress; the screencast must show a photo post published to the feed | Update the Founder long-lead playbook line |
| G17 | 7, 10 (GG-R014), start-here row 85 | Graph version a required setting, no code default, start-up fails if missing | **Confirms**; conflicts with settings policy S5 ("absent means off", UAT and Prod `{}`) unless the Founder authorizes a value per environment | Note that a required key needs Founder-authorized values in all three settings files in the same change (draft contract A) |
| G18 | 10 (GG-R017), 14 | Tester app and the Founder's own test account | **Confirms** (Standard Access, role holders and Authorized App Testers) | Add the open items: token type (Page or User) and public visibility of tester posts, both to be settled in the first Demo proof |

### 5.2 `dma-group-c-observation-build-pack.md`

| # | Section | Statement | Verdict | Change |
|---|---|---|---|---|
| C1 | 4 table, `instagram.connected_media` | "**Exists** (WC-199)": the adapter reads the media of the connected business account | **Corrects**: the read code exists, but the connect flow never requests `instagram_basic`, so no stored connection carries the scope | Change "Exists" to "Read code exists; the connect flow does not request `instagram_basic` yet; needs the scope-extension step and the tester app" |
| C2 | same | "needs the `instagram_basic` scope (the tester app for named testers until Meta review)" | **Confirms**; incomplete | Add `pages_read_engagement` or `pages_show_list`, and `ads_management` or `business_management` when the Page role came through a Business Manager; Advanced Access needs App Review and Business Verification |
| C3 | 4 table, `instagram.public_profile`, `competitor.public` | "Unverified. No official no-login read ... is confirmed" | **Corrects in part**: Business Discovery is an official route for **other professional accounts** (not personal, not age-gated), but not no-login: it needs the owner's connected professional account and a reviewed `instagram_manage_insights` | Change to "Official route exists (Business Discovery) behind the owner's connection and App Review; no-login public reads remain unverified; `facebook.page_public` still unverified" |
| C4 | 14.1 | Which permitted official route exists for Instagram public and competitor reads | **Answered in part** by C3 | Record the answer and the permissions; keep Facebook Page public reads open |
| C5 | GC-R015 | `needs_connection` without a connection, `scope_missing` without `instagram_basic` | **Confirms** the design; as built, `scope_missing` would be the permanent result for every connection | Add a note that GC-R015 passes against a fake client but the live path waits for the scope step |

### 5.3 Other documents (lines that repeat the claim)

| File | Section | Verdict | Change |
|---|---|---|---|
| `dma-platform-mesh-adr-requests.md` | REQ-08 | Confirms (v21.0, 2027-01-21); incomplete | Add the Terraform and web pins and the target v27.0 |
| `dma-platform-mesh-reference.md` | line 349 table row, executor table `instagram.media.publish` | Confirms date | Add the fetch date and the 50 per 24 h figure |
| `dma-mesh-implementation-start-here.md` | rows 12, 13, 85, 103 | Confirms | Row 103: the tester app needs `instagram_basic` and `instagram_content_publish` and the scope-extension step; row 85: required key needs Founder-authorized values |

## 6. Findings that matter most (ranked)

1. **The built Meta connection cannot publish or even read Instagram:** it requests three Page scopes only; `instagram_basic` and `instagram_content_publish` are never requested or stored.
   Two pack statements ("Exists", "already reports META_INSTAGRAM") are true of code but unreachable. A scope-extension step is a missing build item, with the tester app as its stage-2 prerequisite.
2. **The single-use, 15-minute delivery URL is an unproven design rule.** Meta says only "public at the time of the attempt". Build it multi-fetch and tied to the container life until proven.
3. **The Graph version pin is in three places, and the live one is Terraform.** v21.0 ends 2027-01-21; after that Meta silently re-routes calls. Target v27.0; settings-driven; fail closed.
4. Meta's own pages disagree on the posts-per-day limit (50 versus 100) and on the token type; use 50, read the live quota, and prove the token type on Demo.
5. Missing from the pack: JPEG-only, caption and hashtag limits, 400 containers per day, Page Publishing Authorization, `config_issue` partial success, AI disclosure, and the permalink follow-up read.

## 7. Open items for a Demo proof (Founder-started)

Token type (Page or User) for `media_publish`; image URL fetch timing and retries; visibility of a tester's post; whether `media_publish` is idempotent; v22.0 to v25.0 changelog review (can be done in contract A without Demo).
