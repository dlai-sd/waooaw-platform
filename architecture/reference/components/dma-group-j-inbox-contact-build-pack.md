# Group J Build Pack: Unified Inbox, Contact Record And Lead Case

## 1. Record Control

| Field | Value |
|---|---|
| Document | `architecture/reference/components/dma-group-j-inbox-contact-build-pack.md` |
| Authoring office | Chief Solution Architect (Office 05) |
| Work Contract | WC-211 (batch 2, pack J) |
| Status | **CANDIDATE FOR FOUNDER REVIEW.** Documentation only. No implementation, channel connection or customer traffic is authorized |
| Reader | Platform IT Expert (INST-010) |
| Parent documents | [dma-platform-mesh-reference.md](dma-platform-mesh-reference.md) section 11; [dma-mesh-decision-record.md](dma-mesh-decision-record.md) FD-19, FD-20, FD-21, FD-22; DMA demand and lifecycle contract section 7.5 (lead and conversion aggregate); packs I, N, B and L; C-048, C-063; DPDP consent and erasure duties |
| Decisions applied | 2026-12-10, from the Enterprise Architect batch 3 and Business Architect batch 2 records ([EA batch 3](dma-mesh-ea-batch-3-2026-12-10.md) item 9, sections 3.2 (e), 3.3, 3.8; ADR-069, ADR-071, PROPOSED, taken in the Founder's role pending his confirmation). Requirements: 22 (GJ-R001 to GJ-R013, GJ-R020 to GJ-R028) |

## 1a. Updates After The Office Sessions (2026-12-10, batch 3)

| # | Change | Source |
|---|---|---|
| U1 | Binding record is **ADR-068** (PROPOSED, Contact Book). The thread-to-lead-state mapping must cover **every** state of contract 7.5; any state without a mapping is a design stop, not a default | EA batch 2 |
| U2 | The identity hash key is derived **per relationship**, not per platform. A suppression entry **survives erasure** (it stores the hash only, so the customer's stop is never forgotten) | ADR-068 |
| U3 | WAOOAW's own ADR-053 WhatsApp numbers are **never** an end-customer channel | ADR-068 |
| U4 | ADR-057 (end-customer consent) is a soft dependency and is still PROPOSED | EA batch 2 |
| U5 | Add requirements GJ-R020 to GJ-R022 | this update |
| U6 | **Lead states: the contract governs, the code aligns** (the first task of this pack). The contract lists 27 names; `LeadState` in `lead_management.py` has 22. Add the six missing states; remove `EXISTING_CUSTOMER` (a fact of the contact, not a stage of an enquiry; if the Business Architect wants it as a state the contract is amended first); remove the transitions the code allows and the contract does not (`CAPTURED` to `ACKNOWLEDGED` directly; `QUALIFIED` to `BOOKING_PENDING` and to `NURTURING`); the takeover class machine value is `UNSUPPORTED_DOMAIN`; **keep both outcome names and do not merge them** (`OUTCOME_UNKNOWN` is operational: what the routing or booking step did cannot be proven, reconcile and never retry blind; `UNKNOWN_OUTCOME` is commercial: the enquiry ended and nobody knows whether it was won); until the contract lists exits, `ESCALATED`, `EXPIRED`, `FAILED`, `HUMAN_TAKEOVER`, `NEEDS_INPUT`, `UNQUALIFIED` and `OUTCOME_UNKNOWN` allow none. The exits the Enterprise Architect **recommends** (not decided: for the contract owner and the Business Architect to confirm) are in the record, section 3.8 | EA batch 3 items 9, 21, 23, section 3.8; ADR-068 decision 4 |
| U7 | **Bookings are stored in the Contact Book** (ADR-068), per relationship, under the same row security, retention (life of the relationship plus 90 days), erasure and no-pooling rules: `booking_holds` with one live hold per owner and slot by database constraint and an opaque payment reference. A minimal record of what was booked, not a booking product: no calendar, no staff scheduling, no rules engine; the owner's own calendar is not integrated at launch | EA batch 3 item 9, section 3.2 (e); ADR-069 decision 7 |
| U8 | **Routes for three proposal kinds** with this group: `HANDOVER`, `LEAD_TRANSITION`, `CONTACT_FACT` (section 5.2) | EA batch 3 item 9, section 3.3; ADR-071 |
| U9 | Add requirements GJ-R023 to GJ-R028 and amend GJ-R001 and GJ-R020 | EA batch 3 item 9 |

| ID | Requirement | Test and where |
|---|---|---|
| GJ-R020 | Every one of the 27 lead states of contract 7.5 has a thread mapping (section 3), tested by enumerating the state list | mapping test, Docker |
| GJ-R021 | The same person across two relationships produces two different hashes | hashing test, Docker |
| GJ-R022 | Erasure removes the contact and keeps the suppression entry | erasure test, Docker |
| GJ-R023 | `booking_holds` lives in the Contact Book per relationship with the same row security, retention and erasure; the database refuses a second live hold for one owner and slot; the payment reference is opaque | BP data test with PostgreSQL in Docker |
| GJ-R024 | A `HANDOVER` proposal creates an owner item and an alert and mutes the thread (`WAITING_OWNER`) before the next DMA reply is accepted; it is closed when the owner acts | thread and proposal route test, .NET Docker runner |
| GJ-R025 | A `LEAD_TRANSITION` proposal is validated by `LeadCaseService` against contract 7.5: a legal target is applied, an illegal one is refused, and the route writes internal state only | `LeadCaseService` test, .NET Docker runner |
| GJ-R026 | A `CONTACT_FACT` proposal is written by the platform into the contact field with provenance; the owner can correct or hide it; no other route writes a contact field | contact aggregate test, .NET Docker runner |
| GJ-R027 | `LeadState` has the 27 names of contract 7.5, no `EXISTING_CUSTOMER`, a transition the contract does not list is refused (including `CAPTURED` to `ACKNOWLEDGED`, `QUALIFIED` to `BOOKING_PENDING`, `QUALIFIED` to `NURTURING`), `OUTCOME_UNKNOWN` and `UNKNOWN_OUTCOME` both exist with the meanings of U6, and the takeover class machine value is `UNSUPPORTED_DOMAIN` | `lead_management` tests, Python Docker |
| GJ-R028 | A state the contract lists no exit for (`ESCALATED`, `EXPIRED`, `FAILED`, `HUMAN_TAKEOVER`, `NEEDS_INPUT`, `UNQUALIFIED`, `OUTCOME_UNKNOWN`) allows no transition until the contract lists exits | `lead_management` transition table test, Python Docker |

## 2. The Finding That Shapes This Pack

The lead case is **already specified and its rules already coded**; the mesh must reuse them, not invent a thread model.

- **Specified:** section 7.5 of the accepted C/D/E contract defines `LeadCaseVersion` (source and campaign, consent and channel
  permissions, identity confidence, duplicate group, qualification and routing rules, owner, booking or handoff route, suppression,
  evidence) with the legal state machine, the cases that **require human takeover** (sensitive, disputed, high-value, complaint,
  apparent-minor, unsupported-domain, outside-authority) and the rule that DMA never makes a price, legal, clinical, inventory,
  eligibility, credit or service guarantee.
- **Coded as pure semantics in DMA:** `src/digital-marketing-agent/digital_marketing/lead_management.py` has `LeadState`,
  `TAKEOVER_CLASSES`, `PROHIBITED_COMMITMENTS`, `LeadCaseVersion`, a signed idempotent `WebhookInbox` and
  `require_contact_allowed(consent_current, suppressed, commitment)`.
- **Not built anywhere:** the owner-side **storage** of contacts, threads and consent for a business's own customers. Business
  Platform (BP) has guest and owner journeys only (`WhatsAppGuestSessionService`, `VisitorConversationService`, `VisitorLeadPurger`).

**Discrepancy to fix first.** The coded `LeadState` enum lacks states the accepted contract lists (`ACKNOWLEDGEMENT_PENDING`,
`ESCALATED`, `EXPIRED`, `NURTURE_PENDING`, `FAILED`, `OUTCOME_UNKNOWN`) and has one the contract does not list (`EXISTING_CUSTOMER`).
**The contract governs, DECIDED 2026-12-10 (Enterprise Architect, record section 3.8; update U6).** The first task of
this pack is to align the enum and the transitions to section 7.5 (GJ-R001, GJ-R027, GJ-R028).

## 3. Model: Four Objects And How They Map

| Mesh object | Repository base | Meaning |
|---|---|---|
| **Contact** | New (BP) | One real person across channels: identities per channel, language, stage, notes, provenance on every field |
| **Thread** | New (BP) | One conversation on one channel: `OPEN`, `WAITING_OWNER`, `MUTED_BY_OWNER`, `CLOSED`, last inbound time, summary |
| **Lead case** | Section 7.5 and `LeadCaseVersion` | One enquiry's business progress: the state machine above |
| **Consent entry** | New (BP) | The person's words, time, channel, purpose, STOP or withdrawal |
| **Merge proposal** | New (BP) | Two contacts, evidence, confidence |
| **Booking hold** | New (BP), inside the Contact Book (ADR-069 decision 7) | A slot held or booked for a contact: service, slot, state (`REQUESTED`, `HELD`, `CONFIRMED`, `CANCELLED`, `EXPIRED`, `FAILED`, `OUTCOME_UNKNOWN`), hold expiry, contact and lead case references, opaque payment reference and status. Not a booking product |

Thread state versus lead state (a thread belongs to a contact; a lead case follows an enquiry). **Every one of the 27 states of contract 7.5 is mapped**; a state with no mapping is a design stop (U1). The thread state is an operational view derived from the lead state; it does not add a transition to the contract:

| Thread state | Set by | Corresponding lead states |
|---|---|---|
| `OPEN` | A message arrives or the owner hands back | `CAPTURED`, `ACKNOWLEDGEMENT_PENDING`, `ACKNOWLEDGED`, `QUALIFICATION_PENDING`, `NEEDS_INPUT`, `QUALIFIED`, `UNQUALIFIED`, `ROUTING_PENDING`, `ROUTED`, `BOOKING_PENDING`, `BOOKED`, `HANDED_OFF`, `NURTURE_PENDING`, `NURTURING`, `OUTCOME_UNKNOWN` (the reason is shown plainly until reconciled) |
| `WAITING_OWNER` | A hand-over summary is sent, or a failure needs the owner | `HUMAN_TAKEOVER` (pending decision), `ESCALATED`, `FAILED` |
| `MUTED_BY_OWNER` | The owner types in the thread or takes over | `HUMAN_TAKEOVER` (owner active); DMA is refused with `thread_muted` |
| `CLOSED` | Owner closes, or a terminal lead state | `WON`, `LOST`, `NO_RESPONSE`, `UNKNOWN_OUTCOME`, `SUPPRESSED`, `EXPIRED`, `SPAM`, `INVALID`, `DUPLICATE` (a duplicate continues in the thread of the case it duplicates) |

## 4. Rules

| Rule | Detail |
|---|---|
| Created on first message | Contact and thread are created from the first inbound message with the channel identity, the source or campaign tag and language; the first consent entry is the customer starting the chat for **replying to that enquiry** only, not marketing (level 2 scenario 1) |
| Provenance | Every contact field carries `SAID`, `OBSERVED`, `INFERRED` or `OWNER` (pack B mapping) |
| Merge (D11) | Contacts merge **automatically only when the person typed the link herself** (for example her own number in the chat); any other evidence (same date, similar name) produces a **proposal the owner confirms**. A conflict between evidences keeps the contacts apart (`merge_conflict`) |
| Take-over | When the owner types in a thread, the thread becomes `MUTED_BY_OWNER` **before** the next DMA reply is accepted; pending drafts are held; hand back is the owner's act |
| STOP | A STOP revokes all marketing for the contact within minutes, cancels queued marketing items, sends one confirmation and records time and wording. Reply to an enquiry stays allowed only if still inside its purpose and window |
| Human takeover classes | The seven classes of `TAKEOVER_CLASSES` always produce a hand-over, never an autonomous answer |
| Prohibited commitments | `PROHIBITED_COMMITMENTS` (price, legal, clinical, inventory, eligibility, credit, service guarantee) are never made by DMA; a price quoted is only from the owner's approved list (pack I `offer.terms`) |
| Minors | An apparent minor is a takeover class; the highest data protection applies (C-060) |
| No pooling | A contact belongs to one relationship; no cross-relationship search (FD-22) |
| Erasure | `POST .../erase` removes or anonymises the contact and its threads and consent history except what law requires, and writes a deletion record |

## 5. API And Events

Inbound channel messages reach BP through each channel's **webhook inbox**: a signed, idempotent receiver (the `WebhookInbox`
semantics: signature check, same event id with a different digest is `IDEMPOTENCY_CONFLICT`, a repeat is ignored). No channel is
connected in this pack; the receiver is built against a fake channel and the synthetic acceptance harness.

| Method and route | Use |
|---|---|
| `POST /internal/v1/channels/{channel}/webhook` | Signed inbound message (fake channel first) |
| `GET /internal/v1/contacts/{contactId}` | Read one contact card of this relationship (`contact.read` tool) |
| `POST /internal/v1/contacts/merge-proposals` | Propose a merge with evidence; BP merges or asks the owner |
| `POST /internal/v1/threads/{threadId}/handover` | Create a hand-over summary; thread `WAITING_OWNER`; pack N notifies |
| `POST /internal/v1/threads/{threadId}:take-over` and `:hand-back` | Owner acts (portal or WhatsApp command) |
| `POST /internal/v1/contacts/{contactId}/erase` | Erasure |
| Events `inbox.message_received`, `inbox.thread_taken_over`, `inbox.thread_handed_back`, `consent.changed` | BP outbox to PR, at-least-once, idempotent by `eventId` |

Consent is read by pack I through `IConsentReader` and `IContactThreadReader`, implemented here.

### 5.2 Proposal routes (ADR-071)

Three proposal kinds from a skill (the closed list of 18 kinds, pack A section 4.7) are applied by this group. None sends anything.

| Kind | Route and effect | Approval class |
|---|---|---|
| `HANDOVER` | An owner item and an alert (pack N): "I must not answer this; here is what was said and the options". The thread becomes `WAITING_OWNER` and DMA is refused with `thread_muted` until the owner acts; the item closes when she does. It reuses the hand-over route of section 5 | None; closed when the owner acts |
| `LEAD_TRANSITION` | A proposed target state from contract 7.5, validated and applied by `LeadCaseService`; an illegal transition is refused | Internal state only |
| `CONTACT_FACT` | A fact the contact said, with provenance; the platform writes the contact field | Internal; the owner may correct or hide it |

### 5.1 Contact card (response of `contact.read`)

```json
{ "contactId": "c_meera", "relationshipId": "…", "stage": "qualified", "language": "en-IN",
  "identities": [ { "channel": "instagram", "handle": "meera.k", "provenance": "OBSERVED" },
                  { "channel": "whatsapp", "phone": "+91-98xxxxxx12", "provenance": "SAID" } ],
  "source": { "type": "ad", "campaign": "cmp_trial_look" },
  "consent": [ { "channel": "instagram", "purpose": "reply_to_enquiry", "basis": "customer_initiated", "recordedAt": "…", "revoked": false } ],
  "lead": { "state": "QUALIFIED", "version": 3 }, "thread": { "id": "th_201", "state": "OPEN", "lastInboundAt": "…" } }
```

Phone numbers are masked in logs and in tool results unless the operation needs them; the card never holds a message body
beyond the last summary.

## 6. Data (BP, row security by tenant and relationship)

`contacts(contact_id, tenant_id, relationship_id, display_name, language, stage, lost_reason, notes, created_at, updated_at)`;
`contact_identities(contact_id, channel, identity_hash, identity_masked, provenance)` with unique `(relationship_id, channel,
identity_hash)`; `threads(thread_id, contact_id, channel, state, last_inbound_at, summary)`; `consent_entries(consent_id,
contact_id, channel, purpose, wording, basis, recorded_at, revoked_at)`; `merge_proposals(...)`; `lead_case_versions(...)` per
section 7.5. Append-only history for consent and lead versions. Identities are stored as keyed hashes plus a masked form.

`booking_holds(hold_id, tenant_id, relationship_id, contact_id, lead_case_ref, service, slot, state, hold_expires_at, payment_ref, payment_status, created_at, updated_at)` (ADR-069 decision 7; column names are this pack's working names) with a database constraint of one live hold per owner and slot, the same row security and the retention of the Contact Book (life of the relationship plus 90 days); `payment_ref` is opaque and no payment credential is stored.

## 7. Classes And Files

| Class | File | Responsibility |
|---|---|---|
| `LeadState`, `LeadCaseVersion`, `TAKEOVER_CLASSES`, `PROHIBITED_COMMITMENTS` | `src/digital-marketing-agent/digital_marketing/lead_management.py` (edit) | Align the enum to contract 7.5 |
| `ContactAggregate`, `ThreadService`, `ConsentLedger`, `MergeProposalService` | `src/business-platform/Services/Inbox/` (new) | The objects and rules of section 4 |
| `LeadCaseService` | `src/business-platform/Services/Inbox/` (new) | Enforces the legal states; takeover classes force `HUMAN_TAKEOVER` |
| `ChannelWebhookReceiver` and `FakeChannel` | `src/business-platform/Services/Inbox/` (new) | Signed idempotent intake |
| `ContactController`, `ThreadController` | `src/business-platform/Controllers/` (new) | Section 5 |
| `ConsentReader`, `ContactThreadReader` | `src/business-platform/Services/Inbox/` (new) | Implement pack I interfaces |
| `ContactToolHandler` | `src/professional-runtime/tool_handlers/contact.py` (new, pack A handler) | Tool `contact.read` |
| `InboxEventPublisher` | `src/business-platform/Services/Inbox/` (new) | Outbox events |
| Migrations | `src/business-platform/` (new, append-only) | Section 6 |

## 8. Identity, Privacy, Consent

Signed workload and signed webhook identities. DPDP: consent is explicit, purposeful, withdrawable; a marketing message needs a live
entry for that purpose (pack I). Data minimisation (C-063): store identity hashes, masked forms, summaries; no message bodies beyond
what the thread needs; retention and erasure per FD-21. Counsel confirms the consent wording and retention (FA-1).

## 9. Errors

`thread_muted`, `window_closed`, `consent_missing`, `merge_conflict`, `contact_not_found` (also for another relationship's contact;
never a search elsewhere), `IDEMPOTENCY_CONFLICT`, `AUTHORITY_DENIED` (bad signature), `SUPPRESSED`, `takeover_required`. A proposal of an unknown or dormant kind is refused by the platform with `DMA_PROPOSAL_KIND_UNKNOWN` or `KIND_NOT_ENABLED` (ADR-071).

## 10. Requirements And Tests

| ID | Requirement | Test and where |
|---|---|---|
| GJ-R001 | The lead state enum and transitions equal section 7.5 exactly (27 states); an illegal or unlisted transition is refused | `lead_management` tests, Python Docker |
| GJ-R002 | A message from an ad creates a contact and thread with the campaign as source and a reply-only consent entry (level 2 case 1) | inbox service test, .NET Docker runner with PostgreSQL |
| GJ-R003 | The same person on a second channel produces a merge proposal; it merges automatically only with her own typed link, else the owner confirms (level 2 case 2) | merge tests |
| GJ-R004 | When the owner types, the thread is muted before the next DMA reply is accepted; the reply is refused with `thread_muted` (level 2 case 3) | thread test with concurrency |
| GJ-R005 | STOP revokes all marketing, cancels queued marketing items, sends one confirmation and records time and wording (level 2 case 4) | consent test |
| GJ-R006 | Erasure removes or anonymises the contact and keeps only what law requires (level 2 case 5) | erasure test |
| GJ-R007 | A takeover class forces `HUMAN_TAKEOVER`; DMA cannot make a prohibited commitment | lead case tests |
| GJ-R008 | A webhook with a bad signature is refused; a repeat is ignored; a same-id different-digest event is `IDEMPOTENCY_CONFLICT` | receiver tests |
| GJ-R009 | `contact.read` returns only this relationship's contact; any other id is `contact_not_found` | row-security test |
| GJ-R010 | Identities are stored as keyed hashes plus masked forms; logs and tool results never show a full number | storage and log scan test |
| GJ-R011 | A contact's lead state and thread state stay consistent per the table in section 3 | state mapping test |
| GJ-R012 | Pack I's `IConsentReader` and `IContactThreadReader` return the consent and window facts for the fixtures | contract test with pack I fakes |
| GJ-R013 | Lead-handling replay: enquiry, qualification, a discount question held for the owner, a booking, with a fake channel and no real number | acceptance replay in Docker |

## 11. Conformance Cases Carried Unchanged

Level 2 cases 1 to 5 are GJ-R002 to GJ-R006.

## 12. Rollout And Rollback

Flag `dma_inbox_enabled`, off by default. Stage 1: Docker with a fake channel. Stage 2: Demo with synthetic customers through the acceptance
harness. **No real channel, number or customer message** until the Founder connects one and the partner route for the business's own
WhatsApp number is decided. Rollback: flag off; append-only tables are ignorable.

## 13. Open Decisions And Stops

| # | Question | Owner |
|---|---|---|
| 13.1 | Channel order after the fake channel (Instagram and Facebook messaging need App Review; WhatsApp business number needs the parked partner decision) | Founder |
| 13.2 | ADR-057: contacts are a new aggregate beside the workspace (FD-20); if ADR-057 changes the base this pack moves with it | Enterprise Architect |
| 13.3 | Consent wording, retention, and the apparent-minor rule need counsel | Counsel (FA-1) |
| 13.4 | The coded lead enum disagrees with contract 7.5; the contract governs (GJ-R001). **DECIDED 2026-12-10 (Enterprise Architect, record section 3.8):** the code aligns (U6); both outcome names are kept with defined meanings; `EXISTING_CUSTOMER` is removed from the enum | Platform IT Expert |
| 13.5 | Exits for the seven states the contract gives none (U6). **ROUTED:** the Enterprise Architect's recommended exits (record section 3.8) need the contract owner and the Business Architect to confirm and the Chief Solution Architect to amend contract 7.5; until then none is allowed (GJ-R028) | Chief Solution Architect (contract amendment); Business Architect |
| 13.6 | **DECIDED 2026-12-10 (Enterprise Architect, record section 3.2 (e)):** booking storage is `booking_holds` inside the Contact Book (D-BKP-3 answered); the owner's own calendar is not integrated at launch | Enterprise Architect (decided) |

Stop and raise a blocker if any design lets DMA answer a takeover class, make a prohibited commitment, send marketing without a
live consent entry, merge contacts on weak evidence, or search another relationship's contacts.

## 14. Done Oracle

Pack J is built when GJ-R001 to GJ-R013 and GJ-R020 to GJ-R028 pass in Docker at the recorded head, the lead enum matches contract 7.5, no real channel is
connected, no identity is stored in the clear, and a replay shows a qualified, held and booked enquiry on a fake channel. Nothing is
deployed without a separate Founder start.
