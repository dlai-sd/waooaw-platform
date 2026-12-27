# WC-231 - Learning ledger free-text storage, selective erasure and reconciliation chain conformance (PROPOSED NUMBER; corrective contract coordinated with WC-229)

## Record Control

| Field | Value |
|---|---|
| Office | Platform IT Expert (Office 10) prepares this contract; the Founder accepts and merges |
| Status | **PREPARED FOR FOUNDER AUTHORISATION. IMPLEMENTATION NOT AUTHORISED.** Founder disposition WD-27: "Approve the lesson-text storage corrective scope." Execution needs separate implementation authorisation |
| Number | **WC-231 is proposed, not approved** (see WC-230). WC-168 to WC-173 stay reserved |
| Roadmap | Not listed in `ROADMAP.md`; follows the WC-229 deviation approved under WD-37 |
| Main baseline | `origin/main` `eef75e34d4dc2cea5f1fbbff3dc0cf18824b6bd6` (no later commits at preparation) |
| Basis | Constitutional Analyst determination (`wc229-ca-institutional-response.md` section 2: lesson text in the ledger is non-conformant; CSA FR-C rejected); ADR-068 decision 7; ADR-044; C-078; C-063; Founder dispositions WD-05, WD-27 (`registers/founder-decision-record.csv`); draft interpretive note I-3 (**not issued**) |
| Coordination | One coordinated programme with WC-229 and WC-230; WC-229 stories P4.6 and P4.7 consume this contract (single implementation, separate accountability) |
| Technical evidence | `wc229-technical-investigation-report.md` items 6 to 10 |
| Current status and decisions (2026-12-27) | **Supersedes the Status row above.** Preparation PR #768 is merged and the Founder's conditional implementation authorisation is effective. ADR-068 Amendment 1 (lesson storage, reconciliation chain, consent) is accepted by the Founder; counsel-dependent wording and retention stay configuration with no invented value; unrelated technical implementation proceeds (WD-48). WC-230 and WC-231 numbers: the Founder merged the PR that carries them |
| Preparation pull request | Preparation-only pull request, CI and governance checks, Founder merge approval and a recorded merged-main baseline precede any implementation authorisation; merging issues no instrument or ADR acceptance. The number WC-231 is confirmed free on `origin/main` and awaits Founder confirmation. Constitutional Engine: not modified; WC-231 invokes CE and binds governance only (a new CE operation would need an Enterprise Architect addendum) |

## Outcome

Customer-owned learning memory is conformant: the ledger keeps numbers, identifiers and proof; free text lives only in the existing erasable payload store; one lesson's text, or a consenting customer's learning data, can be erased or withdrawn without destroying the append-only evidence; the customer's evidence export includes the learning data; and reconciliation is one original followed by a governed linear chain of corrections, matched on goal identity, goal revision, measurement population, metric, unit, work item and window, with corrected figures disclosed to the owner.

## Authority And Scope

**In scope:** `infrastructure/postgres/init` additive migrations for `business.ledger_*` and the payload store links; `src/business-platform/Services/Ledger/*`, `Services/RelationshipEvidenceService.cs`, `Infrastructure/PayloadStoreDbContext.cs`, `Controllers/CustomerDataController.cs` (per-payload erase), the learning-consent marker, and the PR checks that cite lessons.
**Not in scope:** pooling across customers (forbidden, ADR-068 decision 8); new callers of `EraseRelationshipAsync` (WC-226 R032); deployment; counsel-dependent choices (below).
**Placeholders preserved:** retention schedule (WD-06, counsel), consent wording and withdrawal timing (counsel), whether a digest of short text is itself personal data (counsel), retention of superseded or contradicted text (policy value), purge horizon. Each is configuration.
**Interpretation applied:** Art. XI protects the proof of what occurred; a lawful payload erasure with a deletion record is not a retroactive modification (I-3, draft). Whole-relationship erasure is **not** presented as the selective-erasure path.

