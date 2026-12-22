# ADR-073 — Generated Open Agent Skills Export And Model Portability Of Skill Packets (WC-225; Extends ADR-064, ADR-071)

**Status:** ACCEPTED - Founder, 2026-12-22: "ADR-073 and ADR-074 are accepted. Record their formal acceptance through the established institutional process." Earlier history: prepared as PROPOSED by the Chief Enterprise Architect; the Founder approved the principle on 2026-12-22 ("E6 — Approve mandatory skill export and model portability in principle. Prepare the ADR as PROPOSED for my formal acceptance."). Implementation of the export (WC-225 R039 and R070) may proceed in pull request E once pull request D is merged; the Founder's clarifications of 2026-12-22 are in the Acceptance Record at the end of this record.  
**Date:** 2026-12-22  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW); C-041 (tool authorisation); C-049 (honest limitation); C-059 (implementation traceability); C-101 (AI-Native Operation)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-22); Chief Enterprise Architect (INST-004, author)  
**Work Contract:** WC-225 (R039, R040, R070, R072); Founder decisions D7 (2026-12-22)  
**Extends:** ADR-064 (the manifest stays the only authoring source; this adds a generated, read-only export), ADR-071 (closed identifiers and vocabularies are untouched)  
**Relates to:** ADR-062, ADR-065 (model profile is a sealed, separate artefact), ADR-072; `architecture/reference/agent-experience-platform-architecture.md` (AEC)  
**Companion record:** `architecture/reference/components/professional-intelligence-5-expertise-skills-and-export-build-pack.md`

---

## Context

The Founder's original thesis (21 December 2026) is one platform and many professions: expertise lives in skills and skill packets, the platform is not tied to any model vendor, and the same expertise should be portable to other model-backed workflows. WC-225 turned that into requirements (R039 export, R040 no provider names in portable definitions, R070 portability proof, R072 skill maturity).

Facts found in the repository (2026-12-22):

- The admitted manifest and its layers are the only authoring source of a skill (ADR-064). `skill-blocks.v1.json` holds identity, prerequisites and proposal types for 41 skills; it holds **no human description** and no "when to use".
- Instruction text (the L4 layer) exists in the repository for **2 of 41** skills; the rest live in Business Platform prompt layers.
- The Open Agent Skills format is a lightweight open specification: a directory with `SKILL.md` (YAML frontmatter with `name` and `description`; optional `license`, `compatibility`, `metadata`, `allowed-tools`) and optional `scripts/`, `references/`, `assets/`; skills load progressively (metadata about 100 tokens at start, the body under 5,000 tokens and 500 lines on activation, resources on demand). It was originally developed by Anthropic, released as an open standard, and is adopted by a growing number of agent products (agentskills.io specification and overview, read 2026-12-22 [X]; the client list is on the specification site's showcase page and must be re-read before any compatibility claim is made).
- No export exists today. There is no second source of skill truth, and the Founder rule is to create none.

## Decision

### 1. The manifest stays the only source; the export is generated and read-only

The export is produced by a deterministic generator from the admitted manifest, its prompt layers, its knowledge blocks and its tool declarations. No exported file is ever an editable source. Each generated `SKILL.md` carries the line `GENERATED - DO NOT EDIT` and the manifest digest.

### 2. Format and mapping (pinned to the specification as read on 2026-12-22)

- `name`: the stable skill id lower-cased with `_` replaced by `-` (`CUSTOMER_PROFILING` becomes `customer-profiling`); it must satisfy the specification (1 to 64 characters, lowercase letters, digits and single hyphens, no leading or trailing hyphen), equal its directory name and be unique.
- `description`: what the skill does plus when to use it (at most 1,024 characters), from two new manifest fields `description` and `whenToUse` (skill-blocks schema 1.2, plain English, at most 400 characters each).
- `compatibility`: "Requires the WAOOAW Professional Runtime. Tools are declared, not granted: authority is enforced by the platform."
- `metadata`: string map `{wao-skill-id, wao-skill-version, wao-manifest-digest, wao-generated, wao-instruction-layer}`; `wao-instruction-layer` is `PRESENT` or `ABSENT`.
- Body: the skill's L4 instruction text when it exists; otherwise a body generated from the manifest (role from `description`, the platform's constant evidence rules, operations with their declared tools, the proposal kinds it may return, prerequisites), marked as generated.
- `references/`: knowledge text from domain blocks, the tool declaration extract, the proposal payload schemas. `scripts/` and `assets/` are **not emitted**.
- **`allowed-tools` is never emitted.** Authority is never encoded in the export.

### 3. Model independence rule

A portable definition (manifest, knowledge block, instruction layer, export) carries **no provider or model identifier** (a lint test enforces it). The model execution profile stays a separate, sealed artefact (ADR-065) that the platform binds at run time.

### 4. Drift control and release

The generator also writes a committed index (`architecture/reference/ai-native/agent-skills-export-index.v1.json`: per skill the name, id, version, manifest digest, SHA-256 of the generated `SKILL.md` and instruction-layer status). A drift test regenerates and compares, so a manifest change without regeneration or a hand-edited export fails the build. The files are a release artefact whose digest is recorded in the qualification package; they are not committed sources.

