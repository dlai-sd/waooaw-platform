# Demo configuration the testing depends on (qualified 31 December 2026)

One list of every setting that decides whether a complete customer journey can run on Demo, where it lives, what it shows today, and what is required.
**The "Current value" columns in the tables below are the 31 December 2026 readings. The values read on 1 January 2027 (release `6ab34aff2`) are in the last section, "Effective Demo values read on 1 January 2027", and govern wherever the two differ.**
**Required** settings must hold before the Dot starts the journey named. **Optional** capabilities are not needed for the first independent assessments.
The Founder works through the Founder session below in one sitting; after it, the Dot and PIE need no further configuration decisions. A blocker is
classified as **configuration** (a setting or approval the Founder holds) or **product defect** (the product misbehaves with correct settings).

## How a change is made (the existing mechanisms)

| Kind | Mechanism | Who |
|---|---|---|
| Live Founder switches | Founder screen `Switches` (`/founder/switches`), effective within about 15 seconds (the runtimes poll every 15 s) | Founder |
| Approvals, grants, budgets, providers | The Founder's `Professionals`, `Pricing` and `Providers` screens under `/admin` | Founder |
| Static Demo settings | `infrastructure/platform-settings/demo.json`, changed by a pull request that quotes the Founder's written authorisation, then deployed through `deploy.yaml` | PIE prepares, Founder merges and dispatches |

## Founder session (one sitting, in this order)

| # | Screen | Exact label to find | Current value | Required value | Business purpose | Class |
|---|---|---|---|---|---|---|
| 1 | `/admin/professionals` | Digital Marketing Agent, version 1.0.0 | **Not effective (verified):** both the trial and the hire of a new customer fail with "Professional is not currently available" (409). Cause in code: a Founder approval counts only while it is Approved **and** its stored content digest equals the current disclosure's | Approved for the current disclosure (re-approve if the screen shows it changed) | Without it no new customer can start a trial or hire. Customers who already hold an admission (Customer B) are unaffected | **Required, blocks every journey** |
| 2 | `/admin/pricing/grants` ("Trial and setup grants") | The DMA 1.0.0 trial grant and setup grant | Not read. Seeded values: trial ₹50 for 7 days per customer; setup ₹20 for 30 days per relationship | Both present and enabled, amounts no higher than the seeded ones | These are the platform's own per-customer model-spend caps for the trial and for hire setup | **Required** |
| 3 | `/admin/pricing/budgets` | The trial daily spend ceiling and first tranche | Not read | A small ceiling, no more than ₹100 per India day, with a first tranche that covers at least one trial grant | Bounds total trial model spend per day, including the Dot's starts | **Required** |
| 4 | `/admin/providers` (Models) | The Google provider and the model `gemini-flash-lite-latest` | Not read | Provider active and the model enabled for Demo | Every model turn needs it; otherwise professional answers fail | **Required** |
| 5 | `/founder/switches` | `ai_native_trial_ui`, "The AI Native trial: the puzzle conversation page and its output events" | **off** (verified) | on | The intelligent trial conversation page the Dot evaluates | Required for profiling |
| 6 | same | `trial_planner_enabled`, "The AI Native trial planner…" (turn on after 5) | **off** (verified) | on | Chooses each trial turn | Required for profiling |
| 7 | same | `trial_spend_enabled`, "The planner may spend its trial grant by reservation" | **off** (verified) | on | Lets the planner use its trial grant, never above the cap | Required for profiling |
| 8 | same | `trial_model_pass_enabled`, "The trial planner may think with the model…" (turn on after 6 and 7) | **off** (verified) | on | The model turn inside the trial's own allowance | Required for profiling |
| 9 | same | `dma_conversation_layer_enabled`, "Skills can answer in the owner conversation" | Not read (deployed default off) | on | The hired professional answers in conversation | Required for induction and professional intelligence |
| 10 | same | `dma_professional_loop_enabled`, "The professional reasons turn by turn in the owner conversation…" (turn on after 9) | Not read (deployed default off) | on | The common intelligence loop, inside one reserved allowance per turn | Required for professional intelligence |
| 11 | same | `trial_daily_ceiling_enabled`, "A daily limit on new trial starts in India time…" | Not read | on | Bounds new trials | Required |
| 12 | same | `trial_admission_paused`, "Pause new trial starts…" | Not read | **off** (not paused) | Trials must be able to start | Required |
| 13 | same | `trial_observation_enabled`, "The planner may read public pages behind the owner's notice…" | **on** (verified) | on (no change) | Profiling reads public pages behind the owner's notice | Keep |
| 14 | same | `trial_end_hire_enabled`, "The end of a trial: days left, the story, the hire…" | **on** (verified) | on (no change) | Trial-to-hire conversion | Keep |
| 15 | same | `employment_protocol_enabled`, `real_work_publish_guard_enabled` | on (deployed); guard not read | on | Safety gates | Keep |
| 16 | same | `trial_funnel_events_enabled`, `trial_founder_board_enabled` | Not read; the Trial economics board shows "switched off" | funnel on; board on only if you want to see trial cost | Visibility only | Optional |

