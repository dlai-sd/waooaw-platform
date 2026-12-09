# Handover to the Chief Solution Architect: the DMA brainstorm exercise

**From:** Chief Enterprise Architect (Office 04), Founder session of 9 December 2026
**To:** Chief Solution Architect (Office 05)
**Status of everything in this folder:** proposal and evidence for Founder validation. Nothing here changes `ROADMAP.md`, the reference architecture or any ADR, and no implementation is authorised.
**Where it lives:** `strategy/dma-brainstorm/` (open `index.html`; static files, no build; all links are relative).

---

## 1. Read this first (two minutes)

The Founder and I spent one long session turning one question, "what should a Digital Marketing Agent (DMA) really do for a small Indian local business, and how do we build it inside WAOOAW?", into a connected body of work:

- **Needs to skills:** 22 customer needs mapped to industry skills, then to **42 DMA skills** (35 build units) with outcome, goal measure, dependencies, outside gates and plan placement (Starter, Runner, Winner).
- **A skill standard:** every skill is about **90% AI and 10% structure**: observe, infer, explain, simulate, act, **improve** (Improve is the major dimension).
- **Walkthroughs:** every skill has a worked customer journey; five have interactive walkthroughs (profiling, content studio, campaign and ads, lead handling, Google profile and reputation).
- **An API mesh:** DMA stays a separate image and works with the platform through **14 API groups**, specified at purpose, shape, error and conformance-case level in three batches.
- **Money and delivery:** a reverse-journey cost estimator, a mock-up of a Founder pricing screen extension, a delivery path in seven slices, and a pilot-owner test pack with 22 assumptions.
- **Evidence on the outside world:** Meta, Google, WhatsApp, Razorpay and media-vendor research with sources and dates, and a Go / No-Go register.

**What you must know before you start:** your standard says you *decompose the reference architecture and do not redesign it*. Most of this work is **Enterprise Architect input that is not yet reference architecture.** Section 3 lists what must be promoted (reference documents and ADRs) before you can decompose it without inventing design. Section 9 lists the stop conditions.

---

## 2. What the Founder has decided (these are fixed)

All dated 9 December 2026 unless stated.

| # | Decision | Where recorded |
|---|---|---|
| D1 | Skills follow the 90/10 standard; the loop ends in **Improve** | `package-design.html` section 1b; repository memory |
| D2 | **Propose, platform executes**: DMA returns proposals with empty side effects; the platform approves, pays and acts | `api-mesh-blueprint.html` R1 |
| D3 | **DMA holds no provider or model credentials**; all paid services and provider accounts are reached through platform gateways | `api-mesh-blueprint.html` R2 |
| D4 | **Observation tools** (the read-only tools that read public pages, reviews, search, competitors) are run by the platform behind the gateway; DMA owns only what to read and how to interpret it | `api-mesh-blueprint.html` section 7 |
| D5 | One **conversational voice** for everything an owner or customer reads (consultative, one objective question at a time, reflect first, never ask what can be observed, kindly challenge a claim with evidence, say what is unknown) | `api-mesh-blueprint.html` R11; `profiling-walkthrough.html` |
| D6 | **Allowances, including the monthly read budget, come from the reverse-journey estimate**: each skill's monthly activity, simulated, plus a **50% buffer** | `cost-estimator.html` |
| D7 | **Top-up:** an owner may buy extra credit; one top-up pack costs **25% of the monthly hire price** (this revives the top-up idea in `architecture/reference/billing/dma-bundle-definitions.md` section 5) | `cost-estimator.html` |
| D8 | **Rule sets** (consent, policy, claims, voice) are maintained by the **Founder and/or the domain owner**; counsel advises but does not own them | `cost-estimator.html` |
| D9 | **Customers see the package price only**, with the skill list; per-skill prices are internal | `pricing-screen-mockup.html` |
| D10 | **No code change to the real pricing screen now** | `pricing-screen-mockup.html` |
| D11 | Contacts **merge automatically only when the person typed the link herself**; otherwise the owner confirms | `mesh-contracts-level-2.html` |
| D12 | Executor build order: **Instagram publish, then owner-approved reply executors, then boost** | `mesh-contracts-level-2.html` |
| D13 | Customers **bring their own social accounts** (WAOOAW does not create or hold them); the profiler detects a missing or thin presence and routes to guided set-up and repair skills | `package-design.html` section 4b |
| D14 | Every package includes a WAOOAW-paid boost: **₹300 Starter, ₹500 Runner, ₹500 Winner** a month (decided 6 Dec; recorded as roadmap D14) | `dma-roadmap.html` |
| D15 | Production website live **15 Jan 2027** (gates Razorpay live keys) | `dma-roadmap.html` D19 |

