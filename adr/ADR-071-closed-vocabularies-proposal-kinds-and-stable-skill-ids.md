# ADR-071 — Closed Vocabularies Of The DMA Mesh: Proposal Kinds (`AgentProposable`) And Stable Skill Identifiers (Follow-Up To REQ-03; Amends ADR-064)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211)  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW); C-036 (Skills are constitutional units)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (skill packs, waves 1 to 7; gaps WG3-3, WG4-1, WG5-5, WG5-9, WG7-4, WG7-11; batch 3 requests 3 and 4)  
**Amends:** ADR-064 section 2 (the skill block gains `catalogueCodes`, `prerequisites`, `proposalTypes`, scheme-qualified `legacyAliases`); closes the "closed proposal vocabulary" of WC174-R033 as a governed list  
**Relates to:** ADR-043, ADR-062, ADR-063, ADR-067, ADR-068, ADR-069, ADR-070; FD-3, FD-4, FD-23; REQ-12  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-3-2026-12-10.md`

---

## Context

Two closed lists decide what a DMA skill may say and be called, and the skill packs found both short or inconsistent. Verified 2026-12-10:

- `OperationVocabulary.Kinds.AgentProposable` in `src/business-platform/Services/AgentOperation/AgentOperationModels.cs` is `EVENT, PLAN_NODE, CONTENT, PROFILE_LABEL, FINDING, DIGEST, GOAL` ("closed, WC174-R033"); `PREDICTION` and `LESSON` are
  ledger kinds routed to the ledger (ADR-068 decision 7). The packs ask for kinds for an offer (WG3-3), a campaign brief (GCMP-3), a spend plan (WG5-5), customer messages, review replies, a hand-over, a lead transition and a
  contact fact (WG7-4), and use working names. Pack F names `MESSAGE_REPLY` and `CAMPAIGN_BRIEF` as artifact types.
- Stable skill ids: `STABLE_SKILLS` in `employment.py` holds three. The manifests under `src/digital-marketing-agent/contracts/` carry others, with `legacyAliases` that collide: skill 9 has two stable ids
  (`MARKETING_PERFORMANCE_AND_IMPROVEMENT` in the content manifest, `MARKETING_PERFORMANCE` in the CDE manifest); the CDE manifest gives the alias "Skill 12" to lead management, "Skill 13" to customer lifecycle,
  "Skill 15" to multi-location, "Skill 16" to creative optimisation and "Skill 18" to crisis communications, which are the catalogue numbers of conversion optimisation, competitive intelligence, email, lifecycle and
  agency. The solution contract section 4 says "legacy numeric labels are aliases only".

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-036, C-041** | A skill is a constitutional unit; what it may propose and be called is declared, versioned and admitted |
| **C-049** | A kind the platform cannot handle is refused plainly, never guessed |
| **C-023** | Every kind that can cause an external effect maps to an artifact and an exact-version approval (REQ-12) |
| **C-031** | This is an ADR; it cannot be self-accepted |

## Decision

### A. Proposal kinds: two levels, a closed list of kinds, a declared list of payload types

1. **A proposal has a `kind` and a `payload.type`.** The **kind** decides what the platform does (which route, which consumer, whether an artifact and an executor follow, which approval class). The **payload type** says what
   a skill put inside a kind. A new behaviour of the platform needs a kind; a new thing for an existing behaviour needs only a payload type.
2. **The closed list of kinds** (BP refuses any other with `DMA_PROPOSAL_KIND_UNKNOWN`):

| Kind | Route | What it is | Effect and approval | Enabled when |
|---|---|---|---|---|
| `EVENT`, `PLAN_NODE`, `CONTENT`, `PROFILE_LABEL`, `FINDING`, `DIGEST`, `GOAL` | owner item | Existing; unchanged | As today | Now |
| `PREDICTION`, `LESSON` | ledger | Expected range before acting; what was learned (ADR-068) | None; never on the calendar | Now |
| `MESSAGE_REPLY` | owner item then artifact | Answer to an inbound message, comment or review (channel and audience in the payload) | `PUBLIC_REPLY` or `DIRECT_MESSAGE`; both owner acts; 24-hour class | Executor flag on |
| `MESSAGE_OUTBOUND` | owner item then artifact | First message, follow-up, reminder, review request, feedback or referral ask, reactivation; email or template | `DIRECT_MESSAGE`; purpose-specific live consent; both acts; 24-hour class until the Founder names the email window; never a standing rule | Executor flag on |
| `OFFER` | owner item | An offer or price structure; on approval the platform writes it to `approved_offers`, the base of `offer.terms` | Advisory; the owner's figures only; 24-hour class unless the Founder names another | Now |
| `CAMPAIGN_BRIEF` | owner item | A brief across channels that other items follow | Advisory; 72-hour class (FD-4) | Now |
| `SPEND_PLAN` | owner item then artifact | A boost plan or creative rotation (`BOOST_PLAN`, `CREATIVE_ROTATION`) | `SPEND`; both acts; every change is a successor; never a standing rule | Dormant until the E3 flag, the Founder's acceptance of the boost memo and counsel CB-2 and CB-4 |
| `BOOKING_REQUEST` | owner item then artifact | A slot hold and optional payment request | `RESERVATION`, `MONEY_REQUEST`; both acts; 24-hour class | Dormant until the E4 flag and the merchant-account decision |
| `HANDOVER` | owner item and alert | "I must not answer this; here is what was said and the options"; mutes the thread | None; closed when the owner acts | With group J |
| `LEAD_TRANSITION` | lead case | A proposed target state from contract section 7.5; BP `LeadCaseService` validates and applies | Internal state only; illegal transitions refused | With group J |
| `CONTACT_FACT` | contact book | A fact the contact said, with provenance; the platform writes the field | Internal; the owner may correct or hide | With group J |

3. **Not admitted as kinds**: theme (`PLAN_NODE`, payload type `MASTER_THEME` or `THEME_LEVEL`), script (`PLAN_NODE`, `STORY`), profile-field change (`CONTENT`, `PROFILE_FIELD_CHANGE`), listing change (`CONTENT`,
   `LISTING_CHANGE_DRAFT`; the owner applies it; a kind only with a directory executor addendum), crisis statement (`CONTENT`, `HOLDING_STATEMENT`), website change (`CONTENT`, `SITE_CHANGE_PACKAGE`), media artifacts
   (`CONTENT`: `MEDIA_BRIEF`, `SKETCH`, `PREVIEW`, `FINAL_ASSET`, `BRAND_KIT_OPTION`, `PRINT_PLAN`, `PRINT_HANDOVER`), template draft (`CONTENT`, `TEMPLATE_DRAFT`), plan-change suggestion (`FINDING`,
   `PLAN_CHANGE_SUGGESTION`; the plan change itself is the owner's hire flow, never a proposal), audience plan (`FINDING`, `AUDIENCE_PLAN`, non-executable; no audience executor is admitted, ADR-069).
4. **Who governs additions.** A **new kind** needs an addendum to this ADR by the Enterprise Architect, the platform code in the same pull request as its consumer, the pack update by the Chief Solution Architect, and
   the Founder's acceptance whenever the kind is executable, spends, contacts a person, moves money or changes a public record. A **new payload type** is declared in the skill version's manifest (`proposalTypes[]`:
   kind, payload type, schema digest), validated by BP against the kind's schema, owned by the Chief Solution Architect for the pack and the skill owner, and switched on only after the replay set passes (ADR-064 section 4).
5. **Every executable kind is bound to an artifact** (one exact digest per platform, account and time, REQ-12 C2 and C5). A cross-post is two items. A batch tap from the digest records one `APPROVAL` and one
   `SCOPE_CONFIRMATION` per item (REQ-12 C6), never one record for several artifacts.

### B. Stable skill identifiers

6. **The stable id is the wire id of one deployable skill unit**: UPPER_SNAKE, 3 to 64 characters, unique across the union of all DMA manifests, and the `skill_id` of the BP copy (ADR-064). No other string resolves a skill.
7. **One catalogue skill, one stable id**, unless the skills share the measure family, the plan-depth entitlement, the readiness gate and the authority package and differ only by a channel; then they may share one id with
   `catalogueCodes` listing them and a required `channel` parameter. Different goal measure, different entitlement or different readiness means a separate id. Today only skills 4 and 5 share an id.
8. **Catalogue codes** (0, 1, 1b, 2, 4 and so on, from the skill data) are labels carried in `catalogueCodes[]`. They never go on the wire and are never aliases. A catalogue code maps to one stable id.
9. **`legacyAliases` are a read-only bridge**, written as `<scheme>/<label>` (for example `cde-v1/Skill 12`). An alias never resolves a skill. The loader refuses an unqualified numeric alias, an alias under two
   stable ids, and two stable ids for one catalogue code. Trial recipe keys, platform ids such as `WHATSAPP_BUSINESS` and package names are other namespaces and are never skill ids.
10. **An id is not changed in place once a relationship holds it** (ADR-043 section 5). A needed rename is a new id with the old one as an alias.
11. **The initial registry is the table in the companion record (section 3.4)**: 41 stable ids for the 42 catalogue skills. After acceptance the manifests are the only source (ADR-064); the record is not edited again.
12. **The skill block gains** `catalogueCodes`, `prerequisites` (`needs[]` and `anyOf[][]` of stable ids, read by the planner of ADR-070), `proposalTypes[]` and the scheme-qualified aliases. A package-gated skill (C, D, E of the
    solution contract) keeps its package gate; a package name is not part of the id.

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| A kind for every thing a skill proposes | Forty kinds and a state machine each; most differ only in content |
| Skills declare any kind they like | Breaks the closed vocabulary (WC174-R033) and C-049 |
| Keep numeric aliases as resolvers | Five collide with other skills' catalogue numbers today |
| Merge 10 and 10b, 9 and P1, or 7b and 7 into one id each | Different measure families, entitlements and readiness; one goal ladder per unit (ADR-064) |
| Split 4 and 5 | Same measure family (enquiries from a channel), same entitlement, same executor family, and an id that already exists in the code, the manifests and the contract |
| `MARKETING_PERFORMANCE` as the id of skill 9 | `MARKETING_PERFORMANCE_AND_IMPROVEMENT` is the one wired in the descriptor, the employment manifest cadence, the experience components and the goal templates |

## Consequences

- The skill packs name kinds from one list; wave 7 working names fold into `MESSAGE_REPLY`, `MESSAGE_OUTBOUND`, `HANDOVER`, `LEAD_TRANSITION` and `CONTACT_FACT`.
- Two manifests change (alias scheme, one id for skill 9, a new id for 10b) and the solution contract section 4 needs a clarification; none is applied by this ADR.
- Dormant kinds are recorded now so packs stop inventing names, and are refused (`KIND_NOT_ENABLED`) until their gates open.

## Implementation Prerequisites

1. Founder acceptance. 2. BP: the kind registry with route, class and enabled flag; refusal codes `DMA_PROPOSAL_KIND_UNKNOWN`, `KIND_NOT_ENABLED`, `DMA_PROPOSAL_TYPE_UNDECLARED`. 3. Platform IT Expert: manifest loader
checks (rules 6 to 9), schema additions. 4. Chief Solution Architect: pack and manifest changes of the companion record, section 4. 5. Tests (Docker): an unknown kind is refused; a dormant kind is refused; alias
collision fails the loader; a payload type not declared in the manifest is refused; a cross-post makes two artifacts.
