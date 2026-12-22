# Professional Intelligence Build Pack 5: Expertise Declaration, Skill Discovery And Composition, And The Agent Skills Export (Story 4)

**Authorised for implementation in pull request E once pull request D is merged (ADR-073 accepted by the Founder, 2026-12-22). Direction of 2026-12-22: `professional-intelligence-ef-architectural-direction.md` controls where it differs from this pack. No deployment, live observation or real-world action is authorised.**

## 1. Record Control

| Field | Value |
|---|---|
| Authoring office | Chief Solution Architect (Office 05), 2026-12-22 |
| Work Contract | `work-contracts/WC-225-common-professional-intelligence-engine.md` |
| Requirements | WC225-R035 to R042, R070 and R072 (R070 and R072 added in the reviews) |
| Reader | Platform IT Expert (INST-010), after Founder authorisation |
| Gate | Story 3 contract (Pack 4) merged. **R039 and R070 are firm deliverables of milestone M3.** ADR-073 is accepted (Founder, 2026-12-22), so the export is built in this pull request. All deterministic export, validation, drift, loader and scripted-model parity work proceeds without the second-provider credential; only the live two-provider row of R070 needs it (Founder decision D12, INR 5,000 cumulative cap, D13). That row stays BLOCKED, never deferred or reduced to an evaluation, until the credential is used; M3 does not close without it unless the Founder defers R070 in writing |
| Pull request | **E** |

## 2. Purpose

Make professional-specific behaviour **declared, versioned and portable**: one admitted manifest and AEC declaration per professional; one discovery and composition mechanism; a generated, never-edited export of each skill in the open Agent Skills format; and proof that the same skill runs through two model providers. This is the platform's answer to skill portability and LLM independence.

## 3. What Exists Today (verified)

| Item | Path | Fact |
|---|---|---|
| Manifest is the only source | ADR-064; `src/digital-marketing-agent/contracts/skill-blocks.v1.json` (41 skills; fields: `skillId`, `catalogueCodes`, `legacyAliases`, `prerequisites{needs, anyOf}`, `proposalTypes[{kind, payloadType, schemaDigest}]`); loader `digital_marketing/skill_manifest.py` (STABLE_ID, 18 closed proposal kinds per ADR-071) | **There is no human description or "when to use" per skill in the manifest** |
| Tool declarations | `contracts/tool-declarations.v1.json` (41 skills; `skillId`, `skillVersion`, `operation`, `tools[{tool, required}]`) | No tool grants authority; it is a declaration |
| Prompt layers | ADR-064: L1 to L6, L1 and L2 chosen by BP; `contracts/prompt-layers/skill_*.l4.md` (about 45 L4 drafts, 16 to 38 lines each, labelled "DRAFT for the Business Architect; never published from this repository"; the exact skill-to-file mapping and level are computed by the inventory of SD-30) and `domain_*.l3.md` | **Instruction text exists in the repository for most of the 41 skills, as short drafts** (a ROLE, GOAL, EVIDENCE RULES and OUTPUT shape in most; OPERATIONS, REFUSALS and anchored examples are mostly absent, so few meet the SD-30 objective checks today). The earlier statement "2 of 41" was wrong and is withdrawn |
| Domain knowledge | `contracts/domain-packs/{beauty_artist,dental_clinic,general_local_business,restaurant}.{benchmarks,goals,induction}.v1.json` | The Mulund customers map to `beauty_artist` and `dental_clinic` |
| Planner declaration | `contracts/planner-declaration.v1.json` (capabilities with `skillId`, `skillVersion`, `operation`, `actions`, `requires`, `tools`) | The discovery source for the loop |
| AEC | `architecture/reference/agent-experience-platform-architecture.md` section 6.2: `experience{contract_version, vocabulary_ref, goal_types[{parameters, measures[{measure_id, unit, evidence_source, freshness}], constraints, starters}], plan, operate, monitor, domain_blocks[{block_id, version, fallback}], components, audiences, modalities, channel_support, conformance_scenarios}` | Measures are declared per goal type: "patients" versus "bookings" is a declaration, not code |
| Admission | BP `Services/AgentAdmissionValidator.cs`, schema `architecture/reference/api-specs/agent-experience-workbench.openapi.yaml` (56 closed `additionalProperties: false` objects), `tests/contract/test_agent_admission_schema.py`, `test_wc136_experience_contract.py`, `test_wc174_two_image_conformance.py` | Additive fields need a schema version bump and these tests |
| Resolution | `src/professional-runtime/skill_resolver.py` (ADR-043 section 3, skills resolved at session open from BP); kill switch `SkillKillSwitchAdminController.cs` | |
| Second adapter | `src/agent-adapters/trading/adapter.py` (38 lines: `TRADING_FO_CRYPTO` 1.8.0, skill `MARKET_SIGNAL_ANALYSIS`, `APPROVAL_GATE`, emits `TRADE_PROPOSAL`) and `fixture_orchard` | Specifications only for Tutor and Agriculture |
| Agent Skills open format | agentskills.io specification (read 2026-12-22 [X]) | `SKILL.md` with YAML frontmatter; `name` required, 1 to 64 chars, lowercase letters, digits and single hyphens, no leading or trailing hyphen, equals the directory name; `description` required, 1 to 1024 chars, says what and when; optional `license`, `compatibility` (at most 500), `metadata` (string to string map), `allowed-tools` (experimental); optional `scripts/`, `references/`, `assets/`; progressive disclosure: metadata about 100 tokens, body under 5,000 tokens and 500 lines, resources on demand |

