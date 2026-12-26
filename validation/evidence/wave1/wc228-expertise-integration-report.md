# WC-228 dynamic professional expertise: integration report

**Authority:** Founder direction "Complete dynamic professional expertise integration" and the clarification that keyword matching must not be the exclusive discovery mechanism. **Not done, by instruction:** no paid call, no publication or promotion of any draft, no Demo deployment or activation. B8 reserve (INR 60) and all earlier evidence are untouched. A3, A5, A12, B8 and C7 stay OPEN and this candidate is **not qualified**; nothing here shows how a live model behaves with it.

## 1. What was missing, and what now works

Before: the reasoner received a compact skill line (at most 600 characters) and the generic domain layer. Each skill's own instruction layer was used only when the skill itself ran, and was mostly an execution contract. Now, for a professional that declares it:

| Step | How | Where |
|---|---|---|
| Admit | The professional's index (`skill-expertise.v1.json`) lists the assets, each pinned by digest and review status | `intelligence/skill_expertise.py` |
| Discover, route 1 (head start) | The platform pre-loads the few skills the turn's signals point at: confirmed goals and the goal reading, the owner's latest words, what the owner said earlier, what the platform knows of the business, and unverified prerequisites | `ExpertiseIndex.shortlist` |
| Discover, route 2 (the reasoner's own judgement) | Every other consultable skill is offered as a catalogue (`expertiseAvailable`: skill and what it is for). The reasoner names what it needs in `needsExpertise`; the platform returns that guidance and the reasoner answers again, once, in the same turn | `EmployedModelPort._ask`, `ExpertiseIndex.fetch` |
| Apply | The guidance is a member of the next reasoning request (`expertise`), advice only | `reasoning_contract.py` |
| Record | Each turn records skill, layer, digest, review status, execution word and why it was consulted, never the text | `EmployedOutcome.expertise_consulted` |

## 2. Answers to the clarification

| Question | Answer |
|---|---|
| Is keyword matching the only way expertise is chosen? | No. Topic words are one weighted signal of the shortlist (owner's latest words), beside goals, goal reading, earlier conversation, business facts and prerequisites. The shortlist can only add guidance, never withhold it. The reasoner can request any consultable skill itself, so a paraphrase that names no skill and matches no topic is still discoverable. |
| Does selection consider objectives, business context and history? | Yes: goal skill and goal words, the goal reading and plan, the owner statements the history selector carried, and the platform's known facts of the business. Only the owner statements the history selector chose are seen, not the whole transcript. |
| Can the reasoner identify and request expertise in the same interaction? | Yes, once per turn, within the same reservation. The second call is estimated and charged like any other and is skipped if the allowance does not cover it; a name not on the catalogue, or already loaded, is ignored and costs no call. |
| Does recommend-only block consultation? | No. Any admitted skill is consultable whatever its `execution` word (including recommend-only, needs-prerequisites and not-implemented); the skill's view, eligible capabilities and every gate are identical with and without guidance (tested). |
| Is the three-skill limit permanent? | No. It is a default in the professional's own index (`limits.maximumSkills`, separate `maximumRequested`, `maximumCharacters`), changeable without code; a safety ceiling of 12 skills and 4,000 characters backs it. Tested at 3, 5 and clamped at 99. |
| Do tests show semantic discovery on paraphrases with no skill names? | They show the **mechanism**: a paraphrase that names no skill and matches no topic gets no pre-loaded guidance, the catalogue is offered, the scripted stand-in model names a skill, and that skill's guidance is in the next request. The stand-in chooses by an explicit rule, so **how well a real model understands a paraphrase is not shown** and needs a live run, which is not authorised. |
| Does retrieved expertise reach the next reasoning request? | Yes: the second request carries the asset text and no longer lists that skill in the catalogue (tested, including the per-call log). |

## 3. Expertise assets (item 2)

**Review of the six instruction layers** (customer profiling, listings and citations, website development, paid media, account setup and health, lead sources): they are **predominantly execution contracts**: role, evidence rules for generated JSON, operations, output contracts, refusals and examples. Some constraints are useful (never ask for a login, the owner applies changes by hand) but none carries domain procedure: what to check, in what order, what to avoid. Loading them whole would also push output-format instructions into a reasoner that has its own decision format.

**What was done:** each of the six now has a clearly delimited `## EXPERTISE` section (700 to 1,200 characters) in its existing layer file, and only that section is ever read. The sections are practitioner guidance (no figures, no guarantees) written by PIT from the layers' own rules and general local-business practice. **They are DRAFT_NOT_REVIEWED, not domain reviewed, and nothing is published or promoted.** The existing review mechanism was used: the skill export index (`agent-skills-export-index.v1.json`) was regenerated with `scripts/export_agent_skills.py --index-write`, so the six changed layers show as changed for review.

**Gating:** the committed declaration has `expertise: off` and `expertiseStatuses: []`. A draft is consulted only when a professional's declaration both switches expertise on and lists `DRAFT_NOT_REVIEWED`. The evaluation does this explicitly (`--expertise`); nothing else does.

**The `digital_marketing_expertise` discrepancy.** Finding: none of the three L3 versions is applied anywhere. `@1`, `@2` and `@3` are all prepared SQL files outside the init chain, awaiting a Founder decision, and the skill manifest declares `@1`. The evaluation composed `@3`. Real employment composes whichever L3 the engagement pinned at hire, and with none published and pinned the reasoner receives only its L4 layer. So today the evaluation's domain layer is not what an engagement would get. Not changed: publishing or pinning is the Founder's decision. The run header now records the L3 file used. **Decision needed before Demo:** publish and pin one L3 (`@3` is what was measured) or re-measure with the one that will be pinned.

**Domain packs.** All four packs are `NOT_APPROVED` at pack level; dental (6) and general (4) hold known benchmark items, restaurant and beauty hold none. They can participate through the same index: an approved pack file listed as an additional admitted asset, read generically by digest and approval status, with the trade named only in the professional's data. Not built, because no pack is approved and nothing would load.

## 4. Preserving a useful response when a plan is rejected (item 3)

A `PLAN` refused only for its structure (`SKILL_PLAN_INVALID`, `SKILL_PLAN_CONFLICT`) is given back as plain advice, through the existing conversational mechanism, after the refusal:

1. the sentences that name a skill the sequence check found invalid are removed;
2. a sentence that only leans on a removed one ("Then ...", "This ...", "It ...") is removed with it, and a lead-in that introduced removed items (ending in a colon) is removed;
3. what remains is given back only if it ends as a whole sentence, is at least 40 characters and is at least a quarter of what was written; otherwise nothing is salvaged, as before;
4. the result is a `WAIT` with no plan node, skills or capability, and passes the same text gate, linter and policy as any step. Unsafe wording is refused (tested: a guarantee sentence is not forwarded) and the downgrade is recorded as `PLAN_DOWNGRADED_TO_ADVICE`. Reasons other than the plan's structure leave the refusal in place.

The layer also asks the model to write `text` so the advice stands if the plan is declined. **Limit:** coherence is by rule (sentence boundaries and leading words), not by understanding; it was checked on realistic examples and on fragments, not on live output.

## 5. Evaluation (item 4)

`classify_turn` records separately, per turn and per conversation: **understanding** (skills the customer was told about, in the reply; a lower bound, since only a skill's full name is recognised), **structured selection** (ids in the decision), **expertise consulted**, **plans accepted**, **plans downgraded to advice**, **execution proposed** (a capability proposed and accepted; execution itself is the platform's step and never performed here) and **response received**. The mechanical supplement adds `proseNamedAnAcceptableSet` and `proseNamedAForbiddenSkill` beside the structured flags and never merges them. A missing structured identifier is not read as missing understanding.

## 6. Evidence

| Check | Result |
|---|---|
| New deterministic tests (`test_wc228_expertise.py`) | 29 passed: assets and digests, fail-closed index, consultability for every execution word, six signal cases (goal only, earlier conversation, business context, latest words, prerequisites, no signal), bounds, catalogue for a paraphrase, the reasoner's request and the guidance in the next request, once-only and unknown requests, switch off, no authority change, refusal of a capability that cannot run, salvage coherence and safety, layer, pin, loader, Dockerfile, evaluation layers |
| Local Docker run of the runner on a PIT dev case, expertise on (`wc228-expertise-dry-run.jsonl`) | complete; guidance consulted and recorded per turn; scripted transport, no spend |
| Business Platform (full, with Postgres) | **7,543 passed, 0 failed** (+1: `@12` goal-led pin, refused unless an active goal exists) |
| professional-runtime | 2,664 passed, 11 skipped, 1 expected failure |
| professional_evaluation | 585 passed |
| Digital marketing agent | 1,558 passed (after regenerating the export index with the existing tool) |
| Safe-fetch worker | 94 passed |
| Architectural separation | 245 paths classified, 0 unclassified, 0 couplings; no reusable core names a profession or skill (tested); the Dockerfile exception was extended in words only |
| `ruff` | clean on changed files |

## 7. The candidate

`professional_reasoner@12` (unpublished; v11 plus the `expertise`, `expertiseAvailable` and `needsExpertise` description and the "plan text stands alone" sentence), BP pin `@12` (with `@10` and `@11` kept for rollback), `needsExpertise` added to the decision shape. Attestation: `wc228-candidate-attestation-expertise.json` (reasoner `@12` digest `25b5eba1...`); adapter digest `e9c72316...`. The two earlier attestations are unchanged.

## 8. Cost, limits and rollback

- **Cost:** the catalogue adds about 160 characters per consultable skill to every request (about 1 KB now, about 6.5 KB at 41 skills); shortlisted guidance adds up to 1,800 characters per skill (default 3); a reasoner request adds one reasoning call on that turn only. None is measured on a live model.
- **Not shown:** whether a real model requests the right expertise, applies it well, or improves the C7 results. The expertise text itself is unreviewed. The in-turn request is answered once, on the first reasoning request only (a repair that asks again is not answered). `PLAN` remains a proposal that nothing executes.
- **Rollback:** leave `expertise` off (the committed state) or set the goal pin back to `@10` or `@11`; the contract additions are optional members and the salvage only acts on a refusal that would otherwise have been silent.
