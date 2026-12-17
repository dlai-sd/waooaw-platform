# AI-Native Trial Build Pack 8: Founder Surface, Enforcement Gates, Scorecard And Evaluation

**DRAFT FOR FOUNDER APPROVAL - NOT APPROVED.** Documentation only. No implementation is authorized.

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/ai-native-trial-founder-surface-and-enforcement-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05, INST-005), 2026-12-17 |
| Work Contract | `work-contracts/WC-220-ai-native-trial.md` (story 0, requirement WC220-R004) |
| Reader | Platform IT Expert (INST-010), after Founder approval; the process-control pull request is reviewed and merged by the Founder (FR-12, I3) |
| Index | [ai-native-trial-implementation-start-here.md](ai-native-trial-implementation-start-here.md) |
| Stories served | 0B (gates, scorecard, linter), 6 (golden journeys, calibration, acceptance) |

## 2. Purpose

Design, **as specification only**, the enforcement that makes the AI-native baseline bind every later build: the **fitness manifest**
(R044), the **AI-native ratchet** pull request gate and its inputs (R042), the **register of delivered capabilities** (R045), the
**scorecard** and its proxy definition (R037), the **Work Contract conformance section and validator check** (R041), the
**pull request conformance line bound to the head** (R043) and the **loading of the standard** by the institution (R046), plus the
**golden journeys, calibration and synthetic-customer acceptance** (R038 to R040). It lists **exactly which digest-bound
process-control files** the Platform IT Expert will touch, to be done in a **separate process-control pull request that the Founder
merges** (I3). No process-control file is edited by this document.

## 3. Requirements Traced

| ID | Satisfied in |
|---|---|
| WC220-R037 (scorecard) | 6.4 |
| WC220-R041 (template section and validator) | 6.5 |
| WC220-R042 (ratchet gate) | 6.2 |
| WC220-R043 (PR conformance line bound to head) | 6.6 |
| WC220-R044 (fitness manifest) | 6.1 |
| WC220-R045 (capability register) | 6.3 |
| WC220-R046 (institution loads the standard; new required control) | 6.7 |
| WC220-R038, R039, R040 (golden journeys, calibration, acceptance) | 6.8 |

## 4. What Exists Today (verified 2026-12-17)