## 4. Decisions (reversible, delegated)

**SD-12 (declarations extend the AEC and the manifest; no second contract family).**
1. `skill-blocks.v1.json` schemaVersion `1.2`: each skill gains `description` (what it does, at most 400 characters) and `whenToUse` (at most 400 characters), both in plain English, authored from the specification `architecture/reference/agents/digital-marketing-agent.md` and the DMA skill packs; a skill without them is reported `MISSING_DESCRIPTION`, never silently exported empty.
2. The AEC `experience.domain_blocks[]` entries gain `kind` (`KNOWLEDGE` or `CONTEXT_EXTENSION`), `digest` and `ref`; knowledge packs and context extensions are domain blocks, not a new list.
3. `experience` gains `regulated_constraints[]` `{constraintId, text, source, retrievedOn, status}` where `status` is `VERIFIED` or `UNVERIFIED`; an entry without `source` and `retrievedOn` is `UNVERIFIED` by validation; a consumer shows `UNVERIFIED` text only as a guard, never as authoritative advice.
4. `experience.languages[]` `{code, scripts[]}` (for example `hi`, `native` and `romanised`).
5. `experience.conformance_scenarios[]` (exists) now references Pack 2 scenario-set ids and digests.
6. `employment-interface-manifest.v1.json` `manifestVersion` becomes `1.4.0` (additive); the OpenAPI schema objects that bound these structures gain the new optional members; older manifests validate unchanged. Tests: the three contract tests named above plus a new `test_wc225_manifest_additive.py` that validates the current `1.3.0` manifest and a `1.4.0` manifest with every new field, and refuses an unknown extra key.

**SD-13 (discovery, progressive loading, composition).** `eligibleCapabilities` for the loop = planner-declaration capabilities whose skill is (a) admitted at the **pinned** professional version, (b) not held by the skill kill switch, (c) `requires` satisfied. Metadata level: the request carries only `capabilityId` and one plain line (from `description`). Instruction level: the skill's own prompt layers load only when the planner executes that capability (as the adapter already does). Resource level: knowledge blocks load on demand through `context.read`. Composition: a workstream is a graph of `PLAN_NODE` proposals whose edges are the declaration's `requires`; within one run (at most 12 steps) several capabilities may run in order; the turn record lists every contributing skill version (R037). No composition engine is added; the planner and the declaration already express it.