**Keep OFF, nothing external may happen (all verified off in deployment):** `dma_publication_enabled`, `dma_scheduler_enabled`, `dma_instagram_publish_enabled`, the Google Business, booking, ads, email and WhatsApp messaging executors, `dma_media_images_enabled`, `dma_inbox_enabled`. Payments are **simulated** in Demo (`payment_confirmation_mode = SIMULATED`), so no money moves and no payment window opens.

## Static Demo settings (PIE prepares after the Founder's written authorisation)

| Setting in `demo.json` | Current | Required | Purpose | Class |
|---|---|---|---|---|
| `dma_context_read_enabled` | absent (off) | true | The professional can read what the platform knows about the business, and the context snapshot is built only when this and the professional loop are both on. Without it the professional cannot carry the owner's facts between turns (the induction-continuity criterion W1) | **Required for professional intelligence and induction**; not needed for trial or hire themselves |
| `offering_usage_estimate_enabled` (and `dma_credit_estimate_enabled`) | false | leave false for now | Shows a credit estimate before a skill runs | Optional |
| `employed_adapter_gateway_enabled`, `employed_adapters` | false, empty | leave | Skill execution in an employed turn | Optional |
| `dma_policy_checks_enabled` | off | leave | Checks proposals before publishing; publication stays off | Not needed |
| `trial_*` static flags | false | leave | The live Founder switches govern them | No change |

## Findings that are not configuration

- **Runtime switch polling is reliable on the current release.** The runtimes poll every 15 seconds and keep the last good answer on a failed poll. On the live professional-runtime revision the failures are isolated single polls (4 in 14 hours, each recovered at the next poll); the larger bursts are restarts during deployments. After a restart a switch reads as its deployed default (off) until the first successful poll, a few seconds. This does not stop Founder configuration being consumed.
- **Direct-hire "completing" symptom:** the checkout is simulated, so no payment window opens; the failure after it is the missing approval in row 1, not a product defect.
- **Observation for future consideration:** there is no readable record of model spend, including background calls, outside the Founder's screens and the provider.

## Expenditure boundary for the qualification exercise

Per call at most 8,192 tokens in and 2,048 out, about ₹0.65. Conservative bound per visible turn: 4 calls × 2 retries × ₹0.65 = about ₹5.20. The exercise is therefore cut to **4 visible turns, about ₹21**, inside the approved ₹30, with a stop after each step. The platform's own trial grant (₹50) is higher than the exercise ceiling, so the exercise stops by turn count, not by grant.

## Effective Demo values read on 1 January 2027 (release `6ab34aff2`; catalog job and app configuration, issue #806 report 2)

| Setting | Effective value | Source |
|---|---|---|
| `ai_native_trial_ui`, `trial_planner_enabled`, `trial_spend_enabled`, `trial_model_pass_enabled`, `trial_observation_enabled`, `trial_end_hire_enabled`, `dma_conversation_layer_enabled`, `dma_professional_loop_enabled`, `real_work_publish_guard_enabled` | true | Founder override (the static environment of Professional Runtime still says false for the model pass and spend: superseded) |
| `trial_daily_ceiling_enabled` | false | Founder override (31 Dec 10:41); it gates new trial starts only |
| DMA 1.0.0 approval | APPROVED, digest `sha256:d3787ed27e0a...` | approval table |
| Payment confirmation | SIMULATED | Billing environment |
| Synthetic protection | on; 211 labelled tenants, 4 active registrations, 0 active sandbox recipients (all external delivery suppressed) | environment and registry |
| WhatsApp | dispatch enabled under a Founder capability window until 8 Jan (200 messages, Rs 500, bound recipients); **not used by CQ-1** | Business Platform environment |
| Purchase readiness, wallet reconciliation, model-policy enforcement, converted-trial purge, turn-order grace | not enabled (defaults: off, off, observe, off, 120 s) | no setting, no override |

**Open decision:** purchase readiness and reconciliation have no Demo setting. Adding one means extending the closed `feature_settings` contract (`feature-settings.tf`, `scripts/goal006_deployment_inputs.py`, `validation/engineering-validation.yaml`, `demo.json`), which is the protected boundary. Recommended: register purchase readiness as a Founder switch (Business Platform code only), and treat reconciliation as a feature setting under a boundary exception.