Still **undecided** (do not design around them as if settled): package prices and the margin floor (the estimator shows the candidate prices do not fit at a 55% floor), whether the included boost sits inside a skill or as a package line, the WhatsApp partner choice (parked), ledger retention (needs counsel), and the legal questions in section 8.

---

## 3. What to promote before you decompose (reference architecture and ADRs)

Your reasoning order starts from the reference architecture and approved ADRs. These items are **not yet there**. I recommend the Founder authorise the Enterprise Architect office to promote them, in this order, so you are not forced to invent design.

| Promote | Content | Why you need it | Existing document to extend |
|---|---|---|---|
| **ADR: DMA/platform trust boundary** | D2 and D3: proposals only, platform executes; no credentials in DMA; one door through gateways; fail closed | Every interface you define depends on it | `adr/ADR-049-agent-runtime-adapter-transport-and-isolation.md`, `adr/ADR-046-workload-identity-and-service-authentication.md` |
| **ADR: Skill unit standard** | The skill template (connect, baseline, goal, six steps, improvement score, guard rails, prompt layers L1 to L6), the 90/10 rule, versioning and replay | Defines what a "skill" is as a deployable unit | `architecture/reference/agents/AGENT-AUTHORING-GUIDE.md`; `src/digital-marketing-agent/contracts/employment-interface-manifest.v1.json` |
| **ADR: Platform tool gateway** | The 14 API groups and the gateway as the only path to providers and paid services; observation tools in the platform (D4) | Fixes ownership of C, D, E, G, M | `architecture/reference/components/dma-content-and-social-publication-solution-contract.md`; `dma-demand-search-lifecycle-and-advanced-solution-contract.md` |
| **ADR: Credit guard and cost ladder** | Estimate, reserve, commit, release; ladder rungs; plan allowances from the reverse estimate; top-up at 25% (D6, D7) | Cost control is a cross-cutting contract | `adr/ADR-029-multi-provider-llm-strategy.md`; `architecture/reference/billing/dma-bundle-definitions.md`; WC-174 pricing engine |
| **Reference: consent and policy service** | Checks, verdicts, rule-set ownership (D8), the voice check (D5) | Needed by every outbound action | Constitutional claims on consent; `legal/` pages |
| **Reference: unified inbox and contact record; improvement ledger** | Section 5 of the level-2 contracts; retention pending counsel | New platform capabilities with data ownership questions for the Data Architect | `architecture/reference/relationship-workspace-*` |
| **Amend ADR-026** | The boost decision (D14) and the customer-funded wallet row conflict (see section 7) | Money model must be consistent | `adr/ADR-026-centralized-ad-account-management.md` |

If the Founder prefers, you may instead treat the **mesh pages as the approved input** by an explicit Founder instruction; record that instruction so the traceability holds.

---

## 4. What is where, why, and when to use it

All files are in `strategy/dma-brainstorm/`. "Primary reader" is who benefits most from it.

### 4.1 Start here

| File | What it is | Why it exists | Use it when | Primary reader |
|---|---|---|---|---|
| `index.html` | The hub: needs to roles to skills map, with links to every page | One entry point and the original needs-to-skills analysis | You need the whole picture or a link | Everyone |
| `README.md` | A table of every page | Orientation in the repository | First look | Everyone |
| `critique-round-1.html` | A hostile review of the skill map and the Founder's four decisions that fixed it | Shows what was wrong and why the model has three kinds of link, platform services and owner inputs | You wonder why the model is shaped as it is | Solution Architect, Business Architect |

### 4.2 The skills