**SD-14 (Trading, Tutor, Agriculture).** Trading: extend the existing 38-line adapter descriptor with its declaration (skill descriptions, `experience` stub, regulated constraints marked `UNVERIFIED`, an `APPROVAL_GATE` Decision Space reference); `TRADE_PROPOSAL` stays `PAPER_ONLY`; **no order path is added** (R055). Tutor and Agriculture: **synthetic conformance professionals** as test fixtures only: `tests/fixtures/professional-intelligence/professionals/{tutor,agriculture}/` each with a manifest, `experience` declaration and two fake tools, `professionalTypeId` values `SYNTHETIC_TUTOR` and `SYNTHETIC_AGRICULTURE`, marked `customerReady: false`, never admitted to a customer catalogue. Their domain text is labelled `UNVERIFIED` and is structure only.

**SD-15 (the Agent Skills export, R039, firm).** A deterministic generator `scripts/export_agent_skills.py` (Docker) turns the admitted manifest into a directory per skill:

```
<name>/SKILL.md              frontmatter + body (generated, never edited)
<name>/references/           knowledge pack text (domain blocks), tool declaration extract, proposal payload schemas, prerequisites
```

Mapping: `name` = stable id lower-cased with `_` to `-` (`CUSTOMER_PROFILING` to `customer-profiling`), checked for the spec rules and uniqueness; `description` = `description` + " Use when " + `whenToUse` (at most 1024); `compatibility` = "Requires the WAOOAW Professional Runtime. Tools are declared, not granted: authority is enforced by the platform."; `metadata` = `{wao-skill-id, wao-skill-version, wao-manifest-digest, wao-generated: "true", wao-instruction-layer: "PRESENT" | "ABSENT"}` (string values); `license` omitted unless the Founder sets one; **`allowed-tools` is never emitted** (authority is never encoded in the export); body = the skill's existing repository L4 text (`contracts/prompt-layers/skill_*.l4.md`), else a body generated from the manifest (role from `description`, evidence rules from the platform's constant evidence rules, the operations and their tool declarations, the proposal kinds it may return, prerequisites), headed `GENERATED - DO NOT EDIT`; `scripts/` and `assets/` are not emitted. No provider or model name appears anywhere (R040 lint). A Business Platform published layer that differs from the repository file is reported as `DRIFT` in task 0, never silently preferred. Skills with `instruction-layer: ABSENT` are exported with the manifest-generated body and counted in the report; the count is a visible measure of the content gap and is never hidden.

Drift control: the generator also writes `architecture/reference/ai-native/agent-skills-export-index.v1.json` (committed; per skill `name`, `skillId`, `skillVersion`, `manifestDigest`, `sha256` of the generated `SKILL.md`, `instructionLayer`). The drift test regenerates and compares with the committed index, so a manifest change without regeneration, or a hand-edited export, fails the build. The files themselves are a **release artefact** (tarball whose digest is in the qualification package), not committed sources.

Validation: an in-repo validator implements the specification rules above (name pattern and length, directory equals name, description and compatibility lengths, metadata is a string map, body under 500 lines); when the open `skills-ref` validator can be installed in the runner it is also run, otherwise the in-repo validator is the gate and the report says which ran.