## Existing versus proposed (evidence)
| Aspect | Existing | Proposed |
|---|---|---|
| Lesson text | `ledger_lessons.lesson_text` (1 to 400, NOT NULL), `hypothesis`, `outcome` in the ledger row (`99zzzzzzzz-wc213-04-improvement-ledger.sql:78-85`) | Text in `payload_store.operational_payloads`; the ledger keeps only identifiers and a random `payload_ref_id`; the digest lives only in the payload store; erasure state is derived (payload `erased_at` plus an append-only erasure-events table), with no mutable `erasure_status` column |
| Append-only guard | `wc213_append_only` refuses every UPDATE; DELETE only with `app.wc213_erasure` on (`99zzzzzzzz-wc213-03-context-facts.sql:14-26`) | The guard is unchanged for runtime roles; the only UPDATE is a role-restricted, once-per-row, audited migration function limited to the text columns, closed or revoked after the migration window |
| Payload store | Schema and tenant-wide eraser exist; no BP writer (`15-payload-store.sql`; `CustomerDataController.cs:61-93`) | Writer and per-payload erase |
| Consent | No gate on lesson reads | Append-only consent marker and read gate |
| Export | Evidence list only (`RelationshipEvidenceService.cs:145-221`) | Adds learning data |
| Pairing | Metric only, newest unanswered, separate transactions, unique `(prediction_id, result_id)` (`ImprovementLedgerService.cs:294-344`) | Original plus successor chain; full key match; one transaction; repair on replay |

## Stories
| Story | Requirement | Owner; class | Acceptance | Dependencies |
|---|---|---|---|---|
| WC231-S01 Payload write path and ledger reference | WC231-R001 | BP; R | New lessons store text, hypothesis and outcome in the payload store; the ledger row carries identifiers and a random `payload_ref_id` only; a direct text write to the ledger is refused | S02 schema |
| WC231-S02 Schema relaxation and existing-row migration | WC231-R002 | BP, database; R | Text columns become nullable by additive migration; existing text is copied to the payload store and removed from the ledger row only through a migration function callable by one restricted role, once per row, limited to the text columns, writing an audit record; the exception is closed or revoked afterwards and every other UPDATE is refused; ids and timestamps unchanged; idempotent | none |
| WC231-S03 Selective erasure | WC231-R003 | BP; R | One lesson's text is purged on request; the payload `erased_at` and an append-only erasure event are written (no ledger UPDATE, no mutable status column) and CE `RecordErasure` is called; proof row remains; cross-relationship requests refused | S01, S02 |
| WC231-S04 Consent and withdrawal | WC231-R004 | BP, PR; R | An append-only consent marker (granted, withdrawn) with a consent epoch; lessons are read only while learning consent is active, enforced at the database level (row-level security or view) and failing closed, including after application rollback; withdrawal invalidates loaded context, queued work and in-flight inference by epoch and text is purged on request | S01 |
| WC231-S05 Export completeness | WC231-R005 | BP; R | The evidence export includes lessons, predictions, results, reconciliation chain, supersession history, memory facts and consent events, with erased text shown as erased; no other relationship's data | S01 |
| WC231-S06 Relationship erasure and retention | WC231-R006 | BP; R | Relationship erasure and the retention purge remove payload and ledger rows with deletion records and leave no orphan payload; documented as the whole-relationship path only | S01 |
| WC231-S07 Reconciliation chain | WC231-R007 | BP; R | One original reconciliation per prediction (partial unique index) plus successors in a linear chain (`supersedes_reconciliation_id`, no fork) with composite keys and a monotone chain index so a successor shares the prediction, relationship and measurement lineage; the original is never changed; the chain head is active | none |
| WC231-S08 Matching | WC231-R008 | BP; R | Results pair only on equal goal id, goal revision, population, metric, unit, work item and window; otherwise unpaired with a closed mismatch code; cross-revision comparison only through an explicit governed comparison record, never a reconciliation; historical records without lineage are legacy and non-pairable, unknown never equals unknown, and no identity is fabricated | S07 |
| WC231-S09 Corrected-figure disclosure | WC231-R009 | BP, PR; R | When a successor changes a figure or statement previously shown to the owner, the owner is told the corrected figure and the reason; nothing is disclosed for a figure never shown | S07 |
| WC231-S10 Atomic add-and-reconcile | WC231-R010 | BP; R | Result insert and reconciliation commit in one transaction; replay repairs a missing reconciliation exactly once; deterministic selection of the lowest (window end, created, id) unanswered matching prediction under a blocking `FOR UPDATE` in that fixed order with bounded retry (replacing `SKIP LOCKED`) | S07, S08 |
| WC231-S11 Regression, rollback, observability | WC231-R011 | BP; R | Existing WC-213 suites pass; rollback never deletes evidence nor writes text back into the ledger and never re-opens the consent gate; deletion and erasure evidence observable | S01 to S10 |
| WC231-S12 Digest placement | WC231-R012 | BP; R | The digest of lesson text lives only in the erasable payload store and is erased with it; the ledger keeps no content-derived value; whether any digest is itself personal data is a counsel question | S01 |
Acceptance specifications: tests `WC231-T01` to `WC231-T34` in `registers/csa-acceptance-traceability.csv`; binding in `registers/story-acceptance-binding.csv`.