| File | What it is | Why | Use it when | Reader |
|---|---|---|---|---|
| `journey.html` | Connected map of all 42 skills (35 build units), computed checks, gap log (about 70 rows), dependency table, platform services list, owner inputs | The single place to see skills, plans, dependencies and gaps together | Decomposing: it is your component and dependency list | Solution Architect |
| `skill.html?id=` | One worked journey per skill: connect, baseline, goal ladder, six steps, 90-day journey, guard rails, prompt, risks, gaps | The requirement for each skill in one template | Writing a skill's interface and acceptance oracles | Solution Architect, AI Architect |
| `skills-data.js`, `skills-full-a.js` to `-d.js` | The data behind both pages: inventory, plan depth, needs, any-of, learns-from, services used, owner inputs, units, gap log, full journeys | One source so pages cannot drift; **machine-readable seed for your catalogue manifest** | Generating the skill catalogue, matrices, traceability | Solution Architect |
| `package-design.html` | Inventory, Starter/Runner/Winner placement, customer lanes (no presence, thin, strong), validation of the packages, the 90/10 standard | Package design and why Starter is small | Product and pricing alignment | Business Architect |

### 4.3 Walkthroughs (how the agent behaves)

| File | Covers | Use it for |
|---|---|---|
| `profiling-walkthrough.html` | Customer profiling for a beauty artist, onboarding by connection (never passwords), the prompt stack L1 to L6, the house voice | The reference for conversational behaviour and the prompt layer model |
| `content-studio-walkthrough.html` | Theme to published reel on a credit-safe ladder, with a credit calculator | Credit guard, media gateway and ladder behaviour |
| `campaign-walkthrough.html` | Offer to closing report, readiness check, stop rules, test-small-then-scale what-if | Campaign manager, ads, spend caps |
| `lead-handling-walkthrough.html` | First message to booked trial, hand-over rules, channel rules, speed what-if | Inbox, consent and policy, hand-over |
| `google-reputation-walkthrough.html` | Service-area Google profile, reviews, a bad review | Google executors and review rules |

Each ends with a **gaps** table; those rows feed the gap log in `journey.html`.

### 4.4 The mesh (your main input)

| File | What it is | Use it when |
|---|---|---|
| `api-mesh-blueprint.html` | The picture: layers, the 14 API groups, a skill-by-API matrix computed from the skill data, three flows, **eleven rules** | You set the trust boundary and the API inventory |
| `mesh-contracts-level-1.html` | Observation gateway, consent and policy API, credit guard: shared envelope, JSON scenarios, checks, errors, 11 conformance cases | Drafting those three contracts and their acceptance tests |
| `mesh-contracts-level-2.html` | Inbox and contact record, improvement ledger and benchmark store, provider executors (catalogue with live status): 14 scenarios, 14 cases | Drafting those contracts; deciding executor order |
| `mesh-contracts-level-3.html` | Skill invocation, inference, media, approvals, connections, scheduler, owner notifications; what exists today for each; 14 cases | Drafting the rest and finding reuse |

The three "levels" are batches ordered by build pressure, not layers.

### 4.5 Money

| File | What it is | Use it when |
|---|---|---|
| `cost-estimator.html` and `cost-model.js` | Reverse-journey estimate: per-skill monthly activity, 1,000 simulated months, 50% buffer, plan budgets, allowances (including the read budget), price that fits the floor, sensitivity | Sizing allowances and quotas; the credit guard defaults |
| `pricing-screen-mockup.html` | A Founder pricing screen extension (skill price book, guidance column, package totals, export) | Briefing the Business Architect and any later screen work (not authorised now) |

### 4.6 Delivery and validation

| File | What it is | Use it when |
|---|---|---|
| `delivery-path.html` | A day in the finished mesh; seven slices S0 to S6, each end to end, with outside gates and exit tests; the environment ladder; the six-stage safe skill rollout | **Ordering your Work Components** |
| `pilot-test-pack.html` | 22 assumptions with pass lines, who to invite, a 60-minute session, shadow-run rules | Deciding what to build on evidence; acceptance planning |

### 4.7 Outside-world evidence and Founder actions

