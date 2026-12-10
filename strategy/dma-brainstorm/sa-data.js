/* Solution architecture data (Chief Solution Architect, Office 05). One source for the three pages.
   Facts are from the repository on 10 Dec 2026. Status words are mine and move with the pull requests. */
window.SA = {
asOf: '10 Dec 2026',
branchRef: 'ib/208/dma-mesh-promotion',

// Documents the Solution Architect office produced or relies on. f = repository path.
DOCS: {
 ref:   {t:'DMA and Platform Mesh Reference (candidate)', f:'architecture/reference/components/dma-platform-mesh-reference.md'},
 req:   {t:'ADR requests REQ-01 to REQ-09 to the Enterprise Architect', f:'architecture/reference/components/dma-platform-mesh-adr-requests.md'},
 wc208: {t:'WC-208 contract: promotion and ADR requests', f:'work-contracts/WC-208-dma-mesh-promotion-and-adr-requests.md'},
 wc209: {t:'WC-209 contract: solution architecture section on this hub', f:'work-contracts/WC-209-solution-architecture-section-on-the-hub.md'},
 handover: {t:'Handover from the Enterprise Architect', f:'strategy/dma-brainstorm/HANDOVER-TO-SOLUTION-ARCHITECT.md'},
 adr042: {t:'ADR-042 Provider registry and Constitutional Tool Gateway', f:'adr/ADR-042-provider-registry-constitutional-tool-gateway.md'},
 adr043: {t:'ADR-043 Skill architecture standard', f:'adr/ADR-043-skill-architecture-standard.md'},
 adr034: {t:'ADR-034 Billing engine (WBE)', f:'adr/ADR-034-waooaw-billing-engine.md'},
 adr049: {t:'ADR-049 Agent runtime adapter transport and isolation', f:'adr/ADR-049-agent-runtime-adapter-transport-and-isolation.md'},
 adr059: {t:'ADR-059 Employment channel trust boundary', f:'adr/ADR-059-employment-channel-trust-boundary-and-trial-conversation.md'},
 adr026: {t:'ADR-026 Centralized ad account management', f:'adr/ADR-026-centralized-ad-account-management.md'},
 pub:   {t:'DMA content and social publication contract (B1/B2)', f:'architecture/reference/components/dma-content-and-social-publication-solution-contract.md'},
 cde:   {t:'DMA demand, search, lifecycle and advanced contract (C/D/E)', f:'architecture/reference/components/dma-demand-search-lifecycle-and-advanced-solution-contract.md'},
 custody: {t:'Customer connection custody decision, 26 Nov 2026', f:'architecture/reference/security/customer-connection-custody-decision-2026-11-26.md'}
},

// The Solution Architect deliverables from the Founder memo of 10 Dec 2026.
DELIVERABLES: [
 {id:'D1', t:'Promotion into reference architecture and ADR requests', st:'review', pr:'716', wc:'WC-208', doneWhen:'Each item is in architecture/reference/ or has a raised ADR request; nothing is left only in strategy/', note:'Written. Waiting for Founder review and merge.', docs:['ref','req','wc208']},
 {id:'D2', t:'Solution design per API group (14): OpenAPI, shapes, errors, tables with row security, events, DMA-to-platform call path', st:'ready', pr:'', wc:'not yet numbered', doneWhen:'A platform engineer can build each group without asking a question; the 39 conformance cases carried unchanged', note:'Can start now for groups A, D, F, H, K, N (transport-neutral). Others wait for their decisions.', docs:[]},
 {id:'D3', t:'Reuse map: which existing seam each group extends and what is genuinely new', st:'plan', pr:'', wc:'not yet numbered', doneWhen:'No group builds what already exists', note:'First cut is in the group table on the analysis page.', docs:[]},
 {id:'D4', t:'Slice plan S0 to S6: one Work Contract per slice with requirement IDs, tests, Docker path, Demo, UAT, production path', st:'plan', pr:'', wc:'one per slice', doneWhen:'Each contract names its tests, Founder gate and rollback', note:'Slice scope below comes from the EA delivery path.', docs:[]},
 {id:'D5', t:'Production readiness: what is declared but not provisioned, secrets and identities, outside gates', st:'plan', pr:'', wc:'not yet numbered', doneWhen:'A dated list of what blocks production, each with an owner', note:'Outside gates are listed on the EA long-lead playbook.', docs:[]}
],

// Enterprise Architect outcomes, the page that holds each, and the Solution Architect artifacts that answer it.
EA_OUTCOMES: [
 {id:'E1', outcome:'42 skills in 8 capabilities, each following the 90% AI, 10% structure loop that ends in Improve', ea:[['journey.html','Skill journey map'],['package-design.html','Package design and skill standard']], sa:[['ref','Reference section 7: skill unit standard (extends ADR-043)']], del:'D2, D4', st:'part', reqs:['REQ-03'], gap:'Which catalogue is authoritative (BP table or adapter manifest) is open; skill numbering must be reconciled before the catalogue manifest is generated.'},
 {id:'E2', outcome:'DMA stays a separate image; 14 API groups and 11 rules between DMA and the platform', ea:[['api-mesh-blueprint.html','API mesh blueprint']], sa:[['ref','Reference sections 3 to 6: rules TB-1 to TB-13, group table, envelope'],['req','REQ-01: call direction']], del:'D1, D2', st:'part', reqs:['REQ-01'], gap:'Founder accepted the recommendation on 10 Dec 2026: Professional Runtime is the only caller and DMA asks through a tool loop. The Enterprise Architect ADR is still required. See the mesh blueprint.'},
 {id:'E3', outcome:'Observation gateway, consent and policy API and credit guard specified with scenarios and 11 cases', ea:[['mesh-contracts-level-1.html','Mesh contracts, level 1']], sa:[['ref','Reference sections 8.1, 9, 10'],['req','REQ-02, REQ-04, REQ-06']], del:'D1, D2', st:'part', reqs:['REQ-02','REQ-04','REQ-06'], gap:'Gateway form, credit guard placement in WBE and the policy-versus-CE boundary are decisions for the Enterprise Architect.'},
 {id:'E4', outcome:'Inbox and contact record, improvement ledger and benchmarks, provider executors, with 14 cases', ea:[['mesh-contracts-level-2.html','Mesh contracts, level 2']], sa:[['ref','Reference sections 8.2, 8.3, 11, 12'],['req','REQ-02, REQ-07']], del:'D1, D2', st:'part', reqs:['REQ-02','REQ-07'], gap:'Contact data ownership against ADR-057 (still proposed) and retention (counsel) are open.'},
 {id:'E5', outcome:'Skill invocation, inference, media, approvals, connections, scheduler and owner notifications, with 14 cases', ea:[['mesh-contracts-level-3.html','Mesh contracts, level 3']], sa:[['ref','Reference sections 5, 6, 13']], del:'D2', st:'ready', reqs:[], gap:'Groups A, D, F, H, K and N can be specified now.'},
 {id:'E6', outcome:'Reverse-journey cost model: allowances with a 50% buffer, top-up at 25% of the hire price, price guidance', ea:[['cost-estimator.html','Cost estimator'],['pricing-screen-mockup.html','Pricing screen mock-up']], sa:[['ref','Reference section 9'],['req','REQ-04']], del:'D1, D2', st:'block', reqs:['REQ-04','REQ-05'], gap:'Candidate prices do not meet the 55% margin floor (C-089); the bundle document is stale; every metered unit needs a Thread Catalog entry (C-091).'},
 {id:'E7', outcome:'Delivery path: seven slices S0 to S6, each end to end, Demo then UAT then production', ea:[['delivery-path.html','Delivery path']], sa:[['plan','Slice plan on the plan page (deliverable 4)']], del:'D4', st:'plan', reqs:[], gap:'One Work Contract per slice, written when the Founder authorizes each slice.'},
 {id:'E8', outcome:'Pilot-owner test pack: 22 assumptions with pass lines; walkthrough conversations as replay tests', ea:[['pilot-test-pack.html','Pilot test pack'],['profiling-walkthrough.html','Walkthroughs']], sa:[['plan','Test portfolio inside each slice contract (deliverable 4)']], del:'D4', st:'plan', reqs:[], gap:'Estimates for activity and lifts are placeholders until the pilot runs.'},
 {id:'E9', outcome:'Outside-world evidence and long-lead items: Meta, Google, WhatsApp, Razorpay, media vendors, counsel', ea:[['go-no-go.html','Go / No-Go register'],['long-lead-playbook.html','Long-lead playbook']], sa:[['plan','Production readiness list (deliverable 5)']], del:'D5', st:'plan', reqs:['REQ-06'], gap:'Counsel is not engaged; the legal questions are collected, not answered.'},
 {id:'E10', outcome:'Founder decisions D1 to D15 are fixed inputs', ea:[['solution-architect-handover.html','Handover, section 2']], sa:[['ref','Carried through the reference'],['req','REQ-05: D14 against C-056']], del:'D1', st:'part', reqs:['REQ-05'], gap:'D14 (included boost) conflicts with ADR-026 and may conflict with ratified claim C-056.'},
 {id:'E11', outcome:'Reuse of existing seams before building (handover 7.1)', ea:[['solution-architect-handover.html','Handover, section 7.1']], sa:[['ref','Owner and seam columns in reference section 5'],['analysis','Group readiness matrix']], del:'D3', st:'part', reqs:[], gap:'ADR overlap found: gateway (ADR-042), skills (ADR-043), credit guard (ADR-034). These extend, not duplicate.'},
 {id:'E12', outcome:'Money, consent and voice rules hold in every design (propose-platform-executes, no credentials in DMA, one voice)', ea:[['api-mesh-blueprint.html','Rules R1 to R11']], sa:[['ref','Rules TB-1 to TB-13']], del:'D1', st:'review', reqs:[], gap:'Two rules added from the repository: untrusted observed content (C-062) and PII scrubbing (C-078, C-063).'}
],

// The 14 groups. start: now | partial | after. reqs: requests that block the decision part.
GROUPS: [
 {id:'A', n:'Skill invocation', owner:'PR calls the DMA adapter', seam:'ADR-049 transport, ADR-046 identity, employment manifest', today:'Verified in code', reqs:['REQ-01','REQ-03'], start:'now', why:'Body can be written transport-neutral; catalogue source is open.'},
 {id:'B', n:'Customer context and ledger', owner:'BP', seam:'Relationship workspace (ADR-057, proposed)', today:'Partly', reqs:['REQ-07'], start:'after', why:'Data ownership and retention decide the tables.'},
 {id:'C', n:'Observation gateway', owner:'Open (candidate: PR via CTG)', seam:'ADR-042 CTG, ADR-020', today:'Partly', reqs:['REQ-02'], start:'partial', why:'Bodies and cases yes; hosting waits.'},
 {id:'D', n:'Inference gateway', owner:'AIR', seam:'ADR-029, Founder Models registry, ADR-042 llm.complete', today:'Verified in code', reqs:['REQ-03'], start:'now', why:'Exists; adds prompt layers and the estimate hook.'},
 {id:'E', n:'Media gateway', owner:'Open (candidate: AIR)', seam:'Voice and media gateways, WC-062', today:'Partly', reqs:['REQ-02'], start:'partial', why:'Bodies and ladder rules yes; hosting waits.'},
 {id:'F', n:'Approvals', owner:'BP', seam:'Approval and inference-approval surfaces', today:'Verified in code', reqs:['REQ-01'], start:'now', why:'Hash and states yes; transport open.'},
 {id:'G', n:'Execution (executors)', owner:'PR workflow with CTG', seam:'Publication contract section 8, Temporal, WC-149 custody', today:'Partly', reqs:['REQ-02'], start:'partial', why:'Instagram publish first (D12). Boost executors (meta.ads.boost.*) also wait for REQ-05.'},
 {id:'H', n:'Connections', owner:'BP', seam:'ICustomerConnectionInterface, custody decision', today:'Verified in code', reqs:['REQ-02'], start:'now', why:'Adds scope-upgrade and repair events over the existing interface.'},
 {id:'I', n:'Consent and policy', owner:'BP', seam:'Consent rules in the C/D/E contract; CE stays final', today:'Specified only', reqs:['REQ-06'], start:'after', why:'Needs the order and authority against CE.ValidateAction.'},
 {id:'J', n:'Unified inbox and contact record', owner:'BP', seam:'Conversation core, engagement workspace', today:'Partly', reqs:['REQ-07'], start:'after', why:'Aggregate ownership and retention.'},
 {id:'K', n:'Scheduler and publishing queue', owner:'PR (Temporal)', seam:'Temporal workflows, owner outbox', today:'Specified only', reqs:[], start:'now', why:'No open decision.'},
 {id:'L', n:'Events and metrics', owner:'BP event store via PR', seam:'ADR-044 proof sink; BP events', today:'Partly', reqs:['REQ-07'], start:'after', why:'Retention of derived numbers.'},
 {id:'M', n:'Credit and billing', owner:'WBE (ADR-034)', seam:'WC-170 spend chain (authorize, reserve, charge, reconcile in WBE), bucket reserve (ADR-034), Thread Catalog', today:'Partly', reqs:['REQ-04'], start:'after', why:'Extends the WC-170 spend routes and ADR-034; prices and floor are the Founder\u2019s.'},
 {id:'N', n:'Owner notifications', owner:'BP', seam:'Owner WhatsApp journey, outbox, email', today:'Verified in code', reqs:[], start:'now', why:'No open decision.'}
],

// ADR requests (full text in the requests document).
REQS: [
 {id:'REQ-01', t:'Call direction and path between DMA and the platform', kind:'New or amend ADR-049/059', owner:'Enterprise Architect, Security Architect', rec:'Option A: Professional Runtime runs DMA\u2019s tool requests and re-invokes it with results', blocks:'Transport of every group; groups A, F', founder:true, accepted:'Founder accepted the recommendation, 10 Dec 2026. ADR still needed.'},
 {id:'REQ-02', t:'Platform tool gateway: observation, media, executors, custody', kind:'Amend ADR-042', owner:'Enterprise Architect, Platform and Security Architects', rec:'Keep the library form; sources, executors and media jobs become registry rows; observation runs in PR', blocks:'Groups C, E, G, H hosting', founder:false},
 {id:'REQ-03', t:'Skill unit standard for DMA and catalogue authority', kind:'Amend ADR-043, ADR-035', owner:'Enterprise Architect, AI Architect', rec:'The adapter manifest is the source; the BP table is its admitted copy', blocks:'Catalogue manifest; groups A, D', founder:false},
 {id:'REQ-04', t:'Credit guard, cost ladder, Thread Catalog units, top-up', kind:'Amend ADR-034, ADR-024', owner:'Enterprise Architect, Business Architect', rec:'Amend WBE; no new service', blocks:'Group M; slices that spend', founder:false},
 {id:'REQ-05', t:'Included boost against ADR-026 and ratified claim C-056', kind:'Constitutional interpretation', owner:'Enterprise Architect, Founder, counsel', rec:'Treat the included boost as inside C-056 for segregation and visibility; wallet and 10% fee only for a chosen top-up', blocks:'Boost executors and any boost spend', founder:true, accepted:'Founder accepted the recommendation, 10 Dec 2026. EA and counsel to record it.'},
 {id:'REQ-06', t:'Consent and policy service and its boundary with the Constitutional Engine', kind:'New reference and ADR', owner:'Enterprise Architect, Security Architect, Founder (rule sets), counsel', rec:'BP service before approval; CE final at execution; stricter verdict wins', blocks:'Group I; every outbound action', founder:false},
 {id:'REQ-07', t:'Inbox, contact record, ledger and benchmark data ownership', kind:'New reference', owner:'Enterprise Architect, Data Architect, counsel', rec:'New BP aggregate per relationship beside the workspace; append-only ledger', blocks:'Groups J, B, L', founder:false},
 {id:'REQ-08', t:'Graph API version default v21.0 (expires 21 Jan 2027)', kind:'Platform item', owner:'Platform IT Expert', rec:'Move the default under its own Work Contract before the Instagram publish executor', blocks:'Instagram publish executor', founder:false},
 {id:'REQ-09', t:'Corrections to the handover claim citations', kind:'Correction', owner:'Enterprise Architect', rec:'Cite C-023 for evidence, C-063 for minimisation, C-089 and C-091 for money', blocks:'Nothing', founder:false}
],

// Pull requests and where they fit.
PRS: [
 {n:'714', title:'Record the DMA brainstorm and the solution architect handover (WC-206)', st:'done', date:'9 Dec 2026', office:'Enterprise Architect', maps:'All EA outcomes E1 to E12 (the brainstorm pages and the handover)'},
 {n:'715', title:'Publish the DMA working papers from the blog (WC-207)', st:'done', date:'10 Dec 2026', office:'Platform IT Expert', maps:'Visibility of every EA page'},
 {n:'716', title:'Promote the DMA mesh and raise ADR requests (WC-208)', st:'review', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D1; EA outcomes E2, E3, E4, E5, E6, E10, E12', note:'Open for Founder review. Two .NET lint jobs failed on a runner image pull from the registry, not on content; they need a rerun.'},
 {n:'next', title:'This hub section: home, analysis, plan and mesh blueprint (WC-209)', st:'plan', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'Navigation of all EA outcomes to SA artifacts; the mesh down to classes', note:'Committed locally on ib/209/solution-architecture-section; pull request number appears when opened.'},
 {n:'later', title:'Per-group solution design (D2)', st:'plan', date:'', office:'Chief Solution Architect', maps:'E2, E3, E4, E5', note:'One Work Contract; may be split by group batch.'},
 {n:'later', title:'Reuse map (D3) and slice plan (D4)', st:'plan', date:'', office:'Chief Solution Architect', maps:'E7, E8, E11', note:'One Work Contract per slice.'},
 {n:'later', title:'Production readiness (D5)', st:'plan', date:'', office:'Chief Solution Architect', maps:'E9', note:'Needs the outside-gate dates from the Founder.'}
],

// Pending tasks, ordered.
TASKS: [
 {id:'T1', t:'Review and merge PR #716 (D1)', who:'Founder', st:'review', by:'', deliv:'D1'},
 {id:'T2', t:'Rerun the two failed .NET lint jobs on PR #716 (registry image pull failed)', who:'Founder or any maintainer with workflow rights', st:'ready', by:'', deliv:'D1'},
 {id:'T3', t:'REQ-01: Founder accepted the recommendation (PR runs DMA\u2019s tool requests). Enterprise Architect to record it as an ADR', who:'Enterprise Architect', st:'part', by:'', deliv:'D2'},
 {id:'T4', t:'REQ-05: Founder accepted the recommendation (included boost inside C-056 for segregation and visibility). Enterprise Architect and counsel to record it', who:'Enterprise Architect, counsel', st:'part', by:'', deliv:'D2'},
 {id:'T5', t:'Raise or accept ADR amendments REQ-02, 03, 04', who:'Enterprise Architect', st:'plan', by:'T3', deliv:'D2'},
 {id:'T6', t:'Write or accept REQ-06 and REQ-07 references; engage counsel for retention and labels', who:'Enterprise Architect, Data Architect, Founder', st:'plan', by:'', deliv:'D2'},
 {id:'T7', t:'D2 batch 1: groups A, D, F, H, K, N (OpenAPI, tables with row security, events, cases)', who:'Chief Solution Architect', st:'ready', by:'Founder authorizes the Work Contract', deliv:'D2'},
 {id:'T8', t:'D2 batch 2: groups C, E, G (bodies, cases; hosting after REQ-02; Instagram publish first)', who:'Chief Solution Architect', st:'part', by:'T5', deliv:'D2'},
 {id:'T9', t:'D2 batch 3: groups I, M, J, B, L', who:'Chief Solution Architect', st:'block', by:'T5, T6', deliv:'D2'},
 {id:'T10', t:'D3 reuse map from the group table and the code survey', who:'Chief Solution Architect', st:'plan', by:'T7', deliv:'D3'},
 {id:'T11', t:'D4 slice Work Contracts S0 to S6 with requirement IDs, tests, Docker path, Founder gate, rollback', who:'Chief Solution Architect', st:'plan', by:'T7, T8, T9', deliv:'D4'},
 {id:'T12', t:'D5 production readiness list with owners and dates', who:'Chief Solution Architect', st:'plan', by:'Founder gate dates', deliv:'D5'},
 {id:'T13', t:'Move the Graph API default off v21.0 before 21 Jan 2027', who:'Platform IT Expert (own Work Contract)', st:'plan', by:'Founder authorization', deliv:'D4'},
 {id:'T14', t:'Correct the handover claim citations (REQ-09)', who:'Enterprise Architect', st:'ready', by:'', deliv:'D1'}
],

// Slices from the EA delivery path (skills and gates). The Solution Architect adds the groups, blockers and the plan fields.
SLICES: [
 {id:'S0', t:'Spine', skills:['0','1'], gate:'None', exit:'Profiling walkthrough replays pass in Docker with synthetic customers; evidence rule enforced; cost counted per call.', env:'Docker, then Demo (synthetic)', first:'Shared envelope, observation (public reads), inference, credit guard, consent and policy v0, approvals, ledger'},
 {id:'S1', t:'Know and set up', skills:['0','1','1b','P9','P10','BR'], gate:'Owner-only steps; connections only for the tester app', exit:'First picture in 10 minutes from public data with two pilot owners; confirmed on at least 8 of 10 dimensions.', env:'Demo with pilot owners (concierge)', first:'Connections and set-up health'},
 {id:'S2', t:'Stay visible', skills:['TH','2','4','5','SB','9'], gate:'Meta App Review for real customers (closed beta with named testers meanwhile)', exit:'Content to publish on Demo: policy check, exact-version approval, publish receipt, results event; ladder saves at least half of credits.', env:'Demo with the Facebook Page; Instagram after review', first:'Instagram publish executor first (Founder D12)'},
 {id:'S3', t:'Be found and trusted', skills:['6','P5','P4'], gate:'Google access: pilot owner\u2019s verified profile older than 60 days; Google review', exit:'Google and reputation walkthrough on a pilot profile; replies approved; review rhythm running.', env:'Demo with a pilot profile', first:'Owner-approved reply executors (D12 second)'},
 {id:'S4', t:'Get enquiries', skills:['7b','AVL','OFR','CMP','11','P1'], extraReqs:['REQ-05'], gate:'Messaging permissions (Meta review); WhatsApp partner only for the business\u2019s own number', exit:'Reply under 2 minutes, hand-over works, boost inside the cap, source recorded.', env:'Demo, then UAT', first:'Inbox and contact record; boost executors last (D12 third, after REQ-05)'},
 {id:'S5', t:'Learn and grow', skills:['21','13','10','P7','12','15','16'], gate:'Website live 15 Jan 2027 for site-based skills', exit:'A pilot owner\u2019s 90-day goal ladder with measured improvement against baseline.', env:'UAT, then production for the first plans', first:'Improvement ledger at full strength'},
 {id:'S6', t:'Media, print and add-ons', skills:['SP','8','PR','LDS','P6','B','P8','7','11b','11c','20','18','19','10b'], gate:'Media vendor accounts and label rules; WhatsApp partner; counsel on likeness', exit:'Content studio ladder at volume; consent and labels enforced; costs inside Winner allowances.', env:'UAT, then production', first:'Media gateway at volume'}
],

// Findings from reading the repository against the EA proposal.
FINDINGS: [
 {sev:'A', t:'DMA cannot start calls to the platform under accepted ADRs', ev:'ADR-049: Professional Runtime is the sole ordinary caller and the adapter is not a callback target; default-deny egress. ADR-059: the adapter trusts only Professional Runtime. Ports 8443 and 8444 are DMA inbound listeners.', impact:'Eleven of the 14 groups are drawn as DMA-initiated. Every contract needs a transport.', fix:'REQ-01. Recommended: Professional Runtime mediates tool requests.'},
 {sev:'A', t:'Included boost may be inside ratified claim C-056', ev:'C-056 (RATIFIED, LAW) gives real-time visibility of every rupee, segregation, read access and data sovereignty when WAOOAW pays platforms and bills the customer. The mesh shows the owner no bill. ADR-026 also adds a wallet, Invoice 2 and a 10% fee.', impact:'Boost executors cannot be built or switched on until the reading is settled.', fix:'REQ-05. Does not block the Instagram publish executor.'},
 {sev:'B', t:'Three proposed new ADRs overlap accepted ones', ev:'Gateway: ADR-042. Skill standard: ADR-043. Credit guard: ADR-034 (reserve and release already exist).', impact:'New ADRs would give two rules for one subject.', fix:'Raised as amendments: REQ-02, REQ-03, REQ-04.'},
 {sev:'B', t:'Two sources for the skill catalogue', ev:'ADR-043 puts the catalogue in a BP skills table. ADR-059 and ADR-051 serve the employment manifest from the adapter.', impact:'The generated catalogue manifest has no agreed home.', fix:'REQ-03 question 1.'},
 {sev:'B', t:'Token custody has two answers', ev:'ADR-021 and publication invariant 5 say a token vault holds customer tokens. The custody decision of 26 Nov 2026 (an experiment) keeps them in Key Vault behind one interface.', impact:'Connections and executor contracts must name one custody.', fix:'REQ-02 states which holds; the interface hides the difference.'},
 {sev:'B', t:'ADR-057 is still proposed', ev:'ADR-057 status: PROPOSED, awaiting Founder acceptance; it covers the employment relationship, not a business\u2019s own customers.', impact:'Contact and thread ownership has no accepted base.', fix:'REQ-07.'},
 {sev:'B', t:'Consent and policy has no order against the Constitutional Engine', ev:'CE.ValidateAction runs on every tool call (ADR-042, C-041). C-079 halts when CE is down. Group I answers HOLD_FOR_OWNER.', impact:'Two authorities could disagree.', fix:'REQ-06.'},
 {sev:'C', t:'Handover cited claims from memory', ev:'C-023 is evidence-first, C-063 is data minimisation, C-088 to C-091 are billing profile, margin floor, price protection and Thread Catalog.', impact:'Wrong citations would break traceability.', fix:'REQ-09; reference cites the checked text.'},
 {sev:'C', t:'Claims the mesh must also meet', ev:'C-058 video brief before generation (the ladder), C-061 media safety scan, C-062 prompt-injection defence for observed content, C-078 PII scrubbing, C-079 fail-safe halt.', impact:'Added as rules TB-12 and TB-13 and as checks on groups C, D and E.', fix:'In the reference.'}
],

// Handover proposal against what the repository already has.
OVERLAPS: [
 ['ADR: DMA and platform trust boundary','ADR-049, ADR-059, ADR-046','Extend: REQ-01 (new or amend)'],
 ['ADR: skill unit standard','ADR-043, ADR-035','Amend: REQ-03'],
 ['ADR: platform tool gateway','ADR-042, ADR-020','Amend: REQ-02'],
 ['ADR: credit guard and cost ladder','ADR-034, ADR-024, C-089, C-091','Amend: REQ-04'],
 ['Amend ADR-026','ADR-026, C-056 (ratified)','Interpretation: REQ-05'],
 ['Consent and policy reference','CE.ValidateAction, ADR-040, C-079','New reference: REQ-06'],
 ['Inbox, contact record, ledger','ADR-057 (proposed), conversation core','New reference: REQ-07']
]
};

/* ------------------------------------------------------------------------------------------------------------------
   AFTER THE BUILD PACKS (10 Dec 2026). The base data above is the first pass. Reading the code for the thirteen build
   packs changed these facts, so the values below replace the ones above. Change the data here, not the pages.
   ------------------------------------------------------------------------------------------------------------------ */
Object.assign(SA.DOCS,{
 decisions:{t:'Founder decision record (FD-1 to FD-24, by delegation)', f:'architecture/reference/components/dma-mesh-decision-record.md'},
 start:{t:'Start here for the Platform IT Expert', f:'architecture/reference/components/dma-mesh-implementation-start-here.md'},
 review:{t:'Author review, critique review and simulations', f:'architecture/reference/components/dma-mesh-review-and-simulation-record.md'},
 schema:{t:'Adapter v1.1 tool-loop schema (closed tool arguments)', f:'architecture/reference/api-specs/schemas/agent-runtime-adapter-v1.1-tool-loop.schema.json'},
 overlay:{t:'Adapter v1.1 tool-loop overlay (OpenAPI)', f:'architecture/reference/api-specs/agent-runtime-adapter-v1.1-tool-loop.overlay.openapi.yaml'},
 wc210:{t:'WC-210 contract: build packs batch 1', f:'work-contracts/WC-210-dma-mesh-build-packs-batch-1.md'},
 wc211:{t:'WC-211 contract: decision record and build packs batch 2', f:'work-contracts/WC-211-dma-mesh-decision-record-and-build-packs-batch-2.md'},
 eadec:{t:'Enterprise Architect single-pass session record (REQ-12 and REQ-13)', f:'architecture/reference/components/dma-mesh-ea-decisions-2026-12-10.md'},
 adr061:{t:'ADR-061 Content safety scanner for generated media (PROPOSED)', f:'adr/ADR-061-content-safety-scanner-for-generated-media.md'},
 packA:{t:'Pack A: skill invocation and the tool loop', f:'architecture/reference/components/dma-group-a-skill-invocation-build-pack.md'},
 packBL:{t:'Packs B and L: context and the improvement ledger', f:'architecture/reference/components/dma-group-bl-context-and-ledger-build-pack.md'},
 packC:{t:'Pack C: observation', f:'architecture/reference/components/dma-group-c-observation-build-pack.md'},
 packD:{t:'Pack D: inference for skills', f:'architecture/reference/components/dma-group-d-inference-build-pack.md'},
 packE:{t:'Pack E: media (images first)', f:'architecture/reference/components/dma-group-e-media-build-pack.md'},
 packF:{t:'Pack F: approvals of the exact version', f:'architecture/reference/components/dma-group-f-approvals-build-pack.md'},
 packG:{t:'Pack G: executors (Instagram publish first)', f:'architecture/reference/components/dma-group-g-executors-build-pack.md'},
 packH:{t:'Pack H: connections', f:'architecture/reference/components/dma-group-h-connections-build-pack.md'},
 packI:{t:'Pack I: consent and policy checks', f:'architecture/reference/components/dma-group-i-consent-policy-build-pack.md'},
 packJ:{t:'Pack J: inbox, contact record and lead case', f:'architecture/reference/components/dma-group-j-inbox-contact-build-pack.md'},
 packK:{t:'Pack K: scheduler', f:'architecture/reference/components/dma-group-k-scheduler-build-pack.md'},
 packM:{t:'Pack M: credit guard', f:'architecture/reference/components/dma-group-m-credit-guard-build-pack.md'},
 packN:{t:'Pack N: owner notifications', f:'architecture/reference/components/dma-group-n-owner-notifications-build-pack.md'}
});

// One build pack per group (B and L share one). reqs = number of requirements, each with a test.
SA.PACKS=[
 {g:'A', doc:'packA', reqs:16, built:'Part: adapter routes, envelope, descriptor, step operations exist', fresh:'Tool loop, WAITING_TOOLS, tool-results route, closed tool arguments, tool-declarations file', needs:['REQ-01'], first:'Extract replay fixtures, then the schemas and the orchestrator'},
 {g:'B', doc:'packBL', reqs:19, built:'Mostly: Agent Operation items, profile fields and the proposal intake already carry provenance', fresh:'Context read route, provenance rule, baselines, the ledger tables and score', needs:['REQ-07'], first:'Context read and the provenance refusal rule'},
 {g:'L', doc:'packBL', reqs:0, built:'Real-work timeline and outcome trace', fresh:'Prediction, result, reconciliation, lesson, score, public benchmarks', needs:['REQ-07'], first:'After the pilot has produced results'},
 {g:'C', doc:'packC', reqs:15, built:'Gateway reservation, YouTube public read, call ledger, connected Instagram media', fresh:'Observation tool, Places and site audit adapters, safe fetching, fact cache', needs:['REQ-02'], first:'SafeFetcher and the registry rows'},
 {g:'D', doc:'packD', reqs:13, built:'The whole governed inference chain for conversation replies', fresh:'A second operation kind for skills and versioned prompt layers', needs:['REQ-11'], first:'PromptComposer and the new kind behind a setting'},
 {g:'E', doc:'packE', reqs:23, built:'Nothing for media; text checks inside DMA only', fresh:'Media job, safety scan (Azure AI Content Safety, ADR-061), label stamping, asset store; images first', needs:['ADR-061'], first:'Job state machine with a fake vendor and scanner'},
 {g:'F', doc:'packF', reqs:25, built:'Mostly: Agent Operation approval and the WC-170 locked artifact with two decisions', fresh:'Proposal mapping, approval act 1 evidence, per-artifact scope act 2, expiry, withdraw route', needs:['CE-1','CE-2'], first:'ProposalApplier and the item-to-artifact mapping'},
 {g:'G', doc:'packG', reqs:20, built:'Facebook text publish, publish authority, sandbox limit, repair handling', fresh:'Instagram media publish, delivery URLs, publication intents, reconciliation, Check and CE before the provider', needs:['REQ-02','REQ-08','CE-2'], first:'Move the Graph version, then the fake-client state machine'},
 {g:'H', doc:'packH', reqs:12, built:'Mostly: connect, test, revoke, health runner, one interface', fresh:'Richer facts, scope map, connection events', needs:[], first:'Richer ConnectionFacts and the derived health'},
 {g:'I', doc:'packI', reqs:15, built:'Constitutional Engine evaluators for spend, honesty, AI security', fresh:'Nine business and channel checks, rule sets, verdict store', needs:['REQ-06'], first:'Verdict store and the deterministic checks'},
 {g:'J', doc:'packJ', reqs:13, built:'Lead states and rules in DMA code; the aggregate is specified', fresh:'Contact, thread, consent and merge storage on a fake channel', needs:['REQ-07'], first:'Align the lead states to the contract'},
 {g:'K', doc:'packK', reqs:16, built:'The owner calendar and publish step in the Agent Operation; Temporal in PR', fresh:'Slot planner, scheduler workflow, publish-due route', needs:['REQ-12'], first:'SlotPlanner as a pure function'},
 {g:'M', doc:'packM', reqs:14, built:'Mostly: offering-usage reserve, settle, release, reconcile; spend chain', fresh:'Estimate, ladder, reservation expiry, balance, catalogue entries', needs:['REQ-04'], first:'Estimate route and LadderGuard'},
 {g:'N', doc:'packN', reqs:12, built:'Mostly: one alert policy, WhatsApp decisions, controls', fresh:'Agent-declared alert route, digest builder, body composer', needs:[], first:'Classification rows and the digest builder'}
];

// Order of work for the Platform IT Expert (the same table is in the start-here page).
SA.BUILD_ORDER=[
 ['1','Replay fixtures from the walkthrough and contract pages','all','none','S0'],
 ['2','Tool loop, closed tool arguments, tool declarations, adapter 1.1','A','REQ-01','S0'],
 ['3','Credit guard: estimate, ladder, expiry, balance','M','REQ-04','S0'],
 ['4','Governed inference for skills and prompt layers','D','REQ-11','S0'],
 ['5','Observation: Places, site audit, YouTube, connected Instagram','C','REQ-02','S0 S1'],
 ['6','Context read and proposal provenance','B','REQ-07','S0'],
 ['7','Proposal mapping, approval expiry','F','REQ-12','S0'],
 ['8','Connection facts and events','H','none','S1'],
 ['9','Alert declaration and the approval digest','N','none','S1'],
 ['10','Policy checks','I','REQ-06','S2'],
 ['11','Slot planning and publish-due','K','REQ-12','S2'],
 ['12','Graph API version move (own Work Contract)','REQ-08','Founder','before 13'],
 ['13','Instagram media publish and delivery URLs','G','REQ-02, REQ-12, REQ-08','S2'],
 ['14','Media images','E','REQ-13','S2'],
 ['15','Inbox and lead case on a fake channel','J','REQ-07','S4'],
 ['16','Reply executors and boost executors','G later','REQ-05, Meta review','S3 S4']
];

// Deliverables now.
SA.DELIVERABLES=[
 {id:'D1', t:'Promotion into reference architecture and ADR requests', st:'review', pr:'716', wc:'WC-208', doneWhen:'Each item is in architecture/reference/ or has a raised ADR request', note:'Written; PR #716 open and green. Corrections after the build packs are in WC-211.', docs:['ref','req','wc208']},
 {id:'D2', t:'Solution design per API group: contracts, states, classes, errors, tests', st:'review', pr:'', wc:'WC-210, WC-211', doneWhen:'A platform engineer can build each group without asking a question', note:'All 14 groups have a build pack: 13 files, 243 requirements, each with a test, plus the closed tool arguments. The Enterprise Architect session has answered REQ-12 and REQ-13. Committed locally, not yet pushed.', docs:['eadec','adr061','packA','packBL','packC','packD','packE','packF','packG','packH','packI','packJ','packK','packM','packN','schema','overlay']},
 {id:'D3', t:'Reuse map: which existing seam each group extends and what is new', st:'review', pr:'', wc:'WC-210, WC-211', doneWhen:'No group builds what already exists', note:'Every pack opens with what exists (verified by path) and what is new; summarized on the packs page.', docs:['review']},
 {id:'D4', t:'Slice plan S0 to S6 with Work Components, tests, Docker path, Founder gates', st:'part', pr:'', wc:'one per Work Component', doneWhen:'Each contract names its tests, its Founder gate and its rollback', note:'Build order and gates are written (start-here). The per-slice Work Contracts are written when each slice is authorized.', docs:['start']},
 {id:'D5', t:'Production readiness: what is declared but not provisioned, secrets, outside gates', st:'plan', pr:'', wc:'not yet numbered', doneWhen:'A dated list of what blocks production, each with an owner', note:'Infrastructure and outside gates are listed in start-here; dates need your inputs.', docs:['start']}
];

// Requests to the Enterprise Architect, now thirteen.
SA.REQS=SA.REQS.concat([
 {id:'REQ-10', t:'Exception-only approval by standing rule', kind:'Constitutional design', owner:'Enterprise Architect, Founder', rec:'Not at launch; later only for named low-risk types, never for spend, first contact, claims, real-person media or boost changes', blocks:'Nothing at launch', founder:false, accepted:'Founder position FD-3 recorded.'},
 {id:'REQ-11', t:'A second inference operation kind for skills', kind:'Amend ADR-029', owner:'Enterprise Architect', rec:'Approve SKILL_COMPLETION with composed, versioned layers and one-tier fallback', blocks:'Pack D changes D1 to D3', founder:false, accepted:'Founder approved, FD-14. ADR still needed.'},
 {id:'REQ-12', t:'Two lifecycles, one owner record', kind:'Confirm mapping', owner:'Enterprise Architect', rec:'ANSWERED: accept with conditions. Item approval is the APPROVAL decision; PublishAuthority may not be the scope confirmation; scope is a separate per-artifact owner act', blocks:'Packs F, K, G until CE-1 and CE-2 land', founder:false, accepted:'Answered 10 Dec 2026 by the Enterprise Architect session; FD-23 corrected.'},
 {id:'REQ-13', t:'Content safety scanner for generated media', kind:'New ADR', owner:'Enterprise Architect, Security Architect, counsel', rec:'ANSWERED: Azure AI Content Safety in southindia, a library in AI Runtime; scan the exact post-label bytes; fail closed; no bytes kept; reportable class to a designated officer by a counsel-defined manual procedure; uploads off', blocks:'Pack E beyond fakes, until ADR-061 is accepted', founder:true, accepted:'ADR-061 PROPOSED, 10 Dec 2026. Your acceptance is needed.'}
]);

// Pull requests and local branches.
SA.PRS=[
 {n:'714', title:'Record the DMA brainstorm and the solution architect handover (WC-206)', st:'done', date:'9 Dec 2026', office:'Enterprise Architect', maps:'All EA outcomes E1 to E12'},
 {n:'715', title:'Publish the DMA working papers from the blog (WC-207)', st:'done', date:'10 Dec 2026', office:'Platform IT Expert', maps:'Visibility of every EA page'},
 {n:'716', title:'Promote the DMA mesh and raise ADR requests (WC-208)', st:'review', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D1', note:'Open and green (51 checks passed). Waiting for Founder review and merge.'},
 {n:'local', title:'Solution architecture pages: home, analysis, plan, mesh blueprint, packs, reviews (WC-209)', st:'review', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'Navigation of every EA outcome to its SA artifact', note:'Committed on ib/209; not pushed. Pushing also lands the pages on the Demo portal.'},
 {n:'local', title:'Build packs for groups A, F, D, H, K, N (WC-210)', st:'review', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D2, D3', note:'Committed on ib/210; not pushed.'},
 {n:'local', title:'Decision record, packs C, M, I, G, E, J, B and L, reviews and start-here (WC-211)', st:'review', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D2, D3, D4', note:'Committed on ib/210; not pushed.'},
 {n:'later', title:'Slice Work Contracts and production readiness (D4, D5)', st:'plan', date:'', office:'Chief Solution Architect', maps:'E7, E9', note:'Written when the Founder authorizes each slice.'}
];

// Pending tasks now.
SA.TASKS=[
 {id:'T1', t:'Review and merge PR #716', who:'Founder', st:'review', by:'', deliv:'D1'},
 {id:'T2', t:'Review the pages and packs on the codespace URL; confirm or reverse the delegated decisions FD-1 to FD-24', who:'Founder', st:'ready', by:'', deliv:'D2'},
 {id:'T3', t:'Ask the Enterprise Architect to record REQ-01 to REQ-07 and REQ-10 to REQ-12 as ADRs or references', who:'Founder, Enterprise Architect', st:'part', by:'', deliv:'D2'},
 {id:'T4', t:'Accept or amend ADR-061 (content safety scanner). The Enterprise Architect session has run; nothing real is stored until you accept', who:'Founder', st:'ready', by:'', deliv:'D2'},
 {id:'T4b', t:'Work Contract for Constitutional Engine hardening CE-1, CE-2, CE-3: CE-2 must land before the sandbox publishing limit is lifted', who:'Platform IT Expert, Enterprise Architect', st:'plan', by:'T3', deliv:'D4'},
 {id:'T5', t:'Push the three local branches and open the pull requests in order after #716 merges (this also lands the pages on Demo)', who:'Chief Solution Architect on the Founder\u2019s word', st:'ready', by:'T1', deliv:'D2'},
 {id:'T6', t:'FA-1: engage counsel and send the one brief', who:'Founder', st:'plan', by:'', deliv:'D5'},
 {id:'T7', t:'FA-2: submit the digest, urgent and repair WhatsApp templates in English, Hindi and Marathi', who:'Founder', st:'plan', by:'', deliv:'D5'},
 {id:'T8', t:'FA-3: choose the pilot owner and decide when to lift the sandbox publishing limit for her', who:'Founder', st:'plan', by:'', deliv:'D5'},
 {id:'T9', t:'Implementation Work Contracts, one per Work Component in the build order, each with its requirement ledger and your session authorization', who:'Platform IT Expert', st:'plan', by:'T3', deliv:'D4'},
 {id:'T10', t:'Move the Graph API default off v21.0 before 21 Jan 2027 (own Work Contract)', who:'Platform IT Expert', st:'plan', by:'Founder authorization', deliv:'D4'},
 {id:'T11', t:'D5 production readiness list with owners and dates', who:'Chief Solution Architect', st:'plan', by:'T6, T7, T8', deliv:'D5'}
];

// Findings added after reading the code for the packs.
SA.FINDINGS=SA.FINDINGS.concat([
 {sev:'A', t:'Two approval lifecycles are both built and do not know each other', ev:'WC-174 Agent Operation items (ProposeAsync, ApproveAsync, PublishAsync) and WC-170 locked artifacts (RealWorkArtifactService, ArtifactBindingEvaluator). AgentOperationService has no reference to real work.', impact:'A DMA proposal could land in the wrong one, or the owner could be asked twice.', fix:'FD-23 and REQ-12: the item is the owner\u2019s record; the platform creates the artifact from the approved version.'},
 {sev:'A', t:'A tool loop written with generators cannot resume on another replica', ev:'DMA keeps no state between calls (ADR-049); a Python generator cannot be serialized.', impact:'The loop would fail when a call lands on a different replica.', fix:'Step functions over explicit state; fixed in pack A.'},
 {sev:'A', t:'Per-tool arguments had no schema', ev:'The first schema only said args is an object.', impact:'Every implementer would invent the arguments.', fix:'Nine closed argument schemas; 17 validation cases pass.'},
 {sev:'B', t:'The credit guard already exists, twice', ev:'Billing Engine offering-usage reserve, settle, release, reconcile; WC-170 spend chain authorize, reserve, charge, reconcile; the gateway refuses to run without a reservation.', impact:'A new guard would have duplicated billing.', fix:'Pack M extends them: estimate, ladder, expiry, balance.'},
 {sev:'B', t:'The owner alert policy already exists', ev:'AlertPolicy and AlertPolicyService (PG-24): classes, channels, quiet hours 23:00 to 06:00, 30 counted a month.', impact:'The mesh examples (owner hours 08:00 to 21:00, WhatsApp weekly note) disagreed with it.', fix:'Pack N maps onto the policy; four decisions FD-6 to FD-9.'},
 {sev:'B', t:'Executors are not a new service', ev:'ICustomerConnectionInterface and the Agent Operation publish path already publish text to Facebook; the publication contract defines the operations, states and errors. Instagram media publishing is the new part.', impact:'The mesh drew executors as Professional Runtime workflows.', fix:'Pack G adds operations to the existing interface and path.'},
 {sev:'A', t:'The first approval mapping would have minted a false evidence record', ev:'FD-23 derived SCOPE_CONFIRMATION from PublishAuthority, a per-relationship boolean with no digest, Decision Space version, target or evidence. The Enterprise Architect session read the code: ApproveAsync records no CE evidence, PublishAsync calls neither Check nor the CE, and ArtifactBindingEvaluator accepts any two distinct GUIDs.', impact:'A decision about an exact artifact would be recorded that nobody made (C-023), and the two DC-3 decisions would merge into one.', fix:'REQ-12 answered: scope is a separate per-artifact owner act; CE-1 and CE-2 harden the evaluator before the sandbox limit is lifted.'},
 {sev:'B', t:'The first image vendor in the register looks discontinued', ev:'Google Vertex lists imagen-4.0-fast-generate-001 as discontinued (fetched 10 Dec 2026); the Gemini API page reports a shutdown of 17 Aug 2026 (secondary).', impact:'Pack E\u2019s first vendor, price and region may change.', fix:'Business Architect re-confirms before any build or spend; the scanner decision is vendor-neutral.'},
 {sev:'B', t:'C-061 names an event the Constitutional Engine does not have', ev:'CSAM_DETECTED does not exist in src/ (searched). C-061\u2019s cost note understates the scan price about tenfold.', impact:'The reportable-class path has nothing to raise.', fix:'CE-3; the claim\u2019s cost note is the Founder\u2019s to correct.'},
 {sev:'B', t:'The lead aggregate is specified and partly coded; the coded states differ from the contract', ev:'Contract section 7.5 and lead_management.py.', impact:'Inbox design would have forked the states.', fix:'Pack J first task: align the enum to the contract.'},
 {sev:'B', t:'Observation needs safe fetching and has no permitted Instagram public read', ev:'Site audit fetches addresses a customer names; the register has no verified no-login Instagram or Facebook read.', impact:'Server-side request forgery risk; the profiling headline case had no source.', fix:'SafeFetcher controls; source instagram.connected_media from the owner\u2019s own connection.'},
 {sev:'B', t:'Media is the only genuinely new group and needs a scanner decision', ev:'No image, clip or voice code exists; C-061 requires a mandatory scan.', impact:'Nothing real can be stored until the scanner is chosen.', fix:'ADR-061 (PROPOSED, 10 Dec 2026): Azure AI Content Safety in southindia. Your acceptance is needed before anything real is stored.'}
]);

// Group owners and seams after the packs.
(function(){
 const by=Object.fromEntries(SA.GROUPS.map(g=>[g.id,g]));
 Object.assign(by.B,{owner:'BP (Agent Operation items and a context read)', seam:'Agent Operation items and profile fields; ProposeAsync intake', today:'Mostly built'});
 Object.assign(by.C,{owner:'PR through the gateway library', seam:'Gateway reservation, YouTube public read, call ledger, connected Instagram media'});
 Object.assign(by.D,{owner:'AIR with BP resolve and settle', seam:'The governed inference chain (WC-134), prompt layers new'});
 Object.assign(by.E,{owner:'AIR', today:'Not built'});
 Object.assign(by.F,{owner:'BP (Agent Operation item, WC-170 artifact)', seam:'Agent Operation approval; WC-170 locked artifacts and decisions', today:'Mostly built'});
 Object.assign(by.G,{owner:'BP (Agent Operation publish path)', seam:'ICustomerConnectionInterface, publication contract section 8, Facebook text publish live', today:'Text built; Instagram media new'});
 Object.assign(by.H,{today:'Mostly built'});
 Object.assign(by.I,{seam:'Constitutional Engine evaluators stay authoritative; business and channel checks new'});
 Object.assign(by.J,{seam:'Lead aggregate (contract 7.5) and lead_management.py; storage new'});
 Object.assign(by.K,{owner:'PR plans slots; BP calendar and publish path', seam:'Agent Operation calendar (MoveAsync) and publish; Temporal in PR'});
 Object.assign(by.L,{owner:'BP ledger; results from the real-work timeline', seam:'Real-work events, timeline and outcome trace', today:'Timeline built; ledger new'});
 Object.assign(by.M,{seam:'Billing Engine offering-usage chain and the WC-170 spend chain', today:'Mostly built'});
 Object.assign(by.N,{seam:'Alert policy PG-24, WhatsApp decisions, alert controls', today:'Mostly built'});
 SA.GROUPS.forEach(g=>{g.start='pack'; g.why='A build pack is written; the decisions listed under Open requests must be recorded before the build.'});
})();

// Outcome statuses after the packs.
(function(){
 const e=Object.fromEntries(SA.EA_OUTCOMES.map(x=>[x.id,x]));
 Object.assign(e.E1,{st:'review', sa:[['packA','Pack A: operations, tool loop and declarations'],['ref','Reference section 7: skill unit standard'],['req','REQ-03']]});
 Object.assign(e.E2,{st:'review', sa:[['packA','Pack A: the tool loop'],['ref','Reference sections 3 to 6'],['decisions','FD-1: Professional Runtime is the only caller']], gap:'Accepted by the Founder (FD-1). The Enterprise Architect still has to record it as an ADR.'});
 Object.assign(e.E3,{st:'review', sa:[['packC','Pack C: observation'],['packI','Pack I: consent and policy'],['packM','Pack M: credit guard']], gap:'Written. REQ-02, REQ-04 and REQ-06 are for the Enterprise Architect to record.'});
 Object.assign(e.E4,{st:'review', sa:[['packJ','Pack J: inbox and contact'],['packBL','Packs B and L: context and ledger'],['packG','Pack G: executors']], gap:'Written. REQ-07 for the Enterprise Architect; Instagram limits are re-read at build time.'});
 Object.assign(e.E5,{st:'review', sa:[['packA','Pack A'],['packD','Pack D'],['packE','Pack E'],['packF','Pack F'],['packH','Pack H'],['packK','Pack K'],['packN','Pack N']], gap:'Written for all seven groups.'});
 Object.assign(e.E6,{st:'part', sa:[['packM','Pack M: credit guard'],['decisions','FD-15 and FD-16']], gap:'Decided: keep the floor, pilot without a price. Margin at the candidate prices is 17, 28 and 40 percent against 55.'});
 Object.assign(e.E7,{st:'part', sa:[['start','Build order and gates'],['plan','Slice plan on the plan page']], gap:'Build order written; per-slice Work Contracts follow your authorization.'});
 Object.assign(e.E8,{st:'part', sa:[['review','Simulations and replay fixtures'],['start','Fixture extraction as the first work component']], gap:'Replay tests read fixtures extracted from the pages; pilot numbers are still placeholders.'});
 Object.assign(e.E10,{st:'review', sa:[['decisions','Decision record FD-1 to FD-24'],['req','REQ-05']], gap:'All Founder decisions carried; FD-2 on the boost needs the Enterprise Architect and counsel to confirm.'});
 Object.assign(e.E11,{st:'review', sa:[['packA','Every pack opens with what exists and what is new'],['analysis','Group readiness matrix']], gap:'Done in each pack with paths verified.'});
 SA.EA_OUTCOMES.push({id:'E13', outcome:'Founder decisions on open points, analysed in the Founder\u2019s role', ea:[['solution-architect-handover.html','Handover section 2']], sa:[['decisions','Decision record'],['review','Reviews and simulations']], del:'D2', st:'review', reqs:[], gap:'Reversible; the Founder confirms on review.'});
})();
SA.asOf='10 Dec 2026, after the build packs';

// Review results (full text in the review and simulation record).
SA.REVIEW={
 totals:{findings:36, fixed:20, byDesign:3, open:13},
 lenses:[['Compliance',11],['Technical',14],['Process',5],['Business',6]],
 open:[
  ['CR-4','Compliance','The included boost as inside C-056 is a working rule; the reading of a ratified claim is the Enterprise Architect\u2019s and counsel\u2019s','Enterprise Architect, counsel'],
  ['CR-5','Compliance','Delegated decisions need the Founder\u2019s confirmation on review','Founder'],
  ['CR-21','Technical','Instagram limits and the Graph version (v21.0 expires 21 Jan 2027) are re-read at build time','Platform IT Expert'],
  ['CR-22','Technical','Temporal task queue and capacity for the scheduler','Platform Architect'],
  ['CR-24','Process','Three local branches to push in order after PR #716 merges','Chief Solution Architect on the Founder\u2019s word'],
  ['CR-28','Business','Margins at the candidate prices are 17, 28 and 40 percent against the 55 percent floor','Founder (FD-16: keep the floor, pilot without a price)'],
  ['CR-29','Business','Sandbox-only publishing: the pilot owner\u2019s real page gets nothing until the limit is lifted','Founder (FA-3), after CE-2'],
  ['CR-30','Business','The pilot has no inbox channel, so the enquiry journey cannot be shown','Founder (set expectations)'],
  ['CR-31','Business','Counsel, WhatsApp template approval and Meta review are on the critical path','Founder (FA-1, FA-2)'],
  ['CR-32','Business','The two-minutes-a-day owner target is unproven','Pilot measures it'],
  ['CR-34','Technical','The Constitutional Engine verifies no evidence and PublishAsync does not call Check or the CE','CE-1 and CE-2 under a new Work Contract; before the sandbox limit is lifted'],
  ['CR-35','Business','The first image vendor in the register looks discontinued','Business Architect'],
  ['CR-36','Technical','CSAM_DETECTED does not exist in the Constitutional Engine; the claim\u2019s cost note is off tenfold','CE-3; the Founder for the claim']
 ],
 fixedHighlights:[
  ['A','FD-23 derived the scope decision from a standing permission, which would mint a false evidence record','Rejected by the Enterprise Architect session; scope is a separate per-artifact owner act'],
  ['A','A tool loop written with generators cannot resume on another replica','Explicit step functions over state'],
  ['A','Per-tool arguments had no schema','Nine closed schemas, 17 validation cases pass'],
  ['A','Nothing said what authorizes code','Four gates in the start-here page'],
  ['A','The profiling headline case had no permitted Instagram source','Source from the owner\u2019s own connection'],
  ['B','Switch names broke the settings policy','Renamed to dma_* keys with the S6 steps'],
  ['B','REQ-10 to REQ-13 were missing from the request list','Added, with REQ-12 and REQ-13 answered'],
  ['B','Packs listed decided points as open','Each carries a decided-since note']
 ],
 sim1:[
  ['Which command runs which test?','Not in the packs','Start-here section 4'],
  ['What are the arguments of each tool?','Not stated','Nine closed schemas'],
  ['Where is loop state kept and where does it run?','Not stated','Existing backend; inside the dispatch activity'],
  ['How does DMA resume on another replica?','Generator wording','Step functions'],
  ['Where are the replay conversations?','Inside HTML pages','Fixture extraction is the first work component'],
  ['Which scanner?','Interface only','ADR-061 (proposed)'],
  ['Which Temporal queue?','Not stated','Open, Platform Architect']
 ],
 sim2:[
  ['Day 0 first chat','Questions one at a time, reflecting what was seen','Instagram rhythm needs her own connection'],
  ['Every active day','One WhatsApp message: three things, about two minutes (about \u20B90.115 as a utility message)','Template approval is your action; portal until then'],
  ['Approving','Act 1 approve, act 2 confirm the plan once from the digest','Two taps; CE-2 must land before live publishing'],
  ['Publishing','Posts go out inside caps and quiet hours after she confirms','Sandbox only until you lift it for her'],
  ['She revokes Instagram','One plain message; queued posts stop','Works'],
  ['A month in','A weekly line in the digest; an improvement view only with 60 days of data','Honest \u201Cnot enough data\u201D']
 ],
 cost:[
  ['Starter',701,1838,999,17],['Runner',1226,3215,1999,28],['Winner',1776,4657,3499,40]
 ]
};

/* ================================================================================================================
   AFTER THE FOUR OFFICE SESSIONS (10 Dec 2026, batch 3). Enterprise Architect (ADR-062 to ADR-068), Business Architect
   (image vendor), Platform Architect (infrastructure) and Platform IT Expert (Meta facts) each answered in one pass.
   Everything below overrides the data above.
   ================================================================================================================ */
Object.assign(SA.DOCS,{
 adr062:{t:'ADR-062 Professional Runtime sole caller and adapter tool loop (PROPOSED)', f:'adr/ADR-062-professional-runtime-sole-caller-and-adapter-tool-loop.md'},
 adr063:{t:'ADR-063 Platform tool gateway form, executors, stop switch and custody (PROPOSED)', f:'adr/ADR-063-platform-tool-gateway-observation-media-executors-kill-switch-custody.md'},
 adr064:{t:'ADR-064 Skill unit standard and catalogue authority (PROPOSED)', f:'adr/ADR-064-skill-unit-standard-and-catalogue-authority.md'},
 adr065:{t:'ADR-065 Skill completion, the second inference kind (PROPOSED)', f:'adr/ADR-065-skill-completion-second-inference-operation-kind.md'},
 adr066:{t:'ADR-066 Credit guard, estimate, ladder, expiry, balance and top-up (PROPOSED)', f:'adr/ADR-066-credit-guard-estimate-ladder-expiry-balance-and-top-up.md'},
 adr067:{t:'ADR-067 Consent and policy checks before approval (PROPOSED)', f:'adr/ADR-067-consent-and-policy-checks-before-approval-ce-final-at-execution.md'},
 adr068:{t:'ADR-068 Contact Book, lead case, context and improvement ledger (PROPOSED)', f:'adr/ADR-068-contact-book-lead-case-context-and-improvement-ledger.md'},
 eab2:{t:'Enterprise Architect batch 2 record (seven ADRs, boost memo, CE-3)', f:'architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md'},
 bavendor:{t:'Business Architect: image vendor and cost', f:'architecture/reference/components/dma-mesh-ba-image-vendor-2026-12-10.md'},
 pa:{t:'Platform Architect: infrastructure requests and sequence', f:'architecture/reference/components/dma-mesh-platform-architect-2026-12-10.md'},
 itfacts:{t:'Platform IT Expert: Meta and Graph facts (docs only)', f:'architecture/reference/components/dma-mesh-it-expert-facts-2026-12-10.md'},
 wcgraph:{t:'Specification: Graph API version move (a story of WC-213, 10 requirements)', f:'architecture/reference/components/dma-mesh-spec-graph-version-move.md'},
 wcce:{t:'Specification: Constitutional Engine hardening (stories of WC-215, 20 requirements)', f:'architecture/reference/components/dma-mesh-spec-ce-hardening.md'},
 counsel:{t:'Counsel brief draft (15 questions) for the Founder to send', f:'architecture/reference/components/dma-mesh-counsel-brief-draft.md'}
});
(function(){
 const n={A:19,B:21,C:16,D:14,E:26,F:25,G:25,H:14,I:19,J:16,K:19,M:17,N:12,L:0};
 SA.PACKS.forEach(p=>{p.reqs=n[p.g]});
 const set=(g,o)=>Object.assign(SA.PACKS.find(p=>p.g===g),o);
 set('A',{needs:['ADR-062']});
 set('C',{built:'Gateway reservation, YouTube public read, call ledger. Connected Instagram media: read code only, not reachable until the scope step', needs:['ADR-063']});
 set('D',{needs:['ADR-065']});
 set('E',{needs:['ADR-061','vendor: Gemini image on Vertex']});
 set('G',{needs:['ADR-063','Graph v27.0','scope step','CE-2'], first:'The scope-extension step, the Graph version move, then the fake-client state machine'});
 set('I',{needs:['ADR-067']});
 set('J',{needs:['ADR-068']});
 set('K',{needs:['own scheduler-queue (Demo only)']});
 set('M',{needs:['ADR-066']});
 set('B',{needs:['ADR-068']}); set('L',{needs:['ADR-068']});
})();
SA.REQS.forEach(r=>{
 const m={'REQ-01':'ADR-062','REQ-02':'ADR-063','REQ-03':'ADR-064','REQ-04':'ADR-066','REQ-06':'ADR-067','REQ-07':'ADR-068','REQ-11':'ADR-065'}[r.id];
 if(m){r.founder=true; r.accepted='Drafted as '+m+' (PROPOSED, 10 Dec 2026). Your acceptance is needed.';}
 if(r.id==='REQ-05'){r.accepted='Answered as a memo: inside C-056 for all six duties; legal and tax with counsel.';}
 if(r.id==='REQ-10'){r.accepted='Deferred by the Enterprise Architect; not an ADR. Explicit approval stays at launch.';}
});
SA.TASKS=SA.TASKS.filter(t=>!['T3','T4'].includes(t.id)).concat([
 {id:'T3', t:'Accept, amend or reject ADR-062 to ADR-068 (drafted by the Enterprise Architect; REQ-01 to REQ-04, REQ-06, REQ-07, REQ-11)', who:'Founder', st:'ready', by:'', deliv:'D2'},
 {id:'T4', t:'Accept or amend ADR-061 (content safety scanner); nothing real is stored until you accept', who:'Founder', st:'ready', by:'', deliv:'D2'},
 {id:'T12', t:'Choose the image vendor: Vertex gemini-3.1-flash-lite-image, about \u20B93.6 an image, processing outside India (Business Architect recommendation)', who:'Founder', st:'ready', by:'', deliv:'D2'},
 {id:'T13', t:'Send the counsel brief (15 questions drafted)', who:'Founder', st:'ready', by:'', deliv:'D5'},
 {id:'T14', t:'Authorize the Graph version move Work Contract (v27.0; v21.0 expires 21 Jan 2027)', who:'Founder', st:'ready', by:'', deliv:'D4'},
 {id:'T15', t:'Authorize the Constitutional Engine hardening Work Contract (20 requirements, CE-2 before any live publishing)', who:'Founder', st:'ready', by:'', deliv:'D4'},
 {id:'T16', t:'Scope-extension step for Instagram (the built Meta connection asks for three Page scopes only) and the tester app', who:'Platform IT Expert, Founder', st:'plan', by:'T14', deliv:'D4'},
 {id:'T17', t:'Decide: fetch worker token authentication versus mutual TLS (ADR-049 departure); Temporal Cloud price and wiring before any UAT', who:'Enterprise Architect, Security Architect, Founder', st:'plan', by:'', deliv:'D5'}
]);
SA.FINDINGS=SA.FINDINGS.concat([
 {sev:'A', t:'The built Meta connection cannot publish or read Instagram', ev:'It requests three Page scopes only; instagram_basic and instagram_content_publish are never requested or stored (IT Expert facts).', impact:'Pack G and pack C Instagram claims were unreachable.', fix:'A scope-extension step with owner re-consent and the tester app comes first in pack G.'},
 {sev:'B', t:'The first image vendor is gone', ev:'Imagen 4 is retired on Vertex (30 Jun 2026) and shut down on the Gemini API (17 Aug 2026).', impact:'Pack E vendor, price and processing region change.', fix:'Business Architect: Vertex gemini-3.1-flash-lite-image, about \u20B93.6 an image, global processing; Founder decides.'},
 {sev:'B', t:'The Graph version is a Terraform literal that expires on 21 Jan 2027', ev:'provider-credentials.tf plus two more pins and a silent fallback.', impact:'Meta would silently re-route existing Connect calls.', fix:'Draft Work Contract: move to v27.0 with fallback v25.0.'}
]);
SA.REVIEW.totals={findings:45, fixed:29, byDesign:3, open:13};
SA.REVIEW.open=[
 ['CR-4','Compliance','The included boost: the EA memo reads it inside C-056; legal and tax points are for counsel','Counsel (through the Founder)'],
 ['CR-5','Compliance','Delegated decisions need the Founder\u2019s confirmation on review','Founder'],
 ['CR-21','Technical','Graph version move (v21.0 expires 21 Jan 2027) and the Meta daily-limit disagreement (50 vs 100) to read live','Founder authorizes; Platform IT Expert'],
 ['CR-24','Process','Three local branches to push in order after PR #716 merges','Chief Solution Architect on the Founder\u2019s word'],
 ['CR-28','Business','Margins at the candidate prices are 17, 28 and 40 percent against the 55 percent floor (the new image vendor adds about \u20B930 to \u20B995 a month)','Founder (FD-16: keep the floor, pilot without a price)'],
 ['CR-29','Business','Sandbox-only publishing: the pilot owner\u2019s real page gets nothing until the limit is lifted','Founder (FA-3), after CE-2'],
 ['CR-30','Business','The pilot has no inbox channel, so the enquiry journey cannot be shown','Founder (set expectations)'],
 ['CR-31','Business','Counsel, WhatsApp template approval and Meta review are on the critical path','Founder (FA-1, FA-2)'],
 ['CR-32','Business','The two-minutes-a-day owner target is unproven','Pilot measures it'],
 ['CR-34','Technical','The Constitutional Engine verifies no evidence and PublishAsync does not call Check or the CE','Draft Work Contract CE-hardening; Founder authorizes; before the sandbox limit is lifted'],
 ['CR-37','Technical','The built Meta connection requests three Page scopes only, so Instagram is unreachable','Platform IT Expert: scope-extension step and tester app'],
 ['CR-43','Business','ADR-015\u2019s Temporal Cloud price looks stale and Cloud wiring is absent from Terraform','Enterprise Architect, Founder, before any UAT'],
 ['CR-44','Compliance','The fetch worker\u2019s token authentication departs from ADR-049 mutual TLS','Enterprise Architect, Security Architect']
];
SA.REVIEW.fixedHighlights=SA.REVIEW.fixedHighlights.concat([
 ['A','Executors were described as gateway tools','They are connection-interface operations in Business Platform (ADR-063)'],
 ['B','The stop switch was a deployment setting','Business Platform data from the Founder operations area; fails closed'],
 ['B','Image URL was assumed single use and 15 minutes','Multi-fetch for the container life until Demo proof'],
 ['B','Late timers after an outage could publish inside quiet hours','Dispatch re-checks quiet window, cap and gap']
]);
SA.REVIEW.batch3=[
 ['Enterprise Architect','Seven ADRs drafted (062 to 068, PROPOSED); boost memo; CE-3 specified; REQ-10 deferred','Accept, amend or reject each (T3)'],
 ['Business Architect','Imagen 4 is retired; Vertex gemini-3.1-flash-lite-image about \u20B93.6 an image, processing outside India; cost per plan +\u20B930, +\u20B977, +\u20B995 a month','Choose the vendor (T12)'],
 ['Platform Architect','Own scheduler queue (Demo only); fetch worker and asset store designs; nine-step infrastructure sequence; Temporal Cloud price stale','Authorize each infrastructure group with its spend'],
 ['Platform IT Expert','Graph v27.0; v21.0 expires 21 Jan 2027; Instagram scopes missing in the built connection; JPEG-only and other limits; draft Work Contracts for the Graph move (10) and CE hardening (20)','Authorize the two Work Contracts (T14, T15)']
];
SA.REVIEW.sim1=SA.REVIEW.sim1.map(s=>s[0]==='Which Temporal queue?'?['Which Temporal queue?','Not stated','Own scheduler-queue; Demo only until Temporal Cloud is wired']:s);
SA.asOf='10 Dec 2026, after the four office sessions';

/* ================================================================================================================
   AFTER THE SEQUENCING DECISION (10 Dec 2026). Eight engine-first work contracts, three skill packs for 19 skills, the
   conversation layer (group O), the handover to the Platform IT Expert, and the documentation pull request.
   ================================================================================================================ */
Object.assign(SA.DOCS,{
 handover2:{t:'Handover to the Platform IT Expert', f:'strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md'},
 sequencing:{t:'Sequencing alternatives and the decision (engine first)', f:'architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md'},
 mvpplan:{t:'MVP and dependency plan (superseded in part by the sequencing decision)', f:'architecture/reference/components/dma-mesh-mvp-and-work-contract-plan.md'},
 packO:{t:'Pack O: the conversation layer (router, one voice, direction, language)', f:'architecture/reference/components/dma-group-o-conversation-layer-build-pack.md'},
 skilltemplate:{t:'Skill pack template and rules', f:'architecture/reference/components/dma-skill-pack-template.md'},
 skills1:{t:'Skill pack wave 1: know where I stand (7 skills, 94 requirements)', f:'architecture/reference/components/dma-skills-wave-1-pack.md'},
 skills2:{t:'Skill pack wave 2: see what works, and be found (7 skills, 92 requirements)', f:'architecture/reference/components/dma-skills-wave-2-pack.md'},
 skills3:{t:'Skill pack wave 3: plan, offers, add-ons (5 skills, 66 requirements)', f:'architecture/reference/components/dma-skills-wave-3-pack.md'},
 wc212:{t:'WC-212 Skill engine with the conversation layer (89 rows)', f:'work-contracts/WC-212-skill-engine.md'},
 wc213:{t:'WC-213 Owner memory and loop, with the Graph v27.0 move (67 rows)', f:'work-contracts/WC-213-owner-memory-and-loop.md'},
 wc214:{t:'WC-214 First-release skills, nine skills (124 rows)', f:'work-contracts/WC-214-first-release-skills.md'},
 wc215:{t:'WC-215 Trusted approval for publishing (39 rows)', f:'work-contracts/WC-215-trusted-approval-for-publishing.md'},
 wc216:{t:'WC-216 Rules and scheduler (40 rows)', f:'work-contracts/WC-216-rules-and-scheduler.md'},
 wc217:{t:'WC-217 Publishing hands, Google profile and booking executors, ten skills (184 rows)', f:'work-contracts/WC-217-publishing-hands-and-skills.md'},
 wc218:{t:'WC-218 Pictures, Instagram, ads executor and sixteen skills (269 rows)', f:'work-contracts/WC-218-pictures-ads-and-skills.md'},
 wc219:{t:'WC-219 Inbox, channel executors, environments, seven skills (140 rows)', f:'work-contracts/WC-219-inbox-channels-environments-and-skills.md'}
});
Object.assign(SA.DOCS,{
 skills4:{t:'Skill pack wave 4: calendar, Google profile, email, feedback, booking, campaign, availability (7 skills, 95 requirements)', f:'architecture/reference/components/dma-skills-wave-4-pack.md'},
 skills5:{t:'Skill pack wave 5: Instagram, Facebook, website, ads, audiences, creative optimisation (6 skills, 84 requirements)', f:'architecture/reference/components/dma-skills-wave-5-pack.md'},
 skills6:{t:'Skill pack wave 6: video, creators, storyboard, brand kit, print (5 skills, 69 requirements)', f:'architecture/reference/components/dma-skills-wave-6-pack.md'},
 skills7:{t:'Skill pack wave 7: WhatsApp, lead conversations, lifecycle, reputation, lead sources (5 skills, 67 requirements)', f:'architecture/reference/components/dma-skills-wave-7-pack.md'},
 executors:{t:'Executors pack: Google profile, email, ads and boost, booking and payment, replies and WhatsApp (69 requirements)', f:'architecture/reference/components/dma-executors-pack.md'}
});
Object.assign(SA.DOCS,{
 wcgraph:{t:'Specification: Graph API version move (a story of WC-213, 10 requirements)', f:'architecture/reference/components/dma-mesh-spec-graph-version-move.md'},
 wcce:{t:'Specification: Constitutional Engine hardening (stories of WC-215, 20 requirements)', f:'architecture/reference/components/dma-mesh-spec-ce-hardening.md'}
});
SA.GROUPS.push({id:'O', n:'Conversation layer', owner:'PR (router, composer, planner); BP (routing of several pinned skills)', seam:'ConversationService.ResolveChannelSkillAsync, skill_resolver.py, trial_induction.py, AlertBodyComposer', today:'Not built: a conversation resolves to one skill or stops', reqs:['REQ-14'], start:'pack', why:'Added on the Founder\u2019s direction: every skill routes, speaks and directs the owner through one layer.'});
SA.PACKS.push({g:'O', doc:'packO', reqs:18, built:'Single-skill routing, the induction reply, the alert body composer, the house voice as a prompt layer', fresh:'Router, structured owner message, one voice composer and linter, journey planner, language service, hand-over between skills', needs:['REQ-14'], first:'Router rules over replayed walkthrough turns, then the owner message schema'});
SA.BUILD_ORDER.splice(2,0,['2b','Conversation layer: router, owner message, voice, direction, language (built in the engine contract, Business Platform part in the memory contract)','O','REQ-14','S0']);
SA.REQS.push({id:'REQ-14', t:'The conversation layer: router, voice, direction and language', kind:'Extend ADR-043 and TB-11', owner:'Enterprise Architect', rec:'Accept as an extension: a router replaces CONVERSATION_SKILL_SELECTION_REQUIRED, skills return a structured owner message, the platform composes it in one voice, a planner chooses the one next step, language has an owner', blocks:'Nothing is built without it being recorded; the layer is behind a setting', founder:false, accepted:'Raised 10 Dec 2026 on your direction.'});
SA.REQS.forEach(r=>{if(['REQ-01','REQ-02','REQ-03','REQ-04','REQ-06','REQ-07','REQ-11'].includes(r.id)){r.founder=false;r.accepted='ADR-061 to ADR-068 approved by you on 10 Dec 2026; the Enterprise Architect records them Accepted.'}if(r.id==='REQ-13'){r.founder=false;r.accepted='ADR-061 approved by you on 10 Dec 2026.'}});
SA.DELIVERABLES=[
 {id:'D1', t:'Promotion into reference architecture and ADR requests', st:'review', pr:'716', wc:'WC-208', doneWhen:'Each item is in architecture/reference/ or has a raised ADR request', note:'Merged as PR #716 on 10 Dec 2026; later corrections and ADRs 061 to 068 are in the documentation pull request.', docs:['ref','req','wc208']},
 {id:'D2', t:'Solution design per API group: contracts, states, classes, errors, tests', st:'review', pr:'', wc:'WC-210, WC-211', doneWhen:'A platform engineer can build each group without asking a question', note:'15 groups (A to O) have a pack: 14 files, 261 requirements, the closed tool arguments, seven skill packs for all 42 skills (631 requirements) and an executors pack (69).', docs:['packA','packBL','packC','packD','packE','packF','packG','packH','packI','packJ','packK','packM','packN','packO','schema','overlay','skills1','skills2','skills3','skilltemplate']},
 {id:'D3', t:'Reuse map: which existing seam each group extends and what is new', st:'review', pr:'', wc:'WC-210, WC-211', doneWhen:'No group builds what already exists', note:'Every pack opens with what exists (verified by path) and what is new.', docs:['review']},
 {id:'D4', t:'Work contracts: sizable, sequenced by customer value and dependencies, each with tests, gates and rollback', st:'review', pr:'', wc:'WC-212 to WC-219', doneWhen:'Each contract names its tests, its Founder gate and its rollback', note:'Eight engine-first contracts, 952 requirement rows, each with its ledger; the sequencing alternatives are analysed; the handover to the Platform IT Expert is written.', docs:['sequencing','wc212','wc213','wc214','wc215','wc216','wc217','wc218','wc219','handover2']},
 {id:'D5', t:'Production readiness: what is declared but not provisioned, secrets, outside gates', st:'part', pr:'', wc:'WC-219 and the handover', doneWhen:'A dated list of what blocks production, each with an owner', note:'The blocker list with owners is in the handover memo (section 10); most items have no date because none is set.', docs:['handover2','start']}
];
SA.PRS=[
 {n:'714', title:'Record the DMA brainstorm and the solution architect handover (WC-206)', st:'done', date:'9 Dec 2026', office:'Enterprise Architect', maps:'All EA outcomes E1 to E12'},
 {n:'715', title:'Publish the DMA working papers from the blog (WC-207)', st:'done', date:'10 Dec 2026', office:'Platform IT Expert', maps:'Visibility of every EA page'},
 {n:'716', title:'Promote the DMA mesh and raise ADR requests (WC-208)', st:'done', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D1', note:'Merged.'},
 {n:'next', title:'Solution architecture pages, 14 build packs, 3 skill packs, 8 work contracts, ADR-061 to ADR-068 and the handover (WC-209 to WC-211)', st:'review', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D1 to D5, E1 to E13', note:'One documentation pull request; merging it also lands these pages on the Demo portal.'}
];
SA.TASKS=[
 {id:'T1', t:'Review and merge the documentation pull request (pages, packs, skill packs, eight contracts, ADRs 061 to 068, handover)', who:'Founder', st:'review', by:'', deliv:'D1 to D5'},
 {id:'T2', t:'Record ADR-061 to ADR-068 as Accepted (you approved them on 10 Dec) and decide REQ-14, the conversation layer', who:'Enterprise Architect', st:'ready', by:'', deliv:'D2'},
 {id:'T3', t:'Name the Constitutional Engine reviewer: the engine change needs a named review before merge', who:'Founder', st:'ready', by:'', deliv:'D4'},
 {id:'T4', t:'Choose the image vendor (Vertex gemini-3.1-flash-lite-image recommended, about \u20B93.6 an image, processed outside India)', who:'Founder', st:'ready', by:'', deliv:'D2'},
 {id:'T5', t:'Send the counsel brief (15 questions drafted)', who:'Founder', st:'ready', by:'', deliv:'D5'},
 {id:'T6', t:'Submit the nine WhatsApp templates (the digest uses the portal until approved)', who:'Founder', st:'ready', by:'', deliv:'D5'},
 {id:'T7', t:'Create the Meta tester app, check which access it already has, and submit App Review for Instagram', who:'Founder', st:'ready', by:'', deliv:'D5'},
 {id:'T8', t:'Choose the pilot owners and, later, decide when to lift the sandbox publishing limit for one (only after WC-215 lands)', who:'Founder', st:'plan', by:'', deliv:'D5'},
 {id:'T9', t:'Authorize the implementation session for WC-212 (skill engine) once ADRs are recorded; the Platform IT Expert then plans, implements all stories, tests once, and raises the pull request', who:'Founder, Platform IT Expert', st:'plan', by:'T1, T2', deliv:'D4'},
 {id:'T10', t:'Write the addenda the skill packs raised: pack B and L context kinds, proposal kinds for customer messages and spend plans, ADR-063 addendum for the new executors, counsel rows for customer lists, rewards, tax and payment status', who:'Chief Solution Architect, Enterprise Architect', st:'ready', by:'', deliv:'D2'},
 {id:'T11', t:'Pack B and L addendum: context kinds the skills need, a refresh trigger, a skill-finished record', who:'Chief Solution Architect', st:'plan', by:'', deliv:'D2'},
 {id:'T12', t:'Decisions raised by the skill packs: competitor reads, search and analytics sources, a Google connection, how an agency and a multi-location owner are modelled', who:'Enterprise Architect, Business Architect', st:'plan', by:'', deliv:'D2'},
 {id:'T13', t:'Fetch worker authentication (signed token against mutual TLS) and the Temporal Cloud price and wiring before any UAT', who:'Enterprise Architect, Security Architect, Founder', st:'plan', by:'', deliv:'D5'}
];
(function(){
 const e=Object.fromEntries(SA.EA_OUTCOMES.map(x=>[x.id,x]));
 Object.assign(e.E7,{st:'review', sa:[['sequencing','Sequencing decision: why this order'],['handover2','Handover to the Platform IT Expert'],['wc212','WC-212 skill engine'],['wc219','WC-219 inbox and environments']], gap:'Eight contracts are written and drafted for your review; none is authorized to build.'});
 Object.assign(e.E1,{sa:[['packA','Pack A: operations, tool loop and declarations'],['packO','Pack O: the conversation layer'],['skilltemplate','Skill pack template'],['skills1','Skill packs, wave 1'],['skills2','Skill packs, wave 2'],['skills3','Skill packs, wave 3']], gap:'All 42 skills and 5 executors are specified; the packs raised decisions for the Enterprise Architect, Business Architect and you.'});
})();
SA.REVIEW.totals={findings:45, fixed:29, byDesign:3, open:13};

/* ==== After the Enterprise Architect batch 3 and the Business Architect batch 2 (10 Dec 2026) ==== */
Object.assign(SA.DOCS,{
 ea3:{t:'Enterprise Architect batch 3: twelve decisions on the skill and executor packs', f:'architecture/reference/components/dma-mesh-ea-batch-3-2026-12-10.md'},
 ba2:{t:'Business Architect batch 2: scores, message rules, providers, candidates, margin', f:'architecture/reference/components/dma-mesh-ba-batch-2-2026-12-10.md'},
 adr069:{t:'ADR-069 Executors E1 to E5, addendum to ADR-063 (PROPOSED)', f:'adr/ADR-069-executors-e1-to-e5-addendum-to-adr-063.md'},
 adr070:{t:'ADR-070 Conversation layer: router, owner message, voice, planner, language (PROPOSED)', f:'adr/ADR-070-conversation-layer-router-owner-message-voice-planner-language.md'},
 adr071:{t:'ADR-071 Closed vocabularies: proposal kinds and stable skill ids (PROPOSED)', f:'adr/ADR-071-closed-vocabularies-proposal-kinds-and-stable-skill-ids.md'}
});
Object.assign(SA.DOCS,{
 skills1:{t:'Skill pack wave 1: know where I stand (7 skills, 102 requirements)', f:'architecture/reference/components/dma-skills-wave-1-pack.md'},
 skills2:{t:'Skill pack wave 2: see what works, and be found (7 skills, 99 requirements)', f:'architecture/reference/components/dma-skills-wave-2-pack.md'},
 skills3:{t:'Skill pack wave 3: plan, offers, add-ons (5 skills, 72 requirements)', f:'architecture/reference/components/dma-skills-wave-3-pack.md'},
 skills4:{t:'Skill pack wave 4: calendar, Google profile, email, feedback, booking, campaign, availability (7 skills, 99 requirements)', f:'architecture/reference/components/dma-skills-wave-4-pack.md'},
 skills5:{t:'Skill pack wave 5: Instagram, Facebook, website, ads, audiences, creative optimisation (6 skills, 88 requirements)', f:'architecture/reference/components/dma-skills-wave-5-pack.md'},
 skills6:{t:'Skill pack wave 6: video, creators, storyboard, brand kit, print (5 skills, 75 requirements)', f:'architecture/reference/components/dma-skills-wave-6-pack.md'},
 skills7:{t:'Skill pack wave 7: WhatsApp, lead conversations, lifecycle, reputation, lead sources (5 skills, 73 requirements)', f:'architecture/reference/components/dma-skills-wave-7-pack.md'},
 executors:{t:'Executors pack: Google profile, email, ads and boost, booking and payment, replies and WhatsApp (73 requirements)', f:'architecture/reference/components/dma-executors-pack.md'},
 wc212:{t:'WC-212 Skill engine with the conversation layer (112 rows)', f:'work-contracts/WC-212-skill-engine.md'},
 wc213:{t:'WC-213 Owner memory and loop, with the Graph v27.0 move (68 rows)', f:'work-contracts/WC-213-owner-memory-and-loop.md'},
 wc214:{t:'WC-214 First-release skills, nine skills (134 rows)', f:'work-contracts/WC-214-first-release-skills.md'},
 wc215:{t:'WC-215 Trusted approval for publishing (46 rows)', f:'work-contracts/WC-215-trusted-approval-for-publishing.md'},
 wc216:{t:'WC-216 Rules and scheduler (49 rows)', f:'work-contracts/WC-216-rules-and-scheduler.md'},
 wc217:{t:'WC-217 Publishing hands, Google profile and booking executors, ten skills (200 rows)', f:'work-contracts/WC-217-publishing-hands-and-skills.md'},
 wc218:{t:'WC-218 Pictures, Instagram, ads executor and sixteen skills (291 rows)', f:'work-contracts/WC-218-pictures-ads-and-skills.md'},
 wc219:{t:'WC-219 Inbox, channel executors, environments, seven skills (155 rows)', f:'work-contracts/WC-219-inbox-channels-environments-and-skills.md'}
});
(function(){
 const n={A:24,B:21,C:20,D:20,E:27,F:31,G:31,H:19,I:27,J:22,K:20,M:20,N:12,O:25,L:0};
 SA.PACKS.forEach(p=>{p.reqs=n[p.g]});
 SA.DELIVERABLES.find(x=>x.id==='D2').note='15 groups (A to O) have a pack: 14 files, 319 requirements, the closed tool arguments with the OwnerMessage, seven skill packs for all 42 skills (608 requirements) and an executors pack (73). The Enterprise Architect and Business Architect decisions of 10 Dec are applied.';
 SA.DELIVERABLES.find(x=>x.id==='D4').note='Eight engine-first contracts, 1,055 requirement rows, each with its ledger; the sequencing alternatives are analysed; the handover to the Platform IT Expert is written.';
 SA.REQS.forEach(r=>{if(r.id==='REQ-14')r.accepted='Answered by ADR-070 (PROPOSED, taken in your role); the router has its own operation kind.'});
 SA.TASKS=SA.TASKS.filter(t=>!['T10','T11','T12'].includes(t.id)).concat([
  {id:'T10', t:'Confirm or reverse the decisions taken in your role on 10 Dec (FD-26 to FD-34): the ADR-069 to ADR-071 acceptance, one wallet model, 24-hour approval class, candidate skills, owner-hosted websites, metered clips and voice, email and payment recommendations', who:'Founder', st:'ready', by:'', deliv:'D2'},
  {id:'T11', t:'Engage counsel and send the brief: it now has the 15 original questions, CQ-BA-1 to CQ-BA-20 and the five executor question sets', who:'Founder', st:'ready', by:'', deliv:'D5'},
  {id:'T12', t:'Register the new Thread Catalog units under C-091 and decide how to close the margin gap (the 55% floor is not met at the candidate prices)', who:'Founder', st:'ready', by:'', deliv:'D5'},
  {id:'T14b', t:'Start the Google Cloud project and OAuth verification when the Google connection is demonstrable on Demo; decide custody before any live Google token', who:'Founder, Security Architect', st:'plan', by:'', deliv:'D5'},
  {id:'T14c', t:'Open the Razorpay Technology Partner conversation (written answers owed)', who:'Founder', st:'plan', by:'', deliv:'D5'},
  {id:'T14d', t:'Security Architect view on the fetch worker authentication; Enterprise Architect appends the ADR-015 amendment note', who:'Security Architect, Enterprise Architect', st:'plan', by:'', deliv:'D5'}
 ]);
})();

/* ==== Page audit, 10 Dec 2026 (after #717 merged): outcome texts, pull requests, titles ==== */
(function(){
 const e=Object.fromEntries(SA.EA_OUTCOMES.map(x=>[x.id,x]));
 Object.assign(e.E2,{gap:'Accepted by you (FD-1). ADR-062 and ADR-070 (the conversation layer) record it; ADR-062 awaits the Enterprise Architect\u2019s \u201cAccepted\u201d.'});
 Object.assign(e.E3,{gap:'Written. ADR-063, ADR-066, ADR-067 and ADR-069 answer REQ-02, REQ-04, REQ-06 and the executors; the Enterprise Architect records the first four as Accepted.'});
 Object.assign(e.E4,{gap:'Written. ADR-068 answers REQ-07; consent is an interim rule (FD-34) until counsel answers; no real channel exists yet.'});
 Object.assign(e.E5,{gap:'Written for all 15 groups, all 42 skills and 5 executors (14 mesh packs, 7 skill packs, 1 executors pack).'});
 Object.assign(e.E6,{gap:'Decided: keep the floor, pilot without a price (FD-16). The Business Architect\u2019s check: the floor is not met at the candidate prices; only Winner at \u20B93,999 with media metered reaches it. Your choice: lower fixed cost, meter media, or higher prices after the pilot.'});
 Object.assign(e.E8,{gap:'Replay tests read fixtures extracted from the pages (first story of WC-212); pilot numbers are still placeholders.'});
 Object.assign(e.E10,{sa:[['decisions','Decision record FD-1 to FD-34'],['req','REQ-05']], gap:'All your decisions are carried; FD-2 on the boost is settled as one wallet model (FD-27) pending your confirmation and counsel.'});
 SA.DOCS.decisions.t='Founder decision record (FD-1 to FD-34; FD-26 to FD-34 taken in your role)';
 SA.DOCS.req.t='ADR requests REQ-01 to REQ-14 to the Enterprise Architect';
 SA.PRS=[
  {n:'714', title:'Record the DMA brainstorm and the solution architect handover (WC-206)', st:'done', date:'9 Dec 2026', office:'Enterprise Architect', maps:'All EA outcomes E1 to E12'},
  {n:'715', title:'Publish the DMA working papers from the blog (WC-207)', st:'done', date:'10 Dec 2026', office:'Platform IT Expert', maps:'Visibility of every EA page'},
  {n:'716', title:'Promote the DMA mesh and raise ADR requests (WC-208)', st:'done', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D1', note:'Merged.'},
  {n:'717', title:'Solution architecture pages, 14 build packs, 3 skill packs, 8 work contracts, ADR-061 to ADR-068, the handover (WC-209 to WC-211)', st:'done', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D1 to D5', note:'Merged by you at 08:19 UTC.'},
  {n:'718', title:'The remaining 23 skill packs, the executors pack, the architect decisions (ADR-069 to ADR-071), the re-cut contracts and the decisions page (WC-211)', st:'review', date:'10 Dec 2026', office:'Chief Solution Architect', maps:'D2 to D5', note:'Open. Merging it also lands these pages on the Demo portal.'}
 ];
})();
SA.asOf='10 Dec 2026, after the work contracts and the architect decisions';