### 5. Validation

An in-repo validator implements the specification rules (name pattern and length, directory equals name, description and compatibility lengths, `metadata` is a string map, body under 500 lines). The open `skills-ref` validator is also run when it can be installed in the Docker runner; the report states which validator ran.

### 6. Completeness is reported, never hidden

A skill maturity inventory classifies every skill (REGISTERED, INSTRUCTION_COMPLETE, EXECUTABLE, PORTABLE, BEHAVIOURALLY_QUALIFIED). Every skill is exported; skills without instruction text export a manifest-generated body and are counted. The qualification skill set (six skills spanning a simple, an observation-dependent, a composed and a multi-step execution pattern) must be at least INSTRUCTION_COMPLETE and EXECUTABLE before the export is claimed portable, and BEHAVIOURALLY_QUALIFIED in the final run.

### 7. The portability proof

Each qualification skill runs through the Professional Intelligence Loop (ADR-074) on two model providers on the same scenarios; the mean-score gap must be within the Founder-tunable `provider_parity_gap`; each export validates and loads progressively in a reference loader. Completing the proof needs the second provider credential the Founder arranges (Founder decision D5).

### 8. Out of scope

Publishing the export to any marketplace or third-party registry; certifying any third-party client; A2A (deferred); changing MCP (the export is orthogonal: MCP connects tools, this packages expertise); any change to ADR-071 vocabularies.

## Alternatives Considered

| Alternative | Decision |
|---|---|
| A1. No export; keep portability as a design principle | Rejected: the Founder says portability is central; a principle with no artefact cannot be evidenced |
| A2. Hand-author `SKILL.md` files as a second source | Rejected: two sources of truth; drift is certain; violates ADR-064 |
| A3. Adopt a single vendor's skill format only | Rejected as the primary: lock-in; the open format shares that lineage and is vendor-neutral |
| A4. A custom WAOOAW packet standard | Rejected: ADR-064 and ADR-071; a competing standard is exactly what the Founder prohibited |
| A5. Export only the 2 skills that have instruction text | Rejected: hides the content gap; the inventory and the `ABSENT` counter make it visible instead |
| A6. Distribute skills through MCP resources | Deferred: complementary, not a skill format |
| A7. Agent-to-agent (A2A) skill exchange | Deferred: internal composition does not need it |
| A8. Emit `allowed-tools` to help clients | Rejected: it would encode authority in a portable file; authority stays in the platform |

## Consequences

- Skill descriptions and instruction text must be authored: descriptions for 41 skills and instruction layers for at least the six qualification skills, drafts labelled `DRAFT - NOT DOMAIN REVIEWED` until domain review (E4). The remaining 35 skills stay at their honest level.
- **Lifecycle maturity:** the specification is young and evolving; pinning it, validating on every upgrade and citing the client showcase only after re-reading it limits the risk. Third-party client behaviour varies and is not certified here.
- **Security:** no secrets, tokens, tenant data or prompts of other tenants in the export (a secret scan runs over it); no scripts are emitted so a consumer cannot be induced to run WAOOAW code; export text is instruction for other agents and must hold no customer data; no authority is conveyed.
- **Operability:** Docker generator and validator, a CI drift gate, the artefact digest in the release package.
- **Cost:** authoring effort; no runtime cost; provider spend only in the parity run (INR 5,000 cumulative, D5).
- **Interoperability:** any skills-compatible client can read the export; MCP and A2A are unaffected.
- **Exit and reversibility:** remove the generator and the index; manifests and runtime are unchanged. A later spec version is adopted by regenerating.
- **Build versus adopt:** adopt the open specification; build only a thin generator, an in-repo validator and a drift index.

## Tests And Gates

Specified in WC-225 build pack 5: exporter determinism, specification validation, no `allowed-tools`, no provider names, drift against the committed index, maturity inventory gate, the two-provider parity proof, a reference progressive-disclosure loader test, and a secret scan of the export.

## Acceptance Record (2026-12-22)

Accepted by the Founder without change to the decision above. The Founder's directions that bind its implementation, resolved by the Chief Enterprise Architect under the delegated authority of the same date (detail in `architecture/reference/components/professional-intelligence-ef-architectural-direction.md`):

1. **Structure and competence are separate.** Every one of the 41 DMA skills must export and validate (a hard gate in pull request E, not only for skills marked "export required"). A valid export is never evidence of instruction completeness or competence; the maturity inventory reports each skill's actual level.
2. **Existing instructions are reused.** The export body is the skill's existing L4 layer in the repository (about 45 drafts exist, not 2); a new layer is authored only where none exists or an objective check fails. No second manually edited skill library is created.
3. **The live second-provider run waits for the credential; nothing else does.** Deterministic exporter, validator, drift, loader and scripted-model parity work proceeds without it. R070 is never deferred or downgraded: its live two-provider row stays open and is reported as such until the Founder-arranged credential is used within the INR 5,000 cumulative cap.
