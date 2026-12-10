# DMA Mesh: MVP, Dependencies And The Work Contract Plan

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-mvp-and-work-contract-plan.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (exception 5) |
| Status | **PLAN FOR FOUNDER REVIEW. Superseded in part by [dma-mesh-sequencing-analysis-and-decision.md](dma-mesh-sequencing-analysis-and-decision.md)**: the contract list and order of sections 2 to 5 are replaced by the engine-first decision there; sections 6 (execution instructions), 7 (outside clocks) and 8 (simulation) still stand. Documentation only; the nine draft contracts `WC-212` to `WC-220` stay as they are meanwhile |
| Why it exists | The Founder: "blueprint without implementation roadmap will result in the contractor building the roof first and the foundation later". The slices came from the Enterprise Architect's value-ordered delivery path and were never checked against the real dependencies. This plan does that, then re-cuts the work into contracts that are each one sizable pull request |
| Honest limit | Sizes are requirement counts. There is **no effort or calendar estimate** here because there is no basis for one; the Platform IT Expert gives it in the strategic plan he makes after authorization |

## 2. The Plan In One Screen

| # | Contract (one PR each) | One-line objective | Customer value after it merges | Rows |
|---|---|---|---|---|
| 1 | Foundation: configuration, connections, context and owner messages | Make the platform ready to be used by an agent: settings, Graph version, Meta connection facts, context, owner digest | Nothing visible yet; the Meta connections keep working past January and the owner can re-consent for Instagram | 52 |
| 2 | The agent's brain and senses | Let the agent ask the platform for what it needs, count the cost, and read public facts about a business | **"Know my business":** a confirmed picture of the business from public data, honestly labelled | 68 |
| 3 | Trusted approval | Make the engine verify the owner's real approval before anything can be published | Nothing visible; it is the precondition for any real post | 45 |
| 4 | Scheduled, policy-checked posting | Approved posts go out on time, checked first, with a receipt, first on Facebook | **"Stay visible":** about two minutes a day, posts published on schedule | 56 |
| 5 | Pictures and Instagram | Safe generated pictures and the Instagram publish | Instagram posts with pictures | 36 |
| 6 | Enquiries inbox | Contact book and lead case, on a fake channel until a real channel is allowed | Nothing for customers until a channel and counsel exist | 16 + blocked |
| 7 | Learning from results | Predictions against results, scores, benchmarks | The agent can show whether it worked | 11 + blocked |
| later | Google profile and reviews; replies and boost; experiments; reels, voice, print | Each needs a pack first (none written) | | owed |

**MVP = contracts 1 to 4** (a pilot owner gets her business picture, approves, and her posts go out on schedule on Facebook). Contract 5 follows at once because its long-lead items (scanner, image vendor, Meta review) start now, in parallel. **This departs from decision D12 ("start with the Instagram publish executor")**: it needs the Founder's choice (section 9, decision 1).

## 3. Why This Order (the dependencies that decide it)

The roof-before-foundation checks. Each row is a fact found in the code or the facts records, not an opinion.

| Rule | Because | Consequence for the order |
|---|---|---|
| Nothing publishes before the engine verifies evidence | The Constitutional Engine accepts any two ids today and `PublishAsync` does not call it (finding CR-34) | Contract 3 before any live publish; CE-2 before the sandbox limit is lifted |
| A post needs two owner acts before it is scheduled | A slot is a proposal until the owner confirms this artifact on this account and time (REQ-12) | Scheduler (4) after trusted approval (3) |
| The scheduler needs a worker that exists | Temporal runs only on Demo; one worker listens on one queue | Scheduler runtime is built inside contract 4; UAT waits for Temporal Cloud |
| **Instagram has no text-only post** | An Instagram post needs `image_url` or `video_url` (IT Expert facts G1); the built path posts text only | Instagram needs pictures (5), which need the scanner, its resource and the vendor decision. **Facebook text, already built, proves the pipeline first** |
| Instagram is unreachable today | The built Meta connection asks for three Page scopes only | Scope extension is in contract 1; a tester app or Meta review is needed for any real Instagram read |
| Pictures need a safety scanner before any real byte is stored | ADR-061; C-061 | Scanner resource, asset store and `CSAM_DETECTED` (in contract 3) before contract 5 |
| Every metered call needs a priced unit | The gateway refuses a call without a reservation; units are `PENDING_FOUNDER_AUTH` | Thread Catalog rows in contract 1; values entered by the Founder before any enable |
| New settings of list or time-window type need new validator types | The validator accepts booleans, whole numbers and fixed word lists only | Settings machinery first, inside contract 1 |
| The tool loop is the shared path for every group | Observation, inference, credit, policy and media are all tools | The brain (2) before any group that DMA calls; later groups plug in as tools that answer `not_enabled` until built |
| The Graph version is date-critical and also affects existing Connect flows | v21.0 ends 2027-01-21 | In contract 1, first story; if contract 1 has not merged by 2027-01-02, split the Graph move into its own pull request |
| No end-customer message before consent and counsel | ADR-057 is PROPOSED; no counsel is engaged; the consent store arrives with the inbox | The MVP has no end-customer messaging; with no consent store, pack I's consent check cannot allow one (to be confirmed against pack I at authorization); enquiries wait |

