# Reconciliation of the Status of Amendments 001 and 002

**Status:** PROPOSED. This is a finding and a recommended correction. It changes no constitutional file and ratifies nothing.
**Date:** 2026-12-21
**Prepared by:** Chief Enterprise Architect (Office 04), under the Founder's drafting authorisation of 2026-12-21
**Decision owner:** Founder

## 1. The problem

Both `constitution/AMENDMENT-001-B2B-CUSTOMER.md` and `constitution/AMENDMENT-002-DERIVED-KNOWLEDGE.md` say two incompatible things about themselves.

| Place in the file | What it says |
|---|---|
| Header (lines 4 to 6) | `Status: RATIFIED`, `Ratified by: Yogesh Khandge (Founder)`, `Ratification date: 2026-07-27` |
| Footer (A001 lines 96 to 97; A002 lines 126 to 127) | "Pending Founder ratification. Not governing until ratified." and "Upon ratification, this document becomes a constitutional chapter..." |

A record that is both ratified and not governing weakens every clause that depends on it. The Constitutional Analyst's review and the proposal for Rule B, Rule E and Rule F cite A001.2, A001.3, A001.4, A002.2, A002.3 and A002.5.

## 2. What the repository evidence shows

| Evidence | Location | What it establishes |
|---|---|---|
| Both files arrived in one commit, `f659952d`, 2026-07-27 06:52 UTC, authored by "WAOOAW AI Agent - Enterprise Architect"; the message lists each as "(RATIFIED)" | `git log --follow` on both files | They were committed on the date the header gives, by an AI office, in a large multi-phase commit |
| No pull request is linked to that commit | `gh api repos/dlai-sd/waooaw-platform/commits/f659952d/pulls` returned nothing | There is no review or approval record on a pull request |
| GOAL-001 Phase 5 table: "AMENDMENT-001 ratified: DONE", "AMENDMENT-002 ratified: DONE", both 2026-07-27 | `goals/GOAL-001-semantic-brain-transformation.md` lines 138 to 139 | The goal record says ratified |
| The same file's Phase 5 block says "Status: PENDING Phase 4" and its gate is "Founder ratification" with no tick | `goals/GOAL-001-semantic-brain-transformation.md` lines 96 to 102 | The goal record is itself inconsistent (the block was not updated) |
| Institution registry: both "ratified", authority "Founder ratification, GOAL-001 Phase 5", recorded by the Constitutional Analyst (INST-002) | `constitution/INSTITUTION-REGISTRY.md` lines 410 to 411 | A second record says ratified, written by an AI office |
| The same registry's first row for that day records authority as "Founder verbal approval (GOAL-001 session)" | `constitution/INSTITUTION-REGISTRY.md` line 406 | Verbal approval recorded by an AI office is how the Founder's decisions of that day were recorded |
| `CONSTITUTION.md` does not mention either amendment file | search for "AMENDMENT-00" returns 0 | The Constitution's own text does not incorporate them; it lists only A-001 to A-005 |
| The header names a trigger and a proposer | Amendment 001: "Proposed by Constitutional Analyst (INST-002) ... Triggered by RepoNav AVD onboarding, Tension T-01" | The A-001 rule that an amendment cites a discovery is plausibly met; it is not verified here |

## 3. What this does and does not establish

- **Established:** every record the repository holds says the amendments were ratified on 2026-07-27, and the footer is a template line that was not removed.
- **Not established:** a primary record of the Founder's act (a Founder message, a signed decision or a pull request approval). All the evidence was written by AI offices. This review did not find one. It may exist outside the repository.
- **Not established:** whether the A-001 procedure (disclosure, 90-day wait) applied to either amendment and was followed. Amendment 001 extends customer rights; Amendment 002 concerns derived knowledge. Neither is assessed here.
- **Unresolved by this document:** the two numbering series ("Amendment A-004" inside `CONSTITUTION.md` and the separate `AMENDMENT-00n` files). Citations in future documents should be by file and clause (for example "AMENDMENT-002 A002.3").

## 4. Recommended path

The Founder is the only person who can say whether he ratified them. Two honest outcomes exist.

| Outcome | What the Founder does | Then |
|---|---|---|
| **A. The Founder confirms he ratified both on 2026-07-27** (recommended if true) | Records that in writing, in his own words | A correction record states that the footer lines are a superseded template and the ratification stands as of 2026-07-27. The footer is then removed by a Founder-authorised edit. Nothing about the amendments' content or effective date changes. |
| **B. The Founder cannot confirm a ratification** | Says so in writing | The amendments are treated as proposals. The Founder ratifies them now, prospectively, under the A-001 procedure where it applies. Every document that relies on them (the proposal, the Analyst's review, WC-213 requirements that cite them) carries a note until then. |

Whichever applies, three actions follow:

1. A single **Founder-signed status record** is added next to the amendments (the vehicle is the Founder's choice).
2. The footer text is corrected only by an edit the Founder authorises, because these are constitutional chapters.
3. The GOAL-001 Phase 5 block is corrected to match its own table, as housekeeping.

## 5. Until the Founder acts

The package treats the status of A001 and A002 as **unresolved**. It neither declares them ratified nor unratified until the Founder confirms his own act. Every AI-office record says ratified; none is primary evidence. The Resolution, Rule F and erasure proposals cite the amendments' clauses as the text on file and carry this caveat; outcome B would delay any reliance on them.
