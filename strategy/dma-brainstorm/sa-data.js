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