**Critical path to the MVP:** contract 1 → contract 2 → (contract 3 in parallel with 2) → contract 4. Contract 3 touches .NET and the engine; contract 2 touches Python; they do not share files, so they run in parallel after contract 1 merges.

## 4. How The Work Was Clubbed

Clubbing criteria, in order: one customer outcome; the same technology stack and test harness; the same component, so one review reads it once; the same Founder gate; and no story that waits on another contract's merge.

| Club | What was combined and why |
|---|---|
| Contract 1 | Settings and catalogue plumbing, the Graph move, Meta scope extension and connection facts all touch the Meta connection and settings files; context read and owner digest share the Agent Operation. One configuration and Business Platform review |
| Contract 2 | Tool loop, inference, credit guard and observation are all Python and are tested together by the same replay fixtures; the fetch worker Terraform rides along because live site reads need it |
| Contract 3 | The engine hardening and the approval link are the same decision service; the Constitutional Engine owner reviews the engine once |
| Contract 4 | Policy checks, scheduler and the generic publish pipeline are one customer outcome ("approved posts go out on time") |
| Contract 5 | Images, scanner, asset store and the Instagram specifics are one outcome and one Founder gate (ADR-061, vendor, spend) |

Replaces the nine drafts: `WC-212` and `WC-213` and parts of `WC-215` become contract 1 and 2; `WC-214` becomes contract 3; `WC-216` is split into 4 and 5; `WC-218` and `WC-219` become 6 and 7; `WC-217` and `WC-220` become "later" and need packs first. Nothing is dropped: every pack row and every row of the Graph move and the engine hardening lands in one of the seven contracts or in the owed designs (the four MVP-path contracts carry 45 to 68 rows each).

## 5. Each Contract In Detail (traceable to the blueprint)

Trace key: **G** = the 14 API groups of the mesh blueprint (`strategy/dma-brainstorm/sa-mesh.html`); **Pack** = build pack and its requirement ids; **Step** = step of the twelve-step worked journey on the same page; **Build** = row of the build order in the start-here page.

### Contract 1: Foundation

| Item | Content |
|---|---|
| Objective | The platform is ready to be used by an agent |
| Stacks clubbed | Scripts and Terraform settings; Business Platform .NET; SQL init chain; JSON fixtures |
| Stories, in order | 1 Replay fixtures (extracted unchanged). 2 Settings machinery and the Graph API version move (v27.0 as a setting, no default in code). 3 Thread Catalog rows (all `PENDING_FOUNDER_AUTH`) and the Places registry row. 4 Connection facts, scope map, events and the Meta scope extension. 5 Context read and provenance. 6 Owner digest and alerts |
| Trace | G: H, B, N (and the configuration under all). Pack: H (14), B `GB-R001` to `R008`, `R020`, `R021` (10), N (12), G `GG-R021`; plus Graph move (10), settings, catalogue, registry, fixtures. Step: 3 (context), 8 (digest). Build: 1, 8, 9, 12, part of 6. ADR: 063 |
| Depends on | ADR-063 and ADR-068 recorded. Nothing else |
| Founder gates | Authorize the session; Graph v27.0 value per environment (UAT and Production explicit `v21.0` first, moved by 2027-01-14); Thread Catalog values (entered, not by us); Meta tester app (for the scope step to be tried) |
| Exit evidence | Fixtures equal the page data; start-up fails without a Graph version; a Page-only connection shows "needs upgrade"; the digest composes in the owner's language |
| Rows | 52 |

### Contract 2: The agent's brain and senses

