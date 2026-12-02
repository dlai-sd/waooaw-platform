# WC-191 - Professional Reply Evidence Recorded By The Constitutional Engine

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-191 |
| Office | Platform IT Expert (INST-010) |
| Initiative | IB-193 (Demo rollout recovery), follows WC-190 (its requirement R010 and Open Question Q1, Option A) |
| Status | BUILT and tested in Docker together; the live proof is a Founder-started deployment followed by one Trial message on Demo (see Implementation Record) |
| Founder assignment | Current conversation, 2026-12-02: "ok i merged pr and ci merge is in progress. Now implement and test option A. and give me new pr for this." Option A is the Founder-approved design in which the Constitutional Engine confirms each professional reply |
| Baseline | `origin/main` at `1276a195` (merge of PR #682) |
| Constitutional basis | C-005, C-023, C-026, C-059, C-063 |

## Problem

Every reply a professional sends is shown to the customer with the label "Evidence pending", and it never changes. The reply is saved, but nothing ever asks the Constitutional Engine to write it into the audit ledger, so the label cannot become "Evidence recorded". A customer message already gets this record (`SEND_CONVERSATION_MESSAGE`); a reply does not (WC-190 defect 5).

## Design

| Decision | Choice and reason |
|---|---|
| What is recorded | One engine evidence row per finished professional reply, action type `PROFESSIONAL_REPLY`, state Executed, constitutional basis `C-023; C-059; C-063`. The reply text is not copied (data minimisation): the row holds the message id, conversation id, completion reason, whether it was partial, a SHA-256 of the reply content and the completion time |
| Engine change | None. `RecordEvidence` already accepts any action type and is idempotent on (action instance id, state), so a retry returns the same record. The reply's message id is the action instance id |
| When | After the reply is saved, never inside the customer's request or the runtime transaction. A slow or stopped engine cannot delay, change or lose a reply |
| How it survives an engine outage | A database trigger puts every finished professional reply with pending evidence on an owner-only work list. A background worker takes one entry at a time, records it, then marks the message "RECORDED" with the engine's record id. A failed attempt leaves the label "Evidence pending" and the entry is retried after 30 seconds, doubling up to one hour, for as long as it takes. The list is cleared by the same trigger when the message is recorded |
| Which replies | Professional replies that finished as completed or failed. System notices and replies that were stopped or cancelled are not recorded and keep their state (see Out Of Scope) |
| Old replies | Back-filled by the migration: finished professional replies that still say pending are put on the work list, for every tenant that has had conversation work, so the Demo history turns to "recorded" without a manual step |
| Screen | The label already says "Evidence recorded" for a recorded message. While the conversation is open the screen re-reads the timeline a few times after a finished reply that is still pending, so the label changes without a reload |

## Canonical Requirement Index

| Id | Requirement |
|---|---|
| WC191-R001 | A finished professional reply (completed or failed) with pending evidence is recorded exactly once in the Constitutional Engine as `PROFESSIONAL_REPLY` Executed with the reply's message id as the action instance id, holding no reply text, and the message becomes `RECORDED` with the engine's record id |
| WC191-R002 | When the engine is unreachable or refuses, the reply is not delayed, changed or lost, the label stays pending, and the recording is retried with a growing delay until it succeeds; a retry after a success that was not saved yields the same record |
| WC191-R003 | The work list is kept by the database: a finished pending professional reply is listed by a trigger, a recorded message leaves the list, one worker claims one entry at a time with a lease, and old pending replies are listed by the migration; the migration applies twice without error |
| WC191-R004 | An open conversation re-reads its timeline a bounded number of times after a finished professional reply is still pending, so "Evidence recorded" appears without a reload |
| WC191-R005 | The recording runs only in the tenant of the entry, never reads another tenant's messages, and logs the message id and outcome but never reply text |

## Authority And Scope

In scope: the requirements above on the Business Platform, one migration, the screen refresh and the runbook line. Out of scope: any change to the Constitutional Engine, an evidence state "FAILED" for replies (a reply keeps retrying instead), recording replies that were stopped or cancelled, recording system notices, a Founder screen listing unrecorded replies, and any Production change. Nothing here authorizes a deployment, a Start, provider activation or a pull request merge; the Founder starts every deployment and merges every pull request.

## Stop Conditions

- The recording would read or write a message outside the tenant of its work-list entry: not allowed, the worker runs inside that tenant only.
- The migration cannot apply twice: the pull request does not go forward.
- The engine returns something that is not a record id: nothing is marked recorded.

## Implementation Record

| Date | Item | Result |
|---|---|---|
| 2026-12-02 | Build | R001 to R005 built |
| 2026-12-02 | Docker tests, run together once | Business Platform (real PostgreSQL, whole project): 4825 passed, 0 failed (11 new: 6 service cases, 5 migration cases with the migration applied twice). Web: `tsc` clean, `eslint --max-warnings 0` clean, jest 1812 passed and 4 skipped (one new: the screen re-reads a pending finished reply until recorded, then stops) |
| 2026-12-02 | Open | The live proof: after a Founder-started deployment, send one Trial message on Demo and confirm the reply label turns to "Evidence recorded" and the log line `Professional reply evidence recorded` appears; old Demo replies turn to recorded as the worker drains the back-filled list |
