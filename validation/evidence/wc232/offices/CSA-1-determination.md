# CSA-1 — Chief Solution Architect determination (WC-232)

Office: Chief Solution Architect, specification/acceptance review, read-only on code. Founder-authorised focused request CSA-1. Companion file: `CSA-1-assertion-review.csv` (622 rows: 547 reviewed, 32 decomposed children, 2 links to existing rows, 41 added omissions).

## 1. Verdict

**The baseline is NOT yet semantically complete or atomic. It is conditionally acceptable once the repairs below are applied.**

- Parent coverage is complete. All 172 parents trace to a source obligation: 84 M02–M07 scenarios, CSA-A01–A10, AR-01–11, P02–P05 additions, J01–J10, D01–D15, M01, COMP, BP03/04/05/09, P06, P08, R01–R09 and R01-I01–I06.
- Of 547 assertions, 486 are acceptable as written (449 ATOMIC, 37 OMISSION_LINKED). 45 are AMBIGUOUS and 16 are compound (DECOMPOSE).
- 129 of 547 evidence classes were wrong in `assertion-binding.csv` (24%). 55 were PROCESS_EVIDENCE that are behaviour (CSA-A01–A09, AR-01–11) and 60 were DESIGN_EVIDENCE that are runtime behaviour. Left uncorrected, these would have let design or process artefacts close behavioural obligations.
- 41 source obligations inside the frozen scope are covered by no assertion.
- The target set after repair is 604 atomic rows: 547 − 16 compound parents + 32 children + 41 added. The 45 AMBIGUOUS rows are in that count but still need rewriting.

## 2. Counts

| Item | Count |
|---|---|
| Assertions reviewed / parents read | 547 / 172 |
| ATOMIC | 449 |
| OMISSION_LINKED (atomic, anchor of an added row) | 37 |
| AMBIGUOUS | 45 |
| DECOMPOSE | 16, replaced by 32 new atomic children (plus 2 links to existing BP05-01/02 for D07-01) |
| Added omission rows | 41 (34 EXECUTABLE, 3 DESIGN_EVIDENCE, 4 PROCESS_EVIDENCE) |
| Class corrections | 129: 60 DESIGN→EXECUTABLE, 55 PROCESS→EXECUTABLE, 12 DESIGN→PROCESS (P08 ×11, D01-02), 1 EXECUTABLE→PROCESS (M07-A16-05), 1 EXECUTABLE→DESIGN (J01-02) |
| Confirmed classes on the 547 | EXECUTABLE 501, PROCESS_EVIDENCE 36, DESIGN_EVIDENCE 10 |
| Story corrections | J04-01 S04→S08; M01-02 S01→S14. 35 multi-story D rows were assigned one exact story. |

## 3. Method and limits

- Every row was read against its source obligation. I used the M02–M07 specs, the composer standard, D01–D15, the journeys, the charter (hard constraints and measures), the blueprint, the CSA-02 review and acceptance register, CX-scope-control, the P09 and additional-acceptance files and the 14 author-repair files.
- Verdicts are by meaning: one observable, independent failure, an objective pass condition. Length and punctuation were not used. The test for compound rows was "can the two halves fail independently in different systems or states".
- Reasons are scoped per parent where siblings share one fixture. Row-specific reasoning is written only for exceptions: decomposed, ambiguous, class or story-corrected rows. The assertion text is in the CSV for every row.
- Not done: no code, runtime, API or contract was inspected, and nothing was run. All classes are proposed evidence classes, not qualification. `CL05-consolidated-acceptance.csv` still shows every row NOT RUN with an open contract binding.
- "EXECUTABLE" means a runtime or automated test can fail it. It does not mean the capability exists. Many rows depend on EA01, EA02, EA03 and EA06 gates.
- Manual assistive-technology testing (M07-A16-05) and Founder-approved thresholds remain outside any automated pass.

## 4. Evidence-class corrections

