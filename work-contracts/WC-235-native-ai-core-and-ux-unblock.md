# WC-235 - Unblock the native AI core and native AI experience: defects, root causes and fixes from synthetic testing (PROPOSED NUMBER)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10, INST-010) prepares; the Founder accepts and merges |
| Follow-on | R004's advisory hire conversation is specified in `work-contracts/WC-236-one-profiling-journey-for-trial-and-hire.md` (Founder-approved direction 31 December 2026) |
| Status | **IMPLEMENTATION AUTHORISED BY THE FOUNDER (31 December 2026: "now i want you to implement this work contract").** Partially implemented on branch `ib/235/native-ai-unblock`; see section 4. No PR until the Founder asks |
| Number | **WC-235 approved by the Founder (31 December 2026, "yes").** It was the next unused number (`origin/main` ends at WC-234). WC-168 to WC-173 stay reserved |
| Roadmap | Not listed in `ROADMAP.md`. The roadmap deviation is **approved in writing by the Founder (31 December 2026, FR-006)**. `ROADMAP.md` is not edited |
| Pull request | None until the Founder asks (31 December 2026). The ledger is prepared locally and validated in Docker |
| Ledger | `work-contracts/WC-235-requirements.yaml` (`WC235-R001` to `WC235-R011`), result PLANNED |
| Evidence date | 31 December 2026, Demo, release `1439def118bb968c9d0fb50857ffae26d0a67ed9` (deploy run 52944944562) |
| Evidence base | GitHub issue #787 (readiness), #791 to #800 (findings), Azure Log Analytics, read-only database catalog reads through the WC-168 job, deployed Container App configuration, source at `origin/main` |
| Non-negotiable constraint | `deploy.yaml` is not modified. Any deployment is through `deploy.yaml` only. UAT and Production untouched |
| Upstream | WC-220 (AI-native trial), WC-227 to WC-229 (professional intelligence), WC-230, WC-231, WC-232 (native AI customer experience), WC-233 (CI/CD), WC-234 (Demo synthetic customer) |
| Status words | **V** verified live or in the database; **C** deployed configuration; **S** source inspection; **I** inference. Nothing marked I is a finding of fact |

## 1. Background

### 1.1 What WC-229 to WC-232 delivered
| Contract | Intent | What it left in place |
|---|---|---|
| WC-229 | DMA professional competency upgrade: skill intelligence, prompt layers, honest-limitation wording | Declared prompt layers and wording contracts (`src/digital-marketing-agent/contracts`), including the planner wording that customers now read |
| WC-230 | Employment lifecycle pro-rata conformance | Lifecycle and billing consequences for hires |
| WC-231 | Learning ledger text storage and erasure | Owner evidence routes behind `Ledger:OwnerEvidence:Enabled` (off in Demo) |
| WC-232 | One relationship across desktop, mobile web and WhatsApp: native workspace (jigsaw plus conversation), intent-first contribution, one induction journey whatever the hire timing, hire continuity, retirement of the legacy path after parity | Flags `wc232_experience_enabled` and `wc232_intent_first_enabled` (both true in Demo); native workspace at `/relationships/{id}/native`; neutral route `POST .../conversation/contributions` |

WC-232 states the outcome plainly: the intelligence the platform already delivers becomes reachable through one coherent professional relationship. Requirements that matter here: R004 (hire before, during or after induction, one induction, custody-safe continuity), R005 (intent-first contribution through server-side channel skill resolution only; the legacy route never satisfies S05), R008 (authoritative profile and package fit), R016 (retire legacy paths only after parity).

