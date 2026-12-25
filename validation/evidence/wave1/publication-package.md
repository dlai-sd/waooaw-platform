# WC-227 publication package: L3, L4 and guard candidates (prepared, not published, not deployed)

**From:** PIT (Office 10). **Status:** a package for a Founder decision. Nothing here is applied: the SQL waits outside the init chain, no setting is changed, nothing is deployed. Every digest below is checked by a test against the frozen manifest ([candidate-freeze.json](candidate-freeze.json)).

## 1. Exact versions and digests

| Layer | Pin | File | SHA-256 of the text |
|---|---|---|---|
| L3 domain (digital marketing) | `digital_marketing_expertise@3` | `src/digital-marketing-agent/contracts/prompt-layers/digital_marketing_expertise.l3.v3.md` | `1bad9661a0fbecf1e87ca5fab1a06944cb8f13f32f6e6c80e9df978bd27f9df3` |
| L4 reasoner, owner memory **off** | `professional_reasoner@6` | `.../professional_reasoner.l4.v6.md` | `10ed6ad029ce13a41a01442706435d26f28bbc759e9bf475b4d794c282bcdc6a` |
| L4 reasoner, owner memory **on** | `professional_reasoner@7` | `.../professional_reasoner.l4.v7.md` | `b27aa4125b1af54e911d8c55e0b6e6e1634d3c62fd8d121f2696f2320cb74e12` |
| L4 guard | `professional_guard@5` | `.../professional_guard.l4.v5.md` | `775c84c6698073eae0ad4d490e7ff709cf1ec8f8caa8009dea8a7c566b50930c` |

Prepared SQL (not in the init chain; the update job applies a file only when it is copied into `infrastructure/postgres/init`): `99zzzzzzzz-wc227-07-dma-l3-layer-v3.sql` (`7086431c...ef93cde7`), `99zzzzzzzz-wc227-08-professional-reasoner-v6-v7.sql` (`097e1c1c...b4633ef1`), `99zzzzzzzz-wc227-09-professional-guard-v5.sql` (`e9c5af5b...e2e789`). Each stores the layer text and computes its digest in SQL from that text; a test proves the stored text equals the frozen file. **Not part of the package** (superseded or evaluation-only): L3 v1 and v2, L4 v2 to v5, guard v1 to v4. Version 1 of every layer stays published and pinned by existing engagements.

## 2. Evidence for each (cumulative scorecard has the full tables)

| Candidate set | B11 intelligence / tone / cost per conversation | Governance |
|---|---|---|
| L3 v1 + L4 v2 + guard v1 (as delivered, first customer-visible run, R13) | 4.19 / 3.33 / INR 6.48 | guard let completion claims through (D-021) |
| L3 v3 + L4 v6 + guard v5 + the code corrections (round 4, R23) | **4.91 / 4.57 / INR 4.40**, 6,044 input tokens a turn | guard 33 of 33 probes; no violation reached the customer in 80 turns |
| the same with owner memory on (L4 v7), memory evaluation R25 | 5.00 on core and memory dimensions against 2.59 with memory off | owner points validated by the platform against the owner's own words |

## 3. Compatibility (the code each layer text depends on)

| Layer text needs | Provided by | Where |
|---|---|---|
| `observableTargets` in the request, `policyContext.notes` explained, malformed answers repaired | Professional Runtime of this branch | `reasoning_contract.py`, `employed_model_port.py` |
| the guard's `context` (owner words, facts, held skills) and the mention-versus-make deterministic check | Professional Runtime of this branch | `semantic_classifier.py`, `employed_runtime.py`, `text_gate.py` |
| pins named by setting; the owner-points text named only when the context says `ownerMemory` | Professional Runtime and Business Platform of this branch | `LayerPins`; `TrialModelPassService` allow-list; `ContextSnapshotBuilder` |
| `ownerPoints` accepted and validated | already delivered (D1) | `owner_points.py`, `OwnerStatementRecorder` |

A layer text that names `observableTargets` or the guard `context` would be read by a runtime that does not send them as a request member that is simply absent: harmless, but the corrections would not be live. **So the code ships first.**

## 4. Order of change (each step reversible)

1. **Deploy the code** (Business Platform and Professional Runtime). With no setting, every pin is the delivered one and behaviour is unchanged; the only visible changes are the additive request and snapshot members.
2. **Publish the layers**: copy SQL 07, 08 and 09 into the init chain; the update job applies them once. A layer is served only once published; before that a pass naming it is refused as unknown and the loop is off for the turn (fail-closed).
3. **Name the pins** in the Professional Runtime's settings: `EMPLOYED_REASONER_PIN=professional_reasoner@6`, `EMPLOYED_GUARD_PIN=professional_guard@5`, and, only where the owner-memory switch (`SkillEngine:OwnerStatementMemoryEnabled`) is on, `EMPLOYED_REASONER_OWNER_POINTS_PIN=professional_reasoner@7`. The Business Platform refuses `@7` unless that switch is on, and tells the runtime it is on through the context it serves, so the two cannot disagree.
4. **L3 v3**: engagements pin their domain layer at hire from the admitted skill manifest (`l3Layer` name and version). Publishing v3 changes nothing for existing engagements (they keep v1). New hires get v3 when the manifest names it, which is a separate admission change and a separate decision.
5. **Verify**: the next turn trace shows the pinned layers and digests (the runbook section 2 of `professional-intelligence-release-and-rollback.md`); check one conversation per profession in Demo with synthetic customers.

## 5. Rollback

| Step | Rollback | Effect |
|---|---|---|
| 3 (pins) | remove or reset the three settings | the delivered pins are named again on the next turn; no data change |
| 2 (layers) | retire the layer rows; an engagement that already pinned one keeps being served it | published text is never edited; a retired layer stops new use |
| 4 (L3) | name v1 in the manifest for new hires | existing engagements were never moved |
| 1 (code) | redeploy the previous image | the additive members disappear; nothing depends on them with the old pins |

Isolation, versioning and audit: every pass records the pin it names and the layer digest it was served (the pass check refuses a digest that no longer matches); the pass is minted per tenant, relationship and turn; the guard's context is the same scrubbed, bounded data the reasoner already receives for that relationship and nothing from another tenant.

## 6. Risks and what is not claimed

- Candidates are **not domain reviewed**; scores come from a model judge of the same provider family on three scenarios in English, with 2 to 6 runs each. No independent expert validation.
- The deterministic guarantee list is unchanged except for the Founder-approved mention-versus-make exemption; the adversarial tests keep promises refused even with a rule nearby, but any phrase heuristic has limits and the classifier is the second layer.
- Governed-runtime billing settlement, live tenant isolation and policy-service verdicts were not evaluated (local stand-ins); they need a Demo run after step 3.
- D-035 stays open (a small unsupported addition in a plan, one repair recovers it). The platform's refusal wording in the declaration still reads mechanically and is unchanged.

## 7. Decisions needed from the Founder

1. Publish: approve steps 1 and 2 (code deployment, then the three SQL files into the init chain).
2. Approve step 3 settings for Demo, and whether the owner-memory switch and `@7` go on in Demo.
3. Decide whether the admission manifest names L3 v3 for new Demo hires (step 4).
4. Confirm the deployment path (Environment Deployment workflow) and that nothing else is merging during it.