- **CSA-A01–A09 and AR-01–11 (55 rows) → EXECUTABLE.** They describe direct-rights reach, stop races, settlement, export, erasure, migration parity, replay and recovery. Each is a fixture-and-assert scenario. Only CSA-A10 (task measurement, Founder thresholds) is PROCESS_EVIDENCE.
- **DESIGN→EXECUTABLE (60).** The affected rows are M02-A02, M02-A10, M03-A04-01, M04-A01, M06-A02, M07-A03, M07-A09, P05-A01, M01 ×9, R04, J02-01, D02, D03, D04-01/02, D05-02/03, D12-01–04 and D13. Pointer binding, theme-switch state retention, keyboard-only flows and replay behaviour are runtime states. Static specimens cannot evidence them (CSA10).
- **P08 ×11 and D01-02 → PROCESS_EVIDENCE.** These are study-protocol and measurement records.
- **M07-A16-05 → PROCESS.** It is a manual AT check.
- **J01-02 → DESIGN.** It is a copy-rubric judgement.
- **Remain DESIGN_EVIDENCE (10):** D06-01–04 copy review, D01-01, D04-03, D05-01, D05-04, D12-05 and J01-02 (the last six pending rewrite). The SHOULD or copy items ADD-09, ADD-19 and ADD-24 are also DESIGN.
- **PROCESS rows are legitimate for** D08, D09, D10, D11, D14, D15 and the CSA-A10 and P08 records, but only when backed by a decision or gate record.

## 5. AMBIGUOUS rows (45) and required rewrites

- **Undefined adjectives (need an objective criterion):**
  - M02-A11-04 "recoverable": draft retained and retry offered.
  - M03-A07-02 "actionable": at least one in-entitlement priority with a next step.
  - M03-A13-02, M06-A14-02, M07-A06-01/02/03, P02-A02-02 "readable/intelligible": bidi isolation, logical order and no truncation.
  - M06-A14-03: the object of "equivalent text" is unstated.
  - M07-A08-02 "appropriate", M07-A08-03 "handled" and M07-A11-02 "reward feedback": no pass condition.
  - P05-A06-03 "focus accessible"; J01-02 "meaningful".
- **Undefined object or trigger:**
  - J03-04 "no repeat" (of what?), J04-02 "separately" (from what?), J05-01 "natural reference", J07-02 "governed delivery".
  - BP03-08 and BP03-09: no trigger for preserve.
  - COMP-15 "history": this is a SHOULD item in the composer standard. COMP-14 is SHOULD as well. Both must be gated as advisory, not MUST.
- **Depends on a missing definition:**
  - M07-A16-01–05 (WCAG target not Founder-approved per CSA-02; critical journeys not enumerated).
  - R09-01–04: "essential actions" depends on ADD-34. R09-02/03/04 are also sentence fragments.
  - CSA-A10-01: "three environments" is either desktop/mobile/WhatsApp or candidates A/B/C. EA11, CBA09 and P08 use A/B/C, so the Founder must disambiguate.
- **Decision rows that are noun-phrase titles (15):** D01-01, D01-02, D04-03, D05-01, D05-04, D06-03, D06-04, D07-02–07, D12-05. See section 7.

## 6. DECOMPOSE (16 parents → 32 children, IDs retained with -a/-b/-c)

| Parent | Children |
|---|---|
| M02-A09-01 | a limitation shown; b no ingestion record |
| M02-A09-02 | a limitation shown; b no contribution created |
| M03-A13-03 | a unknown state; b unavailable state |
| M04-A11-01 | a current artifact opens exact version; b superseded artifact explained |
| M06-A04-01 | a authorised change applied; b nothing else completed |
| M07-A04-02 | a precedence documented (PROCESS); b behaves as documented |
| COMP-10 | a send failure; b upload failure; c voice failure |
| BP04-10 | a media shown; b copy shown |
| R01-I01-02 | a persisted; b routing evidence; c response |
| R01-I02-01 | a exactly one clarification; b no skill menu or capability names |
| R01-I03-02 | a no silent substitution; b no approval |
| R01-I04-02 | a no duplicate reservation; b no duplicate work |
| R01-I05-01 | a held capability blocks dispatch; b stop fence blocks dispatch |
| R01-I06-01 | a authoritative context received; b no forced journey stage |
| D07-01 | a purpose; b status. Both already realised by BP05-01 and BP05-02, so no new rows. |
| D15-08 | a minimal and justified (PROCESS); b backward compatible (EXECUTABLE) |

