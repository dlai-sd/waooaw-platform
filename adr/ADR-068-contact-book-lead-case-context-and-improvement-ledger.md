# ADR-068 — Contact Book, Lead Case, Customer Context And Improvement Ledger: One Business Platform Aggregate Per Relationship, No Cross-Customer Pooling (REQ-07)

**Status:** ACCEPTED - Founder, 2026-12-21 (confirmed in conversation; the analysis was delegated to the office on 2026-12-10, WC-211)  
**Date:** 2026-12-10  
**Authority:** C-031 (No significant architectural decision without an ADR — LAW)  
**Deciders:** Yogesh Khandge (Founder, accepted 2026-12-21), Chief Enterprise Architect (INST-004)  
**Work Contract:** WC-211 (packs J, B, L; REQ-07; Founder decisions FD-20, FD-21, FD-22)  
**Depends on (soft):** ADR-057 (**PROPOSED**, not accepted) for the relationship key and isolation invariants; see decision 2  
**Relates to:** ADR-003 (tenant authority), ADR-044 (proof/payload split), ADR-051, ADR-052, ADR-053, ADR-062, ADR-067; C-034, C-048, C-049, C-056(5), C-063  
**Companion record:** `architecture/reference/components/dma-mesh-ea-batch-2-2026-12-10.md`

---

## Context

The mesh needs somewhere to keep a business's **own customers** (contacts, conversation threads, consent), each enquiry's progress (lead case), what the platform
knows about the business (context) and what the agent predicted against what happened (improvement ledger). Verified 2026-12-10:

- The lead aggregate is specified: section 7.5 of the accepted demand, search and lifecycle contract defines `LeadCaseVersion`, legal states (`CAPTURED` … `UNKNOWN_OUTCOME`), seven
  human-takeover classes and the rule that DMA never makes price, legal, clinical, inventory, eligibility, credit or service guarantees. `digital_marketing/lead_management.py` codes it as pure semantics but its
  `LeadState` lacks `ACKNOWLEDGEMENT_PENDING`, `ESCALATED`, `EXPIRED`, `NURTURE_PENDING`, `FAILED`, `OUTCOME_UNKNOWN` and has `EXISTING_CUSTOMER`, which the contract does not list. **The contract governs.**
- Owner-side **storage** of contacts, threads and consent does not exist; BP has guest and owner journeys only (`WhatsAppGuestSessionService`, `VisitorConversationService`, `VisitorLeadPurger`).
- Customer context is mostly built inside the Agent Operation (`ProposeAsync`, item `Origin`, `SourceRef`, `Confidence`, author states); the real-work timeline and outcome trace (DC-4, DC-5) are the base for results.
  The improvement ledger has no code.
- ADR-057 (workspace per relationship) is PROPOSED. ADR-053 binds WAOOAW's **own** WhatsApp numbers per environment to owner and guest conversation; a business's number for its end customers is not covered (the partner route is parked).
- Google limits stored derived data to 30 days; C-056(5) gives 90 days after termination for ad data; counsel is not engaged.

## Constitutional Basis

| Claim | Application |
|---|---|
| **C-034 / AD-004** | One customer's data is isolated from another's at platform and database level |
| **C-048** | No use of one customer's data to benefit another or WAOOAW at the owner's expense |
| **C-063** | Store only what the declared skills need; identities hashed and masked |
| **C-049** | Honest limitation: missing data is unknown, never guessed; a goal is an improvement from a baseline |
| **C-056(5)** | Ad data is the customer's; 90 days after termination unless she consents |
| **C-023 / ADR-044** | Evidence is append-only; proof and payload are separate |

## Decision

1. **A new Business Platform aggregate, the Contact Book, per relationship.** It holds `contacts`, `contact_identities`, `threads`, `consent_entries`, `merge_proposals`, `lead_case_versions`, plus the
   improvement ledger (`predictions`, `results`, `reconciliations`, `lessons`) and `observation_facts`. Every row is keyed by `(tenant_id, relationship_id)` under row security with restricted roles
   and transaction-local tenant context (ADR-003). No cross-relationship query path exists.
2. **Beside the workspace, not inside it, and not a projection of it.** The workspace (ADR-057) is about the employment relationship between the owner and the professional; the Contact Book is about **third parties**: the
   business's customers. Different data subjects, retention and consent. Putting them in the workspace would expose end-customer personal data to every workspace projection. **Dependency stated:** ADR-057 is
   PROPOSED. This ADR needs only the relationship key from the admission transaction and ADR-057's isolation invariants (rule 5), which ADR-003 and ADR-051 already imply; acceptance of this ADR does not require ADR-057's
   acceptance, and a rejection or amendment of ADR-057 does not change the Contact Book. If ADR-057 is accepted, the workspace may show **counts and hand-over cards** as an owner-audience projection, never contact bodies.
