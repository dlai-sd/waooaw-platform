# WC-229 / WC-230 / WC-231 implementation reconciliation (69 stories)

Reconciles every story against the registers (`story-implementation-status.csv`, `outstanding-acceptance-obligations.csv`, `dependency-and-gate-register.csv`,
`atomic-obligation-register.csv`) at the end of the implementation phase. **Nothing is verified:** since the Founder's execution direction no test suite has been run; only
compiles of the Business Platform (warnings as errors) passed. Python, web and SQL additions of the deferred batches are authored and unexecuted. No story is professionally
qualified.

Four classes, kept apart:

- **A. Implementation complete, verification deferred**: the code and tests exist; only consolidated verification remains.
- **B. Incomplete wiring**: authorised, dependency-cleared work still open (named).
- **C. Gated**: blocked by a Founder, counsel, tax, vendor or qualification gate (gate id), not by engineering.
- **Q. Judged quality**: professional competency, shown only by the gated paid qualification, never by these tests.

| Story | Class | What is complete, what remains |
|---|---|---|
| P0.1, P0.2 | A | Governance artefacts closed by the generated registers; the generators' `--check` is the verification |
| P0.3 | C | G-15 independent reviewers and sealed set |
| P0.4 | C | G-23 pillar ratification and remaining decision closure |
| P1.1 | A, Q | Diagnosis is wired (`CAPACITY_DIAGNOSIS`, `DIAGNOSE_BOTTLENECK` read served facts); correct figures depend on the facts the platform serves |
| P1.2 | A, C | Consented audience built; the dispatch gate already re-reads consent, STOP and quiet hours at send time (`MessagingDispatchGate`, `consent.optin`), so the send-time re-check exists; message and campaign skills do not yet read the eligible count (needs owner-facing catalogue strings); G-22 for live use |
| P1.3 | A, Q | Observation record served (switch), passed to the runtime and used by the competitive skill; the place-read now writes structured record facts (subject, measure, value, unit, source kind) for rating and review count. Other measures have no producer yet |
| P1.4 | A, C | Built; prices wait on G-06, G-07 |
| P1.5, P1.6 | A, Q | Deterministic checks built |
| P1.7, P1.8 | A | Inventory and composition built |
| P1.9 | A, C | Expertise applicability is applied in live reasoning (`for_relationship` in `_with_expertise`, refusals and unclear-regulated); G-14 sourcing |
| P2.1, P2.5 | A, Q | Built |
| P2.2 | A (structural) | Closed text payload with no rendered-media field, existing approval digest binding; structural tests only |
| P2.3 | C | Exact-text inspection built; no real text reader (procurement) |
| P2.4 | C | Video DORMANT and disclosed; G-19 vendor |
| P2.6 | B | Media targets declared (UNAPPROVED) and pre-hire disclosure wired from declared capabilities and executor availability. Two declarations exist (media targets in ai-runtime, capability availability in the Business Platform catalogue); they must be reconciled into one source |
| P3.1, P3.2, P3.3, P3.5 | A | Built; consolidated acceptance covers the publication-at-dispatch correction |
| P3.4 | C | Format engine wired and defaults packaged; the definitions file stays empty until a channel source is verified. No definition is invented (gate on unverified assumptions) |
| P4.1 to P4.5 | A | Built |
| P4.6, P4.7 | B, Q | Lesson metadata recorded, served and consumed. Still not recorded: independent evidence count, claims-cause, context and execution reference; effective persistent learning is not claimed |
| P5.1 | A (structural), Q | Structural binding only; differentiation is judged |
| P5.2 | B, C, Q | Qualification built; contact-card consent consumed as facts. Open: G-28 rationale erasure; evidence fidelity judged |
| P5.3, P5.4 | A, Q | Built |
| P5.5 | B, Q | Claims data verified-in-design; accessibility and localisation structural; the reasoner instruction to emit `localisation` needs the gated layer mint |
| P6.1 | A | Cap, allocation grant (switch) and shared-cost attribution built; `attribute_by_usage` is the caller (attribution by actual raw cost, once per event; a period with no usage attributes nothing). The cost total is an operational input of the job that calls it |
| P6.2 | B, Q | Purchased quantity preserved; cheaper-route quality gate is judged |
| P6.3 | C | G-15, G-17, G-26, G-27 qualification |
| P6.4 | A | Option A built and a governed requirement moment (`RealWork:ProvenanceRequiredFrom`); see the P6.4 sections below |
| P6.5 | A | Built on the new paths |
| P6.6 | A, C | Pause and termination hold new work and publication at dispatch; hire-ended notice; CT-E03 credit issuance gated (counsel) |
| P6.7 | B, C | Open: uncertain-charge exposure, revenue net of discount and credit notes, non-coupon price floors; G-25 |
| P6.8 | A | Spike passed on real PostgreSQL |
| P6.9 | A, C | Escalation controls, notices, continuity component, declaration and the held-steps operational view built; tier-down and brevity are gated (G-32: no minimum tier per prompt class is declared; brevity needs a digest-bound layer version and a paid run); CT-K01 test authored |
| P6.10 | A, C | Configuration and rule built as data from specification T20.2 to T20.4 and WD-31 (six dimensions, NC-1 to NC-10, portability); the runs are gated G-15, G-17, G-26, G-27 |
| P6.11 | A, C | Cap enforcement and continuity on real PostgreSQL; top-up funded reserve, settle and release with held-step retry built (flag off); G-30 accepted (Reading B); G-31 open for unit conversion and cross-period cover |
| WC230-S01, S03, S04, S10 | A | Built and run on real PostgreSQL earlier |
| WC230-S02 | C | G-10 counsel |
| WC230-S05 | A | Top-up lot persistence and termination hook (switch) |
| WC230-S06 | A, C | SYSTEM-only reporting recorded and credit due readable; manual reporting and corrections gated pending CE authority verification and governed reconciliation; issuing gated |
| WC230-S07 | C | Cost record built; G-25, G-10 |
| WC230-S08 | C | Selection built; notice and election counsel gated |
| WC230-S09 | C | G-10 |
| WC231-S01 to S05, S07, S08, S10, S12 | A | Built and run on real PostgreSQL earlier; S05 export and routes default off |
| WC231-S06 | B, C | Lesson erasure and route built; proposal and operation-item text erasure G-28 |
| WC231-S09 | B | Obligations built; owner correction detail read built; the web screen that renders it is not built |
| WC231-S11 | A | Verification-only: the WC-213 suites and the rollback rule |