Rows I considered but kept atomic:
- Disjunctions that describe one invariant (M05-A14-01, M07-A02-01).
- The 11-locale audits (M07-A05), which are one parameterised test.
- J09-08 (receipt applies per command) and CSA-A03 retry rows.

## 7. Semantic omissions (41 added rows, `ADD-01`–`ADD-41`, frozen scope only)

All of the following come from MUST or binding source text with no covering assertion. Row text and anchors are in the CSV.

- **M02/M03 (S03, S04, S07, S08):**
  - Trial wording does not claim employment (ADD-01).
  - Tile labels and order are not hardcoded (ADD-02).
  - Conflicting facts stay reviewable (ADD-03).
  - Completeness is distinct from maturity and fit (ADD-04).
  - Profile is readable without a recommendation (ADD-05).
  - Unknown fit asks for evidence (ADD-06).
  - No outcome or price promise (ADD-07).
  - No Web-side score or quote (ADD-08).
  - Extra-capacity allocation is shown (ADD-09, DESIGN).
- **M04 (S05, S09, S10):**
  - No setup wizard (ADD-10).
  - Expired approval or scope is refused (ADD-11).
  - Decision view shows scope, version, consequences and expiry (ADD-12).
  - Foreign asset access is denied (ADD-13, also P09-A016/CA11).
  - Artifact view shows version, limitations and review checks (ADD-14).
- **M05 (S11, S12):**
  - Metric period/unit and source (ADD-15, ADD-16).
  - Outcome, attribution, proxy, cost and verified impact are distinct (ADD-17).
  - Proposed, authorised, executed and measured states are distinct (ADD-18).
  - Attention prioritises decisions (ADD-19, SHOULD).
  - No frontend reasoning engine (ADD-20, PROCESS).
- **M06 (S14):**
  - Membership is not inferred from a phone number (ADD-21).
  - No bearer secret or private fact in the URL (ADD-22).
  - No claim of cross-channel unsent-draft sync (ADD-23). This guards against over-reading M01-02.
  - Client-controlled playback is disclosed (ADD-24).
  - Window/template and quiet-time are respected (ADD-25, ADD-26).
  - Renderer computes no maturity (ADD-27).
  - Flow security if admitted (ADD-28).
  - Unverified webhook is rejected (ADD-29).
- **M07 (S15):**
  - Translation is a derivative view with provenance (ADD-30).
  - Jigsaw equivalent list and status (ADD-31).
  - Non-colour status cues on the web (ADD-32).
  - Density, corners, depth, motion and dock preferences are preserved (ADD-33).
- **Charter, composer, journeys and findings:**
  - Essential journey catalogue (ADD-34).
  - Charter measure tasks (ADD-35).
  - Queued work is never shown as completed (ADD-36).
  - Composer controls are accessible (ADD-37).
  - Desktop shows conversation and outcome simultaneously (ADD-38).
  - Conversion migrates no storage (ADD-39).
  - Expired or erased trial scope is not restored (ADD-40).
  - Free-profiling cost is recorded for CBA07 (ADD-41).
- **Checked and covered, no add needed:**
  - Decisions D01–D15: D06 elements, D13 identity, D15 constraints.
  - Journeys J01–J10.
  - Composer MUST items.
  - Charter G1–G8, with two observations: G6 retention is a post-launch measure, and G8 is covered by D15.
  - M01 acceptance targets.
  - CSA01–10 (see section 9).