| Item | Content |
|---|---|
| Objective | The agent can ask, the platform answers with cost counted, and public facts are read honestly |
| Stacks clubbed | Python in Professional Runtime, the DMA image, AI Runtime and the Billing Engine; the fetch worker Terraform (default off) |
| Stories, in order | 1 Tool loop and the closed tool arguments. 2 Credit guard (estimate, ladder, expiry, balance). 3 Governed inference for skills. 4 Observation (Places, YouTube, site audit with safe fetching, connected Instagram read). 5 Fetch worker infrastructure. 6 Replay exit |
| Trace | G: A, M, D, C. Pack: A (19), M (17), D (14), C (16). Step: 1, 2, 3, 4, 5, 6. Build: 2, 3, 4, 5. ADR: 062, 063, 064, 065, 066 |
| Depends on | Contract 1 merged (settings keys, catalogue rows, fixtures); personal-data scrub step confirmed (C-078) before the inference kind is enabled |
| Founder gates | Authorize the session and the fetch-worker spend; the authentication choice for the fetch worker (signed token against mutual TLS); Places key |
| Exit evidence | The profiling walkthrough replays pass; cost is counted and returned in each tool result; a first picture for a synthetic customer |
| Rows | 68 |

### Contract 3: Trusted approval

| Item | Content |
|---|---|
| Objective | The engine verifies the owner's real approval, so no post can be forged |
| Stacks clubbed | Constitutional Engine .NET and Business Platform .NET |
| Stories, in order | 1 CE-1: customer-explicit, deterministic decisions only. 2 CE-2: both evidence ids looked up and bound to tenant, relationship, digest and action. 3 CE-3: the `CSAM_DETECTED` event. 4 The approval link: proposal to item, act 1 creates the artifact, act 2 confirms the scope, approval expiry, withdraw. 5 Publish evidence guard and the sandbox-lift canary |
| Trace | G: F (and CE). Pack: F (25) and the engine hardening (20). Step: 9, 10 (act 2). Build: 7, 12a. ADR: 061 (CE-3), REQ-12 conditions C1 to C12 |
| Depends on | Contract 1 (settings keys). Independent of contract 2 |
| Founder gates | Authorize the session; **name the Constitutional Engine reviewer now** (the engine change needs a named review before merge); the sandbox lift stays a separate Founder act and is not enabled until the canary passes |
| Exit evidence | The sandbox-lift canary passes; two random GUIDs no longer allow an execute step once the flag is on |
| Rows | 45 |

### Contract 4: Scheduled, policy-checked posting

| Item | Content |
|---|---|
| Objective | Approved posts go out on time, checked first, with a receipt |
| Stacks clubbed | Business Platform .NET (policy, publish pipeline) and Professional Runtime Python (scheduler); one customer outcome |
| Stories, in order | 1 Policy checks (consent checks use fakes). 2 Scheduler runtime and slot planning. 3 The generic publish pipeline: seven pre-flight checks, idempotency, reconcile, receipts, the stop switch; Facebook text is its first channel. 4 End-to-end exit |
| Trace | G: I, K, G. Pack: I (19), K (19), G generic `GG-R001` to `R004`, `R007` to `R009`, `R011` to `R013`, `R015`, `R016`, `R018` to `R020`, `R025` (16). Step: 7, 10, 11. Build: 10, 11, 13 (generic part). ADR: 063, 067 |
| Depends on | Contracts 1, 2 and 3 merged and deployed on Demo |
| Founder gates | Authorize the session; Demo settings values; the Facebook Page of a named tester |
| Exit evidence | On Demo with a sandbox Page: approved, confirmed, scheduled, policy-checked, published once, receipt shown, stop switch works |
| Rows | 56 |

### Contract 5: Pictures and Instagram

| Item | Content |
|---|---|
| Objective | Safe generated pictures and the Instagram publish |
| Stacks clubbed | AI Runtime Python; Business Platform .NET; Terraform for the asset store and the scanner |
| Stories, in order | 1 Asset store and Content Safety resource. 2 Media job, vendor adapter, labelling and safety scan. 3 Instagram specifics: container resume, delivery URLs, capability rules, publishing authorization. 4 Exit |
| Trace | G: E, G. Pack: E (26), G `GG-R005`, `R006`, `R010`, `R017`, `R022`, `R023`, `R024` (7). Step: 5 (images). Build: 13, 14. ADR: 061, 063 |
| Depends on | Contracts 1 to 4; CE-3 deployed; ADR-061 accepted |
| Founder gates | Image vendor decision; scanner and asset spend; Meta tester app; App Review and Business Verification for real customers |
| Exit evidence | A tester account gets one Instagram post with a safety-scanned, labelled picture; scanner down means nothing is posted |
| Rows | 36 |

### Contracts 6 and 7, and the later designs

Contract 6 (pack J, 16 rows, fake channel; Meta messaging review, WhatsApp partner and counsel are outside) and contract 7 (pack L, 11 rows, after pilot data) are authorized only when their gates open. The later contracts (Google profile and reviews, replies and boost, experiments and quarterly review, reels, voice, print) each need a pack from me first; they are listed with owners in the handover memo.

