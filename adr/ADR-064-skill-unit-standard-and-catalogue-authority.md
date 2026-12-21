# ADR-064 — Skill Unit Standard For The DMA And Catalogue Authority: The Adapter Manifest Is The Source, The Business Platform Table Is The Admitted Copy (REQ-03)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211)  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (packs A, D; REQ-03; Founder decisions FD-13, FD-14)  
**Amends:** ADR-043 sections 1 (definition), 2 (catalogue), 5 (versioning); supplements ADR-035 (employment contract `skills[]` is unchanged)  
**Relates to:** ADR-051, ADR-059 section B (manifest source and binding), ADR-062, ADR-065, ADR-067  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md`

---

## Context

ADR-043 makes the Business Platform (BP) `skills` table the Skill Catalog: a skill has tools, providers, a DCM category, an intent
crystallizer, a CCT suite and versions (pinned at assignment). It has no prompt layers, no operations, no improvement loop and no
replay gate. ADR-059 section B makes the **adapter** serve an immutable manifest embedded in the admitted image digest; the highest
bound manifest version wins and an unknown version is a deployment defect. Two catalogues (the BP table and the manifest) would
drift. Verified 2026-12-10: the employment manifest carries operating cycles and work item types but no tool list; the DMA tool
list is planned as `src/digital-marketing-agent/contracts/tool-declarations.v1.json` (pack A, not yet present); the BP table is
specified in ADR-043 and the Group D pack defines `prompt_layers`.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-041** | The tools a skill may use are what its admitted version declares |
| **C-049** | A skill states plainly what it cannot do; the manifest carries the honest limits |
| **C-059** | The admitted copy is traceable to the admitted image digest |
| **C-062** | A layer text never carries a credential or personal data; observed content never enters L1 to L4 |
| **C-031** | This is an ADR; it cannot be self-accepted |

## Decision

### 1. One source, one copy

- **The manifest served by the adapter is the only authoring source** of a DMA skill unit. It is part of the admitted image, so it is
  immutable by digest (ADR-059 B.1). Mutable repository text is never read at action time.
- **The BP `skills` row is the copy admitted at assignment.** It is created by the Founder-authorized admission act of ADR-043
  (`POST /api/v1/skills`) **from the manifest read from the live adapter bound to the admitted digest**; the request names only
  agent type, version and digest. A free-form `definition` posted by hand is refused. The row stores `source = MANIFEST`,
  `manifest_digest` and the skill block as canonical JSON.
- **Drift is a deployment defect.** The deployment verification reads each bound skill block from the live adapter and fails on any
  difference from the BP copy or its digest (the same rule as ADR-059 B.3). PR resolves the skill from the BP copy at session open
  (ADR-043 section 3, unchanged) and verifies the digest equals the adapter descriptor's.
- A BP row without a matching manifest, or edited after admission, is invalid. Only `status` (DRAFT, PUBLISHED, DEPRECATED) changes.

### 2. The skill unit standard (adds to ADR-043 section 1)

A DMA skill block adds, to the ADR-043 fields, an **operating block** and a **layer references block**. For any skill that declares
tools through the loop (ADR-062) the operating block is required; for other skills it stays optional.

| Field | Content |
|---|---|
| `operations[]` | The domain operations (wire operations). The six phases observe, infer, explain, simulate, plan, improve are internal, never wire operations |
| `tools` per operation | From `tool-declarations.v1.json` carried **in the image** and referenced by its digest in the skill block; each tool marked `required` or `optional` |
| `requiredScopes` per operation and channel | Provider scopes (pack H H3); PR compares them with connection facts before invoking |
| `layers` | `L3` and `L4` by `name@version` (section 3). L1 and L2 are **not** named by the skill |
| `governedActions` | Includes `SKILL_COMPLETION` when the skill needs a model (ADR-065) |
| `baseline` and `goalLadder` | A goal is an improvement from a measured baseline, never an activity count (pack B3) |
| `improvement` | Predictions, results and lessons for the ledger (ADR-068); score shown only above the minimum data (60 days is a placeholder) |
| `billingComponents` | Thread Catalog component ids the skill may cause (ADR-066) |
| `replaySet` | Identifier and digest of the replay set (section 4) |

A contract test keeps PR admission and DMA's `ToolRequestBuilder` reading the same `tool-declarations.v1.json`.

### 3. Prompt layers L1 to L6: ownership and versioning

Layers are platform records in BP (`prompt_layers`, append-only, `DRAFT`, `PUBLISHED`, `RETIRED`; a published version is never edited; text
refused if it looks like a credential). Publication is Founder-only. A layer change is evidence (CE record) before it takes effect.

| Layer | Owner | Chosen by | Pinned by | Replay on change |
|---|---|---|---|---|
| L1 House rules | Founder (constitutional process) | **BP** (current published version) | Platform, not the customer; a customer cannot pin an older L1 | All DMA skill replay sets must pass before publish |
| L2 Marketing doctrine and voice | Founder | **BP** (current published version) | Platform | Same |
| L3 Domain pack | Domain owner (the Founder until one is named) | Manifest `name@version` | The skill version | The domain's skills' replay sets |
| L4 Skill prompt | Skill owner drafts; the Founder releases | Manifest `name@version` | The skill version | The skill's replay set, **released only after it passes** |
| L5 Customer context | Platform, per call | Built from stored facts | n/a | n/a |
| L6 This turn | PR | n/a | n/a | n/a |

**L1 and L2 are not the skill's choice.** The Group A schema (`LlmCompleteArgs`) currently requires `L1` and `L2` in the request; BP must
compose the current published versions and refuse any request whose L1 or L2 differs from them (`prompt_version_unknown`), so a skill
image cannot pin a weaker house-rule version. L5 holds quoted evidence in delimited sections and observed content marked untrusted,
never placed in L1 to L4.

### 4. Replay gate

A skill version, an L3 or L4 layer, an L1 or L2 layer or a rule set that changes what a skill emits **cannot be switched on** until its replay set passes in Docker with
fake providers. The replay set holds recorded or synthetic fixtures (never real customer data, ADR-068) with deterministic assertions:
output class and schema, no side effect, cost within the estimate, safety and policy outcomes, honest limitation where information is
missing. **Any deterministic failure blocks.** Quality scores and their thresholds are the Founder's; this ADR sets none. The report digest is stored
with the publish evidence and `replaySet` in the skill block. Switching on is a per-environment flag (`skill_version_enabled`). A minor skill version is a prompt-only change
(ADR-043 section 5, unchanged); a new tool or operation is major.

### 5. What does not change

ADR-043 sections 3, 4 and 6 (skill runtime in PR, assignment in the employment contract, crystallizer); the 4+1 mesh (no skill service);
the customer consent and pinned-version rules for upgrades, except that L1 and L2 are a platform floor outside pinning.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| BP table as the source, adapter reads it | The adapter would fetch authority at run time (a call from DMA, ADR-062), and the table can change without the image |
| Two sources kept in sync by convention | Drift is certain; ADR-059 already treats manifest mismatch as a defect |
| Layers shipped inside the image | Founder-owned layers could not change without a new image, and the platform could not guarantee L1 and L2 for every skill |
| The skill names L1 and L2 | Lets a skill image pin weaker house rules |
| Customer pins L1 and L2 | A safety floor cannot depend on a customer's upgrade choice |
| No replay gate (review by reading) | A layer change is a behaviour change; without a gate a regression reaches customers |

## Consequences

- One authoritative description of a skill; the BP table remains the customer-discoverable catalogue and the unit of assignment.
- The manifest schema gains `skillUnits` (a contract change for the Solution Architect). Image and catalogue release together.
- House-rule changes are platform-wide and gated by every DMA replay set, so a rule change costs a regression run.

## Implementation Prerequisites

1. Founder acceptance. 2. Solution Architect: manifest schema addition, `tool-declarations.v1.json` schema, `prompt_layers` and `skills` copy columns
   (`source`, `manifest_digest`). 3. Platform IT Expert: admission-from-manifest, drift check in deployment verification,
   `PromptLayerRegistry` and Founder-only publish. 4. Tests (Docker): manifest/BP drift fails; hand-posted definition refused; L1 or L2 mismatch refused; replay failure blocks publish; layer immutability;
   credential-looking text refused.