## 8. Binding the 55 decision-level assertions

Confirmed approach. Do not force CL02/CL03 API anchors onto D rows. They are intent anchors with no endpoint. Bind each one by decision trace:

1. **Trace record.** Each D row binds to the decision text in `02-Founder-Decision-Register.md`, one exact story and the named realising rows.
   - D02 → M07-A01 and the A02–A04 rows.
   - D03 → M02-A01, M02-A05, J03 and AR-02/03.
   - D07 → BP05-03–07.
   - D12 → COMP-01/03/06/07.
   - D05-03 → M03-A08-01.
2. **Closure rule.** A D row closes only when its realising rows pass. A decision-conformance review record is added where no executable realiser exists.
3. **D rows with no executable realiser** (D08, D09, D10, D11, D14, D15) close on a decision, gate or review record. D15 additionally needs a protected-path inventory so "core wiring", "lineage", "persistence" and so on can be diffed. Without it D15-01–06 stay PROCESS-only.
4. **15 D rows cannot bind until reworded** (section 5). Their realising rows are named in the CSV reason.
5. **Four D rows duplicate other rows** (D12-01–04 duplicate COMP-01/03/06/07). Keep them as traceability links and do not count them as separate tests.

## 9. The 42 findings: story and closure criterion

All 42 map to a story and to a stated "remaining evidence" criterion. Closing rows are listed for traceability.

| Finding | Story | Closing rows | Adequacy |
|---|---|---|---|
| CA01 | S05 | R01-I01–I06, M02-A10, J05, M04-A01, ADD-10 | OK; external EA01 |
| CA02 | S11 | M05-A01–A04, J07, P04-A01, AR-07 | OK |
| CA03 | S10 | M04-A06–A10/A14, J06, P03-A01, AR-06, M03-A12, ADD-11/12/36 | OK |
| CA04 | S04/S13 | M03-A09/A10/A12, P02-A06, AR-03, J03, CSA-A03 | OK |
| CA05 | S13 | CSA-A06, CSA-A03, P06, M03-A07/A08 | OK |
| CA06 | S04 | M02-A05, AR-02, P02-A02/A03, R01, ADD-39/40 | OK |
| CA07 | S12/S13 | CSA-A04/A05, J09-05/06, P04-A03, R08-03/04 | OK |
| CA08 | S14 | M06-A01/A11, P05-A02/A07, ADD-21/22/29 | OK |
| CA09 | S13 | CSA-A02/A03, J09, P06 | OK |
| CA10 | S09/S12 | M05-A06–A08/A14, M04-A03/A13, P03-A02, P04-A02, AR-08, ADD-15–17 | OK |
| CA11 | S02/S06/S09 | P03-A03, CSA-A08, M04-A04, P05-A04, ADD-13 | OK |
| CA12 | S01–S16 | D rows, D15 gate records | Generic; needs protected-path inventory |
| CBA01 | S03/S07/S08 | M02-A01, M03-A01, J01, P08-08, CSA-A10 | OK if J01-02 rewritten |
| CBA02 | S04 | M02-A05/A06, J03, AR-03, P02-A02 | OK |
| CBA03 | S08 | M03-A05–A08, P02-A05, ADD-06–09 | OK once M03-A07-02 rewritten |
| CBA04 | S05/S11 | M02-A10, R03, R01-I01, P08-05–07 | OK; measure is EA01-gated |
| CBA05 | S06/S14/S15 | P08, CSA-A10, COMP, M07 | Blocked by the CSA-A10-01 ambiguity |
| CBA06 | S11/S12 | M05-A09/A13 (proxies) | **Gap:** retention is a post-launch measure, not assertion-closable in WC-232. Report PARTIAL permanently. |
| CBA07 | S03/S13 | ADD-41, M06-A16 | **Mismatch:** its remaining-evidence text is the generic P06 text. Closure criterion corrected via ADD-41. |
| CBA08 | S13 | P06, CSA-A01–A06, J09 | OK |
| CBA09 | S01–S16 | P08, CSA-A10 | Blocked by A/B/C vs channels ambiguity |
| CSA01 | S01–S16 | This review | PARTIAL until repairs applied |
| CSA02 | S01–S16 | 16 decompositions | PARTIAL until repairs applied |
| CSA03 | S01–S16 | Evidence classes | Generic criterion; closed by class corrections |
| CSA04 | S05/S11 | M05-A01-03, R01-I01-02 | OK |
| CSA05 | S13 | CSA-A01–A06, P06 | OK |
| CSA06 | S13/S15 | Story order | **Process constraint, no assertion.** Closure is a story-plan check, not a test. |
| CSA07 | S01–S16 | Exact binding of rows | **Open:** all rows remain "OPEN — CL02/CL03". D rows bind per section 8. |
| CSA08 | S01–S16 | CSA-A10-05, P08 | OK; blocked by A/B/C ambiguity |
| CSA09 | S16 | CSA-A07, AR-11 | OK |
| CSA10 | S01–S16 | Per-row `confirmed_class` | Closed by this CSV once the Founder accepts the corrections |
| EA01 | S05 | CA01 rows | OK |
| EA02 | S03/S04/S07 | M02-A05, P02-A03, ADD-40 | OK |
| EA03 | S08 | M03-A05–A08, ADD-08 | OK |
| EA04 | S02/S09/S10 | M04-A02/A07, P03-A03, ADD-13 | OK |
| EA05 | S11 | M05-A03/A04, P04-A01, J07 | OK |
| EA06 | S14 | M06, P05, ADD-25–29 | OK |
| EA07 | S13 | P06, CSA-A02–A05 | OK |
| EA08 | S06/S15 | P05-A03/A04, COMP, M07-A05/A08, ADD-37 | OK |
| EA09 | S13/S15 | CSA-A01, M07 | Generic criterion; map to those rows |
| EA10 | S01–S16 | Exact binding | Same as CSA07 |
| EA11 | S01–S16 | P08, CSA-A10 | Blocked by the A/B/C ambiguity |