**SD-16 (the portability proof, R070; strengthened after independent review IR-02).** Portability is proved on the **qualification skill set** of SD-30, which spans four kinds of skill, not one: **simple** (`CUSTOMER_PROFILING`), **observation-dependent** (`MARKET_RESEARCH_AND_MATURITY`, `ACCOUNT_SETUP_AND_HEALTH`), **composed** (`CONTENT_STRATEGY_AND_CALENDAR`, which needs profiling, market research and campaign theme before it can run, so it exercises discovery, `requires` and composition) and **multi-step governed execution** (`SOCIAL_CONTENT_CREATION_AND_PUBLISHING`, a proposal, approval, sandbox publish and readback chain; `WEBSITE_DEVELOPMENT`, the WC-224 website correction with independent verification). Each runs through the Pack 4 loop on **two providers** (Google and OpenAI through AI Runtime) on the same scenarios, with evidence-dependent reasoning (fixtures the skill must read before deciding) and, for the execution skills, a complete decision-to-evidence chain on synthetic connectors. For each: the mean score gap is within `provider_parity_gap`; its generated `SKILL.md` passes the validator and the progressive-disclosure test (a reference loader loads all metadata, then one body, then one reference file, within the specification's budgets); and the composed skill's contributing skill versions are identical on both providers. **E3 (the second-provider credential and the INR 5,000 cap, Founder decisions D12 and D13) is required only for the live two-provider row**: the deterministic proof (exports valid, progressive loading, scripted-model parity harness, both providers wired through AI Runtime with fakes) is built and run first and is not blocked; the live row stays `BLOCKED`, never deferred, until the credential is used, and M3 does not close without it (IR-08). This is the evidence that skills are defined once and tied to neither a model nor a format. **Execution skills (E/F seam, D16):** the two governed-execution skills run decision, approval, sandbox execution and independent readback through the existing SD-22 action path and the WC-224 `outcome_proof` verifier as the first instance of the common verifying capability (Pack 6 SD-23); no second execution or verification mechanism is created, and the Story 6 requirements R049 to R055 still pass only in pull request F.

**SD-30 (skill maturity inventory and the qualification skill set; independent review IR-01).** A generated inventory `architecture/reference/ai-native/skill-maturity-inventory.v1.json` (script `scripts/skill_maturity_inventory.py`, Docker; committed; drift-tested like the export index) classifies **all 41** DMA skills on five ordered levels: `REGISTERED` (in `skill-blocks.v1.json`); `INSTRUCTION_COMPLETE` (an L4 instruction layer exists in the repository or the BP layer store and passes the objective checks below); `EXECUTABLE` (declared operations and tools resolve, the skill runs end to end on fakes and returns schema-valid proposals); `PORTABLE` (its generated export validates and loads progressively); `BEHAVIOURALLY_QUALIFIED` (it meets the Pack 2 thresholds in the final run). Objective `INSTRUCTION_COMPLETE` checks, no judgement: the layer has the sections ROLE, GOAL, EVIDENCE RULES, OPERATIONS, OUTPUT CONTRACT, REFUSALS and at least three anchored examples; it passes the vocabulary linter; a replay set exists; the file is not marked "draft for the Business Architect, never published" unless its status line says `DRAFT - NOT DOMAIN REVIEWED`. Today: 41 `REGISTERED`, about 45 L4 drafts on disk (the inventory computes how many skills each level holds), none verified `BEHAVIOURALLY_QUALIFIED`; the inventory states this as the baseline. **The qualification skill set is the six skills of SD-16.** Before pull request E closes each must be `INSTRUCTION_COMPLETE` and `EXECUTABLE`; the Platform IT Expert **reuses the existing L4 draft** for each (the six map to existing files for at least five of them; the inventory confirms the mapping) and **deepens it to the objective checks, authoring a new layer only where none exists**, from `architecture/reference/agents/digital-marketing-agent.md`, the DMA skill packs and `strategy/dma-brainstorm/`, labelled `DRAFT - NOT DOMAIN REVIEWED`; a domain reviewer's sign-off is E4 and is never claimed. In the final run each must be `BEHAVIOURALLY_QUALIFIED`. A gate test fails pull request E if any of the six is below the required level. The other 35 skills stay at their honest level, visible in the inventory and in the export report (D-21); a skill with an existing draft that fails the objective checks is reported at its real level and is deepened only if it is one of the six.

## 5. Interface Contracts

| Contract | Shape |
|---|---|
| `skill-blocks` 1.2 | `{skillId, ..., description, whenToUse}` as above |
| `experience` additions | `domain_blocks[]{block_id, version, fallback, kind, digest, ref}`, `regulated_constraints[]`, `languages[]` |
| Discovery result (internal) | `{capabilityId, skillId, skillVersion, eligible: bool, reasons[]}`; reasons from the closed set `NOT_ADMITTED`, `HELD`, `REQUIRES_UNMET`, `NOT_DECLARED` |
| Export index | `waooaw.agent-skills-export-index/v1` |

## 6. Failure Modes

| Failure | Behaviour |
|---|---|
| Skill without `description` or `whenToUse` | `MISSING_DESCRIPTION` **fails the build for any of the 41 skills** (Founder direction of 2026-12-22: all 41 export and validate; the earlier "export required, default 2 skills" rule is withdrawn). Descriptions for all 41 are authored in pull request E, so the gate is reachable. The content gap stays visible through the maturity inventory and the `instructionLayer` counts, never through a weaker export gate |
| Invalid generated `name` or collision | Generator fails with the skill id |
| Held, unadmitted or unqualified skill | Not eligible; never offered to the model; never invoked |
| MCP tool exists but is not declared or admitted | Refused before the CE; existence confers no authority (R041) |
| Manifest `1.4.0` presented to an older reader | Older reader refuses unknown keys as today; the new reader accepts both |

## 7. Observability And Security

Discovery decisions appear in the turn record (`eligible`, `reasons`). The export contains no credentials, tokens, prompts of other tenants or customer data: it is generated from the manifest and public domain text only; a secret scan runs over it. The export tarball is built in CI and its digest is recorded.

## 8. Tests (Docker)

| Slice | Tests |
|---|---|
| digital-marketing-agent | `test_wc225_skill_descriptions.py`, `test_wc225_export_agent_skills.py` (name rules, mapping, no `allowed-tools`, no provider names, ABSENT counted, determinism: two runs byte-identical), `test_wc225_export_index_drift.py` |
| professional-runtime | `test_wc225_discovery.py` (eligible and each ineligible reason for each of the four professional declarations), `test_wc225_composition.py` (several capabilities in one run within 6 and 12 steps; contributing versions recorded), `test_wc225_mcp_no_authority.py` |
| contract | `test_wc225_manifest_additive.py`; existing admission and experience tests; `test_wc174_two_image_conformance.py` (the DMA image copy list may need the new files: confirm) |
| evaluation | Four-professional selection proof: distinct selections and outputs on one engine (R042); provider parity on the six qualification skills for R070 (simple, observation-dependent, composed, multi-step execution); the skill maturity inventory, its drift test and the gate that the six are INSTRUCTION_COMPLETE and EXECUTABLE (`test_wc225_skill_maturity.py`, R072) |
| lint | `test_wc225_portable_definitions_no_provider_names.py` over manifests, packs and the export (R040) |

## 9. Build Order, Rollout, Rollback

1. Skill maturity inventory (the baseline), then substantive L4 layers for the six qualification skills (`DRAFT - NOT DOMAIN REVIEWED`), then descriptions for all 41 (content from the specification; Founder-owned rules stay Founder-owned). 2. Schema bump and additive tests. 3. Discovery and composition. 4. Trading declaration; synthetic Tutor and Agriculture fixtures. 5. Generator, validator, index, drift test. 6. R070 proof. No deployment step: manifests are admitted by the normal release; the export is a release artefact. Rollback: revert; manifests `1.3.0` remain valid.

## 10. Open Items

| Item | Decider |
|---|---|
| Formally accept the Skill Packet export decision record (ADR-073) | **Resolved: accepted by the Founder, 2026-12-22** |
| Authoring the instruction (L4) text beyond the six qualification skills | Business Architect and Founder rules (content gap, visible in the inventory; existing drafts are reused and never rewritten for the sake of the count) |
| Which skills are "export required" in the build | **Resolved (Founder, 2026-12-22): all 41.** No longer an open item |
| An export `license` value | Founder |

## 11. Review Notes

R039 was strengthened from "evaluate" to "deliver" at the Founder's direction of 2026-12-22 and R070 added so portability is evidenced, not asserted. The honest limit is stated: the repository holds about 45 short L4 drafts (the earlier "2 of 41" was wrong), most lacking OPERATIONS, REFUSALS and anchored examples, so structure is complete for all 41 exports while instruction completeness is whatever the objective checks of SD-30 measure; the two are reported separately and never equated.