## Implementation notes (confirmed by inspection at EM-1)
1. New objects: `payload_ref_id uuid` (random) on `ledger_lessons`; an append-only erasure-events table (erasure state is derived, never a mutable column); `learning_consent_events` (append-only, with a consent epoch); `ledger_comparisons`; `ledger_disclosures` (what the owner was shown); additive columns on predictions and results (`goal_id`, `goal_revision`, `population`, window, `work_item_id`, `unit`) and on reconciliations (`supersedes_reconciliation_id`, `chain_index`, `assessment_state`). RLS ENABLE and FORCE on each.
2. The migration exception is a role-restricted, once-per-row, audited function limited to the text columns, not a transaction-local flag any caller can set; it is revoked after the migration window.
3. The digest (SHA-256) exists only in the payload store, so erasing the payload erases it; its personal-data status is a counsel question.
4. PR already rejects `learnedFrom` ids outside the request; BP gains the same check.
5. No new service or store.

## Migration and rollback
Additive, flagged (`wc231_ledger_text_storage` default off); migration is idempotent and can be re-run; rollback disables the new write path only; it never re-opens the consent gate (the database-level gate stays in force and fails closed), never writes text back into the ledger and never deletes evidence; payload-store rows persist until erased.

## Gates and safeguards
No implementation, real-data migration, deployment or publication without separate written authorisation. I-3 is not effective until the Founder issues it. Docker only.

## Expenditure
None external. Docker inside the consolidated programme.

## Coordinated programme
Shared foundations with WC-229 (SF-2 observation and metric identity, SF-3 erasable payload store, consent and export, SF-6 fixtures). WC-229 stories P4.6 and P4.7 are satisfied by S01 to S10 and keep end-to-end acceptance (applied-learning assessment); one migration, one regression run.

## Canonical Requirement Index
| ID | Requirement |
|---|---|
| WC231-R001 | WC231-S01 lesson free text only in the erasable payload store |
| WC231-R002 | WC231-S02 schema relaxation and existing-row migration with a narrow flagged exception |
| WC231-R003 | WC231-S03 selective erasure with deletion record and proof retained |
| WC231-R004 | WC231-S04 learning consent marker and withdrawal gate |
| WC231-R005 | WC231-S05 evidence export includes learning data |
| WC231-R006 | WC231-S06 relationship erasure and retention without orphans |
| WC231-R007 | WC231-S07 one original reconciliation plus a linear successor chain |
| WC231-R008 | WC231-S08 full-key matching and governed cross-revision comparison |
| WC231-R009 | WC231-S09 corrected figures disclosed to the owner |
| WC231-R010 | WC231-S10 atomic add-and-reconcile with repair on replay |
| WC231-R011 | WC231-S11 regression, rollback and observability |
| WC231-R012 | WC231-S12 digest lives only in the erasable payload store |

## AI-Native Conformance

**Touches a customer touchpoint or an agent skill:** YES

| # | Rule | Met by requirement | Exemption (reason) |
|---|---|---|---|
| 1 | Reuse first | WC231-R001 | |
| 2 | The agent decides | exempt | Storage and erasure are deterministic obligations, not agent judgement |
| 3 | Observe before asking | WC231-R005 | |
| 4 | Speak the owner's language | WC231-R009 | |
| 5 | Simulate | WC231-R011 | |
| 6 | Act inside the Decision Space | WC231-R004 | |
| 7 | Improve | WC231-R007 | |
| 8 | Two windows, one channel | exempt | Correction notices use the existing owner channel |
| 9 | The WAOOAW factor | WC231-R009 | |
| 10 | The constitutional shell holds | WC231-R003 | |

## Definition Of Done
Every story closed with Docker test evidence at the recorded commit (consolidated programme); counsel-dependent values recorded as configuration; erasure, withdrawal and export proven separately from relationship erasure; WC-229 P4.6 and P4.7 acceptance green on top.

## Stop Conditions
Stop and report if a story needs a new service or store; the flagged exception would permit a change outside the text and payload columns; an export would include another relationship's data; or counsel advice contradicts a recorded disposition.

## Author Review
`validation/evidence/wc229/wc229-final-author-review.md`.