Eight findings carry the same copied P06 remaining-evidence text: CA04, CA05, CA07, CA09, CBA07, CBA08, CSA05 and EA07. It is correct for the rights findings. For CBA07 it is wrong (free-profiling economics, not rights). Five findings (CSA03, CSA06, CSA09, CSA10, EA09) carry a generic "implementation/qualification evidence" criterion. They need the row mappings above.

## 10. What remains partial after repair

- **Contracts.** All 547 rows are still "OPEN — exact contract binding". 492 have source-group anchors only, and 55 have none. EA01, EA02, EA03 and EA06 are open.
- **Founder decisions pending:**
  - CSA-A10-01 environments (A/B/C or channels).
  - Thresholds for CSA-A10-05.
  - The WCAG target for M07-A16.
  - The rubric for D06-04 and J01-02.
  - The protected-path inventory for D15.
- **Evidence.**
  - No runtime evidence exists for any row.
  - Manual assistive-technology testing is required.
  - CBA06 retention and CBA07 unit economics stay PARTIAL by nature (post-launch or cost-recording only).
  - ADD-28 is conditional on Flow admission.
- **Not claimed.** No runtime qualification and no authorisation of implementation. Code and runtime are unread.

## 11. Required author actions (CSA-1 conditions)

1. Apply the 129 class corrections to `assertion-binding.csv` and the 2 story corrections.
2. Rewrite the 45 AMBIGUOUS rows, then replace the 16 compound rows with their 32 children.
3. Admit ADD-01–ADD-41, or record a Founder-reserved deferral for each.
4. Obtain the Founder decisions listed in section 10.
5. Re-run this review on the repaired register before the baseline is called semantically complete.