3. **Conversation tables are not shared.** Owner and guest conversations (ADR-051, ADR-052, ADR-053; the conversation core) keep their tables and ids. Contact threads are Contact Book rows with different ids. They share only
   transport: the channel receiver routes by the identity's role. **WAOOAW's own per-environment numbers (ADR-053) are never an end-customer channel.** No live end-customer channel is connected under this ADR; an end-customer
   transport (the business's own number or page, partner route, Meta and Google reviews) needs its own transport decision first. Until then the receiver is built against a fake channel and the synthetic harness.
4. **Lead case follows contract section 7.5 exactly.** BP `LeadCaseService` owns the state machine; DMA only **proposes** transitions. First task: align `LeadState` to the contract. The seven takeover classes always force
   `HUMAN_TAKEOVER`; the prohibited commitments are never made; a price quoted comes only from the owner's approved list (ADR-067 `offer.terms`). Every contract state maps to a thread state; a thread belongs to a contact, a lead
   case to an enquiry.
5. **Contacts, identities and merge.** A contact is created from the first inbound message with channel identity, source tag and language; the first consent entry covers **replying to that enquiry only**, not marketing. Identities are
   stored as **keyed hashes plus a masked form**; the key is **derived per relationship** (from the environment key in Key Vault, ADR-014), so the same phone number in two relationships yields different hashes and cannot be
   matched across customers. Contacts merge automatically only when the person typed the link herself (D11); other evidence yields a proposal the owner confirms; conflicting evidence keeps contacts apart. Each contact field carries
   `SAID`, `OBSERVED`, `INFERRED` or `OWNER`. When the owner types in a thread, it is `MUTED_BY_OWNER` before DMA's next reply is accepted. STOP revokes marketing for the contact within minutes.
6. **Retention (FD-21, COUNSEL to confirm).** Per customer: **life of the relationship plus 90 days**, then erased. **Raw Google-derived content at most 30 days**; derived numbers keep their date and source and are retained with the
   ledger. Every Google-derived fact and number carries `google_derived: true` and its retention, so a counsel answer that says no is a **purge by tag**, not a migration; a derived number must not allow reconstruction of
   raw content (no review text, no photo reference). Place identifiers are kept as the provider permits. Erasure on request removes or anonymises the contact, its threads and consent history except what law requires, and writes
   a deletion record. **A minimal suppression entry (keyed hash, channel, date) survives erasure while the relationship lives**, so a STOP is never forgotten (COUNSEL to confirm).
7. **Ledger rules.** DMA writes what it expects; the platform writes what happened; the difference is the lesson. Predictions are ranges with a confidence, written before acting (`PREDICTION` and `LESSON` are proposable
   kinds routed to the ledger, not the owner's calendar). A result needs a work item and an evidence id and has `derivation` `INDEPENDENT`; an `AGENT_STATED` value never reconciles (DC-5). Reconciliation and the improvement score are
   computed, never supplied; below the minimum data (60 days, a placeholder) the answer is `not_enough_data`. **Append-only** in normal operation (no update); the only deletions are the retention purge and erasure, each with a deletion
   record. The ledger holds numbers and metadata; any free text sits in a separate, erasable operational store (ADR-044 proof/payload split).
8. **No cross-customer pooling, as an architecture rule.** Each skill learns only from the customer's own results and public sources. Not pooled, **not even anonymised or aggregated**, for benchmarks, lessons, prompt examples,
   replay sets or any model improvement. Benchmarks come from public sources only, with source and date. Replay and test fixtures are synthetic or consented, never one customer's real data. Operational telemetry (latency, errors, cost per
   tenant) is not customer content and is not affected. A test fails any query or job that reads two relationships without an explicit per-relationship loop.
9. **Context writes.** Observed facts (ADR-063 observation) are written by the platform, not by DMA; DMA proposes `FINDING` or `PROFILE_LABEL` that cite them, with `payload.provenance` required (`DMA_PROVENANCE_MISSING` otherwise). Saying a fact twice
   stores both side by side. The owner can correct, hide or confirm (existing Agent Operation rights).

## Rejected Alternatives

| Option | Reason rejected |
|---|---|
| Contacts and threads as a projection of the workspace | Third-party personal data in a surface designed for the owner relationship; ADR-057 rule 2 forbids a projection to hold truth |
| Reuse the owner conversation tables for contact threads | Different subjects, consent and retention; ADR-051/052 own one conversation per relationship |
| A shared contact graph across customers (dedupe, benchmark) | Conflicts with C-034, C-048, C-056(5) and the Meta and Google terms; pooling "anonymised" data is still pooling |
| Plain unsalted identity hash | Matches a person across relationships |
| Keep derived Google numbers for ever without a tag | An unreversible retention choice if counsel disagrees |
| Mutable ledger | Predictions could be edited after results are known |
| Wait for ADR-057 | Blocks groups J, B, L for a dependency that is soft |

## Accepted amendment (2026-12-27)

Amendment 1 (lesson storage, reconciliation chain, goal matching, consent and observation metrics; amends decisions 7 and 9) was accepted by the Founder on 2026-12-27: `adr/ADR-068-amendment-1-learning-ledger-payload-storage-and-reconciliation.md`. Where it differs from the text above, the Amendment controls.

## Consequences

- Groups J, B and L can start (slice S2 onwards) on a fake channel once accepted.
- A STOP outlives erasure through a minimal hashed entry; this is the one place the aggregate keeps a trace of an erased person, pending counsel.
- No benchmark from our own customers: comparisons rely on public sources and the customer's own history, which weakens early "how do I compare" answers (honest `not_enough_data`).
- A new set of tables with row security, migrations and a purge job to build and prove.

## Implementation Prerequisites

1. Founder acceptance. 2. Counsel (via the Founder): DPDP roles (whether WAOOAW acts for the business as processor), consent wording, retention and erasure with the suppression entry, Google derived-data terms.
3. Platform IT Expert: migrations (append-only), RLS, `ContactAggregate`, `ThreadService`, `ConsentLedger`, `LeadCaseService`, receiver and fake channel, ledger services, purge job.
4. Tests (Docker): lead enum equals the contract; cross-relationship reads refused; per-relationship hash differs; merge rules; STOP latency; erasure leaves only the suppression entry; ledger update refused; `google_derived` purge by tag; the no-pooling scan.