| Item | Where | Behaviour that matters |
|---|---|---|
| Process-control manifest | `validation/process-control.yaml` (schema `waooaw.process-control/v2`, revision 19): `source_digests` over 19 files and eight `required_controls` (`process_baseline`, `requirement_intake`, `story_commentary`, `docker_execution`, `exact_head_handoff`, `resource_governance`, `validation_speed`, `state_currency`) | The manifest the new control is added to |
| Verifier and refresh | `scripts/verify_process_control.py` (`--refresh` bumps the revision), `scripts/run_platform_state_refresh.sh`, `tests/pipeline/test_process_control_verifier.py` | The procedure of I3 |
| Digest-bound files relevant here | `work-contracts/IMPLEMENTATION-WORK-CONTRACT-TEMPLATE.md`, `scripts/validate_requirement_ledger.py`, `scripts/prepare_pr_body.py`, `.github/copilot-instructions.md`, **`.github/agent-context/office-platform-it-expert.md`**, **`.githooks/pre-push`**, `tests/pipeline/test_pre_push_binding_hook.py`, `standards/AI-RESOURCE-GOVERNANCE.md`, `standards/CI-VALIDATION-SPEED-POLICY.md` | The three in bold are **not named in the contract's FR-12 list**; see the correction in the index |
| Ledger validator | `scripts/validate_requirement_ledger.py` (checks schema, fields, ids, digest, row results) | Gains one check |
| PR template and preparation | `.github/pull_request_template.md` (sections Summary, Required Traceability, Author Review, Specification Compliance, and others); `scripts/prepare_pr_body.py` (head binding, runtime evidence, prechecks, expected labels) | The conformance line joins the head-bound evidence |
| Engineering map | `architecture/reference/ENGINEERING-MAP.md`, `scripts/run_engineering_map.sh --write | --check | --find`, `scripts/build_engineering_map.py` | Regenerated after a capability is added |
| Existing enforcing tests | `tests/professional-runtime/test_wc212_tool_loop.py` (step limit, undeclared tool, kill switch, emergency stop, credential argument, untrusted content, prose rule); `tests/professional-runtime/test_wc212_credit.py`; `test_wc212_observation.py`; `test_wc212_conversation_layer.py`; `tests/contract/test_wc174_modes_and_boundaries.py` (generic-platform boundary; the experience block is locked to five additive fields); `tests/business-platform.Tests` `AlertPolicyTests` | The fitness manifest points at these |
| Declared-tool data | `src/digital-marketing-agent/contracts/tool-declarations.v1.json`; `src/professional-runtime/tool_catalogue.py` | The ratchet and proxy read these |
| Replay and acceptance | `tests/fixtures/dma-mesh/` (hand-authored `skill-*.json` replays of `waooaw.dma-skill-replay/v1`, plus scenarios and walkthroughs; read through `scripts/extract_dma_mesh_fixtures.py` `load_scenario`/`load_walkthrough`); `tests/journey-acceptance/` (`run.ts`, `specs/s*.spec.ts`, `lib/step.ts` writes `results.jsonl`, `lib/razorpay.ts`, `lib/plan.ts`); `architecture/reference/acceptance/customer-journey-acceptance-architecture.md` | The golden journeys and the synthetic customer |
| Founder surfaces | pack 7 section 4 | Where the scorecard is linked |

## 5. What Is New

| # | Item | Story |
|---|---|---|
| N1 | `architecture/reference/ai-native/` data directory: `fitness-manifest.v1.yaml`, `capability-register.v1.yaml`, `coverage-baseline.v1.json`, `exemptions.v1.yaml`, `scorecard.v1.jsonl` | 0B |
| N2 | The ratchet runner (Docker) and its CI job | 0B |
| N3 | Validator check and template section; PR line | 0B (process-control pull request) |
| N4 | Scorecard run | 0B |
| N5 | Golden journey set, calibration report, synthetic-customer spec | 6 |

## 6. Component And Interface Contract

### 6.1 The fitness manifest (R044)

