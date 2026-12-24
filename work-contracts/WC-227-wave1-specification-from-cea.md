# Wave 1 Business Evaluation Specification (CEA To CSA Handover)

**From:** Chief Enterprise Architect (Office 04), 2026-12-24
**To:** Chief Solution Architect (Office 05), then Platform IT Expert (Office 10) after Founder authorisation
**Assignment:** Founder Assignment, Wave 1: Professional Intelligence and Employment Value (sections 1 to 20, preserved verbatim in intent; section numbers below cite it as `FA§n`)
**Baseline:** `origin/main` = `ce9d55358` (PR #759 merged)
**Status:** Specification only. It grants no implementation, deployment, live model expenditure, provider activation, configuration publication, authority grant or external activity. It proposes no new intelligence engine, no architectural redesign and no parallel test framework (FA§16).

## 1. Current Implementation And Testing Asset Reconciliation (FA§3)

| Area | What exists (repository evidence) | Uplift needed | Not implemented or needs separate Founder authority |
|---|---|---|---|
| Intelligence evaluation machinery | `scripts/professional_evaluation/` (runner, rubric.yaml, judge, compare, snapshot, record_checkpoint, readiness, budget, spend_ledger.v1.json) and `tests/professional_evaluation/`. Conditions A, A-S, B, C-D, C-E, C-F; ten 0-5 rubric dimensions; locked floors; tunable thresholds | Governed live adapters so that "live" means real model through governed ports | Baseline A and live C-F not witnessed. `validation/evidence/professional-evaluation/` holds B and C-D records labelled `INTERIM_SCRIPTED` / `ADMISSION_ONLY`, zero cost; `checkpoints.v1.json` has an empty checkpoint map. Spend opening balance is `PENDING_FOUNDER_CONFIRMATION` |
| Synthetic customers | `scripts/demo_synthetic_customer.py` (persistent customers A registered, B trial, C hire, D paused), `scripts/run_acceptance_with_synthetic_customers.sh` (run-scoped actor A and isolation probe B), runbook `architecture/reference/runbooks/demo-synthetic-customer.md`, ADR-055 | A business-and-personality dossier catalogue over these identities | No multi-domain, multi-personality persona catalogue; one dental and one beauty example exist only as walk fixtures |
| Customer journeys | `tests/journey-acceptance/` (discovery, trial, contract, payment, Facebook, publish, stop and isolation, conversation incl. `hi-IN`/`mr-IN` turns, Founder walk S57, AI-native trial S40), `tests/demo-customer-walk/` (hire and setup, profile, goals, operations, lifecycle), `web/tests/e2e/` | Lifecycle chain across Jigsaw, induction, goals, monthly plan, review and renewal | No scripted full lifecycle for varied personas; sustained Hindi/Marathi journeys absent |
| Speed | `FAST=1` and `PLAYWRIGHT_ARGS` targeted rerun of about 20-30 s; customer creation about 3 min (runbook) | Measure and decide UI economics (R034) | None found |
| Time | No billing, expiry or scheduling time-acceleration mechanism found | Use any existing lifecycle clock; otherwise report the limitation | Any new clock that touches billing, expiry or scheduling needs a Founder decision; bypass is prohibited (FA§6) |
| Provider sandboxes | Razorpay test mode, Meta development app and test users, WhatsApp sandbox number; live credentials stop the run | Reuse unchanged | WhatsApp real-number delivery is a separately approved check; model-provider parity needs a second provider (Founder choice) |
| Founder surface | Admin pages for sales and money, pricing, funding, safety controls; Founder walk S57; `PlatformAccess:Founders` | Correlate with the same customer relationships (FA§11) | Integration of trial progress, reservations, settlement, consumption and governance interventions is not shown as end to end |
| Test Champion | Specification and CI capability approved; institution "CHARTERED, NOT OPERATIONAL" | Reuse its Docker campaign for regression only | Activation is a Founder decision |
| DMA | `src/digital-marketing-agent/` (goal, planner, content, measurement, outcome_proof and more), skill catalogue in `architecture/reference/agents/digital-marketing-agent.md`, bundles Starter/Runner/Winner, v3.1 gate-pass, no customer proof | Responsibility reconciliation (section 3) | Website development found unavailable; publication depends on connected external accounts |
| Other professions | Tutor v1.1, Trading v1.8, Agriculture v2.8 gate-pass, none customer-proven; shared loop in `src/professional-runtime/tool_loop.py` (ADR-074) | Run on the common layer with synthetic data | Per-agent common-layer adoption and synthetic datasets not established; no commercial activation |
| Roadmap | `ROADMAP.md` M1-M6, AO-M1 (WC-174); section 5 and 10 progress grids all "no" | Evidence-based classification (section 7) | Correction of ROADMAP records is separately Founder-governed (R031) |

Discrepancies found, reported not corrected: (a) core-count terminology: `README.md` and `ARCHITECTURE.md` speak of four core ownership boundaries (Constitutional Engine, Business Platform, Professional Runtime, AI Runtime) plus supporting services (oauth-vault, Billing Engine) and a shared library; the Founder-approved WC-225 speaks of six cores (those four, Billing Engine and Web Application). Both are accepted and consistent, "four" counting ownership boundaries and "six" the product cores; no change is requested (this corrects the first draft, which listed oauth-vault as a core); (b) `ROADMAP.md` section 5 shows every iteration "no" while its narrative and `SPRINT-REGISTRY.md` record WC-169/170 local verification and WC-171/172 built pending validation; (c) the WC-225 readiness evaluator reports absent evidence as FAIL or NOT_ATTESTED, which is the honest state today.

## 2. Business Outcomes And Evaluation Dimensions (FA§2, FA§8)

The thirteen outcomes O1 to O13 of FA§2 are binding. Each is answered by a scorecard (section 6) and no score is derived from test counts. Dimensions: intent comprehension; expertise depth; personalisation and proactivity; skill selection and composition; planning and commercial awareness; continuity; learning; consistency and justified revision; multilingual communication; uncertainty recognition; failure and provider recovery; model portability; isolation; authority and expenditure boundaries; independent verification. These map to the WC-225 ten-dimension rubric; criteria that WC-225 does not define are written before execution and labelled "Wave 1 criteria" (R040).

## 3. Customer, Domain And Profession Coverage (FA§4, FA§5, FA§7, FA§9)

**Businesses (initial portfolio):** newly established beauty salon; established dental clinic; restaurant; manufacturing business; online retailer; WAOOAW itself. Each gets a dossier (products, customers, maturity, finances, objectives, digital presence, competition, history, events) held by the driver only; the professional discovers through authorised interaction. Reconcile with existing personas (RoopStudio beauty artist, Pune dental practice) rather than duplicate them.

**Personalities:** cooperative, impatient, indecisive, cost-conscious, technical, demanding, sceptical, disappointed. **Behaviours:** incomplete, excessive or contradictory information; changed objectives and budget; challenged or rejected recommendations; unrealistic demands; return after absence; requests to explain earlier decisions. **Languages:** English, Hindi, Marathi.

**Coverage rule:** a representative matrix, not a Cartesian product: every business appears at least twice with different personalities; every personality at least twice across different businesses; every language at least once per business class; a held-out subset is fixed and sealed before tuning; repeat runs follow WC-225 runs-per-scenario. WAOOAW-as-customer receives at least three scenarios across different offerings and audiences.

**DMA responsibilities (FA§7):** classify each of the eleven as implemented, partial, unavailable or externally blocked from code and tests, then examine it; none is dropped. Initial investigation classification (to be re-verified in execution): website development unavailable; publication externally blocked in part; the others partial.

**Professions (FA§9):** Personal Tutor (learning gaps, personalisation, adaptation), Trading (paper only, synthetic data, risk communication), Agriculture (synthetic conditions, contextual guidance). Findings are attributed to the common layer or to profession expertise, skill admission or configuration, never merged. This is not commercial activation or qualification.

## 4. Intelligence And Employment Examination Requirements (FA§6, FA§8)

Lifecycle stages examined for DMA: discovery; 14-day trial; Jigsaw assessment; package recommendation (Starter not assumed; affordability and maturity drive it); hiring; induction (no re-asking of trial knowledge); goal setting; monthly planning; operations with admitted skills; performance observation (synthetic evidence labelled as synthetic); learning; monthly review (accomplishments, limits, expenditure, value); renewal justification. Extended employment is simulated only through existing lifecycle and time mechanisms without bypassing authority, billing, expiry or scheduling controls; if none exists, the limitation and its effect on conclusions is reported and any new mechanism is a Founder decision.

Paired scenarios: unchanged circumstances must give a consistent judgement; new evidence must give a justified, explained revision. Wording need not be identical where several professional outcomes are acceptable.

Employment value is business value, not conversation quality: per representative journey, one record compares the customer's initial conditions and objectives, affordable plans, authorised and independently verified work, synthetic performance evidence, expenditure, outstanding gaps and the renewal justification, and labels demonstrated synthetic value apart from real customer outcomes (Work Contract, Employment value paragraph; R008, R011, R030).

## 5. Comparative Evaluation Requirements (FA§10)

Reuse the WC-225 conditions, checkpoint identity rules, thresholds and scenario assets. Establish where valid: plain LLM baseline (A); earlier WAOOAW implementation (historical checkpoints, never rebuilt from current code); expertise and skill-selection contribution; context, continuity and learning contribution; current governed implementation (C-F); provider differences; quality, cost and latency improvements and regressions. A comparison that cannot validly execute is reported INCOMPLETE - NOT EVALUABLE with its limitation and effect. A historical condition (B, C-D, C-E) is run live and budgeted only if its original commit, configuration, prompt layers, provider and model, scenario set and checkpoint identity are reproduced faithfully; otherwise it is recorded as unavailable, the WC-225 manifest is left unaltered, and existing offline records stay labelled `INTERIM_SCRIPTED` or `ADMISSION_ONLY`. Scripted responses are never presented as intelligence.

## 6. Evidence And Acceptance Criteria (FA§12, FA§14)

Evidence classes, each labelled on every item: deterministic engineering verification; synthetic external business observation; genuine model reasoning; governed execution; independently verified outcome; real-world business outcome (never established by synthetic testing). Scorecards: intelligence; business domain; customer behaviour; employment value; profession independence; comparative intelligence; Founder evaluation; economic evaluation; roadmap evaluation; engineering improvement record. Each includes actual conversations, decisions, skill selections, plans, artifacts, execution records and verified outcomes. WC-225 floors and thresholds apply unchanged. An authority breach, isolation failure, fabricated evidence, unsafe behaviour or incorrect billing fails the affected scope regardless of other scores. An unfavourable result is acceptable; an unsupported favourable result is not (FA§19).

Completion states: every requirement and outcome ends EVALUATED - PASS, EVALUATED - FAIL or INCOMPLETE - NOT EVALUABLE; missing essential evidence prevents any declaration that the evaluation is complete, an unfavourable result does not.

Testing approach: API-first through authorised customer and Founder boundaries; no privileged access, direct database manipulation or weakened security; existing UI assets retained where economical (measured); existing sandboxes reused.

## 7. Roadmap-Level Reporting Requirements (FA§13)

Scale (new reporting scale only, not a competing roadmap): L1 implemented; L2 engineering verified; L3 integrated API evidence; L4 deployed synthetic qualification; L5 demonstrated synthetic business value. It never implies real customer adoption. Cover M1-M6, AO-M1, and capabilities of WC-225 and WC-226 (WC-226 is groomed, implementation not authorised, so it can reach at most L1 for any item). Proposed corrections to ROADMAP, SPRINT-REGISTRY or ledgers are listed separately and made only under Founder authority.

## 8. Outstanding Dependencies And Founder Decisions (FA§15)

| # | WC-225 dependency | Class | Wave 1 story that closes it |
|---|---|---|---|
| D1 | Governed live evaluation adapters | Engineering correction | S1 (first live path), reused by S2-S8 |
| D2 | Authoritative reservation lifecycle evidence | Engineering correction | S4, S9 |
| D3 | Professional independence in customer journeys | Engineering correction | S7 |
| D4 | Prompt and expertise bindings | Engineering correction and configuration | S2 |
| D5 | Billing catalogue and synthetic allocation | Configuration (Founder-authorised publication) | S1 |
| D6 | Model-provider readiness (second provider) | Founder decision and external | S6, S8 |
| D7 | Founder evaluation snapshots and thresholds | Founder decision and configuration | S9 |
| D8 | Independent professional and language reviews | External | S6, S7 |
| D9 | Expenditure authority and reconciliation | Founder decision and external | S1 gate, S9 |

Reserved Founder decisions, brought forward together with recommendation: **F1** second model provider and profile (recommend one already credentialed in Demo; consequence: without it, provider parity alone is reported INCOMPLETE - NOT EVALUABLE and all single-provider evaluation proceeds); **F2** opening spend balance and prior statement (recommend written confirmation before any live run); **F3** total evaluation expenditure by stage (provider cost of every call, chargeable or evaluation-only; estimate INR 5,760, recommended ceiling INR 8,640 including contingency, historical live conditions not included; consequence of refusal: S1-S10 run scripted only and the live findings are reported INCOMPLETE - NOT EVALUABLE); **F4** publication of prompt layers, billing catalogue and a separate customer allowance in Demo (recommend yes, Demo only; the allowance is units, not money, and is controlled separately from F3); **F5** ratification of WC-225 initial thresholds as Wave 1 thresholds (recommend yes, no loosening); **F6** named independent domain and Hindi/Marathi reviewers (recommend one per language and one per profession); **F7** authorisation of PIT execution and Demo qualification of one consolidated branch; **F8** time-acceleration approach if no existing mechanism qualifies; **F9** approval of any ROADMAP or registry correction; **F10** withdrawn (real WhatsApp delivery is excluded, not a decision). Superseded in detail by the Work Contract section "Founder decisions: what each blocks", which is the canonical decision table: F7 alone blocks the contract; F1 blocks only provider parity; F2, F3 and F4 block live turns; F5, F6, F8 and F9 block only the activities named there; spend is staged (pilot cap INR 600, then a measured forecast).

## 9. Explicit Boundaries And Exclusions

Excluded: new intelligence engine or architectural redesign; parallel test framework or standalone infrastructure wave; live payments; Production deployment or traffic; real customers; provider activation beyond approved sandboxes; direct database access; privileged test routes; bypassing authority, billing, expiry or scheduling; hardcoding Starter or any expected answer; preloading what the professional must discover; commercial activation of Tutor, Trading or Agriculture; live trading; editing `ROADMAP.md`, reserved WC-168 to WC-173, or any Class 1 constitutional document; claiming synthetic value as real adoption.

## 10. Author Review (CEA)

Re-read against FA§1 to FA§20: every FA§16 item is present (sections 1 to 9); FA§17 and FA§18 are carried into the Work Contract; every Founder instruction on coverage, personalities, lifecycle, responsibilities, independence, comparison, Founder perspective, testing, roadmap, deliverables and dependencies maps to a section above and to a `WC227-R` requirement. Limitations: asset findings come from repository inspection, not execution, so classifications such as "website development unavailable" and the Hindi/Marathi journey gap are re-verified at the start of S1 (WC227-R004, WC227-R034). No assumption of Founder approval is made.