| File | What it is | Use it when |
|---|---|---|
| `go-no-go.html` | The register: what Meta, Google, WhatsApp, Razorpay and media vendors allow, with evidence, dates and verdicts (GO, GO-WITH-CHANGE, NO-GO, UNVERIFIED) | Any interface that touches a provider; cite it as evidence |
| `dma-roadmap.html` | Four value iterations, readiness heat map, decisions, long-lead items | Understanding priorities; this is a proposal, not the roadmap |
| `long-lead-playbook.html` | Step-by-step playbook for the slow outside approvals (Meta, Google, WhatsApp, Razorpay, media vendors, website, DPDP, pilot clients) with owners and a timeline | Sequencing dependencies |
| `app-review-package.html` | The Meta App Review package: new production app, login configuration, usage texts, recording script, test-call log | Connections and the Meta executors |
| `agent-assist-kit.html` | Meta MCP servers and ready prompts and drafts (support case, partner RFP) | Founder or operator tasks |
| `provider-hook-design.html` | The Founder Providers page as a control tower (self set-up and customer configuration) | Connections and the provider admin surface |

---

## 5. Objectives and expected outcomes

**The objective of this whole body of work:** give the Founder and the architects a validated, connected requirement set for a DMA that is genuinely AI-led, separate as an image, and economically viable, before any code is written.