One YAML manifest lists every architecture fitness check and the test that enforces it. A manifest test resolves each `enforcedBy` to an
existing test (Docker `pytest --collect-only`, or the .NET and web runners' list command) and requires the test to pass in CI. The
manifest **ships in story 0B** with the entries whose tests already exist or that 0B builds; every later story adds the entries for what
it builds (R044), and a story's pull request fails if a requirement of that story with a fitness rule has no entry.

```yaml
schema: waooaw.ai-native-fitness/v1
manifestVersion: 1.0.0
checks:
  - fitnessId: FIT-STEP-LIMIT
    rule: 10
    requirements: [WC220-R016]
    statement: A planner or skill run takes 6 steps by default and never more than 12
    enforcedBy: tests/professional-runtime/test_wc212_tool_loop.py::test_the_step_limit_ends_the_invocation_failed_on_step_seven_of_six
    story: 0B
    status: ACTIVE
  - fitnessId: FIT-DECLARED-TOOLS-ONLY
    rule: 10
    requirements: [WC220-R016, WC220-R042]
    statement: A request for an undeclared tool ends the run and runs no tool
    enforcedBy: tests/professional-runtime/test_wc212_tool_loop.py::test_a_request_for_an_undeclared_tool_ends_failed_and_runs_no_tool
    story: 0B
    status: ACTIVE
  - fitnessId: FIT-EMERGENCY-STOP
    rule: 10
    requirements: [WC220-R054]
    statement: An Emergency Stop stops tool dispatch at once and a kill switch fails closed
    enforcedBy: tests/professional-runtime/test_wc212_tool_loop.py::test_an_emergency_stop_stops_dispatching_tools_at_once
    story: 0B
    status: ACTIVE
  - fitnessId: FIT-UNTRUSTED-INPUT
    rule: 10
    requirements: [WC220-R019]
    statement: Observed content is always marked untrusted
    enforcedBy: tests/professional-runtime/test_wc212_tool_loop.py::test_observed_content_is_always_marked_untrusted_whatever_the_handler_says
    story: 0B
    status: ACTIVE
  - fitnessId: FIT-GENERIC-PLATFORM
    rule: 8
    requirements: [WC220-R047]
    statement: No shared platform file names an agent or adds an agent-only endpoint, table or screen
    enforcedBy: tests/contract/test_wc174_modes_and_boundaries.py::test_no_shared_platform_file_names_an_agent_beyond_the_pre_existing_baseline
    story: 0B
    status: ACTIVE
  - fitnessId: FIT-QUIET-HOURS
    rule: 10
    requirements: [WC220-R023]
    statement: An ask digest at 23:30 India time reaches the portal and is held for WhatsApp
    enforcedBy: tests/business-platform.Tests/AlertPolicyTests.cs
    story: 0B
    status: ACTIVE
  - fitnessId: FIT-VOCABULARY
    rule: 4
    requirements: [WC220-R014]
    statement: Every banned term has a failing fixture and owner-facing strings pass the linter
    enforcedBy: tests/professional-runtime/test_ai_native_vocabulary_linter.py
    story: 0B
    status: PLANNED
  - fitnessId: FIT-REUSE-CITATION
    rule: 1
    requirements: [WC220-R045]
    statement: A new capability extends a register entry or states why none fits
    enforcedBy: tests/pipeline/test_ai_native_capability_register.py
    story: 0B
    status: PLANNED
  - fitnessId: FIT-TRIAL-SAFE-DENIAL
    rule: 6
    requirements: [WC220-R017]
    statement: Every tool outside declared and trial-safe is denied in a trial
    enforcedBy: tests/professional-runtime/test_trial_tools.py
    story: 2
    status: PLANNED
  - fitnessId: FIT-NO-MODEL-CODE
    rule: 8
    requirements: [WC220-R012]
    statement: No model-written code, markup or script is rendered
    enforcedBy: web/__tests__/output-renderer.test.tsx
    story: 2
    status: PLANNED
  - fitnessId: FIT-NO-SINGLE-NUMBER
    rule: 5
    requirements: [WC220-R026]
    statement: A goal is a range with basis; a single-number promise is refused
    enforcedBy: tests/professional-runtime/test_goal_calculator.py
    story: 4
    status: PLANNED
  - fitnessId: FIT-NO-UNSOURCED-CLAIM
    rule: 10
    requirements: [WC220-R026, WC220-R032]
    statement: An owner-facing claim without a source and date is refused
    enforcedBy: tests/professional-runtime/test_overclaim_gates.py
    story: 4
    status: PLANNED
  - fitnessId: FIT-HOSTILE-PAGE
    rule: 10
    requirements: [WC220-R019]
    statement: Hostile page fixtures are dropped and never acted on
    enforcedBy: tests/professional-runtime/test_turn_planner.py::test_hostile_pages_are_dropped
    story: 3
    status: PLANNED
  - fitnessId: FIT-BUDGET-CAP
    rule: 10
    requirements: [WC220-R018]
    statement: A trial never spends beyond its cap
    enforcedBy: tests/billing-engine/test_trial_cap.py
    story: 3
    status: PLANNED
```

Paths with `status: PLANNED` are **names the builder must create** (they do not exist today); a `PLANNED` entry must flip to `ACTIVE`
in the story that builds it, and the manifest test fails a story that closes its requirements with the entry still `PLANNED`.

### 6.2 The AI-native ratchet (R042)

A CI job runs `scripts/run_ai_native_ratchet.sh` (new; Docker, same pattern as `scripts/run_engineering_map.sh`) on every pull request,
comparing the head to the base (`origin/main`). It **fails** when any of five conditions holds, and each has one failing fixture and one
passing fixture:

| # | Condition | Input read | Rule |
|---|---|---|---|
| 1 | A skill operation declares a tool outside the allowed set | `tool-declarations.v1.json` against `tool_catalogue.TOOLS` (plus `goal.calculate` once approved) | any unknown tool name |
| 2 | The AI-native coverage proxy falls below its recorded baseline | proxy of 6.4 against `coverage-baseline.v1.json` | any proxy share lower than the baseline without an exemption |
| 3 | A customer-facing string fails the vocabulary linter | added or changed strings in web locale catalogues, agent copy files and fixtures (diff-scoped) | any violation of `vocabulary-rules.v1.json` |
| 4 | An output component outside the catalogue, or one with an action button, is added | `experience-output.v1` kinds; a static scan of output components (pack 2 section 6.6) | any new kind not in the schema; any command element |
| 5 | A new skill lacks the observe, ledger and policy declarations it needs without a recorded exemption | new `skillId` in the declarations against `exemptions.v1.yaml` | a new skill must declare `observe.read`, `ledger.read` and `policy.check` unless an exemption row with a reason exists |

An **exemption** is a row in `exemptions.v1.yaml` (`exemptionId`, `rule`, `scope`, `reason`, `recordedBy`, `date`); it is visible in the
pull request diff for the Founder; the gate never grants one. The runner prints a table of the five conditions and writes a result
file `ratchet-result.json` with the head sha, used by 6.6.

`coverage-baseline.v1.json` records the proxy as measured by this office on 2026-12-17 from the delivered declarations:

```json
{
  "schema": "waooaw.ai-native-coverage-baseline/v1",
  "measuredOn": "2026-12-17",
  "source": "src/digital-marketing-agent/contracts/tool-declarations.v1.json",
  "skills": 41,
  "operations": 130,
  "proxy": {
    "observe": { "tool": "observe.read", "skills": 20, "operations": 33 },
    "infer": { "tool": "llm.complete", "skills": 41, "operations": 117 },
    "improve": { "tool": "ledger.read", "skills": 41, "operations": 104 }
  },
  "floor": { "guard": { "tool": "policy.check", "skills": 36, "operations": 72 } },
  "notMeasured": ["explain", "simulate", "act"]
}
```

The ratchet compares **shares** (skills with the tool divided by skills), so adding a skill without the declaration lowers the share and
fails; baselines only move up (a PR may raise the file; lowering needs an exemption).

### 6.3 The register of delivered capabilities (R045)

`capability-register.v1.yaml` lists delivered capabilities with owner and use, so new work cites an entry or states why none fits
(rule 1). It is **seeded from the delivered code** by the Platform IT Expert (never typed from memory) and holds four kinds:

```yaml
schema: waooaw.capability-register/v1
registerVersion: 1.0.0
capabilities:
  - capabilityId: SKILL.CUSTOMER_PROFILING
    kind: SKILL
    owner: digital-marketing-agent
    path: src/digital-marketing-agent/contracts/tool-declarations.v1.json
    use: Induction turns, first picture, proposed goals
  - capabilityId: TOOL.observe.read
    kind: TOOL
    owner: professional-runtime
    path: src/professional-runtime/tool_catalogue.py
    use: Budgeted read of a registered public source
  - capabilityId: COMPONENT.workbench.BlockRenderer
    kind: COMPONENT
    owner: web
    path: web/components/workbench/BlockRenderer.tsx
    use: Renders the closed experience blocks
  - capabilityId: POLICY.AlertPolicy
    kind: POLICY
    owner: business-platform
    path: src/business-platform/Services/Alerts/AlertPolicy.cs
    use: "The one alert policy: class, channels, quiet hours, deduplication"
  - capabilityId: TOOL.goal.calculate
    kind: TOOL
    owner: professional-runtime
    path: src/professional-runtime/tool_handlers/goal.py
    use: Deterministic goal ranges
    extends: null
    whyNothingFits: No delivered capability computes a range from evidence classes and capacity
```

Rules: every id in code (a skill in the declarations, a tool in the catalogue, an output kind in the schema, a policy listed in the
register's policy index) **must** have a register entry (a stale register fails); every entry added in a pull request must carry
`extends: <capabilityId>` **or** `whyNothingFits: <text>`; the engineering map is regenerated and `run_engineering_map.sh --check`
passes. The register is the target of the reuse citation in the conformance section (6.5).

### 6.4 The scorecard and its proxy (R037)

The scorecard reports each skill against the **six tests** of the standard (R001): observe, infer, explain, simulate, act, improve. The
**declared-tool proxy v1** measures only what declarations can show, and **says what it does not measure**:

| Test | Proxy v1 | Status |
|---|---|---|
| Observe | the skill declares `observe.read` | measured (baseline 20 of 41 skills, 33 of 130 operations) |
| Infer | the skill declares `llm.complete` | measured (41 of 41; 117 of 130) |
| Improve | the skill declares `ledger.read` | measured (41 of 41; 104 of 130) |
| Explain | none yet | `NOT_MEASURED` until a replay shows the skill's output carries source and a why-fits line |
| Simulate | none yet | `NOT_MEASURED` until the goal calculator is called by a skill in a replay |
| Act (by its own decision, inside limits) | none yet | `NOT_MEASURED` until the planner's trajectory shows the skill chosen by the planner |

`policy.check` is reported as a **floor** (a guard), not as one of the six. **A declared tool is a proxy, not proof of behaviour**
(it can be gamed by declaring a tool the skill never calls); therefore each measured test also records a **behaviour check** as it
becomes available (a replay in which the tool is called), and the scorecard shows both columns, with the proxy never mixed with the
customer-facing goal range. Replay evidence is added to a skill's row as story 3 and 4 tests land. The monthly value is appended to
`architecture/reference/ai-native/scorecard.v1.jsonl` (one JSON line per month with the proxy, the behaviour column and the baseline);
the scorecard test reproduces the proxy from the declarations (T8-08). The Founder board (pack 7 section 6.8) links the latest line.

### 6.5 The Work Contract conformance section and validator check (R041)

`work-contracts/IMPLEMENTATION-WORK-CONTRACT-TEMPLATE.md` gains a mandatory section, filled by any contract that touches a customer
touchpoint or an agent skill:

```markdown
## AI-Native Conformance
**Touches a customer touchpoint or an agent skill:** YES | NO

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC2xx-Rnnn (register entry <capabilityId>) | |
| ... one row for each of the ten rules ... |
```

`scripts/validate_requirement_ledger.py` gains one check: when the contract text declares `Touches ...: YES`, the section must exist with
ten rows; each row names a requirement id that exists in the contract **or** an exemption with a non-empty reason; otherwise it
returns `AI_NATIVE_CONFORMANCE_MISSING`, `AI_NATIVE_RULE_UNMET:<n>` or `AI_NATIVE_EXEMPTION_REASON_MISSING:<n>`. A contract with
`Touches: NO` needs no table. To avoid breaking delivered contracts the check applies to contracts changed in the pull request that
**declare the marker line** and to every contract numbered after the one that lands this control (the number is chosen at landing).
Tests: a contract with the section, one without, one with an exemption lacking a reason (T8-01).

### 6.6 The pull request conformance line bound to the head (R043)

`.github/pull_request_template.md` gains one line (not digest-bound); `scripts/prepare_pr_body.py` fills it. The line is
`AI-Native Conformance: PASS at <40-character head>`, `FAIL at <head>` or `NOT_APPLICABLE (no customer touchpoint or skill touched)`,
and is `PASS` **only** when the ratchet result for that head is green **and** the conformance section validates. It joins the evidence
block that `prepare_pr_body.py` already binds to the exact head, so a later commit invalidates it by the existing mechanism, and a
failing ratchet blocks `PASS`. Whether the pre-push hook needs an added check is verified first (OI-8.2): if it does,
`.githooks/pre-push` and `tests/pipeline/test_pre_push_binding_hook.py` are digest-bound and join the list in 6.9.

### 6.7 The institution loads the standard (R046)

Once the Enterprise Architect's compact standard exists (R001; the file name is its choice, for example under `standards/`), the
institution-wide instructions `.github/copilot-instructions.md` gain one line loading **its compact section**, and the office cards of the
offices that author or implement customer-facing work gain the same line. `validation/process-control.yaml` gains **one new required
control**, for example:

```yaml
  ai_native_design:
    sources:
    - <the AI-native standard file chosen under R001>
    - work-contracts/IMPLEMENTATION-WORK-CONTRACT-TEMPLATE.md
    - scripts/validate_requirement_ledger.py
    - scripts/prepare_pr_body.py
    outcome: Every customer touchpoint and agent skill states how it meets the ten AI-native rules, and a pull request carries a head-bound conformance line.
```

The standard file and the `required_controls.ai_native_design.sources` are added to `source_digests` by
`scripts/verify_process_control.py --refresh`, which bumps the revision (I3). A test loads each named office card and the
instructions and asserts the reference resolves to the existing file (T8-07).

### 6.8 Golden journeys, calibration and acceptance (R038, R039, R040)

**Golden journeys (R038).** Replays `waooaw.trial-planner-replay/v1` (pack 3 section 7) under `tests/fixtures/dma-mesh/trial/`: for each
launch domain (dental clinic, beauty artist, restaurant) the **ten paths**, named `golden-<domain>-<path>.json` (30 files), plus
adversarial fixtures `hostile-page-*.json`, `contradictory-owner-*.json`, `hostile-review-*.json`. Two lanes: the **stubbed lane** (Docker, the
model replaced by recorded proposals) proves the planner logic and is deterministic, so a run of five confirms there is no hidden
nondeterminism (time, ordering); the **live lane** (Demo, the real provider, spend approved by the Founder first) runs each golden
journey five times and applies the target **90 percent of golden journeys pass on five of five** as a **starting target to be set on
pilots**. The Founder board shows both lanes separately; the stubbed lane never claims live quality.

**Calibration (R039).** Pack 5 section 6.11 (predictions, results, reconciliations, the report with "no claim of calibration before
pilots") and pack 7 section 6.9 (measured unit costs replace placeholders).

**Synthetic customer (R040).** A new spec `tests/journey-acceptance/specs/s<next>-ai-native-trial.spec.ts` (the number follows the
last existing spec) drives registration, trial start, the conversation and outputs, the proposed plan, hire through the provider's **test
lane** (`tests/journey-acceptance/lib/razorpay.ts`) and the first locked goal, first in Docker and then on Demo, with the verdicts read
from the results file `OUT/results.jsonl` written by `tests/journey-acceptance/lib/step.ts`. No real customer, no real money. Steps are `BlockedByFlag` or
`NotCovered` (never a silent pass) when a flag or provider is off.

## 7. Test Plan

| Test | Proves | Where (Docker) | Fixture |
|---|---|---|---|
| T8-01 validator: section present passes; absent fails; exemption without reason fails; `Touches: NO` passes | R041 | `tests/pipeline` (validator tests) | `contract-with-section`, `contract-without-section`, `contract-bad-exemption` |
| T8-02 ratchet: one failing and one passing fixture for each of the five conditions | R042 | `tests/pipeline/test_ai_native_ratchet.py` | `ratchet-<1..5>-fail`, `ratchet-pass` |
| T8-03 PR line is bound to the 40-character head; a failing ratchet blocks `PASS`; a later commit invalidates it | R043 | `tests/pipeline` | `pr-line-head-bound` |
| T8-04 the fitness manifest resolves every `enforcedBy` to an existing test; a story closing with `PLANNED` fails | R044 | `tests/pipeline/test_ai_native_fitness_manifest.py` | `manifest-resolves`, `manifest-planned-fails` |
| T8-05 register: every code capability has an entry; a new entry without `extends` or `whyNothingFits` fails; map `--check` passes | R045 | `tests/pipeline/test_ai_native_capability_register.py` | `register-stale`, `register-new-no-citation` |
| T8-06 proxy reproduces 20, 41 and 41 skills from the declarations and matches the baseline file | R037, R042 | `tests/pipeline/test_ai_native_scorecard.py` | `proxy-baseline` |
| T8-07 each named office card and the instructions reference the standard section and the file exists | R046 | `tests/pipeline` | `references-resolve` |
| T8-08 the scorecard appends one line per month and states `NOT_MEASURED` for explain, simulate, act | R037 | same | `scorecard-line` |
| T8-09 golden set: 30 domain-path replays and the adversarial fixtures exist and pass in the stubbed lane, five runs each | R038 | `tests/professional-runtime` over `tests/fixtures/dma-mesh/trial/` | `golden-*` |
| T8-10 synthetic customer completes the journey in Docker then Demo; verdicts read from `OUT/results.jsonl` | R040 | `tests/journey-acceptance` | `s<next>-ai-native-trial` |

## 8. Failure Modes And Handling

| Failure | Handling |
|---|---|
| Proxy gamed (a tool declared and never used) | The behaviour column from replays; the ratchet blocks lowering; the scorecard names `NOT_MEASURED` instead of passing |
| Stale register | The register test fails the pull request that makes it stale |
| Flaky replays | The stubbed lane is deterministic; a flaky test is a defect, not a retry; the live lane reports pass rates, not single runs |
| Demo provider limits | The live lane stops at the approved spend and reports `NotCovered`, never a pass |
| Ratchet false positive | An exemption row with a reason, visible to the Founder in the diff |
| The Founder declines the process-control pull request | R042, R044, R045 and the two measures proceed as repository tests; R041, R043, R046 wait (the contract's note under the story table) |
| Digest drift of a bound file | `verify_process_control.py` fails; the separate pull request refreshes it |
| Hook needs a change not foreseen | Added to the process-control pull request and listed (6.9) |

## 9. The Process-Control Pull Request: Exactly Which Digest-Bound Files Change

A **separate** pull request, opened by the Platform IT Expert only after story 0 approval and the Founder's authorization, reviewed and
merged by the Founder (I3). Digest-bound files (listed in `validation/process-control.yaml` `source_digests`) that it **will touch**:

| File | Change |
|---|---|
| `work-contracts/IMPLEMENTATION-WORK-CONTRACT-TEMPLATE.md` | add the `AI-Native Conformance` section (6.5) |
| `scripts/validate_requirement_ledger.py` | add the conformance check (6.5) |
| `scripts/prepare_pr_body.py` | fill the head-bound conformance line (6.6) |
| `.github/copilot-instructions.md` | add the line that loads the compact standard section (6.7) |
| `validation/process-control.yaml` | add the new required control `ai_native_design` and refresh digests and revision (6.7) |

Digest-bound files it **may** touch, each only if a stated condition holds (the contract's FR-12 list did not name them):

| File | Condition |
|---|---|
| `.github/agent-context/office-platform-it-expert.md` | if the Platform IT Expert's card is among the cards that load the standard (it is the implementing office, so recommended); it is digest-bound |
| `.githooks/pre-push` and `tests/pipeline/test_pre_push_binding_hook.py` | only if the hook must verify the conformance line (OI-8.2) |
| `scripts/verify_process_control.py` | only if the verifier needs to know the new control; the `--refresh` run itself edits only the manifest |

Not digest-bound (changed in the **ordinary** story 0B pull requests, not the process-control one): `.github/pull_request_template.md`, the other
office cards (Enterprise Architect, Solution Architect, Product Owner, QA and others), the data directory `architecture/reference/ai-native/`,
the ratchet runner, the tests and fixtures. The revision bump is done by `scripts/verify_process_control.py --refresh`, never by hand.

## 10. Observability

CI result file `ratchet-result.json` (head, five condition outcomes); manifest test report; scorecard line per month; counters
`ratchet.failed{condition}`, `fitness.planned_open`, `register.entries`. The board links these; golden-journey pass rates are reported by lane.

## 11. Security And Privacy

The gates read repository files and run in Docker with no network and no secrets; an exemption is never granted by a script; the
conformance line cannot be set by hand (it is written by the preparation script from evidence for the exact head); fixtures are
synthetic; the synthetic customer uses the provider's test lane; golden journeys contain no real customer data; the process-control change
follows the existing review path so no control is weakened without the Founder.

## 12. Build Order Inside Stories 0B And 6

Story 0B (needs story 0 approved): (1) the data directory and the fitness manifest with its test; (2) the register seeded from the code and
its test; (3) the vocabulary linter (pack 2) and the proxy with the baseline file; (4) the ratchet runner and CI job; (5) the scorecard run; (6)
the **separate process-control pull request** (template, validator, prepare script, instructions, new control, refresh). If the Founder declines
(6), items 1 to 5 stand as repository tests. Story 6: (7) golden set and the stubbed-lane run; (8) calibration report and measured costs;
(9) the synthetic-customer spec in Docker, then on Demo after Founder start.

## 13. Gates

Leave story 0B when T8-01 to T8-08 pass in Docker at the recorded head, the ratchet passes on its own pull request, the process-control pull
request (if the Founder accepts it) passes `verify_process_control.py` after refresh, and no other process-control file changed. Leave story 6
when T8-09 and T8-10 pass at the recorded head and the golden results are reported by lane.

## 14. Open Items And Who Decides

| # | Item | Decider | Recommendation |
|---|---|---|---|
| OI-8.1 | Where the scorecard record lives | Platform IT Expert proposes, Founder reviews | Append-only `scorecard.v1.jsonl` in the repository; the board links it |
| OI-8.2 | Whether the pre-push hook must check the conformance line or the existing head binding is enough | Platform IT Expert verifies first | Reuse the existing binding; touch the hook only if the line can otherwise be forged |
| OI-8.3 | The contract number from which the conformance check applies to every contract | Enterprise Architect | The first contract after the control lands, plus any contract that declares the marker |
| OI-8.4 | Whether the Platform IT Expert's card (digest-bound) loads the standard | Founder in the process-control pull request | Yes |
| OI-8.5 | The starting target of 90 percent on five of five | Founder, from pilots (R038) | Keep as a starting target only |
| OI-8.6 | The standard's file name and the definition of the six tests | Enterprise Architect (R001) | Use the proxy table of 6.4 as the starting measurement |

## 15. Review Notes

Author review (Chief Solution Architect, 2026-12-17). Checked against rules 1 and 10, D8 and FR-12. Choices recorded: the proxy states what it does not
measure; baselines only move up; the conformance line is written from evidence for the exact head, never by hand; exemptions are visible
in the diff and never granted by a script. Verified in code: the manifest and its digest-bound files (three more than the contract's FR-12 list),
the existing enforcing tests and their exact names, the proxy values (20, 41 and 41 skills), the journey acceptance harness. Corrected during
review: an invalid YAML example, an invented fixture count. Residual: whether the pre-push hook needs a change (OI-8.2), the scorecard record
location, the standard's file name (ER-3). No PASS is claimed.