## 6. What Every Contract Tells The Platform IT Expert

These instructions are copied unchanged into each contract as a section named "Execution Instructions".

1. **Analyse first, then plan.** Read the whole contract and its packs, then write one strategic implementation plan before any code. Combine similar work (same technology, same component, same business outcome) to save time and cost. Verify the facts marked unverified in the "Known weaknesses" list first, read-only, and raise a blocker before coding if one fails.
2. **Implement all stories first.** Do not run Docker tests after each story. Write the tests alongside the code, in the order of stories.
3. **Test once, at the end.** Plan one complete Docker test pass after every story is implemented. Fix failures by requirement id and run only the failing groups again, then one final full pass.
4. **Do not run the pre-checks of commit or PR preparation locally.** Let the real pull request checks run. Follow the pull request rules anyway: the template headings, conventional commit subjects (not sentence case, no WC number first), body lines of 100 characters or fewer, the `Co-authored-by` trailer, the ledger bound to the contract digest.
5. **Do not watch.** Do not poll or wait on pull request progress or any batch run. Push, report, and stop.
6. The standing rules: Docker only, no host Python, no secrets in DMA, stop and raise a blocker on any condition in the Stop Conditions, the Founder merges.

## 7. The Outside Clocks (start now, they gate later contracts)

| Action | Owner | Gates contract | Why now |
|---|---|---|---|
| Record ADR-061 to ADR-068 as Accepted | Enterprise Architect | 1, 2, 3 | Approved by the Founder on 2026-12-10 |
| Name the Constitutional Engine reviewer | Founder | 3 | The review is the likeliest wait |
| Create the Meta tester app; check which Advanced Access the app already has for `pages_manage_posts`; submit App Review (`instagram_basic`, `instagram_content_publish`) | Founder | 1 (try), 4, 5 | The review time is outside our control; whether real customers can use Facebook publishing today is **unverified** |
| Engage counsel; send the brief (15 questions drafted) | Founder | 5 (wording), 6, boost | None engaged |
| Submit nine WhatsApp templates | Founder | 1 (digest on WhatsApp) | Until approved the digest goes through the portal |
| Places key; authorize the fetch worker spend and the auth choice | Founder, Enterprise Architect, Security Architect | 2 | Live site and place reads |
| Image vendor decision and the scanner spend | Founder | 5 | Long lead; vendor is global-processing |
| Choose the pilot owner | Founder | 2, 4 | Her data and page |
| Temporal Cloud decision | Founder, Enterprise Architect | UAT | Before any UAT, not for Demo |

## 8. Simulation: The Plan Against The Scenarios

Each scenario was walked against the plan using the code facts above. "Finding" is what broke; "Change" is what the plan now does.

### 8.1 The Platform IT Expert

| # | Scenario | Finding | Change made |
|---|---|---|---|
| I1 | Starts contract 2 with nothing else merged | Needs settings keys, catalogue rows, fixtures | Contract 1 goes first and holds them |
| I2 | Builds the CE and the approval link in one go | The engine reviewer is a named person; a wait would block the know-my-business step if B and N lived in contract 3 | B and N moved to contract 1, so the first customer value does not wait for the engine review |
| I3 | One full Docker pass at the end finds a failure in story 2 after story 6 | Rework cost; the Founder's rule stands | Tests are written with the code; failures are fixed by requirement id; only failing groups re-run, then one final pass. Risk recorded |
| I4 | A pack fact is wrong (for example a Meta behaviour) mid-contract | A stall in a large pull request | Step 1 of the instructions: verify the weak facts read-only first, raise the blocker before coding |
| I5 | Contract 2 and 3 are developed in parallel and both edit shared files | Merge conflicts in settings and adapter files | Contract 2 and 3 only start after contract 1 merges; a rebase rule; the stacks differ so conflicts are few |
| I6 | The Graph move is inside a 52-row contract | A date-critical item could be delayed by the rest | Graph is the first story; if contract 1 is not merged by 2027-01-02 the Graph move is split out |
| I7 | A story needs a group that is not built (for example `policy.check` in the tool loop) | The tool loop would block on later groups | Later groups plug in as tools that answer `not_enabled` until built |
| I8 | Told to skip local pre-checks | The repository's PR path (`scripts/prepare_pr_body.sh`, state refresh, pre-push binding) exists to avoid failed checks on the pull request | Followed as instructed; the risk is listed in section 9, decision 3 |

### 8.2 The customer (Rupali, a pilot owner)