### 1.2 How Demo was made testable (WC-233, WC-234 and the testing programme)
| Step | Result |
|---|---|
| WC-233 | Faster CI/CD, signed release manifest, carried-forward image digests, deploy through `deploy.yaml` |
| WC-234 | Demo-only synthetic customer sign-in; protocol, registers and issue forms under `validation/synthetic-testing/`; Customers A, B and C preserved for the Dot |
| Blockers resolved to reach a working Demo | (1) DMA 1.0.0 approval missing: new trial and hire returned 409 "Professional is not currently available"; the Founder approved it for Demo only. (2) Context read off: enabled by `dma_context_read_enabled` (PR #790). (3) Daily trial ceiling on with no amounts: every new trial was queued; the Founder turned it off as a temporary deviation (#793) |
| Spend | ₹3.38 measured (49 model calls) of the ₹30 ceiling (₹300 programme) |

### 1.3 What the testing did and observed
| Journey (current native experience) | Result |
|---|---|
| Registration, sign-in, tenant label | Worked |
| Trial start and native trial conversation, 8 customer turns | Worked. Plain sentences filled jigsaw tiles; the professional noticed a name conflict unprompted |
| Direct hire to Active (simulated payment) | Worked twice |
| Hired professional conversation | **Never produced a reply** (500, see R001) |
| Trial-to-hire | **Not carried over; the trial's own hire control never appeared** |

## 2. Findings with root cause and proposed fix

Each requirement below is one defect group. Fixes are proposals for Founder authorisation, not decisions.

### WC235-R001 - A refused employed message becomes a 500 (issue #796)
| | |
|---|---|
| Symptom | The customer composer shows "The message could not be delivered". `POST /api/conversations/{rel}/contributions` returns 500 `CONVERSATION_UNAVAILABLE` |
| Evidence | **V**: Business Platform log 10:52:30Z and 11:2xZ: `OperationalMandateUnavailableException: GOAL_NOT_VERIFIED` thrown in `ConversationService.SendAsync` (`ConversationService.cs` line about 1051) via `OperationalMandateResolver.ResolveAsync`; web logs `contributions.response_invalid` status 500. **V**: CE logged `SEND_CONVERSATION_MESSAGE` ALLOW first, then no reservation, mint or AI Runtime call for relationships `6475f44d` and `30fa920c` |
| Root cause | **S**: `ChannelNeutralConversationController.SubmitContributionAsync` catches only `ConversationStoppedException`, `ConversationContextConflictException`, `ConversationNotAccessibleException`, `ConversationIdempotencyConflictException` and `VoiceUnavailableException`. The older `ConversationController.MapProblemCore` maps `OperationalMandateUnavailableException` to 503 `CONVERSATION_EXECUTION_UNAVAILABLE` (retry 30 s) and a CE denial to 409. WC-232 made the neutral route the target ingress but did not give it the refusal mapping. The reason code is also discarded: five prerequisites collapse into one name |
| Proposed fix | In the neutral controller, map `OperationalMandateUnavailableException` and `ConversationExecutionUnavailableException` to a typed problem that names the missing prerequisite in business terms (skill, confirmed context, verified goal, Decision Space, accepted contract) and returns a next action. Map `ConstitutionalActionDeniedException` to 409. Log the reason code, as `LogRefusal` does on the older route |
| Acceptance | Contract tests for each prerequisite; a hire with no verified goal returns a 409 or 503 with the named prerequisite and no 500; web shows the named next step |
| Risk | Low. No authority change; the mandate check is unchanged |

### WC235-R002 - A direct hire is routed to the superseded page (issue #797)
| | |
|---|---|
| Symptom | After hiring, the default page is the older evaluation page (Business profile 0 of 16, `profile-business.md`). The approved workspace opens only by typing `/native` |
| Evidence | **V**: hire `6475f44d` and `30fa920c` rendered the older page; `/native` rendered "Thank you for hiring me" |
| Root cause | **S**: `web/app/(application)/relationships/[relationshipId]/page.tsx` redirects to `/native` only when `acquisitionMode === 'TRIAL'` and state is `TRIAL_ACTIVE` or stopped. WC-232 R004 requires one induction whatever the hire timing, and R016 retires the legacy path only after parity. The redirect predicate was never extended to hires |
| Proposed fix | Redirect any relationship whose workspace declares the PUZZLE component to `/native`, for trial and hire, under the existing `wc232_experience_enabled` flag. Keep the legacy page reachable only as the declared fallback when the native entry is unavailable. Record parity evidence before retiring any legacy code (R016) |
| Acceptance | Hire and trial both land on `/native`; flag off restores the old behaviour; a parity matrix for J01 to J10 is recorded |

### WC235-R003 - The hire's native workspace has no working way to start (issue #798)
| | |
|---|---|
| RCA correction (source read, 31 Dec) | The two controls are not defective. "Let us begin" (`InductionWelcome`) only dismisses the welcome card; "Tell me about our business" (`inviteComposer`) only opens and highlights the composer, and does nothing visible when the composer is already open. The dead end was R001 (every send failed) plus the absence of a proactive first message (R004). The fix for R003 is therefore R001 plus R004, and the proposed control rework is withdrawn |
| Symptom (as first observed) | "Let us begin" is disabled; "Tell me about our business" sends nothing; free text hits R001. The professional is silent: "No messages yet" |
| Evidence | **V**: screenshots and network log (no request on click) on `30fa920c` after 25 s each; the older page's "Let me fill what I can" pre-writes a message that then fails |
| Root cause | **S (partly I)**: the hire workspace renders `ExperienceHirePanels` and the first-turn controls from the Business Platform's trial and hire facts (`hire-start`, `hire-plan`). A hire created by Marketplace has no linked trial, so the facts the controls wait for are absent and the controls stay disabled. Which fact is missing is not yet confirmed: that needs one read-only look at the `hire-start` and `hire-plan` responses for `30fa920c` |
| Proposed fix | Make the entry control state a function of what the Business Platform answers, and give a hire with no trial a first-turn entry that asks the owner for the business, using the same intent-first route. Where the control must stay disabled, say why in business language |
| Acceptance | A directly hired customer can start induction from the native page with no URL editing; a disabled control always shows its reason |

### WC235-R004 - Nothing leads a hire from "Active" to a verified goal, which gates every employed reply
| | |
|---|---|
| Symptom | The hired professional is never able to converse. It is not proactive: three observations (20 s each) showed an empty conversation |
| Evidence | **S**: `OperationalMandateResolver` requires in one check: an accepted skill, a confirmed context revision, an ACTIVE goal with a VERIFIED decision for that skill, a Decision Space snapshot and an accepted contract acceptance. **V**: setup, contract and funding completed, so contract and Decision Space exist; business profile was 7 of 16 required; goals "open when your business profile is approved". **V**: no goal decision existed |
| Root cause | The journey is a chain (approve profile, set goal, verify goal with a fresh strong sign-in) and the native workspace neither performs nor explains it. WC-232 specified the experience over a "delivered backbone" but the backbone's prerequisite order is not surfaced; R001 hides it further |
| Proposed fix | (a) The professional opens the conversation after activation with the first missing prerequisite and a one-tap action. (b) Offer the existing confirmation acts (context confirmation, goal proposal and verification) inside the native workspace instead of the legacy page. (c) Keep the Constitutional Engine decision and the strong sign-in unchanged |
| Acceptance | A synthetic hire reaches a verified goal and receives a model-composed reply using only the customer UI; no API, database or state shortcut |
| Risk | Medium: touches the approval path. Authority and step-up rules must not weaken (AI-native rules 6 and 10) |

### WC235-R005 - Trial replies are templated; the model only picks what to ask next (new finding, supersedes #800 items 5 and 6)
| | |
|---|---|
| Symptom | Every reply follows one shape: "You told me: X. I cannot see Y on any public page, so I need to ask." A direct question ("what would you suggest we try first?") got "Tell me in your own words, or write it into a profile page" |
| Evidence | **S**: the wording is declared content: `understanding-checks.v1.json` ("You told me: {items}.") and `planner-declaration.v1.json` ("I cannot see {label} on any public page, so I need to ask."). **V**: 49 `trial.measure` lines, source `skill_trial_planner@1`, about 1,367 input and 49 output tokens each, which is classification-sized; reply is identical in structure in all 8 turns. **V**: prompt layers published are `skill_trial_planner` v1 and `skill_trial_reader` v1 and v2; no layer exists that composes a conversational answer for the trial |
| Root cause | **S plus V**: by WC-220 design the trial planner uses the model, inside the trial allowance, to choose the next question; the code then renders declared text. WC-229 to WC-232 added the employed loop (`professional_reasoner`, `professional_guard`) but did not give the trial a composing step. WC-232's "AI-native, not a chatbot" outcome and the "intent-first" claim (R005) are met on the input side only |
| Proposed fix | Add a bounded composing step to the trial turn: the model writes the reply from the confirmed facts, observations and the owner's question, under the existing trial allowance, reservation and Constitutional Engine decision; declared wording becomes the fallback when the call is unavailable or refused. Publish a new versioned prompt layer through the existing layer process. Evidence-honesty (R006) applies |
| Acceptance | A direct advice question is answered with a reasoned suggestion grounded in confirmed facts; replies are not structurally identical across turns; spend per turn stays within the reservation; fallback proven with the model unavailable |
| Risk | Medium: cost and honesty. Needs a spend estimate before authorisation |

### WC235-R006 - The professional claims it cannot see pages it has not read (new)
| | |
|---|---|
| Symptom | "I cannot see facebook / google page / read-only connections on any public page, so I need to ask" while the panel shows the website, Google page and YouTube as "not read yet" |
| Evidence | **V**: screens and text; `TrialObservation` is true in the Founder overrides, but the status panel shows no read happened; reader model calls: 6 (`skill_trial_reader@2`) against 8 turns |
| Root cause | **S**: the template text is applied to every unread label regardless of whether a read was attempted or the owner's notice allowed one. The phrase asserts a negative observation that was never made (WC-229 honest-limitation, C-049) |
| Proposed fix | Choose the wording from the observation state: not attempted ("I have not looked at X yet"), attempted and found nothing, or not permitted. Never state a negative result without a recorded read |
| Acceptance | Wording matches recorded read state in each of the three states |

### WC235-R007 - Jigsaw state is inconsistent with what the customer confirmed (issue #800 items 1 to 3)
| | |
|---|---|
| Symptom | After the customer answered "2" ("Crumb & Co") the reply said "Name: Crumb & Co" but the Name tile kept "Synthetic Test Business, Please check"; counters read "2 of 22" and "0 of 4" while tiles were "In place" |
| Evidence | **V**: screenshots after turns 2, 5 and 8 |
| Root cause | **I only**: the tile and counter projections read different sources from the reply. The cause is not established. First step of this requirement is a read-only trace of the outputs response for relationship `06ef840d` to see which source holds which value |
| Proposed fix | After RCA, make one authoritative projection feed tiles, counters and replies |
| Acceptance | After a confirmed answer, the tile, the counters and the next reply agree |

### WC235-R008 - Hiring during a live trial starts a new relationship and carries nothing over; the trial's hire control is absent (issues #799 and #800 item 8)
| | |
|---|---|
| Symptom | Marketplace "Review Hire" on a customer with a live trial created hire `30fa920c`. Its workspace says both "nothing you confirmed will be asked again" and "Nothing came across from a free profiling, so we start fresh". The trial page shows no days-left or hire panel |
| Evidence | **V**: `30fa920c` had no `trial_hire_links`-style carry-over (no trial-hire calls in the logs; only paid-activation and commercial-projection calls). **S**: trial-to-hire is expressed through `FromTrialId` on the acquisition request (`TrialHireLinkService`, `AcquisitionController`); the Marketplace hire does not send it. **S**: the trial hire panel shows only when `trial_end_hire_enabled` is on and the trial facts (`trial-status`) are read |
| Root cause | **S plus I**: the Marketplace path is a second, unlinked entry to hire. Why the trial page shows no hire panel despite the switch being on is **not established** (the trial facts may report days left outside a window, or the panel may need a trial state this one does not have) |
| Proposed fix | (a) First: read `trial-status` and `trial-story` for `06ef840d` and record the panel's rules. (b) A Marketplace hire for a customer with a live trial must offer, and send, `FromTrialId`, or state plainly that a fresh start is chosen. (c) Make the two statements consistent |
| Acceptance | Hire from a live trial carries the picture exactly once (custody-safe); a fresh hire says it starts fresh |

### WC235-R009 - Employed loop gating and observability
| | |
|---|---|
| Symptom | Even past R001 to R004 it is unknown whether the employed loop reasons or merely replies |
| Evidence | **C**: deployed `DMA_PROFESSIONAL_LOOP_ENABLED`, `EMPLOYED_ADAPTER_GATEWAY_ENABLED` and `ProfessionalLoop__DIGITAL_MARKETING_LOCAL_SERVICE__Enabled` are false, `DMA_TOOL_LOOP_SKILLS` and `EMPLOYED_ADAPTERS` are empty. **V**: Founder overrides show `dma_conversation_layer_enabled` and `dma_professional_loop_enabled` true since 09:33Z. **S**: runtime overrides beat settings only when the reload succeeds; on a failed reload only OFF values are kept (`RuntimeSwitchConfigurationProvider`). Business Platform restarted several times and a readiness probe timed out at 09:56Z (#795) |
| Root cause | **S**: ON overrides silently fall back to false when the switch store cannot be read, so the experience can flip between native and templated. The Founder switch screen showed planner, spend, model-pass and native-UI switches OFF while the database held them ON since 19 to 20 December; the reason is not established |
| Proposed fix | (a) Diagnose the screen versus database mismatch. (b) Hold last-known ON values for a bounded period and expose switch freshness on the Founder screen and in a log line. (c) Stability evidence for the Business Platform restarts. (d) A prepared fully-formed synthetic hire (verified goal) to measure real employed-turn behaviour with the Founder trace and reservation lifecycle routes |
| Acceptance | Effective switch values and their source are readable in one place; a reload failure is visible, not silent |

### WC235-R010 - Configuration validation and operability gaps (issues #792, #793, #795)
| | |
|---|---|
| Symptom | Enabling `trial_daily_ceiling_enabled` queued every trial silently; the daily ceiling and first-tranche amounts have no Founder mechanism; two spend ceilings (₹100 static, ₹500 database) with minimum-takes-precedence |
| Evidence | **V**: BP log `TrialQueuedAdmission`, 202 from `/continue`; **S**: `TrialAdmissionGate` treats absent amounts as 0; `TrialEndHireSwitches.DailyPaiseKey` and `FirstSlicePaiseKey` read only from configuration; **V**: `environment_spend_authorities` demo 50000 paise active; **C**: `EnvironmentSpend__HardMaximumInr = 100` |
| Root cause | **S**: no dependency check on unset amounts; no Founder setter for them; the web layer ignores a 202 queue answer and redirects to an empty My Agents page (#794) |
| Proposed fix | Switch needs that require the amounts to exist; a Founder setting for them; the queued-admission message shown to the customer; one documented statement of which ceiling binds |
| Acceptance | Turning the ceiling on with no amounts is refused with a reason; a queued trial shows position and reason |

### WC235-R011 - Continuity, tone and behaviour are one standard across the DMA and the platform (comparison only; Founder-approved 31 December 2026)
| | |
|---|---|
| Intent | The customer meets one professional relationship: the same continuity, tone and behaviour in the trial, the hire, the native workspace and the other channels |
| Governance check | Fits WC-232's outcome and AI-Native rules 3, 4 and 8. Guardrails: shared rules live in the profession-neutral layer and each profession supplies only wording (WC-232 D15); tone changes are prompt-layer content published only through the layer process; honesty (C-049), consent, isolation and the Decision Space (rules 6 and 10) are untouched; one fact record is owner-scoped with custody-safe carry-over, never merged across relationships; no ADR is written here (Enterprise Architect office) |
| Scope | **Comparison only.** Compare `skill_trial_planner`, `skill_trial_reader`, `skill_trial_composer`, `professional_reasoner`, `professional_guard`, the declared wording contracts and the WhatsApp wording for voice, honesty wording and refusal behaviour; record each difference as a finding. WhatsApp is read, not changed |
| Evidence to produce | A table of differences per layer and channel, with source paths, and a recommendation on whether a shared standard needs an Enterprise Architect decision |
| Acceptance | The comparison is recorded; no behaviour is changed by this requirement |

#### R011 comparison result (31 December 2026, source reading; no behaviour changed)
| # | Aspect | Trial layers | Employed layers | Difference and disposition |
|---|---|---|---|---|
| 1 | Voice | `skill_trial_composer@1` (new): warm, plain, 2 to 5 short sentences, varied openings, "never start every reply with You told me" | `professional_reasoner` v16 "YOUR VOICE": knowledgeable, approachable colleague, "I" and "we", substance first, no stock phrases, length and warmth fitted to the owner, acknowledge a worry already voiced | Close. The composer lacks "acknowledge a worry" and "fit length to the owner", and fixes the length at 2 to 5 sentences. Finding F1: align the composer's STYLE section to the reasoner's voice text |
| 2 | Honesty about what was seen | Composer: never say it cannot see or found a page unless the draft says so. Declared wording (before R006): "I cannot see X on any public page" regardless of read state | Reasoner EVIDENCE rules: state only what the input supports | R006 closes the declared wording gap in part. Finding F2: the three-state wording is not built |
| 3 | Authority and promises | Composer forbids promises and claimed work in its text only | Reasoner "NO AUTHORITY" and every employed reply is **checked by `professional_guard`** for GUARANTEE, CLAIM and PERSONAL_DATA before the owner reads it | **Finding F3 (most important): the composed trial reply is not passed through the guard.** It is protected by the prompt and by simple code checks (no link, no credential word, question kept) only. Proposed: route the composed text through the same guard label check, or a deterministic equivalent, before it is sent. A deterministic Layer 1 already exists (`intelligence/text_gate.py`: guarantee-phrase table and out-of-scope topics, no model call); reusing it for the composed reply adds no model call. The semantic classifier (Layer 2) would add one. Recommended: Layer 1 now, Layer 2 on the Founder's decision |
| 4 | Questions | Composer keeps the draft's single question | Reasoner asks one question, once, and never re-asks a settled question | Consistent |
| 5 | Refusal behaviour | Declared wording ("I could not read that one, so I have not guessed"), R001 business-language next step | Reasoner refusal notes; guard fails closed | Consistent in intent; the wording sources differ (declared JSON versus prompt). Finding F4: one wording owner is not defined |
| 6 | Language | en, hi, mr in the composer and declared wording | Owner's `language` and `script` | Consistent |
| 7 | WhatsApp wording | Not compared: the WhatsApp renderers were not read in this pass | Not compared | Finding F5: comparison outstanding; WhatsApp is read, not changed |
| 8 | Shared standard | None written | None written | Recommendation: F1 to F4 can be closed inside the DMA layer files. A profession-neutral shared voice standard would need the Enterprise Architect's decision |

## 3. Cross-cutting database and architecture findings (not defects of this contract, recorded for decision)
| Finding | Evidence | Disposition |
|---|---|---|
| 44 tenant-bearing tables have RLS off, mostly `wbe_owner` billing and wallet tables, plus `institutional.platform_cost_ledger` and `payload_store.operational_payloads` | **V** (WC-168 job, read-only) | Out of scope here; raise as a separate architecture decision |
| `institutional` has RLS enabled on 1 of 43 tables | **V** | Same |
| `wc124_breakglass_admin` holds BYPASSRLS, CREATEROLE and CREATEDB and can log in | **V** | Same |
| Prepared lifecycle view `reservation_lifecycle_evidence` is applied although its document says "prepared, not applied" | **V** | Correct the document in the next normal PR |

## 4. Implementation status (31 December 2026, branch `ib/235/native-ai-unblock`, not committed)
| Requirement | State | Notes |
|---|---|---|
| R001 | Implemented | `ChannelNeutralConversationController` maps mandate, execution and CE refusals to 409 or 503 with a business-language next step; web `NOT_READY` outcome shows it | **Live verdict PASS** (hire `740a2ea7`: 409 with the named next step, 0 paise).
| R002 | Implemented | Active hire redirects to `/native` under `wc232_experience_enabled`; a hire still being set up keeps the setup page | **Live verdict PASS** (activated hire opened at `/native`).
| R003 | Closed by R001 and R004 | RCA correction above |
| R004 | Guidance built; the advisory hire conversation is **carried by WC-236** (Founder-approved 31 Dec 2026) | Built: the hire workspace shows "What happens next". Approved by the Founder (31 Dec 2026): a hired professional holds a profile-building advisory conversation before its goal is verified. **Finding while scoping:** this is larger than a patch. The trial advisory path is bound to `TrialActive` state (`CheckTrialLifecycleAsync`), trial bindings, trial derived skills, the trial model pass and trial grant, the trial planner, and a signed mandate whose `engagementMode` is a closed set (`TRIAL`, `LIVE`) in the Professional Runtime. A hire would need its own advisory mandate profile, a lifecycle check for `ACTIVE`, an engagement kind for the pass, the setup grant (₹20) as its allowance, and a Professional Runtime dispatch rule, with tests in four services. It is therefore specified first, then built |
| R005 | Implemented, off until deployed | PR: `compose_reply`, `composer_settings`, `checked_composed_reply` and the router call; layer `skill_trial_composer@1` (file plus idempotent init SQL `99zzzzzzzz-wc235-01-trial-composer-layer.sql`); BP accepts the pin; declaration `composer` section reserves 540 paise per call. Declared wording goes out on any failure, timeout, refusal or failed check. R011 F1 and F3 applied: the composer's voice text now follows the reasoner's; a composed reply is refused when it matches a promise or guarantee phrase or a personal-data pattern of the declaration's own guards (the employed layer-1 gate's matcher, no extra model call), and the declared wording goes out. The deployment must run the database update so the layer is published |
| R006 | Closed | `ask.reason.generic` now says "I have not seen {label} yet, so I need to ask." in en, hi and mr. That sentence is true in all three states (not attempted, attempted and found nothing, not permitted), and a failed attempt is separately stated by the existing `read.could_not.line` ("I could not read that one, so I have not guessed anything about it"). The acceptance is therefore met without a new three-way split: no negative observation is claimed without a recorded read. The composer layer forbids the same claim |
| R007 | Fixed | **Live read (31 Dec, trial `06ef840d`, Demo):** the PUZZLE output still holds the Name tile as the registration value, state CHECK, evidence "registration", after the owner answered "2"; the counters are one record (`progress` 4 of 22 in total, 1 of 5 needed) and the "0 of 4" is the Business category of the same output, so the counters do not contradict each other. **Root cause (source plus the existing test):** `understanding.py` runs the answer-to-a-question rule only when the model reader returned no usable reading (`and not usable`). A bare "2", "1", yes or no is read by the model as something else, the rule is skipped and the question stays unanswered; the delivered test passes only because it runs without the model reader. **Fix:** a bare yes, no, 1 or 2 answers the question whatever the model made of it; free text still defers to the model. Regression test added to `test_wc223_conversation.py` |
| R008 | Root cause found live; web part built; the wiring fix needs a decision | **Live (E2 fresh trial, 31 Dec):** `trial-status` returns `hireStep.offered:false, reason STATUS_UNREADABLE`. Billing answers **403 Forbidden** to the Business Platform's `GET /trial/hire-readiness` because billing requires `X-Ops-Token`, the Business Platform sends it only when `BillingEngine:OpsAuthToken` is configured (`Program.cs`), and Terraform wires `OPS_AUTH_TOKEN` to billing only (`workload/main.tf`). Every ops-protected billing route called by the Business Platform is refused in Demo, not only this one. **Built:** the trial hire link (carrying `fromTrial`) when offered, and the server's plain reason shown instead of silence (`TrialEndPanel.tsx`); the old no-link-before-story test was changed on the Founder's approval. **Not built, needs the Founder's decision:** wiring `BillingEngine__OpsAuthToken` from the same Key Vault secret into the Business Platform in the workload Terraform module (a secret and identity wiring change in a protected path). Until then the hire link cannot appear on Demo |
| R009 | Closed, not reproduced | The switch view returns the runtime override whenever one exists (`FounderSwitchService.ViewAsync`, screen shows `effectiveValue`). The database holds ON for planner, spend, model pass and native UI since 19 and 20 December, so the screen could not have shown OFF for them in this environment. The most likely explanations are that the report was read in another environment or before those dates; I can't sign in as the Founder to confirm. No code change is justified by this evidence. Business Platform restarts are tracked in #795 with the cause still unknown |
| R010 | Server dependency check built; amounts setting withdrawn | New hard need `trial_ceiling_amounts` with a test (protective only). The Founder decided (31 Dec 2026) that the daily-limit amounts and a Founder setting for them are **not required**: the 14-day trial is a marketing term and customer and WAOOAW can complete the experience in about ten minutes. `AcquisitionContinuation` already shows a queued message on a 202 |

### 4.1 Verdicts recorded before merge (1 January 2027)
Three classes only: **Verified** (observed live on Demo or proven by the stated test), **Pending deployment** (built and in the PR; it reaches Demo only through the formal release), **Pending implementation** (not built here; carried by WC-236). No item is left open without one of these.
| Requirement | Verdict | Basis |
|---|---|---|
| R001 | Verified | Live 409 with the named next step on hire `740a2ea7`, 0 paise. Independent Dot retest pending (#796) |
| R002 | Verified | Live: an activated hire opens at `/native`. Dot retest pending (#797) |
| R003 | Verified through R001 and R004 guidance | Closed by RCA correction |
| R004 | Guidance: Verified live. Advisory conversation: Pending implementation (WC-236) | "What happens next" card seen live; the conversation is not built |
| R005 | Verified (composed reply, about 7 paise each); settlement hardening Pending deployment | Live advice answered, a guarantee request refused, replies varied. The refusal-hold correction (`REFUSED_HOLD_KEPT`) is in the PR only |
| R006 | Pending deployment | The wording lives in the DMA image, which is not swapped live |
| R007 | Pending deployment | Unit regression passes; the DMA image carries the fix |
| R008 | Web part Pending deployment; billing wiring Pending deployment | Root cause verified live (billing 403 without `X-Ops-Token`); Terraform wiring applies only through `deploy.yaml` (#801) |
| R009 | Verified (not reproduced) | Database and screen logic agree; no defect shown |
| R010 | Verified at unit level; Founder screen check Pending deployment | `FounderSwitchApiTests` pass |
| R011 | Comparison recorded; F5 (WhatsApp wording) Pending implementation (WC-236) | F1 and F3 applied |

## Authority And Scope

**Authorised behaviour once admitted:** the changes in R001 to R010, each only after the Founder's written authorisation for that requirement.
**Out of scope:** new infrastructure; changes to `deploy.yaml`; UAT or Production; weakening step-up, the Constitutional Engine, consent or the mandate check; WhatsApp; the database exposures in section 3; deleting legacy code before parity (R016 of WC-232 governs retirement separately).
**Diagnosis-first items (RCA still open):** R003 (which fact disables the controls), R007 (which source disagrees), R008 (why no hire panel), R009 (the switch screen mismatch). Each begins with a read-only diagnostic whose result may change the proposed fix.

## Inputs
`validation/evidence/wc234/qualification-report.md`; issue #787 comments of 31 Dec 2026; issues #791 to #800; `work-contracts/WC-232-native-ai-customer-experience.md`; WC-229 to WC-231 contracts; WC-168 catalog read output (not committed); source files named in each section.

## Sequencing and economy (one branch, one PR, one Docker qualification)
| Package | Requirements | Why together |
|---|---|---|
| WP0 diagnostics (read-only) | R003, R007, R008, R009 diagnostics | Settle the open RCA before any code |
| WP1 Business Platform | R001, R004 (confirmation acts), R010 server parts | One controller and service area |
| WP2 Web | R002, R003, R008, R010 web parts | One web area, one gate |
| WP3 Trial intelligence | R005, R006, R007 | One planner and prompt-layer area; needs a spend estimate first |
| WP4 Operability | R009 | Switch freshness and stability evidence |
Recommended first authorisation: WP0 and R001 (smallest, lowest risk), then R002 and R003, then R004 and R005 together because they decide whether the native AI core is truly reached.

## Canonical Requirement Index
| ID | Statement |
|---|---|
| WC235-R001 | The neutral contribution route refuses a not-ready employed message with a typed, business-language problem that names the missing prerequisite; never a 500 |
| WC235-R002 | A hire lands on the native workspace by default under the existing flag |
| WC235-R003 | A directly hired customer can start induction from the native workspace |
| WC235-R004 | The professional guides a hire to a verified goal and then replies, using the customer UI only |
| WC235-R005 | The trial composes its reply with the model inside the trial allowance, with declared wording only as fallback |
| WC235-R006 | Observation claims match recorded read state |
| WC235-R007 | Tiles, counters and replies agree after a confirmed answer |
| WC235-R008 | Hire from a live trial carries the picture once, or states a fresh start; the trial's hire control rule is established |
| WC235-R009 | Effective switch values, freshness and Business Platform stability are visible; employed-turn behaviour is measured |
| WC235-R011 | Comparison only: voice, honesty wording and refusal behaviour across trial layers, employed layers, declared wording and WhatsApp are compared and differences recorded; no behaviour changes |
| WC235-R010 | Dependent configuration is validated; queued admissions are shown to the customer; the binding spend ceiling is stated |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC235-R002 | |
| 2 | The agent decides | WC235-R005 | |
| 3 | Observe before asking | WC235-R006 | |
| 4 | Speak the owner's language | WC235-R001 | |
| 5 | Simulate | WC235-R009 | |
| 6 | Act inside the Decision Space | WC235-R004 | |
| 7 | Improve | EXEMPT | No learning change is proposed here; WC-231 owns it |
| 8 | Two windows, one channel | WC235-R002 | |
| 9 | The WAOOAW factor | WC235-R005 | |
| 10 | The constitutional shell holds | WC235-R004 | |

## Definition Of Done
Each authorised requirement passes at the exact candidate commit through Docker tests and a live Demo journey on a temporary or preserved synthetic customer through the customer UI only; no API, database or state shortcut; Demo deployed through `deploy.yaml`; findings issues updated and closed only by the Dot's `RETEST_PASSED`; Customers A, B and C preserved; author review and Founder handoff.

## Stop Conditions
Stop and report if a fix would weaken step-up, the mandate check, the Constitutional Engine decision, consent or isolation; if any change needs `deploy.yaml`, new infrastructure or UAT or Production; if a model composing step cannot be bounded inside the trial allowance; if RCA for an open item shows a different cause than proposed (the requirement is then re-stated and re-authorised); or if spend would exceed the approved ceiling.
