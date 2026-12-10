# DMA Skill Pack: Template And Rules

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-skill-pack-template.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (exception 6) |
| Status | **CANDIDATE.** Documentation only; authorizes no implementation |
| Reader | Platform IT Expert (INST-010), who builds each skill from its section without asking a question |
| Why | The 13 mesh packs say how DMA and the platform talk. None says what a skill does. A skill section does: its operations, the tools it asks for, what it proposes, how it improves, and one test per requirement |
| Source of the skill facts | `strategy/dma-brainstorm/skills-data.js` (`INV`, `NEEDS`, `USES`, `FULL` for skill 0), `skills-full-a.js` to `skills-full-d.js` (`FULL` for the others), and the walkthrough pages. The skill data is the Enterprise Architect's; a skill section **carries it over, it does not redesign it** |

## 2. What A Skill Is, In The Mesh

A skill is a set of **domain operations** the Professional Runtime invokes on the DMA image. Inside an operation DMA works in the loop **observe, infer, explain, simulate, act, improve** (90 percent AI, 10 percent structure). Those six are internal phases, never wire operations. DMA asks for anything it needs through the nine closed tools of pack A (`context.read`, `ledger.read`, `observe.read`, `llm.complete`, `media.estimate`, `media.render`, `policy.check`, `credit.estimate`, `contact.read`) and returns **proposals with empty side effects**. The platform stores a proposal as a suggestion item (`ProposeAsync`), the owner approves it, and any doing is a platform executor, never DMA.

## 3. Rules Every Skill Section Obeys

1. **Carry over, do not redesign.** Every outcome, baseline, goal measure, ladder rung, guard rail and prompt in the section comes from the skill data. Where the data and the code disagree, say so and raise it; do not choose silently.
2. **Honest sources.** Observation uses only the sources of the mesh pack C section 4 that are buildable: `youtube.public`, `instagram.connected_media` (after the Meta scope step), `google.place_public`, `site.audit`. Sources marked unverified or needing an outside gate (`facebook.page_public`, `instagram.public_profile`, `competitor.public`, `meta.ad_library`, `search.local_results`, `google.business_profile`, `meta.page_insights`) are **not selectable**; a skill that wants them states what it can say without them and answers "not enough information" for the rest. No scraping behind or around a login.
3. **Evidence first.** No claim without evidence from a tool result or the owner's own words. Each fact carries its provenance (`OWNER_SAID`, `OBSERVED`, `INFERRED`) and a date. Thin evidence reads "not enough information", never a low score by default.
4. **Propose, platform executes.** `sideEffects` is empty. A skill never sends, posts, pays, stores a credential or writes an observed fact.
5. **One voice.** Owner-facing text follows the profiling tone (warm plain words, one objective question at a time, reflect what was observed first, never ask what can be observed, say what is unknown).
6. **Every skill ends in Improve.** It records a **prediction** (a range with confidence and horizon) before it acts, reads the **result** back from platform events, and states "not enough data" where the ledger is too thin (pack L).
7. **No rupee amount, limit or allowance** in a skill. Costs are named units (a `credit.estimate` of units) priced in the Thread Catalog.
8. **Prompts are pinned layers** (`L3` domain layer, `L4` skill layer, version-pinned) chosen by the platform. A skill never sends a free-form system prompt.
9. **One test per requirement**, with its Docker location. Replay scenarios come from the fixtures under `tests/fixtures/dma-mesh/` (mesh start-here section 7).
10. **Owner-facing output is an `OwnerMessage`, never prose.** A skill returns `observed[]`, `unknown[]`, `ask` (zero or one question), `nextStep`, `options[]` and `evidenceRefs[]`; the platform conversation layer (pack O: router, composer, voice linter, journey planner, language service) composes the words in one voice and her language. Each skill section states what its `OwnerMessage` carries per operation and has one requirement that it returns the closed structure.
11. **Executors are not in the skill.** A skill that needs something done (post, send, reply, book, pay, boost) returns a proposal and names the executor it needs; if the executor has no pack yet, the requirement is blocked and the gap names the missing executor pack.
12. **Release order.** A skill is released when the platform groups it needs and the skills it depends on are ready (the sequencing decision, section 9). The section's header states its release step and contract.

## 3a. Requirement Identifier

`SK-<SKILLID>-R###`, for example `SK-1B-R004`, with the skill id upper-cased (`SK-P9-R001`, `SK-TH-R003`). Each skill section has 8 to 14 rows. Identifiers are unique across all skill packs.

## 4. The Section Of One Skill (every heading, in this order)

```
### Skill <id>: <name>

Header table: family; plan depth Starter / Runner / Winner; status today (from the data); readiness gate (from the data);
platform step at which it is ready and the groups it needs (from the sequencing analysis table); domain skill id on the wire
(UPPER_SNAKE; existing ids for skills 0, 1 and 2, otherwise a working name marked "proposed").

#### 1. Owner outcome and goal
One sentence (from the data) and the goal measure, baseline and ladder (from the data, unchanged).

#### 2. Operations
Table: operation (domain name) | what it does | internal phases it uses | tools it asks for | proposals it returns.
Mark each operation "exists" (found in digital_marketing/adapter.py OPERATIONS) or "new".

#### 3. Observation
Table: what the data says it observes | source id | status (buildable now / needs outside gate / owner said) | what the skill says when it cannot observe.

#### 4. Inference and prompts
What `llm.complete` is used for, the tier (`local`, `mid`, `frontier`), the layers (`L3` domain, `L4` skill) as pinned ids, and the prompt text carried over (name the data field; do not paste more than the role and the goal sentence).

#### 5. Proposals
Table: proposal type | fields | provenance rule | what the owner approves | what the platform does after approval (named existing seam, or "nothing yet: needs executor <group>").

#### 6. Improve
The prediction (range, confidence, horizon) recorded before acting; the result events it waits for; cadence; the experiments; what it keeps; the "not enough data" rule.

#### 7. Guard rails
Each guard rail of the data, and where it is enforced (ProposalGuard, policy check, evidence rule, platform).

#### 8. Cost
The named credit units each operation estimates (no rupee value).

#### 9. Replay scenarios
2 to 4 scenarios from the journey rows of the data: fixture file name, the tool results it feeds, the proposal expected.

#### 10. Requirements
| ID | Requirement | One test and where |
Rows SK-<ID>-R001 to R0nn.

#### 11. Gaps and open decisions
What cannot be built or said yet, with the owner of the decision. Never fill a gap with an invented fact.
```

## 5. What The Wave File Also Contains

A wave file `dma-skills-wave-N-pack.md` has: a record control table; the list of skills with the platform step; a **shared services** table (what the wave's skills share: one observation source, one prompt layer, one proposal shape) so the implementer builds it once; the skill sections; a requirement count table; and the stops.