## Atomic obligations
211 atomic obligations are bound to tests or evidence (155 bound, 42 bound with a failure specification authored, 14 with evidence defined). Binding is not execution: none was executed in this
phase. Obligations classed Q or C above stay open whatever their binding.

## Outstanding governance items recorded, not worked
- CE authority verification for any human role to report or correct a platform suspension, and the governed financial reconciliation path before any VOIDED event may be accepted (G-29).
- G-28 erasure of operation-item and proposal text.

## Remaining productive implementation (class B)
Live figures to diagnosis (P1.1); consent-source binding (P1.2); structured observation producer (P1.3); expertise applicability in live reasoning (P1.9); remaining lesson fields (P4.6, P4.7);
pinned operation-item producer (P6.4); shared-cost event source (P6.1); WBE and runtime integration of capacity arithmetic (P6.11); tier-down, brevity, observability views, CT-K01 (P6.9);
web screen for corrections (WC231-S09); a diagnosis operation exposing the existing engine through a skill (P1.1, needs the full declaration chain); the single source for media availability (P2.6); channel format definitions (P3.4).

## Update (P4.6, P1.1, WC231-S09, P2.6)
- P4.6: BP now serves a structured `independentEvidenceCount` per lesson (non-overlapping windows of one goal revision, metric, unit and population; absent when not establishable). Runtime already reads it. Tests authored, unexecuted.
- P1.1: diagnosis is already wired (`CAPACITY_DIAGNOSIS`, `DIAGNOSE_BOTTLENECK` read context facts); the earlier "live figures not served" note is stale. Remaining dependency: the context-facts feed.
- WC231-S09: customer correction screen built (page, panel, BFF, i18n); unexecuted.
- P2.6: `media-targets.v1.json` is the single source; the catalogue projection is generated and checked.

## P6.4 finding: why production proposals carry no version pin
- Operation-item path (`real_work_gateway.propose_operation_items` with `pins`, BP `ProposalPin.Stamp` and the reapproval check at `AgentOperationService`): complete, but has no in-tree caller.
- Artifact path (`proposal_applier.to_artifact_proposal` -> `propose_artifact`): the path every skill proposal takes today. Its output shape is closed (artifactType, content, summary, limitations, authorityBoundary, supersedes) and has no provenance slot; `content` is digest-bound, so a pin put there changes the approved digest.
- So the existing path cannot carry the pin because skill proposals are approval artifacts, not operation items. No bridge was built. Open choice for the Founder/EA: (a) add a platform-stamped provenance field beside `content` on the artifact path (BP stamps it from the skill manifest, outside the digest), or (b) route skill proposals as operation items. Recommended: (a), reusing `ProposalPin`. Recorded as bounded item; P6.4 stays PARTIAL_UNVERIFIED.

## P6.4 decision applied (option A) - IMPLEMENTED_UNVERIFIED
Artifact path now carries platform-stamped provenance beside `content` (outside the digest): producing skill, the professional version the run was bound to (mandate, never latest), and the manifest's payload-schema digest. BP seals it to the artifact digest at propose time (`ArtifactProvenance`), stores it in the immutable ledger record, and refuses approve, scope-confirm and execute (`REAL_WORK_PIN_CHANGED`, `REAL_WORK_PROVENANCE_INVALID`) when the pin is no longer declared or the seal fails. The same content re-prepared under a new schema is a new version. Unpinned or ambiguous proposals stay unpinned. Reuses `ICurrentProposalSchemas`. Tests authored, unexecuted (`Wc229ArtifactProvenanceTests`, `test_wc229_proposal_provenance.py`). Verification must also cover: the skill input of `observationRecord`, and that the BP wire accepts `provenance`.
Note: the manifest declares no per-skill version, so the professional version is the version pinned.

## P6.4 required provenance (Founder, 28 Dec 2026)
No per-skill versioning; professional release version plus skill identity and schema provenance stay. Governed switch `RealWork:ProvenanceRequiredFrom` (unset = not yet required): from that moment a proposal of a kind the professional declares a schema for is refused without provenance (`REAL_WORK_PROVENANCE_REQUIRED`), and so is its approval or execution; an ambiguous match is sent without provenance by the runtime, so it is refused the same way. Artifacts proposed before the moment are the explicitly governed historical set; unknown proposal time is never treated as historical. Tests authored, unexecuted. Switching it on needs the declared schemas to cover the kinds actually proposed (verification item).
