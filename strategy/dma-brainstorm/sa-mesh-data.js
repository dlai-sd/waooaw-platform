/* Mesh blueprint data: interface, API and classes per group, the tool loop (Option A of REQ-01) and one worked journey.
   "exists" lists were found in the repository on 10 Dec 2026; "new" lists are proposals for the per-group designs (deliverable 2). */
window.MESH = {
// Boxes of the picture. c: colour class.
BOXES: [
 {id:'ch', x:30, y:20, w:1140, h:54, c:'#475569', t:'Owner and customer channels', s:'Portal · WhatsApp · Instagram and Facebook messages · Google · email'},
 {id:'bp', x:30, y:130, w:300, h:130, c:'#2563eb', t:'Business Platform (BP, .NET)', s:'B context · F approvals · H connections · I policy · J inbox · N notify'},
 {id:'pr', x:400, y:130, w:330, h:130, c:'#7c3aed', t:'Professional Runtime (PR, Python)', s:'Only caller of DMA · A invoke · K scheduler · G execute · tool loop'},
 {id:'air', x:800, y:130, w:180, h:130, c:'#0d9488', t:'AI Runtime (AIR)', s:'D inference · E media'},
 {id:'wbe', x:1000, y:130, w:170, h:130, c:'#b45309', t:'Billing Engine (WBE)', s:'M credit guard'},
 {id:'dma', x:400, y:340, w:330, h:120, c:'#be185d', t:'DMA image (private, Python)', s:'42 skills · prompts L1 to L6 · proposals only · no credentials · no outbound calls'},
 {id:'gw', x:30, y:520, w:1140, h:56, c:'#ca8a04', t:'Constitutional Tool Gateway (library in PR and AIR) with the Constitutional Engine check', s:'C observe · G provider calls · every external call passes CE.ValidateAction and writes evidence'},
 {id:'ext', x:30, y:630, w:1140, h:50, c:'#475569', t:'Providers and sources', s:'Meta · Google · WhatsApp partner · media vendors · search and review sources · payment'}
],
// Arrows: from, to, label, points
ARROWS: [
 ['ch','bp','',[180,74,180,130]],['ch','pr','',[560,74,560,130]],
 ['pr','dma','A: invoke  ⇄  tool requests and results',[565,260,565,340]],
 ['pr','bp','B F H I J N',[400,195,330,195]],
 ['pr','air','D E',[730,195,800,195]],
 ['air','wbe','',[980,195,1000,195]],
 ['pr','gw','C G',[640,260,640,520]],
 ['gw','ext','',[600,576,600,630]]
],
// The tool loop (Option A of REQ-01): the only way DMA ever "calls" the platform.
LOOP: [
 ['1','PR → DMA','POST /internal/v1/invocations (exists)','Invoke a skill operation with context. Body gains `operation` (observe, infer, explain, simulate, plan, improve) and `skill@version`.','AgentRuntimeAdapterGateway.execute (exists)'],
 ['2','DMA → PR','Response `status: NEEDS_TOOLS` with `toolRequests[]` (new)','DMA cannot reach anything, so it says what it needs: `{id, group, tool, args, costClass}`. Side effects stay empty (TB-1).','SkillOperationRouter, ToolRequest (new)'],
 ['3','PR → platform','Per request: group C, D, E, I, M, B… (the tables below)','PR runs each request through the Constitutional Tool Gateway or the owning BP/WBE route with its own identity. Credit estimate and policy check happen here, before cost.','ToolLoopOrchestrator (new), ConstitutionalToolGateway (exists)'],
 ['4','PR → DMA','POST /internal/v1/invocations/{id}/tool-results (new)','PR returns `toolResults[]` in the same order, with provenance, cost and limitations, and a new continuation token.','ToolResult (new)'],
 ['5','DMA → PR','Response `status: COMPLETED` with `proposals[]`','A proposal is an artifact (draft, plan, reply) with its hash and an empty side-effects list. The loop repeats from step 2 while DMA still needs tools; the loop has a step limit and a cost cap.','ProposalBuilder (new)'],
 ['6','PR → BP / owner','Groups I, F, N, then G, then L','Policy verdict stored with the hash, owner approves the exact version, executor runs, receipt returns as an event.','PolicyCheckService, ArtifactApprovalService, ExecutionWorkflow (new)']
],
// Interface, API, classes per group. ex = exists (verified), nw = new proposal.
GROUPS: {
 A:{iface:'IAgentRuntimeAdapter (PR calls DMA)', api:['POST /internal/v1/invocations','GET /internal/v1/invocations/{id}  ·  /events  ·  /result','POST /internal/v1/invocations/{id}:cancel','NEW POST /internal/v1/invocations/{id}/tool-results'], spec:'agent-runtime-adapter-v1.openapi.yaml', where:'PR (Python) → DMA (Python)', ex:['AdapterClient, AdapterResolver, AgentRuntimeAdapterGateway (professional-runtime/adapter_gateway.py)','create_adapter, _handle (digital-marketing-agent/digital_marketing/adapter.py)'], nw:['ToolRequest, ToolResult, ToolLoopOrchestrator (PR)','SkillOperationRouter, SkillCatalogue (DMA)']},
 B:{iface:'ICustomerContextStore, IImprovementLedger', api:['GET /internal/v1/relationships/{id}/context/facts','PUT /internal/v1/relationships/{id}/context/facts','POST /internal/v1/relationships/{id}/ledger/predictions','GET /internal/v1/relationships/{id}/ledger/context?skill='], spec:'new, beside dma-relationship-outcome-adapter.openapi.yaml', where:'BP (.NET)', ex:['domain-outcomes projection routes (dma-relationship-outcome-adapter.openapi.yaml)'], nw:['CustomerContextController, ContextFactStore (provenance SAID, OBSERVED, INFERRED, OWNER)','ImprovementLedgerService, PredictionRecord, ResultRecord, LessonRecord']},
 C:{iface:'IObservationSource', api:['Tool `observe.read` through ConstitutionalToolGateway.call','Source rows in the provider registry (9 sources)'], spec:'new tool schema', where:'PR through the gateway library (REQ-02)', ex:['ConstitutionalToolGateway (src/trust-layer/ctg/gateway.py)'], nw:['ObservationSourceRegistry, ObservationReader, FactCache, SourceTerms (retention, cost line)']},
 D:{iface:'IInferenceGateway', api:['Tool `llm.complete` through the gateway, with promptLayers L1 to L6 and tier','AIR route for generation (conversation-generation.openapi.yaml)'], spec:'conversation-generation.openapi.yaml', where:'AIR (Python)', ex:['GovernedInferenceToolGateway.generate (src/trust-layer/ctg/governed_inference.py)','ModelRegistry via Founder Models (WC-198)'], nw:['PromptLayerRegistry, PromptComposer (versioned layers, no free-form prompt)','VoiceConductHook']},
 E:{iface:'IMediaJobService', api:['POST /internal/v1/media/jobs  (estimate, sketch, preview, final)','GET /internal/v1/media/jobs/{id}'], spec:'new', where:'AIR (candidate, REQ-02)', ex:['Voice and media gateways (wc062 voice contracts), partly'], nw:['MediaJobService, LadderGuard, LabelStamper, LikenessConsentCheck, SafetyScan (C-061)']},
 F:{iface:'IArtifactApprovalService', api:['POST /internal/v1/approvals  (artifact hash, summary, expiry)','Event approval.decided','Customer decisions: employment commands ACCEPT_ARTIFACT_VERSION and CONFIRM_SCOPE_BOUNDARY (exist)','GET /api/v1/employment/relationships/{id}/real-work/artifacts (exists)'], spec:'real-work.openapi.yaml, conversational-employment-business-platform.openapi.yaml', where:'BP (.NET)', ex:['PlatformProfessionalApprovalsController','ConversationInferenceApprovalsController','Real-work locked artifacts and timeline (WC-170)'], nw:['ArtifactApprovalService (exact hash, expiry, exception-only mode)','ApprovalDecidedEvent']},
 G:{iface:'IProviderExecutor', api:['POST /internal/v1/execute  (artifact hash, approval id, verdict id, reservation id, idempotency key)','Event execution.published with receipt'], spec:'new, extends the publication contract section 8', where:'PR workflow, custody in BP', ex:['ICustomerConnectionInterface.PublishAsync (business-platform/Services/AgentOperation/AgentOperationPorts.cs)','Publication contract section 8 (state and idempotency)'], nw:['ExecutionWorkflow (Temporal), PreflightChain (7 checks), ExecutorRegistry','InstagramMediaPublishExecutor first (D12), then reply executors, then boost']},
 H:{iface:'ICustomerConnectionInterface', api:['GET /api/v1/provider-connections (ProviderConnectionsController, exists)','ListAsync returns ConnectionFacts, never a key','Events connection.granted, scope_upgrade_needed, revoked (new)'], spec:'business-platform.openapi.yaml', where:'BP (.NET)', ex:['ICustomerConnectionInterface, ConnectionFacts, ConnectedPost','ProviderConnectionsController, ProviderCredentialResolver'], nw:['ScopeMap per skill, ConnectionEventPublisher']},
 I:{iface:'IPolicyCheck, IPolicyService', api:['POST /internal/v1/policy/checks  (artifact hash, channel, content, context)','Response verdict ALLOW | ALLOW_WITH_CHANGES | HOLD_FOR_OWNER | BLOCK with ruleSetVersion'], spec:'new', where:'BP (.NET); CE stays final (REQ-06)', ex:['CE.ValidateAction (ADR-042)'], nw:['PolicyCheckService, RuleSetRepository','ConsentOptInCheck, ChannelWindowCheck, QuietHoursCheck, ClaimsDomainCheck, OfferTermsCheck, AiLabelCheck, LikenessConsentCheck, AiDisclosureCheck, VoiceConductCheck']},
 J:{iface:'IContactStore, IThreadService', api:['Event inbox.message_received','GET /internal/v1/contacts/{id}','POST /internal/v1/contacts/merge-proposals','POST /internal/v1/threads/{id}/handover','POST /internal/v1/contacts/{id}/erase'], spec:'new', where:'BP (.NET), REQ-07', ex:['Conversation core, customer engagement workspace (read models)'], nw:['ContactController, ContactAggregate, ThreadService, ConsentLedger, MergeProposalService']},
 K:{iface:'ISchedulePlanner', api:['POST /internal/v1/schedule/proposals','Events execution.slipped, schedule.moved'], spec:'new', where:'PR (Temporal)', ex:['Temporal workflows, WhatsApp outbox worker'], nw:['SchedulerWorkflow, SlotPlanner (caps, quiet hours, conflicts), RetryOncePolicy']},
 L:{iface:'IResultEventSink', api:['POST /internal/v1/real-work/events (PR to BP, exists)','Result events delivered to DMA inside the tool-loop context (L5)'], spec:'real-work.openapi.yaml', where:'BP event store → PR → DMA', ex:['Real-work event ingest route and timeline (WC-170)'], nw:['ResultEventPublisher, RetentionPolicy (Google 30 days)']},
 M:{iface:'ICreditGuard', api:['POST /internal/v1/real-work/spend/authorize  (estimate)','POST /internal/v1/real-work/spend/reserve','POST /internal/v1/real-work/spend/charge  (commit)','POST /internal/v1/real-work/spend/reconcile'], spec:'real-work.openapi.yaml (WBE private routes)', where:'WBE (Python)', ex:['spend_chain/private_routes.py (WC-170 sandbox spend chain)','Bucket reserve and release (ADR-034)','billing-engine/meter/allowance_service.py'], nw:['LadderGuard, CostEstimator, ReservationExpiry, release route','Thread Catalog units for reads, media, boost (C-091)']},
 N:{iface:'IOwnerNotifier', api:['POST /internal/v1/notify  (kind, body, actions)','NotificationsController at /api/v1/notifications/alerts (exists)'], spec:'business-platform.openapi.yaml', where:'BP (.NET)', ex:['IOperationAlertSink, IOperationConversationNotice (business-platform/Services/AgentOperation/AgentOperationPorts.cs)','NotificationsController','Owner WhatsApp journey and outbox'], nw:['DigestBatcher, OwnerHoursPolicy, UrgencyRouter']}
},
// One worked journey: a post from theme to published, with the group, the call and the class at each step.
JOURNEY: [
 ['1','PR','A','Invoke skill `TH` operation `observe`','POST /internal/v1/invocations','AgentRuntimeAdapterGateway'],
 ['2','DMA','A','Needs the last 90 days of posts: returns NEEDS_TOOLS','toolRequests[observe.read instagram.public_profile]','SkillOperationRouter'],
 ['3','PR','C','Runs the read through the gateway; cached, costed, tagged OBSERVED','Tool observe.read','ConstitutionalToolGateway, ObservationReader'],
 ['4','PR','B','Stores the facts with provenance; reads the profile','PUT /internal/v1/relationships/{id}/context/facts','ContextFactStore'],
 ['5','PR → DMA','A','Sends tool results; DMA needs a draft: asks for inference','POST …/tool-results, then NEEDS_TOOLS [llm.complete]','ToolLoopOrchestrator'],
 ['6','PR','M','Estimates and reserves the cost before the call','POST /internal/v1/real-work/spend/authorize and /reserve','CostEstimator, LadderGuard'],
 ['7','PR','D','Calls the model with layers L1 to L6','Tool llm.complete','GovernedInferenceToolGateway, PromptComposer'],
 ['8','DMA','A','Returns COMPLETED with a post proposal and its hash, side effects empty','proposals[]','ProposalBuilder'],
 ['9','PR','I','Policy check on the exact hash; verdict stored','POST /internal/v1/policy/checks','PolicyCheckService'],
 ['10','PR','F, N','Owner is asked once, in her language and hours, and approves the exact version','POST /internal/v1/approvals, POST /internal/v1/notify','ArtifactApprovalService, DigestBatcher'],
 ['11','PR','K, G','Slot chosen inside caps; seven pre-flight checks; publish through the connection','POST /internal/v1/schedule/proposals, POST /internal/v1/execute','SchedulerWorkflow, ExecutionWorkflow, ICustomerConnectionInterface'],
 ['12','PR','M, L','Commit the cost; the receipt and later the results return as events','POST …/spend/charge, POST /internal/v1/real-work/events','ResultEventPublisher']
]
};