| # | Scenario | Finding | Change made |
|---|---|---|---|
| C1 | Day 0: connects her Facebook Page and Instagram | A real customer cannot connect Instagram before Meta review unless she is a named tester | The first picture uses Facebook, Places and YouTube, and says plainly what it could not read; the Founder adds her as a tester if he wants Instagram early |
| C2 | The first picture in 10 minutes | The website audit needs the fetch worker | The fetch worker infrastructure rides in contract 2, not later |
| C3 | Approves a post on day 3 and sees it published | Instagram cannot post without an image, and images need the scanner | MVP posts go to Facebook as text first; Instagram waits for contract 5 |
| C4 | Next week she asks "did it work?" | The measured results are in contract 7; before it, only "posted" with a receipt | **The MVP says "posted", not "worked".** Stated as a limit; the Founder may pull a thin result readback forward (decision 2) |
| C5 | She does not answer for three days | Approval windows expire (24 hours for posts) and nothing is posted without her | By design; the "two minutes a day" is unproven and the pilot measures it |
| C6 | She revokes Facebook with posts queued | The scheduler must stop | Dispatch re-checks the connection, caps and quiet window (pack K 1a U2) |
| C7 | The digest on WhatsApp before templates are approved | It cannot send | The portal carries the digest until the templates are approved; a Founder action in section 7 |

### 8.3 The Founder

| # | Scenario | Finding | Change made |
|---|---|---|---|
| F1 | "When can I see something?" | Each contract has an exit he can watch: replay of the picture after contract 2; a scheduled Facebook post on a sandbox Page after contract 4; an Instagram post after contract 5 | The exit evidence per contract in section 5 |
| F2 | "Lift the sandbox for Rupali now" | Not allowed before the engine hardening has landed | Contract 3's canary is the gate; the lift is separate |
| F3 | Meta review is slow or rejected | Instagram is blocked; Facebook may or may not be (unverified) | The MVP does not depend on Instagram; check the app's current access first (section 7) |
| F4 | Counsel is not engaged by the time the MVP is ready | No end-customer messages, no boost | The MVP has neither; no consent store exists before contract 6 (to be confirmed against pack I) |
| F5 | Spend: scanner, asset store, fetch worker | About ₹2,000 a month of private endpoints on Demo against a ₹10,000 ceiling (indicative) | Spend is authorized per contract; nothing is applied without it |
| F6 | The margin at the candidate prices is 17, 28 and 40 percent against 55 | The pilot runs without a price (FD-16) | Unchanged; the MVP does not publish a price |
| F7 | Too many pull requests | Each pull request carries a heavy process cost | Seven contracts replace nine documents, each one sizable pull request |

### 8.4 Defects found in the first draft of this plan and fixed

1. B and N sat with the engine hardening, so "know my business" depended on the engine review. Moved to contract 1.
2. The fetch worker was in a later contract, so the first picture had no website. Moved into contract 2.
3. The Instagram executor was first, but Instagram cannot post without pictures. The pipeline is proven on Facebook first; D12 needs your confirmation.
4. Nothing in the MVP shows results. Stated honestly; optional pull-forward offered.
5. The Graph date had no guard. Added the 2027-01-02 split rule.
6. The pull request preparation conflict was undocumented. Recorded as decision 3.

## 9. Decisions For The Founder

| # | Decision | Recommendation |
|---|---|---|
| 1 | **Confirm the MVP** as contracts 1 to 4 (Facebook first), with Instagram following in contract 5. This departs from D12, but Instagram cannot post without pictures | Yes: it removes the dependency on Meta review from the first customer value |
| 2 | Pull a thin result readback (a post's reach and reactions) into contract 4 so the owner sees "did it work?" | Yes if the pilot is to be judged on value; it adds a few rows |
| 3 | **Pull request preparation.** The repository's path (state refresh, `scripts/prepare_pr_body.sh`, the pre-push binding) exists to prevent failed checks. You asked for the contractor to skip local pre-checks and let the real checks run. Confirm which steps to skip | Skip the pre-check runs as you said; keep the two cheap, fixed steps (the state refresh and the PR body from the template) because their absence fails the pull request |
| 4 | Name the Constitutional Engine reviewer | Now |
| 5 | Approve the re-cut: seven contracts replace the nine drafts, with the Graph move and the engine hardening as stories | Yes |

## 10. What I Do After Approval

1. Regenerate the contracts and ledgers from this plan (each with its Execution Instructions), delete the nine drafts, update the handover memo and the plan pages.
2. Prepare the pull request for the documentation work (all local branches), as you directed, after the handover memo.
3. Write the owed packs in the order the plan needs them (per-skill conversion list first).
