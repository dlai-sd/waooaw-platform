# DMA Mesh: Author Review, Critique Review And Simulation Record

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-mesh-review-and-simulation-record.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 |
| Founder request | 2026-12-10: "Do author review of your work", "do a critiques review of completed work find compliance, technical, process, business gaps", "do a simulation run of your work with platform it expert perspective and as well as from customer+founder perspective", "fix gaps/defects if any during below reviews" |
| Scope reviewed | Work Contracts WC-208 to WC-211, the mesh reference, the ADR requests, the decision record, packs A to N (13 files, 213 requirements), the tool-loop overlay and schema, the start-here page |
| Status | Findings fixed where within this office's authority; the rest are open with an owner |

## 2. Author Review

Method: re-read every output against the Work Contract scope, the Founder's instructions, the Professional Standard of the office
and the repository facts; run mechanical checks in Docker; record findings; fix; repeat the affected checks.

| Check | How | Result |
|---|---|---|
| Every pack has Record Control, Requirements And Tests and a Done Oracle | Script over 13 packs | Pass |
| Every requirement row has three cells and a test location | Script (213 rows) | Pass (two false alarms on wording, checked by hand) |
| Every FD and REQ citation resolves | Script (24 FD, 13 REQ) | Pass after REQ-10 to REQ-13 were added to the request list |
| Every cited repository path exists or is marked new | Script | Pass; three test and helper paths are new and marked in their rows |
| Tool catalogue consistent across packs | Script: each of the 9 tools appears in pack A and its owning pack | One gap fixed: `credit.estimate` was missing from pack M |
| Schema and overlay parse and validate | Python runner in Docker: 9 valid requests and 8 invalid ones | Pass (17 of 17) |
| Nothing under `src/`, `web/`, `infrastructure/`, `tests/`, `ROADMAP.md`, constitution or the Founder's pages was edited by the packs | `git status` and diff scope | Pass |
| No credential, price or legal opinion stated as fact | Read-through | Pass; every rate is a placeholder or points to the Thread Catalog |

## 3. Critique Review

Lenses: compliance, technical, process, business. Severity: A blocks a build or breaks a rule, B needs a decision or fix before
the affected pack is built, C improves clarity. Status: Fixed here, or Open with an owner.

### 3.1 Compliance

| # | Finding | Sev | Status |
|---|---|---|---|
| CR-1 | REQ-10 to REQ-13 were raised inside packs but absent from the ADR request list, so the Enterprise Architect had no single list | B | **Fixed**: added with corrections to REQ-02, 04, 06, 07 |
| CR-2 | Switch names used a style (`mediaImages`) that breaks the settings policy S1 to S9 (data in `feature_settings`, default-off keys, per-environment mapping) | B | **Fixed**: all renamed to `dma_*` keys; the start-here page lists them and the S6 steps |
| CR-3 | The packs did not say what authorizes code | A | **Fixed**: start-here section 2 states the four gates, including the requirement ledger and the Founder's session authorization |
| CR-4 | FD-2 treats the included boost as inside C-056 as a working rule, but the reading of a ratified claim is not the Chief Solution Architect's | A | **Partly closed**: the EA memo (section 4) reads it inside C-056 for all six duties, boost through the customer wallet as a WAOOAW grant; legal and tax points stay with counsel; boost executors stay held |
| CR-5 | The decisions were taken under delegation; a decision record should show the Founder's confirmation | C | **Open**, Founder confirms on review of the pages (the record says reversible) |
| CR-6 | The reference document's owner and seam columns disagreed with the code the packs read | B | **Fixed**: section 5.1 of the reference lists each correction and says the pack governs |
| CR-7 | FD-7 used the marketing-message rate for the owner digest; the digest is a utility message | C | **Fixed**: about ₹3.5 a month as utility (₹26 as marketing); the decision stands because it is conservative |
| CR-8 | C-058 (video brief before generation) is applied to images as the stricter reading | C | Accepted; noted in pack E |
| CR-9 | Pack requirement IDs are not yet a Work Contract's Canonical Requirement Index | B | **Fixed** by the gate in start-here; the implementation Work Contract carries them |
| CR-10 | Two quiet-hour meanings (publishing window, customer contact, owner alerts) could be merged by mistake | B | **Fixed**: pack K states they are three separate settings |