**What I expect you to produce from it** (in your standard's terms):

1. **Component decomposition** of the DMA image and the platform capabilities it needs: single-responsibility components, interfaces only through defined contracts. Seed: `journey.html` units, platform services, API groups.
2. **API and event contracts** for the 14 groups: named in ubiquitous language, with identity, authorisation, idempotency, versioning, limits, success and error semantics, timeouts, retries, observability. Seed: the three contract pages (shapes are proposals; field names may change).
3. **A skill catalogue manifest and artifact schemas** generated from `skills-data.js`, aligned with the existing `employment-interface-manifest.v1.json` and `content-social-manifest.v1.json`.
4. **Acceptance oracles and a test portfolio** from the 39 conformance cases, the walkthrough conversations (replay tests) and the pilot assumptions.
5. **Dependency-ordered Work Components** following slices S0 to S6 in `delivery-path.html`, each with exact scope, prerequisites, outputs, exclusions and executable evidence.
6. **Rollout, rollback and recovery** per skill using the six-stage rollout, kill switch and fail-closed rules.

**Outcomes the Founder expects to see:** a DMA that observes real evidence instead of trusting field values; owners who spend minutes a week on approvals; credits not burnt by trial and error; improvement shown per skill against the owner's own baseline; and a package price the customer understands.

---

## 6. Who uses the outcomes, and how

| Role | Uses | How |
|---|---|---|
| Founder | Hub, delivery path, estimator, pricing mock-up, pilot pack, decisions list | Validates; decides prices, boost, partner, counsel; authorises any implementation |
| Enterprise Architect (me) | Everything above section 3 | Promotes agreed items to reference architecture and ADRs; keeps research current |
| **Solution Architect (you)** | Skills map and data, mesh pages, delivery path | Decomposes, specifies contracts, orders Work Components |
| Business Architect | Package design, estimator, pricing mock-up, skill journeys | Package contents, prices, plan wording, top-up |
| Data Architect | Contact record, improvement ledger, benchmarks, provenance tags | Data ownership, classification, retention (counsel) |
| Security Architect | Trust boundary rules, executors, connections, consent and policy | Threat model for gateway, credentials, take-over, erasure |
| AI Architect | Prompt layers L1 to L6, inference gateway, voice check, replay tests | Prompt registry, tiers, evaluation |
| Platform Architect | Gateway, scheduler, executors, UAT and production gates | Infrastructure for gateways, queues, environments |
| Test Champion and acceptance | Walkthroughs, conformance cases, pilot pack | Replay and acceptance scenarios with synthetic customers (ADR-054 to 056) |
| Build agents | Your Work Components | Implementation only after authorisation |

---

## 7. How to create it in synergy with current WAOOAW design and engineering

### 7.1 Reuse before building (from the 9 December code survey)

| This exercise needs | Already in the repository | Action |
|---|---|---|
| A separate private DMA image called only by the runtime | `src/digital-marketing-agent/Dockerfile`; `ca-<env>-dma` container app, no public ingress, ports 8443 and private mTLS 8444 (Terraform `phase2/modules/workload`); ADR-049 | **Reuse** |
| Workload identity, short-lived service tokens | `domain-adapter-dma` identity, ADR-046, credential issuer | **Reuse**; add operation and artifact binding |
| Skills that only propose | `digital_marketing/skills.py` returns `sideEffects: []` | **Keep as the rule** (D2) |
| A skill manifest and contracts | `src/digital-marketing-agent/contracts/` (employment interface, planning, outcome, content-social, schemas) | **Extend** |
| Inference, model registry, credential resolution | `src/ai-runtime`; Founder Models registry WC-198 (`LlmModelAdminController.cs`); ADR-029 | **Reuse** for the inference gateway |
| Approvals | Approval and inference-approval surfaces in the business platform | **Extend** with exact-hash approvals and exception-only mode |
| Connections and the vault | `ProviderConnectionsController`, `ProviderCredentialResolver`, Key Vault | **Reuse**; add scope upgrade and repair events |
| Owner notifications | Owner WhatsApp journey and outbox, email alerts | **Extend** (digest, urgency, owner hours and language) |
| Pricing, components and recipes | Pricing admin (WC-174, WC-136 components) | **Extend later**, not now (D10) |
| Billing and top-ups | `dma-bundle-definitions.md`, billing services | **Extend** with D6 and D7 |
| Workflows and queues | Temporal in the runtime; WhatsApp outbox worker | **Reuse** for executors and the scheduler |
| Provider tools | `mcp/` instagram, facebook, platform analytics (emulators wired to a local server); Meta ads and Google ads emulators; Facebook text publish live for testers | **Replace emulators with executors** one by one (D12) |
| Acceptance with synthetic customers | ADR-054 to 056; the acceptance harness | **Reuse** for replay and conformance |

### 7.2 Engineering practices you must follow

- **Validation is Docker only.** No host Python environment or host runner; use the repository's approved Docker runners. If a runner is missing, stop and report.
- **Work Contract first.** Implementation needs a Work Contract and explicit Founder authorisation for the session (the implementation gate). A GitHub issue or priority label is not authorisation.
- **Branches and commits.** `ib/{number}/{slug}`; conventional commits `type(scope): subject` with the repository's type and scope lists (`validation/commit-message-policy.json`); subjects must not be sentence-case or start with a capital word. Include the `Co-authored-by` trailer.
- **PR preparation has one path:** `scripts/prepare_pr_body.sh` (pre-checks run once per candidate; CI Validation Speed Policy V9 to V12). The body file must sit inside the repository; the script requires the expected worktree and head. Run the platform state refresh before the final commit.
- **Coverage gates stay authoritative:** 90% line and 80% branch on merge; do not lower thresholds.
- **No self-merge.** The Founder reviews and merges.
- **Never** put credentials, tokens or passwords in chat, files or logs; connections go through each platform's own Allow screen.
- **`ROADMAP.md`** and the reserved Work Contract numbers need the Founder's written approval.

### 7.3 Where this work will meet the constitution

Cite the existing constitutional claims rather than new ones: honest limitation (C-049), approval evidence and consent (C-023, C-059, C-063), the provider-spend rules (C-056 and the ad wallet row), margin floor and top-ups (C-088 to C-091), and content safety (C-061). Check each against the current claim text before you cite it; I used them from memory of the repository references.

---

## 8. Known conflicts, risks and discrepancies (resolve or raise)

| # | Item | Detail | Owner |
|---|---|---|---|
| 1 | **Prices do not fit the floor** | Under my estimates, with a 55% margin floor, Starter, Runner and Winner fit from about ₹1,838, ₹3,215 and ₹4,657; candidate prices are ₹999/₹1,999/₹3,499 (billing note) or ₹1,499/₹2,499/₹3,999 (spec) | Founder, Business Architect |
| 2 | **Bundle document is stale in places** | Avatar minute ₹14.38 in the document against about ₹85 from the 9 Dec research; Kling is a No-Go direct vendor; mid-tier call allowances (80) are far below the reverse estimate | Business Architect |
| 3 | **ADR-026 versus the included boost** | ADR-026 uses WAOOAW-owned ad accounts (consistent) but also a customer-funded wallet, Invoice 2 and a 10% fee (inconsistent with D14) | Enterprise Architect, Founder |
| 4 | **"Customer pays nothing"** | Now "nothing beyond the hire unless they choose a top-up" (D7); wording must be consistent in terms and screens | Business Architect, counsel |
| 5 | **Tier-3 cross-customer learning** | Pooling customers' data conflicts with Meta and Google terms; the ledger and benchmarks are per customer plus public data only | Security, Data Architects |
| 6 | **Ledger retention** | Google-derived data may be kept at most 30 days; derived numbers would be kept longer | Counsel |
| 7 | **AI media labels, likeness, DPDP** | India's IT Rules amendment (in force 20 Feb 2026), ASCI guidelines (about 29 Dec 2026) and DPDP Rules (about May 2027) shape the media gateway and consent API; I could not open the Gazette text itself | Counsel |
| 8 | **WhatsApp for the agent's own number** | Meta's AI-provider clause (Terms 4.7) is uncertain; Starter's owner-to-agent WhatsApp is a platform service; the business's own number needs the partner route (parked) | Founder |
| 9 | **Graph API version** | The code defaults to v21.0, which expires 21 Jan 2027 | Platform, Solution Architect |
| 10 | **Skill numbering** | My IDs (for example `4`, `P5`, `TH`) differ from the DMA specification's numbering in places; reconcile in the catalogue manifest | Solution Architect |
| 11 | **Status labels are mine** | "Guard rails only", "contract only" etc. come from one code survey; confirm per skill when you groom each Work Component | Solution Architect |
| 12 | **Numbers are estimates** | Activity per skill, reply-speed and review lifts, test accuracy are my placeholders; the pilot pack replaces them | Test Champion, Founder |

---

## 9. When to stop and raise a blocker

Raise a Constitutional Blocker to the Enterprise Architect (do not fix silently) if you find any of these:

- A mesh group, platform service or skill that has **no owner or overlaps another** (for example inbox versus the existing owner-message outbox).
- An interface that needs a **technology choice not covered by an ADR** (queue, store, gateway product).
- A requirement that **conflicts with a constitutional claim** or with an existing ADR (see section 8, items 3 and 5).
- A **missing acceptance oracle** or target (for example the read cost per source, which is a placeholder).
- Anything that would give DMA a credential, a direct provider call or a side effect (violates D2, D3).
- A legal or privacy question that needs counsel (section 8, items 6 and 7): **stop and route it; do not decide it.**

---

## 10. Counsel, evidence quality and how to keep this current

- **Counsel:** the repository requires Founder-directed qualified external counsel to close legal and privacy decisions; none is named. The Founder engages one and receives written advice, stored outside the repository (privileged), with a one-line decision and date recorded in the Go / No-Go register. The legal questions collected across the pages can go as one brief.
- **Evidence quality:** outside-world facts were read from official pages on **9 December 2026** and are marked verified, secondary or unverified in `go-no-go.html`; re-read them before relying on them in a contract. Repository facts come from a read-only code survey that distinguished "verified in code" from "document only". Everything else is judgement.
- **Keeping pages current:** the skill, plan, dependency and gap pages are generated from `skills-data.js` and `skills-full-*.js`; the cost pages from `cost-model.js`. Change the data, not the pages.
- **Running locally:** serve the folder with any static server (for example `node` in Docker); open `index.html`.

---

## 11. Glossary

| Term | Meaning |
|---|---|
| **Skill** | One standalone unit of DMA capability with a goal, measure, dependencies and a six-step loop |
| **Build unit** | One or more skills delivered together (for example social publishing is Instagram plus Facebook) |
| **Capability** | A customer-facing group of build units (for example "Be found") |
| **Mesh group** | One of the 14 API groups between DMA and the platform (A to N) |
| **Platform service** | A shared capability every skill uses (consent, approvals, credit guard and so on) |
| **Needs / any-of / learns-from / uses** | The four link kinds in the data: required inputs, one-of inputs, the monthly improvement loop, platform services |
| **Ladder** | Idea, sketch, preview, final: a costly generation never runs before its cheaper rung is approved |
| **Credit guard** | The estimate, reserve, commit and release mechanism that enforces allowances and caps |
| **Lane** | The customer's starting point: no presence, thin presence, strong presence |
| **Slice** | A delivery step that works end to end (S0 to S6) |
| **Executor** | The platform component that turns an approved artifact into a provider action |
| **House voice** | The one conversational conduct (D5) applied to every owner-facing line |