### 3.2 Technical

| # | Finding | Sev | Status |
|---|---|---|---|
| CR-11 | Pack A said DMA operations may `yield`, but a Python generator cannot be serialized and DMA must resume on any replica | A | **Fixed**: explicit step functions `step(state, results)` returning `NeedsTools` or `Done` |
| CR-12 | Per-tool `args` had no schema, so an implementer would invent them | A | **Fixed**: nine closed `args` schemas in the v1.1 schema, tied to tool and group; 17 validation cases pass |
| CR-13 | The home of "declared tools" did not exist (the employment manifest carries no tool list) | B | **Fixed**: `tool-declarations.v1.json` named as the DMA copy of the ADR-043 list, with a contract test |
| CR-14 | It was not stated where the loop runs | B | **Fixed**: inside the existing dispatch activity (`act`) with a heartbeat; not a new workflow |
| CR-15 | `credit.estimate` read as if it also reserved, contradicting pack M | B | **Fixed**: estimate only; reservation is inside each costed handler |
| CR-16 | `llm.complete` was described as a generic gateway call, but inference uses the governed chain | B | **Fixed** in pack A |
| CR-17 | Persistence of loop state was unnamed | C | **Fixed**: the existing `ExecutionStateBackend` |
| CR-18 | The Instagram posting rhythm (the profiling headline case) had no permitted source; public reads are unverified | A | **Fixed**: source `instagram.connected_media` added from the existing `InstagramAdapter`; without a connection the rhythm is "not observed" |
| CR-19 | The coded lead enum disagrees with contract 7.5 | B | **Open by design**: pack J's first task; the contract governs |
| CR-20 | Whether the publication contract's intent table exists in code is unknown | C | **Open by design**: pack G first task |
| CR-21 | Instagram limits (caption length, media sizes, daily limit) and the Graph version are unverified or near expiry | B | **Partly closed (IT Expert facts)**: limits fetched 2026-12-10 and carried into pack G 1a U4; Graph target v27.0 (v21.0 expires 2027-01-21); draft Work Contract exists; Meta pages disagree on the daily limit (50 vs 100), read the live quota |
| CR-22 | The scheduler's Temporal capacity and task queue are undecided | C | **Closed in design (Platform Architect)**: own `scheduler-queue` and second Worker; Demo only until Temporal Cloud is wired; 72-hour sleep must be proven (pack K 1a) |

### 3.3 Process

| # | Finding | Sev | Status |
|---|---|---|---|
| CR-23 | Four packs were written before the decision record and still listed decided points as open | B | **Fixed**: each carries a "decided since" note citing the FD numbers |
| CR-24 | The work sits on stacked local branches (WC-208 in PR #716, WC-209 to WC-211 unpushed) | B | **Open**: push in order after #716 merges; one PR per Work Contract or one stacked PR on the Founder's choice |
| CR-25 | Replay fixtures live only inside HTML pages | B | **Fixed** as a first Work Component (start-here 7) |
| CR-26 | Infrastructure the packs assume (egress-restricted fetch worker, blob container, secrets, task queue, templates) was scattered | B | **Fixed**: one table in start-here section 6 |
| CR-27 | Two statements in the mesh blueprint page (group F row, wire operations) are out of date | C | **Fixed in the pages** (this pass) |

### 3.4 Business

| # | Finding | Sev | Status |
|---|---|---|---|
| CR-28 | At the candidate prices the platform margin is 17%, 28% and 40% against the 55% floor (cost model run in Docker) | A | **Open**, Founder: FD-16 keeps the floor and serves pilots without a price |
| CR-29 | Sandbox-only publishing (FD-24) means a pilot owner's real page does not receive posts until the Founder lifts the limit | B | **Open**, Founder action FA-3; shadow mode until then |
| CR-30 | The pilot without lead handling (no channel) cannot show the bride-enquiry journey | B | **Open**: set expectations; S4 comes after the pilot |
| CR-31 | Counsel, WhatsApp template approval and Meta review are on the critical path | B | **Open**, Founder FA-1 to FA-3; dates in the plan page |
| CR-32 | The two-minutes-a-day owner target is unproven | C | **Open**: pilot measures it; FD-3 names the trigger |
| CR-33 | **FD-23 derived `SCOPE_CONFIRMATION` from the standing `PublishAuthority`, which would mint a false evidence record** (a boolean with no digest, Decision Space version, target or evidence) and merge the two decisions DC-3 keeps apart | A | **Fixed** by the Enterprise Architect session (REQ-12): scope is a separate per-artifact owner act; packs F, K, G and the decision record corrected |
| CR-34 | The Constitutional Engine `ArtifactBindingEvaluator` accepts any two distinct GUIDs and verifies no evidence; `AgentOperationService.PublishAsync` calls neither `Check` nor the CE | A | **Open**, CE-1 and CE-2 under a new Work Contract; **required before the sandbox limit is lifted** |
| CR-35 | The register's GO for Imagen 4 Fast looks stale: the model appears discontinued | B | **Closed in design (Business Architect)**: Imagen 4 is retired; Vertex `gemini-3.1-flash-lite-image` recommended (about ₹3.6 an image, global processing); the Founder accepts vendor, price and processing region |
| CR-36 | `CSAM_DETECTED`, which C-061 says the platform produces, does not exist in the Constitutional Engine; C-061's cost note understates the scan price about tenfold | B | **Closed in design (EA section 5)**: `CSAM_DETECTED` specified; built under the CE-hardening Work Contract draft; cost note is the Founder's to correct |

Totals: 36 findings; 20 fixed in this pass, 3 accepted or open by design, 13 open with an owner. None of the open items blocks the
first slice except the Enterprise Architect's ADRs (gate 2); CR-34 blocks lifting the sandbox limit.

## 4. Simulation 1: The Platform IT Expert Builds Pack A, Then The Rest

Method: take the role of the implementer. For each pack work component, try to write the test list, the files and the first
failing test **without asking a question**; every question that could not be answered from the pack is a gap.

| Step | Question the implementer asks | Answer found | Gap and fix |
|---|---|---|---|
| A1 | What exactly is in `args` for each tool? | Not stated | Gap CR-12: schemas added |
| A2 | Where do I read which tools a skill may ask for? | Not stated | Gap CR-13: file named |
| A3 | How does DMA resume on another replica? | Generator wording | Gap CR-11: step functions |
| A4 | Does the loop run in a new workflow? | Not stated | Gap CR-14: runs inside the dispatch activity |
| A5 | Where is loop state stored? | "Extends InvocationStore" | Gap CR-17: named backend |
| A6 | Who reserves cost: the tool or the gateway? | Two statements | Gap CR-15: fixed |
| A7 | Which command runs which test? | Not stated in packs | Gap: start-here section 4 |
| A8 | Where are the replay conversations? | In HTML pages | Gap CR-25: fixture extraction |
| A9 | What are the switch names and where do they live? | Invented names | Gap CR-2: settings policy keys |
| A10 | What infrastructure must exist before Demo? | Scattered | Gap CR-26: one table |
| F1 | Which service creates the item from a proposal and how is the digest formed? | `ProposeAsync` through a new wrapper; digest by `RealWorkDigest.Of`; `sha256:` conversion only in `ProposalApplier` | None |
| F2 | How does the owner's approval become the CE-binding evidence? | Mapping table in section 2a | Depends on REQ-12 (Enterprise Architect) |
| G1 | How does Instagram get the image? | Delivery URL service, 15 minutes, single use | None |
| G2 | What if the publish call times out? | `RECONCILING`, read the container first, never publish twice | None |
| K1 | Which Temporal task queue and worker? | Not stated | Open CR-22 |
| I1 | What decides "claims" without a model? | Pattern first; model advisory only, can only raise a verdict | None |
| C1 | Which secret holds the Places key and which registry row? | Not stated | Open: start-here section 6 lists it as an infrastructure item to authorize |
| E1 | Which scanner? | Interface only | Open REQ-13 |

Result: ten gaps found in pack A alone and fixed; two remain with named owners (CR-22, REQ-13); the rest of the questions were
answered by the packs.

## 5. Simulation 2: Rupali (The Customer) And The Founder

Scenario: a Pune bridal makeup artist on Starter, pilot owner number one, from first conversation to a month in, using the
packs as written. Numbers are from the Docker run of the Founder's own cost model (`cost-model.js`, P50 with the 50% buffer).

| Moment | What Rupali sees | What the packs do | Gap and result |
|---|---|---|---|
| Day 0, first chat | The profiling conversation: one question at a time, reflecting what was seen | Reads Places and her website; her Instagram posts come only from her own connection | CR-18: asks her to connect Instagram on Meta's own screen; without it the rhythm is "not observed" |
| Day 0, first picture | A scorecard with evidence, "not enough information" where thin | Pack C facts, Said and Observed side by side | Works on public Places data and site audit; Instagram rhythm needs the connection |
| Day 1 onward | One WhatsApp message a day only on days with items: "three things, about two minutes" | Pack N digest as a utility message about ₹0.115, at most 30 a month (about ₹3.5) | Template approval is a Founder action; portal fallback until then |
| Approving | She taps to see each exact post and approves (act 1); the system proposes the week's slots and she confirms the plan once from the digest, one record per slot (act 2) | Agent Operation item approval, then a per-artifact scope act (REQ-12 corrected FD-23) | Two taps instead of a standing permission; still about two minutes a day; the Constitutional Engine hardening (CE-2) must land before live publishing |
| Publishing | The post goes out at a sensible time, inside caps, after her approval | Pack K planner, pack G executor | **Sandbox only**: her real Instagram gets nothing until the Founder lifts the limit for her (CR-29) |
| A bad moment | A skin-reaction message at night | Floor alert bypasses quiet hours | No inbox channel in the pilot, so no live path (CR-30) |
| She revokes Instagram | One plain message; queued posts stop at once | Pack H event and K cancel | Works |
| A month in | A weekly line in the digest; an improvement view only when 60 days of data exist | Packs B and L | Says "not enough data" honestly until then |

Owner effort: about two minutes a day of approving, about an hour a month, one WhatsApp message on active days. First
value: a confirmed picture in the first conversation; first published post waits for the sandbox lift.

Founder view of the same month (cost model, Docker run):

| Plan | Platform cost with 50% buffer, infrastructure and included boost | Price that meets the 55% floor (incl. GST) | Candidate price | Margin at candidate |
|---|---|---|---|---|
| Starter | ₹701 | ₹1,838 | ₹999 | 17% |
| Runner | ₹1,226 | ₹3,215 | ₹1,999 | 28% |
| Winner | ₹1,776 | ₹4,657 | ₹3,499 | 40% |

Monthly activity at P50 for Starter: about 144 reads, 217 mid-tier model calls, 17 frontier calls, 15 images. The owner digest
adds about ₹3.5. So the digest is not what moves the margin; the candidate prices are. FD-16 stands: keep the floor, serve named
pilot owners without a customer price, and set prices from the measured pilot.

What the Founder still has to do for this to run: engage counsel (FA-1), submit nine WhatsApp templates (FA-2), choose the pilot
owner and lift the sandbox limit for her (FA-3), start any deployment or connection (FA-4), and ask the Enterprise Architect to
record the ADRs (FA-5).

## 6. What Changed Because Of These Reviews

| Output | Change |
|---|---|
| Packs A, C, D, F, H, K, M, N | Corrections and "decided since" notes listed in section 3 |
| Tool-loop schema | Nine closed `args` schemas tied to tool and group |
| ADR request list | REQ-10 to REQ-13 and four corrections |
| Mesh reference | Section 5.1 corrections |
| Decision record | FD-7 cost basis corrected |
| New | Start-here page and this record |
| Pages | The pages are updated with these findings in the same pass |

## 7. Enterprise Architect Single-Pass Session (requested by the Founder, 2026-12-10)

Method: one read/write session of the Enterprise Architect office, single pass, limited to ADR-061, its session record and one
ADR-index row; the packs and the decision record were not editable by it. Record:
[dma-mesh-ea-decisions-2026-12-10.md](dma-mesh-ea-decisions-2026-12-10.md); ADR:
[ADR-061](../../../adr/ADR-061-content-safety-scanner-for-generated-media.md) (PROPOSED).

| Request | Decision | Effect on the packs |
|---|---|---|
| REQ-13 content safety scanner | **Azure AI Content Safety in `southindia`, a library in AI Runtime behind `IContentSafetyScanner`, via the gateway tool `content_safety.scan`**; scan the exact post-label bytes; fail closed; no bytes kept in quarantine; reportable class halts the relationship and goes to a designated officer by a counsel-defined manual procedure; uploads off | Pack E: new section 6.2, state order (label then scan), preflight, quarantine table, eight new tests (GE-R016 to R023), scan units in pack M, rule sets in pack I, operator alerts in pack N |
| REQ-12 two lifecycles | **Accept with conditions; the publish-authority scope mapping is rejected.** Item approval may be `APPROVAL`; `SCOPE_CONFIRMATION` is a separate per-artifact owner act; `PublishAuthority` stays a permission gate | Packs F, K, G and FD-23 corrected; nine new tests in F (GF-R017 to R025), three in G (GG-R018 to R020); CE-1 to CE-3 raised |

All of the session's recommended pack and record changes were applied in this pass. Two points it adds to the critique:
CR-34 (the evaluator verifies no evidence; `PublishAsync` does not call `Check` or the CE) and CR-35 (the Imagen vendor appears
discontinued). The session also disclosed one empty host `python3` call (no script, no file touched); the same applies to one
`python3 --version` call earlier in this work. Neither executed a check.

## 7a. Four Further Office Sessions (2026-12-10, batch 3)

Enterprise Architect (ADR-062 to ADR-068), Business Architect (image vendor), Platform Architect (infrastructure), Platform IT Expert (facts, docs only). New findings, all recorded in the packs ("1a" sections):

| # | Finding | Class | Status |
|---|---|---|---|
| CR-37 | **The built Meta connection requests three Page scopes only**, so Instagram publish and read are unreachable until a scope-extension step and the tester app | A | **Open**, new first Work Component of pack G |
| CR-38 | Pack G's "single-use 15-minute" image URL was unproven; rewritten as multi-fetch | B | Fixed |
| CR-39 | Missing Instagram rules (JPEG only, caption and hashtag limits, 400 containers a day, Page Publishing Authorization, `config_issue`, AI flag, permalink read) | B | Fixed in pack G |
| CR-40 | Executors were described as gateway tools; ADR-063 makes them `ICustomerConnectionInterface` operations in Business Platform | B | Fixed (pack G, decision record FD-10) |
| CR-41 | The stop switch was a deployment setting; a deployment is not "one invocation" | B | Fixed (Business Platform data, FD-11) |
| CR-42 | Fire time after an outage: due timers fire together, so dispatch re-checks quiet window, cap and gap | B | Fixed (pack K) |
| CR-43 | ADR-015's Temporal Cloud price looks stale and Cloud wiring is absent from Terraform | C | **Open**, EA and Founder before any UAT |
| CR-44 | The fetch worker's token authentication departs from ADR-049 mutual TLS | A | **Open**, EA and Security Architect |
| CR-45 | A policy-service outage must be a system hold the owner cannot approve away | B | Fixed (pack I, ADR-067) |

## 8. Outstanding After This Pass

| # | Item | Owner |
|---|---|---|
| 1 | Enterprise Architect records REQ-01 to REQ-07, REQ-10 and REQ-11 as ADRs or references; Founder accepts or amends ADR-061; CE-1 to CE-3 get a Work Contract (CE-2 before the sandbox limit is lifted) | Enterprise Architect, Founder |
| 2 | Counsel brief (labels, likeness, DPDP, retention, WhatsApp AI clause, review replies, tax of an included boost, safety reporting) | Founder |
| 3 | Push and open the pull requests, in order | Chief Solution Architect on the Founder's word |
| 4 | Founder confirms the delegated decisions on review | Founder |
